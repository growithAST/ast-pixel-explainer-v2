import {handoff,scale} from './handoff.js';
import {pixelFlow} from './flow.js';
import * as T from './three.module.js';
import {group,box,light,mix,ramp} from './kit.js';
import {circuit} from './track.js';
import {engine} from './engine.js';
const F=window.FILM,loop=F.mode==='loop',B=60/F.bpm;
const renderer=new T.WebGLRenderer({antialias:false,preserveDrawingBuffer:true});
renderer.setSize(F.width,F.width*16/9,false);renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFShadowMap;
const cam=new T.PerspectiveCamera(40,9/16,.012,340),road=new T.Scene(),shop=new T.Scene();
light(road,4);light(shop,3.8);
const {car,wheels,carXray,WR,tile,trim}=circuit(road);
const motor=engine(shop),flow=pixelFlow(motor);
shop.background=new T.Color(0x101624);shop.fog=new T.FogExp2(0x101624,.034);
box(shop,0x232e45,0,-.76,0,80,.1,80);
const grid=new T.GridHelper(64,64,0x111928,0x111928);grid.position.y=-.705;shop.add(grid);
for(let i=-12;i<=12;i++){
 box(shop,0x283348,i*1.5,2,-6,.22,6,.25);
 box(shop,0x516787,i*1.5,3.6,-5.85,.08,1.9,.08)
}
const ctx=document.querySelector('#frame').getContext('2d');
function text(s,y,size=38,color='#fff',x=540){
 ctx.font=size+'px pixel';ctx.textAlign='center';ctx.lineJoin='round';ctx.lineWidth=size*.19;
 ctx.strokeStyle='#0c1527';ctx.fillStyle=color;ctx.strokeText(s,x,y);ctx.fillText(s,x,y)
}
const amber='#ffc04d';
function caption(a,b){text(a,303);text(b,375,40,amber)}
function tag(o,s,dx,dy){
 const p=o.getWorldPosition(new T.Vector3()).project(cam),x=(1+p.x)*540,y=(1-p.y)*960;
 const tx=Math.max(120+s.length*11,Math.min(960-s.length*11,x+dx)),ty=y+dy;
 ctx.strokeStyle='#fff';ctx.lineWidth=3;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(tx,ty+12);ctx.stroke();
 ctx.fillStyle=amber;ctx.fillRect(x-7,y-7,14,14);text(s,ty,22,amber,tx)
}
function view(x,y,z,tx,ty,tz){cam.position.set(x,y,z);cam.lookAt(tx,ty,tz)}
function path(keys,b){
 const i=keys.findIndex(k=>k[0]>=b);
 if(i<=0)return view(...(i===0?keys[0]:keys.at(-1)).slice(1));
 const a=keys[i-1],c=keys[i],k=ramp(a[0],c[0],b);
 view(...a.slice(1).map((v,j)=>mix(v,c[j+1],k)))
}
const open=[4.7,1.19,9.35,0,.78,.12];
const intro=[[0,...open],[4,9.8,2.25,6.9,0,.66,0],[8,10.4,3.6,-4.8,0,.53,-.6],[11,1.3,1.38,-4.3,0,.53,-1.25],[16,.52,.82,-2.39,0,.56,-1.25]];
const outro=[[48,.52,.82,-2.39,0,.56,-1.25],[52,2.9,1.86,-5.9,0,.6,-1.25],[55,4.2,1.25,-7.6,0,.62,0],[60,...(loop?[13.5,2.5,0,0,.62,0]:[1.42,.67,-7.7,0,.7,0])],[64,...(loop?open:[.6,.55,-7,0,.85,0])]];
export function draw(t){
 const b=Math.min(F.beats,t/B),inside=b>=16&&b<48;
 const distance=960*b/F.beats;
 tile.position.z=-(distance%120);
 car.position.z=loop?0:Math.pow(Math.max(0,b-57),2)*1.48;
 wheels.forEach(w=>w.rotation.x=loop?Math.round(960/(WR*2*Math.PI))*2*Math.PI*b/F.beats:distance/WR);
 const xray=ramp(6.4,8.7,b)*(1-ramp(51,55,b));
 carXray(xray);trim.visible=xray<.25;
 const revs=b<16?(b-16)*.25-10*Math.max(0,14-b)**2:b<32?(b-16)*.25:b<40?4+(b-32)*.5:8+(b-40)*B*13.333333+Math.max(0,b-48)*B*86.666667;
 motor.update(revs);flow(revs,b);
 const join=b>=11&&b<24?handoff(b):null;
 const blend=join?join.blend:Number(inside);
 ctx.imageSmoothingEnabled=false;ctx.globalAlpha=1;
 if(blend<1){
  car.add(motor.root);motor.root.scale.setScalar(scale);motor.root.position.set(0,.4,-1.25);motor.root.rotation.y=Math.PI;
  motor.root.visible=xray>.01;
  if(join)view(...join.road);else path(b<16?intro:outro,b);
  renderer.render(road,cam);ctx.drawImage(renderer.domElement,0,0,1080,1920)
 }
 if(blend>0){
  shop.add(motor.root);motor.root.scale.setScalar(1);motor.root.position.set(0,0,0);motor.root.rotation.y=0;
  motor.root.visible=true;
  if(join)view(...join.local);
  else if(b<32)path([[24,-2.1,1.46,4.85,-1.5,1.08,0],[32,-.7,2,5.1,-1.5,1.08,0]],b);
  else if(b<40)path([[32,-5,5,10.6,0,.7,0],[40,4,3,11.7,0,.7,0]],b);
  else path([[40,4.6,.55,6.5,.3,.28,0],[48,6.7,4.3,9,0,.64,0]],b);
  renderer.render(shop,cam);ctx.globalAlpha=blend;
  ctx.drawImage(renderer.domElement,0,0,1080,1920);ctx.globalAlpha=1
 }
 if(b<6.4)caption('HOW DO CAR','PISTONS WORK?');
 else if(b<11)caption('INSIDE THE CAR','FOUR CYLINDERS');
 else if(b<16){ctx.globalAlpha=1-ramp(14.3,15.9,b);caption('LET\'S SLOW','THAT DOWN');ctx.globalAlpha=1}
 else if(b<24){
  ctx.globalAlpha=ramp(16,17.25,b);caption('FOUR PISTONS','ONE CRANKSHAFT');
  ctx.globalAlpha=ramp(17.1,18.9,b);tag(motor.parts[0].p,'PISTON',-50,-310);tag(motor.shaft,'CRANKSHAFT',135,291);ctx.globalAlpha=1
 }else if(b<32){
  const j=Math.floor((b-24)/2);
  caption(['POWER','EXHAUST','INTAKE','COMPRESSION'][j],['GAS PUSHES DOWN','BURNT GAS OUT','FRESH MIX IN','MIX SQUEEZED'][j]);
  text('CYLINDER 1',1670,27)
 }else if(b<40){
  caption('FIRING ORDER','ONE AT A TIME');
  [1,3,4,2].forEach((n,i)=>text(''+n,1500,i===Math.floor(b)%4?76:46,i===Math.floor(b)%4?amber:'#fff',300+i*160))
 }else if(b<48){caption('THE RODS TURN','THE CRANKSHAFT');text('IDLE   800 RPM',1530,29)}
 else if(b<55)caption('BACK AT','FULL SPEED');
 else if(b<62){caption('AT 6,000 RPM','200 BANGS / SEC')}
}
