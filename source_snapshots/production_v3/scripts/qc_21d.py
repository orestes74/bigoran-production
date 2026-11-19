import sys,json,shutil
from pathlib import Path
from PIL import Image
P=Path('/home/westadmin/workspace/movie/m13/project/production_v3');sys.path.insert(0,str(P/'scripts'));import render as r
source=P/'stills/cut21d_edit.png';backup=P/'qc/originals/cut21d_before_expression.png'
if not backup.exists():shutil.copy2(source,backup)
crop=Image.open(backup).convert('RGB').crop((270,0,910,360)).resize((1280,720),Image.Resampling.LANCZOS)
crop.save(r.q.INP/'m13_v3_21d_face_reframe.png')
prompt=('Edit the illustrated close-up in Picture 1. Keep this close-up framing, the same character identity, facial proportions, haircut, '
        'navy padded collar, paper texture, pencil strokes and blue night lighting. Picture 2 is the SAME character design reference. '
        'Change ONLY his expression to QUIET WORDLESS AWE: eyebrows gently relaxed into their natural smooth shape, '
        'no tension between the eyebrows, eyes still and slightly unfocused, jaw slack by only a few millimeters, lips gently parted. '
        'He is stunned into silence by the stars, with a soft blank absorbed expression. Mouth opening is VERY SMALL, not shouting. '
        'No smile. No frown. One face only. Single pencil and watercolor film frame, not a montage or model sheet.')
g=r.qwen_graph('M1',prompt)
g['20']['inputs']['image']='m13_v3_21d_face_reframe.png';g['21']['inputs']['image']='m13_v3_adult.png'
for node in ['6','7']:g[node]['inputs'].pop('image3',None)
g.pop('22',None);g['7']['inputs']['prompt']=r.NEG+', angry, anger, furious, shouting, screaming, frowning, furrowed eyebrows, exaggerated open mouth'
g['11']['inputs']['filename_prefix']='m13/production_v3/qc_21d_quiet_awe'
r.save(P/'manifests/qc_21d_graph.json',{'prompt':prompt,'workflow':g,'original':str(backup),'crop':[270,0,910,360]})
r.log('QC START 21d quiet-awe expression')
_,hist,sec=r.q.run_comfy({},g,1800);f=r.q.collect_outputs(hist)[0];out=P/'qc/proposals/cut21d_quiet_awe.png';shutil.copy2(f,out)
r.log('QC CANDIDATE 21d '+str(out));print(out,flush=True)
