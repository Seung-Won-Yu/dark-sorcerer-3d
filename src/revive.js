// 멈춘 화면 되살리기. 휴대폰은 다른 앱에 다녀오거나 메모리가 모자라면 3D 화면을 거두어 간다.
// 그대로 두면 검은 화면이 남으므로, 있던 자리를 적어 두고 다시 열되 다음부터는 가벼운 판을 쓴다
const KEY = 'revive',
  FRESH = 10 * 60e3, // 이보다 오래된 자리로는 돌아가지 않는다
  AGAIN = 60e3; // 이 안에 또 멈추면 저절로 다시 열지 않는다
let saved = null;
try {
  saved = JSON.parse(sessionStorage.getItem(KEY));
} catch {
  // 저장을 막아 둔 브라우저에서는 처음부터 연다
}
/** 지난번에 멈춘 때의 기록. 없으면 null */
export const revived = () => saved;
/** 되살린 직후라면 조작 화면에서 서 있던 자리 */
export const lastPlace = () => (saved && Date.now() - saved.at < FRESH ? saved.place : null);

/** canvas가 멈추면 place()로 자리를 적고 다시 연다. say(true)는 스스로 여는 중, say(false)는 눌러서 열어야 할 때 */
export function guard(canvas, place, say) {
  canvas.addEventListener('webglcontextlost', (e) => {
    e.preventDefault();
    const soon = saved && Date.now() - saved.at < AGAIN;
    try {
      sessionStorage.setItem(KEY, JSON.stringify({ light: true, at: Date.now(), place: place() }));
    } catch {
      // 적지 못해도 다시 여는 데는 지장이 없다
    }
    if (!location.hash) history.replaceState(null, '', '#show'); // 등장 장면을 처음부터 다시 보여 주지 않는다
    say(!soon);
    if (soon) return;
    const open = () => {
      if (document.hidden) return;
      document.removeEventListener('visibilitychange', open);
      setTimeout(() => location.reload(), 400);
    };
    document.addEventListener('visibilitychange', open);
    open();
  });
}
