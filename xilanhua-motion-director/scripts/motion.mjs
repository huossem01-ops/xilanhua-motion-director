// Pure frame functions. All absolute frame arguments share one clock.
const unit=x=>Math.max(0,Math.min(1,x))
export function track(frame,points){
  if(!points.length || points.some(([t,v],i)=>!Number.isFinite(t+v)||(i&&t<=points[i-1][0]))) throw Error('Increasing keyframes required')
  const j=points.findIndex(([t])=>t>=frame)
  if(j<=0)return points[j===0?0:points.length-1][1]
  const [t,a]=points[j-1], [u,b]=points[j], x=unit((frame-t)/(u-t))
  return a+(b-a)*x*x*(3-2*x)
}
function age(f,beat,fps){
  if(!(fps>0))throw Error('Invalid fps')
  return (f-beat)*30/fps
}
// Velocity maximum on the selected beat. Accumulate weighted steps for propulsion.
export function accent(f,beat,fps=30){
  return track(age(f,beat,fps),[[-3,0],[-2,.035],[-1,.17],[0,.72],[1,.92],[2,.986],[3,1]])
}
export function snap(f,beat,fps=30,overshoot=.055,tempo=1){
  if(!(tempo>0))throw Error('Invalid tempo')
  return track(age(f,beat,fps)*tempo,[[-1,0],[2,.76],[4,1+overshoot],[7,1]])
}
// Rigid object stops at the surface. Normalized lift, cast shadow, camera and optional flexible label.
export function land(f,beat,fps=30,strength=1){
  const x=age(f,beat,fps), k=unit(strength)
  const lift=1-unit((x+8)/8)**2
  return {lift,shadowBlur:11+24*lift,shadowOffset:8+25*lift,
    cameraY:k*track(x,[[-1,0],[0,1],[1,-.49],[2,.21],[4,0]]),
    labelScale:1+k*track(x,[[-6,-.22],[0,.052],[2,-.023],[5,.006],[8,0]])}
}
export function zoom(a,b,p){
  if(!(a>0&&b>0))throw Error('Expected positive scales')
  return a*(b/a)**unit(p)
}
// Draw source feature (u,v) at normalized output target (tx,ty), clamp against exposed edges.
export function crop(iw,ih,w,h,u=.5,v=.5,z=1,tx=.5,ty=.5){
  if(!(Math.min(iw,ih,w,h)>0&&z>=1))throw Error('Invalid crop')
  const s=Math.max(w/iw,h/ih)*z, W=iw*s,H=ih*s
  const place=(dim,outer,src,dest)=>Math.max(outer-dim,Math.min(0,outer*dest-src*dim))
  return [place(W,w,u,tx),place(H,h,v,ty),W,H]
}
export function drag(f,start,duration,fps,from,to){
  if(!(duration>0))throw Error('Positive drag duration required')
  const p=1-(1-unit((f-start)/duration))**3
  const [x,y]=from,dx=(to[0]-x)*p,dy=(to[1]-y)*p
  return {tip:[x+dx,y+dy],clip:[x+Math.min(0,dx),y+Math.min(0,dy),Math.abs(dx),Math.abs(dy)],
    approach:unit(1+age(f,start,fps)/4),opacity:1-unit((age(f,start+duration,fps)-3)/8)}
}
// Absolute destinations on a single axis. Ring only the camera or a flexible layer.
// Leave hard masks monotonic. Accept short overlaps of independently weighted steps.
export function punch(f,beat,fps=30,rebound=0){
  if(!Number.isFinite(rebound)||rebound<0||rebound>.15)throw Error('Invalid rebound')
  const t=age(f,beat,fps)
  if(t<=1||!rebound)return accent(f,beat,fps)
  return track(t,[[1,.92],[2,1+rebound],[4,1-.2*rebound],[6,1]])
}
export function advance(f,start,keys,fps=30,rebound=0){
  let position=start,previous=start,last=-Infinity
  for(const [beat,target] of keys){
    if(!Number.isFinite(beat+target)||beat<=last)throw Error('Increasing beat frames required')
    position+=(target-previous)*punch(f,beat,fps,rebound)
    last=beat
    previous=target
  }
  return position
}
