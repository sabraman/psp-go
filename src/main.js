import {
  AmbientLight, ACESFilmicToneMapping, DirectionalLight, Group, MathUtils,
  MeshStandardMaterial, PerspectiveCamera, Raycaster, Scene, WebGLRenderer
} from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { makeClock } from './display.js'
import { studio } from './studio.js'
import { contactLighting } from './contacts.js'

const $ = selector => document.querySelector(selector)
const canvas = $('#scene')
const status = $('#status')
const flavors = [...document.querySelectorAll('[data-finish]')]
const variants = { black: '', white: '-white', personal: '-personal' }
const reduced = matchMedia('(prefers-reduced-motion: reduce)')
const travel = .03702439
const initial = { yaw: -.315, pitch: -.34, roll: -.18, zoom: 1, x: 0, y: 0 }
const target = { ...initial, slide: 0 }
const pose = { ...target }
const views = {
  front: [0, 0], back: [Math.PI, 0], top: [0, Math.PI / 2 - .16],
  dpad: [0, -.12], plate: [Math.PI, .09],
  bottom: [0, -Math.PI / 2 + .14], left: [Math.PI / 2 - .08, 0], right: [-Math.PI / 2 + .08, 0]
}
const stage = new Group()
const scene = new Scene()
const camera = new PerspectiveCamera(27, 1, .013, 2)
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
const models = new Map()
const clock = makeClock()
const clockFace = new MeshStandardMaterial({
  color: 0, emissive: 0xffffff, emissiveMap: clock.texture, envMapIntensity: .52,
  roughness: .12, toneMapped: false
})
let renderer, lighting, current, slider, display, blank
let spinning = false, illuminated = true, request = 0, pending = 0, prev = 0
let width, height, offset, span, preset
let dial = false

function schedule() {
  if (!pending) pending = requestAnimationFrame(draw)
}

function draw(time) {
  pending = 0
  if (!current) return
  const dt = Math.min((time - prev) / 1000, .05)
  prev = time
  if (spinning) target.yaw += dt * .44
  let moving = spinning
  for (const prop in pose) {
    const delta = target[prop] - pose[prop]
    if (reduced.matches || Math.abs(delta) < .0001) pose[prop] = target[prop]
    else {
      pose[prop] += delta * (1 - Math.exp(-dt * (prop === 'slide' ? 15 : 17)))
      moving = true
    }
  }
  slider.position.y = -travel * pose.slide
  current.position.y = travel * pose.slide / 2
  if (dial !== (pose.slide > .96)) {
    dial = !dial
    clock.update(dial)
  }
  stage.rotation.set(pose.pitch, pose.yaw, pose.roll, 'ZXY')
  document.body.classList.toggle('closeup', pose.zoom > 1.7)
  camera.zoom = pose.zoom
  camera.setViewOffset(width, height, -pose.x * span, offset - pose.y * span, width, height)
  lighting.render()
  if (moving) schedule()
}

function resize() {
  width = canvas.clientWidth
  height = canvas.clientHeight
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2, 2900 / Math.max(width, height)))
  renderer.setSize(width, height, false)
  const flat = height <= 540 && width > height
  offset = flat ? 0 : width <= 780 ? 42 : 5
  const maxHeight = flat ? .83 : width <= 780 ? .615 : .695
  const maxWidth = flat ? .595 : width <= 780 ? .91 : .8
  const h = Math.max(.112 / maxHeight, .138 * height / (width * maxWidth))
  span = .128 * height / h
  camera.position.z = h / (2 * Math.tan(MathUtils.degToRad(camera.fov / 2)))
  if (preset) frameView(preset)
  schedule()
}

function frameView(name) {
  target.x = target.y = 0
  target.zoom = 1
  const landscape = height <= 540 && width > height
  if (name === 'top' || name === 'bottom') {
    target.zoom = Math.min(1.55, (landscape ? .72 : .85) * width / span)
  } else if (name === 'left' || name === 'right') {
    target.zoom = Math.min(1.05 * height / span, 1.65)
  } else if (name === 'dpad') {
    target.zoom = Math.min(2.15 * height / span, 2.85 * width / span)
    target.x = target.zoom * .284
    target.y = -target.zoom * .267
  } else if (name === 'plate') {
    target.zoom = Math.min(3.55, 2.92 * width / span)
    target.x = target.zoom * .21
    target.y = target.zoom * .288
  }
}

function closeMenus() {
  $('#angles').hidden = true
  $('#views').setAttribute('aria-expanded', 'false')
  $('#downloads').open = false
}

function toggleSlide(value = 1 - target.slide) {
  target.slide = value
  $('#slider span').textContent = value ? 'Open slider' : 'Close slider'
  $('#slider use').setAttribute('href', value ? '#closed' : '#slide')
  schedule()
}

function spin(on) {
  spinning = on
  if (on && target.zoom > 1.7) {
    preset = null
    frameView()
  }
  if (on && Math.abs(target.pitch) > 1.2) target.pitch = -.23
  $('#spin').setAttribute('aria-pressed', String(on))
  schedule()
}

