// Escalator, Smooth style: where do escalator steps go? One continuous camera around the shared escalator rig (escalator.js).
import * as T from './three.module.js';
import {box,light,mix,ramp,paint} from './kit.js';
import {escalator} from './escalator.js';
const F=window.FILM,B=60/F.bpm,loop=F.mode==='loop';
const renderer=new T.WebGLRenderer({antialias:false,preserveDrawingBuffer:true});
renderer.setSize(F.width,F.width*16/9,false);renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFShadowMap;
const cam=new T.PerspectiveCamera(40,9/16,.02,400),scene=new T.Scene();
scene.background=new T.Color(0x9cc9ea);scene.fog=new T.Fog(0x9cc9ea,22,70);
light(scene,7);
// ---------- the station: tiled plaza, back wall with windows, pillars, a canopy over the top landing ----------
box(scene,0xc9ccd6,0,-.05,0,90,.1,90);
const tiles=new T.GridHelper(90,60,0xaab0c0,0xaab0c0);tiles.position.y=.002;scene.add(tiles);
box(scene,0x6f7fa8,0,4,-6.5,60,8,.4);
for(let i=-9;i<=9;i++){box(scene,0xdfe8f5,i*3,4.6,-6.25,1.8,1.6,.1);box(scene,0xdfe8f5,i*3,2.3,-6.25,1.8,1.6,.1)}
[-7.5,7.5].forEach(x=>[-4,4].forEach(z=>box(scene,0xe8dcb4,x,2.5,z,.5,5,.5,true)));
box(scene,0x3d55c8,4.4,5.2,0,4.6,.25,3.4,true);                       // canopy over the top landing
// ---------- the escalator ----------
const esc=escalator(T,c=>paint(c));scene.add(esc.root);
const U=esc.U;esc.root.position.y=esc.dims.FLOOR*U;
esc.root.updateMatrixWorld(true);
const L=(x,y,z)=>esc.root.localToWorld(new T.Vector3(x,y,z));
// ---------- camera: one Catmull-Rom path through keys in the rig's units (y up), never stops ----------
const KEYS=[
 [0,[-170,10,230],[0,-10,0],40],[6,[-80,0,190],[-5,-12,0],40],[12,[0,-14,330],[0,-14,0],38],
 [20,[-40,-30,120],[10,-24,0],48],[26,[20,30,120],[58,10,0],40],[34,[90,40,150],[30,0,0],44],
 [40,[-80,-18,95],[-50,-32,0],40],[46,[-20,4,95],[-30,-20,0],40],[52,[20,60,100],[55,30,0],40],
 [58,[-200,90,260],[0,0,0],40],[64,loop?[-170,10,230]:[-250,115,290],loop?[0,-10,0]:[0,4,0],40]];
