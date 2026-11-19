#!/usr/bin/env python3
"""Durable model preparation -> real 3-shot smoke -> complete regeneration."""
import sys,time,subprocess,json,os,signal
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent));import render as r
R=r.R;PYTHON=sys.executable

def download_bytes():
    total=0
    for item in r.load(R/'manifests/new_models.json',[]):
        p=Path(item['local'])
        if p.exists():total+=p.stat().st_size
        else:
            part=p.with_suffix('.safetensors.part')
            if part.exists():total+=part.stat().st_size
            total+=sum(c.stat().st_size for c in part.parent.glob(part.name+'.chunk*'))
    return total

def child(script,args,logfile,model_prepare=False):
    with logfile.open('a') as log:
        proc=subprocess.Popen([PYTHON,str(script),*args],stdout=log,stderr=subprocess.STDOUT)
        started=time.monotonic();initial=download_bytes();previous=initial;previous_t=started
        while proc.poll() is None:
            if model_prepare:
                current=download_bytes();t=time.monotonic();speed=max(0,(current-initial)/max(1,t-started))
                total=sum(x['bytes'] for x in r.load(R/'manifests/new_models.json',[]))
                info={'stage':'모델 다운로드/무결성 검증','downloaded_GB':round(current/1e9,2),'total_GB':round(total/1e9,2),'MB_per_second':round(speed/1e6,2),'eta_minutes':round(max(0,total-current)/speed/60,1) if speed>0 else None,'child_pid':proc.pid,'elapsed_s':round(t-started)}
                r.save(R/'manifests/model_progress.json',info)
                r.report(f'모델 준비 중 · {info["downloaded_GB"]}/{info["total_GB"]} GB')
            time.sleep(15)
        if proc.returncode:raise RuntimeError(f'{script.name} exited {proc.returncode}')

def main():
    r.log('ORCHESTRATOR START');r.prepare_refs();r.report('전체 재생성 시작 · 모델 준비')
    child(R/'scripts/prepare_models.py',[],R/'logs/model_prepare.log',True)
    r.report('모델 해시 검증 완료 · 실제 참조 생성 3컷 시험')
    child(R/'scripts/render.py',['--smoke'],R/'logs/render_stdout.log')
    for cut in ['27','2','17']:
        p=R/f'stills/cut{cut}_edit.png'
        if not p.exists():raise RuntimeError('Smoke output missing '+cut)
        with r.Image.open(p) as im:
            if im.size!=(1280,720):raise RuntimeError('Wrong smoke output size')
    r.save(R/'manifests/smoke_status.json',{'actual_execution':'passed','outputs':['27','2','17'],'reference_conditioning':True,'character_match':'requires final visual review; not guaranteed by schema checks'})
    r.report('실제 참조 생성 시험 통과 · 전체 43컷 재생성')
    child(R/'scripts/render.py',[],R/'logs/render_stdout.log')
    r.log('ORCHESTRATOR COMPLETE')
if __name__=='__main__':
    try:main()
    except Exception as e:r.log('ORCHESTRATOR HALTED '+str(e));r.report('작업 오류로 중단 · logs 확인 필요');raise
