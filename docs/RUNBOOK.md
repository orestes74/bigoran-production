# 원장비 실행 기록

원장비 프로젝트 루트는 `~/workspace/movie/m13/project`입니다. 아래는 해당 장비의 기존 설치·모델·참조 자료를 전제로 합니다. 이 저장소에는 전체 실행 자료나 가중치가 들어 있지 않습니다.

## 상태

```bash
cd ~/workspace/movie/m13/project
cat production_v3/manifests/progress.json
tail -20 production_v3/logs/production.log
tmux attach -t m13-production-v3
```

## 중지·재개

```bash
# 생성 배치 중지. GPU에 이미 제출된 항목은 별도 중단이 필요할 수 있음.
tmux kill-session -t m13-production-v3
curl -s -X POST http://127.0.0.1:8198/interrupt

# 완료 항목을 재사용하며 재개
production_v3/scripts/start.sh
```

## 원장비 주요 산출물

- `previews/`: 최초 시안·대조표.
- `production_v1/previews/workprint_v2_m13.mp4`: 이전 캐릭터 불일치 가편집.
- `previews/adult_hair_only_v3_comparison.jpg`: 얼굴 유지·머리만 수정한 비교.
- `production_v3/previews/animatic_v3.mp4`: 전체 스틸 가편집(생성 완료).
- `production_v3/previews/workprint_v3.mp4`: 움직임 가편집(진행 중, 아직 완료로 취급하지 않음).
- `production_v3/REPORT.md`: 로컬 최신 상태. GitHub 문서는 업로드 시점 스냅샷.

## 서버

프로젝트 전용 ComfyUI는 `127.0.0.1:8198`, tmux `m13-comfy`로 실행합니다. 영상 단계 전 이미지 모델 캐시를 비우고 해당 프로젝트 서버를 감독 스크립트로 재시작합니다. 시스템 드라이버나 전역 패키지는 변경하지 않았습니다.
