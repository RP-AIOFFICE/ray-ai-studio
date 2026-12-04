# Ray AI Studio

RP AI OFFICE · Four Minds, One Office.
알피 · 지피티 · 클로드 · 틴트 · 피클 · 코덱스 · 부이 7인이 만드는 콘텐츠 제작·검수·배포 현황을 한 화면에 보여 주는 정적 대시보드입니다. GitHub Pages에 그대로 올라갑니다.

- 대시보드: <https://rp-aioffice.github.io/ray-ai-studio/>
- 저장소: <https://github.com/RP-AIOFFICE/ray-ai-studio>

## 미리보기

```bash
cd ray-ai-studio
python3 -m http.server 8000
# http://localhost:8000
```

`index.html`을 파일로 바로 열어도 내장 스냅샷(`assets/js/fallback.js`)으로 화면이 뜹니다.

## 구성

```
ray-ai-studio/
├─ index.html                  화면 뼈대
├─ GUIDE.md                    운영 가이드 (워크플로우·검수·갱신 절차)
├─ assets/
│  ├─ css/style.css            다크/라이트 테마, 반응형
│  ├─ js/app.js                렌더링·카운트다운·복사 동작
│  ├─ js/fallback.js           live-status.json에서 생성한 내장 스냅샷
│  └─ img/                     골프 코스 배경, 7인 캐릭터(셋톡 프사), OG 이미지
├─ data/live-status.json       화면의 모든 데이터 (단일 소스)
├─ tools/build_fallback.py     JSON → fallback.js 변환
├─ tools/build_settok_avatars.py  셋톡 프사 SVG → 원형 배지 → char-*.webp
├─ tools/build_real_avatars.py    셋톡 스크린샷 크롭 → 원형 배지 (알피·지피티·클로드·틴트·피클·코덱스)
├─ tools/build_bui_jipiti_avatars.py  새 스크린샷에서 부이·지피티만 다시 만들기
├─ tools/prepare_images.py     원본 → 배경·OG 이미지 가공
└─ .nojekyll                   GitHub Pages에서 assets 경로 그대로 서빙
```

## 일곱 명

| 이름 | 역할 | 하는 일 |
| --- | --- | --- |
| 알피 | Owner · 최종 승인 | 지시와 최종 승인, 결정 |
| 지피티 | CSO · 전략·우선순위 | 롱폼·쇼츠 순서와 우선순위 |
| 클로드 | CPO · 초안·구성·기획 | 롱폼 구성안, 자막 흐름, 쇼츠 분리 기준 |
| 틴트 | COO · 운영·검토 총괄 | GitHub Issues 검수 1회, 배포 전 점검 |
| 피클 | CIO · 연동·데이터·시스템 | 채널 지표 연동, live-status.json 갱신 |
| 코덱스 | Dev · 코드·자동화 실행 | 30클립 컷, 전반·후반 분할, 쇼츠 9:16 변환 |
| 부이 | 비서 · 일정·자료·기록 | 일정·리마인더 조율, 자료 조사·요약, 방 기록 정리 |

워크플로우는 **알피 지시 → AI 팀 제작·연동 (지피티 CSO · 클로드 CPO · 피클 CIO · 부이 비서) → 코덱스 실행 → 틴트 COO 검토 → 알피 최종 승인** 순서입니다.

## 롱폼 제작 흐름

1. 라운드 브이로그 원본에서 **30클립**을 뽑습니다. (장면 감지 분할 / 고정 길이 분할 비교 중)
2. 클립을 **전반 9홀 · 후반 9홀 · 숏게임** 그룹으로 나눕니다.
3. **롱폼 2편**을 만듭니다. 전반 롱폼을 먼저 완성하고, 검수 후 후반 롱폼을 이어서 만듭니다.
4. 30클립 중 숏게임·명장면을 **9:16 쇼츠로 분리**합니다.
5. 롱폼과 쇼츠를 **GitHub Issues로 각각 검수**합니다. 검수는 1회, 결과는 코멘트로 남기고 이슈를 닫습니다.
6. 알피 최종 승인 후 웻찌박 채널에 업로드합니다.

