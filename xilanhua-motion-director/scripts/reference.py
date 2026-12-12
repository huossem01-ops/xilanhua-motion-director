"""Compare a mapped director plan with an explicit reference profile."""
import json,sys,argparse,subprocess
from pathlib import Path
from director import validate,require,frame_selection

def compare(ref,p):
    validate(p)
    for key in ('width','height','frames','fps'):
        require(ref[key]==p[key], 'unexpected '+key)
    require(len(p['shots'])==len(ref['sections']), 'different section count')
    for shot,(start,label,hits) in zip(p['shots'],ref['sections']):
        require(shot['start']==start and shot.get('reference')==label,'mapping at '+label)
        require(set(hits)<=set(shot['hits']), 'missing cues at '+label)
        require(shot.get('carry','').strip(),'missing handoff at '+label)
    print('Matched structure and cues. Inspect motion and composition separately.')

def pairs(profile,files,out,plan):
    frames=sorted(set(max(0,n+d) for start,_,hits in profile['sections'] for n in [start]+hits for d in (-1,0,1) if n+d<profile['frames']))
    frames=sorted(set(frames) | {profile['frames']-1} |
                  {(shot['start']+shot['end']-1)//2 for shot in plan['shots']} |
                  {n+d for shot in plan['shots'] for n in shot.get('cuts',[])
                   for d in (-1,0,1) if 0<=n+d<profile['frames']})
    for file in files:
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',file]))['streams'][0]
        from fractions import Fraction
        require(Fraction(info['avg_frame_rate'])==profile['fps'] and int(info['nb_frames'])==profile['frames'],'need matching CFR sources')
        require(info['width']*profile['height']==info['height']*profile['width'],
                'aspect mismatch, compare corresponding sections separately')
        if file==files[1]:
            require(all(info[k]==profile[k] for k in ('width','height')), 'render resolution mismatch')
    out.mkdir(parents=True,exist_ok=False)
    sel=frame_selection(frames)
    subprocess.run(['ffmpeg','-v','error','-i',files[0],'-i',files[1],'-filter_complex',
        '[0:v]scale=384:-2,setsar=1[a];[1:v]scale=384:-2,setsar=1[b];[a][b]hstack,select='+sel+',tile=2x4',
        '-fps_mode','passthrough',str(out/'pair-%03d.jpg')],check=True)
    (out/'frames.json').write_text(json.dumps([frames[i:i+8] for i in range(0,len(frames),8)]))
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('profile',type=Path)
    cli.add_argument('plan',type=Path)
    cli.add_argument('--pairs',nargs=3,metavar=('SOURCE','EDIT','NEW_DIR'))
    a=cli.parse_args()
    try:
        ref=json.loads(a.profile.read_text(encoding='utf8'))
        plan=json.loads(a.plan.read_text(encoding='utf8'))
        compare(ref,plan)
        if a.pairs:pairs(ref,a.pairs[:2],Path(a.pairs[2]),plan)
    except (ValueError,KeyError,TypeError,AttributeError,OSError,subprocess.CalledProcessError) as e:sys.exit(str(e))
