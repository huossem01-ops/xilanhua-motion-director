import {punch, advance, land} from './motion.mjs'
import assert from 'node:assert/strict';
import {accent, cuts, indexAt, conveyor, pullback, drag} from '../assets/motion.mjs';
const edges = cuts(83,143,16);
assert.equal(edges.at(-1),143);
assert.equal(indexAt(143,edges),-1);
assert.equal(indexAt(82,edges),-1);
for (let i=0;i<16;i++) assert.equal(indexAt(edges[i],edges),i);
assert.throws(()=>cuts(0,4,5));
for (const fps of [24,30,60]) {
  const value = f=>accent(f,100,fps);
  const deltas = Array.from({length:21},(_,i)=>value(90+i)-value(89+i));
  assert.equal(deltas.indexOf(Math.max(...deltas)),10);
  assert.equal(conveyor(200,[15,33,60],fps),3);
}
assert.equal(conveyor(14,[10]),1.055);
for (let corner=0;corner<4;corner++) {
  const sample = f=>drag(f,{box:[50,40,200,100],at:10,duration:6,corner});
  assert.equal(sample(5).opacity,0);
  assert.equal(sample(9).clip[2],0);
  assert.deepEqual(sample(16).clip,[50,40,200,100]);
  assert.equal(sample(27).opacity,0);
  const {clip:[x,y,w,h],tip} = sample(12);
  assert.deepEqual(tip,[corner&1?x:x+w,corner&2?y:y+h]);
}
assert.equal(pullback(5,[[0,0],[10,1]],1,.25),.5);

for(const fps of [24,30,60]){
  const keys=[[20,100],[40,300],[60,0]]
  assert.equal(advance(20,0,keys,fps),72)
  assert.equal(advance(40,0,keys,fps),244)
  assert.equal(advance(80,0,keys,fps,.04),0)
  assert.equal(land(40,40,fps).lift,0)
  assert.ok(land(39,40,fps).lift>0)
}
assert.deepEqual([19,20,21].map(f=>punch(f,20)),[.17,.72,.92])
assert.equal(punch(22,20,30,.035),1.035)
assert.equal(punch(26,20,30,.035),1)
assert.throws(()=>advance(5,0,[[5,10],[5,20]]))
assert.throws(()=>punch(1,10,30,1))
console.log('Motion checks passed');