KEYS.forEach(k=>{k[1][1]+=14;k[2][1]+=14});   // aim a little higher: the escalator sits mid-frame, not above an empty floor
const FAR=1.7;KEYS.forEach(k=>{k[1]=k[1].map((v,j)=>k[2][j]+(v-k[2][j])*FAR)});   // pull every key back along its view line
const pc=new T.CatmullRomCurve3(KEYS.map(k=>L(...k[1])),false,'centripetal'),tc=new T.CatmullRomCurve3(KEYS.map(k=>L(...k[2])),false,'centripetal');
function camAt(b){
 let i=0;while(i<KEYS.length-2&&KEYS[i+1][0]<=b)i++;
 const a=KEYS[i],c=KEYS[i+1],u=Math.min(1,Math.max(0,(b-a[0])/(c[0]-a[0])));
 const e=u*u*(3-2*u)*.35+u*.65, s=(i+e)/(KEYS.length-1);                 // mostly linear: the camera keeps moving through every key
 cam.position.copy(pc.getPoint(s));cam.fov=mix(a[3],c[3],e);cam.updateProjectionMatrix();cam.lookAt(tc.getPoint(s));
}
// ---------- 2D overlay ----------
const ctx=document.querySelector('#frame').getContext('2d');
function text(s,y,size=38,color='#fff',x=540){
 ctx.font=size+'px pixel';ctx.textAlign='center';ctx.lineJoin='round';ctx.lineWidth=size*.19;
 ctx.strokeStyle='#0c1527';ctx.fillStyle=color;ctx.strokeText(s,x,y);ctx.fillText(s,x,y)
}
const amber='#ffc04d';
function caption(a,b2){text(a,303);text(b2,375,40,amber)}
function tag(o,s,dx,dy){
 const p=o.getWorldPosition(new T.Vector3()).project(cam),x=(1+p.x)*540,y=(1-p.y)*960;
 const tx=Math.max(120+s.length*11,Math.min(960-s.length*11,x+dx)),ty=y+dy;
 ctx.strokeStyle='#fff';ctx.lineWidth=3;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(tx,ty+12);ctx.stroke();
 ctx.fillStyle=amber;ctx.fillRect(x-7,y-7,14,14);text(s,ty,22,amber,tx)
}
const CAP=[[0,'WHERE DO','ESCALATOR STEPS GO?'],[6,'THE STEPS YOU USE','ARE HALF THE LOOP'],[12,'MORE THAN HALF','ARE HIDDEN'],
 [20,'THEY RIDE BACK','UPSIDE DOWN'],[26,'A MOTOR AT THE TOP','TURNS THE SPROCKET'],[34,'STEP CHAINS PULL','THE WHOLE LOOP'],
 [40,'TWO WHEEL PAIRS','ON TWO TRACKS'],[46,'TRACKS SPLIT:','PLATE TO STAIR'],[52,'TRACKS MEET:','FLAT AT THE TOP'],[58,'0.5 M A SECOND','75 STEPS A MINUTE']];
const STEPS_PER_S=75/60;
export function draw(t){
 const b=Math.min(F.beats,t/B);
 // loop: the chain moves a whole number of step spacings so the last frame is the first
 const total=F.DUR*STEPS_PER_S*esc.PITCH, k=loop?Math.round(total/(esc.LEN/esc.NSTEP))*(esc.LEN/esc.NSTEP)/total:1;
 esc.setXray(ramp(6,10,b)*(1-ramp(56,60,b)));
 esc.update(t*STEPS_PER_S*esc.PITCH*k,{hidden:ramp(12,14,b)*(1-ramp(25,27,b)),tracks:ramp(40,42,b)*(1-ramp(57,59,b))});
 camAt(b);
 renderer.render(scene,cam);
 ctx.imageSmoothingEnabled=false;ctx.globalAlpha=1;ctx.drawImage(renderer.domElement,0,0,1080,1920);
 // captions: fade the old line out before the new one comes in
 let i=0;while(i<CAP.length-1&&CAP[i+1][0]<=b)i++;
 const c=CAP[i],next=i+1<CAP.length?CAP[i+1][0]:F.beats+1;
 ctx.globalAlpha=(c[0]===0?1:ramp(c[0]+.1,c[0]+.9,b))*(1-ramp(next-.8,next-.1,b));
 caption(c[1],c[2]);
 const tg=(a,z,f)=>{ctx.globalAlpha=ramp(a+.6,a+1.6,b)*(1-ramp(z-1,z-.2,b));if(ctx.globalAlpha>0)f()};
 tg(12,20,()=>{tag(esc.tags.retStep,'HIDDEN STEPS',60,260);tag(esc.tags.topStep,'STEPS YOU USE',-40,-240)});
 tg(26,34,()=>{tag(esc.tags.motor,'MOTOR',-60,280);tag(esc.tags.sprocket,'SPROCKET',60,-260)});
 tg(40,52,()=>{tag(esc.tags.chainTrack,'CHAIN TRACK',80,300);tag(esc.tags.trailerTrack,'TRAILER TRACK',-40,-300)});
 tg(52,58,()=>tag(esc.tags.comb,'COMB PLATE',-60,-260));
 ctx.globalAlpha=1
}
