import { CanvasTexture, SRGBColorSpace } from 'three'

// The screen artwork stays in the viewer. Both downloads leave the LCD blank.
export function makeClock() {
  const panel = document.createElement('canvas')
  panel.width = 1200
  panel.height = 680
  const ctx = panel.getContext('2d')
  const texture = new CanvasTexture(panel)
  texture.colorSpace = SRGBColorSpace
  texture.flipY = false
  texture.anisotropy = 4
  const wallpaper = document.createElement('canvas')
  wallpaper.width = panel.width
  wallpaper.height = panel.height
  const g = wallpaper.getContext('2d')
  const sky = g.createLinearGradient(0, 0, 240, 680)
  ;['#230735', '#6b0748', '#d50860', '#f83f77', '#ff8847'].forEach((color, i) => sky.addColorStop(i / 4, color))
  g.fillStyle = sky
  g.fillRect(0, 0, 1200, 680)

  for (let i = 0; i <= 160; i++) {
    const t = i / 160
    g.beginPath()
    g.moveTo(-20, 365 + 185 * t)
    g.bezierCurveTo(320, 630 + t * 80, 570, 540 - t * 45, 815, 340 + 110 * t)
    g.bezierCurveTo(1040, 160 + t * 245, 1130, 200 + t * 300, 1230, 273 + t * 310)
    g.strokeStyle = 'rgba(255,222,228,' + (0.32 * Math.exp(-13 * t) + .038) + ')'
    g.lineWidth = i === 0 ? 3 : 1.65
    g.stroke()
    g.beginPath()
    g.moveTo(-20, 475 + t * 235)
    g.bezierCurveTo(380, 115 + t * 165, 695, 900 - t * 630, 1210, 311 + t * 120)
    g.strokeStyle = 'rgba(255,206,251,' + (0.21 * Math.exp(-10 * t) + .023) + ')'
    g.stroke()
  }
  const timeFormat = new Intl.DateTimeFormat('en-GB', { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })
  const dayFormat = new Intl.DateTimeFormat('en-US', { weekday: 'long', month: 'long', day: 'numeric' })
  let closed = false
  function update(analog = closed) {
    closed = analog
    const now = new Date()
    if (closed) drawDial(ctx, now)
    else {
      ctx.drawImage(wallpaper, 0, 0)
      ctx.fillStyle = 'white'
      ctx.textAlign = 'center'
      ctx.font = '310 189px InterTight, sans-serif'
      ctx.letterSpacing = '-7px'
      ctx.fillText(timeFormat.format(now), 600, 359)
      ctx.letterSpacing = '0px'
      ctx.font = '470 35px InterTight, sans-serif'
      ctx.fillText(dayFormat.format(now), 600, 426)
    }
    texture.needsUpdate = true
  }
  update()
  return { texture, update }
}

const date = new Intl.DateTimeFormat('en-US', { weekday: 'short' })
function drawDial(ctx, now) {
  ctx.save()
  ctx.translate(600, 340)
  const face = ctx.createRadialGradient(0, -180, 0, 0, 0, 350)
  face.addColorStop(0, '#243041')
  face.addColorStop(.9, '#0f1522')
  face.addColorStop(1, '#050711')
  ctx.fillStyle = face
  ctx.fillRect(-600, -340, 1200, 680)
  ctx.fillStyle = ctx.strokeStyle = '#ecead6'
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.lineCap = 'round'
  ctx.font = '540 95px InterTight, sans-serif'
  function stroke(turn, start, end, thickness) {
    ctx.save()
    ctx.rotate(turn * Math.PI * 2)
    ctx.beginPath()
    ctx.moveTo(0, -start)
    ctx.lineTo(0, -end)
    ctx.lineWidth = thickness
    ctx.stroke()
    ctx.restore()
  }
  for (let i = 0; i < 12; i++) {
    if (i % 3) stroke(i/12, 222, 279, 22)
    else ctx.fillText(i || 12, 255*Math.sin(i*Math.PI/6), -255*Math.cos(i*Math.PI/6)+7)
  }
  ctx.font = '590 28px InterTight, sans-serif'
  ctx.fillText(date.format(now).toUpperCase() + ' ' + now.getDate(), 0, 98)
  stroke((now.getHours() + now.getMinutes()/60)/12, -18, 159, 21)
  stroke(now.getMinutes()/60, -26, 238, 12)
  ctx.beginPath()
  ctx.arc(0, 0, 20, 0, Math.PI*2)
  ctx.fill()
  ctx.restore()
}
