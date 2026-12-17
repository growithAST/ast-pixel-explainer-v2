"""Layer local impact cues over an untouched base mix. Input cue positions are in beats."""
from pathlib import Path
import subprocess, math, random, array, sys, json
def mix(src,dst,f):
    sr=48000
    samples=array.array('f',[0])*round(sr*f['DUR'])
    rng=random.Random(381)
    for beat,kind,strength in f['impacts']:
        start=round(beat*60/f['bpm']*sr)
        last=0.
        for j in range(min(int(.39*sr),len(samples)-start)):
            t=j/sr
            n=rng.uniform(-1,1)
            last=.78*last+.22*n
            if kind=='blast':
                # Pitch falls from 190 Hz to 59 Hz. Short noise front and granular tail.
                body=math.sin(math.tau*(59*t+3.93*(1-math.exp(-t/.03))))
                tail=(1 if (j//270)%5 in (0,2) else .14)
                y=.27*body*math.exp(-24*t)+.18*n*math.exp(-99*t)+.24*last*tail*math.exp(-13*t)
            elif kind in ('in','out'):
                u=t/.39
                y=.21*last*math.sin(math.pi*u)**1.4*(u if kind=='in' else 1-u)
            else: raise ValueError(kind)
            samples[start+j]+=strength*y*min(1,j/40)*min(1,(.39-t)*100)
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(src),'-f','f32le','-ar',str(sr),'-ac','1','-i','pipe:0',
      '-filter_complex','[1:a]pan=stereo|c0=c0|c1=c0[fx];[0:a][fx]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.81:level=false:latency=1,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000',
      '-c:a','aac','-b:a','256k',str(dst)],input=samples.tobytes(),check=True)
if __name__=='__main__':
    mix(sys.argv[1],sys.argv[2],json.loads(Path(sys.argv[3]).read_text()))
