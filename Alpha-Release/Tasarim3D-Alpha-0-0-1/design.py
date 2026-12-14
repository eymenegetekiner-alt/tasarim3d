# 3D Design - run: python design.py
import ctypes as C, json, math, os, re, shutil, struct, sys, time
import numpy as np
import importlib
motor = importlib.import_module("motor-english")
modeller = importlib.import_module("modeller-english")
gl, Tampon = motor.gl, motor.Tampon
globals().update({k: v for k, v in vars(modeller).items() if not k.startswith("_")})

VS = """attribute vec3 p,n,c; uniform mat4 vp,model,isik; varying vec3 N,Cc,W; varying vec4 S;
void main(){vec4 w=model*vec4(p,1.0); W=w.xyz; N=mat3(model)*n; Cc=c; S=isik*w; gl_Position=vp*w;}"""
FS = """varying vec3 N,Cc,W; varying vec4 S; uniform sampler2D golge; uniform vec3 goz; uniform vec4 ton; uniform int desen,golgeli;
void main(){
 vec3 n=normalize(N), L=normalize(vec3(0.45,0.85,0.3)), c=Cc;
 if(desen==1){ float s=floor(W.x/0.22), k=floor((W.z+s*0.53)/1.3), h=fract(sin(s*12.9+k*78.2)*43758.5);
   c*=0.9+h*0.18; if(fract(W.x/0.22)<0.035||fract((W.z+s*0.53)/1.3)<0.006) c*=0.7; }
 if(desen==2){ if(fract(W.x/0.4)<0.03||fract(W.z/0.4)<0.03) c*=0.72; }
 float ay=1.0;
 if(golgeli==1){ vec3 q=S.xyz/S.w*0.5+0.5;
   if(q.x>0.0&&q.x<1.0&&q.y>0.0&&q.y<1.0&&q.z<1.0){ float t=0.0;
     for(int x=-2;x<=2;x++) for(int y=-2;y<=2;y++) t+= texture2D(golge,q.xy+vec2(x,y)/2048.0).r < q.z-0.0025 ? 0.0:1.0;
     ay=t/25.0; } }
 float d=max(dot(n,L),0.0)*ay;
 vec3 ortam=mix(vec3(0.36,0.32,0.30),vec3(0.55,0.60,0.68),n.y*0.5+0.5);
 vec3 v=normalize(goz-W); float par=pow(max(dot(n,normalize(L+v)),0.0),48.0)*0.18*ay;
 vec3 son=c*(ortam+vec3(0.62,0.57,0.50)*d)+par;
 gl_FragColor=vec4(mix(son,ton.rgb,ton.a*0.6), ton.a>0.0?0.6:1.0);
}"""
VS2 = "attribute vec2 p,t; uniform vec4 ekran; varying vec2 T; void main(){T=t; gl_Position=vec4(p.x/ekran.x*2.0-1.0,1.0-p.y/ekran.y*2.0,0,1);}"
FS2 = """varying vec2 T; uniform vec4 r; uniform sampler2D d; uniform int tur; uniform vec3 olcu; uniform vec3 r2;
void main(){
 if(tur==1){ gl_FragColor=vec4(r.rgb, r.a*texture2D(d,T).a); return; }
 if(tur==2){ gl_FragColor=vec4(mix(r.rgb,r2,T.y),1.0); return; }
 vec2 q=abs(T*olcu.xy-olcu.xy*0.5)-(olcu.xy*0.5-olcu.z);
 float m=length(max(q,0.0))-olcu.z; gl_FragColor=vec4(r.rgb, r.a*clamp(0.5-m,0.0,1.0)); }"""

PALET = ["#bf4b43", "#e2734b", "#f0932b", "#eab854", "#f5e04a", "#4f9a58", "#2bb8a5", "#4aa3e0", "#3f6fb5",
         "#7b4fc9", "#e0507a", "#f3a6c0", "#b98555", "#7a4f30", "#f1efea", "#9aa1ab", "#2b2f36", "#101010"]
IZGARA = .1

def onedrive_masaustu():
    kokler = [os.environ.get("OneDrive"), os.path.expandvars(r"%USERPROFILE%\OneDrive") if sys.platform == "win32" else os.path.expanduser("~/OneDrive")]
    for kok in kokler:
        for ad in ("Desktop", "Masaüstü"):
            if kok and os.path.isdir(os.path.join(kok, ad)): return os.path.join(kok, ad)

def masaustu():
    ev = os.environ.get("USERPROFILE") or os.path.expanduser("~")
    yol = os.path.join(ev, "Desktop")
    return yol if os.path.isdir(yol) else onedrive_masaustu() or ev

def kaydet_penceresi(ad):
    """Explorer'ın "Farklı Kaydet" penceresi. Vazgeçilirse None döner.
    Pencere hiç açılamazsa dosya Masaüstüne kaydedilir."""
    klasor = masaustu()
    try:
        import tkinter, tkinter.filedialog
        kok = tkinter.Tk()
        kok.withdraw(); kok.attributes("-topmost", True); kok.update()
        try:
            yol = tkinter.filedialog.asksaveasfilename(parent=kok, title='Where should I save it?', initialdir=klasor,
                initialfile=ad, defaultextension=".stl", filetypes=[('STL - 3D printer', "*.stl"), ('GLB - color model', "*.glb")])
        finally:
            kok.destroy()
        return yol or None
    except Exception as hata:
        print('Could not open the tkinter dialog:', hata)
    if sys.platform == "win32":
        try:
            import base64, subprocess
            t = lambda x: x.replace("'", "''")
            kod = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8;Add-Type -AssemblyName System.Windows.Forms;"
                   "$d=New-Object System.Windows.Forms.SaveFileDialog;$d.InitialDirectory='%s';$d.FileName='%s';"
                   "$d.Filter='STL (*.stl)|*.stl|GLB (*.glb)|*.glb';$o=New-Object System.Windows.Forms.Form;$o.TopMost=$true;"
                   "if($d.ShowDialog($o) -eq 'OK'){$d.FileName}") % (t(klasor), t(ad))
            s = subprocess.run(["powershell", "-NoProfile", "-STA", "-EncodedCommand", base64.b64encode(kod.encode("utf-16-le")).decode()],
                               capture_output=True, creationflags=0x08000000)
            if s.returncode == 0:
                return s.stdout.decode("utf-8", "ignore").strip().lstrip("﻿") or None
        except Exception as hata:
            print('Could not open the PowerShell dialog:', hata)
    yol, n = os.path.join(klasor, ad + ".stl"), 2
    while os.path.exists(yol):
        yol, n = os.path.join(klasor, "%s_%d.stl" % (ad, n)), n + 1
    return yol

def stl_dosyasi(yol, v):
    """v: (n,3,3), mm, y yukarı -> STL'de z yukarı"""
    v = np.stack([v[..., 0], -v[..., 2], v[..., 1]], axis=-1).astype("<f4")
    kayit = np.zeros(len(v), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    kayit["v"] = v
    nrm = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    kayit["n"] = nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
    with open(yol, "wb") as f:
        f.write(b"\0" * 80 + struct.pack("<I", len(v)) + kayit.tobytes())

def glb_dosyasi(yol, d):
    """d: (n,9) = konum (metre), normal, renk"""
    konum = d[:, :3].astype("<f4")
    normal = d[:, 3:6] / np.maximum(np.linalg.norm(d[:, 3:6], axis=1, keepdims=True), 1e-12)
    veri = b"".join(a.tobytes() for a in (konum, normal.astype("<f4"), (d[:, 6:9] ** 2.2).astype("<f4")))
    adet, boy = len(konum), len(konum) * 12
    erisim = [{"bufferView": k, "componentType": 5126, "count": adet, "type": "VEC3"} for k in range(3)]
    erisim[0].update(min=konum.min(0).tolist(), max=konum.max(0).tolist())
    j = json.dumps({"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
                    "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "COLOR_0": 2}, "material": 0}]}],
                    "materials": [{"pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": .7}}],
                    "buffers": [{"byteLength": len(veri)}],
                    "bufferViews": [{"buffer": 0, "byteOffset": k * boy, "byteLength": boy} for k in range(3)],
                    "accessors": erisim}).encode()
    j += b" " * (-len(j) % 4)
    with open(yol, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(veri)))
        f.write(struct.pack("<II", len(j), 0x4E4F534A) + j)
        f.write(struct.pack("<II", len(veri), 0x004E4942) + veri)

def birim(v): return v / np.linalg.norm(v)
def bak(goz, ileri):
    s = birim(np.cross(ileri, [0, 1, 0])); ust = np.cross(s, ileri)
    m = np.eye(4); m[0, :3], m[1, :3], m[2, :3] = s, ust, -ileri
    m[:3, 3] = -m[:3, :3] @ goz
    return m
