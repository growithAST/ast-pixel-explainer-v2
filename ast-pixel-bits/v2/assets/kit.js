import * as T from './three.module.js';
export const tau=Math.PI*2, mix=(a,b,k)=>a+(b-a)*k;
export function ramp(a,b,v){let k=Math.max(0,Math.min(1,(v-a)/(b-a)));return k*k*(3-2*k)}
const bands=new T.DataTexture(new Uint8Array([35,105,175,242]),4,1,T.RedFormat);
bands.needsUpdate=true;bands.magFilter=bands.minFilter=T.NearestFilter;
const paints=new Map();
export function paint(c){
 if(typeof c!=='number')return c;
 if(!paints.has(c))paints.set(c,new T.MeshToonMaterial({color:c,gradientMap:bands}));
 return paints.get(c)
}
export function group(p,x=0,y=0,z=0){const o=new T.Group();p.add(o);o.position.set(x,y,z);return o}
const ink=new T.LineBasicMaterial({color:0x101827});
export function mesh(p,g,c,x,y,z,edge=false){
 const o=new T.Mesh(g,paint(c));o.position.set(x,y,z);p.add(o);
 o.castShadow=o.receiveShadow=!o.material.transparent;
 if(edge)o.add(new T.LineSegments(new T.EdgesGeometry(g,32),ink));
 return o
}
export const box=(p,c,x,y,z,w,h,d,e)=>mesh(p,new T.BoxGeometry(w,h,d),c,x,y,z,e);
export function drum(p,c,x,y,z,r,h,axis='y',e=false,n=24){
 const g=new T.CylinderGeometry(r,r,h,n);
 if(axis==='x')g.rotateZ(tau/4);if(axis==='z')g.rotateX(tau/4);
 return mesh(p,g,c,x,y,z,e)
}
export function light(scene,range){
 scene.add(new T.HemisphereLight(0xe1eeff,0xb9a3af,1.32));
 const key=new T.DirectionalLight(0xfff3dc,2.15);key.position.set(-4,7,3);scene.add(key);
 key.castShadow=true;key.shadow.mapSize.set(1024,1024);key.shadow.normalBias=.009;
 Object.assign(key.shadow.camera,{left:-range,right:range,top:range,bottom:-range,near:.1,far:24});
 key.shadow.camera.updateProjectionMatrix();
 const rim=new T.DirectionalLight(0x86beff,1.6);rim.position.set(2,3,-5);scene.add(rim)
}
