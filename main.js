import * as THREE from 'three'
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js'
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js'
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js'
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'

const $ = id => document.getElementById(id), TAU = Math.PI * 2, V = (x, y, z) => new THREE.Vector3(x, y, z)
let seme = 11
const R = () => { seme = (seme + 0x6D2B79F5) | 0; let t = Math.imul(seme ^ seme >>> 15, 1 | seme); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 }
const cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), es = x => { x = cl(x); return x * x * (3 - 2 * x) }, mix = THREE.MathUtils.lerp
const calmo = matchMedia('(prefers-reduced-motion: reduce)').matches
const iOS = /iP(hone|ad|od)/.test(navigator.platform) || (/Mac/.test(navigator.platform) && navigator.maxTouchPoints > 1) // niente MSAA su iOS: più leggero per gli iPhone vecchi

const ren = new THREE.WebGLRenderer({ canvas: $('c'), powerPreference: 'high-performance' }) // se WebGL manca l'errore fa restare la cartolina statica
ren.toneMapping = THREE.ACESFilmicToneMapping; ren.toneMappingExposure = 1.12
ren.shadowMap.enabled = true; ren.shadowMap.type = THREE.PCFShadowMap; ren.shadowMap.autoUpdate = false
const sc = new THREE.Scene(), cam = new THREE.PerspectiveCamera(30, 1, .1, 60)
sc.fog = new THREE.Fog('#120a0c', 11, 21)

// ---------- texture disegnate ----------
function tela(w, h, f, colore = true) { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); if (colore) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.wrapS = t.wrapT = THREE.RepeatWrapping; return t }
const rumore = tela(256, 256, (g, w, h) => { const d = g.createImageData(w, h); for (let i = 0; i < d.data.length; i += 4) { const v = 110 + R() * 145; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255 } g.putImageData(d, 0, 0) }, false)
const legno = (a, b, assi) => tela(1024, 512, (g, w, h) => {
  g.fillStyle = a; g.fillRect(0, 0, w, h)
  for (let i = 0; i < 420; i++) { const y = R() * h, k = 3 + R() * 9, f = R() * 6; g.strokeStyle = b; g.globalAlpha = .05 + R() * .22; g.lineWidth = .6 + R() * 2.2; g.beginPath(); for (let x = 0; x <= w; x += 32) g.lineTo(x, y + Math.sin(x / w * TAU + f) * k); g.stroke() }
  g.globalAlpha = .85; g.fillStyle = '#050201'; for (let i = 0; i < assi; i++) g.fillRect(0, i * h / assi, w, 3); g.globalAlpha = 1 })
const morbido = tela(64, 64, (g) => { const q = g.createRadialGradient(32, 32, 0, 32, 32, 32); q.addColorStop(0, '#fff'); q.addColorStop(.35, 'rgba(255,255,255,.75)'); q.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = q; g.fillRect(0, 0, 64, 64) })
const alone = tela(256, 256, (g) => { const q = g.createRadialGradient(128, 128, 0, 128, 128, 128); q.addColorStop(0, 'rgba(255,255,255,1)'); q.addColorStop(.12, 'rgba(255,255,255,.42)'); q.addColorStop(.4, 'rgba(255,255,255,.1)'); q.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = q; g.fillRect(0, 0, 256, 256) })

// ---------- riflessi: stanza buia con finestre e camino ----------
{ const s = new THREE.Scene(); s.background = new THREE.Color('#0b0a12')
  const luce = (x, y, z, w, h, c, k) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: 2 })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m) }
  luce(-6, 5, 5, 3.5, 5, '#a9c4ff', 7); luce(7, 2, 4, 3, 3, '#ffb060', 7); luce(0, 8, -3, 8, 3, '#8ea6ff', 3); luce(3, 1, -8, 6, 2, '#ff9a4a', 4); luce(0, -1, 9, 9, 1.2, '#ffcf94', 3)
  const p = new THREE.PMREMGenerator(ren); sc.environment = p.fromScene(s, .02).texture; sc.environmentIntensity = .55 }

const luna = new THREE.DirectionalLight('#b4c8ff', 2.1); luna.position.set(-4.5, 6.5, 5); luna.castShadow = true
luna.shadow.mapSize.set(2048, 2048); Object.assign(luna.shadow.camera, { left: -2.6, right: 2.6, top: 2.6, bottom: -2.8, near: 2, far: 16 }); luna.shadow.bias = -.0006; luna.shadow.normalBias = .012; luna.shadow.radius = 3
const camino = new THREE.DirectionalLight('#ff9c50', .9); camino.position.set(6, 1.5, 4)
const cuore = new THREE.PointLight('#ffb45e', 0, 4, 1.7); cuore.position.set(0, .25, 1)
const cuore2 = new THREE.PointLight('#ffb45e', 0, 4, 1.7); cuore2.position.set(0, .3, -1)
sc.add(luna, camino, cuore, cuore2, new THREE.HemisphereLight('#6f86d8', '#2a1c20', .55))

const M = (color, roughness = .8, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness, ...extra })
const neveM = M('#e9f0ff', .72, { bumpMap: rumore, bumpScale: .6 })
const oro = M('#e8b04a', .24, { metalness: 1, envMapIntensity: 2 })

// Fonde tutte le mesh di un gruppo per materiale: poche draw call anche sui telefoni lenti
function fondi(gr) {
  gr.updateMatrixWorld(true); const inv = gr.matrixWorld.clone().invert(), per = new Map()
  gr.traverse(o => { if (!o.isMesh) return; let q = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry.clone(); for (const k of Object.keys(q.attributes)) if (!['position', 'normal', 'uv'].includes(k)) q.deleteAttribute(k); q.applyMatrix4(inv.clone().multiply(o.matrixWorld)); per.has(o.material) ? per.get(o.material).push(q) : per.set(o.material, [q]) })
  gr.clear(); for (const [m, l] of per) { const x = new THREE.Mesh(mergeGeometries(l), m); x.castShadow = !m.emissiveMap; x.receiveShadow = true; gr.add(x) } return gr }
const pezzo = (gr, geo, mat, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.rotation.set(rx, ry, rz); gr.add(m); return m }
const box = (w, h, d) => new THREE.BoxGeometry(w, h, d), tondo = (w, h, d, r) => new RoundedBoxGeometry(w, h, d, 3, r), cil = (a, b, h, n = 20) => new THREE.CylinderGeometry(a, b, h, n)

// ---------- terreno ----------
const RG = 1.6, RN = 1.56, SUOLO = -.75, RT = .78
const alt = (x, z) => { const r = Math.hypot(x, z), bordo = es((1.366 - r) / .25), via = es(Math.abs(r - RT) / .22 - .35); return SUOLO + bordo * via * (.035 + .03 * Math.sin(x * 5 + 1) * Math.cos(z * 4.3) + .016 * Math.sin(x * 11 + z * 9)) + .05 * es(1 - r / .5) }
{ const g = new THREE.RingGeometry(0.001, 1.366, 160, 56); g.rotateX(-Math.PI / 2); const p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, alt(p.getX(i), p.getZ(i))); g.computeVertexNormals(); const m = new THREE.Mesh(g, neveM); m.receiveShadow = true; sc.add(m)
  const pr = []; for (let i = 0; i <= 14; i++) { const y = mix(-1.14, SUOLO, i / 14); pr.push(new THREE.Vector2(Math.sqrt(RN * RN - y * y), y)) } sc.add(new THREE.Mesh(new THREE.LatheGeometry(pr, 120), M('#dfe8fb', .8))) }