def perspektif(fov, oran, n, f):
    t = 1 / math.tan(fov / 2); m = np.zeros((4, 4))
    m[0, 0], m[1, 1], m[2, 2], m[2, 3], m[3, 2] = t / oran, t, (f+n)/(n-f), 2*f*n/(n-f), -1
    return m
def dik(b, n, f):
    m = np.eye(4); m[0, 0] = m[1, 1] = 1 / b; m[2, 2] = -2 / (f - n); m[2, 3] = -(f + n) / (f - n)
    return m
def gm(loc, m):
    a = np.ascontiguousarray(m.T, np.float32); gl.UniformMatrix4fv(loc, 1, 0, a.ctypes.data)


class Esya:
    def __init__(self, ad, parcalar, x=0., z=0., rot=0):
        self.ad, self.parcalar, self.x, self.z, self.rot = ad, parcalar, x, z, rot
        v = np.concatenate([p.v.reshape(-1, 3) for p in parcalar])
        self.alt, self.ust = v.min(0), v.max(0)
        self.tamponlar = None
    def model(self):
        a = self.rot * math.pi / 2; c, s = round(math.cos(a)), round(math.sin(a))
        return np.array([[c, 0, s, self.x], [0, 1, 0, 0], [-s, 0, c, self.z], [0, 0, 0, 1.]])
    def sinir(self):
        m = self.model()
        k = np.array([m[:3, :3] @ [x, y, z] + m[:3, 3] for x in (self.alt[0], self.ust[0]) for y in (self.alt[1], self.ust[1]) for z in (self.alt[2], self.ust[2])])
        return k.min(0), k.max(0)
    def yenile(self):
        for t in self.tamponlar or []: t.sil()
        self.tamponlar = None
    def ciz(self):
        if self.tamponlar is None: self.tamponlar = [Tampon(p.veri(), (3, 3, 3)) for p in self.parcalar]
        for t in self.tamponlar: t.ciz()
    def isin(self, o, d):
        """ışın-üçgen kesişimi: (uzaklık, parça, hücre, yerel nokta)"""
        m = self.model(); R = m[:3, :3]
        o, d = R.T @ (o - m[:3, 3]), R.T @ d
        with np.errstate(divide="ignore", invalid="ignore"):
            a, b = (self.alt - o) / d, (self.ust - o) / d
        if np.nanmax(np.minimum(a, b)) > np.nanmin(np.maximum(a, b)): return None
        en = None
        for p in self.parcalar:
            e1, e2 = p.v[:, 1] - p.v[:, 0], p.v[:, 2] - p.v[:, 0]
            h = np.cross(d, e2); det = np.einsum("ij,ij->i", e1, h)
            k = np.abs(det) > 1e-12; inv = np.where(k, 1 / np.where(k, det, 1), 0)
            s = o - p.v[:, 0]; u = np.einsum("ij,ij->i", s, h) * inv
            q = np.cross(s, e1); v = (q @ d) * inv; t = np.einsum("ij,ij->i", e2, q) * inv
            ok = k & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 1e-4)
            if ok.any():
                i = np.flatnonzero(ok)[np.argmin(t[ok])]
                if en is None or t[i] < en[0]: en = (t[i], p, p.hucre[i], o + d * t[i])
        return en


def kesisir(a1, a2, b1, b2):
    return a1[0] < b2[0] - .005 and a2[0] > b1[0] + .005 and a1[2] < b2[2] - .005 and a2[2] > b1[2] + .005


def duz_kutu(a, b):
    """Keskin köşeli hızlı kutu (duvar, zemin): 12 üçgen, (36,6) konum+normal."""
    a, b = np.array(a, float), np.array(b, float)
    return _BIRIM * np.concatenate([b - a, [1, 1, 1]]) + np.concatenate([a, [0, 0, 0]])

def _birim_kutu():
    out = []
    for e in range(3):
        u, w = (e + 1) % 3, (e + 2) % 3
        for s in (0, 1):
            k = []
            for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
                q = [0., 0., 0.]; q[e] = s; q[u] = i; q[w] = j; k.append(q)
            if s == 0: k = k[::-1]
            n = [0, 0, 0]; n[e] = 1 if s else -1
            out += [k[m] + n for m in (0, 1, 2, 0, 2, 3)]
    return np.array(out, float)
_BIRIM = _birim_kutu()

def renkli(a, b, r):
    d = duz_kutu(a, b)
    return np.concatenate([d, np.tile(renk(r), (36, 1))], axis=1)


