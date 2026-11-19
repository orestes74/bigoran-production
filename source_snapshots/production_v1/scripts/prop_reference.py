import sys,shutil,json
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).parent));import produce as p
R=p.R;q=p.q
src=Image.open(R/'references/adult_dobsonian.png').convert('RGB')
d=ImageDraw.Draw(src);d.rectangle((315,0,478,130),fill='white');d.rectangle((0,448,178,492),fill='white')
canvas=Image.new('RGB',(768,768),'white');src.thumbnail((680,680));canvas.paste(src,((768-src.width)//2,(768-src.height)//2))
canvas.save(q.INP/'m13_adult_equipment_photo.png')
j=p.zjob('prop_adult','Flat hand-drawn pencil and watercolor prop illustration on white paper. Preserve EXACT reference silhouette and all mechanical geometry. A large white solid cylindrical Newtonian telescope in its black wooden Dobsonian rockerbox, two solid black side panels, wide round ground plate on floor, diagonal white tube with black rims, side-mounted small finder and focuser at upper front end. '+p.DOB+' No text, no people, no landscape.',2202)
g=q.zimage_graph(j)
g['20']={'class_type':'LoadImage','inputs':{'image':'m13_adult_equipment_photo.png'}}
g['21']={'class_type':'VAEEncode','inputs':{'pixels':['20',0],'vae':['3',0]}}
g['8']['inputs'].update(latent_image=['21',0],denoise=0.55,steps=12)
g['10']['inputs']['filename_prefix']='m13/production_v1/prop_adult_reference'
p.log('START reference-conditioned adult prop')
_,h,sec=q.run_comfy(j,g,900);f=q.collect_outputs(h)[0];shutil.copy2(f,R/'references/adult_dobsonian_illustrated.png');p.log(f'DONE prop {sec:.1f}s')
(R/'manifests/prop_graph.json').write_text(json.dumps(g,indent=2))
