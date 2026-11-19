#!/usr/bin/env python3
"""작업 목록(manifests/jobs.json) 생성. 기존 항목은 유지하고 새 항목만 추가한다(멱등).

사용: make_jobs.py phase1            스타일 시험 4장 + 파일럿 시작 스틸
      make_jobs.py phase2 <picks.json> 기준 시트·스타일 테스트·Wan 파일럿·보고서
"""
import json, sys, pathlib
P = pathlib.Path('/home/westadmin/workspace/movie/m13/project')
JOBS = P / 'manifests/jobs.json'
W, H = 1280, 720
SEEDS = [1101, 2202, 3303, 4404]

STYLE_ENV = ('hand-drawn 2D animation background painting, rough soft graphite pencil outlines with gentle uneven strokes, '
         'watercolor and gouache washes, visible cream paper grain texture, nostalgic memory-like softness, slightly faded vignette edges, '
         'set in South Korea, quiet mood, flat 2D illustration, muted colors')
STYLE = ('hand-drawn 2D animation still, rough soft graphite pencil outlines with gentle uneven strokes, watercolor and gouache painted '
         'background, visible cream paper grain texture, nostalgic memory-like softness, slightly faded vignette edges, '
         'simple understated Korean character design with natural proportions and small natural eyes, set in South Korea, '
         'quiet restrained emotion, flat 2D illustration, muted colors, pure visual storytelling')
CLOTH_CHILD = 'wearing a faded navy long-sleeved sweater and long grey trousers'
PINES = 'dark blue-black silhouetted pine trees'
SHEET = ('character design reference sheet on plain cream drawing paper, hand-drawn pencil and light watercolor, '
         'clean model sheet layout, soft pencil line art, visible paper grain, flat 2D, no background scenery')

CHILD = {
 'A': 'oval face, gentle almond-shaped eyes with single eyelids, soft straight eyebrows, small straight nose, small closed mouth',
 'B': 'softly rounded face, clear eyes with faint double eyelids, thin neat eyebrows, small rounded nose, small closed mouth',
 'C': 'slender delicate face with a narrow chin, long calm eyes with a gentle inner fold, fine straight eyebrows, slim nose, small closed mouth',
}
CHILD_BASE = ('a beautiful delicate-featured 10-year-old Korean boy from the 1990s, clear bright eyes of natural size, fair skin, '
              'soft rosy cheeks, neat black 1990s bowl haircut with straight fringe, tidy and gentle look')
ADULT_BASE = ('the same person grown up: a neat, pleasant-looking Korean man in his late thirties, short neat black hair, '
              'clean-shaven, slim build, calm composed expression, keeps the same eye shape and face shape as in childhood')

def zjob(jid, group, dest, prompt, seed, label):
    return {'id': jid, 'kind': 'zimage', 'group': group, 'label': label, 'dest': dest, 'prompt': prompt, 'seed': seed,
            'width': W, 'height': H, 'steps': 8, 'model': 'Z-Image Turbo bf16 (Comfy-Org/Z-Image-Turbo@6fc90a3b)',
            'sampler': 'res_multistep/simple, cfg 1, shift 3 (AuraFlow sampling)', 'out_prefix': f'm13/{group}/{jid}',
            'provisional': True}

