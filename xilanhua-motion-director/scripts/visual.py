"""Review related poses together. Rows show source and edit, or edit alone."""
import argparse
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

from director import frame_selection, require


def samples(profile):
    count = profile['frames']
    frames = set()
    require(profile.get('boards'), 'provide boards with labels and frame lists')
    for label, group in profile['boards']:
        require(label and 0 < len(group) <= 16, 'each board needs 1 to 16 samples')
        frames.update(group)
    for item in profile.get('reveals', []):
        a,b = item['before'],item['after']
        x,y,w,h = item['roi']
        require(a < b and min(x,y) >= 0 and min(w,h) > 0 and x+w <= 1 and y+h <= 1,
                'invalid before/after or normalized x,y,w,h')
        frames.update([a,b])
    require(all(type(i) is int and 0 <= i < count for i in frames), 'frame outside profile')
    return sorted(frames)


def decode(path, profile, frames, size):
    info = json.loads(subprocess.check_output([
        'ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',path
    ]))['streams'][0]
    require(Fraction(info['avg_frame_rate']) == profile['fps'] and
            int(info['nb_frames']) == profile['frames'], 'need matching CFR frame count and rate')
    require(info['width']*profile['height'] == info['height']*profile['width'],
            'aspect ratio differs from profile')
    w,h = size
    raw = subprocess.check_output([
        'ffmpeg','-nostdin','-v','error','-xerror','-i',path,'-map','0:v:0',
        '-vf',f'select={frame_selection(frames)},scale={w}:{h}:flags=area,format=rgb24',
        '-fps_mode','passthrough','-f','rawvideo','-'])
    stride = w*h*3
    require(len(raw) == len(frames)*stride, 'missing decoded sample')
    return {n:memoryview(raw)[i*stride:(i+1)*stride] for i,n in enumerate(frames)}


def changed(a,b,size,roi):
    """Share of preview pixels with a channel difference >= 24/255."""
    w,h = size
    x,y,r,s = roi
    left,top,right,bottom = round(w*x),round(h*y),round(w*(x+r)),round(h*(y+s))
    require(right > left and bottom > top, 'region smaller than preview pixel')
    hits = 0
    for row in range(top,bottom):
        for i in range((row*w+left)*3,(row*w+right)*3,3):
            hits += any(abs(a[j]-b[j]) >= 24 for j in (i,i+1,i+2))
    return round(hits/((bottom-top)*(right-left)),4)


def preview_size(profile, edge):
    require(128 <= edge <= 1024, 'long edge must be 128 to 1024 pixels')
    w,h = profile['width'],profile['height']
    require(w > 0 and h > 0, 'invalid profile dimensions')
    return tuple(max(1,round(n*edge/max(w,h))) for n in (w,h))


def boards(profile,edit,out,source=None,long_edge=512):
    frames = samples(profile)
    size = preview_size(profile,long_edge)
    out.mkdir(parents=True,exist_ok=False)
    cols = {'source':source,'edit':edit} if source else {'edit':edit}
    data = {k:decode(v,profile,frames,size) for k,v in cols.items()}
    rows = []
    for i,(label,group) in enumerate(profile['boards'],1):
        # Split long sequences to keep the answers legible on a laptop.
        for start in range(0,len(group),6):
            page = group[start:start+6]
            name = f'board-{i:02d}-{1+start//6}.png'
            pixels = b''.join(col[n] for n in page for col in data.values())
            subprocess.run(['ffmpeg','-nostdin','-v','error','-f','rawvideo','-pix_fmt','rgb24',
                '-s',f'{size[0]}x{size[1]}','-i','pipe:0','-vf',
                f'tile={len(cols)}x{len(page)}:padding=3:color=0x484848',
                '-frames:v','1','-update','1',out/name],input=pixels,check=True)
            rows.append(dict(file=name,question=label,frames=page))
    checks = []
    for item in profile.get('reveals',[]):
        rates = {key:changed(col[item['before']],col[item['after']],size,item['roi'])
                 for key,col in data.items()}
        # A review prompt for large reveals only. Never use as a style score.
        checks.append(dict(**item,changed_fraction=rates,inspect_edit=rates['edit'] < .05))
    report = dict(preview_size=size,columns=list(cols),pages=rows,reveals=checks)
    (out/'boards.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    return report


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('profile',type=Path)
    cli.add_argument('edit',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--source',type=Path)
    cli.add_argument('--long-edge',type=int,default=512,help='preview pixels per tile, e.g. 360 for small screens')
    a = cli.parse_args()
    try:
        profile = json.loads(a.profile.read_text(encoding='utf8'))
        result = boards(profile,a.edit,a.out,a.source,a.long_edge)
        print('Open',a.out/'boards.json','and inspect the PNGs. No visual verdict.')
        print(json.dumps(result['reveals'],ensure_ascii=False))
    except (ValueError,KeyError,TypeError,IndexError,OSError,subprocess.CalledProcessError) as exc:
        sys.exit('Visual review failed: '+str(exc))
