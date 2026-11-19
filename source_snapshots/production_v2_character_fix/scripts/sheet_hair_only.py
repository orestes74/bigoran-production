#!/usr/bin/env python3
from pathlib import Path
import sys,json,shutil
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
P=Path('/home/westadmin/workspace/movie/m13/project');R=P/'production_v2_character_fix'
sys.path.insert(0,str(P/'scripts'));import queue_runner as q
src=P/'style_bible/faces/adult_A_s2202.png';base=Image.open(src).convert('RGB')
# Explicitly defined hair regions, with all original facial skin/ears removed from the edit mask.
mask=Image.new('L',base.size,0);d=ImageDraw.Draw(mask)
hairs=[[(98,64),(396,64),(413,205),(398,322),(367,349),(348,318),(350,243),(329,207),(292,180),(243,181),(204,199),(171,230),(156,299),(139,330),(111,300),(99,208)],
[(487,66),(794,66),(812,203),(801,319),(768,350),(747,319),(750,285),(717,244),(670,222),(619,199),(586,222),(558,273),(551,305),(525,340),(498,312),(488,209)],
[(866,68),(1228,68),(1240,240),(1202,367),(1156,439),(1115,457),(1093,411),(1096,338),(1055,289),(1003,269),(949,219),(911,246),(892,244),(876,179)]]
faces=[[(178,239),(207,207),(244,186),(289,185),(325,204),(339,251),(350,285),(363,287),(385,307),(379,336),(350,359),(333,402),(284,436),(243,441),(202,418),(169,379),(155,353),(129,341),(119,317),(126,292),(147,285),(159,257)],
[(559,275),(582,235),(607,213),(634,233),(671,255),(713,277),(747,283),(764,286),(783,305),(785,331),(764,353),(741,368),(713,414),(671,437),(626,441),(586,417),(558,378),(542,355),(524,344),(515,318),(520,297),(536,289)],
[(934,245),(954,268),(1011,286),(1046,309),(1061,294),(1080,284),(1097,292),(1108,315),(1106,342),(1086,366),(1090,397),(1120,437),(1139,467),(1041,507),(993,484),(1005,432),(959,425),(937,408),(939,379),(913,367),(911,354),(898,341),(910,320),(921,298),(920,273)]]
for x in hairs:d.polygon(x,fill=255)
for x in faces:d.polygon(x,fill=0)
# Seed only a short nape extension, using sampled hair color, so length is actually changed.
primer=base.copy();pd=ImageDraw.Draw(primer)
for poly in [[(1130,342),(1179,333),(1159,390),(1145,414),(1130,437),(1113,419),(1105,390)],[(126,227),(145,239),(140,281),(128,299),(119,283)],[(377,227),(390,223),(393,267),(381,292),(371,284)],[(502,235),(520,237),(517,290),(505,310),(495,291)],[(785,234),(798,230),(800,284),(786,311),(777,291)]]:
    pd.polygon(poly,fill=(75,69,59))
primer=Image.composite(primer,base,mask)
primer.save(q.INP/'m13_sheet_A2202_hair_primer.png')
rgba=primer.convert('RGBA');rgba.putalpha(Image.eval(mask,lambda x:255-x));rgba.save(q.INP/'m13_sheet_A2202_hair_mask.png')
mask.save(R/'references/adult_A2202_hair_mask.png');shutil.copy2(src,R/'references/adult_A2202_original.png')
prompt=('Original pencil and watercolor character reference sheet on cream paper, three views of the SAME Korean adult man. '
        'Complete the hair only. Black layered hair that is a little longer than the input: fuller sideburns just grazing the upper ears, '
        'soft side-swept fringe, and a natural tapered nape two centimeters longer. The back view has short wispy strands down the upper nape. '
        'Keep a neat masculine layered cut, NOT a bob, NOT jaw-length hair, NOT shoulder length. '
        'Fine individual graphite hair strokes, muted watercolor, cream paper texture exactly matching the input. '
        'Same face, same eyes, same nose, same mouth, same jaw, same age, same shirt, same pose, same sheet layout, no scenery, no letters.')
results=[]
for i,denoise in enumerate([.62,.85]):
    jid=f'adult_A2202_hair_sheet_v3_{i+1}';job=dict(prompt=prompt,width=1280,height=720,seed=2202,steps=12,out_prefix='m13/character_fix/'+jid)
    g=q.zimage_graph(job)
    g['9']={'class_type':'VAEDecodeTiled','inputs':{'samples':['8',0],'vae':['3',0],'tile_size':512,'overlap':64,'temporal_size':64,'temporal_overlap':8}}
    g['20']={'class_type':'LoadImage','inputs':{'image':'m13_sheet_A2202_hair_primer.png'}}
    g['21']={'class_type':'LoadImage','inputs':{'image':'m13_sheet_A2202_hair_mask.png'}}
    g['22']={'class_type':'VAEEncode','inputs':{'pixels':['20',0],'vae':['3',0]}}
    g['23']={'class_type':'SetLatentNoiseMask','inputs':{'samples':['22',0],'mask':['21',1]}}
    g['8']['inputs'].update(latent_image=['23',0],denoise=denoise)
    print('START',jid,flush=True)
    pid,h,sec=q.run_comfy(job,g,900);gen=Image.open(q.collect_outputs(h)[0]).convert('RGB')
    out=Image.composite(gen,base,mask);dst=R/f'comparisons/{jid}.png';out.save(dst)
    m=np.asarray(mask)==0;delta=int(np.any(np.asarray(out)[m]!=np.asarray(base)[m],axis=1).sum());assert delta==0
    results.append({'file':str(dst),'changed_pixels_outside_hair':delta,'seconds':sec,'denoise':denoise})
    (R/f'manifests/{jid}.json').write_text(json.dumps({'source':str(src),'prompt':prompt,'workflow':g,'result':results[-1]},indent=2))
    print('DONE',jid,sec,flush=True)
canvas=Image.new('RGB',(1280,3*400),'#e8e1d5')
for n,(label,im) in enumerate([('ORIGINAL PREVIEW SHEET',base),('HAIR ONLY / 1',Image.open(results[0]['file'])),('HAIR ONLY / 2',Image.open(results[1]['file']))]):
    im.thumbnail((1280,370));canvas.paste(im,((1280-im.width)//2,n*400));ImageDraw.Draw(canvas).text((12,n*400+376),label,fill='black')
canvas.save(R/'comparisons/adult_preview_hair_only_v3.jpg')
print(R/'comparisons/adult_preview_hair_only_v3.jpg')
