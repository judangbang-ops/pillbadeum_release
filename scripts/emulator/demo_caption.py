"""Encode captioned demonstration clips and contact frames on the Actions runner."""
import json, os, subprocess
from pathlib import Path
out=Path(os.environ['DEMO_OUT']); rows=json.loads((out/'results.json').read_text())
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
files=[]
for row in rows:
    raw=out/row['file']
    if not raw.exists() or not raw.stat().st_size: continue
    title=out/(raw.stem+'.txt'); title.write_text(row['title']+'\n'+row['expected']+'\n'+('결과: 화면 이동 확인' if row['ok'] else '결과: 확인 실패'),encoding='utf-8')
    dest=out/(raw.stem+'-caption.mp4')
    filt=f"drawbox=x=0:y=0:w=iw:h=170:color=black@0.8:t=fill,drawtext=fontfile={font}:textfile={title}:fontcolor=white:fontsize=30:line_spacing=12:x=24:y=20"
    subprocess.run(['ffmpeg','-y','-i',str(raw),'-vf',filt,'-c:v','libx264','-preset','veryfast','-crf','27','-pix_fmt','yuv420p','-an','-movflags','+faststart',str(dest)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    subprocess.run(['ffmpeg','-y','-ss','2','-i',str(dest),'-frames:v','1',str(out/(raw.stem+'-frame.png'))],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    files.append(dest); raw.unlink()
if files:
    listing=out/'concat.txt'; listing.write_text(''.join(f"file '{p}'\n" for p in files))
    subprocess.run(['ffmpeg','-y','-f','concat','-safe','0','-i',str(listing),'-c','copy','-movflags','+faststart',str(out/'all-demo.mp4')],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
