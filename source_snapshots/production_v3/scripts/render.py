#!/usr/bin/env python3
"""Reference-conditioned full regeneration. All work stays local; checkpoints resume."""
import json,sys,os,time,hashlib,shutil,subprocess,traceback,datetime,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageOps,ImageEnhance
import numpy as np
P=Path('/home/westadmin/workspace/movie/m13/project');R=P/'production_v3'
sys.path.insert(0,str(P/'scripts'));import queue_runner as q
sys.path.insert(0,str(P/'production_v1/scripts'));import produce as old;import batch as oldedit
STATE=R/'manifests/state.json';LOG=R/'logs/production.log';KST=datetime.timezone(datetime.timedelta(hours=9))
STYLE=('A single frame of a hand-drawn 2D animated film. Preserve the reference character drawing, '
       'fine soft graphite pencil contours, delicate watercolor and gouache, visible cream paper grain, '
       'soft restrained colors, natural small eyes, understated expression, Korean people and South Korean locations. '
       'One full-bleed widescreen scene, not a sheet, not a collage. Mouth closed except a slightly parted stunned mouth in shot 21d. '
       'No readable text, no logo, no watermark, no green objects or green lighting. ')
ENV=('Hand-drawn 2D background painting for the same film, fine graphite pencil, delicate watercolor and gouache, '
     'visible cream paper grain, full-bleed widescreen. South Korean architecture and locations. '
     'NO PEOPLE, NO FACES, NO PORTRAITS, no character silhouettes, no readable text or logos, no bright green. ')
NEG=('different character, redesigned face, changed face shape, different age, different haircut, long bob haircut, '
     'chin-length hair, large anime eyes, photorealism, live action, 3D CGI, glossy flat vector art, extra heads, '
     'multiple copies of the reference person, character sheet layout, portrait pasted on background, white cutout border, '
     'text, subtitles, logos, green light, green objects, speaking, lip sync, telescope morphing, tripod under Dobsonian')
DOB=('The adult telescope is exactly the reference floor-mounted 12-inch Dobsonian: broad long white SOLID cylindrical tube, '
     'black end rims, side focuser and small finder near the OPEN FRONT end, black upright rocker side panels on a black round ground board directly on the ground. '
     'NO TRIPOD, no equatorial mount, no rear refractor eyepiece. ')
