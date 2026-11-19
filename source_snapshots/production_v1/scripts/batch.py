#!/usr/bin/env python3
import sys,os,json,subprocess,shutil,time,traceback,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageEnhance
sys.path.insert(0,str(Path(__file__).parent));import produce as p
R=p.R;P=p.P;q=p.q
PYTHON='/home/westadmin/Documents/Codex/2026-11-18/new-chat-2/work/wan-opt/venv/bin/python'
FONTS=['/usr/share/fonts/truetype/nanum/NanumGothic.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']
FONT=next((x for x in FONTS if Path(x).exists()),None)
def font(n):return ImageFont.truetype(FONT,n) if FONT else ImageFont.load_default()
# Equipment reference is image-conditioned, not a text-only guess.
def prop():
    im=Image.open(R/'references/adult_dobsonian_illustrated.png').convert('RGB')
    bg=im.copy();ImageDraw.floodfill(bg,(0,0),(255,0,255),thresh=24)
    import numpy as np
    a=np.asarray(bg);mask=~((a[:,:,0]==255)&(a[:,:,1]==0)&(a[:,:,2]==255))
    al=Image.fromarray((mask*255).astype('uint8'));al=al.crop((180,130,620,665));im=im.crop((180,130,620,665)).convert('RGBA');im.putalpha(al)
    im.save(R/'references/adult_dobsonian_cutout.png');return im
WIDE={'16','17','M2','M3','M4','23','25','26'}
SPECIAL={
'16':'Wide mountain clearing, the man stands on the far right at night beneath sparse white stars, low angle, clear empty ground on the left, no equipment, deep navy palette.',
'17':'Wide locked view of a Korean mountain clearing at night. The man is small at the extreme right edge and tilts his head up at the northeast sky while rubbing his neck. THREE QUARTERS of the image is empty deep indigo sky, sparse white stars, empty ground across lower left, blue-black pine silhouettes, no equipment, no green point.',
'M2':'Korean mountain clearing in deep navy darkness, man kneeling on the far right with his hands forward at knee height, dim RED headlamp, empty ground on the left, no equipment.',
'M3':'Winter night mountain clearing, the man on the far right cups a steaming thermos mug in both hands, padded jacket, empty ground on left, frost, deep navy monochrome, no equipment.',
'M4':'Two adult Korean observers on the right in a mountain clearing at night, one bends slightly forward, the protagonist quietly watches without a smile. Empty ground on left, no equipment.',
'23':'Wide view of Korean mountain clearing at night, the same man small on right looking at the sky, a wide dark navy sky with subtle sparse white stars, empty ground on left, no equipment.',
'25':'Dawn mountain clearing, man on far right holding a soft folded cloth, quiet first birds, clear empty foreground left, no equipment.',
'26':'At dawn in a Korean mountain clearing, man on far right extends his right hand gently forward, quiet expression, empty ground left, no equipment.',
'21b':'Close-up of the man leaning forward toward an offscreen eyepiece just at the left edge, his hand slowly reaches forward at chest height, deep navy mountain night, no telescope visible.',
'21d':'Close-up of the man in a dark padded jacket in faint starlight, completely stunned, lips slightly parted, eyes unfocused, NO SMILE, deep navy background, no telescope visible.',
'12b':'Dim Korean apartment, laptop on desk with blank pale screen ready for postproduction insert, man hesitates over trackpad, side view.',
'20':'Top-down blank open notebook and closed laptop on a Korean apartment desk under warm desk lamp, the man hand holding pencil beside blank paper, no writing or diagrams.',
'19':'Korean apartment at night, man seated at desk, laptop viewed over his shoulder showing a blank dark grey screen, hands motionless on keyboard, no writing.',
'24':'Pre-dawn eastern sky above low Korean mountain ridge, blue-black pine silhouettes below, pale blue gradient, blank sky WITHOUT STARS so accurate Orion can be composited, no people.',
'33':'Sunlight through curtains onto a Korean apartment floor, warm gold morning light and soft paper grain, no people, no letters, empty center for title.',
}
def make_job(r):
    c=r['cut'];scene=SPECIAL.get(c,r['scene'])
    if not scene:scene=r['description']
    if c in {'1','6','12a'}:scene+=' The old small telescope is the slim grey-blue refractor, black front hood, silver tripod, never a large reflector.'
    if c in {'2','4','5'}:scene=p.CHILD+p.REFRACTOR+scene
    elif c not in {'1','3','7','10','21a','21c','24','33'}:scene=p.ADULT+scene
    if c in {'12b','14','15','M1','28','32'}:scene+=' The adult equipment is a broad white solid telescope tube with black end rims, not a slender toy refractor.'
    scene+=' No green light or green objects. Hair of the adult is medium-length, covers part of both ears, and reaches the nape. Never short clipped hair.'
    return p.zjob(c,scene,2202,'prod')
