"""Encode captioned demonstration clips and contact frames on the Actions runner."""
import json, os, subprocess
from pathlib import Path
out=Path(os.environ['DEMO_OUT']); rows=json.loads((out/'results.json').read_text())
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
files=[]
for row in rows:
    raw=out/row['file']
    if not raw.exists() or not raw.stat().st_size: continue
    lines=[row['title'], row['expected'], '결과: 화면 이동 확인' if row['ok'] else '결과: 확인 실패']
    titles=[]
    for i,line in enumerate(lines):
        path=out/(raw.stem+f'-line{i}.txt'); path.write_text(line,encoding='utf-8'); titles.append(path)
    dest=out/(raw.stem+'-caption.mp4')
    filt="fps=15,pad=iw:ih+180:0:180:black"+"".join(f",drawtext=fontfile={font}:textfile={path}:fontcolor=white:fontsize=30:x=24:y={20+i*48}" for i,path in enumerate(titles))
    subprocess.run(['ffmpeg','-y','-i',str(raw),'-vf',filt,'-c:v','libx264','-preset','veryfast','-crf','27','-pix_fmt','yuv420p','-video_track_timescale','90000','-an','-movflags','+faststart',str(dest)],check=True,stdout=subprocess.DEVNULL)
    duration=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',str(dest)],text=True))
    for label,seconds in [('start',1),('middle',duration/2),('end',max(1,duration-1))]:
        subprocess.run(['ffmpeg','-y','-ss',str(seconds),'-i',str(dest),'-frames:v','1',str(out/(raw.stem+'-'+label+'.png'))],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

    files.append(dest); raw.unlink()
if files:
    listing=out/'concat.txt'; listing.write_text(''.join(f"file '{p}'\n" for p in files))
    subprocess.run(['ffmpeg','-y','-f','concat','-safe','0','-i',str(listing),'-c','copy','-movflags','+faststart',str(out/'all-demo.mp4')],check=True,stdout=subprocess.DEVNULL)
