#!/usr/bin/env python3
"""THE BLANK FIELD / 비고란 — 야간 무인 생성 큐.

- manifests/jobs.json 을 루프마다 다시 읽는다(실행 중 작업 추가 가능).
- 상태는 manifests/state.json: pending/running/done/failed.
- 완료(done) 항목은 건너뛰고, 실패 항목은 최대 3회까지만 시도한다.
- 연속 3회 실패, 디스크 여유 100GB 미만, 마감(07:00 KST) 시 새 작업을 시작하지 않는다.
- kind=report 작업은 마감과 관계없이 마지막에 실행한다.
"""
import json, os, shutil, subprocess, sys, time, datetime, urllib.request, urllib.error, pathlib, traceback

P = pathlib.Path('/home/westadmin/workspace/movie/m13/project')
JOBS = P / 'manifests/jobs.json'
STATE = P / 'manifests/state.json'
LOGD = P / 'logs/jobs'
HB = P / 'logs/heartbeat.txt'
QLOG = P / 'logs/queue.log'
OUT = P / 'comfy/output'
INP = P / 'comfy/input'
BASE = 'http://127.0.0.1:8198'
KST = datetime.timezone(datetime.timedelta(hours=9))
MAX_ATTEMPTS = 3
MIN_FREE_GB = 100
DEADLINE = os.environ.get('M13_DEADLINE', '07:00')  # 이 시각 이후 새 생성 시작 금지
HARD_STOP = os.environ.get('M13_HARDSTOP', '07:30')

def now(): return datetime.datetime.now(KST)

def log(msg):
    line = f'[{now():%F %T %Z}] {msg}'
    print(line, flush=True)
    with open(QLOG, 'a') as f: f.write(line + '\n')

def past(hhmm):
    t = now(); h, m = map(int, hhmm.split(':'))
    cut = t.replace(hour=h, minute=m, second=0, microsecond=0)
    # 자정 이전(저녁)에 시작한 경우 다음날 아침이 기준
    if t.hour >= 12: return False
    return t >= cut

def load(p, default):
    try: return json.loads(p.read_text())
    except Exception: return default

def save(p, obj):
    tmp = p.with_suffix('.tmp'); tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False)); tmp.replace(p)

def heartbeat(state, cur):
    done = [k for k, v in state.items() if v.get('status') == 'done']
    last = max(done, key=lambda k: state[k].get('finished', ''), default=None)
    HB.write_text(f'{now():%F %T %Z}\ncurrent={cur}\nlast_done={last}\ndone={len(done)}\n')

def api(ep, data=None, timeout=60):
    req = urllib.request.Request(BASE + ep, data=json.dumps(data).encode() if data is not None else None,
                                 headers={'Content-Type': 'application/json'} if data is not None else {})
    with urllib.request.urlopen(req, timeout=timeout) as f:
        payload = f.read()
        return json.loads(payload) if payload.strip() else {}

# ---------------- 워크플로 ----------------
def zimage_graph(job):
    return {
        '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'z_image_turbo_bf16.safetensors', 'weight_dtype': 'default'}},
        '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_3_4b.safetensors', 'type': 'lumina2', 'device': 'default'}},
        '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'ae.safetensors'}},
        '4': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['1', 0], 'shift': job.get('shift', 3.0)}},
        '5': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['2', 0], 'text': job['prompt']}},
        '6': {'class_type': 'ConditioningZeroOut', 'inputs': {'conditioning': ['5', 0]}},
        '7': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': job['width'], 'height': job['height'], 'batch_size': 1}},
        '8': {'class_type': 'KSampler', 'inputs': {'model': ['4', 0], 'seed': job['seed'], 'steps': job.get('steps', 8), 'cfg': 1.0,
              'sampler_name': 'res_multistep', 'scheduler': 'simple', 'positive': ['5', 0], 'negative': ['6', 0],
              'latent_image': ['7', 0], 'denoise': 1.0}},
        '9': {'class_type': 'VAEDecode', 'inputs': {'samples': ['8', 0], 'vae': ['3', 0]}},
        '10': {'class_type': 'SaveImage', 'inputs': {'images': ['9', 0], 'filename_prefix': job['out_prefix']}},
    }