def suppress_green(im):
    import numpy as np
    a=np.array(im.convert('RGB')).astype('float32');red,green,blue=a[:,:,0],a[:,:,1],a[:,:,2]
    m=(green>red*1.03)&(green>blue*1.04)
    grey=(red+green+blue)/3
    for k in range(3):a[:,:,k][m]=grey[m]
    return Image.fromarray(a.clip(0,255).astype('uint8'))
def compose(r,j,propim):
    c=r['cut'];dst=R/f'stills/cut{c}_edit.png'
    if dst.exists():return dst
    if c in {'3','12','21a','21c'}:
        im=Image.new('RGB',(1280,720),'#06070a');d=ImageDraw.Draw(im)
        if c in {'21a','21c'}:
            d.ellipse((305,25,975,695),outline='#292c33',width=2)
            d.text((640,340),'M13 REFERENCE PENDING',fill='#a8acb4',anchor='mm',font=font(28))
            d.text((640,380),'21a / 21c: no artificial star cluster',fill='#777d88',anchor='mm',font=font(18))
        elif c=='12':
            # Same circular frame as childhood and M13; hospital room is retained around it.
            base=Image.open(R/j['dest']).convert('RGB');base=ImageEnhance.Brightness(base).enhance(.48);im=base
            ImageDraw.Draw(im).ellipse((305,25,975,695),fill='#06070a')
        else:ImageDraw.Draw(im).ellipse((305,25,975,695),fill='black',outline='#14161c',width=3)
    else:
        im=suppress_green(Image.open(R/j['dest']))
        if c in WIDE:
            layer=propim.copy();layer.thumbnail((500,405))
            # Low key exposure: white telescope remains readable without looking self luminous.
            layer=ImageEnhance.Brightness(layer).enhance(.62 if c in {'16','17','M2','M3','M4','23'} else .91)
            im=im.convert('RGBA');im.alpha_composite(layer,(285,720-layer.height-35));im=im.convert('RGB')
        if c=='12b':
            insert=Image.new('RGB',(260,165),'#ddd9d1');pp=propim.copy();pp.thumbnail((120,155));insert.paste(pp,(70,5),pp)
            # Screen insert is provided separately; do not guess the generated screen quadrilateral.
            insert.save(R/'composites/laptop_equipment_insert.png')
        if c=='33':
            d=ImageDraw.Draw(im);d.text((640,340),'THE BLANK FIELD',font=font(52),anchor='mm',fill='#302922');d.text((640,405),'비고란',font=font(26),anchor='mm',fill='#55463c')
    im.save(dst);return dst

def ff(args):subprocess.run(['ffmpeg','-y','-loglevel','error',*args],check=True)
def static_clip(r,src):
    out=R/f'clips/cut{r["cut"]}_edit.mp4'
    if out.exists():return out
    ff(['-loop','1','-i',str(src),'-t',str(r['seconds']),'-vf','scale=1920:1080:flags=lanczos,setsar=1,fps=24','-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',str(out)])
    return out

def trajectory(t):
    # One shared cubic Bezier circle (4 segments) repeated 3x, hold, diagonal exit.
    k=.5522847498;segs=[((1,0),(1,k),(k,1),(0,1)),((0,1),(-k,1),(-1,k),(-1,0)),((-1,0),(-1,-k),(-k,-1),(0,-1)),((0,-1),(k,-1),(1,-k),(1,0))]
    if t<.67:
        z=t/.67*12;seg=segs[int(z)%4];u=z%1
        x=sum([((1-u)**3),3*(1-u)**2*u,3*(1-u)*u*u,u**3][i]*seg[i][0] for i in range(4))
        y=sum([((1-u)**3),3*(1-u)**2*u,3*(1-u)*u*u,u**3][i]*seg[i][1] for i in range(4))
        return (.48+.11*x,.27+.10*y)
    if t<.81:return (.59,.27)
    u=(t-.81)/.19;return (.59+.38*u,.27-.25*u)

