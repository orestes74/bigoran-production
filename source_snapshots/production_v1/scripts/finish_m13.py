#!/usr/bin/env python3
"""Deterministic astronomical image compositing; no synthetic star cluster."""
import sys,json,math,hashlib,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter,ImageOps
import numpy as np
sys.path.insert(0,str(Path(__file__).parent));import batch as b
R=b.R
source=R/'references/M13_user_reference.png'
im=Image.open(source).convert('L')
# Keep the supplied star positions; pad rather than stretch their geometry.
side=max(im.size);square=Image.new('L',(side,side),0);square.paste(im,((side-im.width)//2,(side-im.height)//2))
a=np.asarray(square).astype(float)/255
# A modest black-level removal and gamma suppress colored-photo haze without inventing stars.
a=np.maximum(0,(a-.025)/.975)**1.35
mono=Image.fromarray(np.uint8(a*210)).resize((650,650),Image.Resampling.LANCZOS)
mask=Image.new('L',(1280,720),0);ImageDraw.Draw(mask).ellipse((305,25,975,695),fill=255)
mask=mask.filter(ImageFilter.GaussianBlur(.65))
inside=Image.new('L',(1280,720),0);inside.paste(mono,(315,35))
eyepiece=Image.composite(inside,Image.new('L',(1280,720),0),mask).convert('RGB')
# Finder: the same photographic object reduced and blurred into an unresolved faint smudge.
small=square.resize((22,22),Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(2.2))
small=ImageOps.autocontrast(small);small=small.point(lambda x:int(x*.38))
finder=Image.new('L',(1280,720),0);finder.paste(small,(629,349))
finder=finder.convert('RGB')
frames={'21a':finder,'21c':eyepiece}
for cut,img in frames.items():
    img.save(R/f'stills/cut{cut}_m13_v2.png')
    seconds=5 if cut=='21a' else 8;out=R/f'clips/cut{cut}_m13_v2.mp4'
    cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','12','-i','-',
         '-vf','scale=1920:1080:flags=lanczos,fps=24','-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',str(out)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for f in range(seconds*12):
        # Subpixel drift, no optical interpolation between time samples.
        dx=.55*math.sin(f*.105);dy=.4*math.sin(f*.071)
        fr=img.transform(img.size,Image.Transform.AFFINE,(1,0,dx,0,1,dy),Image.Resampling.BICUBIC)
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError('M13 encode failed')
    b.p.log('M13 COMPOSITE DONE '+cut)
contact=Image.new('RGB',(1280,390),'#e8e1d5')
for i,(cut,img) in enumerate(frames.items()):
    tile=img.resize((640,360));contact.paste(tile,(i*640,0));ImageDraw.Draw(contact).text((i*640+10,367),'21a - finder' if cut=='21a' else '21c - eyepiece',fill='black',font=b.font(18))
contact.save(R/'previews/M13_comparison_v2.jpg')
rr=b.p.rows();clips=[]
for r in rr:
    c=r['cut'];candidates=[R/f'clips/cut{c}_m13_v2.mp4',R/f'clips/cut{c}_motion_edit.mp4',R/f'clips/cut{c}_composite.mp4',R/f'clips/cut{c}_edit.mp4']
    clips.append(next(x for x in candidates if x.exists()))
lst=R/'edit/workprint_v2_m13.concat';lst.write_text(''.join(f"file '{f}'\n" for f in clips))
out=R/'previews/workprint_v2_m13.mp4'
b.ff(['-f','concat','-safe','0','-i',str(lst),'-c','copy','-movflags','+faststart',str(out)])
meta={'reference':'User supplied in chat 2026-11-19','file':str(source),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
      'original_size':Image.open(source).size,'source_attribution':'Not established by attachment; do not claim user photographed it.',
      'method':'supplied star positions; grayscale, gamma 1.35, restrained luminance, circular frame, subpixel drift, finder reduction and blur',
      'disclosure':'A visual impression reconstructed from a reference photograph, not recorded eyepiece footage or a photometric simulation.',
      'internet_alternate':{'used_in_video':False,'author':'Chuck Ayoub','license':'CC0 1.0','page':'https://commons.wikimedia.org/wiki/File:M13-Globular-Cluster.png'}}
(R/'manifests/M13_source.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
(R/'edit/video_description_notes.md').write_text('M13 관측 시야는 실제 관측 경험을 바탕으로 참고 사진의 별 배치를 흑백 육안 인상으로 재구성했습니다. 실제 아이피스 촬영 영상이 아닙니다.\n\nThe M13 eyepiece view is an artistic reconstruction of the visual observing experience, using a reference photograph for star placement. It is not recorded eyepiece footage.\n\n사진은 사용자가 대화에서 제공한 참고 이미지입니다. 직접 촬영한 사진이라고 표기하지 않습니다.\n')
report=(R/'REPORT.md').read_text().replace('상태: 무음 움직임 가편집 완료; M13 자료와 최종 검수 대기','상태: 사용자 제공 M13 참고사진 반영한 v2 무음 가편집 완료; 최종 검수 대기')
report=report.replace('- 21a/21c: 사용자 M13 원본 미수신, 명확한 대기 화면. AI 별무리로 대체하지 않음.','- 21a/21c: 2026-11-19 사용자 첨부 참고사진으로 교체. 파인더 회색 솜점 / 아이피스 흑백 별무리. 원본 별 배치 유지, 하드컷. AI 생성 별무리 없음.')
report+='\n\n## M13 반영본\n\n- previews/workprint_v2_m13.mp4: 43개 항목, 275초, 1920×1080, 24fps, 무음.\n- previews/M13_comparison_v2.jpg: 파인더 / 아이피스 비교.\n- manifests/M13_source.json: 첨부 출처, 원본 해시, 합성법.\n- 인터넷에서 찾은 Chuck Ayoub CC0 사진은 별도 대안으로 기록했으며 현재 편집에 사용하지 않았습니다. 사용자 첨부 사진이 우선입니다.\n'
(R/'REPORT.md').write_text(report)
b.p.log('ASSEMBLED '+str(out))
print(out)