def wan_graph(job):
    steps = job.get('steps', 4); split = steps // 2
    accel = steps == 4
    hi_model, lo_model = ['1', 0], ['2', 0]
    g = {
        '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors', 'weight_dtype': 'default'}},
        '2': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors', 'weight_dtype': 'default'}},
        '3': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'umt5_xxl_fp8_e4m3fn_scaled.safetensors', 'type': 'wan', 'device': 'default'}},
        '4': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'wan_2.1_vae.safetensors'}},
        '5': {'class_type': 'LoadImage', 'inputs': {'image': job['start_image_name']}},
        '6': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['3', 0], 'text': job['prompt']}},
        '7': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['3', 0], 'text': job['negative']}},
        '8': {'class_type': 'WanImageToVideo', 'inputs': {'positive': ['6', 0], 'negative': ['7', 0], 'vae': ['4', 0],
              'width': job['width'], 'height': job['height'], 'length': job.get('length', 81), 'batch_size': 1, 'start_image': ['5', 0]}},
        '13': {'class_type': 'VAEDecode', 'inputs': {'samples': ['12', 0], 'vae': ['4', 0]}},
        '14': {'class_type': 'SaveImage', 'inputs': {'images': ['13', 0], 'filename_prefix': job['out_prefix']}},
    }
    if accel:
        g['15'] = {'class_type': 'LoraLoaderModelOnly', 'inputs': {'model': ['1', 0], 'lora_name': 'lightx2v_1022_high_native.safetensors', 'strength_model': 1.0}}
        g['16'] = {'class_type': 'LoraLoaderModelOnly', 'inputs': {'model': ['2', 0], 'lora_name': 'lightx2v_1022_low_native.safetensors', 'strength_model': 1.0}}
        hi_model, lo_model = ['15', 0], ['16', 0]
    shift = 5.0 if accel else 8.0
    cfg = 1.0 if accel else 3.5
    g['9'] = {'class_type': 'ModelSamplingSD3', 'inputs': {'model': hi_model, 'shift': shift}}
    g['10'] = {'class_type': 'ModelSamplingSD3', 'inputs': {'model': lo_model, 'shift': shift}}
    common = {'noise_seed': job['seed'], 'steps': steps, 'cfg': cfg, 'sampler_name': 'euler', 'scheduler': 'simple',
              'positive': ['8', 0], 'negative': ['8', 1]}
    g['11'] = {'class_type': 'KSamplerAdvanced', 'inputs': dict(common, model=['9', 0], add_noise='enable', latent_image=['8', 2],
               start_at_step=0, end_at_step=split, return_with_leftover_noise='enable')}
    g['12'] = {'class_type': 'KSamplerAdvanced', 'inputs': dict(common, model=['10', 0], add_noise='disable', latent_image=['11', 0],
               start_at_step=split, end_at_step=10000, return_with_leftover_noise='disable')}
    return g

def wan_postprocess(job, files):
    """16fps 원본 → 12fps 프레임 선택 → 각 프레임 2회 유지(24fps on twos). 보간 없음."""
    frames = sorted(files)
    sel_dir = P / 'clips' / job['id'] / 'frames16'
    sel_dir.mkdir(parents=True, exist_ok=True)
    for i, f in enumerate(frames):
        dst = sel_dir / f'{i:05d}.png'
        if not dst.exists(): shutil.copy2(f, dst)
    n16 = len(frames); dur = n16 / 16.0
    n12 = int(dur * 12)
    picks = [min(n16 - 1, round(k * 16 / 12)) for k in range(n12)]
    lst = P / 'clips' / job['id'] / 'on_twos.txt'
    with open(lst, 'w') as f:
        for k in picks:
            for _ in range(2): f.write(f"file '{sel_dir}/{k:05d}.png'\nduration {1/24:.6f}\n")
    mp4 = P / 'clips' / f"{job['id']}_24fps_on2s.mp4"
    mov = P / 'clips' / f"{job['id']}_24fps_on2s_prores.mov"
    base = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-r', '24', '-fps_mode', 'cfr']
    subprocess.run(base + ['-c:v', 'prores_ks', '-profile:v', '3', '-pix_fmt', 'yuv422p10le', str(mov)], check=True)
    subprocess.run(base + ['-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-pix_fmt', 'yuv420p', str(mp4)], check=True)
    (P / 'clips' / job['id'] / 'frame_map.json').write_text(json.dumps({'source_fps': 16, 'source_frames': n16, 'target': '24fps on twos (12 drawings/s)', 'picked_source_indices': picks}, indent=1))
    return [str(mp4), str(mov)]

def collect_outputs(hist):
    files = []
    for node in hist.get('outputs', {}).values():
        for im in node.get('images', []):
            files.append(str(OUT / im.get('subfolder', '') / im['filename']))
    return files

def run_comfy(job, graph, timeout_s):
    r = api('/prompt', {'prompt': graph})
    pid = r['prompt_id']
    t0 = time.monotonic()
    while True:
        h = api('/history/' + pid).get(pid)
        if h:
            s = h.get('status', {})
            if s.get('status_str') == 'error': raise RuntimeError(json.dumps(s)[:3000])
            if s.get('completed'): return pid, h, time.monotonic() - t0
        if time.monotonic() - t0 > timeout_s:
            try: api('/interrupt', {})
            except Exception: pass
            raise TimeoutError(f'timeout {timeout_s}s')
        time.sleep(3)

