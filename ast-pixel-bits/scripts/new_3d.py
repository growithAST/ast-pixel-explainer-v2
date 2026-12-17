"""Smooth style: make a film folder from v2/ (or --source) with its soundtrack. Never overwrites a folder.
  python3 new_3d.py DEST --audio soundtrack.m4a [--mode line|loop] [--name "My film"]
Then: storyboard.py DEST, the viewer's OK, render.py DEST."""
import argparse,json,shutil,subprocess,sys
from pathlib import Path
K=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument('dest',type=Path)
p.add_argument('--audio',type=Path,help="the viewer's own song, already cut to the film (else music is made in code)")
p.add_argument('--mood',default='',help='default music feel (python3 music.py --list)')
p.add_argument('--voice',type=Path,help='the viewer\'s recorded voice-over (the music ducks under it)')
p.add_argument('--voice-at',type=float,default=0.3,help='seconds into the film where the voice starts')
p.add_argument('--source',type=Path,default=K/'v2')
p.add_argument('--mode',choices=['line','loop'],default='line')
p.add_argument('--name',default='',help='film title (kept in film.json)')
a=p.parse_args()
f=json.loads((a.source/'film.json').read_text())
D=round(60*f['beats']/f['bpm'],6)
assert f['shots'][0][0]==0 and all(i[0]<j[0] for i,j in zip(f['shots'],f['shots'][1:]+[[f['beats']]]))
if a.audio is None:                      # default: our own music, made in code at the film's BPM (free to monetize)
    import sys, tempfile; sys.path.insert(0,str(K/'scripts')); import music
    nb=f['beats']; slow=f.get('slow',[16,40])
    lay=[('groove',slow[0]),('calm',slow[1]-slow[0])]+([('groove',nb-slow[1]+4)] if a.mode=='loop' else [('groove',nb-slow[1]-4),('end',4)])
    a.audio=Path(tempfile.mkdtemp())/'music.wav'
    music.make(a.audio,f['bpm'],a.mood or f.get('mood','retro'),lay,f.get('music_seed',1))
if a.voice:                              # voice-over: one mix, the music dips 8 dB under the voice
    import tempfile; tmp=Path(tempfile.mkdtemp())
    MD=D+(4*60/f['bpm'] if a.mode=='loop' else 0)      # loops keep the music tail (folded over the start below)
    cues=dict(duration=MD,lufs=-14,music=[{'src':str(a.audio.resolve()),'from':0,'to':MD,'fade_out':0 if a.mode=='loop' else 0.5,'db':-4}],
              sfx=[{'src':str(a.voice.resolve()),'at':a.voice_at,'db':0,'duck':8}])
    (tmp/'cues.json').write_text(json.dumps(cues)); subprocess.run([sys.executable,str(K/'scripts'/'mix.py'),str(tmp/'cues.json'),str(tmp/'mix.m4a')],check=True)
    a.audio=tmp/'mix.m4a'
length=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',a.audio]))
if length<D-.02: p.error('soundtrack too short')
if a.dest.exists(): p.error('choose a fresh edit folder')
f.update(DUR=D,mode=a.mode,title=a.name,fps=60)
d=a.dest
shutil.copytree(a.source,d)
for name in ['assets/fonts','assets/gsap.min.js','assets/three.module.js']:
 src=K/'template'/name
 (shutil.copytree if src.is_dir() else shutil.copy2)(src,d/name)
(d/'assets/audio').mkdir(exist_ok=True)
audio='assets/audio/soundtrack'+a.audio.suffix
import sys; sys.path.insert(0,str(K/'scripts'))
audio='assets/audio/soundtrack.m4a'
if f.get('impacts'):
    from impact_mix import mix
    mix(a.audio,d/audio,f)               # impacts on the beat + -14 LUFS
else:
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(a.audio),'-af','loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000','-c:a','aac','-b:a','256k',str(d/audio)],check=True)
if a.mode=='loop':                       # the music runs past the end: fold that tail over the start, so the loop has no seam
    L=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(d/audio)]))
    if L>D+0.3:
        tmp=d/'assets/audio/_tail.m4a'; (d/audio).rename(tmp)
        subprocess.run([sys.executable,str(K/'scripts'/'loop_audio.py'),str(tmp),str(d/audio),str(D),'--fade',str(round(min(1.0,L-D-0.05),3))],check=True); tmp.unlink()
(d/'film.json').write_text(json.dumps(f,indent=2))
h=d/'index.html'
h.write_text(h.read_text().replace('@DUR@',str(D)).replace('@AUDIO@',audio).replace('@FILM@',json.dumps(f)))
