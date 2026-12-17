import * as T from './three.module.js';
import {group,drum,box,mesh,tau} from './kit.js';
const silver=0xc6d5ea,steel=0x687b9a,iron=0x36435e,dark=0x192338,gold=0xffaa35;
export function engine(parent){
 const root=group(parent), shaft=group(root),parts=[];
 // Offset throws, paired cheeks and main bearings along the X axis.
 box(root,iron,0,.74,-.46,4.2,2.1,.13,true);
 for(let i=0;i<=4;i++){
  const x=i-2;
  drum(root,steel,x,0,0,.17,.32,'x',true);
  drum(shaft,silver,x,0,0,.103,.66,'x');
  box(root,steel,x,1.19,-.21,.09,.99,.53,true);
  drum(root,gold,x,1.76,-.04,.056,.1,'y',true,6)
 }
 for(const side of [-1,1]){
  drum(shaft,iron,2.22*side,0,0,.55,.14,'x',true);
  drum(shaft,silver,2.31*side,0,0,.39,.06,'x',true);
  drum(shaft,gold,2.37*side,0,0,.14,.12,'x',true,6);
  for(let j=0;j<18;j++){
   const t=tau*j/18;
   box(shaft,steel,2.22*side,.55*Math.cos(t),.55*Math.sin(t),.13,.09,.09).rotation.x=t;
   if(j%3===0)drum(shaft,dark,2.35*side,.27*Math.cos(t),.27*Math.sin(t),.044,.04,'x',false,6)
  }
 }
 for(let i=0;i<4;i++){
  const x=i-1.5, phase=[0,1.5,.5,1][i],crank=group(shaft,x);
  crank.rotation.x=-phase*tau;
  drum(crank,silver,0,.30,0,.115,.44,'x',true);
  for(const s of [-1,1]){
   box(crank,steel,s*.22,.04,0,.15,.78,.24,true);
   drum(crank,iron,s*.22,-.26,0,.226,.16,'x',true);
   drum(crank,steel,s*.22,.30,0,.14,.15,'x',true)
  }
  const rod=group(root,x),p=group(root,x);
  box(rod,0xd78a38,0,.515,0,.145,1.03,.125,true);
  box(rod,0xffd975,0,.515,.068,.06,.74,.014);
  drum(rod,gold,0,0,0,.164,.225,'x',true);
  drum(p,silver,0,.047,0,.388,.394,'y',true);
  drum(p,steel,0,-.128,0,.39,.048);
  for(let j=0;j<3;j++)drum(p,dark,0,.205-j*.048,0,.394,.019);
  drum(p,iron,0,0,0,.079,.795,'x',true);
  drum(p,steel,0,0,0,.05,.80,'x');
  mesh(root,new T.CylinderGeometry(.425,.425,.99,24,1,true,Math.PI/2,Math.PI),
    new T.MeshToonMaterial({color:steel,side:T.DoubleSide}),x,1.19,0,true);
  const fuel=new T.MeshBasicMaterial({transparent:true,depthWrite:false});
  const gas=drum(root,fuel,x,1,0,.38,1);
  const valves=[-1,1].map(s=>{
   const v=group(root,x+s*.218,1.7,0);
   drum(v,silver,0,.155,0,.026,.33);
   drum(v,s<0?0x53cdff:0xf08056,0,0,0,.145,.043,'y',true);
   for(let k=0;k<5;k++)drum(v,steel,0,.15+k*.035,0,.064,.018);
   return v
  });
  drum(root,0xf9efcf,x,1.826,0,.052,.27,'y',true,6);
  const flash=mesh(root,new T.IcosahedronGeometry(.1,1),new T.MeshBasicMaterial({color:0xfffac5}),x,1.65,0);
  parts.push({phase,p,rod,gas,fuel,valves,flash})
 }
 function update(revs){
  shaft.rotation.x=revs*tau;
  for(const {phase,p,rod,gas,fuel,valves,flash} of parts){
   const q=((revs-phase)%2+2)%2,z=.3*Math.sin(tau*q),y=.3*Math.cos(tau*q);
   const pin=y+Math.sqrt(1.03**2-z*z);
   p.position.y=pin;rod.position.set(p.position.x,y,z);rod.rotation.x=-Math.asin(z/1.03);
   const h=1.7-pin-.246;gas.scale.y=h;gas.position.y=1.7-h/2;
   fuel.color.setHex(q<.09?0xffd344:q<.5?0xff6321:q<1?0x9facca:0x36c9ff);
   fuel.opacity=q<.5?.91-q*1.1:q<1?.26:.44;
   flash.visible=q<.11;flash.scale.set(2.6,.45,2.6);
   valves.forEach((v,i)=>{const k=q-(i===0?1:.5);v.position.y=1.71-(k>0&&k<.5?.148*Math.sin(tau*k):0)})
  }
 }
 return {root,update,parts,shaft}
}