// ---------- abeti ad aghi ----------
const agoGeo = new THREE.CylinderGeometry(0, 1, 1, 3, 1, true).translate(0, .5, 0), agoMat = M('#ffffff', .75, { envMapIntensity: .5 })
function abete({ H, L0, giri, rami, passo, ago, spess, neve }) {
  const mt = [], col = [], punte = [], q = new THREE.Quaternion(), su = V(0, 1, 0), c = new THREE.Color()
  const aghi = (a, b, f) => { const d = b.clone().sub(a), len = d.length(); d.normalize(); const lato = V(-d.z, 0, d.x).normalize(), alto = lato.clone().cross(d).normalize().multiplyScalar(-1); if (alto.y < 0) alto.negate()
    for (let s = 0; s < len; s += passo) for (let k = 0; k < 3; k++) { const an = (k / 3 + R() * .33) * TAU, dir = d.clone().multiplyScalar(.75 + R() * .3).addScaledVector(lato, Math.cos(an)).addScaledVector(alto, Math.sin(an) * .75).normalize(), l = ago * (.7 + R() * .5) * (1 - .3 * s / len)
      q.setFromUnitVectors(su, dir); mt.push(new THREE.Matrix4().compose(a.clone().addScaledVector(d, s), q, V(spess, l, spess)))
      const imb = Math.sin(an) > .25 && R() < neve; imb ? c.setRGB(.78, .85, .97) : c.setHSL(.385 - R() * .06, .55, (.05 + .085 * R()) * (.6 + .7 * f)); col.push(c.r, c.g, c.b) } }
  for (let i = 0; i < giri; i++) { const h = i / giri, y = H * (.1 + .88 * h), L = L0 * Math.pow(1 - h, .88) + .035, n = Math.max(4, Math.round(rami * (1 - .55 * h)))
    for (let j = 0; j < n; j++) { const a = (j + R() * .5) / n * TAU + i * 1.7, l = L * (.86 + R() * .24), pt = s => V(Math.cos(a) * s * l, y + l * (-.42 * s + .24 * s * s) + (h > .9 ? s * .03 : 0), Math.sin(a) * s * l); let p = pt(.06)
      for (let s = 1; s <= 4; s++) { const e = pt(s / 4); aghi(p, e, s / 4); if (l > .1 && s < 4) for (const v of [-1, 1]) { const t = l * (.5 - .1 * s), b = a + v * .75; aghi(e, e.clone().add(V(Math.cos(b) * t, -t * .16, Math.sin(b) * t)), .4 + s / 7) } p = e }
      punte.push({ p, h }) } }
  aghi(V(0, H * .93, 0), V(0, H * 1.02, 0), 1)
  return { mt, col, punte } }
function pianta(a, x, z, sc1, ry) { const m = new THREE.InstancedMesh(agoGeo, agoMat, a.mt.length); a.mt.forEach((t, i) => m.setMatrixAt(i, t)); m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(a.col), 3); m.position.set(x, alt(x, z) - .01, z); m.scale.setScalar(sc1); m.rotation.y = ry; m.castShadow = m.receiveShadow = true; m.frustumCulled = false; sc.add(m); return m }
const HA = 1.62, LA = .56, big = abete({ H: HA, L0: LA, giri: 25, rami: 9, passo: .017, ago: .05, spess: .0036, neve: .3 }), yA = alt(0, 0) - .01
pianta(big, 0, 0, 1, 0)
{ const t = pezzo(sc, cil(.012, .05, HA * .95, 10), M('#3a2416', .95), 0, yA + HA * .47, 0); t.castShadow = true; pezzo(sc, new THREE.ConeGeometry(LA * .5, HA * .8, 24), M('#04100b', 1), 0, yA + HA * .5, 0) }
{ const p = abete({ H: 1, L0: .34, giri: 12, rami: 7, passo: .035, ago: .075, spess: .007, neve: .5 }); for (const [g, r, s] of [[38, 1.2, .42], [-36, 1.22, .5], [83, 1.24, .46], [-88, 1.22, .55], [128, 1.2, .62], [170, 1.14, .7], [-168, 1.2, .55], [-118, 1.22, .5], [-47, 1.13, .3]]) pianta(p, Math.sin(g / 57.3) * r, Math.cos(g / 57.3) * r, s, R() * 6) }

// ---------- lucine e palline ----------
const TAV = [['#ffb347'], ['#ff3b30', '#ffb300', '#28d860', '#3d8bff', '#e05cff'], ['#a9d0ff', '#ffffff']]
const NL = 260, ledPos = [], led = new THREE.InstancedMesh(new THREE.SphereGeometry(.0105, 8, 6), new THREE.MeshBasicMaterial(), NL)
for (let i = 0; i < NL; i++) { const h = .97 * (1 - Math.sqrt(1 - i / NL)), a = h * TAU * 8.5, L = LA * Math.pow(1 - h, .88) + .05; const p = V(Math.cos(a) * L, yA + HA * (.1 + .88 * h) - L * .14, Math.sin(a) * L); ledPos.push({ p, h, f: R() * TAU }); led.setMatrixAt(i, new THREE.Matrix4().makeTranslation(p)); led.setColorAt(i, new THREE.Color(0)) }
led.frustumCulled = false; sc.add(led)
{ const scelte = []; for (const t of big.punte) if (t.h < .92 && scelte.every(o => o.p.distanceTo(t.p) > .15 - .06 * t.h)) scelte.push(t)
  const colori = ['#c00d22', '#e5a336', '#d5def2', '#a80a1c'], m = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 24, 16), new THREE.MeshPhysicalMaterial({ metalness: .85, roughness: .16, clearcoat: 1, clearcoatRoughness: .05, envMapIntensity: 2.6 }), scelte.length), q = new THREE.Quaternion()
  scelte.forEach((o, i) => { const r = .034 - .014 * o.h; m.setMatrixAt(i, new THREE.Matrix4().compose(V(o.p.x, yA + o.p.y - r * .9, o.p.z), q, V(r, r, r))); m.setColorAt(i, new THREE.Color(colori[i % 4])) }); m.castShadow = true; m.frustumCulled = false; sc.add(m) }
const stellaM = M('#ffc04d', .25, { metalness: .9, emissive: '#ff9d2e', emissiveIntensity: .1, envMapIntensity: 2 })
const stella = (() => { const s = new THREE.Shape(); for (let i = 0; i < 10; i++) { const a = i / 10 * TAU + Math.PI / 2, r = i % 2 ? .043 : .1; s[i ? 'lineTo' : 'moveTo'](Math.cos(a) * r, Math.sin(a) * r) } const g = new THREE.ExtrudeGeometry(s, { depth: .012, bevelEnabled: true, bevelThickness: .018, bevelSize: .012, bevelSegments: 3 }); g.center(); return pezzo(sc, g, stellaM, 0, yA + HA * 1.05, 0) })()
const spr = (c, s, p, o = 0) => { const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: alone, color: c, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: o, fog: false })); m.scale.setScalar(s); m.position.copy(p); sc.add(m); return m }
const alStella = spr('#ffc36a', 1.3, stella.position), testa = spr('#ffdf9e', .35, stella.position)

