// 한국어와 영어. 화면의 글은 모두 한국어로 적고, 영어로 볼 때만 이 표에서 찾아 바꾼다.
// 처음 언어는 index.html이 정해 <html lang>에 적어 둔다: 주소의 ?lang=, 지난번에 고른 것, 브라우저 언어 순서
const EN = {
  // 머리줄과 첫 화면
  '암흑의 마법사 — Dark Sorcerer 3D': 'Dark Sorcerer 3D',
  '성 안에 선 암흑의 마법사 3D 화면. 끌면 둘러보고, 두 손가락이나 휠로 거리를 바꾼다':
    '3D view of the Dark Sorcerer standing in the castle. Drag to look around; pinch or scroll to change the distance',
  '암흑의 마법사': 'Dark Sorcerer',
  '화면 고르기': 'Choose a view',
  '전시 보기': 'Exhibit',
  조작하기: 'Play',
  '동작 보기': 'Moves',
  '모델링 보기': 'Model',
  '끌어서 둘러보기, 휠로 거리 조절': 'Drag to look around, scroll to zoom',
  '휠이나 화살표로 넘기기': 'Scroll or use the arrow keys',
  음악: 'Music',
  소리: 'Sound',
  켬: 'on',
  끔: 'off',
  들어가기: 'Enter',
  '음악과 함께 시작합니다': 'Starts with music',
  '성문을 여는 중': 'Opening the gates',
  '불러오는 중…': 'Loading…',
  '다시 불러오기': 'Reload',
  '화면이 멈춰 다시 여는 중입니다': 'The screen stopped. Reopening it',
  '화면이 또 멈췄습니다. 다른 앱을 닫고 다시 열어 주세요': 'The screen stopped again. Close other apps, then reload',
  // 전시
  전시: 'Exhibition',
  건너뛰기: 'Skip',
  '볼 부위': 'Part to view',
  '등장 다시 보기': 'Replay the entrance',
  다음: 'Next',
  '직접 움직이기': 'Take control',
  가면: 'Mask',
  '가슴 갑옷': 'Breastplate',
  망토: 'Cape',
  지팡이: 'Staff',
  마법진: 'Magic circle',
  '표정이 없다. 눈구멍 안쪽에서만 불이 탄다.': 'It has no expression. Fire burns only behind the eyes.',
  '두들겨 편 강철판을 겹쳤다. 긁힌 자국은 닦지 않는다.': 'Layers of hammered steel. The scratches are never polished out.',
  '걸음보다 한 박자 늦게 따라온다.': 'It follows one beat behind every step.',
  '끝에 박힌 불씨는 꺼지지 않는다.': 'The ember set in its tip never goes out.',
  '바닥을 한 번 찍으면 성 안의 불이 모두 초록으로 바뀐다.': 'One strike on the floor turns every fire in the castle green.',
  // 조작
  이동: 'Move',
  앞으로: 'Forward',
  왼쪽으로: 'Left',
  뒤로: 'Backward',
  오른쪽으로: 'Right',
  '이동 조작판. 손가락을 대고 갈 방향으로 끈다. 테두리 밖까지 밀면 뛴다':
    'Movement pad. Drag toward where you want to go; push past the rim to run',
  뛰기: 'Run',
  뒷걸음: 'Step back',
  떠오르기: 'Levitate',
  순간이동: 'Teleport',
  공격: 'Attack',
  베기: 'Slash',
  내려찍기: 'Slam',
  '불꽃 쏘기': 'Firebolt',
  '공격 맞기': 'Take a hit',
  마법: 'Magic',
  번개: 'Lightning',
  '번개 부르기': 'Call lightning',
  '기운 모으기': 'Gather power',
  '불 끄기': 'Snuff fires',
  '불 켜기': 'Light fires',
  몸짓: 'Gestures',
  '왕좌 앉기': 'Sit on the throne',
  '턱 괴기': 'Rest on fist',
  '망토 젖히기': 'Sweep cape',
  '자주 쓰는 동작': 'Frequent moves',
  '더 보기': 'More',
  닫기: 'Close',
  '석상과 싸우기': 'Fight the statues',
  '석상 깨우기': 'Wake a statue',
  '가장 빠른 기록입니다': 'A new best time',
  '두 석상 함께 깨우기': 'Wake both statues',
  '기운을 모으면 힘을 되찾습니다': 'Gather power to recover strength',
  '두 석상을 모두 무너뜨렸습니다': 'Both statues have fallen',
  '주인이 쓰러졌습니다': 'The master has fallen',
  '다시 싸우기': 'Fight again',
  '왼쪽 석상': 'Left statue',
  '오른쪽 석상': 'Right statue',
  // 동작 보기
  '동작 목록': 'List of moves',
  '동작 재생': 'Move playback',
  맞기: 'Hits',
  왕좌: 'Throne',
  '지팡이로 바닥을 찍고 왼손을 들어 올려 터뜨린다':
    'Strikes the floor with the staff, then lifts the left hand and lets it burst',
  '발끝을 늘어뜨린 채 공중에 멈춰 있다': 'Hangs in the air, toes pointing down',
  날기: 'Fly',
  '몸을 눕혀 미끄러지듯 난다': 'Leans flat and glides',
  '재처럼 흩어졌다가 다른 자리에서 모인다': 'Scatters like ash and gathers somewhere else',
  '지팡이를 하늘로 쳐든다': 'Raises the staff to the sky',
  '왼손에 불을 끌어모은다': 'Draws fire into the left hand',
  '지팡이 끝을 겨눠 쏜다': 'Aims the tip of the staff and fires',
  '왼손으로 자락을 잡아 뒤로 떨친다': 'Catches the hem with the left hand and throws it back',
  '주먹을 쥐면 성의 불이 차례로 꺼진다': 'Closes a fist and the castle fires go out one by one',
  '왕좌에 기대어 지루한 듯 내려다본다': 'Leans on the throne and looks down, bored',
  '서 있기': 'Idle',
  '숨 쉬고 고개를 돌린다': 'Breathes and turns the head',
  걷기: 'Walk',
  '한 걸음 0.69 m': '0.69 m per step',
  '초속 3.5 m': '3.5 m per second',
  '앞을 보며 물러난다': 'Retreats while facing forward',
  돌아서기: 'Turn around',
  '지팡이를 짚고 뒤로 돈다': 'Plants the staff and turns around',
  '지팡이를 두 번 휘두른다': 'Swings the staff twice',
  '바닥이 갈라지도록 찍는다': 'Strikes hard enough to crack the floor',
  '가슴에 맞기': 'Hit in the chest',
  '상체가 뒤로 젖혀진다': 'The upper body snaps back',
  '옆구리에 맞기': 'Hit in the side',
  '한쪽으로 휘청인다': 'Staggers to one side',
  '머리에 맞기': 'Hit in the head',
  '고개가 돌아간다': 'The head whips around',
  '무릎 꿇기': 'Forced to a knee',
  '버티다 한쪽 무릎을 꿇는다': 'Resists, then drops to one knee',
  '막아 내기': 'Block',
  '팔로 막고 털어 낸다': 'Blocks with the arm and shakes it off',
  앉기: 'Sit down',
  '망토를 걷고 앉는다': 'Gathers the cape and sits',
  '앉아 있기': 'Seated',
  '턱을 들고 내려다본다': 'Chin up, looking down',
  일어서기: 'Stand up',
  '지팡이를 짚고 일어선다': 'Leans on the staff and rises',
  멈춤: 'Pause',
  재생: 'Resume',
  '재생 위치': 'Playback position',
  속도: 'Speed',
  '¼배': '¼×',
  '½배': '½×',
  '1배': '1×',
  '보는 방향': 'Viewing side',
  앞: 'Front',
  옆: 'Side',
  뒤: 'Back',
  반복: 'Loop',
  궤적: 'Trails',
  '지팡이 끝': 'Staff tip',
  왼손: 'Left hand',
  '두 발': 'Feet',
  // 모델링 보기
  '모델링 살펴보기': 'Inspect the model',
  '보는 방식': 'Shading',
  완성: 'Final',
  형태만: 'Shape only',
  색만: 'Color only',
  '부품별 색': 'Color by part',
  철망: 'Wireframe',
  뼈대: 'Skeleton',
  '표면 굴곡': 'Surface normals',
  '거칠기·금속': 'Roughness',
  부품: 'Parts',
  '삼각형 수': 'triangles',
  '어깨 갑옷': 'Pauldrons',
  벨트: 'Belt',
  '장식판과 사슬': 'Plates and chains',
  '팔 사슬': 'Arm chains',
  '팔 보호대': 'Bracers',
  '정강이 보호대': 'Greaves',
  장화: 'Boots',
  장갑: 'Gauntlets',
  속옷: 'Tunic',
  '가죽 바지': 'Leather trousers',
  '가죽 치마': 'Leather skirt',
  옷자락: 'Hem',
  '두건과 망토': 'Hood and cape',
  '모델 조절': 'Model controls',
  삼각형: 'Triangles',
  점: 'Vertices',
  뼈: 'Bones',
  동작: 'Animations',
  벌리기: 'Explode',
  '빛 방향': 'Light',
  '천천히 돌리기': 'Turntable',
  '부품 모두 보기': 'Show all parts',
  // 사진
  사진: 'Photo',
  '사진 찍기': 'Photo mode',
  찍기: 'Shoot',
  돌아가기: 'Exit',
  '사진 비율': 'Photo shape',
  '화면 그대로': 'Full',
  정사각형: 'Square',
  세로: 'Portrait',
  '시간이 멈췄습니다. 끌어서 돌리고, 휠로 다가가고, 방향키로 옮깁니다':
    'Time has stopped. Drag to orbit, scroll to zoom, arrow keys to shift',
  '시간이 멈췄습니다. 끌어서 돌리고, 두 손가락으로 다가가거나 옮깁니다':
    'Time has stopped. Drag to orbit, use two fingers to zoom or shift',
  '사진을 저장했습니다': 'Photo saved',
  '사진을 저장하지 못했습니다': 'The photo could not be saved',
};
const KO = Object.fromEntries(Object.entries(EN).map(([k, v]) => [v, k])),
  root = document.documentElement,
  english = () => root.lang === 'en';