CHILD_SCOPE=('The childhood telescope is exactly the reference SMALL slim grey-blue refractor, black front hood, rear diagonal eyepiece, thin silver tripod, EMPTY finder bracket with NO finder attached. ')
CHILD={'2','4','5'}
ADULT={'6','8','9','12','12a','13','15','16','17','18','21b','21d','M1','M2','M3','M4','M5','23','25','26','27','28','29','31','32'}
ADULT_EQUIP={'15','16','17','21b','21d','M1','M2','M3','M4','23','25','26','28'}
ENV_ONLY={'1','7','10','11','12b','14','19','20','22','24','30','33'}
MOTION={'2','4','5','6','8','9','11','12a','13','15','17','18','21b','21d','M1','M2','M3','M4','M5','25','26','27','28','29','31','32'}
SCENES={
'1':'Birthday table in a 1990s Korean apartment, opened cardboard box with only a simple Saturn illustration and no letters. The small grey-blue refractor rests beside it, close insert of the empty finder bracket. Warm tungsten light. No people. No faces.',
'2':'Wide SIDE VIEW on a 1990s Korean concrete apartment rooftop at night, water tank, TV antennas, distant apartment blocks, warm sodium street glow. One 10-year-old boy matching Picture 1 stands beside the SMALL refractor from Picture 2. His Korean father stands quietly behind him, a different older adult with short hair. The boy aims the scope up. Faded sepia colors.',
'4':'Medium SIDE VIEW on the same Korean rooftop. The SAME boy looks into the WRONG FRONT END of the small refractor from Picture 2, hands around the tube. The rear eyepiece is on the opposite end. Closed mouth, no smile. Faded sepia colors.',
'5':'LOCKED WIDE VIEW of the same 1990s Korean rooftop at night. The SAME boy grips the small grey-blue refractor on its thin silver tripod. He is beginning to sweep the tube toward the sky. Water tank, antennas, dark navy sky and warm sodium windows. No drawn motion lines, no diagrams, no extra silhouettes.',
'6a':'Dusty old cardboard telescope box with a simple Saturn drawing and NO LETTERS on top of a tall traditional Korean wardrobe, inside a quiet 1990s apartment, faded paper sepia palette, no people, no telescope visible outside the box.',
'6':'Korean corporate office at night, one SAME adult man from Picture 1 seen FROM BEHIND typing at a partitioned desk, two cold white monitors, hunched shoulders. No other faces, no telescope in the office. Cool blue-grey.',
'7':'Close-up of a blank pale spreadsheet grid on a computer monitor, cool white light, no readable cells or letters, no person, no face.',
'8':'Korean corporate award ceremony, the SAME adult man in a grey office shirt and dark jacket receiving a plain unlettered plaque. A stiff posed photo smile, shoulders tense, one hand close to his side. Cool white light. No writing on plaque.',
'9':'Empty Korean corporate office at dawn, the SAME adult man in an office shirt sits alone at a partitioned desk with dual monitors. Medium three-quarter view, hunched shoulders, tired shadows under the SAME eyes. Window is pale blue. NO SMILE. No telescope.',
'10':'Patient POV looking UP at circular Korean hospital operating-room ceiling lamps, cold white light, geometric round lamps centered. Absolutely no people or faces in view.',
'11':'Close-up ONLY of adult male hands holding an unreadable blank medical report, hospital wristband, Korean hospital corridor, pale grey-blue light. No face in frame, no letters, no symbols resembling readable writing.',
'12':'Korean hospital recovery room, patient in a grey striped hospital gown lying in bed at the lower-right edge, his SAME face in slight profile looking UP. A round ceiling lamp is centered in the frame. Wide ceiling view, monitors only amber or white, pale grey-blue palette, no green.',
'12a':'Dim Korean home, SAME adult man opens an old dusty cardboard box on the floor. CLOSE-UP on his hand brushing the EMPTY finder bracket of the old small refractor in Picture 2. A fragment of his SAME face at the edge only. No large white adult telescope in this shot.',
'12b':'Close-up front-facing laptop on a desk in a dim Korean apartment, on its otherwise blank screen a single image of the large white floor-mounted Dobsonian from Picture 2. One finger hesitates at the trackpad. No people or faces, no readable text.',
'13':'LOCKED WIDE CAMERA from inside a Korean apartment looking toward its open iron front door with digital lock and shoe cabinet. SAME adult man in pale grey pajamas at the LEFT EDGE opens the door half asleep. The corridor outside is EMPTY. Empty floor at lower right for a later delivery. Pale blue dawn. Not a portrait.',
'14':'Use the apartment door composition in Picture 2 EXACTLY. Same camera, same door frame, shoe cabinet, floor and corridor. Now place a large overseas shipping cardboard box with blank customs tape OUTSIDE the doorway, lower right. No person or face. Pale blue dawn, color just beginning to return. No letters or logos.',
'15':'WIDE SIDE VIEW of a dark narrow Korean mountain path, blue-black pines. SAME adult man in DARK NAVY PADDED JACKET, grey trousers, red headlamp, carrying the detached BROAD WHITE 12-inch solid telescope tube from Picture 2 across one shoulder, struggling slightly uphill. Tube is thick and long, not a handheld refractor. No base attached while carried.',
'16':'Low-angle WIDE view of a Korean mountain clearing under a subtle starry deep indigo sky. SAME adult man in dark navy padded jacket beside the exact large white floor-mounted Dobsonian in Picture 2. Telescope and man are the same ground plane, physically full-sized, not a floating miniature. No smile.',
'17':'LOCKED VERY WIDE view of a Korean mountain clearing. Upper THREE QUARTERS of frame is deep indigo sky with sparse tiny WHITE stars. SAME adult man, small and fully visible at LOWER RIGHT, wears dark navy padded jacket and rubs the back of his neck while looking UP. Full-sized floor-mounted Dobsonian beside him from Picture 2. Blue-black pines. No green point, no green glow, no close-up face, no smile.',
'18':'Tight close-up of the SAME adult face from Picture 1 in faint indigo starlight, wearing dark navy padded jacket, holding his breath, eyes raised slightly, completely motionless and serious. The SAME pencil/watercolor face and slightly longer neat hair, NOT a bob. No smile.',
'19':'A blank dark computer record UI for postproduction, with a single empty table centered and no writing. Screen fills frame. No faces, no person, no portrait, no telescope.',
'20':'Top-down view of a blank open notebook on a Korean apartment desk, large blank cream paper area across the center, pencil held at lower edge by a male hand, a closed laptop at upper right, warm desk lamp. No face in frame, no diagrams, no letters, no figures on paper.',
'21b':'Medium SIDE VIEW of the SAME adult man in dark navy padded jacket at night, moving his eye from the small finder to the SIDE focuser near the OPEN TOP of the reference 12-inch Dobsonian. One hand on a focuser knob. Tube on black floor-mounted rocker base. Anatomically correct, no smile.',
'21d':'Close-up three-quarter view of the SAME adult face just lifting away from the eyepiece, deep indigo night, completely stunned, eyes unfocused, lips slightly parted, NO SMILE, padded jacket. The facial design must remain the SAME as Picture 1.',
'M1':'Use apartment doorway Picture 2, same camera and framing. Early evening, SAME adult man wearing dark navy padded jacket opens the front door to leave, carrying the detached BROAD WHITE telescope tube across one shoulder. No shipping box, no tripod, no smile.',
'M2':'Night Korean mountain clearing, SAME adult man wearing DARK NAVY PADDED JACKET and dim RED headlamp, kneels beside the large WHITE Dobsonian tube and BLACK rockerbox, assembling them confidently. Proper large solid tube and floor base from Picture 2, no tripod.',
'M3':'Winter night at the Korean mountain clearing. SAME adult man in dark navy PADDED JACKET cups a small steaming thermos mug with BOTH hands, frost on the broad white telescope tube beside him. Deep indigo, blue-black pines. Calm neutral face, no smile.',
'M4':'At the full-sized reference Dobsonian in a Korean mountain clearing at night, SAME adult protagonist in navy padded jacket stands aside and watches a DIFFERENT adult observer lean toward the side eyepiece. Protagonist has a calm neutral face, NO SMILE. Two distinct people only.',
'M5':'SAME adult man in a dark padded jacket wrapped in a muted grey blanket, reclining in a folding chair in a Korean mountain clearing at night, looking UP at sky with naked eyes. His shoulders are completely relaxed, calm closed mouth with NO SMILE. Deep indigo.',
'22':'Top-down close-up of hands putting a blank observation log and unreadable hospital report side by side into a folder. A plain calendar with blank cells in the background, some cells circled in amber. No face, no people, no letters or numbers generated.',
'23':'Very wide night shot of a small Korean mountain clearing, SAME adult man and full-sized reference floor-mounted Dobsonian small near the lower-right edge, dark indigo sky with subtle stars, blue-black pines. No oversized Milky Way, no green glow.',
'24':'EMPTY pre-dawn EASTERN sky above a low Korean mountain ridge, pale blue to deep navy gradient, blue-black pine silhouettes along the BOTTOM. No people, no faces, NO STARS (stars will be composited).',
'25':'Close-up of SAME adult man in a navy padded jacket wiping dew from the BROAD WHITE solid Dobsonian tube with a cloth at dawn. His hand and tube in foreground, only part of SAME face at edge, no smile. Pale blue light with first warm side light.',
'26':'Medium view of SAME adult man in navy padded jacket resting one hand lightly on the broad white telescope tube like a familiar friend, correct full-sized black Dobsonian floor base. Dawn, neutral quiet face, no smile.',
'27':'Close-up of the SAME adult man in a dark navy padded jacket at cold dawn on a Korean mountain. SAME facial proportions, eyes, jaw, pencil hair texture and watercolor skin from Picture 1, neat slightly longer layered hair, no bob. His mouth is CLOSED and NEUTRAL BEFORE his only smile. Dim first warm gold light touches one side; mountain ridges behind. No telescope in frame.',
'28':'Wide side view of SAME adult man in dark navy padded jacket carefully packing the detached BROAD WHITE 12-inch telescope tube into the open trunk of a small Korean hatchback at dawn. Black wooden rocker base already in the trunk, tube is physically large, not a miniature refractor. Warm gold light.',
'29':'Medium view through the open side window of a small Korean car driving down a winding Korean mountain road at dawn. SAME adult male face and modestly longer neat haircut, navy jacket, morning wind gently moves hair, calm neutral mouth, no smile. Right-hand traffic, blue-black pines.',
'30':'Korean city street in early morning, lit convenience store, small kimbap shop raising a metal shutter, bus stop and Korean compact cars. No featured foreground people or faces, absolutely NO readable signs, warm muted morning light.',
'31':'Medium three-quarter view at Korean bus stop among unobtrusive distant commuters, SAME adult man in navy padded jacket, SAME pale blue morning light as office dawn shot 9, his unchanged face looks refreshed and relaxed through posture and lighting, NO SMILE. Same slightly longer neat hair, not a bob.',
'32':'Use EXACT apartment door and camera composition from Picture 2. SAME adult man in navy padded jacket returns home through the same doorway, room lit by warm sunlight through curtains. No telescope held like binoculars, hands relaxed or carrying only a plain bag, no smile.',
'33':'EMPTY Korean apartment room floor with gentle gold morning sunlight through curtains. Soft pencil and watercolor on paper, wooden or warm linoleum floor, empty center for title. NO PEOPLE, NO FACES, NO CHARACTERS, no dolls, no animals, no writing.'}

