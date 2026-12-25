import * as THREE from 'three'
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js'
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js'
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js'
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js'
import { gunzipSync } from 'three/addons/libs/fflate.module.js'

// Unità: metri. Elicottero: prua −x, y in alto, asse del rotore in x=z=0, pattini a y=0. Eliporto nell'origine, scritta nel cielo a z=ZS.
const $ = id => document.getElementById(id), TAU = Math.PI * 2, V = (x, y, z) => new THREE.Vector3(x, y, z), cls = document.body.classList
let seme = 27
const R = () => { seme = (seme + 0x6D2B79F5) | 0; let t = Math.imul(seme ^ seme >>> 15, 1 | seme); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 }
const cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), es = x => { x = cl(x); return x * x * (3 - 2 * x) }, mix = THREE.MathUtils.lerp
const calmo = matchMedia('(prefers-reduced-motion: reduce)').matches
const iOS = /iP(hone|ad|od)/.test(navigator.platform) || (/Mac/.test(navigator.platform) && navigator.maxTouchPoints > 1)

const ren = new THREE.WebGLRenderer({ canvas: $('c'), powerPreference: 'high-performance' })
ren.toneMapping = THREE.ACESFilmicToneMapping; ren.toneMappingExposure = 1.15
ren.shadowMap.enabled = true; ren.shadowMap.type = THREE.PCFShadowMap; ren.shadowMap.autoUpdate = false
const FOV = 36, K = Math.tan(FOV / 2 / 57.2958), sc = new THREE.Scene(), cam = new THREE.PerspectiveCamera(FOV, 1, .5, 2400)
sc.fog = new THREE.FogExp2('#101a30', .00135)

function tela(w, h, f, colore = true) { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); if (colore) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t }
const alone = tela(256, 256, g => { const q = g.createRadialGradient(128, 128, 0, 128, 128, 128); q.addColorStop(0, 'rgba(255,255,255,1)'); q.addColorStop(.12, 'rgba(255,255,255,.42)'); q.addColorStop(.4, 'rgba(255,255,255,.1)'); q.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = q; g.fillRect(0, 0, 256, 256) })

// ---------- luci e riflessi ----------
{ const s = new THREE.Scene(); s.background = new THREE.Color('#0b1120')
  const luce = (x, y, z, w, h, c, k) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: 2 })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m) }
  luce(-5, 6, 5, 5, 4, '#a9c4ff', 6); luce(0, 9, 0, 9, 9, '#5f7fd0', 1.1); luce(7, 1.5, 4, 3, 2, '#ffb060', 5); luce(3, .6, -8, 9, 1, '#ff9a4a', 2.5); luce(0, -5, 0, 14, 14, '#8ea8dd', .5)
  const p = new THREE.PMREMGenerator(ren); sc.environment = p.fromScene(s, .02).texture; sc.environmentIntensity = .8 }
const luna = new THREE.DirectionalLight('#c6d6ff', 2.7); luna.position.set(-38, 44, 34); luna.castShadow = true; luna.shadow.mapSize.set(2048, 2048); luna.shadow.bias = -.0015; luna.shadow.normalBias = .03; luna.shadow.radius = 3
Object.assign(luna.shadow.camera, { left: -34, right: 34, top: 34, bottom: -34, near: 1, far: 150 })
const caldo = new THREE.DirectionalLight('#ffcf9c', .55); caldo.position.set(-16, 7, 20)
const lampo = new THREE.DirectionalLight('#ffd9a0', 0); lampo.position.set(0, 60, -60)
const cielo = new THREE.HemisphereLight('#7088bd', '#39435c', .6); sc.add(luna, luna.target, caldo, lampo, cielo)
const M = (color, roughness = .8, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness, ...extra })
const spr = (gr, c, s, x, y, z, o = 1) => { const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: alone, color: c, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: o, fog: false })); m.scale.setScalar(s); m.position.set(x, y, z); gr.add(m); return m }

// ---------- cielo, monti, valle ----------
// trama di rumore ripetibile: rg = pendenza, b = altezza, a = grana fine
const RUM = 256, rumore = (() => { const h = new Float32Array(RUM * RUM), g = new Float32Array(RUM * RUM)
  for (let o = 4, k = 1; o <= 128; o *= 2, k *= .52) { const r = Float32Array.from({ length: o * o }, R); for (let y = 0; y < RUM; y++) for (let x = 0; x < RUM; x++) { const u = x * o / RUM, v = y * o / RUM, i = u | 0, j = v | 0, a = es(u - i), b = es(v - j), q = (p, s) => r[(s % o) * o + p % o]; const n = mix(mix(q(i, j), q(i + 1, j), a), mix(q(i, j + 1), q(i + 1, j + 1), a), b) - .5; h[y * RUM + x] += n * k; if (o > 16) g[y * RUM + x] += n * k * 5 } }
  const d = new Uint8Array(RUM * RUM * 4), H = (x, y) => h[((y + RUM) % RUM) * RUM + (x + RUM) % RUM], b = v => cl(v * 255, 0, 255); for (let y = 0; y < RUM; y++) for (let x = 0; x < RUM; x++) d.set([b(.5 + (H(x + 1, y) - H(x - 1, y)) * 2.2), b(.5 + (H(x, y + 1) - H(x, y - 1)) * 2.2), b(.5 + H(x, y) * .62), b(.5 + g[y * RUM + x])], (y * RUM + x) * 4)
  const t = new THREE.DataTexture(d, RUM, RUM); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t })()