/** 표에 있는 글을 지금 언어로 */
export const t = (ko) => (english() ? (EN[ko] ?? ko) : ko);
/** 숫자나 이름이 끼어드는 글은 두 언어를 나란히 적는다 */
export const either = (ko, en) => (english() ? en : ko);
/** 몇 초인지 */
export const seconds = (n) => n.toFixed(1) + either('초', ' s');

/** 화면에 이미 나와 있는 글을 지금 언어로 바꾼다. translate="no"인 곳은 그대로 둔다 */
function repaint() {
  const from = english() ? EN : KO,
    swap = (s) => {
      const k = s.trim();
      if (!k) return s;
      const v = from[k] ?? (english() ? k.replace(/^([\d.]+)초$/, '$1 s') : k.replace(/^([\d.]+) s$/, '$1초'));
      return v === k ? s : s.replace(k, () => v);
    };
  document.title = swap(document.title);
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, (n) =>
    n.nodeType === 1 && (n.translate === false || n.matches('script, noscript'))
      ? NodeFilter.FILTER_REJECT
      : NodeFilter.FILTER_ACCEPT,
  );
  while (walk.nextNode()) {
    const n = walk.currentNode;
    if (n.nodeType === 3) {
      const v = swap(n.data);
      if (v !== n.data) n.data = v;
    } else for (const a of ['aria-label', 'aria-valuetext']) if (n.hasAttribute(a)) n.setAttribute(a, swap(n.getAttribute(a)));
  }
  const b = document.getElementById('lang');
  b.lang = either('en', 'ko');
  b.textContent = either('English', '한국어');
}
document.getElementById('lang').addEventListener('click', () => {
  root.lang = english() ? 'ko' : 'en';
  try {
    localStorage.setItem('lang', root.lang);
  } catch {
    // 저장을 막아 둔 브라우저에서는 이번 방문에만 쓴다
  }
  const url = new URL(location.href);
  if (url.searchParams.has('lang')) {
    url.searchParams.set('lang', root.lang); // 주소에 적힌 말이 먼저라 함께 바꿔야 새로고침해도 그대로다
    history.replaceState(history.state, '', url);
  }
  repaint();
});
if (english()) repaint();
