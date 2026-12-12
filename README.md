# 말하기 영어 90 · 영어회화 웹앱

90가지 생활 상황을 **듣고 → 따라 말하고 → 게임으로 확인**하는 영어회화 학습 웹앱입니다.
90개 토픽이 모두 열려 있습니다(토픽당 30문장 = 2,700문장).

- 순수 HTML/CSS/JS (빌드 도구 없음). GitHub Pages에 그대로 올릴 수 있습니다.
  배포 주소: https://iboramgimpo4.github.io/EnglishTalk90/
- 문장 음성 2,700개 + 정답/오답·효과음 4개를 `edge-tts`로 미리 만들어 두었습니다.
- 사진·음원이 아직 없어도 자리 표시(이모지)로 화면이 깨지지 않습니다.
- 학습 기록은 브라우저(localStorage)에 저장되고, Supabase `conv_` 테이블에도 함께 저장됩니다(아래 anon 권한을 준 뒤부터).

## 실행

```bash
cd work/conv_app
python3 -m http.server 8080
# 브라우저에서 http://localhost:8080 접속
```

> 마이크(음성 인식)는 `https` 또는 `localhost`에서만 동작합니다.
> 파일을 더블클릭(`file://`)해 열면 화면·음성 재생은 되지만 음성 인식은 막힐 수 있습니다.

## 6가지 학습과 시간 (한 토픽 ≈ 20분)

| 단계 | 화면 | 분량 |
|---|---|---|
| ① | 구문 연습 — 사진을 보고 문장 듣고 따라 말하기(자동 진행 2바퀴 × 2회 = 총 4회) | 30문장, 약 12분 |
| ② | 사진 섞기 매칭 게임 — 4장 기억 → 뒤집어 섞기 → 문장을 듣고 사진 찾기 | 4장 × 3세트 = 12장 |
| ③ | 내 목소리로 사진 찾기 — 원하는 사진의 문장을 직접 말해 찾기 | 4장 × 2세트 = 8장 |
| ④ | 스스로 읽어보기 — 문장을 읽으면 알아들은 단어가 초록색으로 | 랜덤 8문장 |
| ⑤ | 문장 어순 맞추기 — 단어 카드를 탭해 문장 완성 + 소리 재생 | 랜덤 8문장 |
| ⑥ | 실전 랜덤 퀴즈 — 문장을 듣고 4지선다 사진 고르기 + 점수 | 랜덤 10문항 |

- ③④는 **항상 `패스하기`** 버튼이 있어 음성 인식이 안 되거나 못 맞혀도 넘어갈 수 있습니다.
- ③④에서 음성 인식을 지원하지 않는 브라우저는 안내 문구를 띄우고, ③은 4초 녹음 → 되돌려 듣기로 대체합니다.
- ①에서 30문장을 다 돌면 `문장 따라 말하기 끝! 게임으로!` 팝업이 뜨고, 확인하면 ②로 바로 넘어갑니다.
- ①은 `일시정지 / 그만하기 / 배속(0.75·1·1.25×) / 이전·다음 / 다시 듣기`를 지원합니다.

## 화면에서 지킨 규칙

- 국가 토픽의 **나라 이름만 파란색**(`#2563eb`, 굵게), 나머지 문장은 검정(`#111827`)입니다.
  (`pilot_spec.json`의 `highlight` 값으로 표시)
- 메인은 **90개 토픽 원형 아이콘 + 제목** 그리드(모바일 3열 · 태블릿 5열 · PC 7열)이고,
  검색과 분류(여행·쇼핑·식당…) 필터가 있습니다.
- 상단 `게스트` 버튼에서 **학습자 이름을 바꾸면 이름별로 기록이 따로** 쌓입니다.

## 폴더 구조

```
conv_app/
├─ index.html              화면 뼈대(메인·메뉴·6개 학습)
├─ config.js               Supabase URL/키, 따라 말하기 시간, 음성 인식 기준
├─ setup_conv_tables.sql   Supabase conv_ 테이블 + RLS + 요약 뷰
├─ css/style.css
├─ js/app.js               화면 전환, 메인/메뉴/구문 연습, 소리, 모달
├─ js/games.js             게임 5종(②~⑥)
├─ js/storage.js           학습 기록(localStorage + Supabase 준비)
├─ data/pilot_data.js      브라우저가 읽는 토픽 데이터 (자동 생성)
├─ data/topics.json        같은 내용의 JSON (다른 프로그램용)
├─ data/images.js          지금 있는 사진 목록 (자동 생성)
├─ pilot_spec.json         1·2번 토픽 60문장 원본(초기 시안)
├─ assets/audio/<topic>/   01~30.mp3 (토픽 90개), sfx_*.mp3
├─ assets/img/<topic>/     01~30.jpg (1536×1024)
├─ assets/icons/           topic_01~90.png (384×384)
├─ tools/                  데이터·음원·사진목록 생성, 자체 점검
└─ screenshots/            점검 스크린샷 + report.json
```

## 문장을 고치거나 늘리려면