// cielo: luna, Via Lattea e, a mezzanotte, un'aurora tricolore
const volta = { t: { value: 0 }, au: { value: 0 }, lar: { value: 1 }, rum: { value: rumore } }
sc.add(new THREE.Mesh(new THREE.SphereGeometry(2000, 48, 32), new THREE.ShaderMaterial({ side: 1, depthWrite: false, uniforms: volta, vertexShader: 'varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader: `varying vec3 p;uniform float t,au,lar;uniform sampler2D rum;
  void main(){vec3 d=normalize(p);float h=max(d.y,0.);vec3 c=mix(vec3(.03,.048,.1),vec3(.0025,.0045,.016),pow(smoothstep(0.,.6,h),.55));
  c+=vec3(.1,.048,.02)*exp(-h*14.)*(.3+.7*smoothstep(.3,-1.,d.z));
  vec3 ax=normalize(vec3(.62,.42,.5));float b=dot(d,ax);vec2 q=vec2(atan(d.z,d.x)*.6,d.y);float n=texture2D(rum,q*.9).b,m=texture2D(rum,q*2.7+.3).b;c+=(vec3(.02,.022,.036)+vec3(.012,.006,.002)*m)*exp(-b*b*18.)*smoothstep(.32,.85,n*.65+m*.5)*1.7;
  vec3 l=normalize(vec3(-.55,.62,-.56));float a=dot(d,l);c+=vec3(.34,.42,.62)*(exp((a-1.)*900.)*.35+exp((a-1.)*60.)*.09);float r=length(d-l)/.021;if(a>0.&&r<1.){float mari=texture2D(rum,(d.xy-l.xy)*9.+.2).b;c=mix(c,vec3(1.5,1.55,1.6)*(.62+.6*smoothstep(.3,.6,mari)),smoothstep(1.,.93,r));}
  if(au>0.&&d.z<.25){float x=d.x/max(.25,-d.z)/lar;float w=texture2D(rum,vec2(x*.13+t*.004,.31)).b-.5,w2=texture2D(rum,vec2(x*.32-t*.007,.72)).b-.5;float base=.17+w*.3+w2*.09,y=d.y-base;float raggi=.45+.9*texture2D(rum,vec2(x*1.6+w*2.+t*.011,.5+t*.003)).b*texture2D(rum,vec2(x*.7-t*.009,.1)).b*2.;
   float v=smoothstep(-.012,.03,y)*exp(-max(y,0.)*8.);vec3 k=mix(vec3(.05,.75,.28),vec3(.5,.56,.6),smoothstep(-.42,-.2,x));k=mix(k,vec3(.85,.09,.1),smoothstep(.2,.42,x));raggi*=raggi;c+=k*v*raggi*au*.34*smoothstep(1.7,.8,abs(x));}
  gl_FragColor=vec4(c,1.);}` })))
// rilievo: rumore a gradiente, creste a più ottave
const val = (() => { const N = 128, r = Float32Array.from({ length: N * N }, R); return (x, y) => { const i = Math.floor(x), j = Math.floor(y), a = es(x - i), b = es(y - j), q = (p, s) => r[(s & 127) * N + (p & 127)]; return mix(mix(q(i, j), q(i + 1, j), a), mix(q(i, j + 1), q(i + 1, j + 1), a), b) } })()
const morbida = (x, z) => val(x * .021 + 7, z * .021) + .45 * val(x * .055, z * .055 + 9) + .16 * val(x * .15 + 3, z * .15) - .8
const creste = (x, z) => { let s = 0, k = .55, f = .0042, w = 1; x += 70 * val(x * .006, z * .006 + 40); z += 70 * val(x * .006 + 50, z * .006); for (let o = 0; o < 5; o++) { let n = 1 - Math.abs(2 * val(x * f + o * 17, z * f + o * 31) - 1); n *= n * w; w = cl(n * 1.7); s += n * k; k *= .5; f *= 2.07 } return s }
const alt = (x, z) => { const r = Math.hypot(x, z), v = es((r - 45) / 90), m = es((r - 300) / 480); return -.03 - v * 16 + es((r - 16) / 60) * morbida(x, z) * (1.3 + 5 * v) + (m ? m * (15 + 215 * Math.pow(creste(x, z), 1.35)) : 0) + es((r - 45) / 260) * Math.max(0, z) * .05 }
const HX = 33, HZ = -36
{ const NA = 420, NR = 130, pos = [], idx = [], raggio = j => 1250 * Math.pow(j / NR, 2.05)
  for (let j = 0; j <= NR; j++) for (let i = 0; i <= NA; i++) { const a = i / NA * TAU, r = raggio(j), x = Math.cos(a) * r, z = Math.sin(a) * r; pos.push(x, alt(x, z), z) }
  for (let j = 0; j < NR; j++) for (let i = 0; i < NA; i++) { const a = j * (NA + 1) + i, b = a + NA + 1; idx.push(a, a + 1, b, a + 1, b + 1, b) }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals()
  // neve e roccia per pixel: pendenza dettagliata dalla trama, luccichio vicino, chiarore caldo di hangar e lampade
  const mt = M('#ffffff', .82, { envMapIntensity: .3 }); mt.onBeforeCompile = s => { s.uniforms.rum = { value: rumore }; s.uniforms.hg = { value: new THREE.Vector3(HX, alt(HX, HZ), HZ) }
    s.vertexShader = 'varying vec3 wp,wn;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nwp=position;wn=normal;')
    s.fragmentShader = 'varying vec3 wp,wn;uniform sampler2D rum;uniform vec3 hg;float roccia;\n' + s.fragmentShader.replace('#include <map_fragment>', `
      float dist=length(cameraPosition-wp),lont=smoothstep(170.,420.,length(wp.xz));vec4 r1=texture2D(rum,wp.xz*.0045),r2=texture2D(rum,wp.xz*.019),r3=texture2D(rum,wp.xz*.09),r4=texture2D(rum,wp.xz*.42),rv=texture2D(rum,vec2(wp.x+wp.z,wp.y*1.7)*.012);
      vec2 pend=(r1.rg-.5)*2.4*lont+(r2.rg-.5)*mix(.35,2.2,lont)+(r3.rg-.5)*mix(.5,1.2,lont)*smoothstep(700.,60.,dist)+(r4.rg-.5)*.5*smoothstep(60.,8.,dist);
      vec3 nw=normalize(normalize(wn)+vec3(-pend.x,0.,-pend.y));roccia=lont*smoothstep(.72,.52,nw.y+(r2.b-.5)*.35+(rv.b-.5)*.3);
      vec3 nevec=mix(vec3(.27,.295,.35),vec3(.36,.385,.44),r3.b)*mix(.86,1.1,r2.b),rocc=mix(vec3(.018,.022,.032),vec3(.07,.075,.09),rv.b*rv.a*1.6);diffuseColor.rgb=mix(nevec,rocc,roccia);`)
      .replace('#include <normal_fragment_maps>', 'normal=normalize((viewMatrix*vec4(nw,0.)).xyz);')
      .replace('#include <emissivemap_fragment>', `vec2 gr=wp.xz*17.;float br=fract(sin(dot(floor(gr),vec2(12.9898,78.233)))*43758.5453),fa=fract(br*91.7+dot(normalize(cameraPosition-wp),vec3(3.1,2.3,4.7))*3.);
      totalEmissiveRadiance+=vec3(.75,.85,1.)*step(.985,br)*smoothstep(.93,1.,fa)*smoothstep(.45,.1,length(fract(gr)-.5))*smoothstep(38.,6.,dist)*1.6;
      float dh=length((wp-hg).xz-vec2(-7.,10.));totalEmissiveRadiance+=diffuseColor.rgb*vec3(1.,.5,.17)*(2.6*exp(-dh*dh*.006));
      float dp=length(wp.xz)-13.3;totalEmissiveRadiance+=diffuseColor.rgb*vec3(.55,.72,.55)*.55*exp(-dp*dp*.5);`) }
  const m = new THREE.Mesh(g, mt); m.receiveShadow = true; sc.add(m) }
// abeti: rami a stella cadenti, ciascuno con la neve in punta; versione leggera in lontananza
{ const pino = (piani, punte, seg) => { const pos = [], col = [], verde = new THREE.Color('#0c2219'), scuro = new THREE.Color('#040d0a'), nev = new THREE.Color('#7d879c'), c = new THREE.Color(), v = (p, k) => { pos.push(p[0], p[1], p[2]); c.copy(k); col.push(c.r, c.g, c.b) }
    for (let i = 0; i < piani; i++) { const u = i / (piani - 1), y = .7 + 5.9 * Math.pow(u, .92), r = 1.95 * Math.pow(1 - u, .85) + .16, h = mix(1.5, .95, u), giro = i * 1.7, P = []
      for (let k = 0; k < punte * 2; k++) { const a = giro + k / punte * Math.PI, e = k % 2 ? .56 : .84 + .3 * R(); P.push([Math.cos(a) * r * e, y - (k % 2 ? .02 : .3 + .28 * R()) * (r * .55 + .15), Math.sin(a) * r * e, k % 2]) }
      const cima = [0, y + h, 0], K = .35 + .5 * u; for (let k = 0; k < P.length; k++) { const A = P[k], B = P[(k + 1) % P.length], m = q => [q[0] * .52, mix(q[1], y + h, .4), q[2] * .52], a = m(A), b = m(B), ca = verde.clone().lerp(nev, A[3] ? .06 : .5 + .3 * R()), cb = verde.clone().lerp(nev, B[3] ? .06 : .5 + .3 * R()), cm = verde.clone().lerp(nev, K * (.6 + .5 * R()))
        v(cima, cm); v(b, cm); v(a, cm); v(a, cm); v(b, cm); v(B, cb); v(a, cm); v(B, cb); v(A, ca); if (seg) { v([0, y + .25, 0], scuro); v(A, scuro); v(B, scuro) } } }
    for (let k = 0; k < 6; k++) { const a = k / 6 * TAU, b = (k + 1) / 6 * TAU, w = .17, s = new THREE.Color('#1a120c'), p = (q, y) => [Math.cos(q) * w, y, Math.sin(q) * w]; v(p(a, -.4), s); v(p(a, 1.2), s); v(p(b, -.4), s); v(p(b, -.4), s); v(p(a, 1.2), s); v(p(b, 1.2), s) }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.computeVertexNormals()
    // normali ammorbidite verso l'esterno: chioma piena invece di facce piatte
    const n = g.attributes.normal; for (let i = 0; i < n.count; i++) { const q = V(n.getX(i), n.getY(i), n.getZ(i)).multiplyScalar(.45).add(V(pos[i * 3], .45, pos[i * 3 + 2]).normalize().multiplyScalar(.75)).normalize(); n.setXYZ(i, q.x, q.y, q.z) } return g }
  const mt = M('#ffffff', .92, { vertexColors: true, envMapIntensity: .25, side: 2 }), q = new THREE.Quaternion(), pianta = (g, N, r0, r1, e, ombra) => { const m = new THREE.InstancedMesh(g, mt, N), c = new THREE.Color(); for (let i = 0; i < N; i++) { let a, r, x, z; do { a = R() * TAU; r = r0 + (r1 - r0) * Math.pow(R(), e); x = Math.cos(a) * r; z = Math.sin(a) * r } while (z > 0 && Math.abs(x) < 9 + z * .16 || (x > 12 && x < 52 && z > -56 && z < -14) || val(x * .03 + 60, z * .03) < .36); const s = .75 + R() * R() * 1.5; m.setMatrixAt(i, new THREE.Matrix4().compose(V(x, alt(x, z) - .25, z), q.setFromEuler(new THREE.Euler((R() - .5) * .07, R() * 6, (R() - .5) * .07)), V(s * (.85 + R() * .3), s * (.95 + R() * .5), s))); m.setColorAt(i, c.setScalar(.75 + R() * .5)) } m.frustumCulled = false; m.castShadow = ombra; m.receiveShadow = ombra; sc.add(m) }
  pianta(pino(11, 9, 1), 120, 23, 75, 1, true); pianta(pino(6, 6, 0), 1100, 75, 330, 1.25, false) }
// piazzola
{ const t = tela(1024, 1024, (g, w) => { const c = w / 2; g.fillStyle = '#3d434e'; g.beginPath(); g.arc(c, c, 505, 0, TAU); g.fill()
    for (let i = 0; i < 2600; i++) { g.fillStyle = R() < .5 ? 'rgba(255,255,255,.035)' : 'rgba(0,0,0,.05)'; const s = 3 + R() * 22; g.fillRect(R() * w, R() * w, s, s * .6) }
    g.strokeStyle = '#f2f5ff'; g.lineWidth = 16; g.beginPath(); g.arc(c, c, 440, 0, TAU); g.stroke(); g.strokeStyle = '#f0b92e'; g.lineWidth = 12; g.beginPath(); g.arc(c, c, 330, 0, TAU); g.stroke()
    g.fillStyle = '#f2f5ff'; g.fillRect(c - 150, c - 190, 56, 380); g.fillRect(c + 94, c - 190, 56, 380); g.fillRect(c - 100, c - 28, 200, 56)
    for (let i = 0; i < 520; i++) { const a = R() * TAU, r = 505 - Math.pow(R(), 2.4) * 190, s = 10 + R() * 46, q = g.createRadialGradient(c + Math.cos(a) * r, c + Math.sin(a) * r, 0, c + Math.cos(a) * r, c + Math.sin(a) * r, s); q.addColorStop(0, 'rgba(214,226,250,.5)'); q.addColorStop(1, 'rgba(214,226,250,0)'); g.fillStyle = q; g.fillRect(0, 0, w, w) } })
  const m = new THREE.Mesh(new THREE.CircleGeometry(13, 64), M('#ffffff', .55, { map: t, transparent: true, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 })); m.rotation.set(-Math.PI / 2, 0, -.3); m.receiveShadow = true; m.position.y = .0; sc.add(m)
  for (let i = 0; i < 16; i++) { const a = i / 16 * TAU, x = Math.cos(a) * 13.3, z = Math.sin(a) * 13.3; spr(sc, i % 2 ? '#48ff9c' : '#fff0c8', 1.5, x, .22, z, .9); const p = new THREE.Mesh(new THREE.SphereGeometry(.1, 8, 6), new THREE.MeshBasicMaterial({ color: i % 2 ? '#8dffc4' : '#fff6da' })); p.position.set(x, .15, z); sc.add(p) } }
// hangar illuminato
{ const g = new THREE.Group(), muro = M('#59657a', .7, { metalness: .3, side: 2 }), s = new THREE.Shape(); s.moveTo(-11, 0); s.lineTo(-11, 5); s.absellipse(0, 5, 11, 4.5, Math.PI, 0, true); s.lineTo(11, 0); s.lineTo(8.5, 0); s.lineTo(8.5, 6); s.lineTo(-8.5, 6); s.lineTo(-8.5, 0)
  g.add(new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: .4, bevelEnabled: false, curveSegments: 20 }), muro)); const volta = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 20, 28, 1, true, -Math.PI / 2, Math.PI), M('#7f8cab', .8, { side: 2 })); volta.rotation.x = -Math.PI / 2; volta.scale.set(11.15, 1, 4.65); volta.position.set(0, 5, -9.8); g.add(volta)
  for (const v of [-1, 1]) { const p = new THREE.Mesh(new THREE.BoxGeometry(.3, 5, 20), muro); p.position.set(v * 11, 2.5, -9.8); g.add(p) }
  const dentro = new THREE.Mesh(new THREE.PlaneGeometry(17, 6), new THREE.MeshBasicMaterial({ map: tela(512, 180, (c, w, h) => { const q = c.createLinearGradient(0, 0, 0, h); q.addColorStop(0, '#ffe2a8'); q.addColorStop(.6, '#d98a3a'); q.addColorStop(1, '#8a4a1c'); c.fillStyle = q; c.fillRect(0, 0, w, h); c.fillStyle = 'rgba(40,18,6,.55)'; for (let i = 0; i <= 8; i++) c.fillRect(i * w / 8 - 2, 0, 4, h); c.fillRect(0, h * .3, w, 3); c.fillStyle = '#fffbe8'; for (let i = 0; i < 4; i++) c.fillRect(40 + i * 125, 14, 60, 8) }) })); dentro.position.set(0, 3, -.6); g.add(dentro)
  g.position.set(HX, alt(HX, HZ) + .1, HZ); g.rotation.y = -.62; sc.add(g); spr(g, '#ffa858', 26, 0, 3.5, 3, .42) }

// ---------- particelle ----------
const PX = [] // materiali con la dimensione dei punti legata allo schermo
const puntiMat = (frag, max = 400) => { const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { px: { value: 1 }, t: { value: 0 } }, vertexShader: `attribute vec4 dati;attribute vec3 tinta;varying vec3 c;varying float a;uniform float px,t;void main(){c=tinta;a=dati.y*(.7+.3*sin(t*dati.w+dati.z));vec4 m=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*m;float s=dati.x*px/-m.z;a*=min(1.,s/1.6);gl_PointSize=clamp(s,1.6,${max}.);}`, fragmentShader: 'varying vec3 c;varying float a;void main(){float d=length(gl_PointCoord-.5)*2.;' + frag + '}' }); PX.push(m); return m }
function punti(n, mat) { const g = new THREE.BufferGeometry(), a = (k, s) => { const b = new THREE.BufferAttribute(new Float32Array(n * s), s); b.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, b); return b.array }, o = { p: a('position', 3), d: a('dati', 4), c: a('tinta', 3), g }; o.m = new THREE.Points(g, mat); o.m.frustumCulled = false; sc.add(o.m); return o }
const tocca3 = (o, i, p, d, c) => { o.p.set(p, i * 3); o.d.set(d, i * 4); o.c.set([c.r, c.g, c.b], i * 3) }, cT = new THREE.Color()
const TONDO = 'float k=exp(-d*d*5.)*step(d,1.);gl_FragColor=vec4(c*a*k*2.2,1.);', NEBBIA = 'float k=pow(max(0.,1.-d),1.6);gl_FragColor=vec4(c*a*k,1.);'
const stelle = punti(1500, puntiMat(TONDO)); for (let i = 0; i < 1500; i++) { const a = R() * TAU, y = .02 + .96 * R(), q = Math.sqrt(1 - y * y), m = Math.pow(R(), 5); cT.set(['#bcd0ff', '#ffffff', '#ffe2bd'][i % 3]); tocca3(stelle, i, [Math.cos(a) * q * 1900, y * 1900, Math.sin(a) * q * 1900], [5 + 9 * m, .3 + .7 * R(), R() * 6, calmo ? 0 : .6 + R() * 2.4], cT) }
const paese = punti(900, puntiMat(TONDO)); for (let i = 0; i < 900; i++) { const g = [[-120, -215, 60], [60, -300, 80], [190, -190, 45], [-260, -120, 40], [10, -190, 30]][i % 5], a = R() * TAU, r = g[2] * Math.sqrt(-Math.log(1 - R() * .96)), x = g[0] + Math.cos(a) * r, z = g[1] + Math.sin(a) * r * .6; cT.set(['#ffb35c', '#ffc988', '#ff9a45', '#fff0d2', '#bfe0ff'][Math.floor(R() * 5)]); tocca3(paese, i, [x, alt(x, z) + 2 + R() * 3, z], [1.7 + R() * 1.6, .4 + R() * .5, R() * 6, .3 + R() * 1.4], cT) }
// nevicata: i fiocchi si ripetono in un cubo di 60 m che segue la camera
const nevica = punti(850, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { px: { value: 1 }, t: { value: 0 }, o: { value: new THREE.Vector3() } }, vertexShader: 'attribute vec4 dati;uniform float px,t;uniform vec3 o;varying float a;void main(){vec3 p=position+vec3(sin(t*.7+dati.z)*1.2+t*.7,-t*dati.w,cos(t*.6+dati.z)*1.2);p=mod(p-o+30.,60.)-30.+o;vec4 m=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*m;float z=-m.z;a=smoothstep(2.,7.,z)*smoothstep(32.,20.,z)*dati.y;gl_PointSize=clamp(dati.x*px/z,1.,14.);}', fragmentShader: 'varying float a;void main(){float k=smoothstep(1.,.2,length(gl_PointCoord-.5)*2.);gl_FragColor=vec4(vec3(.7,.8,1.)*a*k,1.);}' })); PX.push(nevica.m.material)
for (let i = 0; i < 850; i++) tocca3(nevica, i, [R() * 60, R() * 60, R() * 60], [.05 + R() * .07, .25 + R() * .45, R() * 6, 1 + R() * 1.1], cT)
function faville(NS, attrito) { const o = punti(NS, puntiMat(TONDO)), v = new Float32Array(NS * 3), l = new Float32Array(NS), gr = new Float32Array(NS); let si = 0; o.m.renderOrder = 6
  const una = (x, y, z, vx, vy, vz, vita, s, c, g = 5) => { const i = si++ % NS; tocca3(o, i, [x, y, z], [s, 1, R() * 6, 26 * (R() < .4)], c); v.set([vx, vy, vz], i * 3); l[i] = vita; gr[i] = g }
  const avanza = dt => { const f = Math.exp(-dt * attrito); for (let i = 0; i < NS; i++) { if (l[i] <= 0) { o.d[i * 4 + 1] = 0; continue } const a = i * 3; l[i] -= dt; for (let k = 0; k < 3; k++) { v[a + k] *= f; o.p[a + k] += v[a + k] * dt } v[a + 1] -= gr[i] * dt; o.d[i * 4 + 1] = cl(l[i] * 1.3) } for (const k in o.g.attributes) o.g.attributes[k].needsUpdate = true }
  return { una, avanza } }
const fuochi = faville(3600, 1.25), scie = faville(1500, .9)
const NP = 620, polvere = punti(NP, puntiMat(NEBBIA)), pv = new Float32Array(NP * 3), pl = new Float32Array(NP), pd = new Float32Array(NP); let pi = 0

// ---------- elicottero ----------
const eli = new THREE.Group(), nr = new THREE.Group(), tr = new THREE.Group(), PR = [7.49, 3.44, 0]; eli.rotation.order = 'YZX'; tr.position.set(...PR); eli.add(nr, tr); sc.add(eli)
const coni = { value: -1 }, tex = (u, colore) => { const t = new THREE.TextureLoader().load(u); t.flipY = false; t.anisotropy = 8; if (colore) t.colorSpace = THREE.SRGBColorSpace; return t }
const CHIARO = new THREE.Color(1.22, 1.5, 1.38) // di notte la livrea vera sparirebbe contro il bosco
const cabina = { value: 0 }, maschera = tex('maschera.png?v=3') // R rilievo, G vetro, B luce di cabina
const pelleM = M(CHIARO, .46, { envMapIntensity: 1.7, map: tex('pelle.jpg?v=3', true), bumpMap: maschera, bumpScale: 1.6, metalness: .12 }); pelleM.onBeforeCompile = s => { s.uniforms.cab = cabina
  s.fragmentShader = 'uniform float cab;\n' + s.fragmentShader.replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nvec3 mk=texture2D(bumpMap,vBumpMapUv).rgb;roughnessFactor=mix(roughnessFactor+(mk.r-.6)*-.2,.08,mk.g);metalnessFactor=mix(metalnessFactor,.0,mk.g);').replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance+=texture2D(bumpMap,vBumpMapUv).b*cab*vec3(.034,.026,.016);') }
const pezziM = M(CHIARO, .5, { envMapIntensity: 1.7, side: 2, vertexColors: true, metalness: .25 }), paleM = M(CHIARO, .45, { envMapIntensity: 1.3, side: 2, vertexColors: true, metalness: .2 })
paleM.onBeforeCompile = s => { s.uniforms.coni = coni; s.vertexShader = 'uniform float coni;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nfloat rr=length(transformed.xz);transformed.y+=coni*rr*rr*.011;') }
async function carica() { const u = gunzipSync(new Uint8Array(await (await fetch('uh169d.bin?v=3')).arrayBuffer())), n = new DataView(u.buffer, u.byteOffset).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(u.subarray(4, 4 + n))), dati = u.slice(4 + n).buffer
  const a = (k, T) => new T(dati, h[k][0], h[k][1])
  const mesh = (k, mat) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(Float32Array.from(a(k + 'P', Int16Array), v => v * 10 / 32767), 3)); g.setAttribute('normal', new THREE.BufferAttribute(Float32Array.from(a(k + 'N', Int8Array), v => v / 127), 3)); g.setIndex(new THREE.BufferAttribute(a(k + 'I', Uint16Array).slice(), 1))
    if (k == 'pelle') g.setAttribute('uv', new THREE.BufferAttribute(Float32Array.from(a('pelleE', Uint16Array), v => v / 65535), 2)); else g.setAttribute('color', new THREE.BufferAttribute(Float32Array.from(a(k + 'E', Uint8Array), v => { v /= 255; return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4 }), 3))
    const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; return m }
  eli.add(mesh('corpo', pezziM), mesh('pelle', pelleM)); nr.add(mesh('nr', paleM)); const c = mesh('tr', pezziM); c.geometry.translate(-PR[0], -PR[1], 0); tr.add(c) }
// dischi dei rotori in moto e corona dorata (effetto Kopp-Etchells: la neve che sfrega il bordo d'attacco delle pale)
const disco = (r, dentro) => new THREE.Mesh(new THREE.RingGeometry(dentro, r, 72, 1), new THREE.ShaderMaterial({ side: 2, transparent: true, depthWrite: false, uniforms: { o: { value: 0 }, r: { value: r } }, vertexShader: 'varying vec2 q;void main(){q=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec2 q;uniform float o,r;void main(){float d=length(q)/r;gl_FragColor=vec4(vec3(.16,.19,.26)*(1.+.8*smoothstep(.93,.97,d)),o*(.1+.1*d));}' }))
const dn = disco(6.05, .9), dt_ = disco(1.2, .15); dn.rotation.x = -Math.PI / 2; dn.position.y = 3.5; dt_.position.set(PR[0], PR[1], -.42); eli.add(dn, dt_)
const corona = new THREE.Mesh(new THREE.TorusGeometry(5.98, .03, 6, 120), new THREE.MeshBasicMaterial({ color: '#ffb347', transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false })); corona.rotation.x = Math.PI / 2; corona.position.y = 3.62; eli.add(corona)
const fanali = [spr(eli, '#ff2a20', 1.3, 6.9, 1.9, 1.62), spr(eli, '#22ff66', 1.3, 6.9, 1.9, -1.62), spr(eli, '#ffffff', 1.2, 7.95, 2.1, 0)], strobo = [spr(eli, '#ff3022', 1.8, 7.4, 3.75, 0), spr(eli, '#ff3022', 1.5, .8, .35, 0)]
const faro = new THREE.SpotLight('#eaf2ff', 0, 90, .3, .6, 1.1); faro.position.set(-2.7, .55, 0); faro.target.position.set(-14, -9, 0); eli.add(faro, faro.target); const alFaro = spr(eli, '#eaf2ff', 3.4, -2.8, .5, 0, 0)
const fascio = new THREE.Mesh(new THREE.ConeGeometry(3.6, 18, 40, 1, true).translate(0, -9, 0), new THREE.ShaderMaterial({ side: 2, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { o: { value: 0 } }, vertexShader: 'varying float l;varying vec3 n,w;void main(){l=-position.y/18.;n=normalMatrix*normal;vec4 m=modelViewMatrix*vec4(position,1.);w=m.xyz;gl_Position=projectionMatrix*m;}', fragmentShader: 'varying float l;varying vec3 n,w;uniform float o;void main(){float f=abs(dot(normalize(n),normalize(w)));gl_FragColor=vec4(vec3(.55,.68,1.)*o*pow(max(0.,1.-l),1.7)*f*f*.32,1.);}' }))
fascio.position.copy(faro.position); fascio.quaternion.setFromUnitVectors(V(0, -1, 0), faro.target.position.clone().sub(faro.position).normalize()); eli.add(fascio)

// ---------- «2027» da scrivere in volo ----------
const ZS = -30, ALTO = 1.6
const CIFRE = { 2: () => { const p = []; for (let i = 0; i <= 40; i++) { const a = mix(172, -38, i / 40) / 57.3; p.push([.5 + .47 * Math.cos(a), 1.13 + .47 * Math.sin(a)]) } const [x, y] = p[40]; for (let i = 1; i <= 24; i++) { const u = i / 24; p.push([mix(mix(x, .62, u), mix(.62, .03, u), u), mix(mix(y, .5, u), mix(.5, 0, u), u)]) } for (let i = 1; i <= 14; i++) p.push([.03 + .97 * i / 14, 0]); return p },
  0: () => Array.from({ length: 81 }, (_, i) => { const a = Math.PI * .5 - i / 80 * TAU; return [.5 + .48 * Math.cos(a), .8 + .8 * Math.sin(a)] }),
  7: () => { const p = []; for (let i = 0; i <= 14; i++) p.push([.02 + .96 * i / 14, 1.6]); for (let i = 1; i <= 24; i++) { const u = i / 24; p.push([.98 - .62 * u - .06 * Math.sin(u * Math.PI), 1.6 * (1 - u)]) } return p } }
let via = [], LUNGO = 0, scritta, TP = [], centro = V(0, 50, ZS), larga = false, SW = 0, SH = 0, buon
function componi() { larga = innerWidth / innerHeight > .95; const w = larga ? 15.5 : 17, gap = larga ? 5.5 : 6, h = w * ALTO, base = larga ? 27 : 24, riga = h + 7; SW = larga ? 4 * w + 3 * gap : 2 * w + gap; SH = larga ? h : h + riga; via = []; LUNGO = 0
  const x0 = -SW / 2; '2027'.split('').forEach((c, i) => { const ox = x0 + (larga ? i : i % 2) * (w + gap), oy = base + (larga || i > 1 ? 0 : riga), l = CIFRE[c]().map(([x, y]) => V(ox + x * w, oy + y * w, ZS)); if (via.length) { const a = via[via.length - 1].p, b = l[0], m = a.clone().lerp(b, .5); m.z += 9; for (let k = 1; k < 14; k++) { const u = k / 14; via.push({ p: a.clone().lerp(m, u).lerp(m.clone().lerp(b, u), u), on: false }) } } l.forEach((p, k) => via.push({ p, on: k > 0 })) })
  via.forEach((q, i) => { if (i) LUNGO += q.p.distanceTo(via[i - 1].p); q.s = LUNGO }); centro.set(0, base + SH / 2, ZS)
  TP = []; for (let i = 1; i < via.length; i++) if (via[i].on) { const a = via[i - 1], b = via[i], n = (b.s - a.s) * 17; for (let k = 0; k < n; k++) TP.push([a.p.clone().lerp(b.p, (k + R()) / n), mix(a.s, b.s, k / n)]) }
  if (scritta) { sc.remove(scritta.m); scritta.g.dispose(); PX.splice(PX.indexOf(scritta.m.material), 1); scritta.m.material.dispose() }
  const mt = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { px: { value: 1 }, t: { value: 0 }, s: { value: -1 }, acc: { value: 0 } }, vertexShader: 'attribute vec4 dati;attribute vec3 tinta;varying vec3 c;uniform float px,t,s,acc;void main(){float eta=s-dati.w;vec3 p=position;p.y-=min(max(eta,0.),40.)*.004*dati.z;vec4 m=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*m;float cal=exp(-max(eta,0.)*.16);c=mix(tinta,vec3(1.,.93,.75),cal*.8)*dati.y*(.72+.28*sin(t*(2.+dati.z*1.3)+dati.z*40.))*step(0.,eta)*(.5+1.2*cal+acc);gl_PointSize=min(dati.x*(1.+.6*cal)*px/-m.z,300.);}', fragmentShader: 'varying vec3 c;void main(){float d=length(gl_PointCoord-.5)*2.;gl_FragColor=vec4(c*exp(-d*d*4.5)*step(d,1.),1.);}' }); PX.push(mt)
  scritta = punti(TP.length, mt); TP.forEach(([p, s], i) => { const g = i % 14 == 0, j = g ? .2 : .13 + .5 * Math.pow(R(), 3), a = R() * TAU; cT.set(g ? '#ff9a30' : ['#ffc04a', '#ffd98a', '#ffae38'][i % 3]); tocca3(scritta, i, [p.x + Math.cos(a) * j, p.y + Math.sin(a) * j, p.z + (R() - .5) * .8], [g ? 7.5 : .5 + R() * .7, g ? .13 : .75, R() * 6, s], cT) })
  buon.position.set(larga ? -SW / 2 + 9 : 0, base + SH + (larga ? 8.5 : 8), ZS); buon.scale.setScalar(larga ? .95 : 1.15) }
const lungoVia = s => { let a = 1, b = via.length - 1; while (a < b) { const m = a + b >> 1; via[m].s < s ? a = m + 1 : b = m } const p = via[a - 1], q = via[a]; return { p: p.p.clone().lerp(q.p, cl((s - p.s) / (q.s - p.s || 1))), on: q.on } }
function scriviBuon() { buon = new THREE.Mesh(new THREE.PlaneGeometry(24, 12), new THREE.MeshBasicMaterial({ map: tela(1024, 512, (g, w, h) => { g.font = '330px "Great Vibes"'; g.textAlign = 'center'; g.shadowColor = '#ff9a30'; g.shadowBlur = 46; g.fillStyle = '#ffdf9c'; g.fillText('Buon', w / 2, 345); g.shadowBlur = 0; g.fillText('Buon', w / 2, 345) }), transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); sc.add(buon) }

// ---------- regia ----------
const T0 = 12, TS = 14.8, TF = 25.3, TH = 29.6 // mezzanotte, inizio e fine della scritta, elicottero di nuovo davanti
let tau = -1, tot = 0, giri = 0, uy = 0, up = 0, zoom = 1, vy = 0, inerte = 9, conto = 99, lampoK = 0, prossimo = 1e9, spento = 0
const casa = V(0, 0, 0), sosta = V(0, 10.5, 0), fine = V(0, 0, 0), camC = V(0, 0, 0), miraC = V(0, 0, 0), pos = V(0, 0, 0), vel = V(0, 0, 0), prec = V(0, 0, 0); let DF = 40, PF = 0, su = 0, hea = 1, hv = 0, bec = 0, rol = 0
const hermite = (a, va, b, vb, T, t) => { const u = cl(t / T), u2 = u * u, u3 = u2 * u; return a.clone().multiplyScalar(2 * u3 - 3 * u2 + 1).addScaledVector(va, T * (u3 - 2 * u2 + u)).addScaledVector(b, 3 * u2 - 2 * u3).addScaledVector(vb, T * (u3 - u2)) }
const ZERO = V(0, 0, 0), passoVia = t => LUNGO * cl((t - TS) / (TF - TS))
function rotta(t) { if (t < 6.2) return casa.clone(); if (t < TS) { const s = casa.clone().lerp(sosta, es((t - 6.2) / 5.4)); if (t < 13.1) return s; const v = via[3].p.clone().sub(via[0].p).setLength(LUNGO / (TF - TS)); return hermite(sosta, ZERO, via[0].p, v, TS - 13.1, t - 13.1) }
  if (t < TF) return lungoVia(passoVia(t)).p; const n = via.length - 1, v = via[n].p.clone().sub(via[n - 2].p).setLength(LUNGO / (TF - TS)); return hermite(via[n].p, v, fine, ZERO, TH - TF, t - TF) }
const flares = []; let ondata = 0
function lancia() { if (ondata > 0) return; ondata = 1.15; navigator.vibrate?.([30, 60, 30, 60, 30]); rumba(.16, 1400, .5) }
function flare(dt) { if (ondata > 0) { const p = ondata; ondata -= dt; if (Math.floor(p / .13) != Math.floor(ondata / .13)) for (const v of [-1, 1]) { const k = 1 - ondata / 1.15, d = V((R() - .2) * 5, 3.5 + 3 * R(), v * (13 + 9 * k)).applyQuaternion(eli.quaternion).add(vel); flares.push({ p: eli.localToWorld(V(2.3, 1.1, v * 1.2)), v: d, l: 2.9 }) } }
  for (let i = flares.length; i--;) { const f = flares[i]; f.l -= dt; if (f.l <= 0 || f.p.y < alt(f.p.x, f.p.z)) { flares.splice(i, 1); continue } const q = f.p.clone(); f.v.multiplyScalar(Math.exp(-dt * .55)); f.v.y -= 7.5 * dt; f.p.addScaledVector(f.v, dt)
    for (let k = 0; k < 3; k++) { const u = R(); scie.una(mix(q.x, f.p.x, u), mix(q.y, f.p.y, u), mix(q.z, f.p.z, u), f.v.x * .25 + (R() - .5) * 1.6, f.v.y * .25 + (R() - .5) * 1.6, f.v.z * .25 + (R() - .5) * 1.6, .3 + R() * .7, .2 + R() * .32, cT.set(k ? '#ff9a34' : '#ffdf9a'), 1) } scie.una(...f.p, ...f.v, .05, 1.7, cT.set('#ffe6b0'), 0) } }
const TINTE = [['#ffc860', '#fff0c8'], ['#5aa8ff', '#d8ecff'], ['#2bd46a', '#c8ffd8'], ['#ffffff', '#ffe9c0'], ['#ff3a34', '#ffb0a0'], ['#ffb02e', '#ff6a2a']]; let nf = 0
function botto(p, k = 1, tinta) { const c = tinta || TINTE[nf++ % TINTE.length], tipo = nf % 3, N = 210, f = (19 + R() * 8) * k; for (let i = 0; i < N; i++) { const u = 1 - 2 * (i + .5) / N, a = i * 2.39996, q = Math.sqrt(1 - u * u), w = tipo ? f * (.9 + R() * .14) : f * (.35 + R() * .7); fuochi.una(p.x, p.y, p.z, Math.cos(a) * q * w, u * w, Math.sin(a) * q * w, 1.3 + R() * 1.2, (1 + R() * .9) * k, cT.set(c[i % 7 ? 0 : 1]), 4.5) } for (let i = 0; i < 40; i++) fuochi.una(p.x, p.y, p.z, (R() - .5) * 9, (R() - .5) * 9, (R() - .5) * 9, .5 + R() * .5, 2.2 * k, cT.set('#fff6e0'), 2)
  lampoK = 1; lampo.color.set(c[0]); setTimeout(() => rumba(.3, 190, 1.3), 160) }
const salve = []
const razzo = (x, y, z) => salve.push({ p: V(x + (R() - .5) * 20, 2, z), a: V(x, y, z), u: 0 })
function razzi(dt) { for (let i = salve.length; i--;) { const s = salve[i]; s.u += dt / .75; const e = 1 - (1 - cl(s.u)) ** 2, x = mix(s.p.x, s.a.x, e), y = mix(s.p.y, s.a.y, e); for (let k = 0; k < 2; k++) fuochi.una(x, y, s.a.z, (R() - .5) * 2, -3 - R() * 5, (R() - .5) * 2, .3 + R() * .5, .9, cT.set('#ffc980'), 2); if (s.u >= 1) { salve.splice(i, 1); botto(s.a) } } }

// ---------- suono ----------
let ctx, muto = false, vol, brano, rot, turb, chop, ronzio
const mp3 = fetch('musica.mp3').then(r => r.arrayBuffer()).catch(() => null)
function suona() { try { ctx = new (window.AudioContext || window.webkitAudioContext)(); ctx.resume(); vol = ctx.createGain(); vol.gain.value = muto ? 0 : .85; vol.connect(ctx.destination); brano = mp3.then(d => d && ctx.decodeAudioData(d)).catch(() => null)
  const n = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate), d = n.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; ctx.rumore = n
  const s = ctx.createBufferSource(); s.buffer = n; s.loop = true; const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 420; const am = ctx.createGain(); am.gain.value = .45; rot = ctx.createGain(); rot.gain.value = 0
  chop = ctx.createOscillator(); chop.type = 'sawtooth'; chop.frequency.value = 1; const pro = ctx.createGain(); pro.gain.value = -.45; chop.connect(pro).connect(am.gain); s.connect(lp).connect(am).connect(rot).connect(vol); s.start(); chop.start()
  turb = ctx.createGain(); turb.gain.value = 0; ronzio = [1, 1.503].map(k => { const o = ctx.createOscillator(); o.type = 'triangle'; o.frequency.value = 200 * k; o.connect(turb); o.start(); return [o, k] }); const bp = ctx.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 2600; bp.Q.value = .8; const sg = ctx.createGain(); sg.gain.value = .5; s.connect(bp).connect(sg).connect(turb); turb.connect(vol) } catch { } }
async function musica() { const b = await brano; if (!b || cls.contains('attesa')) return; const s = ctx.createBufferSource(); s.buffer = b; s.loop = true; s.connect(vol); s.start(); musica.s = s }
function rumba(g, f, d) { if (!ctx?.rumore) return; const t = ctx.currentTime, s = ctx.createBufferSource(), q = ctx.createBiquadFilter(), k = ctx.createGain(); s.buffer = ctx.rumore; q.type = 'lowpass'; q.frequency.setValueAtTime(f * 3, t); q.frequency.exponentialRampToValueAtTime(f * .5, t + d); k.gain.setValueAtTime(g, t); k.gain.exponentialRampToValueAtTime(.0001, t + d); s.connect(q).connect(k).connect(vol); s.start(t, Math.random()); s.stop(t + d) }
const bip = (f, d = .09) => { if (!ctx || !vol) return; const t = ctx.currentTime, o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.value = f; g.gain.setValueAtTime(.09, t); g.gain.exponentialRampToValueAtTime(.0001, t + d); o.connect(g).connect(vol); o.start(t); o.stop(t + d) }
function motore() { if (!ctx || !rot) return; const t = ctx.currentTime, lontano = cl(26 / cam.position.distanceTo(eli.position), .12, 1), giu = tau > T0 ? mix(1, .42, es((tau - T0) / 2)) : 1; chop.frequency.setTargetAtTime(1 + 20 * giri, t, .1); rot.gain.setTargetAtTime(giri * .95 * lontano * giu, t, .1); turb.gain.setTargetAtTime(.022 * Math.min(1, giri * 2.5) * lontano * giu, t, .1); for (const [o, k] of ronzio) o.frequency.setTargetAtTime((220 + 1500 * Math.pow(giri, .7)) * k, t, .1) }
document.addEventListener('visibilitychange', () => ctx && (document.hidden ? ctx.suspend() : ctx.resume()))
$('audio').onclick = () => { muto = !muto; if (vol) vol.gain.value = muto ? 0 : .85; $('audio').classList.toggle('muto', muto); $('audio').setAttribute('aria-pressed', muto) }

// ---------- comandi ----------
function parti() { if (tau >= 0) return; tau = 0; if (ctx) { ctx.resume() } else suona(); cls.remove('attesa'); cls.add('volo') }
function daCapo() { tau = -1; giri = 0; conto = 99; prossimo = 1e9; su = 0; hea = 1; bec = rol = hv = 0; uy = up = vy = 0; zoom = 1; prec.set(0, 0, 0); vel.set(0, 0, 0); salve.length = flares.length = 0; try { musica.s?.stop() } catch { } musica.s = null; cls.remove('volo', 'anno', 'scrive', 'fine'); cls.add('attesa'); $('conto').textContent = ''; $('data').textContent = '31.12.2026'; $('ora').textContent = '23:59'; parti() }
$('avvia').onclick = parti; $('rivedi').onclick = daCapo; $('flare').onclick = () => lancia()
const dita = new Map(), rag = new THREE.Raycaster(), el = $('c'), bersaglio = new THREE.Mesh(new THREE.SphereGeometry(4.2, 12, 8), new THREE.MeshBasicMaterial({ visible: false })); bersaglio.position.set(1, 2, 0); eli.add(bersaglio); let pinza = 0
function tocca(x, y) { if (tau < 0) return parti(); if (tau < T0) return; rag.setFromCamera(new THREE.Vector2(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2), cam); if (tau > TH && rag.intersectObject(bersaglio).length) return lancia(); const d = rag.ray.direction, p = cam.position.clone().addScaledVector(d, 185); p.y = Math.max(p.y, 26); razzo(p.x, p.y, p.z) }
el.addEventListener('pointerdown', e => { el.setPointerCapture(e.pointerId); dita.set(e.pointerId, { x: e.clientX, y: e.clientY, s: 0 }); vy = 0; pinza = 0 })
el.addEventListener('pointermove', e => { const d = dita.get(e.pointerId); if (!d) return; const dx = e.clientX - d.x, dy = e.clientY - d.y; d.x = e.clientX; d.y = e.clientY; d.s += Math.abs(dx) + Math.abs(dy); if (d.s < 10) return; inerte = 0
  if (dita.size == 2) { const [a, b] = [...dita.values()], n = Math.hypot(a.x - b.x, a.y - b.y); if (pinza) zoom = cl(zoom * pinza / n, .5, 1.5); pinza = n; return }
  uy -= dx * .0065; vy = -dx * .0065 * 60; up = cl(up + dy * .004, -.25, .9) })
const lascia = e => { const d = dita.get(e.pointerId); dita.delete(e.pointerId); if (d && d.s < 10 && e.type == 'pointerup') tocca(e.clientX, e.clientY) }
el.addEventListener('pointerup', lascia); el.addEventListener('pointercancel', lascia)
el.addEventListener('wheel', e => { e.preventDefault(); inerte = 0; zoom = cl(zoom * (1 + e.deltaY * .001), .5, 1.5) }, { passive: false })
addEventListener('keydown', e => { if (e.target.tagName == 'BUTTON') return; if (e.key == 'Enter' || e.key == ' ') tau < 0 ? parti() : tau > T0 && lancia(); if (e.key == 'ArrowLeft') vy = -1.5; if (e.key == 'ArrowRight') vy = 1.5; inerte = 0 })

// ---------- resa ----------
const rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: iOS ? 0 : 4 }), comp = new EffectComposer(ren, rt), bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), .5, .6, .95); comp.addPass(new RenderPass(sc, cam)); comp.addPass(bloom); comp.addPass(new OutputPass())
let pr = Math.min(devicePixelRatio || 1, 2), daMisurare = false; addEventListener('resize', () => daMisurare = true)
function misura() { const w = innerWidth, h = innerHeight, a = w / h; cam.aspect = a; cam.updateProjectionMatrix(); ren.setPixelRatio(pr); ren.setSize(w, h, false); comp.setPixelRatio(pr); comp.setSize(w, h)
  if (!via.length || larga != a > .95) componi()
  volta.lar.value = K * a / .62
  for (const m of PX) m.uniforms.px.value = h * pr / (2 * K)
  // inquadratura della scritta: in verticale «20» sopra «27», con lo spazio sotto per elicottero e testo
  const alta = SH + (larga ? 13.5 : 15), D = Math.max((SW + 9) / (2 * K * a), alta / .6 / (2 * K)), vis = 2 * K * D; camC.set(0, 31, ZS + D); miraC.set(0, centro.y - SH / 2 + alta - vis * (larga ? .475 : .455), ZS)
  const dir = miraC.clone().sub(camC).normalize(), d = Math.max(12.6 / .84 / (2 * K * a), 12.6 / .62 / (2 * K)); su = 2 * K * d * (larga ? .26 : .13); fine.copy(camC).addScaledVector(dir, d); fine.y -= su + 2; DF = camC.distanceTo(fine); PF = Math.asin((camC.y - fine.y) / DF); su += 2 }
const sfera = (c, d, y, p) => V(c.x + Math.sin(y) * Math.cos(p) * d, c.y + Math.sin(p) * d, c.z + Math.cos(y) * Math.cos(p) * d)
const due = n => String(n).padStart(2, '0')
function passo(dt) {
  tot += dt; const prima = tau; if (tau >= 0) tau += dt; inerte += dt; const passa = q => prima < q && tau >= q, t = tau
  // conto alla rovescia
  if (t >= 0 && t < T0 + 1) { const n = Math.ceil(T0 - t); if (n != conto) { conto = n; if (n > 0) { $('ora').textContent = '23:59:' + due(60 - n); if (n <= 10) { const c = $('conto'); c.textContent = n; c.getAnimations?.().forEach(a => { a.cancel(); a.play() }); bip(n <= 3 ? 1050 : 780) } } } }
  if (passa(T0)) { cls.add('anno'); $('conto').textContent = ''; $('data').textContent = '01.01.2027'; $('ora').textContent = '00:00'; bip(1560, .6); lancia(); musica(); const l = larga ? 60 : 30; for (const [i, x] of [-1, -.35, .4, 1].entries()) setTimeout(() => tau > 0 && razzo(x * l, 52 + 22 * R(), -110 - 30 * R()), i * 260); prossimo = t + 2.2 }
  if (passa(TS + .2)) cls.add('scrive')
  if (passa(TF + .5)) { spento = 1; navigator.vibrate?.(80); for (const x of [-.8, 0, .8]) razzo(x * SW * .6, centro.y + (R() - .3) * 26, ZS - 60) }
  if (passa(TH - 1.2)) cls.add('fine')
  if (passa(TH + .4)) lancia()
  if (t > prossimo) { prossimo = t + (t < TF ? 2.4 : 1.3) + R() * 1.3; const l = (larga ? .62 : .75) * SW; razzo((R() * 2 - 1) * l, centro.y + (R() - .35) * SH * .9, ZS - 70 - R() * 60) }
  // elicottero
  giri += ((t < .3 ? 0 : es((t - .3) / 6)) - giri) * Math.min(1, dt * 3); nr.rotation.y += dt * 27 * giri; tr.rotation.z += dt * 47 * giri; coni.value = giri * 1.9 - 1.5; dn.material.uniforms.o.value = dt_.material.uniforms.o.value = es((giri - .45) * 2.2); cabina.value = mix(.35, 1, giri)
  prec.copy(pos); pos.copy(rotta(t)); const quota = es((pos.y - 1) / 6), dond = calmo ? 0 : quota * (t > TS && t < TF ? .25 : 1); eli.position.set(pos.x + Math.sin(tot * .7) * .35 * dond, pos.y + Math.sin(tot * 1.1) * .28 * dond, pos.z + Math.sin(tot * .53) * .3 * dond)
  if (dt > .002) vel.lerp(pos.clone().sub(prec).divideScalar(dt), Math.min(1, dt * 6))
  let hT = 1; if (t > 13.1 && t < TF) hT = 1.5 + 1.25 * cl(vel.x / 7, -1, 1); else if (t >= TF) hT = t < TH - 1.6 ? 1.62 : .86 + (calmo ? 0 : .22 * Math.sin((t - TH) * .32))
  const hp = hea; hea += (hT - hea) * (1 - Math.exp(-dt * (t > TH - 1.6 ? 1.4 : 3))); hv += ((hea - hp) / Math.max(dt, .001) - hv) * Math.min(1, dt * 5)
  const avanti = -vel.x * Math.cos(hea) + vel.z * Math.sin(hea), lato = vel.x * Math.sin(hea) + vel.z * Math.cos(hea), frena = t > TH - 1.7 && t < TH ? -.3 * Math.sin((t - TH + 1.7) / 1.7 * Math.PI) : 0
  bec += (cl(avanti * .013 - vel.y * .012 + frena, -.42, .42) - bec) * Math.min(1, dt * 4); rol += (cl(hv * .2 + lato * .014, -.55, .55) - rol) * Math.min(1, dt * 4)
  eli.rotation.set(rol + Math.sin(tot * .9) * .022 * dond, hea, bec + Math.sin(tot * .75) * .018 * dond); eli.updateMatrixWorld(true)
  const lam = tot % 1.15; strobo[0].material.opacity = lam < .09 ? 1 : 0; strobo[1].material.opacity = lam > .5 && lam < .59 ? 1 : 0; for (const f of fanali) f.material.opacity = .85
  const fa = es((t - 2.2) / .8) * (t > TS - 1 && t < TF ? .25 : 1); faro.intensity = 170 * fa; alFaro.material.opacity = fa; fascio.material.uniforms.o.value = fa
  // polvere di neve sollevata dal flusso e corona dorata
  const vicino = (1 - es((pos.y - 3) / 11)) * es((giri - .35) * 2) * (t < TS ? 1 : 0); corona.material.opacity = vicino * .55 * (.8 + .2 * Math.sin(tot * 50))
  if (vicino > .03) for (let k = 0; k < Math.ceil(vicino * dt * 330); k++) { const i = pi++ % NP, a = R() * TAU, r = 3.5 + R() * 6, v = 7 + R() * 9; polvere.p.set([Math.cos(a) * r, .2 + R() * .5, Math.sin(a) * r], i * 3); pv.set([Math.cos(a) * v - Math.sin(a) * 2, .4 + R() * 1.7, Math.sin(a) * v + Math.cos(a) * 2], i * 3); pl[i] = pd[i] = 1.1 + R() * 1.5; polvere.c.set([.5, .6, .82], i * 3) }
  if (vicino > .3 && R() < dt * 60) { const a = R() * TAU, p = eli.localToWorld(V(Math.cos(a) * 6, 3.62, Math.sin(a) * 6)); scie.una(p.x, p.y, p.z, -Math.sin(a) * 7, -1, Math.cos(a) * 7, .25 + R() * .4, .22, cT.set('#ffc25e'), 3) }
  for (let i = 0; i < NP; i++) { if (pl[i] <= 0) { polvere.d[i * 4 + 1] = 0; continue } pl[i] -= dt; const u = 1 - pl[i] / pd[i], f = Math.exp(-dt * .9); for (let k = 0; k < 3; k++) { pv[i * 3 + k] *= k == 1 ? 1 : f; polvere.p[i * 3 + k] += pv[i * 3 + k] * dt } polvere.d.set([1.2 + u * 5.5, .085 * Math.sin(Math.PI * Math.pow(u, .6)), 0, 0], i * 4) } for (const k in polvere.g.attributes) polvere.g.attributes[k].needsUpdate = true
  // scritta
  const U = scritta.m.material.uniforms, s = t < TS ? -1 : passoVia(t); U.s.value = t > TF ? LUNGO + (t - TF) * 30 : s; U.t.value = calmo ? 0 : tot; spento *= Math.exp(-dt * 1.1); U.acc.value = t > TF + .5 ? .22 + 1.3 * spento : 0
  if (t > TS && t < TF && lungoVia(s).on) for (let k = 0; k < Math.ceil(dt * 150); k++) scie.una(pos.x + (R() - .5), pos.y + (R() - .5), pos.z + (R() - .5), (R() - .5) * 5, (R() - .6) * 5, (R() - .5) * 5, .5 + R() * 1.1, .35 + R() * .5, cT.set(k % 3 ? '#ffb43e' : '#fff0c4'), 6)
  buon.material.opacity = es((t - TF - .4) / 1.6)
  flare(dt); razzi(dt); fuochi.avanza(dt); scie.avanza(dt); lampoK *= Math.exp(-dt * 3.2); lampo.intensity = lampoK * 1.6; cielo.intensity = .6 + lampoK * .35
  // camera: piazzola -> scritta -> giro intorno all'elicottero
  if (!dita.size) { uy += vy * dt; vy *= Math.exp(-dt * 2.2); if (inerte > 5) { uy -= Math.round(uy / TAU) * TAU; const f = 1 - Math.exp(-dt * .8); uy -= uy * f; up -= up * f; zoom += (1 - zoom) * f } }
  const a = cam.aspect, dA = Math.max(11.6 / (2 * K * a), 9.4 / (2 * K)) * zoom, cA = V(.2, 2.05 + Math.max(0, pos.y - .4) * .82, 0), spinta = calmo ? 0 : es(t / 12), yA = .28 - .62 * spinta + (t < 0 && !calmo ? Math.sin(tot * .22) * .12 : 0) + uy, pA = mix(.085, -.02, es((t - 5) / 6)) + up
  const P = sfera(cA, dA * mix(1, 1.25, es((t - 6) / 6)), yA, pA), L = cA.clone(); if (!larga) L.y -= .3
  if (t > 13) { const k = es((t - 13) / 3.4), w = es((t - TF - .4) / (TH - TF)); const c1 = sfera(miraC, camC.distanceTo(miraC) * zoom, uy * .6 + (calmo ? 0 : Math.sin((t - 13) * .3) * .05 * (1 - w)), Math.asin((camC.y - miraC.y) / camC.distanceTo(miraC)) + up * .5), c2 = sfera(fine, DF * zoom, uy + (calmo ? 0 : Math.sin(t * .24) * .035 * w), PF + up), l2 = fine.clone(); l2.y += su * zoom; P.lerp(c1.lerp(c2, w), k); L.lerp(miraC.clone().lerp(l2, w), k) }
  P.y = Math.max(P.y, alt(P.x, P.z) + 1.1); cam.position.copy(P); cam.lookAt(L); if (vicino > .4 && !calmo) cam.rotation.z += Math.sin(tot * 41) * .0012 * vicino
  if (t > TF) luna.target.position.copy(eli.position); else luna.target.position.set(0, 0, 0); luna.position.copy(luna.target.position).add(V(-38, 44, 34)); ren.shadowMap.needsUpdate = true
  nevica.m.material.uniforms.t.value = tot; nevica.m.material.uniforms.o.value.copy(cam.position); caldo.intensity = .55 + .9 * es((t - TF) / 3); volta.t.value = tot; volta.au.value = es((t - T0) / 5) * (t < TF ? .75 : 1); stelle.m.material.uniforms.t.value = paese.m.material.uniforms.t.value = fuochi.t = tot; motore(); comp.render() }

Promise.all([carica(), document.fonts.load('300px "Great Vibes"', 'Buon').catch(() => { }), new Promise(r => { THREE.DefaultLoadingManager.onLoad = r; THREE.DefaultLoadingManager.onError = r })]).then(() => {
  scriviBuon(); misura(); passo(.016); cls.add('pronto')
  window.prova = { passo, parti, tocca, misura, daCapo, info: ren.info, gira: (y, p, z) => { uy = y; up = p; zoom = z; inerte = 0 }, stato: () => ({ tau, giri, pr, flares: flares.length, salve: salve.length, larga, pos: eli.position.toArray() }) }
  if (navigator.webdriver) return
  let u = performance.now(), somma = 0, n = 0
  requestAnimationFrame(function giro(t) { requestAnimationFrame(giro); const d = t - u; u = t; if (daMisurare) { daMisurare = false; misura() } passo(cl(d / 1000, .001, .1))
    if (d < 200) { somma += d; if (++n == 45) { if (somma / n > 25 && pr > .8) { pr = Math.max(.8, pr * .82); daMisurare = true } somma = n = 0 } } }) }).catch(e => { console.error(e); cls.add('ko') })