def load(p,default):
    return json.loads(p.read_text()) if p.exists() else default

def save(p,v):
    t=p.with_suffix('.tmp');t.write_text(json.dumps(v,ensure_ascii=False,indent=2));t.replace(p)

def log(s):
    line=f'[{datetime.datetime.now(KST):%F %T %Z}] {s}';print(line,flush=True)
    with LOG.open('a') as f:f.write(line+'\n')

def report(stage,current=None):
    state=load(STATE,{})
    done=[k for k,v in state.items() if v.get('status')=='done']
    failed=[k for k,v in state.items() if v.get('status')=='failed']
    finished={k:v for k,v in state.items() if v.get('status')=='done'}
    qsecs=[v['seconds'] for k,v in finished.items() if k.startswith('still_') and v.get('model')=='Qwen Image Edit 2511' and 'seconds' in v]
    eta=None
    if qsecs:
        qcuts=ADULT|CHILD|{'1','12b','14'}
        remainq=sum('still_'+c not in finished for c in qcuts)
        remainz=sum('still_'+c not in finished for c in ENV_ONLY-{'1','12b','14'}|{'6a'})
        frame_secs=[v['seconds']/v['source_frames'] for k,v in finished.items() if k.startswith('motion_') and v.get('source_frames')]
        rate=sum(frame_secs)/len(frame_secs) if frame_secs else 282/81
        rr=load(R/'manifests/cuts.json',[])
        remainframes=sum(min(153,max(65,4*round(((x['seconds']+.5)*16-1)/4)+1)) for x in rr if x['cut'] in MOTION-{'17'} and 'motion_'+x['cut'] not in finished)
        eta=round(((sum(qsecs)/len(qsecs))*remainq+9*remainz+rate*remainframes+120)/3600,1)
    data={'updated':datetime.datetime.now(KST).isoformat(),'stage':stage,'current':current,'completed':len(done),'failed':failed,'worker_pid':os.getpid(),'estimated_remaining_hours':eta}
    save(R/'manifests/progress.json',data)
    (R/'logs/heartbeat.txt').write_text(json.dumps(data,ensure_ascii=False,indent=2))
    text=f'''# 전체 재생성 v3\n\n상태: {stage}\n현재 항목: {current or '-'}\n완료 항목: {len(done)}\n남은 시간 추정: {str(eta)+'시간' if eta is not None else '첫 참조 생성 실측 후 산정'}\n업데이트: {data['updated']}\n\n- 사용자 지시: 기존 previews 캐릭터/그림체 유지, 성인 머리만 약간 길게, 전체 영상 다시 생성.\n- 캐릭터: 기존 성인 A/2202 원본 시트에서 머리만 수정한 실제 이미지, 같은 계열 아이 A/2202 원본을 매 컷 참조.\n- 실제 이미지 조건: Qwen Image Edit 2511 FP8 + 원본 인코더/VAE. 공식 Apache-2.0 배포와 SHA-256 검증 기록은 manifests/new_models.json.\n- 인물 외 컷: Z-Image Turbo. 인물 움직임: 기존 Wan 2.2 I2V. 로컬 처리, 외부 자료 업로드 없음.\n- 어린 굴절망원경과 성인 12인치 흰 솔리드 경통/검은 바닥 베이스를 별도 이미지 참조.\n- 43개 항목, 약 275초. 1280×720 생성, 1920×1080 편집, 24fps on twos, 광학 보간 없음.\n- M13은 사용자 첨부 사진으로 다시 합성, 흑백 파인더/아이피스, 하드컷. AI 별무리 생성 없음.\n- 이번 결과는 무음 가편집. 현장음 목록은 edit/audio_cue_list.md. 기존 영상은 덮어쓰지 않음.\n- 아직 없는 결과 파일을 완료로 표기하지 않음. 자동 생성 후 인물·장비·구도 최종 육안 검수가 필요함.\n\n예정 산출물: previews/animatic_v3.mp4, previews/workprint_v3.mp4, previews/all_shots.jpg.\n중지: tmux kill-session -t m13-production-v3 ; 진행 중인 생성 중단은 curl -s -X POST http://127.0.0.1:8198/interrupt\n재개: scripts/start.sh\n'''
    (R/'REPORT.md').write_text(text)