// ---------- case ----------
const finestra = tela(128, 160, (g, w, h) => { const q = g.createRadialGradient(64, 100, 8, 64, 85, 100); q.addColorStop(0, '#fff0bd'); q.addColorStop(.6, '#ffb84e'); q.addColorStop(1, '#c25f18'); g.fillStyle = q; g.fillRect(0, 0, w, h); g.fillStyle = '#000'; g.fillRect(59, 0, 10, h); g.fillRect(0, 72, w, 9); g.lineWidth = 16; g.strokeStyle = '#000'; g.strokeRect(0, 0, w, h) })
const legnoScuro = M('#3b2314', .85), porta = M('#7c1a17', .6), pietra = M('#7b7780', .95, { bumpMap: rumore, bumpScale: 1 }), ghiaccio = M('#cfe4ff', .1, { transparent: true, opacity: .75 })
const edifici = []
function casa(gradi, r, w, d, h, tinta, torre) {
  const g = new THREE.Group(), muro = M(tinta, .92, { bumpMap: rumore, bumpScale: .5 }), vetro = new THREE.MeshStandardMaterial({ color: '#1a1420', roughness: .15, emissive: '#ffffff', emissiveMap: finestra, emissiveIntensity: 0 }), tetto = h * .82
  pezzo(g, box(w, h + .06, d), muro, 0, h / 2 - .03, 0)
  const t = new THREE.Shape(); t.moveTo(-w / 2, 0); t.lineTo(w / 2, 0); t.lineTo(0, tetto); pezzo(g, new THREE.ExtrudeGeometry(t, { depth: d, bevelEnabled: false }), muro, 0, h, -d / 2)
  const in_ = Math.atan2(tetto, w / 2), fal = Math.hypot(tetto, w / 2) + .05
  for (const v of [-1, 1]) { const x = v * (w / 4 + .012), y = h + tetto / 2 - .014
    pezzo(g, box(fal, .012, d + .07), legnoScuro, x, y + .008, 0, 0, 0, -v * in_); pezzo(g, tondo(fal + .012, .036, d + .09, .017), neveM, x + v * Math.sin(in_) * .024, y + .008 + Math.cos(in_) * .024, 0, 0, 0, -v * in_)
    for (let k = 0; k < 9; k++) { const l = .015 + R() * .04; pezzo(g, new THREE.ConeGeometry(.0045, l, 5), ghiaccio, v * (w / 2 + .022), h - .036 - l / 2, (k / 8 - .5) * d, Math.PI) }
    for (const z of [-1, 1]) pezzo(g, box(.014, h, .014), legnoScuro, v * w / 2, h / 2, z * d / 2)
    for (const z of [-.25, .25]) { pezzo(g, new THREE.PlaneGeometry(.052, .066), vetro, v * (w / 2 + .002), h * .55, z * d, 0, v * Math.PI / 2); pezzo(g, tondo(.018, .012, .066, .005), neveM, v * (w / 2 + .006), h * .55 - .037, z * d) }
    pezzo(g, new THREE.PlaneGeometry(.05, .064), vetro, v * w * .29, h * .56, d / 2 + .003); pezzo(g, tondo(.064, .012, .018, .005), neveM, v * w * .29, h * .56 - .036, d / 2 + .006) }
  pezzo(g, new THREE.CapsuleGeometry(.02, d + .05, 6, 14), neveM, 0, h + tetto + .012, 0, Math.PI / 2)
  pezzo(g, box(w, .012, .012), legnoScuro, 0, h, d / 2); pezzo(g, new THREE.CircleGeometry(.024, 20), vetro, 0, h + tetto * .4, d / 2 + .003)
  pezzo(g, box(.056, .1, .01), porta, 0, .05, d / 2 + .003); pezzo(g, box(.074, .01, .02), legnoScuro, 0, .106, d / 2 + .006); pezzo(g, new THREE.TorusGeometry(.013, .004, 6, 16), M('#1f7a3a', .8), 0, .076, d / 2 + .011)
  if (torre) { pezzo(g, box(.13, .5, .13), muro, 0, .22, -d / 2 - .02); for (const [x, z, ry] of [[0, .067, 0], [.067, 0, Math.PI / 2], [-.067, 0, -Math.PI / 2]]) pezzo(g, new THREE.PlaneGeometry(.05, .075), vetro, x, .4, -d / 2 - .02 + z, 0, ry)
    pezzo(g, new THREE.ConeGeometry(.115, .24, 4), neveM, 0, .59, -d / 2 - .02, 0, Math.PI / 4); pezzo(g, box(.006, .07, .006), oro, 0, .735, -d / 2 - .02); pezzo(g, box(.035, .006, .006), oro, 0, .745, -d / 2 - .02) }
  else { pezzo(g, box(.042, .13, .042), pietra, w * .24, h + tetto * .72, -d * .2); pezzo(g, tondo(.054, .018, .054, .008), neveM, w * .24, h + tetto * .72 + .07, -d * .2) }
  const a = gradi / 57.3, x = Math.sin(a) * r, z = Math.cos(a) * r; g.position.set(x, SUOLO + .025, z); fondi(g); g.rotation.y = a + Math.PI + (Math.abs(gradi) < 110 ? -Math.sign(gradi) * -.75 : 0); sc.add(g)
  const tocco = new THREE.Mesh(new THREE.SphereGeometry(.24), new THREE.MeshBasicMaterial({ visible: false })); tocco.position.set(x, SUOLO + .2, z); sc.add(tocco)
  const e = { vetro, tocco, on: true, k: 0, quando: .4 + edifici.length * .55, al: spr('#ff9d45', .75, V(x * .9, SUOLO + .16, z * .9)), fumo: torre ? null : g.localToWorld(V(w * .24, h + tetto * .72 + .1, -d * .2)) }; g.updateMatrixWorld(); if (e.fumo) e.fumo = g.localToWorld(V(w * .24, h + tetto * .72 + .1, -d * .2)); edifici.push(e); tocco.userData.e = e }
casa(60, 1.11, .27, .24, .19, '#c9a27a'); casa(-62, 1.11, .28, .24, .2, '#b8646a'); casa(105, 1.1, .26, .24, .2, '#8fa7a0'); casa(-140, 1.06, .24, .32, .22, '#cfc3b0', true); casa(-104, 1.1, .26, .23, .18, '#c7b16f'); casa(149, 1.09, .28, .24, .21, '#a5735c')

// ---------- pupazzo, lampioni, regali ----------
const lampM = new THREE.MeshStandardMaterial({ color: '#332211', emissive: '#ffb14f', emissiveIntensity: 0 }), ferro = M('#15161c', .45, { metalness: .7 }), alLamp = []
{ const g = new THREE.Group(), nero = M('#111116', .5), rosso = M('#b3121f', .8), s = r => new THREE.SphereGeometry(r, 28, 20)
  pezzo(g, s(.075), neveM, 0, .06, 0); pezzo(g, s(.054), neveM, 0, .16, 0); pezzo(g, s(.04), neveM, 0, .238, 0); pezzo(g, new THREE.ConeGeometry(.008, .05, 10), M('#f07a1c', .7), 0, .236, .06, Math.PI / 2)
  for (const x of [-.014, .014]) pezzo(g, s(.0055), nero, x, .25, .037); for (const y of [.14, .165, .188]) pezzo(g, s(.006), nero, 0, y, .052 - Math.abs(y - .16) * .25)
  pezzo(g, new THREE.TorusGeometry(.036, .011, 10, 28), rosso, 0, .205, 0, Math.PI / 2); pezzo(g, tondo(.02, .07, .012, .005), rosso, .025, .17, .05, -.1, 0, .15); pezzo(g, cil(.044, .044, .006, 28), nero, 0, .27, 0); pezzo(g, cil(.029, .027, .05, 28), nero, 0, .297, 0); pezzo(g, cil(.0295, .0285, .012, 28), rosso, 0, .281, 0)
  for (const v of [-1, 1]) pezzo(g, cil(.003, .004, .1, 6), legnoScuro, v * .09, .185, 0, 0, 0, -v * 1.05)
  fondi(g); g.position.set(.33, alt(.33, 1.1), 1.1); g.rotation.y = .2; sc.add(g) }
for (const gr of [14, -22, 82, -83, 126, 180]) { const a = gr / 57.3, x = Math.sin(a) * .97, z = Math.cos(a) * .97, y = alt(x, z), g = new THREE.Group()
  pezzo(g, cil(.005, .008, .25, 10), ferro, 0, .125, 0); pezzo(g, cil(.017, .012, .035, 6), lampM, 0, .265, 0); pezzo(g, new THREE.ConeGeometry(.025, .02, 6), ferro, 0, .292, 0); pezzo(g, new THREE.SphereGeometry(.016, 12, 8), neveM, 0, .3, 0); fondi(g); g.position.set(x, y, z); sc.add(g); alLamp.push(spr('#ffa850', .5, V(x, y + .265, z))) }
{ const g = new THREE.Group(); [['#b3121f', '#f0c35a'], ['#1d5c3a', '#e9e2d0'], ['#e9e2d0', '#b3121f'], ['#24427e', '#f0c35a'], ['#b3121f', '#e9e2d0'], ['#d09a35', '#8d0f1a'], ['#24427e', '#e9e2d0'], ['#1d5c3a', '#f0c35a']].forEach(([c, n], i) => { const a = i / 8 * TAU + .3, s = .055 + R() * .03, k = new THREE.Group(), N = M(n, .4); pezzo(k, tondo(s, s, s, .004), M(c, .55), 0, s / 2, 0); pezzo(k, box(s * 1.02, s * 1.02, s * .18), N, 0, s / 2, 0); pezzo(k, box(s * .18, s * 1.02, s * 1.02), N, 0, s / 2, 0); for (const v of [-1, 1]) pezzo(k, new THREE.TorusGeometry(s * .16, s * .05, 6, 14), N, v * s * .15, s * 1.12, 0, 0, 0, v * .5); const x = Math.sin(a) * .48, z = Math.cos(a) * .48; k.position.set(x, alt(x, z) - .004, z); k.rotation.y = R() * 3; g.add(k) }); sc.add(fondi(g)) }

