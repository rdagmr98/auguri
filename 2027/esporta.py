"""Esporta l'esterno dell'UH-169D dal modello del Lab (Projects/uh169-lab, solo fonti pubbliche): uh169d.bin (gzip), pelle.jpg, vetri.png.
Uso: python esporta.py. Va rifatto solo se cambia il modello del Lab o la livrea."""
import base64, functools, gzip, http.server, json, struct, threading
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright

QUI = Path(__file__).parent
LAB = Path.home() / "Projects/uh169-lab/web"
B = lambda s, t: np.frombuffer(base64.b64decode(s), t)


class Muto(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


JS = r"""async()=>{setVer('D'); S.gear=0; S.nr=100; headUpd(); tailUpd(); scene.updateMatrixWorld(true);
const VIA=new Set(('vetri rivestimenti adahru aste_comando servo_rotore presa eec avv_gen tss pw1 pw2 cuscinetto_duplex tgb fusoliera').split(' ')), NR=new Set('rotore manicotto mozzo smorzatore aste_passo albero_rotore'.split(' ')), TR=new Set('rotore_coda passo_coda compasso_coda'.split(' '));
const G={corpo:[],nr:[],tr:[]}, ids=IDS;
const b64=a=>{const u=new Uint8Array(a.buffer);let s='';for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode(...u.subarray(i,i+32768));return btoa(s)};
const L=[];scene.traverse(m=>{if(!m.isMesh||!m.visible||!ids.includes(m.userData.id)||VIA.has(m.userData.id))return;const h=m.material.color.getHexString();if(m.userData.id=='porte'&&h!='1c1e1f')return;L.push(m)});
for(const m of L){const g=m.geometry.index?m.geometry.toNonIndexed():m.geometry,p=g.attributes.position,n=g.attributes.normal,k=NR.has(m.userData.id)?'nr':TR.has(m.userData.id)?'tr':'corpo',h=m.material.color.getHex(),im=new THREE.Matrix4(),v=new THREE.Vector3();
 for(let i=0;i<(m.isInstancedMesh?m.count:1);i++){const M=m.matrixWorld.clone();if(m.isInstancedMesh){m.getMatrixAt(i,im);M.multiply(im)}const N=new THREE.Matrix3().getNormalMatrix(M);
  for(let j=0;j<p.count;j++){v.fromBufferAttribute(p,j).applyMatrix4(M);const q=[v.x,v.y,v.z];v.fromBufferAttribute(n,j).applyMatrix3(N).normalize();G[k].push(...q,v.x,v.y,v.z,h>>16,h>>8&255,h&255)}}}
const out={};for(const k in G)out[k]=b64(new Float32Array(G[k]));
const g=SKIN;out.sp=b64(new Float32Array(g.attributes.position.array));out.sn=b64(new Float32Array(g.attributes.normal.array));out.su=b64(new Float32Array(g.attributes.uv.array));out.si=b64(new Uint32Array(g.index.array));out.seg=SEG;
// livrea
const W=TW,H=TH,c=document.createElement('canvas');c.width=W;c.height=H;const x=c.getContext('2d');x.fillStyle='#4b4f3c';x.fillRect(0,0,W,H);
for(let i=0;i<500;i++){x.fillStyle=i%2?'rgba(255,255,230,.012)':'rgba(0,0,0,.02)';const a=Math.random()*W,b=Math.random()*H;x.fillRect(a,b,60+Math.random()*300,20+Math.random()*90)}
x.globalCompositeOperation='multiply';x.drawImage(SKC,0,0);x.globalCompositeOperation='source-over';
const mk=SKM.getContext('2d').getImageData(0,0,W,H),d=x.getImageData(0,0,W,H),mc=document.createElement('canvas');mc.width=W;mc.height=H;const mx=mc.getContext('2d'),md=mx.createImageData(W,H);
for(let i=0;i<mk.data.length;i+=4){const v=Math.max(mk.data[i],mk.data[i+2])/255;for(let j=0;j<3;j++){d.data[i+j]=d.data[i+j]*(1-v)+[9,12,16][j]*v;md.data[i+j]=v*255}md.data[i+3]=255}x.putImageData(d,0,0);mx.putImageData(md,0,0);
// stampa una tela (metri) sui due fianchi: x0,y0 = angolo in alto a sinistra visto dal lato +z
function stampa(cx,cy,w,h,f){const P=500,t=document.createElement('canvas');t.width=w*P;t.height=h*P;const q=t.getContext('2d');f(q,t.width,t.height);const D=q.getImageData(0,0,t.width,t.height).data;
 for(const s of [1,-1])for(let j=0;j<t.height;j++)for(let i=0;i<t.width;i++){const a=(j*t.width+i)*4;if(D[a+3]<40)continue;const X=cx+s*(i/t.width-.5)*w,Y=cy(X)-(j/t.height-.5)*h,[u,v]=tPx(X,skinT(X,Y),s);x.fillStyle=`rgba(${D[a]},${D[a+1]},${D[a+2]},${D[a+3]/255})`;x.fillRect(u-.6,v-.6,1.5,1.7)}}
const asse=k=>X=>sec(X)[1]+k;
const scritta=(T,k,sp)=>(q,w,h)=>{q.fillStyle='#e6e2c4';q.textAlign='center';q.textBaseline='middle';q.font=`700 ${h*k}px Arial`;q.letterSpacing=sp+'px';q.fillText(T,w/2+sp/2,h/2+h*.05)};
stampa(4.85,asse(-.02),1.75,.3,scritta('ESERCITO',.9,14));
stampa(3.52,asse(.02),.5,.5,(q,w)=>{for(const[r,c]of[[.5,'#0b7a3e'],[.335,'#f2f2ee'],[.17,'#c8202f']]){q.fillStyle=c;q.beginPath();q.arc(w/2,w/2,w*r,0,7);q.fill()}});
stampa(6.45,asse(.0),.9,.2,scritta('EI 2027',.9,8));
const rid=(k,w,h)=>{const r=document.createElement('canvas');r.width=w;r.height=h;const g=r.getContext('2d');g.imageSmoothingQuality='high';g.drawImage(k,0,0,w,h);return r};
out.jpg=rid(c,4096,1024).toDataURL('image/jpeg',.82).split(',')[1];out.png=rid(mc,1024,256).toDataURL('image/png').split(',')[1];return out}"""

srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Muto, directory=str(LAB)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
ids = sorted({l.split()[0] for l in (QUI / "vis.txt").read_text().splitlines() if l[0].isalpha()}) if (QUI / "vis.txt").exists() else json.loads((QUI / "pezzi.json").read_text())
(QUI / "pezzi.json").write_text(json.dumps(ids), newline="\n")
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu"])
    pg = b.new_page(); pg.goto(f"http://127.0.0.1:{srv.server_port}/index.html"); pg.wait_for_timeout(3000)
    o = pg.evaluate(JS.replace("IDS", json.dumps(ids))); b.close()

testa, dati = {}, []
def metti(nome, a):
    testa[nome] = [sum(map(len, dati)), a.size]; r = a.tobytes(); dati.append(r + b"\0" * (-len(r) % 4))
Q = 32767 / 10  # posizioni a passi di 0,3 mm, entro ±10 m
def gruppo(k, pos, nor, extra, idx=None):
    assert np.abs(pos).max() < 10, 'fuori scala'
    pos = np.round(pos * Q).astype("<i2"); nor = np.round(nor * 127).astype("i1")
    if idx is None:
        tutto = np.hstack([pos, nor.astype("<i2"), extra.astype("<i2")]); _, primo, idx = np.unique(tutto, axis=0, return_index=True, return_inverse=True); idx = idx.reshape(-1)
        ordine = np.argsort(primo); rango = np.empty_like(ordine); rango[ordine] = np.arange(len(ordine)); idx = rango[idx]; primo = primo[ordine]
        pos, nor, extra = pos[primo], nor[primo], extra[primo]
    assert len(pos) < 65536
    metti(k + "P", pos); metti(k + "N", nor); metti(k + "E", extra); metti(k + "I", idx.astype("<u2")); print(k, len(pos), "vertici", len(idx) // 3, "triangoli")
def concorda(a):
    """Verso dei triangoli concorde con le normali: nella pagina il materiale è a due facce."""
    t = a.reshape(-1, 3, 9).copy(); g = np.cross(t[:, 1, :3] - t[:, 0, :3], t[:, 2, :3] - t[:, 0, :3]); r = (g * t[:, :, 3:6].sum(1)).sum(1) < 0
    t[r] = t[r][:, ::-1]; return t.reshape(-1, 9)
for k in ("corpo", "nr", "tr"):
    a = B(o[k], "<f4").reshape(-1, 9); a = concorda(a); gruppo(k, a[:, :3], a[:, 3:6], a[:, 6:].astype("u1")); print("  ", a[:, :3].min(0), a[:, :3].max(0))
sp, sn, su = (B(o[k], "<f4").reshape(-1, n) for k, n in (("sp", 3), ("sn", 3), ("su", 2)))
col = o["seg"] + 1; righe = len(sp) // col; print("pelle", len(sp), righe, col, len(sp) % col)
r = np.arange(0, righe, 2); r = np.append(r, righe - 1) if r[-1] != righe - 1 else r; c = np.arange(0, col, 2)
sel = (r[:, None] * col + c).reshape(-1); nc = len(c); i0 = B(o["si"], "<u4")[:3]
q = np.array([[i * nc + j for j in range(nc - 1)] for i in range(len(r) - 1)]).reshape(-1, 1)
idx = np.hstack([q, q + 1, q + nc, q + 1, q + nc + 1, q + nc])
# la fusoliera deve guardare verso l'esterno, triangoli e normali: al contrario se ne vede l'interno («raggi X»)
p, n = sp[sel], sn[sel]; T = p[idx.reshape(-1, 3)]; fuori = lambda q: q * [0, 1, 1] - [0, 1.5, 0]
if (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) * fuori(T.mean(1))).sum() < 0: idx = idx[:, ::-1]; print("triangoli girati")
if (n * fuori(p)).sum() < 0: n = -n; print("normali girate")
gruppo("pelle", p, n, np.round(su[sel] * 65535).clip(0, 65535).astype("<u2"), idx.reshape(-1))
h = json.dumps(testa).encode(); h += b" " * (-len(h) % 4)
z = gzip.compress(struct.pack("<I", len(h)) + h + b"".join(dati), 9, mtime=0)
(QUI / "uh169d.bin").write_bytes(z); (QUI / "pelle.jpg").write_bytes(base64.b64decode(o["jpg"])); (QUI / "vetri.png").write_bytes(base64.b64decode(o["png"]))
print({f: (QUI / f).stat().st_size // 1024 for f in ("uh169d.bin", "pelle.jpg", "vetri.png")}, "kB", "uv", su.min(0), su.max(0))