def phase1():
    jobs = []
    tests = {
     'roof_dusk': 'a quiet 1990s Korean apartment rooftop at dusk, grey concrete floor, a rusty water tank, TV antennas, rows of distant apartment blocks with warm lit windows, faded sepia paper palette, no people',
     'adult_portrait': 'portrait of ' + ADULT_BASE + ', dark navy padded jacket, soft blue-grey palette, plain painted background',
     'mountain_night': 'a small clearing on a Korean mountain at night, dark silhouetted pine trees, a winding gravel mountain road, deep indigo watercolor sky full of tiny white stars',
     'office': 'a Korean open-plan office late at night, rows of desks and computer monitors glowing cold white, a single man working alone, blue-grey palette, fluorescent ceiling lights',
    }
    for i, (k, v) in enumerate(tests.items()):
        jobs.append(zjob(f'styletest_{k}', 'styletest', f'style_bible/styletest/{k}.png', f'{STYLE}. {v}', 9001 + i, f'style test: {k}'))
    starts = {
     'cut05': ('a 10-year-old Korean boy with a neat 1990s bowl haircut stands on the grey concrete rooftop of a 1990s Korean apartment building at night, '
               'bent over a small cheap toy refracting telescope on a thin aluminum tripod, one eye pressed to the eyepiece, both hands holding the white telescope tube, '
               'water tank and TV antennas behind him, distant apartment windows glowing warm, medium shot from the side, faded paper-colored palette, dark sky'),
     'cut17': ('a wide view of a deep indigo night sky above a dark mountain clearing in South Korea, scattered tiny white stars painted in watercolor, '
               'black silhouetted pine ridge along the bottom edge, a man in a dark padded jacket seen small from behind standing beside a large Dobsonian telescope, '
               'looking up at the sky, lots of empty sky, calm and still'),
     'cut27': ('close-up portrait of ' + ADULT_BASE + ', at dawn in a Korean mountain clearing after a night of stargazing, tired calm eyes, '
               'neutral expression with a closed mouth, warm golden first sunlight touching one side of his face, dark navy padded jacket, '
               'soft background of layered mountain ridges in fading indigo turning to gold'),
    }
    for cut, v in starts.items():
        for s in SEEDS:
            jobs.append(zjob(f'pilotstart_{cut}_s{s}', 'pilotstart', f'stills/pilot_start/{cut}/{cut}_s{s}.png', f'{STYLE}. {v}', s, f'pilot start still {cut}'))
    return jobs