def composite_motion(r,src):
    c=r['cut']
    if c not in {'17','20','19','24'}:return None
    out=R/f'clips/cut{c}_composite.mp4'
    if out.exists():return out
    im=Image.open(src).convert('RGB');n=r['seconds']*12
    proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','12','-i','-','-vf','scale=1920:1080:flags=lanczos,fps=24','-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',str(out)],stdin=subprocess.PIPE)
    for f in range(n):
        fr=im.copy();d=ImageDraw.Draw(fr);t=f/max(1,n-1)
        if c=='17':
            x,y=trajectory(t)
            if t<.98:d.ellipse((int(x*1280)-2,int(y*720)-2,int(x*1280)+2,int(y*720)+2),fill='#52ec80')
        elif c=='20':
            # Screen-space trajectory proof for workprint; same normalized coordinates as cut 17.
            pts=[(int((trajectory(k/240)[0]-.3)*700+370),int(trajectory(k/240)[1]*470+200)) for k in range(int(t*240)+1)]
            if len(pts)>1:d.line(pts,fill='#4e4b44',width=2)
        elif c=='19':
            d.rounded_rectangle((690,400,1190,570),radius=4,fill='#20262e',outline='#7d8996')
            d.text((710,420),'00:12  ·  NE  ·  3×  ·  ~40s',font=font(23),fill='#d1d7df')
            d.line((710,462,1160,462),fill='#6a727e',width=1)
            if (f//6)%2==0:d.line((715,485,715,515),fill='#e8ebee',width=2)
        elif c=='24':
            # Naked-eye Orion: measured relative topology (Betelgeuse, Bellatrix, belt, knees).
            stars=[(.39,.23,3),(.56,.21,2),(.46,.39,2),(.49,.40,2),(.52,.41,2),(.43,.58,2),(.58,.61,3)]
            for x,y,rad in stars:
                belt=.38<y<.42;v=max(0,1-t*(.8 if belt else 1.4));col=int(220*v)
                d.ellipse((int(x*1280)-rad,int(y*720)-rad,int(x*1280)+rad,int(y*720)+rad),fill=(col,col,col))
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError('ffmpeg composition failed')
    return out

def assemble(rr,label,wan=False):
    clips=[]
    for r in rr:
        c=r['cut'];src=R/f'stills/cut{c}_edit.png';base=composite_motion(r,src) or static_clip(r,src)
        wc=R/f'clips/cut{c}_motion_edit.mp4'
        clips.append(wc if wan and wc.exists() else base)
    lst=R/f'edit/{label}.concat';lst.write_text(''.join(f"file '{f}'\n" for f in clips))
    out=R/f'previews/{label}.mp4';ff(['-f','concat','-safe','0','-i',str(lst),'-c','copy','-movflags','+faststart',str(out)])
    p.log('ASSEMBLED '+str(out))
    return out
WAN_CUTS={'2','9','11','12a','13','15','18','21b','21d','M5','27','29','31','32'}
def animate(r):
    c=r['cut'];key='motion_'+c;s=p.state()
    if s.get(key,{}).get('status')=='done':return
    prompt=p.STYLE+p.ADULT+SPECIAL.get(c,r['scene'])+' Static camera. Very slow minimal motion, restrained breath. Keep the face, longer hair, outfit, watercolor background and geometry exactly as in the start frame. '
    if c=='2':prompt=p.STYLE+p.CHILD+'A father quietly watches the boy standing beside a small refractor on a Korean rooftop. Minimal movement. Static camera.'
    if c=='27':prompt+=' First sunlight slowly warms his face. His eyes gently close and one quiet, contented smile slowly forms. Lips stay closed. This is the only real smile in the film.'
    else:prompt+=' Neutral or tired expression, no smile, no talking.'
    j=dict(id='prod_motion_cut'+c,kind='wan',seed=2202,width=1280,height=720,length=81,steps=4,
           prompt=prompt,negative=p.NEG,start_image=f'production_v1/stills/cut{c}_edit.png',out_prefix='m13/production_v1/motion_cut'+c)
    s[key]={'status':'running','job':j};p.save(p.STATE,s);p.log('WAN START '+c)
    result=q.run_job(j,{})
    src=Path(result['outputs'][0]);out=R/f'clips/cut{c}_motion_edit.mp4'
    # A 5-second movement is played once; remaining time holds its last frame.
    ff(['-i',str(src),'-vf',f'scale=1920:1080:flags=lanczos,tpad=stop_mode=clone:stop_duration={r["seconds"]},fps=24','-t',str(r['seconds']),'-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',str(out)])
    s=p.state();s[key]={'status':'done','seconds':result['gen_seconds'],'output':str(out),'job':j};p.save(p.STATE,s);p.log('WAN DONE '+c)

def report(rr,stage):
    s=p.state();done=sum(v.get('status')=='done' for v in s.values())
    text=f'''# 본편 제작 v1\n\n상태: {stage}\n\n사용자 승인: 2026-11-19 “일부만 수정하고 나머지는 다 괜찮아. 이제 영상제작해보자”\n\n- 콘티: 43개 항목, 275초, 사건 순서 유지.\n- 수정: 어린 굴절망원경, 흰 솔리드 경통/검은 바닥 받침 돕소니안, 성인 약간 긴 머리.\n- 로컬 Z-Image Turbo + Wan 2.2 I2V, 기존 검증 모델만 사용. 외부 업로드 없음.\n- 1280×720 생성, 12fps 프레임을 두 번 유지해 24fps, 1920×1080 편집. 4K 아님.\n- 직접 입력한 장비 참고사진을 로컬 img2img로 일러스트 변환 후 넓은 구도의 장비 레이어에 재사용.\n- 생성/합성 완료 상태 항목: {done}\n- 21a/21c: 사용자 M13 원본 미수신, 명확한 대기 화면. AI 별무리로 대체하지 않음.\n- 음향 미포함. edit/audio_cue_list.md에 현장음 목록.\n- draft의 표와 궤적은 화면공간 임시 합성. 화면 원근 트래킹, 5번 경통의 정확한 세 바퀴 동작, 반복 현관의 픽셀 단위 동일 구도는 최종 점검 필요.\n- 자동 생성 컷은 장비·머리·인물 일관성에 대한 최종 사람 검수 전 작업본.\n\n산출물: previews/animatic_v1.mp4 (전체 스틸 가편집), previews/workprint_v1.mp4 (움직임 가편집).\n\n중지: tmux kill-session -t m13-production-v1 ; 진행 중인 생성 중단은 curl -s -X POST http://127.0.0.1:8198/interrupt\n재개: production_v1/scripts/start.sh\n'''
    (R/'REPORT.md').write_text(text)

def main():
    rr=p.setup();pp=prop();p.log('FULL PRODUCTION BEGIN')
    # Keep the inspected dawn face, regenerate the other scenes with corrected staging.
    for r in rr:
        c=r['cut'];j=make_job(r)
        if c not in {'3','21a','21c'}:
            if c=='27':
                dest=R/j['dest'];shutil.copy2(R/'stills/cut27_a.png',dest)
            else:p.still(j)
        compose(r,j,pp)
    js=[{'id':r['cut'],'dest':f'stills/cut{r["cut"]}_edit.png'} for r in rr];p.contact(js,'all_shots.jpg')
    assemble(rr,'animatic_v1');report(rr,'전체 스틸 가편집 완료, I2V 진행 중')
    # Smoke test sunrise first; then continue bounded motion shots without repeated model reloads.
    order=sorted([r for r in rr if r['cut'] in WAN_CUTS],key=lambda r:(r['cut']!='27'))
    errors=0
    for r in order:
        if shutil.disk_usage(R).free<100e9:raise RuntimeError('Disk reserve below 100 GB')
        try:animate(r);errors=0;report(rr,'I2V 진행 중')
        except Exception as e:
            errors+=1;p.log(f'FAIL motion {r["cut"]}: {e}');traceback.print_exc()
            if errors>=3:raise
    assemble(rr,'workprint_v1',True);report(rr,'무음 움직임 가편집 완료; M13 자료와 최종 검수 대기');p.log('FULL PRODUCTION END')
if __name__=='__main__':
    try:main()
    except Exception as e:p.log('HALTED '+str(e));traceback.print_exc();sys.exit(1)
