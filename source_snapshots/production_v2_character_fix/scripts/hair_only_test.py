#!/usr/bin/env python3
"""Local hair-only study. Original face/background pixels are restored exactly."""
from pathlib import Path
import sys,json,shutil,hashlib
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
P=Path('/home/westadmin/workspace/movie/m13/project')
R=P/'production_v2_character_fix'
sys.path.insert(0,str(P/'scripts'));import queue_runner as q
src=P/'stills/pilot_start/cut27/cut27_s2202.png'
base=Image.open(src).convert('RGB');shutil.copy2(src,R/'references/original_pilot27.png')
# Narrow regions around existing hair; all facial features and the jacket stay protected.
mask=Image.new('L',base.size,0);d=ImageDraw.Draw(mask)
d.polygon([(465,26),(827,26),(856,169),(853,342),(813,400),(788,357),(784,268),(767,187),(741,141),(583,144),(538,166),(524,240),(522,332),(487,371),(459,327)],fill=255)
# Facial skin and visible ears are immutable, including original forehead and jaw contour.
d.polygon([(581,142),(618,151),(651,137),(691,147),(730,130),(753,149),(772,196),(786,255),(801,257),(813,282),(811,325),(785,345),(773,393),(738,429),(686,452),(645,454),(591,436),(548,395),(529,353),(510,345),(496,316),(495,278),(506,258),(522,260),(527,209),(540,178)],fill=0)
# Only the outer edges receive a 2 px feather; preserve the protected original face exactly.
mask.save(R/'references/pilot_hair_edit_mask.png');base.save(q.INP/'m13_fix_pilot27_source.png')
rgba=base.convert('RGBA');rgba.putalpha(Image.eval(mask,lambda x:255-x));rgba.save(q.INP/'m13_fix_pilot27_masked.png')
style=('Hand-drawn flat 2D watercolor animated film. Edit only the hair of this exact Korean man. '
       'Same face, forehead, eyebrows, eyes, nose, lips, jaw, skin, age, expression, head angle, jacket, lighting and background. '
       'His existing masculine layered black haircut is only a little longer: slightly fuller natural side hair over the top of the ears, '
       'subtle longer strands at the nape, short of the jawline. Ears remain partly visible, no chin-length bob, no shoulder-length hair, '
       'no center-parted curtain hairstyle, no change to facial features, no text. Soft graphite and watercolor texture identical to input.')
results=[]
for i,denoise in enumerate([.45,.62]):
    jid=f'pilot27_hair_only_{i+1}'
    job=dict(id=jid,prompt=style,width=1280,height=720,seed=2202,steps=12,out_prefix=f'm13/character_fix/{jid}')
    g=q.zimage_graph(job)
    g['20']={'class_type':'LoadImage','inputs':{'image':'m13_fix_pilot27_source.png'}}
    g['21']={'class_type':'LoadImage','inputs':{'image':'m13_fix_pilot27_masked.png'}}
    g['22']={'class_type':'VAEEncode','inputs':{'pixels':['20',0],'vae':['3',0]}}
    g['23']={'class_type':'SetLatentNoiseMask','inputs':{'samples':['22',0],'mask':['21',1]}}
    g['8']['inputs'].update(latent_image=['23',0],denoise=denoise)
    pid,h,sec=q.run_comfy(job,g,900);generated=Image.open(q.collect_outputs(h)[0]).convert('RGB')
    result=Image.composite(generated,base,mask)
    dst=R/f'comparisons/{jid}.png';result.save(dst)
    # Assert that every pixel outside the hair edit mask is exactly unchanged.
    a=np.asarray(base);b=np.asarray(result);m=np.asarray(mask)==0
    changed_outside=int(np.any(a[m]!=b[m],axis=1).sum())
    assert changed_outside==0
    results.append({'file':str(dst),'denoise':denoise,'seconds':sec,'prompt_id':pid,'changed_pixels_outside_hair':changed_outside})
    (R/f'manifests/{jid}.json').write_text(json.dumps({'job':job,'graph':g,'result':results[-1]},indent=2))
# Contact sheet intentionally includes the failed full-production face for diagnosis.
images=[('ORIGINAL PILOT',base),('HAIR ONLY / 0.45',Image.open(results[0]['file'])),('HAIR ONLY / 0.62',Image.open(results[1]['file'])),('CURRENT WORKPRINT (MISMATCH)',Image.open(P/'production_v1/stills/cut27_edit.png'))]
canvas=Image.new('RGB',(1280,780),'#e8e1d5')
for i,(label,im) in enumerate(images):
    canvas.paste(im.resize((640,360)),((i%2)*640,(i//2)*390));ImageDraw.Draw(canvas).text(((i%2)*640+10,(i//2)*390+368),label,fill='black')
canvas.save(R/'comparisons/pilot_hair_only_comparison.jpg')
(R/'manifests/results.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