// ---------- trenino ----------
const YT = SUOLO + .008, treno = [], faro = new THREE.MeshStandardMaterial({ color: '#443311', emissive: '#ffd48a', emissiveIntensity: 0 })
{ const f = M('#8a8f9c', .3, { metalness: 1 }), g = new THREE.Group(); for (const r of [RT - .025, RT + .025]) pezzo(g, new THREE.TorusGeometry(r, .004, 6, 160), f, 0, YT + .008, 0, Math.PI / 2)
  for (let i = 0; i < 90; i++) { const a = i / 90 * TAU; pezzo(g, box(.085, .006, .02), legnoScuro, Math.cos(a) * RT, YT, Math.sin(a) * RT, 0, -a) } sc.add(fondi(g))
  const rosso = M('#a80f1c', .3), verde = M('#14532f', .35), nero = M('#17181f', .35, { metalness: .5 })
  const ruote = (g, xs) => { for (const x of xs) for (const v of [-1, 1]) { pezzo(g, cil(.017, .017, .008, 18), nero, x, .017, v * .027, Math.PI / 2); pezzo(g, cil(.007, .007, .01, 10), oro, x, .017, v * .027, Math.PI / 2) } }
  const loco = new THREE.Group(); pezzo(loco, tondo(.17, .016, .056, .005), nero, 0, .034, 0); pezzo(loco, cil(.026, .026, .1, 24), rosso, .025, .068, 0, 0, 0, Math.PI / 2); for (const x of [-.01, .03, .072]) pezzo(loco, cil(.0272, .0272, .006, 24), oro, x, .068, 0, 0, 0, Math.PI / 2)
  pezzo(loco, tondo(.05, .075, .06, .005), rosso, -.052, .078, 0); pezzo(loco, tondo(.066, .01, .072, .004), nero, -.052, .12, 0); pezzo(loco, cil(.014, .008, .04, 16), nero, .055, .108, 0); pezzo(loco, cil(.0145, .0145, .005, 16), oro, .055, .127, 0); pezzo(loco, new THREE.SphereGeometry(.012, 14, 10), oro, .018, .096, 0); pezzo(loco, cil(.01, .01, .008, 14), faro, .08, .074, 0, 0, 0, Math.PI / 2); for (const v of [-1, 1]) pezzo(loco, new THREE.PlaneGeometry(.026, .026), faro, -.052, .09, v * .0305, 0, v < 0 ? Math.PI : 0); ruote(loco, [-.055, -.012, .03, .066])
  treno.push(loco); [verde, rosso, verde].forEach((m, i) => { const c = new THREE.Group(); pezzo(c, tondo(.12, .012, .054, .004), nero, 0, .034, 0); pezzo(c, tondo(.115, .034, .056, .004), m, 0, .055, 0); pezzo(c, box(.117, .004, .058), oro, 0, .072, 0); for (let k = 0; k < 3; k++) { const s = .026 + R() * .012; pezzo(c, tondo(s, s, s, .003), [porta, M('#e2b54a', .5), M('#dfe6f5', .5)][(k + i) % 3], (k - 1) * .034, .078 + s / 3, 0, 0, R()) } pezzo(c, box(.04, .005, .008), nero, .075, .034, 0); ruote(c, [-.036, .036]); treno.push(c) })
  treno.forEach(c => { fondi(c); c.children.forEach(m => m.castShadow = false); sc.add(c) }) }
const alFaro = spr('#ffcf85', .28, V(0, 0, 0)); let angT = 1.35, velT = 0
function muoviTreno() { treno.forEach((c, i) => { const a = angT - (i ? .02 + i * .185 : 0); c.position.set(Math.sin(a) * RT, YT + .01, Math.cos(a) * RT); c.rotation.y = a }); alFaro.position.set(Math.sin(angT + .13) * RT, YT + .085, Math.cos(angT + .13) * RT) }

// ---------- base, targa, tavolo ----------
{ const w = legno('#4a2412', '#1c0a04', 0); w.repeat.set(3, 1); const m = new THREE.MeshPhysicalMaterial({ map: w, roughness: .38, clearcoat: 1, clearcoatRoughness: .12, envMapIntensity: 1.5 })
  const p = [[1.1, -1.1], [1.27, -1.11], [1.34, -1.14], [1.37, -1.19], [1.35, -1.245], [1.315, -1.27], [1.31, -1.28], [1.31, -1.29], [1.31, -1.76], [1.31, -1.77], [1.33, -1.79], [1.42, -1.83], [1.48, -1.88], [1.5, -1.93], [1.5, -2], [1.48, -2.02], [0, -2.02]].map(a => new THREE.Vector2(...a)).reverse()
  const b = new THREE.Mesh(new THREE.LatheGeometry(p, 128), m); b.castShadow = b.receiveShadow = true; sc.add(b)
  pezzo(sc, new THREE.TorusGeometry(1.15, .035, 16, 128), oro, 0, -1.1, 0, Math.PI / 2); pezzo(sc, new THREE.TorusGeometry(1.312, .011, 10, 128), oro, 0, -1.285, 0, Math.PI / 2); pezzo(sc, new THREE.TorusGeometry(1.315, .011, 10, 128), oro, 0, -1.765, 0, Math.PI / 2) }
const targaM = M('#ffffff', .34, { metalness: .85, envMapIntensity: 2.2 })
function targa() { const f = (fondo, testo, luce) => (g, w, h) => {
    g.fillStyle = fondo; g.fillRect(0, 0, w, h); if (luce) for (let i = 0; i < 900; i++) { g.fillStyle = R() < .5 ? 'rgba(255,240,190,.05)' : 'rgba(90,50,0,.06)'; g.fillRect(0, R() * h, w, 1 + R() * 2) }
    g.strokeStyle = g.fillStyle = testo; g.lineWidth = 7; g.beginPath(); g.roundRect(24, 24, w - 48, h - 48, 26); g.stroke(); g.lineWidth = 2; g.beginPath(); g.roundRect(38, 38, w - 76, h - 76, 18); g.stroke()
    g.textAlign = 'center'; g.font = '320px "Great Vibes"'; g.fillText(document.body.dataset.nome, w / 2, 312); g.font = '62px Georgia,serif'; g.letterSpacing = '14px'; g.fillText('NATALE 2026', w / 2 + 7, 422)
    for (const x of [82, w - 82]) { g.beginPath(); g.arc(x, h / 2, 13, 0, TAU); g.fill() } }
  cartoncino.map = biglietto(); targaM.map = tela(1760, 480, f('#d9a441', '#2a1503', 1)); targaM.bumpMap = tela(1760, 480, f('#fff', '#000', 0), false); targaM.bumpScale = 3; targaM.emissive.set('#ffffff'); targaM.emissiveMap = targaM.map; targaM.emissiveIntensity = .22; targaM.needsUpdate = true
  pezzo(palla, new THREE.CylinderGeometry(1.326, 1.326, .405, 64, 1, true, -.56, 1.12), targaM, 0, -1.525, 0) }
{ const w = legno('#3a2015', '#140805', 5); w.repeat.set(3, 3); const t = pezzo(sc, new THREE.CircleGeometry(20, 64), M('#b9a79c', .42, { map: w, envMapIntensity: .6 }), 0, -2.02, 0, -Math.PI / 2); t.receiveShadow = t.userData.fisso = true
  const o = pezzo(sc, new THREE.PlaneGeometry(5.4, 5.4), new THREE.MeshBasicMaterial({ map: morbido, color: '#000', transparent: true, opacity: .85, depthWrite: false }), 0, -2.012, 0, -Math.PI / 2); o.renderOrder = 1; o.userData.fisso = true }