def prepare_refs():
    source={
        'adult':P/'production_v2_character_fix/comparisons/adult_A2202_hair_sheet_v3_2.png',
        'child':P/'style_bible/faces/child_A_s2202.png',
        'small_scope':P/'production_v1/references/child_refractor.png',
        'dobsonian':P/'production_v1/references/adult_dobsonian_illustrated.png',
        'm13':P/'production_v1/references/M13_user_reference.png',
        'style':P/'style_bible/color/color_s2202.png'}
    manifest={}
    for key,path in source.items():
        if not path.exists():raise FileNotFoundError(path)
        if key in {'adult','child'}:
            im=Image.open(path).convert('RGB').crop((10,25,435,675))
        else:im=Image.open(path).convert('RGB')
        dst=R/f'references/{key}.png'
        if not dst.exists():im.save(dst)
        target=q.INP/f'm13_v3_{key}.png';shutil.copy2(dst,target)
        manifest[key]={'source':str(path),'input':target.name,'local':str(dst),'source_sha256':hashlib.file_digest(path.open('rb'),'sha256').hexdigest()}
    save(R/'manifests/references.json',manifest)
    shutil.copy2(P/'BIGORAN_STORYBOARD_FINAL.md',R/'references/storyboard.md')
    rr=old.rows();save(R/'manifests/cuts.json',rr)
    (R/'edit/audio_cue_list.md').write_text('# 현장음 목록\n\n대사·음악·웃음소리 없음. 17번 최소 2초 완전 무음.\n\n'+'\n'.join(f'- {r["cut"]} ({r["seconds"]}s): {r["sound"]}' for r in rr))
    return rr

def refs_for(c):
    # Real input images, never latent face cutouts or a seed-only identity claim.
    refs=[]
    if c in CHILD:refs=['child','small_scope']
    elif c in ADULT:
        refs=['adult']
        if c=='12a':refs+=['small_scope']
        elif c in ADULT_EQUIP:refs+=['dobsonian']
    elif c=='1':refs=['small_scope']
    elif c=='12b':refs=['style','dobsonian']
    if c in {'14','M1','32'} and (R/'stills/cut13_edit.png').exists():
        hall=q.INP/'m13_v3_hall_anchor.png';shutil.copy2(R/'stills/cut13_edit.png',hall)
        if not refs:refs=['style']
        # Reference 2 is always the exact hallway anchor for repeated composition.
        refs=refs[:1]+['hall']+(['dobsonian'] if c=='M1' else [])
    return refs

