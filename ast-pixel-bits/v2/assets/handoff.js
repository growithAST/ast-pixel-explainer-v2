// Both worlds use the same engine-local eye and target. The .228 scale
// and half-turn map the workshop model into the rear of the car.
import {ramp,mix} from './kit.js';
export const scale=.228;
export function worldPose(local){
 return local.map((v,i)=>i%3===0?-scale*v:i%3===1?.4+scale*v:-1.25-scale*v)
}
export function handoff(b){
 const k=ramp(11,24,b),arc=Math.sin(Math.PI*k);
 const local=[mix(-1.3/scale,2.7,k),mix(.98/scale,3.1,k)+1.37*arc,
              mix(3.05/scale,12,k)-1.45*arc,0,mix(.13/scale,.62,k),0];
 return {local,road:worldPose(local),blend:ramp(13.6,18.6,b)}
}