// sfondo sfocato
const cielo = new THREE.Mesh(new THREE.SphereGeometry(30, 32, 24), new THREE.ShaderMaterial({ side: 1, depthWrite: false, vertexShader: 'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec3 p;void main(){vec3 c=mix(vec3(.0065,.0035,.0045),vec3(.006,.009,.026),smoothstep(-.1,.5,p.y));c+=vec3(.022,.008,.003)*exp(-5.*pow(length(p-normalize(vec3(.6,-.05,-.8))),2.));gl_FragColor=vec4(c,1.);}' })); cielo.userData.fisso = true; sc.add(cielo)
const puntiMat = (frag, u = {}) => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { px: { value: 1 }, t: { value: 0 }, ...u }, vertexShader: 'attribute vec4 dati;attribute vec3 tinta;varying vec3 c;varying float a;uniform float px,t;void main(){c=tinta;a=dati.y*(.75+.25*sin(t*dati.w+dati.z));vec4 m=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*m;gl_PointSize=dati.x*px/-m.z;}', fragmentShader: 'varying vec3 c;varying float a;void main(){float d=length(gl_PointCoord-.5)*2.;' + frag + '}' })
function punti(n, mat) { const g = new THREE.BufferGeometry(), a = (k, s) => { const b = new THREE.BufferAttribute(new Float32Array(n * s), s); b.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, b); return b.array }, o = { p: a('position', 3), d: a('dati', 4), c: a('tinta', 3), g }; o.m = new THREE.Points(g, mat); o.m.frustumCulled = false; sc.add(o.m); return o }
const bokeh = punti(95, puntiMat('float k=smoothstep(1.,.62,d)*(.8+.2*smoothstep(.2,.7,d));gl_FragColor=vec4(c*a*k,1.);'))
for (let i = 0, c = new THREE.Color(); i < 95; i++) { const a = R() * TAU, r = 9 + R() * 8; bokeh.p.set([Math.cos(a) * r, -1.4 + R() * R() * 7.5, Math.sin(a) * r], i * 3); bokeh.d.set([.3 + R() * .55, .06 + R() * .2, R() * 6, .4 + R()], i * 4); c.set(['#ff9a3c', '#ffb65c', '#ff5a3c', '#ffd08a', '#6f8cff', '#3fc98a'][Math.floor(R() * R() * 6)]); bokeh.c.set([c.r, c.g, c.b], i * 3) }

