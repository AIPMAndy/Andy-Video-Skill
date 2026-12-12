const get = (id) => document.getElementById(id)
const slider = get('angle')
const play = get('play')
let running = false,
  frameId,
  last = 0
function display() {
  const v = Number(slider.value)
  const sine = Math.sin((v * Math.PI) / 180)
  const x = 126 + 99 * Math.cos((v * Math.PI) / 180)
  const y = 166 - 99 * sine
  const end = 260 + v
  const points = Array.from({ length: v + 1 }, (_, i) =>
    [260 + i, 166 - 99 * Math.sin((i * Math.PI) / 180)].join(','),
  )
  get('wave').setAttribute('points', points.join(' '))
  get('project').setAttribute('d', 'M' + x + ' ' + y + 'H' + end)
  get('height').setAttribute('d', 'M' + x + ' 166V' + y)
  get('ray').setAttribute('d', 'M126 166L' + x + ' ' + y)
  for (const [id, cx] of [
    ['point', x],
    ['trace', end],
  ]) {
    get(id).setAttribute('cx', cx)
    get(id).setAttribute('cy', y)
  }
  get('result').value = (Math.round(sine * 1000) / 1000).toFixed(3)
  get('angleValue').value = v + '°'
  document
    .querySelectorAll('[data-angle]')
    .forEach((b) => b.setAttribute('aria-pressed', String(+b.dataset.angle === v)))
  get('scene').textContent =
    'from manim import *\n\nclass Sine(Scene):\n    def construct(self):\n        theta = ' +
    v +
    ' * DEGREES\n        circle = Circle(radius=2, color=BLUE)\n        p = circle.point_at_angle(theta)\n        self.add(circle, Line(ORIGIN, p), Dot(p, color=ORANGE))\n        if abs(p[1]) > 1e-6:\n            self.add(Line([p[0], 0, 0], p, color=ORANGE))'
}
function label() {
  play.textContent = running ? ui.text('暂停', 'Pause') : ui.text('播放', 'Play')
  play.setAttribute('aria-pressed', String(running))
}
function pause() {
  cancelAnimationFrame(frameId)
  running = false
  label()
}
function frame(t) {
  if (!running) return
  if (t - last > 25) {
    slider.value = Number(slider.value) + 1
    display()
    last = t
    if (+slider.value === 360) {
      pause()
      return
    }
  }
  frameId = requestAnimationFrame(frame)
}
play.onclick = () => {
  if (running) return pause()
  if (+slider.value === 360) slider.value = 0
  running = true
  label()
  frameId = requestAnimationFrame(frame)
}
slider.oninput = () => {
  pause()
  display()
}
document.querySelectorAll('[data-angle]').forEach(
  (b) =>
    (b.onclick = () => {
      slider.value = b.dataset.angle
      slider.oninput()
    }),
)
document.addEventListener('localechange', label)
display()
label()
