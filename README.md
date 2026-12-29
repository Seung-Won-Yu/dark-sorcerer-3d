<div align="center">

# 암흑의 마법사

**Dark Sorcerer 3D** — 브라우저에서 직접 움직이는 3D 캐릭터

### [▶ 바로 열어 보기](https://seung-won-yu.github.io/dark-sorcerer-3d/) · [In English](https://seung-won-yu.github.io/dark-sorcerer-3d/?lang=en)

Vanilla JavaScript · Three.js · Blender · Python

[둘러보기](#둘러보기) · [성에서 일어나는 일](#성에서-일어나는-일) · [조작](#조작) · [작업 내역](#작업-내역) · [성능](#성능) · [로컬 실행](#로컬-실행) · [이용 조건](TERMS.md)

<img src="docs/entrance.webp" width="100%" alt="불 꺼진 성에서 화로가 차례로 타오르고 왕좌의 인물이 일어서는 등장 장면">

동작&nbsp;**25가지** · 뼈대&nbsp;**19개** · 삼각형&nbsp;**30만&nbsp;개**<br>
첫&nbsp;화면&nbsp;**0.2초**, 3D&nbsp;**3.1초**&nbsp;(20&nbsp;Mbps) · **60&nbsp;fps**&nbsp;(M4&nbsp;Pro)

</div>

> **English** — An armored dark sorcerer you can move in the browser. Walk, fly, cast spells, and wake the statues beside the throne to fight them. Bring one down and both come for you next time. Press `R` to wake a statue and `P` for photo mode. The page follows your browser language, or [open it in English](https://seung-won-yu.github.io/dark-sorcerer-3d/?lang=en).

## 둘러보기

- **[전시 보기](https://seung-won-yu.github.io/dark-sorcerer-3d/#show)** — 처음 열면 어둠 속에 눈빛만 떠 있습니다. 들어가기를 누르면 음악이 시작되면서 화로가 차례로 타오르고, 왕좌에서 턱을 괴고 있던 인물이 한마디 하며 일어섭니다. 이어서 가면, 가슴 갑옷, 망토, 지팡이, 마법진 앞으로 다가가 봅니다.
- **[조작하기](https://seung-won-yu.github.io/dark-sorcerer-3d/#play)** — 방향키로 걷고, 뛰고, 떠올라 납니다. 마법진·번개·순간이동·베기를 바로 쓰고, 손짓 하나로 성의 불을 끄고, 석상을 깨워 싸웁니다.
- **[동작 보기](https://seung-won-yu.github.io/dark-sorcerer-3d/#motion)** — 동작 25가지를 골라 느리게 돌리고, 한 장씩 넘기고, 지팡이 끝과 손발이 지나는 궤적을 봅니다.
- **[모델링 보기](https://seung-won-yu.github.io/dark-sorcerer-3d/#model)** — 부품 16개를 벌리거나 하나만 골라 보고, 형태·철망·뼈대·표면 굴곡으로 바꿔 봅니다.

어느 화면에서나 `P`를 누르면 시간이 멈추고, 각도를 골라 사진을 찍을 수 있습니다.

![인물이 지팡이에서 번개를 터뜨리고, 두 배 가까이 큰 석상의 가슴에 금이 가는 모습](docs/duel.jpg)

<table>
  <tr>
    <td width="50%"><img src="docs/mask.jpg" alt="가면을 가까이 본 전시 화면"><br><sub>전시: 가면</sub></td>
    <td width="50%"><img src="docs/staff.jpg" alt="지팡이 끝의 불씨를 가까이 본 전시 화면"><br><sub>전시: 지팡이</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/motion.jpg" alt="내려찍기 동작을 멈춰 보는 화면"><br><sub>동작 보기</sub></td>
    <td width="50%"><img src="docs/model.jpg" alt="부품을 벌려 보는 화면"><br><sub>모델링 보기</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/win.jpg" alt="무너진 석상 옆에서 지팡이를 치켜들고, 성의 불이 초록으로 타오르는 모습"><br><sub>두 석상을 무너뜨렸을 때</sub></td>
    <td width="50%"><img src="docs/lose.jpg" alt="불이 꺼진 성에서 무릎을 꿇은 인물과 그 뒤에 선 석상"><br><sub>쓰러졌을 때</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/throne.jpg" alt="왕좌에 기대어 턱을 괸 모습"><br><sub>왕좌에서 턱 괴기</sub></td>
    <td width="50%"><img src="docs/dark.jpg" alt="불이 꺼진 성에서 눈빛과 지팡이 불씨만 남은 모습"><br><sub>성의 불을 끈 뒤</sub></td>
  </tr>
</table>

<details>
<summary>사진 더 보기</summary>

<table>
  <tr>
    <td width="50%"><img src="docs/storm.jpg" alt="불 꺼진 성의 큰 창 너머로 번개가 치고 바닥에 창빛이 비치는 모습"><br><sub>창밖에 번개가 칠 때</sub></td>
    <td width="50%"><img src="docs/statues.jpg" alt="왕좌 양옆에서 눈을 뜬 두 석상"><br><sub>눈을 뜬 석상</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/seam-green.jpg" alt="순간이동해 나타난 뒤 가슴판 틈에서 초록빛이 새어 나오는 모습"><br><sub>갑옷 틈의 빛: 순간이동</sub></td>
    <td width="50%"><img src="docs/seam-fire.jpg" alt="왼손에 불을 모은 뒤 갑옷 틈이 달아오른 모습"><br><sub>갑옷 틈의 빛: 기운 모으기</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/photo.jpg" alt="시간을 멈추고 세로 비율로 사진을 찍는 화면"><br><sub>사진 찍기</sub></td>
    <td width="50%"><img src="docs/floor.jpg" alt="화로의 불빛과 인물이 돌바닥에 희미하게 비치는 모습"><br><sub>돌바닥에 비치는 불빛</sub></td>
  </tr>
</table>

</details>

![휴대폰에서 본 전시, 조작, 싸움, 동작 보기 화면](docs/phone.jpg)

<div align="center"><sub>휴대폰에서는 화면의 조작판과 단추로 움직입니다</sub></div>

## 성에서 일어나는 일

<img src="docs/magic.webp" width="100%" alt="마법진을 그리고 순간이동하는 모습">

- **인물** — 가만히 서 있으면 고개가 한 박자 늦게 마우스를 따라와 내려다보고, 이따금 망토를 젖힙니다. 왕좌에 앉혀 두면 스스로 턱을 괩니다.
- **성** — 주먹을 쥐면 가까운 화로부터 하나씩 꺼지고, 다시 쥐면 먼 데서부터 살아납니다. 큰 마법을 쓰면 불빛이 초록으로 바뀌고, 까마귀가 날아오르고, 향로와 기둥의 천이 흔들립니다.
- **폭풍** — 번개가 치면 창 모양 빛이 바닥과 벽에 드리웁니다. 천둥은 가까울수록 빨리, 멀수록 늦게 따라옵니다.
- **석상** — 인물이 다가오거나 앉으면, 또는 불이 꺼지면 눈을 뜹니다. `R`을 누르면 돌을 깨고 받침에서 뛰어내려 덤빕니다. 맞은 자리부터 금이 가고, 마지막에는 조각조각 무너집니다.
- **싸움** — 처음에는 석상 하나가 깨어나고, 무너뜨리면 다음부터 둘이 함께 덤빕니다. 둘이어도 한 번에 하나씩만 때립니다. 맞으면 힘이 닳고, `I`로 기운을 모으면 되찾습니다. 이기면 성의 불이 초록으로 타오르고, 지면 불이 꺼지며 무릎을 꿇습니다. 가장 빨리 이긴 시간은 그 기기에 남습니다.
- **망토** — 돌아서면 한 박자 늦게 따라오고, 멈추면 앞으로 쏠렸다 가라앉고, 바람이 불면 부풉니다.
- **바닥** — 인물과 불꽃, 번개가 젖은 듯한 돌바닥에 희미하게 비칩니다.
- **갑옷** — 마법을 쓰면 안에 찬 기운이 판과 판 사이로 새어 나옵니다. 기운을 모을 때는 손으로 모이고, 마법진은 발끝에서, 순간이동은 가슴에서 퍼집니다.
- **목소리** — 일어설 때와 마법진을 그릴 때 가면 속에서 낮게 울리는 말을 합니다. 뜻이 없는 지어낸 언어입니다.
- **음악** — 이 장면을 위해 새로 쓴 곡입니다. 일어설 때는 합창, 금관, 파이프 오르간, 북이 한꺼번에 가락을 부르고, 끝나면 낮은 현악과 먼 합창이 이어받습니다. 큰 마법을 쓰면 같은 가락이 크게 울리고, 불을 끄면 먹먹해지며 심장 소리만 남습니다.

## 조작

| 키 | 동작 | 키 | 동작 |
| :---: | --- | :---: | --- |
| 방향키 | 이동 | `O` | 마법진 |
| `Shift` | 뛰기 | `Space` | 떠오르기·내려서기 |
| `X` | 뒷걸음 | `E` | 순간이동 |
| `J` | 베기 | `U` | 번개 부르기 |
| `K` | 내려찍기 | `I` | 기운 모으기(싸울 때는 힘 되찾기) |
| `L` | 불꽃 쏘기 | `H` | 공격 맞기(누를 때마다 다름) |
| `F` | 왕좌에 앉기 | `T` | 턱 괴기(왕좌로 가서 앉은 뒤) |
| `V` | 망토 젖히기 | `G` | 성의 불 끄고 켜기(앉아서도) |
| `R` | 석상 깨우기 | `P` | 사진 찍기 |
| `M` | 소리 켜고 끄기 | `N` | 음악만 켜고 끄기 |

휴대폰에서는 자주 쓰는 다섯 개가 먼저 보이고, 나머지는 '더 보기'에 있습니다. 다른 앱에 다녀오거나 메모리가 모자라 3D 화면이 멈추면, 있던 자리에서 저절로 다시 열립니다.

<details>
<summary>화면별 조작과 접근성</summary>

- **첫 화면** — `Enter`나 화면을 눌러 들어가고, 등장 장면은 `Esc`나 화면을 눌러 건너뜁니다.
- **전시 보기** — `←` `→`나 휠, 휴대폰에서는 옆으로 밀어 다음 부위로 넘어갑니다.
- **동작 보기** — `Space`로 멈추고 `←` `→`로 한 장씩, `↑` `↓`로 동작을 넘깁니다.
- **사진 찍기** — 끌어서 돌리고, 휠이나 두 손가락으로 다가가고, 방향키로 옮깁니다. 화면 그대로, 정사각형, 세로 가운데 골라 긴 쪽 2880픽셀(휴대폰은 2160픽셀)로 저장합니다.
- **언어** — 브라우저 언어를 따르고, 머리줄의 단추로 한국어와 영어를 바꿉니다.
- **키보드** — 화면의 단추는 `Tab`으로 골라 `Enter`로도 누를 수 있습니다.
- **움직임 줄이기** — 기기에서 켜 두면 등장 장면, 화면 흔들림, 모델 자동 회전을 끄고, 번개는 번쩍이지 않고 구름만 천천히 밝아집니다. 켜지 않았을 때도 번쩍임은 1초에 세 번을 넘지 않습니다.

</details>

## 작업 내역

### 만든 순서

| 묶음 | 한 일 |
| --- | --- |
| **모델과&nbsp;성** (1~4) | 캐릭터를 8등신으로 다듬어 가면과 갑옷을 다시 만들고, 동작과 천, 왕좌가 있는 성을 만들었습니다. |
| **웹으로&nbsp;옮기기**&nbsp;(5~8) | 삼각형을 107만 개에서 30만 개로, 받는 자료를 80.7 MB에서 12.7 MB로 줄여 브라우저에서 움직이게 했습니다. |
| **연출** (9~13) | 왕좌에서 일어서는 등장 장면, 부위별 전시, 몸짓, 창밖의 번개, 갑옷 틈의 빛, 음악을 더했습니다. |
| **놀거리** (14~19) | 조작 단추와 첫 화면을 고치고, 석상과의 싸움, 바닥 반사, 목소리, 사진, 영어를 넣었습니다. |
| **완성도** (20~26) | 코드를 나누고, 휴대폰용 자료와 살아 있는 망토, 이기고 지는 싸움, 실제 화면 검사를 더한 뒤 전체를 점검하고 여는 시간을 3분의 1로 줄였습니다. |

<details>
<summary>26단계 모두 보기</summary>

| | 단계 | 한 일 |
| :---: | --- | --- |
| 1 | **원형과 뼈대** | 캐릭터 원형과 뼈대 19개를 준비했습니다. |
| 2 | **비율과 디테일** | Blender에서 6등신을 8등신으로 바꾸고 겹판 가면, 비늘처럼 겹친 가슴 갑옷, 틈의 사슬, 팔각별 문장, 지팡이를 다시 만들었습니다. |
| 3 | **동작과 천** | 걸음, 공격, 왕좌 동작을 코드로 계산하고, 망토와 치마는 몸에 부딪히며 흔들리는 모양을 계산해 동작마다 담았습니다. |
| 4 | **성** | 왕좌와 석상, 고딕 창, 화로와 촛불이 있는 큰 홀을 만들었습니다. |
| 5 | **웹으로 옮기기** | 삼각형 107만 개를 30만 개로 줄이고 표면과 불빛을 그림으로 구워 방향키로 움직이게 했습니다. |
| 6 | **재질과 카메라** | 피규어처럼 보이던 재질과 빛, 카메라 자리를 실제 크기의 인물처럼 보이게 다시 맞췄습니다. |
| 7 | **공개** ([59beeb7](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/59beeb7)) | 마법진·떠오르기·순간이동과 동작 보기, 모델링 보기를 더하고 받는 자료를 줄였습니다. |
| 8 | **다듬기** ([74f4222](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/74f4222)) | 첫 몇 초의 끊김을 없애고 키보드와 휴대폰 조작을 손봤습니다. |
| 9 | **등장과 전시** ([2a7eca7](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/2a7eca7)) | 왕좌 등장 장면, 부위별 전시, 낮은 카메라, 마우스를 따라오는 시선을 넣었습니다. |
| 10 | **몸짓** ([e8213db](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/e8213db)) | 턱 괴기, 망토 젖히기, 손짓으로 불 끄기를 더했습니다. |
| 11 | **번개와 석상** ([3fa631c](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/3fa631c)) | 창밖에 폭풍을 넣고, 석상이 눈을 뜨게 했습니다. |
| 12 | **갑옷 틈의 빛** ([ad12c30](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/ad12c30)) | 마법마다 다른 자리에서 빛이 퍼지게 했습니다. |
| 13 | **음악** ([ff86612](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/ff86612), [35abac4](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/35abac4)) | 등장 곡과 장면을 따라 바뀌는 배경 음악을 써서 넣었습니다. |
| 14 | **조작 단추** ([8d2a26a](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/8d2a26a)) | 단추를 이동·공격·마법·몸짓으로 묶고, 휴대폰에서는 다섯 개만 남겨 인물을 가리지 않게 했습니다. |
| 15 | **첫 화면** ([358b9b4](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/358b9b4)) | 3D를 받기 전에 첫 화면을 먼저 띄우고, 미리 누르면 받는 대로 등장 장면이 시작되게 했습니다. |
| 16 | **석상과 싸우기** ([1e1a0dc](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/1e1a0dc)) | 석상을 가벼운 모델로 다시 만들어 깨어나고, 싸우고, 무너지게 했습니다. |
| 17 | **바닥 반사** ([44870d0](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/44870d0)) | 움직이는 것만 바닥 아래로 뒤집어 한 번 더 그려 돌바닥에 비치게 했습니다. |
| 18 | **목소리** ([0697a74](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/0697a74)) | 성대의 떨림과 입안의 울림을 계산해 낮은 목소리 세 마디를 만들었습니다. |
| 19 | **사진과 영어** ([d02c3e0](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/d02c3e0)) | 시간을 멈추고 찍는 사진 화면과 영어 화면을 더했습니다. |
| 20 | **코드 정리** ([2ef095f](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/2ef095f)) | 2,680줄이던 `main.js`를 역할별로 나누고, 올릴 때마다 도는 자동 검사를 붙였습니다. |
| 21 | **휴대폰** ([f4d1c81](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/f4d1c81)) | 휴대폰에는 면을 절반으로 줄인 캐릭터와 작은 그림을 보내고, 멈춘 화면이 저절로 다시 열리게 했습니다. |
| 22 | **살아 있는 망토** ([b56bb1d](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/b56bb1d)) | 미리 계산한 천 모양 위에 지금의 움직임과 바람을 얹었습니다. |
| 23 | **이기고 지는 싸움** ([200ce51](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/200ce51)) | 인물에게도 닳는 힘을 주고, 두 석상이 함께 덤비게 하고, 이긴 장면과 진 장면을 넣었습니다. |
| 24 | **실제 화면 검사** ([e79b1fe](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/e79b1fe)) | 올릴 때마다 진짜 브라우저로 등장부터 싸움까지 해 보게 했습니다. |
| 25 | **마무리 점검** ([e6fee81](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/e6fee81), [35a8ef7](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/35a8ef7)) | 모든 화면의 정렬선과 단추 높이를 맞추고, 연결이 끊겨도 다시 받거나 이유를 알리게 했습니다. |
| 26 | **빨리 열기** ([137d763](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/137d763), [04f0c66](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/04f0c66)) | 여는 데 필요한 것만 먼저 받고, 받는 동안 그래픽 준비를 끝내 두게 했습니다. |
| 27 | **이어받기 정리** ([5819e27](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/5819e27), [7b367dd](https://github.com/Seung-Won-Yu/dark-sorcerer-3d/commit/7b367dd)) | 다시 1,799줄로 불어난 `main.js`를 맡은 일별로 나누고, 같은 조작을 해서 두 판이 똑같이 움직이는지 견주는 도구를 넣었습니다. |

</details>

<table>
  <tr>
    <td width="50%"><img src="docs/before.jpg" alt="쇠가 어둡고 고르게 보이는 이전 재질"><br><sub>재질을 맞추기 전</sub></td>
    <td width="50%"><img src="docs/after.jpg" alt="강철과 놋쇠, 벨벳이 구분되어 보이는 지금 재질"><br><sub>맞춘 뒤: 강철, 놋쇠, 벨벳이 구분됨</sub></td>
  </tr>
</table>

### 풀었던 문제

| 문제와 원인 | 고친 방법 | 결과 |
| --- | --- | --- |
| **인물이 피규어처럼 보임**<br>쇠 색이 실제 강철의 10분의 1쯤으로 어둡고, 카메라가 머리 높이에서 내려다봄 | 강철·놋쇠·무쇠의 반사를 나누고, 허리 높이에서 올려다보게 함 | 위 사진 |
| **받는 자료가 큼**<br>정점과 동작을 소수점 그대로 담음 | 정수로 바꿔 같은 자리 바이트끼리 모아 압축, 그림은 AVIF | 80.7 MB → 12.7 MB |
| **첫 화면이 늦게 뜸**<br>3D 자료를 다 받아야 들어가기 단추가 보임 | 어둠 속 눈빛을 그림 한 장으로 먼저 띄우고, 3D는 뒤에서 받음 | 6.7초 → 0.2초 (20 Mbps) |
| **3D 장면이 늦게 열림**<br>다 받은 뒤에야 재질을 준비하고, 당장 보이지 않는 주름과 큰 그림까지 먼저 받음 | 받는 동안 삼각형 하나짜리 대역으로 재질을 준비하고, 여는 데 필요한 것만 먼저 받음 | PC 10.6초 → 3.1초<br>휴대폰 11.4초 → 3.9초 |
| **웹에서 관절이 Blender와 다름**<br>일반적인 뼈대 계산은 비틀리는 곳이 최대 5 cm 어긋남 | 이중 사원수로 계산 | 몸의 95%가 0.7 mm 안 |
| **처음 12초 동안 끊김**<br>선명한 그림을 한 번에 바꿔 끼움 | 512픽셀 조각으로 나눠 채움 | 끊긴 장 18개 → 1개 |
| **사파리 엔진에서 늦게 열림**<br>같은 재질을 두 번 준비함 | 준비할 때와 그릴 때의 조건을 맞춤 | 13.4초 → 1.2초 |
| **바쁜 컴퓨터에서 등장 장면이 음악보다 늦음**<br>장면과 음악이 시간을 따로 잼 | 장면이 음악의 시각을 따라감 | 최대 2초 → 0.3초 안팎 |
| **음악에서 일어서는 순간이 약함**<br>바로 앞과 소리 크기 차이가 작음 | 합창·금관·오르간·북을 더해 그 순간을 키움 | 바로 앞보다 7 dB → 12 dB 큼 |
| **휴대폰에도 PC와 같은 자료를 보냄**<br>작은 화면에서는 보이지 않는 면과 그림까지 받음 | 있던 점만 골라 남겨 뼈대와 천이 그대로 맞는 가벼운 캐릭터를 따로 만듦 | 12.7 MB → 7.6 MB |
| **느린 기기에서 새로고침하면 열리지 않음**<br>코드를 미리 받는 줄이 three.js의 위치를 알려 주는 줄보다 앞에 있음 | 두 줄의 순서를 바꾸고, 되풀이 새로고침을 검사에 넣음 | 40번 중 34번 실패 → 0번 (속도를 8분의 1로 늦춘 Chrome) |
| **연결이 끊기면 0%에서 멈춤**<br>코드 파일을 못 받은 것은 화면 오류로 올라오지 않아 알아채지 못함 | 받기 실패를 따로 듣고, 큰 자료는 받다가 끊겨도 다시 받음 | 멈춘 채 안내 없음 → 다시 받아서 열리거나 이유와 단추가 보임 |

## 성능

| 항목 | 처음 시제품 | 지금(PC) | 지금(휴대폰) |
| --- | ---: | ---: | ---: |
| 3D 장면이 열릴 때까지 걸리는 시간 | 재지 않음 | **3.1초** | **3.9초** |
| 3D 장면이 열릴 때까지 받는 자료 | 80.7 MB | **5.7 MB** | **4.3 MB** |
| 캐릭터와 동작 파일(나중에 채우는 주름까지) | 63.5 MB | **5.9 MB** | **2.5 MB** |
| 캐릭터의 삼각형 | 30만 개 | **30만 개** | **14만 개** |
| 재질을 준비하는 횟수 | 83번 | **54번** | **54번** |

- 천의 압축 오차는 99.9%가 12 mm 안쪽입니다.
- 걸리는 시간은 처음 온 사람 기준입니다. PC는 20 Mbps, 휴대폰은 12 Mbps에 처리 속도를 4분의 1로 낮춘 Chrome에서 여러 번 재어 가운데 값을 적었습니다. PC로 다시 오면 0.9초입니다.
- 장면이 열린 뒤 자잘한 천 주름과 더 선명한 그림을 채웁니다. 효과음(0.9 MB)과 음악 네 곡(1.4 MB)도 뒤에 받고, 데이터 절약을 켠 기기에서는 음악을 켤 때 받습니다.
- 두 석상이 함께 덤벼도 한 장을 만드는 시간은 석상이 없을 때보다 2 ms쯤만 늡니다. 바닥 반사는 한 장에 0.7 ms쯤 더 듭니다.
- 느린 기기에서는 바닥 반사부터 끄고, 그래도 느리면 해상도를 한 단계씩 낮춥니다.

개발용 Mac(Apple M4 Pro)의 Chrome에서 조작 화면은 1728×1080과 390×844, 전시 화면은 1728×1080에서 초당 60장으로 쟀습니다. 다른 무거운 프로그램이 함께 돌 때는 잠깐씩 끊겼습니다. 휴대폰의 숫자는 Chrome에서 휴대폰 화면을 흉내 내어 잰 것이고, 실제 휴대폰에서는 아직 재지 않았습니다.

## 로컬 실행

설치할 것이 없습니다. 파일을 직접 열면 자료를 읽지 못하므로 간단한 서버로 엽니다.

```bash
python3 -m http.server 8000
```

그런 다음 <http://localhost:8000>을 엽니다.

<details>
<summary>프로젝트 구성</summary>

```
index.html          화면 틀과 먼저 뜨는 첫 화면
src/
  main.js           조립: 자료를 받아 성과 인물을 세우고 화면을 돌리기 시작한다

  조작과 동작
  keys.js  hud.js   자판, 화면의 단추와 조이스틱
  walk.js           매 장면: 누른 방향으로 걷고 돌고 앉으며 동작을 섞는다
  acts.js           동작을 시작하고 잇는 규칙: 공격, 맞기, 떠오르기, 왕좌
  strike.js         맞는 순간의 불티, 빛, 흔들림
  finish.js         자세가 정해진 뒤: 고개, 망토, 발, 불빛, 카메라
  hero.js           인물의 상태와 뼈
  motion.js         동작 섞기: 속도와 가속도가 끊기지 않게 잇는다
  legs.js follow.js 계단에서 무릎 굽히기, 따라가는 카메라

  몸
  body.js skin.js   갑옷과 천을 뼈대에 묶기, 재질
  skeleton.js       관절 계산(이중 사원수)
  cloth.js          망토와 치마: Blender에서 계산한 천 모양을 그래픽카드에서 섞는다
  cape.js           지금의 움직임과 바람을 망토에 얹기
  seam.js           갑옷 틈에서 새어 나오는 빛

  성과 효과
  room.js           불을 끄고 켜기, 번개의 때, 초록 불빛
  hall.js ground.js 성 짓기, 계단 높이와 벽
  light.js flame.js 달빛, 화로, 지팡이 불, 불꽃
  floor.js mirror.js 바닥과 바닥에 비치는 모습
  storm.js statue.js 창밖의 구름과 번개, 석상의 눈빛
  life.js           까마귀, 향로, 기둥의 천
  effects.js        화면에 뜨는 효과를 만들어 두는 곳
  magic.js  fx.js   마법진, 번개, 불티, 안개, 베기 궤적

  싸움
  duel.js  foe.js   규칙과 이기고 지는 장면, 깨어난 석상
  arena.js          싸움을 주인과 성에 잇기

  소리
  audio.js          받아 두고 켜고 끄기
  sound.js music.js 효과음과 목소리, 장면에 맞춰 섞는 음악

  화면
  views.js          네 화면 바꾸기
  show.js           등장 장면과 부위별 전시
  motionview.js     동작 보기
  modelview.js      모델링 보기
  photo.js lang.js  사진 찍기, 한국어와 영어

  받기와 그리기
  early.js assets.js 큰 자료부터 부르기, 그림을 선명한 것으로 바꾸기
  pack.js codec.js  받은 자료 풀기
  warm.js           받는 동안 대역으로 재질을 미리 준비하기
  screen.js         그리는 도구, 화각, 느릴 때 해상도 낮추기
  revive.js         멈춘 화면 다시 열기
  base.js           여러 파일이 함께 쓰는 값과 짧은 함수
  demo.js           검사와 콘솔에서 안을 들여다보는 창구
assets/             웹용으로 줄인 모델·그림·소리(hero_s*.bin은 휴대폰용, *_more.bin은 열린 뒤에 채우는 주름)
lib/                Three.js r188 (MIT)
tools/              제작에 쓴 Blender·Python 스크립트와 검사
```

고친 뒤에는 검사 두 가지를 돌립니다. GitHub에 올릴 때도 같은 검사가 돕니다.

```bash
node tools/check.mjs
```

코드 문법과 파일끼리의 연결, 자료와 소리 목록, PC용과 휴대폰용 캐릭터의 짝, 여는 데 받는 양, 영어 표, 문서의 링크를 봅니다.

```bash
node tools/play.mjs
```

컴퓨터에 깔린 Chrome을 따로 띄워 등장 장면, 모든 동작, 싸움에서 이기고 지기, 네 화면과 영어, 휴대폰 화면(가장 좁은 320칸까지), 멈춘 화면 되살리기, 뒤쪽 탭에서 열기, 연결이 끊겼을 때를 실제로 해 보고, 그림과 소리를 빠짐없이 펼쳐 봅니다. Node 20 이상이면 되고 설치할 것은 없습니다. `node tools/play.mjs 싸움`처럼 하나만 고를 수도 있고, 걸리면 그때의 화면이 사진으로 남습니다.

- `assets/`의 파일을 바꿨으면 `python3 tools/web/manifest.py`를 실행합니다. 받는 크기와 버전 표시가 갱신되어 방문자가 예전 파일을 보지 않습니다.
- `src/`에 파일을 더하거나 뺐으면 `python3 tools/web/preload.py`를 실행합니다.
- 목소리를 직접 녹음한 것으로 바꾸려면 16비트 wav를 준비해 아래처럼 실행합니다. 가면과 홀의 울림은 똑같이 입혀집니다. 이름은 `등장말`, `주문1`, `주문2`입니다.

```bash
uvx --with numpy python tools/web/step8_voice.py assets/sound 등장말 녹음.wav
```

고치는 순서와 놓치기 쉬운 점은 [CLAUDE.md](CLAUDE.md)에 정리해 두었습니다. `tools/`의 Blender 스크립트는 원본 파일이 있어야 돌고, 원본은 저장소에 없습니다.

</details>

## 출처와 이용 조건

- 캐릭터 원형: 3D 제작 도구로 만든 모델을 Blender에서 다시 다듬음
- 음악, 효과음, 목소리: 직접 쓴 스크립트로 합성(녹음이나 다른 사람의 곡을 쓰지 않음). 음악은 `tools/web/step5_music.py`, 목소리는 `tools/web/step8_voice.py`
- [Three.js](https://threejs.org/) r188, MIT License

보고 배우는 것은 자유지만 오픈소스는 아닙니다. 캐릭터와 소리, 코드를 가져다 쓰려면 먼저 허락을 받아 주세요. 자세한 내용은 [이용 조건](TERMS.md)에 있습니다.
