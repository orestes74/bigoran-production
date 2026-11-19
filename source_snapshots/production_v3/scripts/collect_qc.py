import sys,time,json,shutil
from pathlib import Path
P=Path('/home/westadmin/workspace/movie/m13/project/production_v3');sys.path.insert(0,str(P/'scripts'));import render as r
jobs={'M1':'840f250d-76ad-4ec2-9fb1-48223b565442','21d':'76168974-9509-4ffc-a21f-b2acdbf534f6'}
names={'M1':'cutM1_layout_first.png','21d':'cut21d_quiet_awe.png'}
status={};deadline=time.monotonic()+1800
while len(status)<len(jobs):
 if time.monotonic()>deadline:raise TimeoutError('QC collection timeout')
 for cut,pid in jobs.items():
  if cut in status:continue
  h=r.q.api('/history/'+pid).get(pid)
  if not h:continue
  if h.get('status',{}).get('status_str')=='error':status[cut]={'status':'failed','prompt_id':pid};continue
  if h.get('status',{}).get('completed'):
   files=r.q.collect_outputs(h)
   if not files:raise RuntimeError('QC output missing '+cut)
   dst=P/'qc/proposals'/names[cut];tmp=dst.with_suffix('.tmp');shutil.copy2(files[0],tmp);tmp.replace(dst)
   status[cut]={'status':'candidate ready for review','prompt_id':pid,'candidate':str(dst)}
   if cut=='21d':
    with r.Image.open(dst) as im:
     if im.size!=(1280,720):raise RuntimeError('Wrong corrected image size')
    target=P/'stills/cut21d_edit.png';tmp=target.with_suffix('.qc.tmp');shutil.copy2(dst,tmp);tmp.replace(target)
    status[cut]['status']='expression correction applied to workprint; final visual review pending'
    r.save(P/'manifests/qc_21d_applied.json',{'prompt_id':pid,'candidate':str(dst),'target':str(target),'original':str(P/'qc/originals/cut21d_before_expression.png'),'review':'automatic draft correction; final visual review pending'})
    completed=[k.removeprefix('still_') for k,v in r.load(r.STATE,{}).items() if k.startswith('still_') and v.get('status')=='done']
    r.contact(completed,'progress_contact.jpg')
   print(cut,'ready',flush=True)
 r.save(P/'manifests/qc_status.json',status)
 time.sleep(5)