// ---------- vetro ----------
sc.add(...[1, 0].map(side => { const m = new THREE.Mesh(new THREE.SphereGeometry(RG, 96, 64, 0, TAU, 0, Math.acos(-1.12 / RG)), new THREE.ShaderMaterial({ side, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { f: { value: side ? .35 : 1 } },
  vertexShader: 'varying vec3 n,w;void main(){n=normalize(position);w=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader: `varying vec3 n,w;uniform float f;
  float fin(vec3 r,vec3 d,vec2 s,float b){vec3 u=normalize(cross(vec3(0,1,0),d)),v=cross(d,u);float k=dot(r,d);if(k<=0.)return 0.;vec2 q=vec2(dot(r,u),dot(r,v))/k;vec2 e=smoothstep(s+b,s-b,abs(q));float croce=smoothstep(.012,.03,abs(q.x))*smoothstep(.012,.03,abs(q.y+.05));return e.x*e.y*mix(1.,croce,.85);}
  void main(){vec3 v=normalize(cameraPosition-w),N=n;float c=abs(dot(N,v));float F=.03+.97*pow(1.-c,4.2);vec3 r=reflect(-v,N);
  vec3 o=vec3(.42,.55,.95)*F*.5+vec3(1.,.6,.3)*F*.35*smoothstep(-.2,.9,r.x);
  o+=vec3(.6,.75,1.)*fin(r,normalize(vec3(-.72,.62,.42)),vec2(.3,.42),.03)*(.2+F);
  o+=vec3(1.,.62,.3)*fin(r,normalize(vec3(.88,.12,.35)),vec2(.2,.26),.08)*(.13+F);
  gl_FragColor=vec4(o*f,1.);}` })); m.renderOrder = side ? 2 : 9; return m }))

// ---------- neve viva e scintille ----------
const NF = 2400, fi = punti(NF, puntiMat('float k=smoothstep(1.,.25,d);gl_FragColor=vec4(c*a*k,1.);')), vel = new Float32Array(NF * 3), fermo = new Float32Array(NF); fi.m.renderOrder = 5
let agit = .25
function rinasci(i, alto) { let x, y, z; do { x = (R() * 2 - 1) * 1.5; z = (R() * 2 - 1) * 1.5; y = alto ? .6 + R() * .9 : SUOLO + R() * 2.2 } while (x * x + y * y + z * z > 2.25); fi.p.set([x, y, z], i * 3); fermo[i] = 0 }
for (let i = 0; i < NF; i++) { rinasci(i); fi.d.set([.018 + R() * R() * .034, .75 + R() * .25, 0, 0], i * 4); fi.c.set([.62, .7, .86], i * 3) }
function faville(NS, limite, grav) { const sci = punti(NS, puntiMat('float k=exp(-d*d*5.)*step(d,1.);gl_FragColor=vec4(c*a*k*2.2,1.);')), sv = new Float32Array(NS * 3), sl = new Float32Array(NS); let si = 0; sci.m.renderOrder = 6
  const scintilla = (x, y, z, vx, vy, vz, vita, s, c) => { const i = si++ % NS; sci.p.set([x, y, z], i * 3); sv.set([vx, vy, vz], i * 3); sl[i] = vita; sci.d.set([s, 1, 0, 0], i * 4); sci.c.set([c.r, c.g, c.b], i * 3) }
  const scoppio = (p, n, forza, colori) => { for (let i = 0; i < n; i++) { const u = R() * 2 - 1, a = R() * TAU, q = Math.sqrt(1 - u * u), f = forza * (.45 + R() * .6); scintilla(p.x, p.y, p.z, Math.cos(a) * q * f, u * f, Math.sin(a) * q * f, .7 + R() * 1.1, (.035 + R() * .045) * (limite > 2 ? 2 : 1), new THREE.Color(colori[i % colori.length])) } }
  const avanza = dt => { for (let i = 0; i < NS; i++) { if (sl[i] <= 0) { sci.d[i * 4 + 1] = 0; continue } const a = i * 3, f = Math.exp(-dt * 1.5); sl[i] -= dt; for (let k = 0; k < 3; k++) { sv[a + k] *= f; sci.p[a + k] += sv[a + k] * dt } sv[a + 1] -= grav * dt; sci.d[i * 4 + 1] = Math.hypot(sci.p[a], sci.p[a + 1], sci.p[a + 2]) > limite ? 0 : cl(sl[i] * 1.4) } for (const k in sci.g.attributes) sci.g.attributes[k].needsUpdate = true }
  return { m: sci.m, scintilla, scoppio, avanza } }
const dentro = faville(700, 1.55, .42), { scintilla, scoppio } = dentro
const NFU = 40, fumo = punti(NFU, puntiMat('float k=pow(max(0.,1.-d),1.5);gl_FragColor=vec4(c*a*k,1.);')), fl = new Float32Array(NFU).fill(9); let fu = 0, tf = 0

bokeh.m.userData.fisso = true
const palla = new THREE.Group(); palla.add(...sc.children.filter(o => !o.userData.fisso && !o.isDirectionalLight && !o.isHemisphereLight)); sc.add(palla)

const fuori = faville(700, 9, 2.2)
// ---------- pacco regalo (sta fuori da "palla": la contiene rimpicciolita finché non si apre) ----------
let biglietto; const cartoncino = M('#ffffff', .75), LP = 2.2, HP = 2, PIANO = -2.02, regalo = new THREE.Group(), coperchio = new THREE.Group(), pareti = []
{ const carta = tela(512, 512, (g, w) => { g.fillStyle = '#a50d1e'; g.fillRect(0, 0, w, w); g.fillStyle = '#e9b955'
    const st = (x, y, r) => { g.beginPath(); for (let i = 0; i < 10; i++) { const a = i / 10 * TAU - Math.PI / 2, q = i % 2 ? r * .42 : r; g.lineTo(x + Math.cos(a) * q, y + Math.sin(a) * q) } g.fill() }
    for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { const x = 64 + i * 128, y = 64 + j * 128; (i + j) % 2 ? st(x, y, 24) : [[0, 0, 5], [16, 0, 3], [-16, 0, 3], [0, 16, 3], [0, -16, 3]].forEach(([a, b, r]) => { g.beginPath(); g.arc(x + a, y + b, r, 0, TAU); g.fill() }) } })
  const cartaM = new THREE.MeshPhysicalMaterial({ map: carta, roughness: .42, clearcoat: .6, clearcoatRoughness: .25, envMapIntensity: 1.3 }), interno = M('#e8c98c', .6), raso = M('#e9b44c', .3, { metalness: .2, envMapIntensity: 1.9, side: 2, emissive: '#6b4208', emissiveIntensity: .5 }), bordo = cartaM.clone(); bordo.map = carta.clone(); bordo.map.repeat.set(1, .178); bordo.map.offset.set(0, .036); bordo.map.needsUpdate = true
  for (let i = 0; i < 4; i++) { const giro = new THREE.Group(), c = new THREE.Group(); giro.rotation.y = i * Math.PI / 2; c.position.set(0, PIANO, LP / 2); giro.add(c)
    pezzo(c, box(LP, HP, .03), cartaM, 0, HP / 2, 0); pezzo(c, box(LP - .06, HP - .02, .01), interno, 0, HP / 2, -.02); pezzo(c, box(.36, HP, .012), raso, 0, HP / 2, .02)
    if (!i) { biglietto = () => tela(512, 320, (g, w, h) => { g.fillStyle = '#fbf3df'; g.fillRect(0, 0, w, h); g.strokeStyle = '#c0913a'; g.lineWidth = 6; g.strokeRect(18, 18, w - 36, h - 36); g.fillStyle = '#8d0f1a'; g.textAlign = 'center'; g.font = '170px "Great Vibes"'; g.fillText('Per te', w / 2 + 14, 208); g.fillStyle = '#5a3a12'; g.beginPath(); g.arc(50, 50, 13, 0, TAU); g.fill() })
      pezzo(c, box(.86, .54, .014), [interno, interno, interno, interno, cartoncino, interno], .6, HP * .6, .045, 0, 0, -.13) }
    c.traverse(o => { if (o.isMesh) o.castShadow = o.receiveShadow = true }); regalo.add(giro); pareti.push(c) }
  const lc = LP + .16; pezzo(coperchio, box(lc, .42, lc), [bordo, bordo, cartaM, cartaM, bordo, bordo], 0, 0, 0); pezzo(coperchio, box(.37, .43, lc + .02), raso); pezzo(coperchio, box(lc + .02, .43, .37), raso)
  const anello = (L, H, l, ry, su, y) => { const g = new THREE.PlaneGeometry(1, l, 48, 1), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const u = p.getX(i) + .5, s = Math.sin(Math.PI * u), k = p.getY(i) * (.35 + .65 * s); p.setXYZ(i, L * s, H * Math.sin(TAU * u) * (.4 + .6 * s), k) } g.computeVertexNormals(); const x = new THREE.Group(), m = pezzo(x, g, raso, 0, 0, 0, 0, 0, su); x.rotation.y = ry; x.position.y = y; coperchio.add(x); return m }
  for (let i = 0; i < 4; i++) anello(.92, .26, .36, i * Math.PI / 2 + Math.PI / 4, .3, .27); for (let i = 0; i < 4; i++) anello(.7, .22, .32, i * Math.PI / 2, .72, .31)
  pezzo(coperchio, tondo(.24, .2, .24, .09), raso, 0, .36, 0)
  coperchio.traverse(o => { if (o.isMesh) o.castShadow = o.receiveShadow = true }); regalo.add(coperchio); sc.add(regalo) }
const luceP = spr('#ffc766', 5, V(0, .2, 0)), CARTA = ['#ffd27a', '#fff1c8', '#ff4a4a', '#ffb02e'], DURA = 2.5
let ta = -1
const molla = x => x <= 0 ? 0 : 1 - Math.exp(-5 * x) * Math.cos(9 * x)
function apertura(dt) { // ta: secondi dal tocco sul pacco; a DURA parte lo spettacolo della palla
  if (ta > 5) return; const prima = ta; if (ta >= 0) ta += dt; const t = Math.max(0, ta), passa = q => prima < q && ta >= q
  if (passa(.5)) { fuori.scoppio(V(0, .5, 0), 330, 5, CARTA); navigator.vibrate?.(60) } if (passa(1.24)) fuori.scoppio(V(0, 0, 0), 200, 4, CARTA)
  if (passa(DURA)) { tau = 0; scuoti(1); musica(); document.body.classList.add('acceso'); setTimeout(() => $('invito').textContent = 'Girala, scuotila, tocca l’albero e le case', 1200); setTimeout(() => document.body.classList.add('fine'), 21000) }
  // attesa: ogni tanto il pacco sussulta; al tocco si comprime e poi scoppia
  const f = tot % 3.2, inv = ta < 0 && !calmo ? Math.exp(-f * 3) * Math.sin(f * 26) : 0, sch = ta >= 0 && t < .5 ? Math.sin(t / .5 * Math.PI) : 0
  regalo.rotation.z = inv * .035 + sch * Math.sin(t * 60) * .02; regalo.scale.set(1 + sch * .05, 1 - sch * .1, 1 + sch * .05); regalo.position.y = PIANO * sch * .1
  const v = Math.max(0, t - .48); coperchio.position.set(v * 1.1, PIANO + HP + .1 + 6.4 * v - .6 * v * v, -v * 1.3); coperchio.rotation.set(-v * 2.2, v * 1.6, -v * 1.5); coperchio.visible = v < 1.6
  const via = es((t - 2.1) / .8); pareti.forEach((c, i) => { const u = cl((t - .85 - i * .03) / .55), g = u * u; c.rotation.x = g * Math.PI / 2 - (u >= 1 ? Math.exp(-(t - 1.4 - i * .03) * 7) * Math.abs(Math.sin((t - 1.4 - i * .03) * 13)) * .12 : 0); c.scale.setScalar(Math.max(.001, 1 - via)); c.visible = via < 1 })
  const s = mix(.5, 1, molla((t - 1.24) / 1.1)); palla.scale.setScalar(s); alzo = PIANO * (1 - s) + .85 * es((t - .7) / .7) * (1 - es((t - 1.75) / .55))
  luceP.material.opacity = t > .4 ? .95 * es((t - .4) / .25) * (1 - es((t - 1.3) / 1.2)) : 0; ren.shadowMap.needsUpdate = true }
let alzo = 0

// ---------- suono ----------
let ctx, muto = false, vol, mp3 = fetch('musica.mp3').then(r => r.arrayBuffer()).catch(() => null)
let brano
function suona() { try { ctx = new (window.AudioContext || window.webkitAudioContext)(); ctx.resume(); vol = ctx.createGain(); vol.gain.value = muto ? 0 : .8; vol.connect(ctx.destination); brano = mp3.then(d => d && ctx.decodeAudioData(d)).catch(() => null) } catch { } }
async function musica() { const b = await brano; if (!b) return; const s = ctx.createBufferSource(); s.buffer = b; s.loop = true; s.connect(vol); s.start(); if (tau < 1) tau = 0 }
const nota = m => { if (!ctx || !vol) return; const t = ctx.currentTime; for (const [k, a] of [[1, .16], [3, .03], [5.4, .015]]) { const o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.value = 440 * 2 ** ((m - 69) / 12) * k; g.gain.setValueAtTime(a, t); g.gain.exponentialRampToValueAtTime(.0001, t + 1.6 / k ** .5); o.connect(g).connect(vol); o.start(t); o.stop(t + 1.7) } }
document.addEventListener('visibilitychange', () => ctx && (document.hidden ? ctx.suspend() : ctx.resume()))
$('audio').onclick = () => { muto = !muto; if (vol) vol.gain.value = muto ? 0 : .8; $('audio').classList.toggle('muto', muto); $('audio').setAttribute('aria-pressed', muto) }

// ---------- comandi ----------
let tau = -1, tot = 0, yaw = -.5, pitch = .17, vy = 0, zoom = 1, inerte = 0, tav = 0, girato = 0, dist = 12, pinza = 0
const dita = new Map(), rag = new THREE.Raycaster(), toccoA = new THREE.Mesh(new THREE.ConeGeometry(.5, 1.7, 12), new THREE.MeshBasicMaterial({ visible: false })), toccoV = new THREE.Mesh(new THREE.SphereGeometry(RG, 24, 16), toccoA.material); toccoA.position.y = yA + .85; palla.add(toccoA, toccoV)
const SCALA = [72, 74, 76, 79, 81, 84, 86, 88]
let urto = 0
function scuoti(f) { agit = Math.min(1.5, agit + f) }
function scossa(f) { // scossone vero: la palla sobbalza e la neve a terra si alza tutta
  if (urto < .25) navigator.vibrate?.(70)
  scuoti(f * 1.5); urto = Math.min(1, urto + f)
  for (let i = 0; i < NF; i++) if (fermo[i] > 0 && R() < f * 1.2) { fermo[i] = 0; vel[i * 3] = (R() - .5) * 2.4; vel[i * 3 + 1] = 1.2 + R() * 3.6; vel[i * 3 + 2] = (R() - .5) * 2.4 } }
function apri() { if (ta >= 0) return; ta = 0; vy = 0; suona(); document.body.classList.add('aperto'); [0, 4, 7, 12, 16, 19, 24].forEach((k, i) => setTimeout(() => nota(67 + k), 450 + i * 75)); addEventListener('devicemotion', moto) }
let ult = null; const moto = e => { if (tau < 0) return; const a = e.accelerationIncludingGravity; if (!a || a.x == null) return; if (ult) { const d = Math.hypot(a.x - ult.x, a.y - ult.y, a.z - ult.z); if (d > 5) scossa(Math.min(.5, d * .025)) } ult = { x: a.x, y: a.y, z: a.z } }
// il pulsante scuote sempre; su iPhone il primo tocco chiede anche il permesso per il sensore
$('scuoti').onclick = () => { scossa(1); nota(84); if (!ult) window.DeviceMotionEvent?.requestPermission?.().then(r => r == 'granted' && addEventListener('devicemotion', moto)).catch(() => { }) }
function tocca(x, y) { if (tau < 0) return apri(); rag.setFromCamera(new THREE.Vector2(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2), cam); const h = rag.intersectObjects([toccoA, toccoV, ...edifici.map(e => e.tocco)]); const casa = h.find(o => o.object.userData.e), alb = h.find(o => o.object == toccoA)
  if (casa && (!alb || casa.distance < alb.distance)) { const e = casa.object.userData.e; e.on = !e.on; e.quando = 0; nota(SCALA[edifici.indexOf(e)]) } else if (alb) { tav = (tav + 1) % 3; scoppio(stella.position, 90, .9, TAV[tav]);[0, 2, 4].forEach((k, i) => setTimeout(() => nota(SCALA[k] + 12), i * 90)) }
  else if (h.length) { scuoti(.35); const p = h[0].point.multiplyScalar(.6); p.y = Math.max(p.y, .35); scoppio(p, 80, .8, TAV[1]); nota(SCALA[Math.floor(R() * 8)] + 12) } }
const el = $('c')
el.addEventListener('pointerdown', e => { el.setPointerCapture(e.pointerId); dita.set(e.pointerId, { x: e.clientX, y: e.clientY, s: 0 }); vy = 0; pinza = 0 })
el.addEventListener('pointermove', e => { const d = dita.get(e.pointerId); if (!d) return; const dx = e.clientX - d.x, dy = e.clientY - d.y; d.x = e.clientX; d.y = e.clientY; d.s += Math.abs(dx) + Math.abs(dy); inerte = 0
  if (dita.size == 2) { const [a, b] = [...dita.values()], n = Math.hypot(a.x - b.x, a.y - b.y); if (pinza) zoom = cl(zoom * pinza / n, .45, 1.15); pinza = n; return }
  yaw -= dx * .0065; vy = -dx * .0065 * 60; pitch = cl(pitch + dy * .004, .0, .85); if (Math.abs(dx) > 14) scuoti(Math.abs(dx) * .0035) })
const su = e => { const d = dita.get(e.pointerId); dita.delete(e.pointerId); if (d && d.s < 10 && e.type == 'pointerup') tocca(e.clientX, e.clientY) }
el.addEventListener('pointerup', su); el.addEventListener('pointercancel', su)
el.addEventListener('wheel', e => { e.preventDefault(); inerte = 0; zoom = cl(zoom * (1 + e.deltaY * .001), .45, 1.15) }, { passive: false })
addEventListener('keydown', e => { if (e.target.tagName == 'BUTTON') return; if (e.key == 'Enter' || e.key == ' ') tau < 0 ? apri() : (scossa(1), nota(84)); if (e.key == 'ArrowLeft') vy = -1.5; if (e.key == 'ArrowRight') vy = 1.5; inerte = 0 })

// ---------- resa ----------
const rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: iOS ? 0 : 4 }), comp = new EffectComposer(ren, rt), bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), .42, .55, 1); comp.addPass(new RenderPass(sc, cam)); comp.addPass(bloom); comp.addPass(new OutputPass())
let pr = Math.min(devicePixelRatio || 1, 2)
function misura() { const w = innerWidth, h = innerHeight; cam.aspect = w / h; cam.updateProjectionMatrix(); ren.setPixelRatio(pr); ren.setSize(w, h, false); comp.setPixelRatio(pr); comp.setSize(w, h); const k = Math.tan(15 / 57.3); dist = Math.max(1.86 / (k * cam.aspect), 2.75 / k); sc.fog.near = dist + 1; sc.fog.far = dist + 11; for (const o of [bokeh, fi, dentro, fuori, fumo]) o.m.material.uniforms.px.value = h * pr / (2 * k) }
let daMisurare = false; addEventListener('resize', () => daMisurare = true) // ridimensionare svuota il canvas: si fa solo subito prima di disegnare, altrimenti lampeggia nero

const cTmp = new THREE.Color()
function passo(dt) {
  tot += dt; if (tau >= 0) tau += dt; inerte += dt
  const T1 = 1.2, T2 = 10.02, sale = tau < 0 ? 0 : cl((tau - T1) / (T2 - T1)), cima = tau < T2 ? 0 : es((tau - T2) / .5), lampo = tau > T2 ? Math.exp(-(tau - T2) * 1.6) : 0
  if (tau >= T2 && tau - dt < T2) { scoppio(stella.position, 260, 1.5, ['#ffc45e', '#fff0c4', '#ff9d3c']); scuoti(.4); document.body.classList.add('auguri') }
  // camera
  if (!dita.size) { yaw += vy * dt; vy *= Math.exp(-dt * 2.2); if (inerte > 5) { const giro = Math.round(yaw / TAU) * TAU, m = calmo ? 0 : .32 * Math.sin(tot * .28); yaw += (giro + m - yaw) * (1 - Math.exp(-dt * .7)); pitch += (.17 - pitch) * dt * .4; zoom += (1 - zoom) * dt * .4 } }
  const cine = calmo || tau < 0 ? 0 : es(tau / 2.6) * (1 - es((tau - 8.6) / 2.6)), d = dist * zoom * mix(1, .6, cine), ty = mix(-.2, mix(-.35, .45, sale), cine) * 1
  if (cine > 0 && !dita.size && inerte > .8) yaw += dt * .34 * cine
  cam.position.set(Math.sin(yaw) * Math.cos(pitch) * d, ty + Math.sin(pitch) * d, Math.cos(yaw) * Math.cos(pitch) * d); cam.lookAt(0, ty, 0)
  // luci
  const tv = TAV[tav]; for (let i = 0; i < NL; i++) { const l = ledPos[i], on = es((sale * 1.02 - l.h) * 40), pul = tav == 1 ? .35 + .65 * es(.5 + .8 * Math.sin(tot * 2.6 + i * 1.3)) : .72 + .28 * Math.sin(tot * 3 + l.f); cTmp.set(tv[i % tv.length]); led.setColorAt(i, cTmp.multiplyScalar(.05 + on * pul * (2.4 + 1 * cima + 1.5 * lampo))) } led.instanceColor.needsUpdate = true
  cTmp.set(tv[0]).lerp(new THREE.Color('#ffb45e'), .5); for (const c of [cuore, cuore2]) { c.color.copy(cTmp); c.intensity = (.5 * sale + .25 * cima + .7 * lampo) }
  const lh = sale * .97; if (sale > 0 && sale < 1) { const a = lh * TAU * 8.5, L = LA * Math.pow(1 - lh, .88) + .07; testa.position.set(Math.cos(a) * L, yA + HA * (.1 + .88 * lh) - L * .14, Math.sin(a) * L); testa.material.opacity = 1; for (let k = 0; k < 3; k++) scintilla(...testa.position, (R() - .5) * .2, (R() - .2) * .2, (R() - .5) * .2, .5 + R() * .7, .02 + R() * .03, cTmp.set('#ffc45e')) } else testa.material.opacity = 0
  const inv = tau < 0 ? .5 + .5 * Math.sin(tot * 2.4) : 0; stellaM.emissiveIntensity = .15 + inv * .7 + 1.5 * cima + 1.5 * lampo; alStella.material.opacity = .1 + .35 * inv + .38 * cima + .3 * lampo; alStella.scale.setScalar(1.1 + .7 * cima + 1.2 * lampo); stella.rotation.y = yaw + (calmo ? 0 : .55 * Math.sin(tot * .9))
  for (const e of edifici) { const t = tau > e.quando && e.on ? 1 : 0; e.k += (t - e.k) * (1 - Math.exp(-dt * 6)); e.vetro.emissiveIntensity = e.k * (2.1 + .12 * Math.sin(tot * 7 + e.quando * 9)); e.al.material.opacity = e.k * .3 }
  const lam = es((tau - .6) / 1.2); lampM.emissiveIntensity = lam * 4; alLamp.forEach(a => a.material.opacity = lam * .42); faro.emissiveIntensity = lam * 3; alFaro.material.opacity = lam * .7
  velT += ((tau > 1 ? .36 : 0) - velT) * dt * .8; angT += velT * dt; muoviTreno()
  // scossone
  urto *= Math.exp(-dt * 2.4); const mosso = urto > .01 && !calmo, w = mosso ? urto : 0
  apertura(dt); palla.position.set(Math.cos(yaw) * Math.sin(tot * 27) * .2 * w, alzo + Math.abs(Math.sin(tot * 19)) * .16 * w, -Math.sin(yaw) * Math.sin(tot * 27) * .2 * w); palla.rotation.set(0, 0, Math.sin(tot * 23) * .13 * w); if (mosso) ren.shadowMap.needsUpdate = true
  // neve: dopo una scossa si posa in pochi secondi, poi resta solo una nevicata rada (un fiocco su dieci)
  agit *= Math.exp(-dt * .95); for (let i = 0; i < NF; i++) { const a = i * 3, p = fi.p; let x = p[a], y = p[a + 1], z = p[a + 2]
    if (fermo[i] > 0) { if (agit > .3 && R() < dt * agit * 2.5) { fermo[i] = 0; vel[a + 1] = .6 + R() * 2 * agit } else if (i % 10 == 0 && (fermo[i] -= dt) <= 0) rinasci(i, 1); continue }
    const s = i * .37, k = Math.min(1, dt * 2.6), g = agit * 1.25, r = Math.hypot(x, z) + .1
    vel[a] += ((-z / r) * g - x * g * .55 + Math.sin(y * 3 + tot * .9 + s) * (.06 + g * .55) - vel[a]) * k; vel[a + 2] += ((x / r) * g - z * g * .55 + Math.cos(x * 3 + tot * .8 + s) * (.06 + g * .55) - vel[a + 2]) * k; vel[a + 1] += (-.3 - fi.d[i * 4] * 5 + g * Math.sin(x * 2.4 + z * 2 + tot * 1.7 + s) * .95 - vel[a + 1]) * k
    x += vel[a] * dt; y += vel[a + 1] * dt; z += vel[a + 2] * dt; const n = Math.hypot(x, y, z); if (n > 1.53) { x *= 1.53 / n; y *= 1.53 / n; z *= 1.53 / n }
    if (y < SUOLO + .06) { const q = alt(x, z) + .004; if (y < q) { y = q; vel[a] = vel[a + 1] = vel[a + 2] = 0; fermo[i] = 1 + R() * 4 } } p[a] = x; p[a + 1] = y; p[a + 2] = z }
  for (let i = 0; i < NF; i++) { const q = i * 4 + 1; fi.d[q] += ((fermo[i] > 0 ? .1 : .88) - fi.d[q]) * Math.min(1, dt * 5) } fi.g.attributes.position.needsUpdate = fi.g.attributes.dati.needsUpdate = true
  dentro.avanza(dt); fuori.avanza(dt)
  // fumo di camini e locomotiva
  tf += dt; if (tf > .16 && tau > 1) { tf = 0; const i = fu++ % NFU, c = edifici.filter(e => e.fumo && e.on), o = fu % 2 || !c.length ? V(Math.sin(angT + .07) * RT, YT + .15, Math.cos(angT + .07) * RT) : c[(fu >> 1) % c.length].fumo; fumo.p.set([o.x, o.y, o.z], i * 3); fl[i] = 0 }
  for (let i = 0; i < NFU; i++) { fl[i] += dt; const u = fl[i] / 3; fumo.p[i * 3 + 1] += dt * .085; fumo.p[i * 3] += dt * .02; fumo.d.set([.05 + u * .13, u < 1 ? .085 * (1 - u) * cl(u * 8) : 0, 0, 0], i * 4); fumo.c.set([.8, .85, 1], i * 3) } for (const k in fumo.g.attributes) fumo.g.attributes[k].needsUpdate = true
  bokeh.m.material.uniforms.t.value = tot; comp.render() }

document.fonts.load('290px "Great Vibes"', document.body.dataset.nome).catch(() => { }).then(() => {
  targa(); misura(); ren.shadowMap.needsUpdate = true; passo(.016); document.body.classList.add('pronto')
  window.prova = { passo, apri, tocca, misura, vista: (y, p, z) => { yaw = y; pitch = p; zoom = z; inerte = 0; vy = 0 }, info: ren.info, scossa, inVolo: () => fermo.reduce((n, f) => n + (f <= 0), 0) / NF, stato: () => ({ ta, tau, tav, agit, case: edifici.map(e => e.on), pr }) }
  if (navigator.webdriver) return
  let u = performance.now(), somma = 0, n = 0
  requestAnimationFrame(function giro(t) { requestAnimationFrame(giro); const d = t - u; u = t; if (daMisurare) { daMisurare = false; misura() } passo(cl(d / 1000, .001, .12))
    if (d < 200) { somma += d; if (++n == 45) { if (somma / n > 25 && pr > .8) { pr = Math.max(.8, pr * .82); daMisurare = true } somma = n = 0 } } }) })