def qwen_graph(c,prompt,seed=2202):
    refs=refs_for(c);names={'hall':'m13_v3_hall_anchor.png'}
    g={'1':{'class_type':'UNETLoader','inputs':{'unet_name':'qwen_image_edit_2511_fp8mixed.safetensors','weight_dtype':'default'}},
       '2':{'class_type':'CLIPLoader','inputs':{'clip_name':'qwen_2.5_vl_7b_fp8_scaled.safetensors','type':'qwen_image','device':'default'}},
       '3':{'class_type':'VAELoader','inputs':{'vae_name':'qwen_image_vae.safetensors'}},
       '4':{'class_type':'ModelSamplingAuraFlow','inputs':{'model':['1',0],'shift':3.1}},
       '5':{'class_type':'CFGNorm','inputs':{'model':['4',0],'strength':1.0}},
       '6':{'class_type':'TextEncodeQwenImageEditPlus','inputs':{'clip':['2',0],'vae':['3',0],'prompt':prompt}},
       '7':{'class_type':'TextEncodeQwenImageEditPlus','inputs':{'clip':['2',0],'vae':['3',0],'prompt':NEG}},
       '8':{'class_type':'EmptySD3LatentImage','inputs':{'width':1280,'height':720,'batch_size':1}},
       '9':{'class_type':'KSampler','inputs':{'model':['5',0],'seed':seed,'steps':20,'cfg':4.0,'sampler_name':'euler','scheduler':'simple','positive':['6',0],'negative':['7',0],'latent_image':['8',0],'denoise':1.0}},
       '10':{'class_type':'VAEDecodeTiled','inputs':{'samples':['9',0],'vae':['3',0],'tile_size':512,'overlap':64,'temporal_size':64,'temporal_overlap':8}},
       '11':{'class_type':'SaveImage','inputs':{'images':['10',0],'filename_prefix':f'm13/production_v3/cut{c}'}}}
    for i,key in enumerate(refs):
        node=str(20+i);g[node]={'class_type':'LoadImage','inputs':{'image':names.get(key,f'm13_v3_{key}.png')}}
        for dest in ['6','7']:g[dest]['inputs'][f'image{i+1}']=[node,0]
    return g

def job_prompt(c):
    scene=SCENES[c];refs=refs_for(c)
    if c in CHILD:
        lead='Picture 1 is the EXACT boy character and drawing style. Preserve his identity, eyes, round soft face, bowl haircut and proportions. Picture 2 is equipment geometry only. '
    elif c in ADULT:
        lead='Picture 1 is the EXACT protagonist character and drawing style. Preserve his face shape, eyes, nose, lips, age impression and existing slightly longer neat layered hair. Do not redesign him. '
    else:lead=''
    if c in {'1','12a'}:lead+=CHILD_SCOPE
    if c in ADULT_EQUIP:lead+=DOB
    if c in {'2','4','5'}:lead+=CHILD_SCOPE
    return STYLE+lead+scene

def do_job(key,fn,details):
    s=load(STATE,{})
    if s.get(key,{}).get('status')=='done' and all(Path(x).exists() for x in s[key].get('outputs',[])):return s[key]
    for attempt in range(s.get(key,{}).get('attempts',0)+1,4):
        if shutil.disk_usage(R).free<100e9:raise RuntimeError('Less than 100 GB free')
        s[key]={'status':'running','attempts':attempt,'started':datetime.datetime.now(KST).isoformat(),'details':details};save(STATE,s);report('장면 생성 중',key);log('START '+key)
        try:
            result=fn();s[key].update(result,status='done',finished=datetime.datetime.now(KST).isoformat());save(STATE,s);log('DONE '+key);return s[key]
        except Exception as e:
            log('ERROR '+key+' '+str(e)[:600]);traceback.print_exc();s[key].update(status='failed',error=str(e)[:2000]);save(STATE,s)
            if attempt==3:report('오류로 정지',key);raise
            time.sleep(3)

def generate(c):
    prompt=job_prompt(c);refs=refs_for(c)
    if refs:g=qwen_graph(c,prompt);model='Qwen Image Edit 2511'
    else:
        job={'prompt':ENV+SCENES[c],'width':1280,'height':720,'seed':2202,'steps':8,'out_prefix':f'm13/production_v3/cut{c}'}
        g=q.zimage_graph(job);g['9']={'class_type':'VAEDecodeTiled','inputs':{'samples':['8',0],'vae':['3',0],'tile_size':512,'overlap':64,'temporal_size':64,'temporal_overlap':8}};model='Z-Image Turbo'
    save(R/f'manifests/still_{c}.json',{'cut':c,'model':model,'reference_inputs':refs,'prompt':prompt,'graph':g})
    def execute():
        _,hist,sec=q.run_comfy({},g,3600);files=q.collect_outputs(hist)
        if not files:raise RuntimeError('No still output')
        out=R/f'stills/cut{c}_edit.png';im=oldedit.suppress_green(Image.open(files[0]));im.save(out)
        return {'outputs':[str(out)],'seconds':sec,'references':refs,'model':model}
    return do_job('still_'+c,execute,{'references':refs,'model':model})

