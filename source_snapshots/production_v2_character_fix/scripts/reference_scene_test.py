#!/usr/bin/env python3
from pathlib import Path
import sys,json,shutil
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
P=Path('/home/westadmin/workspace/movie/m13/project');R=P/'production_v2_character_fix'
sys.path.insert(0,str(P/'scripts'));import queue_runner as q
master=R/'comparisons/adult_A2202_hair_sheet_v3_2.png'
if not master.exists():raise RuntimeError('Hair master is not ready')
# Use the actual source-sheet head as an immutable drawing layer, not a text description.
sheet=Image.open(master).convert('RGB');head=sheet.crop((95,70,415,480))
a=np.asarray(head);paper=(a.min(axis=2)>210)
bg=Image.fromarray(np.where(paper,255,0).astype('uint8')).copy()
ImageDraw.floodfill(bg,(0,0),128)
alpha=Image.fromarray(np.where(np.asarray(bg)==128,0,255).astype('uint8'))
alpha=alpha.filter(ImageFilter.GaussianBlur(.55));head=head.convert('RGBA');head.putalpha(alpha)
head.save(R/'references/adult_A2202_head_master.png')
tests=[('office', 'A single 38-year-old Korean man, waist-up seated at a desk in a Korean corporate office at dawn, grey office shirt, partitioned desks, dual monitors seen at the sides, hunched shoulders, cool blue-grey lighting, no other people.',(485,105),(310,397),'#a4aeb9'),
('night','A single 38-year-old Korean man in a dark navy padded winter jacket in a Korean mountain clearing at night, shoulders-up portrait, sparse small white stars, blue-black pine silhouettes, deep indigo sky, neutral expression, no smile, no other people.',(470,85),(340,436),'#242f4b'),
('dawn','A single 38-year-old Korean man wearing a dark navy padded jacket at first dawn in a Korean mountain clearing, shoulders-up portrait, warm pale gold sunlight, distant blue mountain ridges, calm neutral expression BEFORE smiling, no other people.',(470,85),(340,436),'#d6c5a6')]
results=[]
for label,scene,pos,size,color in tests:
    canvas=Image.new('RGBA',(1280,720),color);h=head.resize(size,Image.Resampling.LANCZOS);canvas.alpha_composite(h,pos);canvas=canvas.convert('RGB')
    keep=Image.new('L',canvas.size,0);keep.paste(h.getchannel('A'),pos)
    canvas.save(q.INP/f'm13_identity_{label}_input.png')
    protection=keep.filter(ImageFilter.MaxFilter(101)).filter(ImageFilter.GaussianBlur(12))
    rgba=canvas.convert('RGBA');rgba.putalpha(protection);rgba.save(q.INP/f'm13_identity_{label}_mask.png')
    prompt=('Fine graphite pencil and delicate watercolor painting on softly textured cream paper. Same visual language as the input character sheet, detailed pencil hair strokes, restrained watercolor skin, natural facial proportions. '
            +scene+' The head is already finished in the input. Paint ONLY the clothing and background around the already finished head. Front-facing shoulders centered directly under the input neck. Do not paint a second head, second hair silhouette, second neck or second person. Keep the input face and haircut unchanged. Draw a continuous body naturally below the preserved neck, consistent anatomy. Full-bleed single illustration. No additional faces, no enlarged eyes, no flat vector cartoon style, no text, no logo, no green light or green props.')
    j=dict(prompt=prompt,width=1280,height=720,seed=2202,steps=12,out_prefix=f'm13/character_fix/reference_scene_{label}')
    g=q.zimage_graph(j)
    g['9']={'class_type':'VAEDecodeTiled','inputs':{'samples':['8',0],'vae':['3',0],'tile_size':512,'overlap':64,'temporal_size':64,'temporal_overlap':8}}
    g['20']={'class_type':'LoadImage','inputs':{'image':f'm13_identity_{label}_input.png'}}
    g['21']={'class_type':'LoadImage','inputs':{'image':f'm13_identity_{label}_mask.png'}}
    g['22']={'class_type':'VAEEncode','inputs':{'pixels':['20',0],'vae':['3',0]}}
    # LoadImage mask is inverse alpha, so only the scene/body is editable.
    g['23']={'class_type':'SetLatentNoiseMask','inputs':{'samples':['22',0],'mask':['21',1]}}
    g['8']['inputs'].update(latent_image=['23',0],denoise=0.88)
    print('START scene',label,flush=True);pid,hist,sec=q.run_comfy(j,g,900)
    gen=Image.open(q.collect_outputs(hist)[0]).convert('RGB')
    result=Image.composite(canvas,gen,keep);dst=R/f'comparisons/reference_scene_{label}.png';result.save(dst)
    km=np.asarray(keep)==255;diff=int(np.any(np.asarray(result)[km]!=np.asarray(canvas)[km],axis=1).sum());assert diff==0
    item={'name':label,'source':str(master),'head_source':str(R/'references/adult_A2202_head_master.png'),'seconds':sec,'protected_face_pixel_changes':diff,'output':str(dst),'workflow':g}
    (R/f'manifests/reference_scene_{label}.json').write_text(json.dumps(item,indent=2));results.append(item);print('DONE scene',label,sec,flush=True)
contact=Image.new('RGB',(1920,400),'#e8e1d5')
for i,it in enumerate(results):
    im=Image.open(it['output']).resize((640,360));contact.paste(im,(i*640,0));ImageDraw.Draw(contact).text((i*640+12,370),it['name']+' / original sheet face',fill='black')
contact.save(R/'comparisons/reference_scenes_v3.jpg')
print(R/'comparisons/reference_scenes_v3.jpg')