function pointAt(name) {
  spin(false)
  const [yaw, pitch] = views[name] || [initial.yaw, initial.pitch]
  // Approach each preset from the nearer side of the current revolution.
  const delta = yaw - pose.yaw
  target.yaw = pose.yaw + Math.atan2(Math.sin(delta), Math.cos(delta))
  target.pitch = pitch
  target.roll = name ? 0 : initial.roll
  preset = name
  frameView(name)
  toggleSlide(['top', 'left', 'right'].includes(name) ? 1 : 0)
  const url = new URL(location.href)
  if (name) url.searchParams.set('view', name)
  else url.searchParams.delete('view')
  history.replaceState(null, '', url)
  closeMenus()
}

// Anchor a zoom at the cursor or the midpoint of a pinch. Pan values are
// fractions of the console width so they survive a viewport rotation.
function zoom(factor, x = width / 2, y = height / 2 - offset, dx = 0, dy = 0) {
  preset = null
  const next = MathUtils.clamp(target.zoom * factor, .65, 5)
  const k = next / target.zoom
  const limit = Math.max(0, next - 1) * .55
  target.x = MathUtils.clamp(target.x * k + ((x - width / 2) * (1-k) + dx) / span, -limit, limit)
  target.y = MathUtils.clamp(target.y * k + ((y - height / 2 + offset) * (1-k) + dy) / span, -limit, limit)
  target.zoom = next
  schedule()
}

function toggleDisplay() {
  illuminated = !illuminated
  display.material = illuminated ? clockFace : blank
  schedule()
}

function pick(x, y) {
  const ray = new Raycaster()
  ray.setFromCamera({ x: x / canvas.clientWidth * 2 - 1, y: 1 - y / canvas.clientHeight * 2 }, camera)
  return ray.intersectObject(current, true)[0]?.object
}

function interactions() {
  const touches = new Map()
  let tap, timer, pan
  function pinch() {
    const [a, b] = touches.values()
    return { x: (a.x+b.x)/2, y: (a.y+b.y)/2, span: Math.hypot(a.x-b.x, a.y-b.y) }
  }
  canvas.oncontextmenu = e => e.preventDefault()
  canvas.onpointerdown = e => {
    if (!current || e.button === 1) return
    pan = e.button === 2 || e.shiftKey
    spin(false)
    canvas.setPointerCapture(e.pointerId)
    touches.set(e.pointerId, { x: e.clientX, y: e.clientY })
    tap = touches.size === 1 && !pan ? { x: e.clientX, y: e.clientY } : null
  }
  canvas.onpointermove = e => {
    const last = touches.get(e.pointerId)
    if (!last) return
    const x = e.clientX, y = e.clientY
    const before = touches.size === 2 ? pinch() : null
    touches.set(e.pointerId, { x,y })
    if (tap && Math.hypot(x - tap.x, y - tap.y) > 5) tap = null
    if (touches.size > 1) {
      if (before?.span) {
        const after = pinch()
        zoom(after.span / before.span, before.x, before.y, after.x-before.x, after.y-before.y)
      }
    } else if (pan) {
      zoom(1, x, y, x-last.x, y-last.y)
    } else if (!tap) {
      preset = null
      const rate = 4.7 / Math.min(innerWidth, innerHeight) / Math.max(1, pose.zoom * .68)
      target.yaw += (x - last.x) * rate
      target.pitch = MathUtils.clamp(target.pitch + (y - last.y) * rate, -Math.PI/2, Math.PI/2)
      target.roll = 0
      schedule()
    }
  }
  canvas.onpointerup = e => {
    touches.delete(e.pointerId)
    if (!tap) return
    if (timer) {
      clearTimeout(timer)
      timer = null
      zoom((target.zoom > 1.3 ? 1 : 2.15) / target.zoom, e.clientX, e.clientY)
    } else {
      const hit = pick(e.clientX, e.clientY)
      timer = setTimeout(() => {
        if (hit === display) toggleDisplay()
        timer = null
      }, 245)
    }
    tap = null
  }
  canvas.onlostpointercapture = e => { touches.delete(e.pointerId); tap = null }
  canvas.onwheel = e => {
    e.preventDefault()
    zoom(Math.exp(-e.deltaY * (e.deltaMode ? .06 : e.ctrlKey ? .009 : .00125)), e.clientX, e.clientY)
  }
  canvas.onkeydown = e => {
    if (!current) return
    const actions = {
      ArrowLeft: () => target.yaw -= .22, ArrowRight: () => target.yaw += .22,
      ArrowUp: () => target.pitch = Math.max(-Math.PI/2, target.pitch - .2),
      ArrowDown: () => target.pitch = Math.min(Math.PI/2, target.pitch + .2),
      ' ': () => toggleSlide(), r: () => pointAt(), Enter: toggleDisplay,
      '+': () => zoom(1.15), '=': () => zoom(1.15), '-': () => zoom(.87)
    }
    if (!Object.hasOwn(actions, e.key)) return
    e.preventDefault()
    spin(false)
    actions[e.key]()
  }
  $('#slider').onclick = () => toggleSlide()
  $('#spin').onclick = () => spin(!spinning)
  $('#reset').onclick = () => pointAt()
  $('#views').onclick = () => {
    const showing = $('#angles').hidden
    $('#angles').hidden = !showing
    $('#views').setAttribute('aria-expanded', String(showing))
  }
  for (const button of document.querySelectorAll('[data-view]')) {
    button.onclick = () => pointAt(button.dataset.view)
  }
}

