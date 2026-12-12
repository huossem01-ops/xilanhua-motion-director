"""Check sampled motion on selected hits, separately from decoded frame differences."""
import math


def selected(plan):
    return [h for shot in plan['shots'] for h in shot.get('impacts', [])]


def sample_report(row, fps, count):
    """Measure a renderer's scalar channel. Values must be sampled AFTER easing."""
    n, start, values = row['frame'], row['start'], row['values']
    kind, label = row['kind'], row['label']
    a, b = row['from'], row['to']
    if kind not in ('accent', 'contact') or not isinstance(label, str) or not label.strip():
        raise ValueError('trace needs a label and accent or contact')
    if not (type(n) is int and type(start) is int and isinstance(values, list)
            and 0 <= start < n < start + len(values) - 1 < count):
        raise ValueError('trace needs samples before and after the hit in the timeline')
    if a == b or not all(type(x) in (int, float) and math.isfinite(x) for x in [a,b,*values]):
        raise ValueError('finite measurements with different endpoints required')
    i = n - start
    p = [(x-a)/(b-a) for x in values]
    steps = [0] + [abs(y-x) for x,y in zip(values, values[1:])]
    peak = max(range(1,len(values)), key=lambda j: (steps[j],-abs(j-i)))
    offset = peak-i if steps[peak] else None
    miss = [j for j,x in enumerate(p) if abs(x-1) > .01]
    settled = 1+max(miss,default=-1)
    hold = len(values)-settled
    overshoot = max(0,max(p)-1)
    flags = []
    if abs(p[0]) > .01:
        flags.append('incomplete_start')
    if kind == 'accent':
        if offset is None or abs(offset) > max(1,round(fps/30)):
            flags.append('weak_or_shifted_peak')
        if p[i] < .50 or p[i] > .96 or p[i]-p[i-1] < .30*min(1,30/fps):
            flags.append('spread_or_mistimed')
        if overshoot > .08:
            flags.append('large_rebound')
    else:
        if next((j for j,x in enumerate(p) if x >= 1-1e-6),None) != i:
            flags.append('wrong_contact')
        if overshoot > 1e-6:
            flags.append('penetration')
    if hold < max(1,round(fps/30)) or settled-i > round(.2*fps):
        flags.append('check_settle')
    return dict(frame=n,label=label,kind=kind,progress=round(p[i],4),
                beat_step=round(values[i]-values[i-1],5),travel=round(b-a,5),
                peak_delta=offset,overshoot=round(overshoot,4),
                settled_frame=start+settled if hold else None,hold_samples=hold,flags=flags)


def inspect_impacts(plan, motion, trace=None):
    targets = selected(plan)
    if trace is not None and (not isinstance(trace,list) or
                              sorted(row['frame'] for row in trace) != targets):
        raise ValueError('trace must cover every selected impact exactly once')
    samples = [sample_report(row,plan['fps'],plan['frames']) for row in trace or []]
    cues = {c['frame']:c for c in motion['cues']}
    revisit = []
    for h in targets:
        delta = cues[h]['visual_delta']
        if delta is None or abs(delta)>max(1,round(plan['fps']/30)):
            revisit.append(h)
    return dict(targets=targets,visual_recheck=revisit,
                trace_provided=trace is not None,samples=samples,
                trace_recheck=[r['frame'] for r in samples if r['flags']])
