const get = (id) => document.getElementById(id)
const canvas = get('material')
const context = canvas.getContext('2d')
const { width: w, height: h } = canvas
const buffer = context.createImageData(w, h)
const keys = ['intensity', 'metalness', 'roughness']
const presets = [
  [7, 0.92, 0.12],
  [3, 0.46, 0.68],
  [9.7, 0.76, 0.24],
]
let phase = 0,
  playing = false,
  frameId,
  previous = 0
// A small surface study independent of the Three.js renderer. Sample a
// displaced sphere and shade its normal with curved studio strip lights.
function draw() {
  const [height, metal, rough] = keys.map((key) => +get(key).value)
  const pixel = buffer.data
  const a = height * 0.014
  const s = Math.sin(phase),
    c = Math.cos(phase)
  for (let y = 0; y < h; y++) {
    const v = (y - h / 2) / 212
    const bend = Math.sin(v * 6 + phase)
    for (let x = 0; x < w; x++) {
      const k = (y * w + x) * 4
      const u = (x - w / 2) / 212
      const r = u * u + v * v
      if (r > 1.57) {
        pixel[k + 3] = 0
        continue
      }
      const p = u * c - v * s,
        q = u * s + v * c
      const ripple =
        a * (Math.sin(5 * p + q * 2 + phase) + 0.8 * Math.cos(6 * q - p * 2 + phase) + 0.45 * bend)
      const depth = 1 - r + ripple
      if (depth <= 0) {
        pixel[k + 3] = 0
        continue
      }
      let nx = u - a * 2.7 * Math.cos(5 * u + v * 3 + phase) + a * Math.sin(v * 8 + phase)
      let ny = v + a * 2.3 * Math.sin(6 * v - u * 2 + phase) + a * 1.4 * Math.cos(6 * u + v * 4 - phase)
      const nz = Math.sqrt(depth),
        norm = 1 / Math.sqrt(nx * nx + ny * ny + nz * nz)
      nx *= norm
      ny *= norm
      const z = nz * norm
      const reflected = ny * z * 2 + 0.45 * nx + 0.19 * Math.sin(6 * nx + phase)
      const light = Math.sin(reflected * 5 + 2 * z) + 0.37 * Math.sin(8 * z - 4 * nx + s)
      const strip = 0.5 + 0.5 * Math.tanh((light - 0.06) * (10 - rough * 9))
      const diffuse = 145 - 78 * ny + 25 * nx
      const shine = Math.pow(Math.max(0, 1 - Math.abs(light - 0.42)), 2 + rough * 3)
      const rim = Math.pow(1 - z, 3)
      const intensity =
        (1 - metal) * diffuse +
        metal * (16 + strip * 165 + shine * 83 + 90 * rim + 38 * Math.sin(10 * nx + 3 * ny) * strip)
      const hue = 14 + 23 * Math.sin(3 * nx + 5 * z - phase)
      pixel[k] = intensity + hue * 0.32
      pixel[k + 1] = intensity + 4
      pixel[k + 2] = intensity + hue
      pixel[k + 3] = Math.min(255, depth * 10000)
    }
  }
  context.putImageData(buffer, 0, 0)
}
function update() {
  const values = keys.map((key) => {
    const v = +get(key).value
    get(key + 'Out').value = v.toFixed(2)
    return v
  })
  document
    .querySelectorAll('[data-preset]')
    .forEach((b, i) => b.setAttribute('aria-pressed', String(presets[i].every((x, j) => x === values[j]))))
  get('component').textContent =
    'import { LiquidCanvas } from "@andy-liquid/react"\n\nexport default function Intro() {\n  return <LiquidCanvas text="Hello" ' +
    keys.map((key, i) => key + '={' + values[i] + '}').join(' ') +
    ' />\n}'
  draw()
}
document.querySelectorAll('[data-preset]').forEach((button, i) => {
  button.onclick = () => {
    keys.forEach((k, j) => (get(k).value = presets[i][j]))
    update()
  }
})
keys.forEach((key) => (get(key).oninput = update))
function frame(time) {
  if (!playing) return
  if (time - previous > 60) {
    phase += 0.029
    draw()
    previous = time
  }
  frameId = requestAnimationFrame(frame)
}
function label() {
  get('play').querySelector('span').textContent = playing ? ui.text('暂停', 'Pause') : ui.text('播放', 'Play')
  get('play').setAttribute('aria-pressed', String(playing))
}
get('play').onclick = () => {
  playing = !playing
  label()
  if (playing) frameId = requestAnimationFrame(frame)
  else cancelAnimationFrame(frameId)
}
document.addEventListener('localechange', label)
document.querySelector('[data-preset]').click()