1. `pilot_spec.json`의 문장(`en`, `ko`, `highlight`)을 고칩니다.
2. `python3 tools/build_data.py` — `data/topics.json`, `data/pilot_data.js`가 다시 만들어집니다.
3. `python3 tools/gen_audio.py` — **바뀐 문장의 MP3만** 다시 만듭니다(`--force`는 전체, `--only "countries 1,6"`은 지정 문장만).
4. 새 토픽을 열려면 `tools/build_data.py`의 `TOPICS` 목록에 제목·이모지를 넣고
   `pilot_spec.json`에 30문장을 추가하면 `active: true`로 나옵니다.
5. 사진을 넣은 뒤에는 `python3 tools/build_manifest.py` — 앱이 그 사진을 불러옵니다.
   (목록에 없는 사진은 404 요청 없이 자리 표시로 남습니다.)

음성은 `edge-tts`(`en-US-AriaNeural`, 속도 -8%)로 만듭니다. 설치: `pip install edge-tts`.
정답/오답 음성은 `Yes!` · `Oops! Try again.` · `Great job!` · 마무리 멘트 4개이고,
정답/오답에는 Web Audio로 짧은 딩동/뿅 효과음이 함께 납니다.

## Supabase에 학습 기록 저장하기

`setup_conv_tables.sql`을 기존 단어장 프로젝트(SNword2000)의 **SQL Editor**에서 실행하면
`conv_progress`, `conv_quiz_results`, `conv_practice_log`와 요약 뷰 `conv_topic_summary`가 생깁니다.
기존 `words`·`profiles`·`progress` 테이블은 건드리지 않습니다.

그다음

1. `config.js`의 `supabase.enabled`를 `true`로,
2. `index.html`에 supabase-js를 추가:
   `<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2"></script>`
3. 단어장 계정으로 로그인해 쓰려면 그대로 두고, 로그인 없이 이름만 쓰려면 SQL의 `5-3` 주석을 풀어
   anon 정책 **과 grant 6줄**(테이블 3줄 + 시퀀스 3줄)을 함께 만듭니다(교실용, 정식 배포 전 제거 권장).
   이 프로젝트는 anon 역할의 테이블 권한이 회수되어 있어 정책만 만들어서는 동작하지 않고,
   `id`가 bigserial이라 시퀀스 grant가 없으면 INSERT가 `permission denied for sequence`로 거부됩니다.

## 자체 점검(Playwright)

```bash
python3 tools/test_app.py
```

- 데스크톱 1280×800, 모바일 390×844에서 49개 항목을 확인합니다.
- 확인 항목: 90개 토픽 그리드, 검색·준비 중 안내, 6개 메뉴, 구문 연습 30문장,
  나라 이름 파란색 강조(`rgb(37,99,235)`)·본문 검정(`rgb(17,24,39)`), 자동 진행·일시정지,
  완료 팝업 → 매칭 게임 이동, 4장×3세트 매칭(정답/오답 피드백), 4장×2세트 목소리 찾기,
  패스하기 버튼(③④), 랜덤 8문장 읽기·어순, 10문항 퀴즈와 결과, 모바일 배치·가로 스크롤,
  **콘솔 에러 0건**.
- 결과는 `screenshots/report.json`, 화면은 `screenshots/*.png`에 남습니다.
- `?fast=1`을 붙이면 오디오 대기·카운트다운이 짧아져 점검이 빨라집니다.

> 이 작업 환경에는 Chromium 시스템 라이브러리가 없어 `work/sysroot`에 받아 두었습니다.
> 점검 스크립트가 `LD_LIBRARY_PATH`를 스스로 지정합니다. 다른 환경에서는 `playwright install chromium`만 하면 됩니다.

## 알려진 제약

- 음성 인식은 Chrome/Edge(데스크톱·안드로이드)에서 가장 잘 동작합니다. iOS Safari는 14.5+에서 되지만
  인식이 들쭉날쭉할 수 있어 `패스하기`를 함께 두었습니다.
- 사진은 장당 150~250KB(JPEG)입니다. 국가 사진 30장은 2~3MB PNG였던 것을 실제 JPEG(quality 90)로
  다시 인코딩해 72MB → 10MB로 줄였고, 토픽 아이콘은 1254px PNG(1.3MB)를 384px로 줄여 117MB → 7MB로
  줄였습니다. 원본은 `assets/_gen/`(저장소 제외)에 백업해 두었습니다.
- ①의 자동 진행은 화면이 꺼지거나 탭이 백그라운드로 가면 느려집니다(브라우저의 requestAnimationFrame 제한).
- 학습 기록은 브라우저를 바꾸면 이어지지 않습니다. anon 권한을 주면 같은 이름으로 들어올 때 서버 기록을 받아 이어집니다.
## 배포 (GitHub Pages)

`main` 브랜치 루트를 그대로 올리면 됩니다. `assets/_gen/`, `tmp/`, `screenshots/`,
`tools/__pycache__/`는 `.gitignore`로 제외되어 있습니다(저장소 약 680MB).