class Ev:
    """İstenen büyüklükte ev. Odalar ihtiyaç oldukça hesaplanır, bu yüzden sınır yoktur."""
    H, t = 2.6, .12
    OW, D, KD, CW = 4.2, 4.2, 1.6, 1.8      # oda eni, oda derinliği, koridor, ana koridor
    ST = 2 * D + KD
    def __init__(self, oda, salon):
        self.oda, self.salon = oda, salon
        self.toplam = oda + salon + 2
        self.C = (self.toplam + 1) // 2 if self.toplam <= 16 else math.isqrt(self.toplam - 1) + 1
        self.S = (self.toplam + 2 * self.C - 1) // (2 * self.C)
        self.x0, self.x1, self.z0, self.z1 = -self.CW, self.C * self.OW, 0., self.S * self.ST
        self.bas = (-self.CW / 2, self.D + self.KD / 2)

    def tur(self, i):
        if i < self.salon: return 'Living Room'
        if i == self.salon: return 'Kitchen'
        if i == self.salon + 1: return 'Bathroom'
        if i < self.toplam: return 'Room %d' % (i - self.salon - 1)
        return 'Storage'

    def nerede(self, x, z):
        if x < 0: return 'Hallway'
        c, s = int(x // self.OW), int(z // self.ST)
        if not (0 <= c < self.C and 0 <= s < self.S): return 'Hallway'
        zz = z - s * self.ST
        if self.D <= zz <= self.D + self.KD: return 'Hallway'
        return self.tur(s * 2 * self.C + (zz > self.D) * self.C + c)

    def aralik(self, x, z, rx, rz):
        c0, c1 = max(0, int((x - rx) // self.OW)), min(self.C - 1, int((x + rx) // self.OW))
        s0, s1 = max(0, int((z - rz) // self.ST)), min(self.S - 1, int((z + rz) // self.ST))
        if x - rx < 0: c0 = 0
        return range(s0, s1 + 1), range(c0, max(c0, c1) + 1)

    def parcalar(self, seritler, sutunlar):
        """(duvarlar, zeminler, kapılar) - yalnızca istenen bölge"""
        duvar, zemin, kapi = [], [], []
        t, W, D, KD = self.t / 2, self.OW, self.D, self.KD
        def d(ax, az, bx, bz): duvar.append(((ax - t, 0, az - t), (bx + t, self.H, bz + t)))
        for s in seritler:
            z = s * self.ST
            zemin.append((sutunlar.start * W, z + D, sutunlar.stop * W, z + D + KD, "#b88b5c", 1))
            for c in sutunlar:
                x = c * W
                for r in (0, 1):
                    za = z + r * (D + KD)
                    ad = self.tur(s * 2 * self.C + r * self.C + c)
                    islak = ad in ('Kitchen', 'Bathroom')
                    zemin.append((x, za, x + W, za + D, "#d8dde0" if islak else "#a9adb3" if ad == 'Storage' else "#c99a66", 2 if islak else 1))
                    d(x, za, x, za + D)
                    if c == self.C - 1: d(x + W, za, x + W, za + D)
                    if r == 0: d(x, za, x + W, za)
                    elif s == self.S - 1: d(x, za + D, x + W, za + D)
                    kz = za + D if r == 0 else za
                    m = x + W / 2
                    d(x, kz, m - .6, kz); d(m + .6, kz, x + W, kz)
                    kapi.append((m, kz, -1 if r == 0 else 1))   # yön: odanın olduğu taraf
            if sutunlar.stop == self.C: d(self.x1, z + D, self.x1, z + D + KD)
            if sutunlar.start == 0:
                zemin.append((self.x0, z, 0, z + self.ST, "#b88b5c", 1))
                d(self.x0, z, self.x0, z + self.ST)
                if s == 0: d(self.x0, 0, 0, 0)
                if s == self.S - 1: d(self.x0, self.z1, 0, self.z1)
        return duvar, zemin, kapi

    def yakin(self, x, z, r=3.):
        """(çarpışma duvarları, kapı önleri)"""
        duvar, _, kapi = self.parcalar(*self.aralik(x, z, r + self.OW, r + self.ST))
        duvar = [(np.array(a), np.array(b)) for a, b in duvar if a[0] <= x + r and b[0] >= x - r and a[2] <= z + r and b[2] >= z - r]
        onler = [(np.array([m - .55, 0, kz - .65]), np.array([m + .55, 2.1, kz + .65])) for m, kz, _ in kapi if abs(m - x) < r and abs(kz - z) < r]
        return duvar, onler


class Uygulama:
    def __init__(self):
        self.win = motor.pencere_ac('3D Design', 1280, 780)
        self.pr = motor.program(VS, FS, ["p", "n", "c"]); self.pr2 = motor.program(VS2, FS2, ["p", "t"])
        self.u = {k: gl.GetUniformLocation(self.pr, k.encode()) for k in ("vp", "model", "isik", "golge", "goz", "ton", "desen", "golgeli")}
        self.u2 = {k: gl.GetUniformLocation(self.pr2, k.encode()) for k in ("ekran", "r", "r2", "d", "tur", "olcu")}
        self.golge_hazirla()
        self.quad = Tampon(np.zeros((6, 4)), (2, 2))
        self.klasor_sec_acik = False; self.sekme = "Normal"
        self.calis_ = True; self.mx = self.my = 0; self.dugmeler = []; self.panel_alan = []
        self.mesaj, self.mesaj_t = "", 0
        self.ana_menu()

    # ---------- durumlar
    def ana_menu(self):
        self.ekran, self.mod = "menu", None
        self.fare_kilit(False); self.sifirla()
    def sifirla(self):
        for t, _, _ in getattr(self, "sabit", []): t.sil()
        for e in getattr(self, "esyalar", []): e.yenile()
        self.esyalar, self.ev, self.sabit = [], None, []
        self.slotlar, self.aktif, self.secili, self.tasinan = [None] * 9, -1, None, None
        self.gez, self.katalog, self.boya_modu, self.hayalet, self.rot = False, True, False, None, 0
        self.arac, self.renk, self.surukle, self.gecmis = "parca", PALET[0], None, []
        self.px_boy, self.ziplama, self.zip_hiz = 24, 0., 0.
        self.kategori, self.bolge, self.kapi_acik, self.kapilar = 'Living Room', None, {}, []
        self.acik_kapilar = set()
        self.yon, self.egim, self.uzak, self.hedef = .0, 1.0, 14., np.zeros(3)
        self.px, self.pz, self.yaw, self.pitch = 0., 0., 0., 0.
    def bildir(self, m, sure=4):
        self.mesaj, self.mesaj_t = m, time.time() + sure

    def ev_kur(self, oda, salon):
        self.sifirla()
        self.mod, self.ekran = "ev", "oyun"
        ev = self.ev = Ev(oda, salon)
        ic = min(ev.C * ev.OW, 34)
        self.hedef = np.array([(ic - ev.CW) / 2, 0, min(ev.z1, 24) / 2])
        self.uzak = min(60., max(ic + ev.CW, min(ev.z1, 24)) * 1.15)
        self.px, self.pz = ev.bas; self.yaw = math.pi / 2
        self.bildir('Pick an item on the left, click the floor. WASD: move the map · WALK (V): go inside', 8)

    def bolge_guncelle(self):
        """Kameranın çevresindeki duvar, zemin ve kapıları hazırlar."""
        ev = self.ev
        x, z = (self.px, self.pz) if self.gez else (self.hedef[0], self.hedef[2])
        r = 22 if self.gez else max(18, self.uzak * 1.15)
        ser, sut = ev.aralik(round(x / 4) * 4, round(z / 4) * 4, r, r)
        an = (ser.start, ser.stop, sut.start, sut.stop)
        if an == self.bolge: return
        self.bolge = an
        for t, _, _ in self.sabit: t.sil()
        duvar, zemin, kapi = ev.parcalar(ser, sut)
        self.kapilar = kapi
        gruplar = {}
        for x1, z1, x2, z2, rk, desen in zemin:
            gruplar.setdefault((desen, "zemin"), []).append(renkli((x1, -.1, z1), (x2, 0, z2), rk))
        for a, b in duvar:
            gruplar.setdefault((0, "duvar"), []).append(renkli(a, b, "#eee7da"))
            gruplar.setdefault((0, "alcak"), []).append(renkli(a, (b[0], 1.0, b[2]), "#eee7da"))
        for m, kz, _ in kapi:
            gruplar.setdefault((0, "duvar"), []).append(renkli((m - .6, 2.1, kz - .06), (m + .6, ev.H, kz + .06), "#eee7da"))
            for kx in (m - .6, m + .55):
                gruplar.setdefault((0, "duvar"), []).append(renkli((kx, 0, kz - .085), (kx + .05, 2.12, kz + .085), "#f8f5ef"))
                gruplar.setdefault((0, "alcak"), []).append(renkli((kx, 0, kz - .085), (kx + .05, 1.05, kz + .085), "#f8f5ef"))
        if sut.start == 0:   # giriş kapısı
            zc = ev.D + ev.KD / 2
            for tur, h in (("duvar", 2.1), ("alcak", 1.0)):
                for ic in (ev.x0 + .06, ):
                    gruplar.setdefault((0, tur), []).append(renkli((ic, 0, zc - .55), (ic + .04, h, zc + .55), "#5d3a22"))
        xa, xb = (ev.x0 if sut.start == 0 else sut.start * ev.OW), sut.stop * ev.OW
        gruplar[(0, "tavan")] = [renkli((xa, ev.H, ser.start * ev.ST), (xb, ev.H + .05, ser.stop * ev.ST), "#f7f5f0")]
        self.sabit = [(Tampon(np.concatenate(v), (3, 3, 3)), desen, tur) for (desen, tur), v in gruplar.items()]
        # kapı kanadı: menteşe (0,0,0), +x yönünde uzanır
        if not hasattr(self, "kanat"):
            def kanat(h, kulp):
                v = [renkli((0, .01, -.025), (1.08, h, .025), "#9a6438")]
                v += [renkli((.14, y0, -.032), (.94, y1, .032), "#80502c") for y0, y1 in ((.15, min(h - .1, .9)), (1.15, h - .15)) if y1 > y0]
                v.append(renkli((.94, kulp, -.08), (1.02, kulp + .05, .08), "#e8c35a"))
                return Tampon(np.concatenate(v), (3, 3, 3))
            self.kanat = (kanat(2.08, 1.0), kanat(1.0, .75))

    def kapilari_ciz(self):
        kanat = self.kanat[0 if self.gez else 1]
        for m, kz, yon in self.kapilar:
            hedef = 1.45 if (m, kz) in self.acik_kapilar else 0.
            a = self.kapi_acik.get((m, kz), hedef)
            a += (hedef - a) * .15
            self.kapi_acik[m, kz] = a
            a *= -yon          # odanın içine doğru açılır
            c, s_ = math.cos(a), math.sin(a)
            gm(self.u["model"], np.array([[c, 0, s_, m - .54], [0, 1, 0, 0], [-s_, 0, c, kz], [0, 0, 0, 1.]]))
            kanat.ciz()

    def esya_sec(self, ad, kaynak):
        self.sifirla()
        self.mod, self.ekran = "esya", "oyun"
        parcalar = kaynak[ad]()
        tum = np.concatenate([p.v.reshape(-1, 3) for p in parcalar])
        for p in parcalar: p.ince(float(np.ptp(tum, axis=0).max()) / 75)
        e = Esya(ad, parcalar); self.esyalar = [e]
        self.birim_mm = 10. if kaynak is NORMAL else 50.   # STL için: cm -> mm, ya da 1:20 mobilya
        boy = e.ust - e.alt
        self.boyut = float(boy.max())
        self.hedef = (e.alt + e.ust) / 2
        self.uzak, self.egim, self.yon = self.boyut * 2.3, .45, .6
        self.ekran_olcek_mm = 100
        self.bildir('Pick a color and click the object. Drag empty space (or right-drag) to rotate.', 7)

    # ---------- yerleştirme
    def gecerli(self, e):
        a, b = e.sinir(); ev = self.ev; t = ev.t / 2
        if a[0] < ev.x0 + t - .005 or b[0] > ev.x1 - t + .005 or a[2] < ev.z0 + t - .005 or b[2] > ev.z1 - t + .005: return False
        duvar, onler = ev.yakin((a[0] + b[0]) / 2, (a[2] + b[2]) / 2)
        if any(kesisir(a, b, c, d) for c, d in duvar): return False
        dusuk = b[1] < .06   # halı ve paspas
        if not dusuk and any(kesisir(a, b, c, d) and a[1] < d[1] for c, d in onler): return False
        if not dusuk:
            for o in self.esyalar:
                if o is e: continue
                c, d = o.sinir()
                if d[1] >= .06 and kesisir(a, b, c, d) and a[1] < d[1] - .02 and b[1] > c[1] + .02: return False
        return True

    def yerlestir_konum(self, e, x, z):
        ev = self.ev; t = ev.t / 2
        e.x, e.z = round(x / IZGARA) * IZGARA, round(z / IZGARA) * IZGARA
        for _ in range(3):  # evin içinde tut ve duvardan dışarı it
            a, b = e.sinir()
            e.x += max(0, ev.x0 + t - a[0]) - max(0, b[0] - (ev.x1 - t))
            e.z += max(0, ev.z0 + t - a[2]) - max(0, b[2] - (ev.z1 - t))
            a, b = e.sinir()
            for c, d in ev.yakin((a[0] + b[0]) / 2, (a[2] + b[2]) / 2)[0]:
                if kesisir(a, b, c, d):
                    itme = [(c[0] - b[0], 0), (d[0] - a[0], 0), (0, c[2] - b[2]), (0, d[2] - a[2])]
                    dx, dz = min(itme, key=lambda q: abs(q[0]) + abs(q[1]))
                    e.x += dx; e.z += dz; a, b = e.sinir()

    # ---------- kamera
    def boyutlar(self):
        w, h, dw, dh = C.c_int(), C.c_int(), C.c_int(), C.c_int()
        motor.SDL.SDL_GetWindowSize(self.win, C.byref(w), C.byref(h))
        motor.SDL.SDL_GL_GetDrawableSize(self.win, C.byref(dw), C.byref(dh))
        self.W, self.Hh, self.DW, self.DH = dw.value, dh.value, dw.value, dh.value
        self.oranx = dw.value / max(1, w.value)
        self.s = max(.75, min(self.DW / 1280, self.DH / 780))  # arayüz ölçeği

    def kamera(self):
        if self.gez:
            goz = np.array([self.px, 1.55 + self.ziplama, self.pz])
            ileri = np.array([math.sin(self.yaw) * math.cos(self.pitch), math.sin(self.pitch), -math.cos(self.yaw) * math.cos(self.pitch)])
            fov = 1.2
        else:
            ileri = np.array([math.sin(self.yon) * math.cos(self.egim), -math.sin(self.egim), -math.cos(self.yon) * math.cos(self.egim)])
            goz = self.hedef - ileri * self.uzak; fov = .8
        return goz, ileri, fov

    def isin(self, mx=None, my=None):
        goz, ileri, fov = self.kamera()
        if mx is None: mx, my = self.W / 2, self.Hh / 2
        s = birim(np.cross(ileri, [0, 1, 0])); ust = np.cross(s, ileri); t = math.tan(fov / 2)
        x = (mx / self.W * 2 - 1) * t * self.W / self.Hh; y = (1 - my / self.Hh * 2) * t
        return goz, birim(ileri + s * x + ust * y)

    def bul(self, o, d):
        en = None
        for e in self.esyalar:
            h = e.isin(o, d)
            if h and (en is None or h[0] < en[1][0]): en = (e, h)
        return en

    def duvar_uzakligi(self, o, d):
        en = 1e9
        for a, b in self.ev.yakin(o[0], o[2], 4.5)[0]:
            with np.errstate(divide="ignore", invalid="ignore"):
                t1, t2 = (a - o) / d, (b - o) / d
            g, c = np.nanmax(np.minimum(t1, t2)), np.nanmin(np.maximum(t1, t2))
            if 0 < g <= c: en = min(en, g)
        return en

    def hayalet_guncelle(self):
        ad = self.tasinan.ad if self.tasinan else (self.slotlar[self.aktif] if self.aktif >= 0 else None)
        if self.mod != "ev" or not ad or (not self.gez and self.ustunde_panel()):
            self.hayalet = None; return
        if not self.hayalet or self.hayalet.ad != ad or (self.tasinan and self.hayalet.parcalar is not self.tasinan.parcalar):
            self.hayalet = Esya(ad, self.tasinan.parcalar if self.tasinan else EV[ad]())
        o, d = self.isin() if self.gez else self.isin(self.mx, self.my)
        t = -o[1] / d[1] if d[1] < -1e-3 else 1e9
        if self.gez:
            t = min(t, self.duvar_uzakligi(o, d), 3.5)
        if t > 1e8: self.hayalet = None; return
        q = o + d * t
        self.hayalet.rot = self.rot
        self.yerlestir_konum(self.hayalet, q[0], q[2])

    # ---------- eylemler
    def koy(self):
        h = self.hayalet
        if not h: return
        if not self.gecerli(h):
            self.bildir("It doesn't fit here (wall, doorway or another item)", 2); return
        if self.tasinan:
            e = self.tasinan; e.x, e.z, e.rot = h.x, h.z, h.rot; self.tasinan = None
        else:
            e = Esya(h.ad, h.parcalar, h.x, h.z, h.rot); self.aktif = -1 if not self.gez else self.aktif
        self.esyalar.append(e); self.secili = None if self.gez else e
        self.hayalet = None

    def tut(self, e):
        self.esyalar.remove(e); self.tasinan, self.rot, self.secili = e, e.rot, None

    def sil(self):
        if self.tasinan: self.tasinan = None
        elif self.gez:
            h = self.bul(*self.isin())
            if h: self.esyalar.remove(h[0])
        elif self.secili in self.esyalar:
            self.esyalar.remove(self.secili); self.secili = None
        self.hayalet = None

    def dondur(self):
        self.rot = (self.rot + 1) % 4
        e = self.secili
        if e and not self.tasinan and self.aktif < 0:
            eski = (e.x, e.z, e.rot); e.rot = (e.rot + 1) % 4
            self.yerlestir_konum(e, e.x, e.z)
            if not self.gecerli(e): e.x, e.z, e.rot = eski; self.bildir("It doesn't fit when rotated", 2)

    def slot_sec(self, i):
        if self.tasinan: return
        self.aktif = -1 if self.aktif == i else i
        self.secili, self.boya_modu = None, False

    def katalogdan(self, ad):
        if ad in self.slotlar: i = self.slotlar.index(ad)
        elif None in self.slotlar: i = self.slotlar.index(None)
        else: i = max(0, self.aktif)
        self.slotlar[i] = ad; self.aktif = -1; self.slot_sec(i)
        if self.gez: self.katalog = False; self.fare_kilit(True)

    def gez_degistir(self):
        self.gez = not self.gez
        self.secili, self.surukle = None, None
        self.katalog = not self.gez
        self.fare_kilit(self.gez)
        if self.gez:
            if self.ev.nerede(self.px, self.pz) in KATEGORI: self.kategori = self.ev.nerede(self.px, self.pz)
            if self.carpar(self.px, self.pz): self.px, self.pz = self.ev.bas

    def fare_kilit(self, ac):
        self.kilit = ac
        motor.SDL.SDL_SetRelativeMouseMode(1 if ac else 0)

    def boya(self, mx, my, basla=True):
        h = self.bul(*(self.isin(mx, my) if mx is not None else self.isin()))
        if not h: return False
        e, (_, p, hucre, q) = h
        if basla:
            self.gecmis.append((e, [x.renkler.copy() for x in e.parcalar])); del self.gecmis[:-30]
        r = renk(self.renk)
        if self.arac == "parca": p.renkler[:] = r
        elif self.arac == "hepsi":
            for x in e.parcalar: x.renkler[:] = r
        elif self.arac in ("firca", "sprey"):
            goz, _, fov = self.kamera()
            o, d = self.isin(mx, my)
            yaricap = self.px_boy * self.s / self.Hh * 2 * math.tan(fov / 2) * np.linalg.norm(goz - (e.model()[:3, :3] @ q + e.model()[:3, 3]))
            bakis = e.model()[:3, :3].T @ d
            for x in e.parcalar:
                uzaklik = np.linalg.norm(x.merkez - q, axis=1)
                sec = (uzaklik < yaricap) & (x.n.sum(axis=1) @ bakis < 0)
                if self.arac == "sprey":   # ortası yoğun, kenarı seyrek noktalar
                    sec &= np.random.random(len(sec)) < .16 * np.clip(1 - (uzaklik / yaricap) ** 2, 0, 1)
                x.renkler[x.hucre[sec]] = r
            if self.arac == "firca": p.renkler[hucre] = r
        else:
            boy = float((e.ust - e.alt).max())
            for x in e.parcalar:
                m = x.merkez - e.alt + 1e-4
                if self.arac == "dama": sec = np.floor(m / (boy / 8)).sum(1) % 2 == 0
                elif self.arac == "serit": sec = np.floor(m[:, 1] / (boy / 12)) % 2 == 0
                else:
                    a = boy / 6; sec = np.linalg.norm(m - (np.floor(m / a) + .5) * a, axis=1) < a * .48
                x.renkler[x.hucre[sec]] = r
        e.yenile()
        return True

    def geri_al(self):
        if self.gecmis:
            e, eski = self.gecmis.pop()
            for p, r in zip(e.parcalar, eski): p.renkler = r
            e.yenile()

    # ---------- indirme
    def ucgenler(self, cati=False, mm=True):
        """(STL için üçgenler (mm), GLB için (n,9) (metre))"""
        if self.mod == "esya":
            e = self.esyalar[0]; kat = self.birim_mm * self.ekran_olcek_mm / 100
            taban = np.array([0, e.alt[1], 0])
            stl = (np.concatenate([p.v0 for p in e.parcalar]) - taban) * kat
            d = np.concatenate([p.veri() for p in e.parcalar]).astype(float)
            d[:, :3] = (d[:, :3] - taban) * kat / 1000
            return stl, d
        ev = self.ev
        duvar, zemin, kapi = ev.parcalar(range(ev.S), range(ev.C))
        liste = [renkli((x1, -.15, z1), (x2, 0, z2), r) for x1, z1, x2, z2, r, _ in zemin]
        liste.append(renkli((ev.x0 - .06, -.2, -.06), (ev.x1 + .06, -.1, ev.z1 + .06), "#8d8f94"))
        liste += [renkli(a, b, "#eee7da") for a, b in duvar]
        for m, kz, yon in kapi:   # pervazlar ve açık kapı kanadı
            liste.append(renkli((m - .6, 2.1, kz - .06), (m + .6, ev.H, kz + .06), "#eee7da"))
            liste.append(renkli((m - .6, 0, kz), (m - .54, 2.08, kz + yon * 1.1), "#8a5a34"))
        if cati:
            liste.append(renkli((ev.x0 - .2, ev.H, -.2), (ev.x1 + .2, ev.H + .15, ev.z1 + .2), "#b5523f"))
        for e in self.esyalar:
            mm4 = e.model()
            for p in e.parcalar:
                d = p.veri().astype(float)
                d[:, :3] = d[:, :3] @ mm4[:3, :3].T + mm4[:3, 3]
                d[:, 3:6] = d[:, 3:6] @ mm4[:3, :3].T
                liste.append(d)
        d = np.concatenate(liste)
        return d[:, :3].reshape(-1, 3, 3) * 20, d     # ev STL ölçeği 1:50

    def yaz_dosya(self, yol, cati=False):
        kok, uz = os.path.splitext(yol)
        if uz.lower() not in (".stl", ".glb"): kok, uz = yol, ".stl"
        stl, d = self.ucgenler(cati)
        yollar = [kok + ".glb"]
        glb_dosyasi(yollar[0], d)
        if uz.lower() == ".stl":
            yollar.insert(0, kok + uz); stl_dosyasi(yollar[0], stl)
        return yollar

    def indir(self, cati=False):
        if self.mod == "ev" and self.ev.toplam > 3000:
            self.ekran = "oyun"; self.bildir('This house is too big to download (3000 rooms max)'); return
        ad = 'MyHouse' if self.mod == "ev" else self.esyalar[0].ad.replace(" ", "_")
        self.ekran = "oyun"
        try:
            yol = kaydet_penceresi(ad)
            if not yol: return
            yollar = self.yaz_dosya(yol, cati)
            od = onedrive_masaustu()
            ek = ""
            if od and os.path.normcase(os.path.abspath(od)) != os.path.normcase(os.path.dirname(os.path.abspath(yollar[0]))):
                for y in yollar: shutil.copy2(y, od)
                ek = ' + OneDrive copy'
            self.bildir('Saved: ' + yollar[0] + ' (color .glb next to it)' + ek, 9)
        except Exception as h:
            self.bildir('Could not save: %s' % h, 9)

    def indir_tikla(self):
        if self.mod == "ev":
            self.fare_kilit(False); self.ekran = "cati"
        else:
            self.indir()

    def boyut_degistir(self):
        self.ekran_olcek_mm = {60: 100, 100: 150, 150: 60}[self.ekran_olcek_mm]
        boy = (self.esyalar[0].ust - self.esyalar[0].alt) * self.birim_mm * self.ekran_olcek_mm / 100
        self.bildir('Print size: %.0f x %.0f x %.0f mm' % (boy[0], boy[2], boy[1]))

    # ---------- çizim: 3D
    def golge_hazirla(self):
        self.gdoku = motor.doku(2048, 2048, None, 0x81A6, 0x1902, 0x1405, 0x2600)
        self.fbo = motor.yeni_id(gl.GenFramebuffers)
        gl.BindFramebuffer(0x8D40, self.fbo)
        gl.FramebufferTexture2D(0x8D40, 0x8D00, 0x0DE1, self.gdoku, 0)
        gl.DrawBuffer(0); gl.ReadBuffer(0)
        self.golge_var = gl.CheckFramebufferStatus(0x8D40) == 0x8CD5
        gl.BindFramebuffer(0x8D40, 0); gl.DrawBuffer(0x0405); gl.ReadBuffer(0x0405)

    def sahne(self, golge_gecisi):
        u = self.u; birimm = np.eye(4)
        gm(u["model"], birimm); gl.Uniform4f(u["ton"], 0, 0, 0, 0)
        for t, desen, tur in (self.sabit if self.mod == "ev" else []):
            if tur == "duvar" and not self.gez: continue
            if tur == "alcak" and self.gez: continue
            if tur == "tavan" and (not self.gez or golge_gecisi): continue
            gl.Uniform1i(u["desen"], desen); t.ciz()
        gl.Uniform1i(u["desen"], 0)
        if self.mod == "ev":
            self.kapilari_ciz()
        for e in self.esyalar:
            gm(u["model"], e.model())
            if e is self.secili and self.mod == "ev": gl.Uniform4f(u["ton"], 1, .85, .2, .45)
            e.ciz(); gl.Uniform4f(u["ton"], 0, 0, 0, 0)

    def ciz_3d(self):
        u = self.u; gl.UseProgram(self.pr); gl.Enable(0x0B71); gl.Disable(0x0BE2)
        L = birim(np.array([.45, .85, .3]))
        if self.mod == "ev":
            self.bolge_guncelle()
            b = 16. if self.gez else min(40., max(10., self.uzak * .65))
            mrk = np.array([self.px, 0, self.pz]) if self.gez else self.hedef
        else: b, mrk = self.boyut * 1.3, self.hedef
        isik = dik(b, .1 * b, 6 * b) @ bak(mrk + L * b * 3, -L)
        if self.golge_var:
            gl.BindFramebuffer(0x8D40, self.fbo); gl.Viewport(0, 0, 2048, 2048); gl.Clear(0x100)
            gm(u["vp"], isik); gm(u["isik"], isik); gl.Uniform1i(u["golgeli"], 0)
            gl.ActiveTexture(0x84C0); gl.BindTexture(0x0DE1, 0)
            self.sahne(True)
            gl.BindFramebuffer(0x8D40, 0)
        gl.Viewport(0, 0, self.DW, self.DH); gl.Clear(0x100)
        goz, ileri, fov = self.kamera()
        n = .05 if self.gez else self.uzak * .02
        gm(u["vp"], perspektif(fov, self.DW / self.DH, n, self.uzak * 4 + 60) @ bak(goz, ileri)); gm(u["isik"], isik)
        gl.Uniform3f(u["goz"], *goz); gl.Uniform1i(u["golge"], 0); gl.Uniform1i(u["golgeli"], int(self.golge_var))
        gl.ActiveTexture(0x84C0); gl.BindTexture(0x0DE1, self.gdoku)
        self.sahne(False)
        if self.mod == "esya":
            if not hasattr(self, "tabla") or self.tabla_boy != self.boyut:
                self.tabla_boy = self.boyut; c = self.esyalar[0]
                p = kutu(self.hedef[0], c.alt[1] - self.boyut * .04, self.hedef[2], self.boyut * 1.9, self.boyut * .038, self.boyut * 1.9, "#d9dee8", self.boyut * .015)
                self.tabla = Tampon(p.veri(), (3, 3, 3))
            gm(u["model"], np.eye(4)); self.tabla.ciz()
        h = self.hayalet
        if h:
            gl.Enable(0x0BE2); gl.BlendFunc(0x302, 0x303)
            ok = self.gecerli(h)
            gl.Uniform4f(u["ton"], *((.2, 1, .35) if ok else (1, .15, .15)), .8); gm(u["model"], h.model()); h.ciz()

    # ---------- çizim: arayüz
    def dortgen(self, x, y, w, h, uv=(0, 0, 1, 1)):
        a, b, c, d = uv
        v = np.array([[x, y, a, b], [x+w, y, c, b], [x+w, y+h, c, d], [x, y, a, b], [x+w, y+h, c, d], [x, y+h, a, d]], np.float32)
        gl.BindBuffer(0x8892, self.quad.id); gl.BufferData(0x8892, v.nbytes, v.ctypes.data, 0x88E0); self.quad.ciz()

    def kare(self, x, y, w, h, r, alfa=1., yuv=10):
        u = self.u2; c = renk(r)
        gl.Uniform1i(u["tur"], 0); gl.Uniform4f(u["r"], *c, alfa); gl.Uniform3f(u["olcu"], w, h, min(yuv * self.s, w / 2, h / 2))
        self.dortgen(x, y, w, h)

    def yaz(self, metin, x, y, boy=17, r="#ffffff", orta=False, kalin=False):
        t, w, h = motor.yazi_dokusu(metin, max(8, int(boy * self.s)), kalin)
        u = self.u2; gl.Uniform1i(u["tur"], 1); gl.Uniform4f(u["r"], *renk(r), 1)
        gl.BindTexture(0x0DE1, t)
        if orta: x, y = x - w / 2, y - h / 2
        self.dortgen(int(x), int(y), w, h)
        return w

    def dugme(self, x, y, w, h, metin, is_, secili=False, boy=16, r=None, kalin=False):
        ust = x <= self.mx < x + w and y <= self.my < y + h
        zemin = r or ("#ff8a1f" if secili else "#46608f" if ust else "#2b3854")
        if r and (secili or ust): self.kare(x - 3, y - 3, w + 6, h + 6, "#ffffff")
        self.kare(x, y, w, h, zemin)
        if metin: self.yaz(metin, x + w / 2, y + h / 2, boy, orta=True, kalin=kalin)
        self.dugmeler.append((x, y, w, h, is_))

    def panel(self, x, y, w, h):
        self.kare(x, y, w, h, "#131a2b", .9, 16); self.panel_alan.append((x, y, w, h))

    def ustunde_panel(self):
        return any(x <= self.mx < x + w and y <= self.my < y + h for x, y, w, h in self.panel_alan)

    def arayuz(self):
        u = self.u2; gl.UseProgram(self.pr2); gl.Disable(0x0B71); gl.Enable(0x0BE2); gl.BlendFunc(0x302, 0x303)
        gl.Uniform4f(u["ekran"], self.DW, self.DH, 0, 0); gl.Uniform1i(u["d"], 0); gl.ActiveTexture(0x84C0)
        self.dugmeler, self.panel_alan = [], []
        s, W, H = self.s, self.W, self.Hh
        if self.ekran == "menu":
            self.yaz('What do you want to model?', W/2, H*.24, 46, orta=True, kalin=True)
            for k, (b1, b2, is_) in enumerate((('Object for 3D Printing', 'Paint, add patterns, download STL', lambda: setattr(self, "ekran", "liste")),
                                              ('House Design', 'Build, furnish and walk through it', self.ev_sor))):
                x, y, w, h = W/2 + (-340 + k * 360) * s, H * .4, 320 * s, 190 * s
                self.dugme(x, y, w, h, "", is_)
                self.yaz(b1, x + w/2, y + h*.4, 26, orta=True, kalin=True); self.yaz(b2, x + w/2, y + h*.65, 16, "#c8d4ee", orta=True)
        elif self.ekran == "evsor":
            self.yaz('What kind of house do you want?', W/2, H*.2, 40, orta=True, kalin=True)
            self.yaz('Type rooms x living rooms (e.g. 4x1 or 1000x1000). No limit.', W/2, H*.29, 18, "#c8d4ee", orta=True)
            self.kare(W/2 - 170*s, H*.35, 340*s, 56*s, "#ffffff")
            self.yaz(self.girdi + "|", W/2, H*.35 + 28*s, 28, "#111111", orta=True)
            for k, t in enumerate(("2x1", "4x1", "10x2", "100x10")):
                self.dugme(W/2 + (-226 + k*115)*s, H*.47, 105*s, 48*s, t, lambda t=t: self.evi_yap(t), boy=20)
            self.dugme(W/2 - 110*s, H*.59, 220*s, 56*s, 'Build House', lambda: self.evi_yap(self.girdi), True, 22, kalin=True)
            self.dugme(W/2 - 60*s, H*.70, 120*s, 40*s, 'Back', self.ana_menu)
        elif self.ekran == "liste":
            self.yaz('Which object do you want?', W/2, 50*s, 34, orta=True, kalin=True)
            sekmeler = ["Normal"] + list(KATEGORI)
            for k, ad in enumerate(sekmeler):
                self.dugme(W/2 + (k - len(sekmeler)/2)*150*s + 5*s, 100*s, 140*s, 40*s, ad, lambda ad=ad: setattr(self, "sekme", ad), self.sekme == ad)
            kaynak = NORMAL if self.sekme == "Normal" else EV
            for k, ad in enumerate(NORMAL if self.sekme == "Normal" else KATEGORI[self.sekme]):
                self.dugme(W/2 + (k % 5 - 2.5)*190*s + 5*s, (170 + (k // 5)*60)*s, 180*s, 50*s, ad, lambda ad=ad, kaynak=kaynak: self.esya_sec(ad, kaynak))
            self.dugme(W/2 - 60*s, H - 60*s, 120*s, 40*s, 'Back', self.ana_menu)
        elif self.ekran == "cati":
            self.panel(W/2 - 300*s, H/2 - 170*s, 600*s, 340*s)
            self.yaz('Add a roof?', W/2, H/2 - 125*s, 32, orta=True, kalin=True)
            self.dugme(W/2 - 260*s, H/2 - 80*s, 520*s, 70*s, 'No roof (Recommended, default)', lambda: self.indir(False), True, 22, kalin=True)
            self.dugme(W/2 - 260*s, H/2 + 5*s, 520*s, 70*s, 'With roof (Not recommended! Hides the inside)', lambda: self.indir(True), boy=20)
            self.yaz('Enter = No roof', W/2, H/2 + 100*s, 14, "#c8d4ee", orta=True)
            self.dugme(W/2 - 60*s, H/2 + 120*s, 120*s, 36*s, 'Cancel', lambda: setattr(self, "ekran", "oyun"))
        else:
            self.arayuz_oyun()
        if time.time() < self.mesaj_t:
            w = motor.yazi_dokusu(self.mesaj, max(8, int(16 * s)), False)[1]
            self.kare(W/2 - w/2 - 14, 72*s, w + 28, 34*s, "#000000", .7, 17); self.yaz(self.mesaj, W/2, 89*s, 16, orta=True)

    def palet(self, x, y):
        s = self.s
        y -= 84*s
        self.panel(x, y, 236*s, 384*s)
        for k, c in enumerate(PALET):
            self.dugme(x + (12 + (k % 6)*36)*s, y + (12 + (k // 6)*36)*s, 30*s, 30*s, "", lambda c=c: setattr(self, "renk", c), self.renk == c, r=c)
        for k, (a, ad) in enumerate((("parca", 'Paint part'), ("hepsi", 'Paint all'), ("firca", 'Brush'), ("sprey", 'Spray'), ("dama", 'Checkers'), ("serit", 'Stripes'), ("nokta", 'Polka dots'))):
            self.dugme(x + (10 + (k % 2)*111)*s, y + (120 + (k // 2)*40)*s, 105*s, 34*s, ad, lambda a=a: setattr(self, "arac", a), self.arac == a, 14)
        self.yaz('Brush / spray size: %d px' % self.px_boy, x + 12*s, y + 282*s, 14)
        self.kaydirici = (x + 16*s, 204*s)
        self.kare(x + 16*s, y + 312*s, 204*s, 8*s, "#46608f", 1, 4)
        kx = x + 16*s + (self.px_boy - 4) / 116 * 204*s
        self.kare(kx - 9*s, y + 307*s, 18*s, 18*s, "#ff8a1f", 1, 9)
        def tut():
            self.surukle = ["px", None]; self.px_ayarla()
        self.dugmeler.append((x + 6*s, y + 300*s, 224*s, 30*s, tut))
        self.dugme(x + 10*s, y + 340*s, 216*s, 34*s, 'Undo (Ctrl+Z)', self.geri_al, boy=14)

    def px_ayarla(self):
        x, w = self.kaydirici
        self.px_boy = int(round(4 + max(0, min(1, (self.mx - x) / w)) * 116))

    def arayuz_oyun(self):
        s, W, H = self.s, self.W, self.Hh
        self.panel(10*s, 10*s, W - 20*s, 56*s)
        self.dugme(18*s, 18*s, 90*s, 40*s, 'Menu', self.ana_menu)
        self.yaz('House Design' if self.mod == "ev" else self.esyalar[0].ad, 122*s, 24*s, 20, kalin=True)
        if self.mod == "esya":
            self.dugme(W - 180*s, 18*s, 160*s, 40*s, "DOWNLOAD", self.indir_tikla, True, kalin=True)
            self.dugme(W - 500*s, 18*s, 150*s, 40*s, 'Size: %s' % {60: 'Small', 100: "Normal", 150: 'Large'}[self.ekran_olcek_mm], self.boyut_degistir)
            self.dugme(W - 340*s, 18*s, 150*s, 40*s, 'Pick Object', lambda: setattr(self, "ekran", "liste"))
            self.palet(W - 246*s, H - 310*s)
            if self.arac in ("firca", "sprey") and not self.ustunde_panel():
                r = self.px_boy * s
                self.kare(self.mx - r, self.my - r, 2*r, 2*r, self.renk, .28, 999)
            return
        self.dugme(W - 660*s, 18*s, 140*s, 40*s, "DOWNLOAD", self.indir_tikla, kalin=True)
        self.dugme(W - 150*s, 18*s, 130*s, 40*s, 'EXIT (V)' if self.gez else 'WALK (V)', self.gez_degistir, True, 18, kalin=True)
        self.dugme(W - 260*s, 18*s, 100*s, 40*s, 'Delete (Del)', self.sil)
        self.dugme(W - 390*s, 18*s, 120*s, 40*s, 'Rotate (R)', self.dondur)
        self.dugme(W - 510*s, 18*s, 110*s, 40*s, 'Paint (B)', lambda: setattr(self, "boya_modu", not self.boya_modu) or setattr(self, "aktif", -1), self.boya_modu)
        oda = self.ev.nerede(self.px, self.pz) if self.gez else None
        if self.katalog:
            adlar = KATEGORI[self.kategori]
            satir = (len(adlar) + 1) // 2
            yuk = min(40*s, (H - 310*s) / max(satir, 1))
            self.panel(10*s, 74*s, 290*s, yuk * satir + 118*s)
            for k, ad in enumerate(KATEGORI):
                self.dugme(18*s + (k % 2)*138*s, 82*s + (k // 2)*32*s, 134*s, 28*s, ad, lambda ad=ad: setattr(self, "kategori", ad), self.kategori == ad, 13, kalin=True)
            for k, ad in enumerate(adlar):
                self.dugme(18*s + (k % 2)*138*s, 184*s + (k // 2)*yuk, 134*s, yuk - 4*s, ad, lambda ad=ad: self.katalogdan(ad), boy=13)
        if self.gez:
            self.yaz('You are in: ' + oda, W/2, 140*s, 18, "#ffffff", orta=True, kalin=True)
        else:
            self.etiketler()
        bw = 82*s; x0 = W/2 - bw*4.5
        self.panel(x0 - 8*s, H - 84*s, bw*9 + 12*s, 74*s)
        for k, ad in enumerate(self.slotlar):
            x = x0 + k*bw
            self.dugme(x, H - 76*s, bw - 4*s, 58*s, "", lambda k=k: self.slot_sec(k), self.aktif == k)
            self.yaz(str(k + 1), x + bw/2 - 2, H - 62*s, 15, orta=True, kalin=True)
            if ad: self.yaz(ad, x + bw/2 - 2, H - 36*s, 11, orta=True)
        if self.boya_modu: self.palet(W - 246*s, H - 394*s)
        if self.gez:
            self.kare(W/2 - 4*s, H/2 - 4*s, 8*s, 8*s, "#ffffff", .9, 4)
            k = self.bakilan_kapi()
            if k:
                yazi = '%s door  [E]' % ('Close' if k in self.acik_kapilar else 'Open')
                self.kare(W/2 - 110*s, H/2 + 30*s, 220*s, 44*s, "#000000", .72, 22)
                self.yaz(yazi, W/2, H/2 + 52*s, 21, orta=True, kalin=True)
            ipucu = 'WASD walk · Space jump · Left click place · Right click delete · E door/move · R rotate · 1-9 / wheel item · Tab list · V exit'
            w = motor.yazi_dokusu(ipucu, max(8, int(14*s)), False)[1]
            self.kare(W/2 - w/2 - 12, H - 120*s, w + 24, 28*s, "#000000", .55, 14); self.yaz(ipucu, W/2, H - 106*s, 14, orta=True)

    def etiketler(self):
        """Üstten bakışta oda adları."""
        ev = self.ev
        if self.uzak > 45: return
        goz, ileri, fov = self.kamera()
        vp = perspektif(fov, self.DW / self.DH, .5, 500) @ bak(goz, ileri)
        ser, sut = ev.aralik(self.hedef[0], self.hedef[2], self.uzak * .6, self.uzak * .5)
        for sr in ser:
            for c in sut:
                for r in (0, 1):
                    q = vp @ [(c + .5) * ev.OW, 0, sr * ev.ST + r * (ev.D + ev.KD) + ev.D / 2, 1]
                    if q[3] <= 0: continue
                    x, y = (q[0]/q[3] + 1) / 2 * self.W, (1 - q[1]/q[3]) / 2 * self.Hh
                    if 0 < x < self.W and 90*self.s < y < self.Hh - 100*self.s and not any(a <= x < a + w and b <= y < b + h for a, b, w, h in self.panel_alan):
                        self.yaz(ev.tur(sr * 2 * ev.C + r * ev.C + c), x, y, 14, "#1b2338", orta=True, kalin=True)

    def ev_sor(self):
        self.ekran, self.girdi, self.ilk_yazi = "evsor", "2x1", True
    def evi_yap(self, t):
        m = re.match(r"^\s*(\d+)\s*[xX+*×]\s*(\d+)\s*$", t)
        if m and int(m[1]) >= 1 and int(m[2]) >= 1: self.ev_kur(int(m[1]), int(m[2]))
        else: self.bildir('Example: 2x1, 4x1, 1000x1000')

    def kare_ciz(self):
        self.boyutlar()
        gl.BindFramebuffer(0x8D40, 0); gl.Viewport(0, 0, self.DW, self.DH)
        gl.ClearColor(.55, .74, .92, 1); gl.Clear(0x4100)
        gl.UseProgram(self.pr2); gl.Disable(0x0B71)
        ust, alt = ("#6fa8e0", "#dcecf8") if self.ekran == "oyun" else ("#101a33", "#2a3f6e")
        gl.Uniform4f(self.u2["ekran"], self.DW, self.DH, 0, 0); gl.Uniform1i(self.u2["tur"], 2)
        gl.Uniform4f(self.u2["r"], *renk(ust), 1); gl.Uniform3f(self.u2["r2"], *renk(alt))
        self.dortgen(0, 0, self.DW, self.DH)
        if self.ekran in ("oyun", "cati"):
            self.hayalet_guncelle(); self.ciz_3d()
        self.arayuz()

    # ---------- girdiler
    def tikla_arayuz(self):
        for x, y, w, h, is_ in reversed(self.dugmeler):
            if x <= self.mx < x + w and y <= self.my < y + h:
                is_(); return True
        return self.ustunde_panel()

    def fare_bas(self, tus):
        if self.gez and self.kilit:
            if tus == 1:
                if self.boya_modu: self.boya(None, None)
                elif self.hayalet: self.koy()
                else:
                    h = self.bul(*self.isin())
                    if h: self.tut(h[0])
            elif tus == 3: self.sil()
            return
        if tus == 1 and self.tikla_arayuz(): return
        if self.ekran != "oyun": return
        if self.gez: self.katalog = False; self.fare_kilit(True); return
        if tus != 1: self.surukle = ["don", None]; return
        if self.mod == "esya" or self.boya_modu:
            boyandi = self.boya(self.mx, self.my)
            self.surukle = ["boya" if boyandi else "don", None]; return
        if self.hayalet: self.koy(); return
        h = self.bul(*self.isin(self.mx, self.my))
        if h:
            self.secili, self.rot = h[0], h[0].rot
            self.surukle = ["esya", (h[0], self.mx, self.my)]
        else:
            self.secili = None; self.surukle = ["don", None]

    def fare_birak(self):
        if self.surukle and self.surukle[0] == "tasi": self.koy_veya_geri()
        self.surukle = None

    def koy_veya_geri(self):
        e = self.tasinan
        if not e: return
        if self.hayalet and self.gecerli(self.hayalet): self.koy()
        else:
            self.tasinan = None; self.esyalar.append(e); self.secili = e; self.hayalet = None
            self.bildir("It doesn't fit there, moved back", 2)

    def fare_oynat(self, dx, dy):
        if self.gez and self.kilit:
            self.yaw += dx * .0028; self.pitch = max(-1.3, min(1.3, self.pitch - dy * .0028)); return
        if not self.surukle: return
        tur, veri = self.surukle
        if tur == "don":
            self.yon -= dx * .007; self.egim = max(.1, min(1.5, self.egim + dy * .006))
        elif tur == "boya" and self.arac == "firca": self.boya(self.mx, self.my, False)
        elif tur == "px": self.px_ayarla()
        elif tur == "esya" and math.hypot(self.mx - veri[1], self.my - veri[2]) > 8:
            self.tut(veri[0]); self.surukle = ["tasi", None]

    def tekerlek(self, y):
        if self.gez:
            dolu = [i for i, a in enumerate(self.slotlar) if a]
            if dolu and not self.tasinan:
                secenek = [-1] + dolu
                self.aktif = secenek[(secenek.index(self.aktif if self.aktif in secenek else -1) - y) % len(secenek)]
        elif self.ekran == "oyun":
            alt, ust = (3, 45) if self.mod == "ev" else (self.boyut * .8, self.boyut * 6)
            self.uzak = max(alt, min(ust, self.uzak * (.88 if y > 0 else 1.13)))

    def tus(self, sc, ctrl):
        if self.ekran == "evsor":
            if sc == 42: self.girdi, self.ilk_yazi = self.girdi[:-1], False
            elif sc in (40, 88): self.evi_yap(self.girdi)
            elif sc == 41: self.ana_menu()
            return
        if self.ekran == "cati":
            if sc in (40, 88): self.indir(False)
            elif sc == 41: self.ekran = "oyun"
            return
        if self.ekran != "oyun":
            if sc == 41: self.ekran = "menu"
            return
        if ctrl and sc == 29: self.geri_al(); return
        if self.mod != "ev": return
        if 30 <= sc <= 38: self.slot_sec(sc - 30)
        elif sc == 21: self.dondur()
        elif sc in (76, 42): self.sil()
        elif sc == 25: self.gez_degistir()
        elif sc == 44 and self.gez and self.ziplama == 0: self.zip_hiz = 3.6
        elif sc == 5: self.boya_modu = not self.boya_modu; self.aktif = -1
        elif sc == 43 and self.gez:
            self.katalog = not self.katalog; self.fare_kilit(not self.katalog)
            oda = self.ev.nerede(self.px, self.pz)
            if self.katalog: self.kategori = 'Bedroom' if oda.startswith('Room') else oda if oda in KATEGORI else 'Other' if oda != 'Living Room' else 'Living Room'
        elif sc == 8 and self.gez:
            k = self.bakilan_kapi()
            if k: self.kapi_degistir(k)
            elif self.tasinan: self.koy()
            else:
                h = self.bul(*self.isin())
                if h: self.aktif = -1; self.tut(h[0])
        elif sc == 41:
            if self.tasinan: self.koy_veya_geri()
            elif self.gez and self.kilit: self.fare_kilit(False); self.katalog = True
            elif self.gez: self.gez_degistir()
            else: self.aktif, self.secili = -1, None

    def bakilan_kapi(self):
        """Yakınında ve önünde olduğun kapı: (orta x, z) ya da None."""
        sn, cs = math.sin(self.yaw), math.cos(self.yaw)
        en = None
        for m, kz, _ in self.kapilar:
            dx, dz = m - self.px, kz - self.pz
            u = math.hypot(dx, dz)
            if u < 1.8 and (u < .8 or (dx * sn - dz * cs) / u > .5) and (en is None or u < en[0]): en = (u, (m, kz))
        return en and en[1]

    def kapi_kutusu(self, m, kz):
        return np.array([m - .6, 0, kz - .06]), np.array([m + .6, 2.1, kz + .06])

    def kapi_degistir(self, k):
        if k in self.acik_kapilar:
            a, b = self.kapi_kutusu(*k)
            r = .22   # eşiğin üstündeyken kapanmasın
            if kesisir(np.array([self.px - r, 0, self.pz - r]), np.array([self.px + r, 1.7, self.pz + r]), a, b):
                self.bildir('Step back from the door a little', 2); return
            self.acik_kapilar.remove(k)
        else:
            self.acik_kapilar.add(k)

    def carpar(self, x, z):
        r = .2
        a, b = np.array([x - r, 0, z - r]), np.array([x + r, 0, z + r])
        if any(kesisir(a, b, c, d) for c, d in self.ev.yakin(x, z, 1.5)[0]): return True
        for m, kz, _ in self.kapilar:
            if (m, kz) not in self.acik_kapilar and abs(m - x) < 1 and abs(kz - z) < 1 and kesisir(a, b, *self.kapi_kutusu(m, kz)): return True
        for e in self.esyalar:
            c, d = e.sinir()
            if d[1] > .2 and c[1] < 1.3 and kesisir(a, b, c, d): return True
        return False

    def yuru(self, dt, basili):
        if self.ziplama or self.zip_hiz:
            self.zip_hiz -= 11 * dt
            self.ziplama += self.zip_hiz * dt
            if self.ziplama <= 0: self.ziplama = self.zip_hiz = 0.
        ileri = bool(basili[26] or basili[82]) - bool(basili[22] or basili[81])
        yan = bool(basili[7] or basili[79]) - bool(basili[4] or basili[80])
        if not (ileri or yan): return
        hiz = (4.2 if basili[225] else 2.6) * dt / math.hypot(ileri, yan)
        sn, cs = math.sin(self.yaw), math.cos(self.yaw)
        dx, dz = (sn * ileri + cs * yan) * hiz, (-cs * ileri + sn * yan) * hiz
        sikisik = self.carpar(self.px, self.pz)
        t = self.ev.t + .1
        if sikisik or not self.carpar(self.px + dx, self.pz): self.px = max(self.ev.x0 + t, min(self.ev.x1 - t, self.px + dx))
        if sikisik or not self.carpar(self.px, self.pz + dz): self.pz = max(self.ev.z0 + t, min(self.ev.z1 - t, self.pz + dz))

    def kaydir(self, dt, basili):
        """Üstten bakışta WASD ile evde gezin (büyük evler için)."""
        ileri = bool(basili[26] or basili[82]) - bool(basili[22] or basili[81])
        yan = bool(basili[7] or basili[79]) - bool(basili[4] or basili[80])
        if not (ileri or yan): return
        hiz = self.uzak * .9 * dt
        sn, cs = math.sin(self.yon), math.cos(self.yon)
        ev = self.ev
        self.hedef[0] = max(ev.x0, min(ev.x1, self.hedef[0] + (sn * ileri + cs * yan) * hiz))
        self.hedef[2] = max(ev.z0, min(ev.z1, self.hedef[2] + (-cs * ileri + sn * yan) * hiz))

    def olaylar(self):
        ev = (C.c_uint8 * 64)()
        while motor.SDL.SDL_PollEvent(ev):
            b = bytes(ev); tur = struct.unpack_from("<I", b)[0]
            if tur == 0x100: self.calis_ = False
            elif tur == 0x200 and b[12] == 13:  # pencere odağı gitti
                self.surukle = None
                if self.kilit: self.fare_kilit(False); self.katalog = True
            elif tur == 0x300:
                sc = struct.unpack_from("<i", b, 16)[0]; mod = struct.unpack_from("<H", b, 24)[0]
                if not b[13]: self.tus(sc, bool(mod & 0xC0))
            elif tur == 0x303 and self.ekran == "evsor":
                t = b[12:44].split(b"\0")[0].decode("utf-8", "ignore")
                if re.match(r"^[0-9xX+*]+$", t):
                    self.girdi = (("" if self.ilk_yazi else self.girdi) + t)[-25:]
                    self.ilk_yazi = False
            elif tur == 0x400:
                x, y, dx, dy = struct.unpack_from("<iiii", b, 20)
                self.mx, self.my = x * self.oranx, y * self.oranx; self.fare_oynat(dx, dy)
            elif tur in (0x401, 0x402):
                x, y = struct.unpack_from("<ii", b, 20)
                if not self.kilit: self.mx, self.my = x * self.oranx, y * self.oranx
                if tur == 0x401: self.fare_bas(b[16])
                else: self.fare_birak()
            elif tur == 0x403: self.tekerlek(struct.unpack_from("<i", b, 20)[0])

    def calis(self):
        son = time.time()
        while self.calis_:
            self.boyutlar(); self.olaylar()
            simdi = time.time(); dt = min(.05, simdi - son); son = simdi
            if self.ekran == "oyun" and self.gez:
                self.yuru(dt, motor.SDL.SDL_GetKeyboardState(None))   # tuş takılmaz
            elif self.ekran == "oyun" and self.mod == "ev":
                self.kaydir(dt, motor.SDL.SDL_GetKeyboardState(None))
            if self.ekran == "oyun" and self.arac == "sprey" and self.surukle and self.surukle[0] == "boya":
                self.boya(self.mx, self.my, False)   # basılı tuttukça püskürt
            self.kare_ciz()
            motor.SDL.SDL_GL_SwapWindow(self.win)
            motor.SDL.SDL_Delay(5)
        motor.SDL.SDL_Quit()


if __name__ == "__main__":
    Uygulama().calis()