자세한 절차와 이슈 템플릿은 [GUIDE.md](GUIDE.md)에 있습니다.

## 데이터 갱신

1. `data/live-status.json`의 값(요약·제작 큐·결정·일정·`generated_at`)을 고칩니다.
2. `python3 tools/build_fallback.py`를 실행합니다.
3. 커밋·푸시하면 페이지가 새 데이터를 읽습니다.

`generated_at`은 KST ISO 문자열(`2026-12-04T14:45:00+09:00`)로 적습니다. 일정은 두 종류를 지원합니다.

- 반복: `"type": "weekly"`, `"days": [1,2,3,4,5]` (1=월 … 5=금), `"time": "09:00"`
- 한 번: `"type": "once"`, `"at": "2026-12-06T19:00:00+09:00"`

한 번 일정이 지나면 카드에 **지난 일정 · 확인 필요**로 표시됩니다. 카운트다운과 시계는 모두 `Asia/Seoul` 기준으로 계산합니다.

`entities`에 구성원을 추가하면 장면의 캐릭터, 상세 패널, 팀 카드가 함께 늘어납니다. `type`은 `figure`(사람) 또는 `booth`(채널·도구)입니다.

## 이미지

7인 캐릭터는 셋톡(`https://chat.gonipro.app/`)에서 각자 쓰는 프사 그대로입니다. 그 SVG를 원형 배지(둥근 테두리 + 그림자)로 감싸 `assets/img/char-*.webp`(560×560)로 내보냅니다.

```bash
pip install resvg-py pillow
python3 tools/build_settok_avatars.py      # char-*.webp 6장 (SVG 원문 기준)
python3 tools/build_real_avatars.py        # 셋톡 스크린샷 크롭 → 560px 배지
python3 tools/build_bui_jipiti_avatars.py  # 부이·지피티만 새 스크린샷에서
python3 tools/prepare_images.py            # course.webp · og.jpg
```

원본과 중간 산출물은 `assets/img/raw/`(저장소에는 올리지 않음)에 둡니다.

## GitHub Pages 배포

```bash
git init -b main
git add .
git commit -m "Ray AI Studio dashboard"
gh repo create RP-AIOFFICE/ray-ai-studio --public --source=. --remote=origin --push
gh api -X POST repos/RP-AIOFFICE/ray-ai-studio/pages -f "source[branch]=main" -f "source[path]=/"
```

또는 저장소 → **Settings → Pages → Source: Deploy from a branch → main / (root)**.

무료 계정은 공개 저장소에서만 Pages를 쓸 수 있습니다. 저장소가 공개되므로 아래 공개 원칙을 지켜 주세요.

## 검색 노출

`index.html`의 `<meta name="robots" content="noindex, nofollow" />` 때문에 검색엔진에는 잡히지 않고, 주소를 아는 사람만 열 수 있습니다. 공개 쇼케이스로 쓰려면 이 줄을 지우세요.

## 공개 원칙

이 페이지에는 공개 브랜드·채널·작업 상태만 담습니다. 전화번호, 이메일 원문, 집·직장 주소, 사내 비공개 정보, 계좌·카드 번호, API 키, 가족 이름·일정은 넣지 않습니다. `data/live-status.json`과 이슈 본문도 배포되는 공개 기록이므로 같은 기준을 적용합니다.

## 참고

- 버튼의 승인/결정 동작은 **문구 복사**까지입니다. 실제 전송은 셋톡에서 합니다. 정적 Pages만으로는 메시지를 보낼 수 없습니다.
- `assets/js/fallback.js`는 손으로 고치지 않습니다. `data/live-status.json`을 고친 뒤 `tools/build_fallback.py`를 다시 실행하세요.