def run_job(job, state):
    kind = job['kind']
    if kind == 'zimage':
        pid, h, sec = run_comfy(job, zimage_graph(job), 900)
        files = collect_outputs(h)
        dst = P / job['dest']; dst.parent.mkdir(parents=True, exist_ok=True)
        if not files: raise RuntimeError('no output image')
        if not dst.exists(): shutil.copy2(files[0], dst)
        return {'outputs': [str(dst)], 'prompt_id': pid, 'gen_seconds': sec}
    if kind == 'wan':
        src = P / job['start_image']
        if not src.exists(): raise FileNotFoundError(f'start image missing: {src}')
        name = f"{job['id']}_start.png"; shutil.copy2(src, INP / name); job = dict(job, start_image_name=name)
        pid, h, sec = run_comfy(job, wan_graph(job), 3600 if job.get('steps', 4) > 4 else 1500)
        files = collect_outputs(h)
        if len(files) < 10: raise RuntimeError(f'too few frames: {len(files)}')
        outs = wan_postprocess(job, files)
        return {'outputs': outs, 'prompt_id': pid, 'gen_seconds': sec, 'frames': len(files)}
    if kind == 'report':
        t0 = time.monotonic()
        subprocess.run(['/home/westadmin/Documents/Codex/2026-11-18/new-chat-2/work/wan-opt/venv/bin/python', str(P / 'scripts/build_report.py')], check=True, timeout=1200)
        return {'outputs': [str(P / 'reports/MORNING_REPORT.md')], 'gen_seconds': time.monotonic() - t0}
    raise ValueError('unknown kind ' + kind)

def main():
    LOGD.mkdir(parents=True, exist_ok=True)
    log(f'QUEUE START pid={os.getpid()} system_time={now().isoformat()} tz=Asia/Seoul deadline={DEADLINE} hardstop={HARD_STOP}')
    consecutive = 0; halted = None
    while True:
        jobs = load(JOBS, [])
        state = load(STATE, {})
        for j in jobs: state.setdefault(j['id'], {'status': 'pending', 'attempts': 0})
        save(STATE, state)
        # 이전 실행에서 running으로 남은 항목은 pending으로 되돌림(재시작 대응)
        for k, v in state.items():
            if v.get('status') == 'running' and v.get('pid') != os.getpid(): v['status'] = 'pending'
        gen_allowed = halted is None and not past(DEADLINE)
        free_gb = shutil.disk_usage(P).free / 1e9
        if free_gb < MIN_FREE_GB and halted is None:
            halted = f'disk free {free_gb:.0f}GB < {MIN_FREE_GB}GB'; log('HALT ' + halted)
        nxt = None
        for j in jobs:
            s = state[j['id']]
            if s['status'] == 'done': continue
            if s['status'] == 'failed' and s['attempts'] >= MAX_ATTEMPTS: continue
            if j['kind'] == 'report':
                continue
            if gen_allowed and halted is None: nxt = j; break
        if nxt is None:
            # 생성할 것이 없거나 마감/정지 → 리포트 작업 실행 후 종료
            for j in jobs:
                rs = state[j['id']]
                if j['kind'] == 'report' and rs['status'] != 'done' and rs['attempts'] < MAX_ATTEMPTS:
                    nxt = j
                    break
            if nxt is None:
                reason = halted or ('deadline' if past(DEADLINE) else 'queue empty')
                log(f'QUEUE END ({reason})'); heartbeat(state, None); return
        s = state[nxt['id']]
        s.update(status='running', attempts=s['attempts'] + 1, started=now().isoformat(), pid=os.getpid())
        save(STATE, state); heartbeat(state, nxt['id'])
        log(f"RUN {nxt['id']} kind={nxt['kind']} attempt={s['attempts']}")
        jl = LOGD / f"{nxt['id']}.json"
        try:
            res = run_job(nxt, state)
            s.update(status='done', finished=now().isoformat(), **res); consecutive = 0
            log(f"DONE {nxt['id']} {res.get('gen_seconds', 0):.1f}s")
        except Exception as e:
            s.update(status='failed', finished=now().isoformat(), error=f'{type(e).__name__}: {e}'[:3000])
            consecutive += 1
            log(f"FAIL {nxt['id']} ({consecutive} consecutive): {type(e).__name__}: {str(e)[:300]}")
            traceback.print_exc()
            if consecutive >= 3 and halted is None:
                halted = '3 consecutive failures'; log('HALT ' + halted)
        s.pop('pid', None)
        jl.write_text(json.dumps({'job': nxt, 'state': s}, indent=2, ensure_ascii=False))
        save(STATE, state); heartbeat(state, None)
        if nxt['kind'] == 'report' and s['status'] == 'done':
            log('REPORT BUILT; QUEUE END'); return
        if nxt['kind'] == 'report' and s['status'] == 'failed' and s['attempts'] >= MAX_ATTEMPTS:
            log('REPORT FAILED; QUEUE END'); return

if __name__ == '__main__':
    main()
