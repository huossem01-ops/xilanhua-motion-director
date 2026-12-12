"""Python 3 standard library. Media operations need FFmpeg and ffprobe."""
import argparse,array,json,math,statistics,subprocess,sys
from fractions import Fraction
from pathlib import Path

def require(ok,msg):
    if not ok: raise ValueError(msg)

def validate(p):
    for k in ('fps','frames','width','height'):
        require(type(p[k]) is int and p[k]>0,k)
    require(type(p['audio']) is bool,'audio boolean')
    if 'music' in p:
        require(p['audio'] and p['music'] in ('thu-v4','custom'), 'music needs audio=true and thu-v4 or custom')
    require(p['shots'] and p['idea'].strip(),'shots/idea')
    n=0
    for i,s in enumerate(p['shots']):
        a,b=s['start'],s['end']
        require(type(a) is int and type(b) is int and a==n and b>a,'gap/overlap at shot %s'%i)
        for k in ('visual','focus','action','sound','exit'):
            require(isinstance(s[k],str) and s[k].strip(),'missing %s at shot %s'%(k,i))
        hits=s['hits']
        require(isinstance(hits,list) and all(type(x) is int and a<=x<b for x in hits) and hits==sorted(set(hits)),'hits at shot %s'%i)
        impacts = s.get('impacts', [])
        require(isinstance(impacts,list) and all(type(x) is int and x>0 and x in hits for x in impacts)
                and impacts==sorted(set(impacts)), 'impacts must select ordered positive hits at shot %s'%i)
        if 'cuts' in s:
            cuts=s['cuts']
            require(isinstance(cuts,list) and all(type(x) is int and a<x<b for x in cuts)
                    and cuts==sorted(set(cuts)), 'internal cuts at shot %s'%i)
        if 'hold' in s:
            l,r=s['hold']
            require(type(l) is int and type(r) is int and a<=l<r<=b,'hold at shot %s'%i)
        n=b
    require(n==p['frames'],'incorrect total frames')
    return {'duration':n/p['fps'],'shots':len(p['shots']),'hits':sum(len(s['hits']) for s in p['shots'])}

def media(*flags):
    return subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror',*map(str,flags)])

def onsets(file,fps):
    require(fps>0,'fps')
    # Low frequency events at 10 ms resolution. Compare to the local noise floor.
    samples=array.array('h',media('-i',file,'-vn','-ac',1,'-af','highpass=f=36,lowpass=f=165','-ar',8000,'-f','s16le','-'))
    if sys.byteorder!='little':samples.byteswap()
    levels=[math.sqrt(sum(x*x for x in samples[i:i+80])/80) for i in range(0,len(samples),80)]
    floor=max(levels,default=0)*.045
    choices=[]
    for i,v in enumerate(levels):
        prev=levels[max(0,i-10):i] or [0]
        d=v-statistics.median(prev)
        if d>max(floor,.5*v) and v>prev[-1]:
            choices.append((d,i))
    used=set()
    hits=[]
    for d,i in sorted(choices,reverse=True):
        if i in used:continue
        used.update(range(i-12,i+13))
        j=i
        while j>max(0,i-4) and levels[j-1]>.18*levels[i] and levels[j-1]<levels[j]:j-=1
        hits.append({'frame':round(j*fps/100),'sec':j/100,'strength':round(d/max(levels),3)})
    return sorted(hits,key=lambda h:h['sec'])

def frame_selection(frames):
    # Limit expression depth when hundreds of cue frames are requested.
    terms = ['eq(n\\,%d)' % n for n in frames]
    while len(terms) > 1:
        terms = ['(' + '+'.join(terms[i:i+4]) + ')' for i in range(0, len(terms), 4)]
    return terms[0]

def review(p,file,out,trace=None):
    from impact import inspect_impacts
    from motion_review import differences, inspect
    report=validate(p)
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',file]))['streams']
    v=next(s for s in streams if s['codec_type']=='video')
    a=next((s for s in streams if s['codec_type']=='audio'),None)
    for k in ('width','height'):require(v[k]==p[k],k+' mismatch')
    require(Fraction(v['avg_frame_rate'])==p['fps'],'fps mismatch')
    require(int(v['nb_read_frames'])==p['frames'],'frame count mismatch')
    require(bool(a)==p['audio'],'audio mismatch')
    peaks=[]
    if a:
        drift=float(a['duration'])-report['duration']
        report['audio_delta_seconds']=round(drift,5)
        require(abs(drift)<=max(.05,1.5/p['fps']),'audio duration mismatch')
    if a and p.get('music','thu-v4')=='thu-v4':
        from soundtrack import DURATION, original
        if abs(report['duration']-DURATION)<.001:
            report['original_v4_mix']=original(file)
            if not report['original_v4_mix']:
                print('注意：成片与默认原混音不一致，请检查音轨。',file=sys.stderr)
        else:
            report['original_v4_mix']=None  # Cut/extended tracks require listening.
    if a and p.get('music')=='custom':
        peaks=onsets(file,p['fps'])
        report['nearest_bass_delta_frames']={h:min((q['frame']-h for q in peaks),key=abs,default=None) for s in p['shots'] for h in s['hits']}
    media('-i',file,'-map','0:v:0','-map','0:a?','-f','null','-')
    report['motion'],frames=inspect(p,differences(file,p['frames']),[q['frame'] for q in peaks])
    impacts=inspect_impacts(p,report['motion'],trace)
    report['impacts']=impacts
    if impacts['targets'] and not impacts['trace_provided']:
        print('重拍只检查了画面帧差，未提供主体轨迹。',file=sys.stderr)
    for h in impacts['targets']:
        frames.update(h+round(j*p['fps']/30) for j in (-3,2,4,6))
    for s in p['shots']:
        frames.update([s['start'],s['end']-1,(s['start']+s['end'])//2])
        for h in s['hits']:frames.update([h-1,h,h+1])
    frames=sorted(n for n in frames if 0<=n<p['frames'])
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    require(not any(out.iterdir()),'choose a new review directory')
    select=frame_selection(frames)
    filt="select="+select+",scale=288:180:force_original_aspect_ratio=decrease,pad=288:180:(ow-iw)/2:(oh-ih)/2:color=0x272727,tile=4x5"
    media('-i',file,'-vf',filt,'-fps_mode','passthrough',out/'sheet-%03d.jpg')
    report['sheets']=[frames[i:i+20] for i in range(0,len(frames),20)]
    (out/'review.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    return report

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    sub=cli.add_subparsers(dest='cmd',required=True)
    b=sub.add_parser('beats')
    b.add_argument('file')
    b.add_argument('--fps',type=int,default=30)
    sub.add_parser('check').add_argument('plan')
    r=sub.add_parser('review')
    for k in ('plan','file','out'): r.add_argument(k)
    r.add_argument('--trace',help='JSON samples keyed by selected impact frames')
    args=cli.parse_args()
    try:
        if args.cmd=='beats': result=onsets(args.file,args.fps)
        else:
            plan=json.loads(Path(args.plan).read_text(encoding='utf8'))
            result=validate(plan) if args.cmd=='check' else review(plan,args.file,args.out,
                json.loads(Path(args.trace).read_text(encoding='utf8')) if args.trace else None)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (ValueError,KeyError,TypeError,AttributeError,StopIteration,OSError,subprocess.CalledProcessError) as exc:
        sys.exit('Check failed: '+str(exc))
