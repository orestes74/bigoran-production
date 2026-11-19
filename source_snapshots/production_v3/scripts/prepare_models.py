#!/usr/bin/env python3
import urllib.request,json,hashlib,subprocess,shutil,time,concurrent.futures,math
from pathlib import Path
P=Path('/home/westadmin/workspace/movie/m13/project/production_v3');M=Path('/home/westadmin/models/ComfyUI/models')
TARGETS=[('Comfy-Org/Qwen-Image-Edit','split_files/diffusion_models/qwen_image_edit_2511_fp8mixed.safetensors','diffusion_models'),('Comfy-Org/Qwen-Image','split_files/text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors','text_encoders'),('Comfy-Org/Qwen-Image','split_files/vae/qwen_image_vae.safetensors','vae')]
cache={};manifest=[]
for repo,path,subdir in TARGETS:
    if repo not in cache:cache[repo]=json.load(urllib.request.urlopen('https://huggingface.co/api/models/'+repo+'?blobs=true',timeout=45))
    d=cache[repo]
    if d.get('cardData',{}).get('license')!='apache-2.0':raise RuntimeError('Unexpected model license')
    f=next(f for f in d['siblings'] if f['rfilename']==path);dst=M/subdir/Path(path).name
    item={'repo':repo,'revision':d['sha'],'remote_path':path,'bytes':f['size'],'sha256':f['lfs']['sha256'],'license':'Apache-2.0','local':str(dst)}
    manifest.append(item)
(P/'manifests/new_models.json').write_text(json.dumps(manifest,indent=2))
print('TOTAL',sum(x['bytes'] for x in manifest)/1e9,'GB',flush=True)
for item in manifest:
    dst=Path(item['local']);tmp=dst.with_suffix('.safetensors.part');dst.parent.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(M).free<150e9:raise RuntimeError('Disk reserve below 150 GB')
    if not dst.exists():
        url='https://huggingface.co/'+item['repo']+'/resolve/'+item['revision']+'/'+item['remote_path']
        print('DOWNLOAD',dst.name,flush=True)
        prefix=tmp.stat().st_size if tmp.exists() else 0
        if prefix < item['bytes']:
            length=item['bytes']-prefix
            count=min(6,max(1,math.ceil(length/1e9)))
            span=math.ceil(length/count)
            parts=[]
            def get_part(spec):
                idx,start,end,path=spec
                expected=end-start+1
                for attempt in range(3):
                    current=path.stat().st_size if path.exists() else 0
                    if current==expected:return
                    if current>expected:raise RuntimeError('Oversized range part')
                    try:
                        req=urllib.request.Request(url,headers={'Range':f'bytes={start+current}-{end}','User-Agent':'Bigoran-local-production/3.0'})
                        with urllib.request.urlopen(req,timeout=120) as response:
                            if response.status!=206:raise RuntimeError('Server did not honor byte range')
                            content_range=response.headers.get('Content-Range','')
                            if not content_range.startswith(f'bytes {start+current}-'):raise RuntimeError('Wrong content range')
                            with path.open('ab') as writer:
                                while block:=response.read(2**20):
                                    writer.write(block)
                                    if writer.tell()>expected:raise RuntimeError('Range overrun')
                        if path.stat().st_size!=expected:raise RuntimeError('Incomplete range')
                        return
                    except Exception:
                        if attempt==2:raise
                        time.sleep(3)
            for idx in range(count):
                start=prefix+idx*span;end=min(item['bytes']-1,start+span-1)
                if start<=end:parts.append((idx,start,end,tmp.with_name(tmp.name+f'.chunk{idx}')))
            print('RANGE DOWNLOAD',count,'connections, preserved prefix',prefix,flush=True)
            with concurrent.futures.ThreadPoolExecutor(max_workers=count) as pool:
                futures=[pool.submit(get_part,part) for part in parts]
                for future in concurrent.futures.as_completed(futures):future.result();print('RANGE FINISHED',flush=True)
            with tmp.open('ab') as writer:
                for _,_,_,part in parts:
                    with part.open('rb') as reader:shutil.copyfileobj(reader,writer,2**20)
                    part.unlink()
        if tmp.stat().st_size!=item['bytes']:raise RuntimeError('Downloaded size mismatch')
        actual=hashlib.file_digest(tmp.open('rb'),'sha256').hexdigest()
        if actual!=item['sha256']:raise RuntimeError('Downloaded hash mismatch')
        tmp.rename(dst)
    else:
        actual=hashlib.file_digest(dst.open('rb'),'sha256').hexdigest()
        if actual!=item['sha256']:raise RuntimeError('Existing model hash mismatch')
    item['verified']=True
    (P/'manifests/new_models.json').write_text(json.dumps(manifest,indent=2))
    print('VERIFIED',dst.name,flush=True)
print('MODELS READY',flush=True)
