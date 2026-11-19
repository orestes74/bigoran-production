import sys,json,shutil,hashlib
from pathlib import Path
from PIL import Image
P=Path('/home/westadmin/workspace/movie/m13/project/production_v3');sys.path.insert(0,str(P/'scripts'));import render as r
# Remove duplicated visible faces from the hands-only insert without reinterpreting its design.
src=P/'stills/cut12a_edit.png';backup=P/'qc/originals/cut12a_before_crop.png'
if not backup.exists():shutil.copy2(src,backup)
hand=Image.open(backup).convert('RGB').crop((135,350,775,710)).resize((1280,720),Image.Resampling.LANCZOS)
out=P/'qc/proposals/cut12a_hands_only.png';hand.save(out);shutil.copy2(out,src)
r.save(P/'manifests/qc_12a.json',{'fix':'hands-only insert cropped to exclude duplicate faces','original':str(backup),'crop':[135,350,775,710],'current':str(src),'sha256':hashlib.file_digest(src.open('rb'),'sha256').hexdigest()})
prompt=('Edit Picture 1, which is the apartment doorway layout. Keep its door frame, camera position, floor, corridor and shoe cabinet exactly as they are. '
        'Add ONE full-body Korean man from Picture 2 at the LEFT side of the doorway, stepping OUT of the apartment toward the corridor. '
        'Preserve the precise face, pencil/watercolor character design and neat slightly longer layered hair of Picture 2. He wears a dark navy padded jacket and grey trousers. '
        'He carries ONLY the detached WHITE cylindrical telescope TUBE from Picture 3 horizontally across his shoulder using both hands. '
        'The black rocker base stays out of this picture. Tube diameter 35 cm, length 150 cm, almost the length of his full body. '
        'ONE man only. His head is naturally attached to his full body at the doorway. '
        'The LOWER foreground shows ONLY the apartment FLOOR, no close-up head or portrait at the bottom edge. '
        'Early evening pale blue light. Gentle closed neutral lips. Single continuous hand-drawn pencil and watercolor scene, no collage, no lettering.')
g=r.qwen_graph('M1',prompt)
for node,name in [('20','m13_v3_hall_anchor.png'),('21','m13_v3_adult.png'),('22','m13_v3_dobsonian.png')]:g[node]['inputs']['image']=name
g['11']['inputs']['filename_prefix']='m13/production_v3/qc_M1_layout_first'
r.save(P/'manifests/qc_M1_graph.json',{'image_roles':{'1':'hallway layout','2':'actor identity','3':'telescope only'},'prompt':prompt,'workflow':g})
r.log('QC START M1 layout-first image edit')
_,hist,sec=r.q.run_comfy({},g,1800);f=r.q.collect_outputs(hist)[0];out=P/'qc/proposals/cutM1_layout_first.png';shutil.copy2(f,out)
r.log('QC CANDIDATE M1 '+str(out));print(out,flush=True)
