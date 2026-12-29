# 이어서 작업하기

브라우저에서 움직이는 3D 캐릭터 페이지. 빌드 도구와 설치할 패키지가 없는 순수 HTML·CSS·JS와 Three.js(`lib/`)로 되어 있다. 무엇이 있는지는 [README.md](README.md), 파일별 역할은 그 안의 '프로젝트 구성'에 있다. 이 문서는 고칠 때 필요한 것만 적는다.

## 시작

```bash
git clone https://github.com/Seung-Won-Yu/dark-sorcerer-3d.git
cd dark-sorcerer-3d
git config user.name "Seung-Won-Yu"
git config user.email "181206300+Seung-Won-Yu@users.noreply.github.com"
```

공개 저장소라 커밋에 개인 메일이 남지 않게 위 주소를 쓴다.

필요한 것은 Chrome, Node 20 이상, Python 3, GitHub 명령줄 도구 `gh`이다. 화면은 `python3 -m http.server 8000`으로 연다. 자료를 만드는 스크립트는 `uvx`(uv)로 돌리고, Blender는 모델이나 동작을 다시 만들 때만 쓴다.

처음 쓰는 컴퓨터라면 `gh auth login`으로 Seung-Won-Yu 계정에 한 번 로그인한다. `gh`에 계정이 여러 개면 기본 계정을 바꾸지 말고 명령마다 `GH_TOKEN=$(gh auth token --user Seung-Won-Yu)`를 붙인다. 올릴 때는 이렇게 한다.

```bash
GH_TOKEN=$(gh auth token --user Seung-Won-Yu) git -c credential.helper= -c credential.helper='!gh auth git-credential' push origin 가지이름
```

잘 받아졌는지는 `node tools/check.mjs`와 `node tools/play.mjs`가 모두 통과하는 것으로 안다.

지난 작업의 기록, 저장소 주인이 좋아하고 싫어하는 것, 멈춰 둔 일은 비공개 저장소에 있다. 모양이나 분위기를 고치기 전에 읽는다.

```bash
GH_TOKEN=$(gh auth token --user Seung-Won-Yu) gh api repos/Seung-Won-Yu/dark-sorcerer-source/contents/작업기록.md -H "Accept: application/vnd.github.raw"
```

## 고치는 순서

1. 가지를 만들어 고친다.
2. `node tools/check.mjs`와 `node tools/play.mjs`를 둘 다 통과시킨다. 뒤의 것은 진짜 Chrome으로 등장부터 싸움까지 해 보며 20초쯤 걸린다.
3. 커밋하고 가지를 올린다. 제목은 `feat:` `fix:` `perf:` `docs:` `refactor:` `ci:` 뒤에 한국어로 쓴다. GitHub에서 같은 검사가 돈다. 문서만 고쳤으면 화면 검사는 건너뛴다. Mac 서버는 몇 분씩 순서를 기다리기도 한다. 빈 서버가 없으면 '실제 화면'이 15분 뒤 '취소'로 끝난다. 코드 문제가 아니니 `gh run rerun 번호 --failed`로 다시 건다.
4. 가지에서 통과한 것을 본 뒤에 `main`에 합친다. 두 검사를 통과하지 않은 커밋은 GitHub가 `main`에 받지 않는다(저장소 설정의 Rules). `check.yml`의 검사 이름('코드와 자료', '실제 화면')을 바꾸면 그 설정의 이름도 함께 바꿔야 한다. 안 그러면 아무것도 올릴 수 없다. `main`에 올라가면 페이지가 바로 배포된다. 공개 주소에서 새 판이 뜨는지 확인한다.

움직임을 바꾸지 않는 정리였다면 고치기 전 판과 견준다. 같은 조작을 두 판에 하고 몸, 카메라, 빛, 소리의 값을 맞대 본다.

```bash
git worktree add ../옛판 main
node tools/compare.mjs ../옛판
```

코드 모양은 prettier `--print-width 130 --single-quote`에 맞춰져 있다(`src/manifest.js`는 빼고).

## 함께 바꿀 것

| 바꾼 것 | 함께 할 일 |
| --- | --- |
| `src/`에 파일을 더하거나 뺌 | `python3 tools/web/preload.py` |
| `assets/`의 파일 | `python3 tools/web/manifest.py`. 빠뜨리면 방문자가 예전 파일을 본다 |
| 화면에 보이는 글 | `src/lang.js`의 영어 표 |
| 단추 높이, 화면 가장자리 여백 | `src/style.css` 맨 위의 `--small --big --left --right --top --foot`. 단추 하나에만 따로 적지 않는다 |
| 새 동작 | `tools/play.mjs`의 '동작' 검사. 화면 단추에 있는 것과 이름이 '피격'으로 시작하는 것은 저절로 들어간다 |
| 등장 장면의 때(`src/show.js`) | `tools/web/step5_music.py`의 `EYES, CUT, FIRES, RISE, HOME`을 맞추고 등장 곡을 다시 만든다 |
| 성의 창 모양 | `src/storm.js`의 `panes()` |
| 걷기·뛰기 속도(1.035, 3.49 m/s) | 동작에서 잰 값이라 숫자만 바꾸면 발이 미끄러진다 |
| Three.js 버전 | `src/assets.js`의 `swap()`부터 본다. r188의 내부 값을 바꿔 끼운다 |

