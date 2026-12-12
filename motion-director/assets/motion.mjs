// Pure frame functions. Units are frames in the caller's coordinate system.
export function keys(frame, points) {
  if (!points.length) throw new Error('Empty curve');
  if (frame <= points[0][0]) return points[0][1];
  for (let i = 1; i < points.length; i++) {
    const [end, value] = points[i], [start, prev] = points[i - 1];
    if (frame <= end) {
      const t = (frame - start) / (end - start);
      return prev + (value - prev) * t * t * (3 - 2 * t);
    }
  }
  return points.at(-1)[1];
}

// Largest displacement occurs on the beat. Use source-frame units at 30fps.
export function accent(frame, beat, fps = 30) {
  return keys((frame - beat) * 30 / fps,
    [[-3,0],[-2,.035],[-1,.17],[0,.72],[1,.92],[2,.986],[3,1]]);
}

// Include the exclusive end. Rounding absolute subdivisions prevents drift.
export function cuts(start, end, count) {
  if (![start,end,count].every(Number.isInteger) || count < 1 || end-start < count)
    throw new RangeError('Need at least one whole frame per cut');
  return Array.from({length:count+1}, (_,i) => start + Math.round((end-start)*i/count));
}

// Preserve non-uniform cue times from the actual soundtrack.
export function indexAt(frame, edges) {
  const i = edges.findIndex(edge => edge > frame);
  return i < 1 ? -1 : i - 1;
}

export function conveyor(frame, beats, fps = 30, overshoot = .055) {
  return beats.reduce((sum, beat) => sum + keys((frame-beat)*30/fps,
    [[-1,0],[2,.76],[4,1+overshoot],[7,1]]), 0);
}

// Each stop is [frame, progress]. Hold progress near constant between hits.
export function pullback(frame, stops, from, to) {
  if (!(from > 0 && to > 0)) throw new RangeError('Scale must be positive');
  return from * (to / from) ** keys(frame, stops);
}

// Corner bits: 1 = start at right, 2 = start at bottom. Cursor and clip share one tip.
export function drag(frame, {box, at, duration, corner=0, approach=[-90,-70], fps=30}) {
  if (!(duration > 0 && fps > 0)) throw new RangeError('Invalid timing');
  const [x,y,w,h] = box;
  const dx = corner & 1 ? -w : w, dy = corner & 2 ? -h : h;
  const ax = x + (w-dx)/2, ay = y + (h-dy)/2;
  const ease = t => 1-(1-Math.max(0,Math.min(1,t)))**3;
  const age = (frame-at)*30/fps;
  const pre = 1-ease((age+4)/4), p = ease((frame-at)/duration);
  const px = ax+dx*p, py = ay+dy*p;
  return {
    tip: [px+pre*approach[0], py+pre*approach[1]],
    clip: [Math.min(ax,px), Math.min(ay,py), w*p, h*p],
    opacity: age < -4 ? 0 : 1-keys(age-duration*30/fps, [[3,0],[11,1]])
  };
}