function choose(id) {
  const suffix = variants[id]
  const selected = flavors.find(b => b.dataset.finish === id)
  if (!$('#poster').hidden) {
    $('#poster').src = '/poster' + suffix + '.webp'
    $('#poster').alt = 'PSP Go · ' + selected.getAttribute('aria-label')
  }
  for (const b of flavors) b.setAttribute('aria-pressed', String(b === selected))
  $('#finish').textContent = selected.getAttribute('aria-label')
  $('#download-finish').textContent = selected.getAttribute('aria-label')
  const url = new URL(location.href)
  if (id === 'black') url.searchParams.delete('finish')
  else url.searchParams.set('finish', id)
  history.replaceState(null, '', url)
  for (const type of ['glb', 'blend']) {
    $('.menu a[href$=".' + type + '"]').href = '/models/psp-go' + suffix + '.' + type
  }
}

async function load(id) {
  const ticket = ++request
  status.hidden = false
  status.className = ''
  status.textContent = 'Loading 3D model…'
  choose(id)
  try {
    if (!models.has(id)) {
      const data = loader.loadAsync('/models/view' + variants[id] + '.glb').then(gltf => {
        lighting.apply(gltf.scene)
        return gltf.scene
      })
      models.set(id, data)
    }
    const model = await models.get(id)
    if (ticket !== request) return
    if (current) {
      display.material = blank
      stage.remove(current)
    }
    current = model
    slider = current.getObjectByName('Slider')
    display = current.getObjectByName('Display')
    blank = display.material
    if (illuminated) display.material = clockFace
    stage.add(model)
    if (!document.body.dataset.model) Object.assign(pose, target)
    for (const button of document.querySelectorAll('footer button')) button.disabled = false
    draw(performance.now())
    $('#poster').hidden = true
    status.hidden = true
    document.body.dataset.model = id
  } catch (error) {
    models.delete(id)
    if (ticket !== request) return
    console.error(error)
    if (current) choose(document.body.dataset.model)
    for (const b of flavors) b.disabled = false
    status.className = 'error'
    status.innerHTML = 'Could not load the 3D model.<button>Retry</button>'
    status.querySelector('button').onclick = () => load(id)
  }
}

for (const button of flavors) button.onclick = () => load(button.dataset.finish)
document.addEventListener('pointerdown', e => {
  if (!e.target.closest('#angles,#views')) {
    $('#angles').hidden = true
    $('#views').setAttribute('aria-expanded', 'false')
  }
  if (!e.target.closest('#downloads')) $('#downloads').open = false
})
document.addEventListener('keydown', e => { if (e.key === 'Escape') closeMenus() })
$('#about').onclick = () => $('dialog').showModal()
$('dialog').onclick = e => { if (e.target === $('dialog')) $('dialog').close() }
if (document.fullscreenEnabled) {
  $('#full').hidden = false
  $('#full').onclick = () => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()
  document.onfullscreenchange = () => {
    $('#full use').setAttribute('href', document.fullscreenElement ? '#shrink' : '#expand')
    $('#full').setAttribute('aria-label', document.fullscreenElement ? 'Exit full screen' : 'Full screen')
  }
}

function fallback() {
  status.hidden = false
  status.className = 'error'
  status.textContent = '3D requires WebGL 2. You can still download the model.'
  $('#poster').hidden = false
  canvas.hidden = true
  $('.controls').hidden = true
  for (const b of flavors) {
    b.disabled = false
    b.onclick = () => choose(b.dataset.finish)
  }
  choose(document.body.dataset.model || start)
}
const params = new URLSearchParams(location.search)
const start = Object.hasOwn(variants, params.get('finish')) ? params.get('finish') : 'black'
try {
  renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true })
  renderer.toneMapping = ACESFilmicToneMapping
  renderer.toneMappingExposure = 1
  scene.environment = studio(renderer)
  lighting = contactLighting(renderer, scene, camera)
  scene.environmentIntensity = 1.03
  scene.add(stage, new AmbientLight(0xfffaff, .28))
  const key = new DirectionalLight(0xffffff, 1.7)
  key.position.set(.5, .76, .64)
  const rim = new DirectionalLight(0xff76af, 1.5)
  rim.position.set(.5, -.1, -.4)
  scene.add(key, rim)
  new ResizeObserver(resize).observe(canvas)
  resize()
  interactions()
  canvas.addEventListener('webglcontextlost', () => {
    request++
    spinning = false
    current = null
    fallback()
  })
  if (Object.hasOwn(views, params.get('view'))) pointAt(params.get('view'))
  load(start)
  function tick() {
    clock.update()
    schedule()
    setTimeout(tick, 60050 - Date.now() % 60000)
  }
  document.fonts.ready.then(tick)
} catch (error) {
  console.error(error)
  fallback()
}
