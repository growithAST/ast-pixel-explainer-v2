import * as T from './three.module.js';
import {group,box,mesh,paint} from './kit.js';
import {makeCar} from './car.js';
export function circuit(scene){
 const model=makeCar(scene);
 scene.background=new T.Color(0x539bec);scene.fog=new T.FogExp2(0xc2e5ff,.012);
 const road=box(scene,0x535a69,0,-.05,0,10,.1,390);
 box(scene,0x5d9c42,0,-.14,0,340,.2,390);
 const rng=i=>{const q=Math.sin(i*235.4)*12374;return q-Math.floor(q)};
 const tile=group(scene);
 const cubes=[],leaves=[],clouds=[];
 for(const s of [-1,1]){
  box(scene,0xffffff,s*4.9,.001,0,.14,.01,390);
  for(let j=0;j<3;j++)box(scene,0xcad5e0,s*7,.25+j*.23,0,.14,.2,390);
  for(let j=0;j<180;j++){
   const r=j%60;
   if(j%12===0)leaves.push([s*55,-4,j*2-180,30,17+13*rng(r),30,0x6686a2]);
   leaves.push([s*(18+rng(r)*7),2,j*2-180,6,3+3*rng(r+22),3,0x286243]);
   for(let k=0;k<4;k++)cubes.push([s*(7.9+rng(r+k)*2),.15,j*2-180+k*.5,.32,.3+rng(r-k)*.3,.25,k%2?0x659e39:0x89be42]);
   const z=j*2-180;
   cubes.push([s*5.45,0,z,.94,.06,2,j%2?0xffffff:0xe83832]);
   cubes.push([s*7.1,.45,z,.2,1,.16,0x283648]);
   cubes.push([s*(1+rng(j%60)*3),.008,z,.04,.01,1.5,0x616774]);
   cubes.push([s*(6+rng(j%60)*2),.005,z,.35,.01,1.4,0x82b64c]);
   if(j%6===0)cubes.push([s*2,.01,z,.12,.01,4,0xffffff]);
   if(j%3)continue;
   const seed=(j%60)+s*25,x=s*(10+5*rng(seed)),h=3+4*rng(seed+5);
   cubes.push([x,h*.45,z,.55,h,.48,0x513637]);
   for(let k=0;k<16;k++)leaves.push([x+4*rng(seed+k)-2,h+rng(seed-k)*2,z+4*rng(seed+k*2)-2,1.85,1.72,1.84,[0x215c43,0x368145,0x6fb64a][k%3]])
  }
  for(let j=0;j<15;j++){
   const a=j*2.4,h=14+12*rng(j);
   for(let k=0;k<5;k++)clouds.push([75*Math.cos(a)+k*4,h+4*rng(j+k),75*Math.sin(a),8,3,5,0xf8fbff])
  }
 }
 for(const [arr,geo] of [[cubes,new T.BoxGeometry()],[leaves,new T.IcosahedronGeometry(1,0)],[clouds,new T.IcosahedronGeometry(1,1)]]){
  const o=new T.InstancedMesh(geo,paint(0xffffff),arr.length),d=new T.Object3D();
  arr.forEach(([x,y,z,w,h,l,c],i)=>{d.position.set(x,y,z);d.scale.set(w,h,l);d.updateMatrix();o.setMatrixAt(i,d.matrix);o.setColorAt(i,new T.Color(c))});
  (arr===clouds?scene:tile).add(o)
 }
 // Front splitter, rear wing supports and floating brake discs.
 const {car,wheels}=model;
 const trim=group(car);
 box(trim,0x121925,0,.30,2.29,1.52,.075,.18,true);
 for(const s of [-1,1]){
  box(trim,0x1c2437,s*.48,.89,-2.18,.05,.21,.09);
  box(trim,0x1a2533,s*.956,.19,0,.085,.105,1.94);
  box(trim,0x1a2036,s*.985,.49,-.72,.026,.28,.34,true).rotation.x=-.32
 }
 return {...model,tile,trim}
}