def phase2(picks):
    jobs = []
    # 1차 스타일 시험에서 인물 없는 장면에 인물이 생긴 2장을 배경 전용 문구로 다시 시험
    jobs.append(zjob('styletest2_roof_dusk', 'styletest', 'style_bible/styletest/roof_dusk_v2.png',
        f'{STYLE_ENV}. an empty 1990s Korean apartment rooftop at dusk, grey concrete floor, a rusty water tank, TV antennas, rows of distant apartment blocks with warm lit windows, faded sepia paper palette', 9001, 'style test v2: roof_dusk'))
    jobs.append(zjob('styletest2_mountain_night', 'styletest', 'style_bible/styletest/mountain_night_v2.png',
        f'{STYLE_ENV}. an empty small clearing on a Korean mountain at night, {PINES}, a winding gravel mountain road, deep indigo watercolor sky full of tiny white stars', 9003, 'style test v2: mountain_night'))
    for k, desc in CHILD.items():
        for s in SEEDS:
            jobs.append(zjob(f'sheet_child{k}_s{s}', 'face_child', f'style_bible/faces/child_{k}_s{s}.png',
              f'{SHEET}. {CHILD_BASE}, {desc}, {CLOTH_CHILD}. Head and shoulders drawn three times side by side: front view, three-quarter view, side profile.', s, f'child face candidate {k}'))
    for k, desc in CHILD.items():
        for s in SEEDS:
            jobs.append(zjob(f'sheet_adult{k}_s{s}', 'face_adult', f'style_bible/faces/adult_{k}_s{s}.png',
              f'{SHEET}. {ADULT_BASE}, {desc}. Head and shoulders drawn three times side by side: front view, three-quarter view, side profile. Plain grey shirt.', s, f'adult face candidate {k}'))
    for s in SEEDS:
        jobs.append(zjob(f'sheet_equipment_s{s}', 'equipment', f'style_bible/equipment/equipment_s{s}.png',
          f'{SHEET.replace("character design", "prop design")}. Two telescopes drawn side by side for size comparison: on the left a small cheap 1990s toy refracting telescope, a thin white tube on a flimsy aluminum tripod with no finder scope; '
          'on the right a large 12-inch Dobsonian reflector telescope, a tall wide white tube standing on a square wooden rocker-box base, a black focuser near the top of the tube and a small finder scope mounted beside the focuser. '
          'A plain grey human silhouette between them for scale.', s, 'equipment sheet'))
    for s in SEEDS:
        jobs.append(zjob(f'sheet_color_s{s}', 'color', f'style_bible/color/color_s{s}.png',
          f'{STYLE_ENV}. A color script study painted on cream paper: four small landscape thumbnails in a row, left to right: a faded sepia 1990s apartment rooftop, a cold blue-grey office at night, a deep indigo mountain night sky with stars, a warm golden dawn over Korean mountain ridges.', s, 'color sheet'))
    for s in SEEDS:
        jobs.append(zjob(f'sheet_texture_s{s}', 'texture', f'style_bible/texture/texture_s{s}.png',
          'art materials study sheet on cream drawing paper: rows of soft graphite pencil line weight samples from thin to thick, watercolor wash swatches with soft bleeding edges, gouache flat color patches in sepia, blue-grey, indigo and warm gold, visible paper grain, hand-made, flat scan', s, 'line and texture sheet'))
    scenes = {
     'B1_rooftop_child': f'a 10-year-old Korean boy with a neat 1990s bowl haircut, {CLOTH_CHILD}, on the grey concrete rooftop of a 1990s Korean apartment building at night, standing beside a small toy telescope on a thin tripod, water tank and TV antennas, distant apartment windows glowing warm, faded paper-colored palette',
     'B2_adult_dobsonian': ADULT_BASE + ', wearing a dark navy padded jacket, standing beside a large 12-inch Dobsonian telescope with a tall white tube on a wooden rocker-box base, in a small mountain clearing in South Korea at night, ' + PINES + ', deep indigo sky full of tiny white stars',
     'B3_dawn_packing': ADULT_BASE + ', wearing a dark navy padded jacket, at dawn in a Korean mountain clearing, carefully packing the white Dobsonian telescope tube into the open trunk of a small hatchback car, first warm golden sunlight over layered mountain ridges, morning mist, ' + PINES,
    }
    for k, v in scenes.items():
        for s in SEEDS:
            jobs.append(zjob(f'stest_{k}_s{s}', 'styletest_B', f'style_bible/scenes/{k}_s{s}.png', f'{STYLE}. {v}', s, f'style consistency test {k}'))

    neg = ('photorealistic, live action, 3d render, glossy, camera movement, zoom, pan, cut, speaking, talking, open mouth, teeth, '
           'text, subtitles, watermark, face morphing, flicker, green light, extra limbs, extra fingers')
    keep = ' Preserve the soft pencil line art, watercolor shading and visible paper texture exactly; the same face and clothes throughout. Mouth stays closed, no speaking.'
    wp = {
     'cut05': 'Hand-drawn 2D animation, static camera, minimal motion, flat 2D animation. The boy keeps one eye at the toy telescope and slowly swings the telescope tube around in small searching circles across the dark sky, his shoulders following slightly. A light night wind moves his hair.' + keep,
     'cut17': 'Hand-drawn 2D animation, static camera, minimal motion, flat 2D animation. The night sky is still; tiny stars twinkle very faintly, a thin cloud drifts slowly, the man stands still looking up. Nothing else moves.' + keep,
     'cut27': 'Hand-drawn 2D animation, static camera, minimal motion, flat 2D animation. Close-up of the man at dawn. Warm golden sunlight slowly grows brighter across his face as the sky turns from indigo to gold. In the middle of the shot his calm face slowly softens into a small, gentle, genuine closed-mouth smile, his eyes narrowing slightly. Then he holds the smile quietly.' + keep,
    }
    def wjob(jid, cut, w, h, steps):
        return {'id': jid, 'kind': 'wan', 'group': 'wan_pilot', 'label': f'Wan pilot {cut} {w}x{h} {steps}step', 'cut': cut,
                'start_image': picks[cut], 'prompt': wp[cut], 'negative': neg, 'seed': 20261119, 'width': w, 'height': h,
                'length': 81, 'steps': steps, 'fps_source': 16,
                'model': 'Wan2.2 I2V A14B fp8 high/low + LightX2V 1022 native LoRA 1.0' if steps == 4 else 'Wan2.2 I2V A14B fp8 high/low (no LoRA)',
                'sampler': 'euler/simple, cfg 1, shift 5, 2+2 steps' if steps == 4 else 'euler/simple, cfg 3.5, shift 8, 10+10 steps',
                'out_prefix': f'm13/wan/{jid}/f', 'provisional': True}
    jobs += [wjob('wan_cut27_1024x576_4s', 'cut27', 1024, 576, 4),
             wjob('wan_cut27_1280x720_4s', 'cut27', 1280, 720, 4),
             wjob('wan_cut05_1280x720_4s', 'cut05', 1280, 720, 4),
             wjob('wan_cut17_1280x720_4s', 'cut17', 1280, 720, 4),
             wjob('wan_cut27_1280x720_20s_AB', 'cut27', 1280, 720, 20)]
    jobs.append({'id': 'zz_morning_report', 'kind': 'report', 'group': 'report', 'label': 'contact sheets + MORNING_REPORT'})
    return jobs

