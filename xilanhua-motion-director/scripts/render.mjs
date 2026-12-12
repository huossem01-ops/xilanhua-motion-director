// node render.mjs plan.json scene.mjs output.mp4 [mix.wav]
// Scene module exports async draw({frame,plan,shot,local}) -> RGBA bytes, top row first.
import {readFileSync,existsSync,renameSync,rmSync} from 'node:fs'
import {spawn,execFileSync} from 'node:child_process'
import {pathToFileURL,fileURLToPath} from 'node:url'
import {once} from 'node:events'
import {resolve} from 'node:path'
import {Readable} from 'node:stream'
import {pipeline} from 'node:stream/promises'
const [file,scene,out,audio]=process.argv.slice(2)
if(!out)throw Error('Expected plan.json scene.mjs output.mp4 [mix.wav]')
const plan=JSON.parse(readFileSync(file,'utf8'))
const {width:w,height:h,fps,frames}=plan
if(![w,h,fps,frames].every(x=>Number.isInteger(x)&&x>0)||w%2||h%2)throw Error('Invalid dimensions, frames or fps')
const helper=fileURLToPath(new URL('./soundtrack.py',import.meta.url))
const mix=plan.audio ? (plan.music === undefined ? 'thu-v4' : plan.music) : 'silent'
if(typeof plan.audio!=='boolean'||(plan.audio ? !['thu-v4','custom'].includes(mix) : plan.music!==undefined))
  throw Error('Expected audio boolean and music thu-v4 or custom for a scored film')
if((mix==='custom')!==Boolean(audio))
  throw Error('Only music: custom takes a fourth argument. Omit it for the original v4 mix or silence.')
if(mix==='thu-v4')execFileSync('python3',[helper,'locate'],{stdio:['ignore','ignore','inherit']})
const tmp=out+'.'+process.pid+'.part.mp4'
if(existsSync(out)||existsSync(tmp))throw Error('Use a fresh output path')
const {draw}=await import(pathToFileURL(resolve(scene)).href)
async function* stream(){
  let index=0
  for(let frame=0;frame<frames;frame++){
    if(frame>=plan.shots[index].end)index++
    const shot=plan.shots[index]
    if(!(frame>=shot.start&&frame<shot.end))throw Error('Bad shot at '+frame)
    const rgba=await draw({frame,plan,shot,local:frame-shot.start})
    if(!ArrayBuffer.isView(rgba)||rgba.byteLength!==4*w*h)throw Error('Bad RGBA frame '+frame)
    yield Buffer.from(new Uint8Array(rgba.buffer,rgba.byteOffset,rgba.byteLength))
  }
}
const args=['-nostdin','-n','-v','error','-f','rawvideo','-pix_fmt','rgba','-s',w+'x'+h,'-r',String(fps),'-i','pipe:0']
const mux=tmp+'.mux.mp4'
args.push('-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',resolve(tmp))
const proc=spawn('ffmpeg',args,{stdio:['pipe','ignore','inherit']})
const done=once(proc,'close')
try{
  const [[exit]]=await Promise.all([done,pipeline(Readable.from(stream()),proc.stdin)])
  if(exit!==0)throw Error('Encoder exited '+exit)
  if(mix==='thu-v4'){
    execFileSync('python3',[helper,'mux',resolve(tmp),resolve(mux)],{stdio:'inherit'})
    renameSync(mux,out)
    rmSync(tmp)
  } else if(audio){
    execFileSync('ffmpeg',['-nostdin','-n','-v','error','-i',resolve(tmp),'-i',resolve(audio),'-map','0:v:0','-map','1:a:0','-c:v','copy','-af','apad=whole_dur='+frames/fps+',atrim=duration='+frames/fps,'-ar','48000','-c:a','aac','-b:a','128k','-movflags','+faststart',resolve(mux)],{stdio:'inherit'})
    renameSync(mux,out)
    rmSync(tmp)
  } else renameSync(tmp,out)
} catch(error){
  proc.kill()
  await done.catch(()=>{})
  rmSync(mux,{force:true})
  rmSync(tmp,{force:true})
  throw error
}
