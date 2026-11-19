#!/usr/bin/env python3
"""Local-only resumable production. Existing work is never replaced."""
import sys, json, time, shutil, re, subprocess, datetime, traceback
from pathlib import Path
sys.path.insert(0, '/home/westadmin/workspace/movie/m13/project/scripts')
import queue_runner as q
from PIL import Image, ImageDraw, ImageFont
P=q.P; R=P/'production_v1'; STATE=R/'manifests/state.json'
STYLE=('Hand-drawn flat 2D animated film still, soft graphite pencil outlines, watercolor and gouache, '
       'visible paper grain, understated Korean characters, natural small eyes, nostalgic softness, '
       'muted palette, full-bleed widescreen composition, no readable text, no logos, no speech. ')
ADULT=('The same 38-year-old Korean man, gentle oval face, natural almond-shaped eyes, mature facial proportions, '
       'medium-length black hair partially covering his ears with soft longer layers reaching his nape, '
       'no cropped sides, no beard, no glasses. ')
CHILD=('A delicate-featured 10-year-old Korean boy with a neat 1990s bowl haircut, natural child proportions, '
       'faded navy long-sleeved sweater, grey trousers. ')
REFRACTOR=('A small slender grey-blue refracting telescope with a black front lens hood, rear diagonal eyepiece, '
           'empty finder bracket, mounted on a thin silver aluminum tripod, matching the childhood reference. ')
DOB=('A 12-inch solid-tube Newtonian reflector on a floor-standing Dobsonian rocker mount: '
     'a very broad long WHITE cylindrical tube with black rims, side-facing focuser and small finder near its OPEN FRONT end, '
     'the lower rear half cradled between TWO BLACK UPRIGHT SIDE PANELS resting directly on a BLACK ROUND GROUND BOARD. '
     'The tube diameter is 35 centimeters and its length 150 centimeters. The circular base sits flat on the ground. '
     'No tripod legs, no pier, no equatorial mount, no rear eyepiece, no truss poles. ')
NEG=('photorealism, live action, 3D render, glossy anime, giant eyes, chibi, different face, short cropped hair, '
     'speaking, lip sync, telescope morphing, tripod under the adult telescope, equatorial mount, '
     'readable text, logos, watermark, green objects, green lighting, moving camera, flickering texture')

def save(p,x):
    t=p.with_suffix('.tmp');t.write_text(json.dumps(x,ensure_ascii=False,indent=2));t.replace(p)
def log(x):
    s=f'{datetime.datetime.now().isoformat(timespec="seconds")} {x}';print(s,flush=True)
    with (R/'logs/production.log').open('a') as f:f.write(s+'\n')
def state():return json.loads(STATE.read_text()) if STATE.exists() else {}
def still(j):
    s=state()
    if s.get(j['id'],{}).get('status')=='done':return
    if shutil.disk_usage(R).free<100e9:raise RuntimeError('Less than 100 GB free')
    s[j['id']]={'status':'running','job':j};save(STATE,s);log('START '+j['id'])
    _,h,sec=q.run_comfy(j,q.zimage_graph(j),900)
    fs=q.collect_outputs(h)
    if not fs:raise RuntimeError('No image output')
    dst=R/j['dest'];dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(fs[0],dst)
    s[j['id']]={'status':'done','seconds':sec,'output':str(dst),'job':j};save(STATE,s);log(f'DONE {j["id"]} {sec:.1f}s')
def zjob(cut,scene,seed=2202,suffix='a'):
    return dict(id=f'cut{cut}_{suffix}',kind='zimage',width=1280,height=720,steps=8,seed=seed,
                prompt=STYLE+scene,out_prefix=f'm13/production_v1/cut{cut}_{suffix}',dest=f'stills/cut{cut}_{suffix}.png')
SMOKE=[zjob('05',CHILD+REFRACTOR+'1990s Korean apartment rooftop at night, grey concrete, water tank, TV antennas, warm sodium glow. Wide side view of the boy holding the telescope, beginning to aim it upward, mouth closed. Faded paper sepia palette.'),
       zjob('17',ADULT+'Wearing a dark navy padded jacket, standing on the far right of a Korean mountain clearing beside '+DOB+'He rubs his neck and looks up, neutral expression. Wide shot, three quarters of the image is deep indigo empty sky with sparse white stars. Blue-black pine silhouettes. No green light.'),
       zjob('27',ADULT+'Close-up at cold pre-dawn in a Korean mountain clearing, dark navy padded jacket, head uncovered, breeze moving the longer hair at his ears and nape, calm neutral face and closed mouth BEFORE his first smile, dim golden side light, indigo mountain ridges. No telescope in frame.')]

def contact(jobs,name):
    tiles=[]
    for j in jobs:
        f=R/j['dest']
        if not f.exists():continue
        im=Image.open(f).convert('RGB');im.thumbnail((640,360))
        tile=Image.new('RGB',(640,390),'#e8e1d5');tile.paste(im,(0,0));ImageDraw.Draw(tile).text((12,366),j['id'],fill='black');tiles.append(tile)
    if not tiles:return
    canvas=Image.new('RGB',(640*min(3,len(tiles)),390*((len(tiles)+2)//3)),'#e8e1d5')
    for i,im in enumerate(tiles):canvas.paste(im,((i%3)*640,(i//3)*390))
    canvas.save(R/'previews'/name)

def rows():
    found=[]
    for line in (P/'BIGORAN_STORYBOARD_FINAL.md').read_text().splitlines():
        m=re.match(r'^\| (\d+[a-d]?|M[1-5]) \| (\d+)s \|',line)
        if m:
            bits=[b.strip() for b in line.split('|')[1:-1]]
            prompts=re.findall(r'`([^`]+)`',bits[4])
            found.append({'cut':m[1],'seconds':int(m[2]),'description':bits[2],'sound':bits[3],'scene':' / '.join(prompts)})
    return found

def setup():
    rr=rows();save(R/'manifests/cuts.json',rr)
    (R/'edit/audio_cue_list.md').write_text('# 현장음 목록\n\n대사·음악·웃음소리 없음. 17번 마지막 2초 이상 완전 무음.\n\n'+'\n'.join(f'- {r["cut"]} ({r["seconds"]}s): {r["sound"]}' for r in rr))
    log(f'PLAN {len(rr)} shots, {sum(r["seconds"] for r in rr)}s; M13 21a/21c require user photo')
    return rr
if __name__=='__main__':
    setup()
    for j in SMOKE:still(j)
    contact(SMOKE,'corrected_three_shots.jpg')
