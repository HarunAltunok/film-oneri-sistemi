from pathlib import Path
import os, subprocess, concurrent.futures, json
dest=Path(os.environ['R'])
cuts=[
('kesif','The Matrix · 1999',255.84,6.56),
('kayit','A Beautiful Mind · 2001',109.1,4.5),
('uzay','Inception · 2010',56,10),
('acilis','Interstellar · 2014',82.12,5.3),
('aglar','Oppenheimer · 2023',6.55,4.9),
('yol','Pulp Fiction · 1994',164,10),
('zaman','Tenet · 2020',84.45,4.4),
('son','The Truman Show · 1998',49.5,8.7),
('egitim','Whiplash · 2014',185,6.35)]
def encode(pair):
 f,(key,title,start,length)=pair
 wh='1280:720' if key=='son' else '1920:1080'
 crop='crop=1440:810:300:120,' if key=='yol' else ''
 filters=f'[0:v:0]setpts=(PTS-STARTPTS)*{10/length},fps=24,{crop}scale={wh}:force_original_aspect_ratio=increase,crop={wh},setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=0.5,trim=end_frame=240,settb=1/24,setpts=N'
 if key=='kesif':
  # İlk elde iki renk okunana kadar yavaşla, ardından gözlükteki yansımaya dön.
  filters=filters.replace(f'(PTS-STARTPTS)*{10/length}',"min((PTS-STARTPTS)*3.6\\,5.04/TB+(PTS-STARTPTS-1.4/TB)*0.97)")
 if key!='uzay':
  filters+=' ,split=2[a][b];[a]trim=start_frame=24,setpts=PTS-STARTPTS[rest];[b]trim=end_frame=24,setpts=PTS-STARTPTS[head];[rest][head]xfade=transition=fade:duration=1:offset=8,format=yuv420p'
 subprocess.run(['ffmpeg','-y','-v','error','-ss',str(start),'-t',str(length),'-threads','3','-i',str(f),'-filter_complex_threads','2','-filter_complex',filters+'[v]','-map','[v]',*'-an -map_metadata -1 -c:v libx264 -crf 21 -maxrate 2800k -bufsize 4200k -threads 4 -preset veryfast -movflags +faststart'.split(),str(dest/(key+'.mp4'))],check=True)
 return dict(key=key,label=title,kind='signal' if key=='uzay' else 'loop',start=start,length=length,source=f.name)
with concurrent.futures.ThreadPoolExecutor(2) as pool:
 plan=list(pool.map(encode,zip([next(Path('PerdeVideolar').glob(label.split(' · ')[0]+'*.mp4')) for _,label,*_ in cuts],cuts,strict=True)))
(dest/'reels.json').write_text(json.dumps(plan,ensure_ascii=False))
