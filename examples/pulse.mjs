// One analytic scene, shared camera and stable tile identities across shots.
import {accent, snap, track, zoom} from '../xilanhua-motion-director/scripts/motion.mjs'
const ink=[21,21,25], paper=[239,234,218], orange=[250,72,29], blue=[69,87,204]
export function draw({frame:f, plan:{width:w,height:h,fps}}) {
  const out=new Uint8Array(w*h*4)
  const steps=[45,60,75].reduce((n,b)=>n+accent(f,b,fps),0)
  const back=track(f,[[90,0],[108,1]])
  const pitch=zoom(h*1.42,h*.19,steps/3*(1-back))
  const label=.08+.105*(snap(f,6,fps)-snap(f,108,fps))
  const turn=2*Math.PI*f/120
  for(let y=0;y<h;y++) for(let x=0;x<w;x++){
    const u=(x-w/2)/pitch, v=(y-h/2)/pitch
    const i=Math.round(u), j=Math.round(v)
    const a=u-i, b=v-j, r=Math.sqrt(a*a+b*b)
    const n=((i*3+j*7)%5+5)%5
    const color=[orange,blue,paper,orange,blue][n]
    let c=paper
    if(r<.473){
      c=ink
      if(r>label+.015 && r<.45){
        const angle=Math.atan2(b,a)+turn*(n%2?1:-1)+i-j
        if(Math.cos(angle*2)>.53 && Math.floor(r*68)%2===0)c=color
        if(r>.442)c=paper
      }else if(r<label){
        c=r<.023?ink:color
        if((a-.64*label*Math.cos(turn))**2+(b-.64*label*Math.sin(turn))**2<.00024)c=ink
      }
    }
    const p=(y*w+x)*4
    out[p]=c[0];out[p+1]=c[1];out[p+2]=c[2];out[p+3]=255
  }
  return out
}
