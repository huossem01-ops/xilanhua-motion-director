"""Screen actual encoded frames for cues and discontinuities. No semantic scoring."""
import statistics
import subprocess


def differences(file, count):
    # Downsample before transfer. Compare adjacent presentation frames, not timestamps.
    pixels = 96 * 54
    raw = subprocess.check_output(['ffmpeg','-v','error','-xerror','-nostdin','-i', file, '-map', '0:v:0', '-vf', 'scale=96:54:flags=area,format=gray',
                '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'])
    if len(raw) != count * pixels:
        raise ValueError('decoded preview frame count mismatch')
    frames = iter(raw[i:i+pixels] for i in range(0,len(raw),pixels))
    prev = next(frames)
    values = [0.0]
    for frame in frames:
        values.append(round(sum(abs(x-y) for x,y in zip(prev,frame))/pixels, 3))
        prev = frame
    return values


def inspect(plan, diff, bass):
    """Return evidence for manual review, plus any extra frames to inspect."""
    fps, count = plan['fps'], plan['frames']
    if len(diff) != count:
        raise ValueError('difference count mismatch')
    radius = max(1, round(fps * .1))
    marks = sorted({n for s in plan['shots'] for n in [s['start'], *s['hits']]})
    cuts = {n for s in plan['shots'] for n in s.get('cuts', [])}
    cues, seams, suspects, extra = [], [], [], set()
    for n in cuts:
        extra.update((n-1,n,n+1))
    for i,n in enumerate(marks):
        if n == 0:
            continue  # No prior sample. Frame zero cannot be a measured change.
        # Split midpoint ties toward the earlier cue to avoid reusing the same change.
        lo = max(1, n-radius, (marks[i-1]+n)//2+1)
        hi = min(count-1, n+radius, (n+marks[i+1])//2 if i+1<len(marks) else count-1)
        peak = max(range(lo,hi+1),key=lambda j:(diff[j],-abs(j-n)))
        visible = diff[peak] >= .5
        onset = min((b for b in bass if lo<=b<=hi),key=lambda b:abs(b-n),default=None)
        cues.append(dict(frame=n,window=[lo,hi],change=diff[n],peak_change=diff[peak],
                         peak_frame=peak if visible else None,
                         visual_delta=peak-n if visible else None,
                         bass_delta=onset-n if onset is not None else None,
                         peak_minus_bass=peak-onset if visible and onset is not None else None))
        if visible and abs(peak-n)>1:
            extra.update((peak-1,peak,peak+1))
    for i,shot in enumerate(plan['shots']):
        a,b = shot['start'],shot['end']
        if i:
            previous = plan['shots'][i-1]
            seams.append(dict(frame=a,change=diff[a],carry=previous.get('carry',previous['exit']),
                              next_focus=shot['focus']))
            extra.update((a-2,a-1,a,a+1))
        if 'hold' in shot:
            l,r = shot['hold']
            extra.update((l,(l+r-1)//2,r-1))
        for n in range(a+1,b):
            if n in cuts or diff[n]<8 or any(abs(n-m)<=1 for m in marks):
                continue
            nearby = [diff[j] for j in range(max(a+1,n-radius),min(b,n+radius+1)) if j!=n]
            if nearby and diff[n] > 4*max(1,statistics.median(nearby)):
                suspects.append(dict(frame=n,change=diff[n],shot=i+1))
                extra.update((n-1,n,n+1))
    return dict(cues=cues,seams=seams,unmarked_spikes=suspects), {n for n in extra if 0<=n<count}
