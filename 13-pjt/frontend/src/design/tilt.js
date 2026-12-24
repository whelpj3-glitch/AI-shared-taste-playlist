// v-tilt: 마우스를 따라 판이 살짝 기울어집니다. 터치 기기와 움직임을 줄인 기기에서는 쓰지 않습니다.
const usable = matchMedia('(hover: hover) and (prefers-reduced-motion: no-preference)')
function move(event) {
  if (!usable.matches) return
  const el = event.currentTarget, box = el.getBoundingClientRect()
  const x = (event.clientX - box.left) / box.width - .5, y = (event.clientY - box.top) / box.height - .5
  el.style.setProperty('--ry', `${(x * 7).toFixed(2)}deg`)
  el.style.setProperty('--rx', `${(y * -7).toFixed(2)}deg`)
}
function leave(event) {
  event.currentTarget.style.removeProperty('--rx')
  event.currentTarget.style.removeProperty('--ry')
}
export const vTilt = {
  mounted(el) {
    el.classList.add('tilt')
    el.addEventListener('pointermove', move)
    el.addEventListener('pointerleave', leave)
  },
}
