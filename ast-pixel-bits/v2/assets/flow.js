// One instanced draw for all cylinders. Coordinates follow the moving engine.
import * as T from './three.module.js';
import {tau,ramp} from './kit.js';
const fract=v=>v-Math.floor(v);
const rand=i=>fract(Math.sin(i*81.277+17.35)*41351.539);
const fire=[0xff5a15,0xff9820,0xffda42,0xfff5b3,0xffffff];
const air=[0x168cff,0x33eaff,0xbffaff,0xffffff];
const smoke=[0x8699b8,0xcfd8ea,0xff9956,0xffca84];

export function pixelFlow(motor){
 const batch=new T.InstancedMesh(new T.BoxGeometry(),new T.MeshBasicMaterial(),640);
 batch.frustumCulled=false;batch.instanceMatrix.setUsage(T.DynamicDrawUsage);
 motor.root.add(batch);
 const d=new T.Object3D(),color=new T.Color();
 function block(x,y,z,size,c){
  if(size<.007)return;
  d.position.set(x,y,z);d.scale.setScalar(size);d.updateMatrix();
  batch.setMatrixAt(batch.count,d.matrix);batch.setColorAt(batch.count++,color.setHex(c))
 }
 return function update(revs,b){
  batch.count=0;
  // At real speed individual flashes would strobe. Keep the existing gas glow.
  if(b<15||b>=40){batch.visible=false;return}
  batch.visible=true;
  for(const [i,{phase,p}] of motor.parts.entries()){
   const q=fract((revs-phase)/2)*2, x=p.position.x;
   const top=p.position.y+.246,h=1.7-top;
   const focus=ramp(15,16,b)*(b>=24&&b<32&&i!==0?.44:1);
   // Intake port on left, hot exhaust on right. Flow bends at the valve.
   const intake=q>=1&&q<1.5, exhaust=q>=.5&&q<1;
   if(intake||exhaust){
    const s=intake?-1:1,u=(q%.5)*2,colors=intake?air:smoke;
    for(let j=0;j<42;j++){
     const a=rand(j+43*i),k=fract(a+u*1.65),v=intake?1-k:k;
     const out=ramp(.47,1,v),inside=1-ramp(0,.5,v);
     const y=v<.5?1.68-h*(.10+.76*inside):1.68+.44*(v-.5)*2;
     const dx=s*(.22+out*.38)+inside*(rand(j+5)-.65)*.48;
     const size=(.028+.054*rand(j+75))*Math.sin(Math.PI*k)**.45*Math.sin(Math.PI*u)**.42;
     block(x+dx+(a-.5)*(.13+out*.15),y,.22+rand(j+19)*.16,size*focus,colors[j%4])
    }
   }
   // Trapped mixture compresses with the crown, then the flame fills the bore.
   if(q>=1.5||q<.5){
    const hot=q<.5,colors=hot?fire:air;
    for(let j=0;j<30;j++){
     const a=rand(j+20)*tau+q*3,r=.32*Math.sqrt(rand(j+56));
     block(x+r*Math.cos(a),top+h*(.14+.72*rand(j+33)),.16+.16*Math.sin(a),
      (.029+.045*rand(j+7))*focus*(hot?1-q:.78),colors[j%colors.length])
    }
   }
   // A short white core, expanding broken ring and trailing embers in the cutaway plane.
   if(q<.26){
    const u=q/.26;
    for(let j=0;j<78;j++){
     const a=tau*(j/78+.025*rand(j)),v=Math.max(0,(u-.09*rand(j+5))*1.1);
     const r=(.07+(1-(1-v)**3))*(j%3===0?.62:.24+.67*rand(j+16));
     const size=(.046+.071*rand(j+71))*(1-v)**.85*focus;
     const c=fire[Math.min(4,Math.max(0,Math.floor(5.1-v*6-rand(j+12)*3.1)))];
     block(x+Math.cos(a)*r,1.63+Math.sin(a)*r*.78-v*v*.32,.41+.34*rand(j+50)*v,size,c)
    }
   }
  }
  batch.instanceMatrix.needsUpdate=true;
  if(batch.instanceColor)batch.instanceColor.needsUpdate=true
 }
}
