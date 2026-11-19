#!/usr/bin/env python3
"""큐 결과를 읽어 접촉 시트, 상태표, reports/MORNING_REPORT.md를 만든다. 여러 번 실행해도 안전(덮어쓰는 것은 이 스크립트의 산출물뿐)."""
import json, pathlib, datetime, subprocess, shutil, collections
from PIL import Image, ImageDraw, ImageFont

P = pathlib.Path('/home/westadmin/workspace/movie/m13/project')
KST = datetime.timezone(datetime.timedelta(hours=9))
FONT = '/usr/share/fonts/truetype/nanum/NanumSquareRoundB.ttf'
def font(n):
    try: return ImageFont.truetype(FONT, n)
    except Exception: return ImageFont.load_default()

jobs = json.loads((P / 'manifests/jobs.json').read_text())
state = json.loads((P / 'manifests/state.json').read_text())
J = {j['id']: j for j in jobs}
prev = P / 'previews'; prev.mkdir(exist_ok=True)

def sheet(title, rows, out, tile=(480, 270)):
    """rows: [(row_label, [(img_path_or_None, caption), ...]), ...]"""
    tw, th = tile; cols = max(len(r[1]) for r in rows) if rows else 1
    lw = 200; hh = 60; ch = 26
    W = lw + cols * tw; H = hh + len(rows) * (th + ch)
    im = Image.new('RGB', (W, H), (238, 232, 220)); d = ImageDraw.Draw(im)
    d.text((12, 14), title + '   [PROVISIONAL — 미승인 시안]', fill=(60, 40, 30), font=font(28))
    for r, (lab, cells) in enumerate(rows):
        y = hh + r * (th + ch)
        d.text((10, y + th // 2 - 12), lab, fill=(40, 40, 40), font=font(22))
        for c, (path, cap) in enumerate(cells):
            x = lw + c * tw
            if path and pathlib.Path(path).exists():
                t = Image.open(path).convert('RGB'); t.thumbnail((tw - 6, th - 6)); im.paste(t, (x + 3, y + 3))
            else:
                d.rectangle([x + 3, y + 3, x + tw - 3, y + th - 3], outline=(150, 60, 60), width=3); d.text((x + 20, y + th // 2), '없음/실패', fill=(150, 60, 60), font=font(22))
            d.text((x + 6, y + th + 2), cap, fill=(50, 50, 50), font=font(18))
    im.save(out, quality=90); return out

def out_of(jid):
    s = state.get(jid, {})
    o = s.get('outputs') or []
    return o[0] if s.get('status') == 'done' and o else None

made = []
def group_rows(prefix_fmt, keys, seeds, labfmt):
    return [(labfmt(k), [(out_of(prefix_fmt.format(k=k, s=s)), f'seed {s}') for s in seeds]) for k in keys]
SEEDS = [1101, 2202, 3303, 4404]
if any(j['id'].startswith('sheet_child') for j in jobs):
    made.append(sheet('얼굴 후보 — 10세 아이 (A/B/C × 4시드)', group_rows('sheet_child{k}_s{s}', 'ABC', SEEDS, lambda k: f'아이 {k}'), prev / 'faces_child_contact.jpg'))
    made.append(sheet('얼굴 후보 — 성인(10년 전) (A/B/C × 4시드)', group_rows('sheet_adult{k}_s{s}', 'ABC', SEEDS, lambda k: f'성인 {k}'), prev / 'faces_adult_contact.jpg'))
    rows = []
    for k in 'ABC':
        rows.append((f'아이 {k}', [(out_of(f'sheet_child{k}_s{s}'), f'seed {s}') for s in SEEDS]))
        rows.append((f'성인 {k}', [(out_of(f'sheet_adult{k}_s{s}'), f'seed {s}') for s in SEEDS]))
    made.append(sheet('얼굴 대조표 — 같은 후보끼리 아이/성인 나란히', rows, prev / 'faces_pairing_contact.jpg'))
    made.append(sheet('기준 시트 — 장비 / 색상 / 선·질감', [
        ('장비', [(out_of(f'sheet_equipment_s{s}'), f'seed {s}') for s in SEEDS]),
        ('색상', [(out_of(f'sheet_color_s{s}'), f'seed {s}') for s in SEEDS]),
        ('선·질감', [(out_of(f'sheet_texture_s{s}'), f'seed {s}') for s in SEEDS])], prev / 'sheets_contact.jpg'))
    made.append(sheet('스타일 테스트 B — 옥상 아이 / 돕소니언 옆 성인 / 새벽 귀가 준비', group_rows('stest_{k}_s{s}', ['B1_rooftop_child', 'B2_adult_dobsonian', 'B3_dawn_packing'], SEEDS, lambda k: k.split('_')[0] + ' ' + k.split('_', 1)[1][:14]), prev / 'style_test_contact.jpg'))
if any(j['id'].startswith('v2_') for j in jobs):
    rows = []
    for k in 'ABC':
        rows.append((f'아이 {k} v2', [(out_of(f'v2_child{k}_s{s}'), f'seed {s}') for s in SEEDS]))
        rows.append((f'성인 {k} v2', [(out_of(f'v2_adult{k}_s{s}'), f'seed {s}') for s in SEEDS]))
    made.append(sheet('얼굴 대조표 v2 — 구분 강화·치비 방지·38세 성인', rows, prev / 'faces_pairing_contact_v2.jpg'))
    made.append(sheet('장비 v2 / 돕소니언 옆 성인 v2', [
        ('장비 v2', [(out_of(f'v2_equipment_s{s}'), f'seed {s}') for s in SEEDS]),
        ('B2 v2', [(out_of(f'v2_B2_adult_dobsonian_s{s}'), f'seed {s}') for s in SEEDS])], prev / 'equipment_B2_contact_v2.jpg'))
made.append(sheet('스타일 시험 4장(모델 판정용)', [('1차', [(out_of(j['id']), j['id'].replace('styletest_', '')) for j in jobs if j['id'].startswith('styletest_')]),
                                                 ('재시험', [(out_of(j['id']), j['id'].replace('styletest2_', '')) for j in jobs if j['id'].startswith('styletest2_')])], prev / 'styletest_model_contact.jpg'))
made.append(sheet('Wan 파일럿 시작 스틸 후보', group_rows('pilotstart_{k}_s{s}', ['cut05', 'cut17', 'cut27'], SEEDS, lambda k: k), prev / 'pilot_start_contact.jpg'))

# Wan 클립 프레임 스트립
wan_rows = []
for j in jobs:
    if j['kind'] != 'wan': continue
    fdir = P / 'clips' / j['id'] / 'frames16'
    fr = sorted(fdir.glob('*.png')) if fdir.exists() else []
    picks = [fr[int(i * (len(fr) - 1) / 4)] for i in range(5)] if fr else [None] * 5
    wan_rows.append((j['id'].replace('wan_', '')[:18], [(str(p) if p else None, f'f{int(i * 20)}') for i, p in enumerate(picks)]))
if wan_rows: made.append(sheet('Wan 파일럿 — 프레임 0/20/40/60/80 (16fps 원본)', wan_rows, prev / 'wan_pilot_frames_contact.jpg', tile=(384, 216)))

# 상태표와 시간
by = collections.OrderedDict()
for j in jobs:
    s = state.get(j['id'], {}); by.setdefault(j['group'], []).append((j, s))
lines = []
tot = collections.Counter(s.get('status', 'pending') for s in state.values())
def secs(s): return s.get('gen_seconds')
zt = [secs(s) for j, s in ((J[k], v) for k, v in state.items() if k in J) if j['kind'] == 'zimage' and s.get('status') == 'done' and secs(s)]
wt = {j['id']: secs(state[j['id']]) for j in jobs if j['kind'] == 'wan' and state.get(j['id'], {}).get('status') == 'done'}

ql = (P / 'logs/queue.log').read_text().splitlines() if (P / 'logs/queue.log').exists() else []
now = datetime.datetime.now(KST)

L = []
L.append('# 아침 보고서 — THE BLANK FIELD / 비고란 (야간 1차)')
L.append(f'\n생성 시각: {now:%Y-%m-%d %H:%M %Z} · 자동 생성(`scripts/build_report.py`). 큐 로그 첫 줄: `{ql[0] if ql else "-"}`')
L.append('\n> 모든 이미지와 영상은 **PROVISIONAL(미승인 시안)**입니다. 사진 없이 만든 얼굴과 자동 선택한 스타일은 승인된 참조가 아닙니다.')
L.append('\n## 1. 한 일과 실측 시간\n')
L.append(f'- 작업 상태: ' + ', '.join(f'{k} {v}' for k, v in tot.items()))
if zt: L.append(f'- Z-Image Turbo 스틸 1280×720, 8스텝: **{len(zt)}장**, 장당 평균 {sum(zt)/len(zt):.1f}초 (첫 장은 모델 로딩 포함 45초)')
for k, v in wt.items(): L.append(f'- `{k}`: **{v:.0f}초** ({v/60:.1f}분), 81프레임 16fps')
L.append('\n| 그룹 | 작업 | 상태 | 시간(초) | 산출물 |\n|---|---|---|---:|---|')
for g, items in by.items():
    for j, s in items:
        o = (s.get('outputs') or ['-'])[0].replace(str(P) + '/', '')
        L.append(f"| {g} | {j['id']} | {s.get('status', 'pending')} | {s.get('gen_seconds', 0) or 0:.0f} | `{o}` |")
L.append('\n## 2. 확인할 미리보기\n')
for m in made: L.append(f'- `{str(m).replace(str(P) + "/", "")}`')
for j in jobs:
    if j['kind'] == 'wan' and state.get(j['id'], {}).get('status') == 'done':
        L.append(f"- 파일럿 클립 `{j['id']}`: `clips/{j['id']}_24fps_on2s.mp4` (H.264 검토용), `clips/{j['id']}_24fps_on2s_prores.mov` (ProRes 422 HQ), 원본 프레임 `clips/{j['id']}/frames16/`")
L.append('- 전체 컷 애니메틱 `previews/animatic_v0.mp4`: **만들지 않음.** 컷별 콘티 표가 없음 (아래 4번 참고)')

L.append('\n## 3. 실패와 원인\n')
fails = [(k, v) for k, v in state.items() if v.get('status') == 'failed']
if not fails: L.append('- 큐에서 실패한 작업 없음.')
for k, v in fails: L.append(f"- `{k}`: {v.get('error', '')[:300]} (시도 {v.get('attempts')}회)")
rej = sorted(p.name for p in (P / 'failed').glob('*'))
for r in rej: L.append(f'- 수동 반려 `failed/{r}`')
halts = [l for l in ql if 'HALT' in l or 'QUEUE END' in l]
for h in halts: L.append(f'- 큐: `{h}`')

notes = P / 'reports/NIGHT_NOTES.md'
if notes.exists(): L.append('\n' + notes.read_text())

L.append('\n## 4. 아침에 결정할 것\n')
L.append('1. **콘티 원본:** 받은 `BIGORAN` 문서(`source/BIGORAN_brief_as_received.md`)는 작업 지시서 형식입니다. 38컷 컷별 표와 "★ 형식 변경", "★ 해외 시청자 기준" 절이 없습니다. 컷별 표가 들어 있는 `BIGORAN_STORYBOARD_FINAL.md`를 `source/`에 넣어 주세요. 받기 전에는 전체 컷 스틸과 애니메틱을 만들지 않습니다.')
L.append('2. **얼굴 선택:** 아이 A/B/C와 성인 A/B/C 중 하나와 시드를 골라 주세요 (`previews/faces_pairing_contact.jpg`). 어린 시절이나 10년 전 사진을 주시면 그것을 최우선으로 씁니다.')
L.append('3. **그림체 시드:** `previews/style_test_contact.jpg`에서 기준으로 삼을 시드 묶음을 골라 주세요.')
L.append('4. **해상도:** 27번 1024×576과 1280×720 비교 (`wan_cut27_*`).')
L.append('5. **M13 이미지:** DGX에서 찾지 못했습니다. `Light_M.fits`는 FITS 헤더상 M33입니다. 직접 찍은 M13 이미지의 경로를 알려 주세요. AI로 M13을 만들지 않습니다.')
L.append('6. **전체 생성 시작 여부:** 위 승인 뒤에 진행합니다.')
L.append('7. **업스케일과 음향 라이선스:** 4x-UltraSharp는 CC BY-NC-SA 4.0이라 수익화 영상의 최종 4K에 쓰지 않습니다. 상업 이용이 가능한 대안을 골라야 합니다. MMAudio 가중치는 CC BY-NC 4.0이라 쓰지 않습니다. MusicGen, CosyVoice, Kokoro는 이 작품에 쓰지 않습니다. SAM 2.1은 합성용 마스크 후보입니다.')

L.append('\n## 5. 전체 본편 예상 시간 (실측 기반)\n')
w720 = [v for k, v in wt.items() if '1280x720_4s' in k]
w576 = [v for k, v in wt.items() if '1024x576_4s' in k]
if w720:
    a = sum(w720) / len(w720)
    L.append(f'- 1280×720 4스텝 5초 클립: 평균 {a:.0f}초')
    for n in (20, 25, 30):
        L.append(f'  - Wan 컷 {n}개 × 후보 2개 = {n*2*a/3600:.1f}시간 (나머지 컷은 2D 합성)')
if w576: L.append(f'- 1024×576 4스텝: {sum(w576)/len(w576):.0f}초')
if zt: L.append(f'- 스틸 38컷 × 후보 3개 = 114장 × {sum(zt)/len(zt):.0f}초 ≈ {114*sum(zt)/len(zt)/60:.0f}분')
L.append('- 4K 업스케일 시간은 별도이며 아직 측정하지 않았습니다. 상업용 업스케일 모델을 먼저 정해야 합니다.')
L.append('\n## 6. 운영 정보\n\n`reports/RUNBOOK.md`와 `reports/A_design.md`를 참고하세요.')
(P / 'reports/MORNING_REPORT.md').write_text('\n'.join(L) + '\n')
print('REPORT OK', len(made), 'sheets')