def contact(cuts,name):
    w=480;h=270;labels=30;n=len(cuts);cols=min(4,n)
    out=Image.new('RGB',(cols*w,math.ceil(n/cols)*(h+labels)),'#e8e1d5')
    for i,c in enumerate(cuts):
        f=R/f'stills/cut{c}_edit.png'
        if not f.exists():continue
        im=Image.open(f).convert('RGB').resize((w,h));x=(i%cols)*w;y=(i//cols)*(h+labels);out.paste(im,(x,y));ImageDraw.Draw(out).text((x+12,y+h+5),'CUT '+c,font=oldedit.font(18),fill='#292724')
    out.save(R/'previews'/name,quality=94)

def valid_video(path,seconds):
    if not path.exists() or path.stat().st_size<1000:return False
    try:
        r=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','json',str(path)],capture_output=True,text=True,timeout=10,check=True)
        return abs(float(json.loads(r.stdout)['format']['duration'])-seconds)<.06
    except Exception:return False

def encode_raw_frames(c,seconds,frame_fn,name=None):
    out=R/f'clips/{name or ("cut"+c+"_composite")}.mp4'
    if valid_video(out,seconds):return out
    proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','12','-i','-',
        '-vf','scale=1920:1080:flags=lanczos,fps=24','-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',str(out)],stdin=subprocess.PIPE)
    for i in range(seconds*12):proc.stdin.write(frame_fn(i,i/max(1,seconds*12-1)).convert('RGB').tobytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError('ffmpeg raw-frame encode failed')
    return out

def m13():
    src=Image.open(R/'references/m13.png').convert('L');side=max(src.size);sq=Image.new('L',(side,side));sq.paste(src,((side-src.width)//2,(side-src.height)//2))
    a=np.asarray(sq).astype(float)/255;mono=Image.fromarray(np.uint8((np.maximum(0,(a-.025)/.975)**1.35)*210)).resize((650,650),Image.Resampling.LANCZOS)
    eye=Image.new('L',(1280,720));eye.paste(mono,(315,35));mask=Image.new('L',eye.size);ImageDraw.Draw(mask).ellipse((305,25,975,695),fill=255);eye=Image.composite(eye,Image.new('L',eye.size),mask).convert('RGB')
    small=ImageOps.autocontrast(sq.resize((22,22),Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(2.2))).point(lambda x:int(x*.38))
    finder=Image.new('L',(1280,720));finder.paste(small,(629,349));finder=finder.convert('RGB')
    for c,im,sec in [('21a',finder,5),('21c',eye,8)]:
        im.save(R/f'stills/cut{c}_edit.png')
        encode_raw_frames(c,sec,lambda i,t,im=im:im.transform(im.size,Image.Transform.AFFINE,(1,0,.55*math.sin(i*.105),0,1,.4*math.sin(i*.071)),Image.Resampling.BICUBIC))
    save(R/'manifests/M13_source.json',{'reference':str(R/'references/m13.png'),'source':'user attachment 2026-11-19','method':'same photographic star positions; grayscale, restrained intensity; no AI star cluster','disclosure':'artistic visual impression, not recorded eyepiece footage'})

def composites(rr):
    # Render non-generative optical/UI/trajectory shots using the same exact circle and shared path.
    base=Image.new('RGB',(1280,720),'#06070a');ImageDraw.Draw(base).ellipse((305,25,975,695),fill='black',outline='#15171d',width=2);base.save(R/'stills/cut3_edit.png')
    m13()
    for r in rr:
        c=r['cut'];sec=r['seconds'];f=R/f'stills/cut{c}_edit.png'
        if c in {'3','21a','21c'}:continue
        im=Image.open(f).convert('RGB')
        if c=='33':
            d=ImageDraw.Draw(im);d.text((640,340),'THE BLANK FIELD',font=oldedit.font(52),anchor='mm',fill='#302922');d.text((640,407),'비고란',font=oldedit.font(27),anchor='mm',fill='#55463c');im.save(f)
        if c not in {'7','12','17','19','20','24'}:continue
        def frame(i,t,c=c,im=im):
            fr=im.copy();d=ImageDraw.Draw(fr)
            if c=='12':
                # Same centered circle as 3/21c, fading at the end of the shot.
                fade=max(0,min(1,(t-.60)/.40));ov=Image.new('RGBA',fr.size);od=ImageDraw.Draw(ov);od.ellipse((305,25,975,695),fill=(0,0,0,int(255*fade)));fr=Image.alpha_composite(fr.convert('RGBA'),ov).convert('RGB')
            elif c=='17':
                x,y=oldedit.trajectory(t)
                if t<.98:d.ellipse((int(x*1280)-2,int(y*720)-2,int(x*1280)+2,int(y*720)+2),fill='#52ec80')
            elif c=='19':
                # Exact record UI in a controlled full-screen macro composition.
                fr=Image.new('RGB',(1280,720),'#151a22');d=ImageDraw.Draw(fr)
                d.rectangle((130,230,1150,500),fill='#232a34',outline='#7b8593',width=2)
                xs=[130,375,550,700,925,1150]
                for x in xs:d.line((x,230,x,500),fill='#667383',width=2)
                d.line((130,335,1150,335),fill='#667383',width=2)
                for x,txt in [(170,'00:12'),(410,'NE'),(582,'3×'),(735,'~40s')]:d.text((x,365),txt,font=oldedit.font(35),fill='#d2d9e2')
                if (i//6)%2==0:d.line((965,361,965,410),fill='#e6e9ed',width=2)
            elif c=='7':
                fr=Image.new('RGB',(1280,720),'#d8dee5');d=ImageDraw.Draw(fr)
                for x in range(40,1240,120):d.line((x,70,x,650),fill='#84909d',width=1)
                for y in range(70,651,58):d.line((40,y,1240,y),fill='#84909d',width=1)
                count=int(t*90)
                for k in range(count):
                    x=58+(k%10)*120;y=86+(k//10)*58;d.text((x,y),str(100+(k*137)%899),font=oldedit.font(22),fill='#31445c')
            elif c=='20':
                pts=[(int((oldedit.trajectory(k/240)[0]-.3)*700+370),int(oldedit.trajectory(k/240)[1]*470+200)) for k in range(int(min(t/.8,1)*240)+1)]
                if len(pts)>1:d.line(pts,fill='#4b4945',width=2)
                if t>.84:
                    # A small rooftop icon represents saving; no written filename.
                    opacity=int(min(1,(t-.84)/.08)*255);ov=Image.new('RGBA',fr.size);dd=ImageDraw.Draw(ov);dd.rectangle((1080,540,1150,600),outline=(70,66,60,opacity),width=3);dd.line((1070,540,1115,511,1160,540),fill=(70,66,60,opacity),width=3);fr=Image.alpha_composite(fr.convert('RGBA'),ov).convert('RGB')
            elif c=='24':
                # Naked-eye constellation only, no nebula image.
                for x,y,rad in [(.39,.23,3),(.56,.21,2),(.46,.39,2),(.49,.40,2),(.52,.41,2),(.43,.58,2),(.58,.61,3)]:
                    v=max(0,1-t*(.8 if .38<y<.42 else 1.4));col=int(220*v);d.ellipse((int(x*1280)-rad,int(y*720)-rad,int(x*1280)+rad,int(y*720)+rad),fill=(col,col,col))
            return fr
        encode_raw_frames(c,sec,frame)
    save(R/'manifests/shared_trajectory.json',{'type':'shared cubic Bezier three circles / hold / diagonal exit','positions':[oldedit.trajectory(k/240) for k in range(241)],'generated_point':False})

def still_clip(r):
    c=r['cut'];out=R/f'clips/cut{c}_static.mp4'
    if valid_video(out,r['seconds']):return out
    oldedit.ff(['-loop','1','-i',str(R/f'stills/cut{c}_edit.png'),'-t',str(r['seconds']),'-vf','scale=1920:1080:flags=lanczos,setsar=1,fps=24','-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',str(out)])
    return out

def wan(r):
    c=r['cut'];frames=4*round(((r['seconds']+.5)*16-1)/4)+1;frames=min(153,max(65,frames))
    act=SCENES[c]
    if c=='27':act='First sunlight slowly warms his SAME face. He gently closes his eyes and a quiet contented closed-mouth smile forms once. White breath in cold air. This is the only true smile in the film.'
    elif c=='17':act='The SAME man slowly rubs his neck and looks UP, then freezes. Tiny slow motion only, preserve wide empty navy sky. NO green point or green glow; point is added separately.'
    elif c=='13':act='The same man slowly opens the front door and pauses at the empty hallway, half asleep. Locked camera, do not change door geometry.'
    prompt=STYLE+act+' Preserve the EXACT face, eyes, proportions, slightly longer neat hair and pencil watercolor texture in the input frame. Locked camera, gentle limited animation, restrained movement, no talking, no redesign. '
    if c not in {'8','27','21d'}:prompt+='Neutral mouth, NO SMILE. '
    if c in ADULT_EQUIP:prompt+=DOB
    job={'id':'v3_motion_cut'+c,'kind':'wan','seed':2202,'width':1280,'height':720,'length':frames,'steps':4,'prompt':prompt,'negative':NEG,'start_image':f'production_v3/stills/cut{c}_edit.png','out_prefix':'m13/production_v3/motion_cut'+c}
    save(R/f'manifests/motion_{c}.json',job)
    def execute():
        name=f'm13_v3_motion_{c}_input.png';shutil.copy2(P/job['start_image'],q.INP/name)
        g=q.wan_graph(dict(job,start_image_name=name));g['13']={'class_type':'VAEDecodeTiled','inputs':{'samples':['12',0],'vae':['4',0],'tile_size':512,'overlap':64,'temporal_size':16,'temporal_overlap':4}}
        _,hist,sec=q.run_comfy(job,g,5400);fs=q.collect_outputs(hist)
        if len(fs)<40:raise RuntimeError('Too few video frames')
        fd=R/f'clips/cut{c}_frames16';fd.mkdir(exist_ok=True)
        for i,src in enumerate(sorted(fs)):shutil.copy2(src,fd/f'{i:05d}.png')
        out=R/f'clips/cut{c}_motion.mp4'
        # Sample at 12fps and duplicate each drawing to 24fps. No optical interpolation.
        filters=f'fps=12,scale=1920:1080:flags=lanczos,fps=24,tpad=stop_mode=clone:stop_duration=1,trim=duration={r["seconds"]},setpts=PTS-STARTPTS'
        if c=='13':filters='fps=12,scale=1920:1080:flags=lanczos,fps=24,trim=duration=3,loop=loop=2:size=72:start=0,setpts=N/(24*TB),trim=duration=9'
        oldedit.ff(['-framerate','16','-i',str(fd/'%05d.png'),'-vf',filters,'-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',str(out)])
        return {'outputs':[str(out)],'seconds':sec,'source_frames':len(fs),'frame_rate':'24fps on twos'}
    return do_job('motion_'+c,execute,{'start_image':job['start_image'],'frames':frames})

def finish(rr,label,motion=False):
    clips=[]
    transition=R/'clips/cut6_transition.mp4'
    if motion and (R/'clips/cut6_motion.mp4').exists() and not transition.exists():
        oldedit.ff(['-loop','1','-t','3.5','-i',str(R/'stills/cut6a_edit.png'),'-i',str(R/'clips/cut6_motion.mp4'),'-filter_complex','[0:v]scale=1920:1080,fps=24,format=yuv420p,setsar=1,settb=AVTB,setpts=PTS-STARTPTS[a];[1:v]trim=duration=3.5,fps=24,format=yuv420p,setsar=1,settb=AVTB,setpts=PTS-STARTPTS[b];[a][b]xfade=transition=fade:duration=1:offset=2.5[v]','-map','[v]','-t','6','-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',str(transition)])
    for r in rr:
        c=r['cut'];comp=R/f'clips/cut{c}_composite.mp4';mov=R/f'clips/cut{c}_motion.mp4'
        # Composited sky/optics/UI take priority over generated footage, preserving physical star data and trajectory.
        if c=='6' and motion and transition.exists():chosen=transition
        elif comp.exists():chosen=comp
        elif motion and mov.exists():chosen=mov
        else:chosen=still_clip(r)
        clips.append(chosen)
    lst=R/f'edit/{label}.concat';lst.write_text(''.join(f"file '{f}'\n" for f in clips))
    out=R/f'previews/{label}.mp4';oldedit.ff(['-f','concat','-safe','0','-i',str(lst),'-c','copy','-movflags','+faststart',str(out)])
    probe=subprocess.run(['ffprobe','-v','error','-show_entries','stream=width,height,r_frame_rate,codec_type:format=duration','-of','json',str(out)],capture_output=True,text=True,check=True)
    save(R/f'manifests/{label}_validation.json',json.loads(probe.stdout))
    if motion:subprocess.run(['ffmpeg','-v','error','-i',str(out),'-f','null','-'],check=True)
    log('ASSEMBLED '+str(out));return out

def smoke():
    rr=prepare_refs();report('참조 이미지 조건 생성 시험')
    for c in ['27','2','17']:generate(c);contact([x for x in ['27','2','17'] if (R/f'stills/cut{x}_edit.png').exists()],'reference_smoke.jpg')
    report('참조 시험 3컷 생성 완료; 전체 재생성 준비')

def full():
    rr=prepare_refs();log('FULL REGENERATION START');report('전체 스틸 재생성')
    # Generate Qwen-conditioned shots together to reduce swapping; make hallway anchor before its matched shots.
    order=['27','2','17','13']+[r['cut'] for r in rr if r['cut'] not in {'3','21a','21c','27','2','17','13'} and (r['cut'] in ADULT or r['cut'] in CHILD or r['cut'] in {'1','12b','14'})]
    order+= ['6a']
    order+= [r['cut'] for r in rr if r['cut'] not in set(order)|{'3','21a','21c'}]
    for c in order:generate(c)
    composites(rr);contact([r['cut'] for r in rr],'all_shots.jpg');finish(rr,'animatic_v3');report('전체 스틸 가편집 완료; 인물 움직임 재생성')
    # Release the image model cache before the much larger video stage.
    q.api('/free',{'unload_models':True,'free_memory':True});time.sleep(3)
    # This project server's supervisor restarts it; clear image-model CPU/GPU caches before Wan.
    import signal
    pattern=r'^/home/westadmin/Documents/Codex/2026-11-18/new-chat-2/work/wan-opt/venv/bin/python /home/westadmin/models/ComfyUI/main.py .*--port 8198 '
    check=q.api('/queue')
    if not check.get('queue_running') and not check.get('queue_pending'):
        result=subprocess.run(['pgrep','-f',pattern],capture_output=True,text=True)
        server_pids=[int(x) for x in result.stdout.split()]
        if len(server_pids)==1:
            log('Restarting project ComfyUI to clear image-model caches before video stage')
            os.kill(server_pids[0],signal.SIGTERM)
            for _ in range(30):
                time.sleep(2)
                try:
                    q.api('/system_stats',timeout=2);break
                except Exception:pass
            else:raise RuntimeError('Project ComfyUI did not restart')
    motions=[r for r in rr if r['cut'] in MOTION and r['cut']!='17']
    motions.sort(key=lambda r:r['cut']!='27')
    for r in motions:wan(r)
    finish(rr,'workprint_v3',True);report('전체 영상 재생성 완료 · 무음 가편집 · 최종 육안 검수 필요');log('FULL REGENERATION COMPLETE')

if __name__=='__main__':
    try:
        if '--smoke' in sys.argv:smoke()
        else:full()
    except Exception as e:log('HALTED '+str(e));report('오류로 중단 · 로그 확인 필요');traceback.print_exc();sys.exit(1)