## 정해진 것

바꾸려면 저장소 주인에게 먼저 묻는다.

- 뼈대는 19개 그대로 쓴다. 뼈를 더하거나 이름·부모를 바꾸지 않는다.
- 재질과 빛, 낮은 카메라는 여러 번 고쳐 통과한 값이다. 정면 빛을 세게 하거나 모서리를 밝게, 틈을 검게 강조하면 모형처럼 보인다.
- 음악과 목소리도 지금 판을 기준으로 한다.
- 인상은 키 크고 위엄 있게. 같은 단추를 여러 번 누르면 다른 동작이 나오는 편이 좋다.
- 독자 캐릭터다. 남의 작품 이름, 음악, 그림을 페이지와 문서에 넣지 않는다.
- 캐릭터 원형은 "3D 제작 도구로 만든 모델을 Blender에서 다시 다듬음"으로 적는다. 처음부터 손으로 만들었다고 쓰지 않는다.
- 화면의 번쩍임은 1초에 세 번을 넘기지 않는다.
- README의 숫자는 직접 잰 것만 쓴다.

## 놓치기 쉬운 것

- `index.html`의 importmap은 modulepreload보다 앞에 있어야 한다. 뒤에 있으면 느린 기기에서 새로고침할 때 열리지 않는다.
- 화면은 자료를 받는 동안 삼각형 하나짜리 대역(`bodyDoubles`, `foeDoubles`, `clothDouble`)으로 재질을 미리 준비해 두고 연다(`src/warm.js`). 재질을 더하거나 형태에 값을 더하면 대역도 똑같이 고친다. 어긋나면 `demo.unready()`가 0이 아니고, 처음 그릴 때 화면이 멈칫한다.
- 바닥 반사와 본 화면은 같은 `samples: 4`로 그려야 재질을 한 벌만 준비한다. 대신 면 끝에서 값이 음수나 무한대로 넘칠 수 있으니 `pow`에 넣기 전에 `max(…, 0.)`로 막는다. 안 막으면 바닥에 검은 얼룩이 생긴다.
- `Material.clone()`은 `defines`를 옮기지 않는다.
- 관절은 이중 사원수로 계산한다. 일반 방식으로 바꾸면 비틀리는 곳이 5 cm까지 어긋난다.
- 등장 장면의 불빛은 `stage`와 `magicU.uDawn`, 불 끄기는 `hush`와 `DUSK`로만 조절한다.
- 화면을 여는 데 필요한 것만 먼저 받는다. `hero.bin`에는 크게 움직이는 천 모양까지만 있고 자잘한 주름은 `hero_more.bin`으로 뒤에 온다. 휴대폰은 `hero_s.bin`과 `hero_s_more.bin`이다. 네 파일은 늘 같이 만든다.
- 그림은 PC와 휴대폰 모두 `tex/s/`로 먼저 열고 뒤에서 선명하게 바꾼다. 그림을 바꾸면 세 벌을 같이 만든다.
- 긴 일 사이에 쉴 때는 `setTimeout`이 아니라 `base.js`의 `breathe()`를 쓴다. 가려진 창에서는 타이머가 1초에 한 번으로 늦춰져 여는 데 30초가 넘게 걸린다.
- 싸움의 세기는 `src/duel.js` 위쪽의 `BLOWS`, `WOUND`, `GENTLE`, `MEND`, `RELIEF`에 있다. 아무 공격이나 누를 때 석상 하나는 늘 이기고, 둘은 세 번에 두 번쯤 이기게 맞춰 두었다.
- 카메라를 바꾸면 전에 안 보이던 천장이나 복도 끝의 흠이 드러난다. 위쪽과 양 끝도 찍어 본다.
- 속도는 컴퓨터가 한가할 때, 두 판을 번갈아 재서 비교한다. 다른 무거운 프로그램이 돌면 같은 판도 9~40 ms로 흔들린다. 가려진 창에서는 화면 갱신이 줄어 틀리게 나온다.

## 여는 시간

처음 온 사람이 3D를 볼 때까지. 그래픽카드가 재질을 처음 준비하는 시간까지 넣어, 두 판을 번갈아 쟀다(2026-12-29, M4 Pro, Chrome).

| 조건 | 전 | 후 |
| --- | ---: | ---: |
| PC 20 Mbps | 10.6초 | 3.1초 |
| PC 300 Mbps | 6.0초 | 2.9초 |
| 휴대폰 흉내(12 Mbps, 처리 속도 4분의 1) | 11.4초 | 3.9초 |

다시 잴 때는 `node tools/load.mjs`를 쓴다. 옛 판은 폴더를 붙여(`node tools/load.mjs ../옛판`) 번갈아 잰다.

지금은 재질을 준비하는 2.5초가 바닥이라, 받는 양을 더 줄여도 PC에서는 빨라지지 않는다. 해 보고 되돌린 것:

