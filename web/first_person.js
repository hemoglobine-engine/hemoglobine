// Optional first-person input for web/frame. Bindings and gameplay live in Blood.
// The high byte of a frame holds a capture request and up to seven one-shot sounds.
const RELEASE = 5, PAUSE = 6, STICK = 7, TOUCH = 8
const samples = 48000, effects = []
let audio, scratch, walking, aiming, captured = false
function enableAudio() {
  if (!window.AudioContext) return
  // Browser policy or unavailable hardware can disable audio.
  try { audio ??= new AudioContext() } catch { return }
  if (audio.state === 'suspended') audio.resume()
}
function play(index) {
  if (!audio) return
  if (!effects[index]) {
    scratch ??= game.blood_alloc(samples * 4, 16) >>> 0
    const length = game.read_sound(index, scratch, samples)
    if (!length) return
    const buffer = audio.createBuffer(1, length, samples)
    buffer.copyToChannel(new Float32Array(game.memory.buffer, scratch, length), 0)
    effects[index] = buffer
  }
  const source = audio.createBufferSource()
  source.buffer = effects[index]
  source.connect(audio.destination)
  source.start()
}
frameInput = word => {
  const flags = word >>> 24
  if (!(flags & 128) && document.pointerLockElement === canvas) document.exitPointerLock()
  for (let i = 0; i < 7; ++i) if (flags & (1 << i)) play(i)
  return word & 0xffffff
}
const keys = {ArrowUp: 1, ArrowDown: 2, ArrowLeft: 3, ArrowRight: 4, Escape: 27, Enter: 13}
for (const kind of ['keydown', 'keyup']) addEventListener(kind, event => {
  if (kind === 'keydown' && (event.metaKey || event.ctrlKey || event.altKey)) return
  const letter = /^Key[A-Z]$/.test(event.code) ? event.code[3] : event.key
  const key = keys[event.key] ?? (letter.length === 1 ? letter.toLowerCase().charCodeAt(0) : 0)
  if (!key) return
  event.preventDefault()
  if (event.repeat) return
  if (kind === 'keydown') enableAudio()
  send(kind === 'keydown' ? KEY : RELEASE, key)
})
if (matchMedia('(pointer: coarse)').matches) send(TOUCH, 0)
canvas.addEventListener('pointerdown', e => {
  if (e.button !== 0) return
  canvas.focus({preventScroll: true})
  enableAudio()
  if (e.pointerType === 'mouse') {
    if (!document.pointerLockElement) canvas.requestPointerLock?.()?.catch(() => {})
    send(DOWN, 0)
    return
  }
  send(TOUCH, 0)
  canvas.setPointerCapture(e.pointerId)
  const point = {id:e.pointerId, x:e.clientX, y:e.clientY}
  if (e.clientX < innerWidth / 2 && !walking) {
    walking = point
    send(STICK, 0)
  } else if (!aiming) {
    aiming = point
    send(DOWN, 0)
  }
})
canvas.addEventListener('mousemove', e => {
  if (captured || document.pointerLockElement === canvas || (e.buttons & 1)) send(MOVE, e.movementX, e.movementY)
})
canvas.addEventListener('pointermove', e => {
  if (e.pointerId === walking?.id) send(STICK, (e.clientX - walking.x) / 50, (e.clientY - walking.y) / 50)
  if (e.pointerId === aiming?.id) {
    send(MOVE, (e.clientX - aiming.x) * 2, (e.clientY - aiming.y) * 2)
    aiming.x = e.clientX
    aiming.y = e.clientY
  }
})
for (const kind of ['pointerup', 'pointercancel']) addEventListener(kind, e => {
  if (e.pointerId === walking?.id) { walking = null; send(STICK, 0) }
  if (e.pointerType === 'mouse' || e.pointerId === aiming?.id) { aiming = null; send(UP, 0) }
})
function pause() {
  aiming = walking = null
  send(PAUSE, 0)
  previous = 0
}
document.addEventListener('pointerlockchange', () => {
  captured = document.pointerLockElement === canvas
  if (!captured) pause()
})
addEventListener('blur', pause)
document.addEventListener('visibilitychange', () => { if (document.hidden) pause() })
new IntersectionObserver(([entry]) => { if (entry.intersectionRatio < .5) pause() }, {threshold:.5}).observe(canvas)