if __name__ == '__main__' and sys.argv[1] in ('phase1', 'phase2'):
    cur = json.loads(JOBS.read_text()) if JOBS.exists() else []
    have = {j['id'] for j in cur}
    new = phase1() if sys.argv[1] == 'phase1' else phase2(json.loads(pathlib.Path(sys.argv[2]).read_text()))
    add = [j for j in new if j['id'] not in have]
    JOBS.write_text(json.dumps(cur + add, indent=2, ensure_ascii=False))
    print(f'added {len(add)} jobs, total {len(cur) + len(add)}')

# ---- phase3: 1차 판정 반영 (얼굴 구분 강화·치비 방지·성인 나이, 돕소니언 형태, 녹색 억제) ----
CHILD2 = {
 'A': 'long oval face, narrow single-lidded almond eyes, straight soft eyebrows, slim straight nose, thin lips, calm reserved look',
 'B': 'heart-shaped face with a small pointed chin, bright double-lidded eyes with a slight upward tilt, arched fine eyebrows, small button nose, gentle look',
 'C': 'softly square face with a defined jaw for a child, wide-set calm eyes with heavy upper lids, thick straight eyebrows, broad short nose, quiet serious look',
}
ANTI_CHIBI = ('realistic child proportions, head about one sixth of body height, natural small eyes, not chibi, not a cute mascot, '
              'grounded understated character drawing')
ADULT2 = ('the same person at age 38: a neat, pleasant-looking Korean man, mature adult face with defined cheekbones and jaw, '
          'faint lines under the eyes, short neat black hair, clean-shaven, calm composed expression, keeps exactly the same eye shape, '
          'eyebrows and nose as the child')
DOB = ('a 12-inch Dobsonian telescope: a large wide white open-ended tube resting in a low square plywood rocker box that sits directly on the ground, '
       'two large round side bearings on the tube, no tripod, no legs, no counterweight, a black focuser near the top end of the tube '
       'and a small finder scope beside the focuser')
TOY = 'a small cheap 1990s toy refracting telescope, thin pale grey tube on a flimsy aluminum tripod, no finder scope'

def phase3():
    jobs = []
    for k, d in CHILD2.items():
        for s in SEEDS:
            jobs.append(zjob(f'v2_child{k}_s{s}', 'face_child_v2', f'style_bible/faces_v2/child_{k}_s{s}.png',
              f'{SHEET}. a delicate-featured 10-year-old Korean boy from the 1990s, fair skin, faint rosy cheeks, neat black bowl haircut with straight fringe, {d}, {ANTI_CHIBI}, {CLOTH_CHILD}. Upper body drawn three times side by side: front view, three-quarter view, side profile.', s, f'child face v2 {k}'))
            jobs.append(zjob(f'v2_adult{k}_s{s}', 'face_adult_v2', f'style_bible/faces_v2/adult_{k}_s{s}.png',
              f'{SHEET}. {ADULT2}; {d.replace("for a child", "")}, wearing a plain charcoal sweater. Upper body drawn three times side by side: front view, three-quarter view, side profile.', s, f'adult face v2 {k}'))
    for s in SEEDS:
        jobs.append(zjob(f'v2_equipment_s{s}', 'equipment_v2', f'style_bible/equipment_v2/equipment_s{s}.png',
          f'{SHEET.replace("character design", "prop design")}. Side by side for size comparison: on the left {TOY}; on the right {DOB}. A plain grey human silhouette between them for scale. Muted grey, white and wood colors only.', s, 'equipment v2'))
        jobs.append(zjob(f'v2_B2_adult_dobsonian_s{s}', 'styletest_B_v2', f'style_bible/scenes_v2/B2_adult_dobsonian_s{s}.png',
          f'{STYLE}. {ADULT2}, wearing a dark navy padded jacket, standing beside {DOB}, in a small gravel clearing on a Korean mountain at night, {PINES}, deep indigo sky full of tiny white stars, muted indigo and grey palette', s, 'style test B2 v2'))
    return jobs

if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'phase3':
    cur = json.loads(JOBS.read_text()); have = {j['id'] for j in cur}
    add = [j for j in phase3() if j['id'] not in have]
    JOBS.write_text(json.dumps(cur + add, indent=2, ensure_ascii=False)); print(f'phase3 added {len(add)}')