- 소리 장치를 나중에 열기: 재질을 준비하는 중에 열면 0.1초가 아니라 0.29초를 막아 더 늦다. 코드보다 먼저 열면 첫 그림이 0.12초 늦다. 그래서 코드가 다 온 직후 `src/audio.js`에서 연다.
- 결 무늬(`detailTexture`)를 준비를 건 뒤에 만들기: 빨라지지 않고 들쭉날쭉해진다.
- 대역을 `visible`로 숨기며 하나씩 그리기: 딸린 빛까지 꺼져 재질을 모두 다시 준비한다. `layers`로 숨긴다.

## 시험할 때

브라우저에서 `demo`(`src/demo.js`)로 안을 들여다본다. `demo.manual(true)` 뒤에 `demo.tick(1/60)`을 되풀이하면 시간을 손으로 돌리고, `demo.render()`로 한 장을 그린다. `demo.attack('베기')`, `demo.duel()`, `demo.views()`가 자주 쓰인다. 창을 띄우고 누르고 찍는 도구는 `tools/browser.mjs`이고, 쓰는 예는 `tools/play.mjs`에 있다.

## 모델과 동작을 다시 만들 때

원본은 크고 공개할 수 없어 비공개 저장소 [dark-sorcerer-source](https://github.com/Seung-Won-Yu/dark-sorcerer-source)에 따로 있다(저장소 주인만 열린다). 화면, 싸움, 소리만 고칠 때는 받지 않아도 된다. 필요하면 이 폴더에서 아래를 차례로 돌린다. 1.3 GB를 받아 스크립트가 찾는 자리에 풀고, `.gitignore`에 적혀 있어 커밋되지 않는다.

```bash
export GH_TOKEN=$(gh auth token --user Seung-Won-Yu)
gh release download -R Seung-Won-Yu/dark-sorcerer-source -p character.tar -p shared.tar -p web.tar -D tools
for f in character shared web; do tar -xf tools/$f.tar -C tools && rm tools/$f.tar; done
```

원본을 고쳤으면 같은 이름으로 묶어 그 저장소에 새 릴리스로 올린다. 이 컴퓨터에만 두면 잃어버리기 쉽다.

| 원본 | 쓰임 |
| --- | --- |
| `character/걷기_뛰기.blend` | 캐릭터, 성, 동작이 모두 든 완성본 |
| `character/원본/`, `질감/`, `*.npz`, `shared/body.npz` | 완성본을 처음부터 다시 조립할 때 |
| `web/동작자료/` | 25개 동작을 구운 `character.glb`와 `clips.json`, 동작별 천 계산(`*.npz`) |
| `web/구운자료/` | 줄이기 전의 그림과 성 모델 |

새 동작을 더하는 순서. `Blender`는 `/Applications/Blender.app/Contents/MacOS/Blender`(5.1에서 확인)이다.

1. `Blender -b tools/character/걷기_뛰기.blend -P tools/web/step1_lite.py -- 임시/lite.blend`
2. `step3_magic.py`나 `step3_poise.py`처럼 자세를 적고 천을 계산해 `*.npz`로 남긴다. 끝에 `pose`를 붙이면 천 계산 없이 자세만 그림으로 본다.
3. `step3_export.py`로 모든 동작을 묶어 `character.glb`와 `clips.json`을 만든다.
4. `uvx --with numpy python tools/web/pack_hero.py 폴더 임시/hero.bin`, 이어서 `… 임시/hero_s.bin 가볍게`
5. `node tools/web/split_hero.mjs 임시/hero.bin assets/hero`, 이어서 `… 임시/hero_s.bin assets/hero_s`
6. `python3 tools/web/manifest.py`

그림은 `textures.py`, 성은 `pack_scene.py`, 석상은 `step6_foe.*`, 소리는 `step2_sound.py`와 `step4`·`step5`·`step7`·`step8`이 만든다. 쓰는 법은 파일 첫머리에 있다. 성, 왕좌, 석상은 임시폴더에 만든 뒤 `node tools/web/pack_room.mjs 임시폴더 assets`로 줄여 적는다. `pack_scene.py`가 만드는 `throne.bin`에는 옛 석상이 붙박이로 서 있으므로, 먼저 `step6_foe.mjs`로 떼어 낸다. 이때 입력은 옛 커밋의 파일이 아니라 방금 만든 `throne.bin`이어야 한다. 옛 파일을 넣으면 새로 고친 성이 되돌아간다.

## 아직 못 한 것

- 컴퓨터의 사파리 앱에서는 확인하지 못했다. 같은 엔진(WKWebView)으로는 1초에 열리는 것을 보았다. 휴대폰에서는 잘 되는 것을 확인했지만 초당 장수는 재지 않았다.
- 손가락과 망토에는 뼈가 없다. 손 쥠과 천은 모양 바꾸기와 계산으로 한다.
- `tools/character`와 `tools/shared`의 Blender 스크립트는 2026-12-29에 부르는 곳이 없는 함수 33개를 뺐다. 문법과 부르는 이름만 확인했고, 처음부터 다시 조립해 보지는 않았다. 조립하다 없는 이름이 나오면 커밋 `7b367dd`의 앞 판에서 찾는다.
