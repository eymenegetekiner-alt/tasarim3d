import numpy as np

# Tüm modeller: her parça = (köşeler (n,3,3), normaller (n,3,3), hücre no (n,), renk)

def renk(h): return np.array([int(h[i:i+2], 16) / 255 for i in (1, 3, 5)], np.float32)

class Parca:
    def __init__(self, v, n, hucre, r):
        v, n, hucre = np.asarray(v, float), np.asarray(n, float), np.asarray(hucre)
        alan = np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1)
        k = alan > 1e-12
        self.v, self.n = v[k], n[k]
        self.v0 = self.v
        _, self.hucre = np.unique(hucre[k], return_inverse=True)
        self.renkler = np.tile(renk(r), (self.hucre.max() + 1, 1))
        self.merkez = self.v.mean(axis=1)
    def ince(self, sinir):
        """Boya ve sprey için üçgenleri küçültür; her küçük üçgen ayrı boyanır."""
        v, n, h = self.v, self.n, self.hucre
        for _ in range(5):
            buyuk = np.linalg.norm(v - np.roll(v, 1, axis=1), axis=2).max(axis=1) > sinir
            if not buyuk.any(): break
            def bol(t):
                a, b, c = t[:, 0], t[:, 1], t[:, 2]
                ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
                return np.concatenate([np.stack(q, 1) for q in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
            v = np.concatenate([v[~buyuk], bol(v[buyuk])])
            n = np.concatenate([n[~buyuk], bol(n[buyuk])])
            h = np.concatenate([h[~buyuk], np.tile(h[buyuk], 4)])
        self.renkler = self.renkler[h]
        self.v, self.n, self.hucre = v, n, np.arange(len(v))
        self.merkez = v.mean(axis=1)
    def veri(self):
        r = np.repeat(self.renkler[self.hucre][:, None, :], 3, axis=1)
        return np.concatenate([self.v, self.n, r], axis=2).reshape(-1, 9).astype(np.float32)

def _disari(v, n):
    # üçgen sırasını normallerle aynı yöne çevir (STL için gerekli)
    ters = np.einsum("ij,ij->i", np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), n.sum(axis=1)) < 0
    v[ters], n[ters] = v[ters][:, [0, 2, 1]], n[ters][:, [0, 2, 1]]
    return v, n

def _izgara(P, N, r):
    """P,N: (a,b,3) nokta ve normal ızgarası"""
    v, n, h = [], [], []
    a, b = P.shape[:2]
    for i in range(a - 1):
        for j in range(b - 1):
            for t in (((i, j), (i+1, j), (i+1, j+1)), ((i, j), (i+1, j+1), (i, j+1))):
                v.append([P[k] for k in t]); n.append([N[k] for k in t]); h.append(i * b + j)
    return v, n, h

def _birlestir(listeler, r):
    v, n, h, kay = [], [], [], 0
    for lv, ln, lh in listeler:
        if not lh: continue
        v += lv; n += ln; h += [x + kay for x in lh]; kay += max(lh) + 1
    v, n = _disari(np.array(v, float), np.array(n, float))
    return Parca(v, n, h, r)

def kutu(x, y, z, w, h, d, r, yuv=None, hucre=None):
    """y = alt kenar. Kenarları yuvarlatılmış kutu."""
    boy = np.array([w, h, d]) / 2
    yuv = min(boy.min() * .9, max(w, h, d) * .025) if yuv is None else min(yuv, boy.min() * .99)
    hucre = hucre or max(w, h, d) / 16
    def adimlar(e):
        ic = boy[e] - yuv
        orta = np.linspace(-ic, ic, max(2, int(np.ceil(2 * ic / hucre)) + 1))
        return np.concatenate([[-boy[e], -ic - yuv * .5], orta, [ic + yuv * .5, boy[e]]])
    mrk = np.array([x, y + h / 2, z])
    yuzler = []
    for e in range(3):
        a, b = [k for k in range(3) if k != e]
        for yon in (-1, 1):
            A, B = np.meshgrid(adimlar(a), adimlar(b), indexing="ij")
            P = np.zeros(A.shape + (3,)); P[..., e] = yon * boy[e]; P[..., a] = A; P[..., b] = B
            ic = np.clip(P, -(boy - yuv), boy - yuv)
            N = P - ic; N /= np.linalg.norm(N, axis=2, keepdims=True)
            yuzler.append(_izgara(ic + N * yuv + mrk, N, r))
    return _birlestir(yuzler, r)

def donel(profil, r, x=0, y=0, z=0, dilim=56, adim=None):
    """Kapalı (yarıçap, yükseklik) profilini döndürür: vazo, bardak, silindir..."""
    pr = [np.array(q, float) for q in profil]
    adim = adim or max(np.ptp([q[0] for q in pr]), np.ptp([q[1] for q in pr])) / 26
    alan = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pr, pr[1:] + pr[:1]))
    isaret = 1 if alan > 0 else -1
    aci = np.linspace(0, 2 * np.pi, dilim + 1)
    seritler = []
    for a, b in zip(pr, pr[1:] + pr[:1]):
        t = b - a; uz = np.linalg.norm(t)
        if uz < 1e-9 or (a[0] < 1e-9 and b[0] < 1e-9): continue
        nr, ny = isaret * t[1] / uz, -isaret * t[0] / uz
        s = np.linspace(0, 1, max(1, int(np.ceil(uz / adim))) + 1)[:, None]
        q = a + s * t
        P = np.stack([q[:, 0:1] * np.cos(aci) + x, np.repeat(q[:, 1:2] + y, len(aci), 1), q[:, 0:1] * np.sin(aci) + z], 2)
        N = np.stack([np.tile(nr * np.cos(aci), (len(q), 1)), np.full((len(q), len(aci)), ny), np.tile(nr * np.sin(aci), (len(q), 1))], 2)
        seritler.append(_izgara(P, N, r))
    return _birlestir(seritler, r)

def silindir(x, y, z, cap, h, r, ust=None):
    a, b = cap / 2, (cap if ust is None else ust) / 2
    return donel([(0, 0), (a, 0), (b, h), (0, h)], r, x, y, z, dilim=32)

def kure(x, y, z, cap, r):
    k = cap / 2
    return donel([(k * np.sin(t), k - k * np.cos(t)) for t in np.linspace(0, np.pi, 15)], r, x, y - k, z, dilim=28, adim=k)

def cokgen(noktalar, kalinlik, r, y=0):
    """Merkeze göre yıldız biçimli çokgeni (x,z) yukarı doğru uzatır."""
    q = np.array(noktalar, float)
    boy = np.ptp(q, axis=0).max()
    kenar = []
    for a, b in zip(q, np.roll(q, -1, axis=0)):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / (boy / 24))))
        kenar += [a + (b - a) * k / n for k in range(n)]
    kenar = np.array(kenar + kenar[:1])
    halka = np.linspace(0, 1, 12)[:, None, None]
    P2 = kenar[None] * halka
    listeler = []
    for yy, ny in ((y, -1), (y + kalinlik, 1)):
        P = np.stack([P2[..., 0], np.full(P2.shape[:2], yy), P2[..., 1]], 2)
        N = np.zeros_like(P); N[..., 1] = ny
        listeler.append(_izgara(P, N, r))
    alan = np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])
    for a, b in zip(kenar[:-1], kenar[1:]):
        t = b - a; nn = np.array([t[1], -t[0]]) * np.sign(alan); nn = nn / np.linalg.norm(nn)
        yk = np.linspace(y, y + kalinlik, 4)
        P = np.array([[[a[0], h, a[1]] for h in yk], [[b[0], h, b[1]] for h in yk]])
        N = np.zeros_like(P); N[..., 0] = nn[0]; N[..., 2] = nn[1]
        listeler.append(_izgara(P, N, r))
    return _birlestir(listeler, r)

def boru(merkez, yaricap, kalin, a0, a1, r, duzlem="xy"):
    """Halkanın bir bölümü (kupa kulpu, anahtarlık deliği). Uçları kapalı."""
    aci = np.linspace(a0, a1, 40); t = np.linspace(0, 2 * np.pi, 17)
    A, T = np.meshgrid(aci, t, indexing="ij")
    def yer(v3):  # xy düzleminde üretip gerekirse yatır
        return v3 if duzlem == "xy" else v3[..., [0, 2, 1]]
    ana = np.stack([np.cos(A), np.sin(A), 0 * A], 2)
    N = ana * np.cos(T)[..., None] + np.array([0, 0, 1.]) * np.sin(T)[..., None]
    P = ana * yaricap + N * kalin
    listeler = [_izgara(yer(P) + merkez, yer(N), r)]
    if abs(a1 - a0) < 2 * np.pi - 1e-6:
        for uc, yon in ((0, -1), (-1, 1)):
            a = aci[uc]
            mrk = np.array([np.cos(a), np.sin(a), 0]) * yaricap
            Pk = np.stack([np.tile(mrk, (len(t), 1)), P[uc]])
            Nk = np.tile(np.array([-np.sin(a), np.cos(a), 0]) * yon, (2, len(t), 1))
            listeler.append(_izgara(yer(Pk) + merkez, yer(Nk), r))
    return _birlestir(listeler, r)

# ---------- ev eşyaları (metre). Ön yüz +z. Ayrıntılar yüzeyden en az 1 cm dışarıda.
A, K, B, G, S = "#b98555", "#7a4f30", "#f1efea", "#9aa1ab", "#2b2f36"
M, Y, R, T = "#3f6fb5", "#4f9a58", "#bf4b43", "#eab854"
CAM, SU, KROM = "#35506e", "#8fd0ea", "#c9d0d8"

def ayaklar(w, d, h, r, c=.07, y=0):
    return [silindir(i * (w/2 - c), y, j * (d/2 - c), c, h, r) for i in (-1, 1) for j in (-1, 1)]

def on(x, y, z, w, h, r, k=.02):
    """Ön yüze yapışık levha (kapak, cam, ekran); z = gövdenin ön yüzü."""
    return kutu(x, y, z + k/2 - .004, w, h, k, r, .006)

def yuvarlak(x, y, z, cap, r, k=.02):
    """Ön yüzde duran disk (çamaşır makinesi camı, düğme)."""
    p = donel([(0, 0), (cap/2, 0), (cap/2, k), (0, k)], r, dilim=32)
    for v in (p.v, p.n):
        yy, zz = v[..., 1].copy(), v[..., 2].copy(); v[..., 1], v[..., 2] = -zz, yy
    p.v += [x, y, z - .004]; p.merkez = p.v.mean(axis=1); p.v0 = p.v
    return p

def govde(w, h, d, r, y=0): return kutu(0, y, 0, w, h, d, r, .025)

def koltuk(w, r, x=0, z=0):
    ic = w - .4
    p = [kutu(x, .08, z, w, .28, .85, r, .06), kutu(x, .36, z - .31, w, .55, .22, r, .09)]
    p += [silindir(x + i * (w/2 - .08), 0, z + j * .33, .07, .09, K) for i in (-1, 1) for j in (-1, 1)]
    p += [kutu(x + s * (w/2 - .1), .36, z + .08, .2, .28, .68, r, .09) for s in (-1, 1)]
    n = 1 if ic < .8 else 2 if ic < 1.3 else 3
    p += [kutu(x - ic/2 + ic/n*(k + .5), .36, z + .08, ic/n - .02, .14, .64, r, .06) for k in range(n)]
    return p

def yatak(w, r, y=0):
    yast = [-w/4, w/4] if w > 1.2 else [0]
    return [kutu(0, y + .1, 0, w, .22, 2.1, K), kutu(0, y + .32, .03, w - .08, .2, 1.96, B, .08),
            kutu(0, y + .1, -1.06, w + .06, .85, .1, K), kutu(0, y + .45, .38, w - .04, .11, 1.25, r, .05),
            *[kutu(x, y + .5, -.7, min(.6, w - .25), .14, .38, "#ffffff", .07) for x in yast]]

def masa(w, d, h, r=A): return [*ayaklar(w, d, h, K), kutu(0, h, 0, w, .06, d, r)]

def sandalye(x=0, z=0, r=A):
    return [*[silindir(x + i * .18, 0, z + j * .18, .05, .45, K) for i in (-1, 1) for j in (-1, 1)],
            kutu(x, .45, z, .45, .06, .45, r), kutu(x, .66, z - .2, .45, .34, .045, r),
            *[kutu(x + i * .18, .5, z - .2, .045, .2, .045, K) for i in (-1, 1)]]

def cekmece(w, h, d, adet, r=A):
    a = (h - .1) / adet
    p = [*ayaklar(w, d, .1, K, .06), govde(w, h - .1, d, r, .1)]
    for k in range(adet):
        y = .1 + k * a
        p += [on(0, y + .015, d/2, w - .06, a - .03, K, .015), kutu(0, y + a/2, d/2 + .025, .16, .025, .025, KROM)]
    return p

def kapakli(w, h, d, adet, r=A, y=0, kulp=True):
    a = w / adet
    p = [kutu(0, y, -.015, w, h, d - .03, K, .02)]
    for k in range(adet):
        x = -w/2 + a * (k + .5)
        p.append(kutu(x, y + .02, d/2 - .02, a - .015, h - .04, .025, r, .008))
        if kulp: p.append(silindir(x + (a/2 - .06) * (-1 if k % 2 else 1), y + h/2 - .09, d/2 + .008, .03, .18, KROM))
    return p

def raflar(w, h, d, n, r=K, dolu=True):
    p = [kutu(s * (w/2 - .025), 0, 0, .05, h, d, r) for s in (-1, 1)]
    for k in range(n):
        y = k * (h - .05) / (n - 1)
        p.append(kutu(0, y, 0, w, .05, d, r))
        if dolu and k < n - 1:
            x, j = -w/2 + .12, 0
            while x < w/2 - .2:
                bh = .2 + .04 * ((k + j) % 3)
                p.append(kutu(x, y + .05, 0, .06, bh, d * .65, (R, M, Y, T, B)[(k + j) % 5])); x += .08; j += 1
    return p

def ocak_ust(y, w=.65):
    p = [kutu(0, y, 0, w, .025, .6, S, .006)]
    for i in (-1, 1):
        for j in (-1, 1):
            p += [silindir(i * .16, y + .02, j * .13, .2, .015, G), silindir(i * .16, y + .033, j * .13, .11, .015, S)]
    return p

def beyaz_esya(r=B):
    return [kutu(0, 0, 0, .6, .85, .58, r, .03), yuvarlak(0, .38, .29, .44, KROM, .035), yuvarlak(0, .38, .325, .33, CAM, .015),
            yuvarlak(.02, .36, .34, .13, SU, .006), on(0, .68, .29, .56, .14, "#d5dae0"), on(-.16, .715, .308, .18, .07, B),
            yuvarlak(.07, .75, .308, .08, S, .03), on(.19, .725, .308, .12, .05, "#43d17a", .012)]

def saksi(): return [silindir(0, 0, 0, .26, .34, R, .38), silindir(0, .3, 0, .06, .4, K),
                     kure(0, .82, 0, .48, Y), kure(.17, .7, .05, .3, "#5fae66"), kure(-.14, .72, -.08, .32, "#3f8a4a")]

EV = {}
KATEGORI = {}
def ekle(kat, ad, fn):
    EV[ad] = fn; KATEGORI.setdefault(kat, []).append(ad)

# Salon
ekle('Living Room', 'Sofa', lambda: koltuk(2.0, M))
ekle('Living Room', 'Armchair', lambda: koltuk(.95, R))
ekle('Living Room', 'Corner Sofa', lambda: [*koltuk(2.4, "#6b7f8f"), kutu(.8, .08, .9, .8, .28, 1.0, "#6b7f8f", .06), kutu(.8, .36, .9, .76, .14, .96, "#7d93a5", .06)])
ekle('Living Room', 'Wingback Chair', lambda: [*koltuk(.85, "#2f8f83"), kutu(0, .7, -.33, .72, .42, .18, "#2f8f83", .09)])
ekle('Living Room', 'Ottoman', lambda: [silindir(0, 0, 0, .5, .06, K), silindir(0, .05, 0, .6, .34, T), kutu(0, .36, 0, .42, .08, .42, T, .04)])
ekle('Living Room', 'Coffee Table', lambda: [*masa(.9, .55, .38), kutu(0, .15, 0, .74, .03, .4, K)])
ekle('Living Room', 'TV Stand', lambda: [*ayaklar(1.6, .45, .1, S), govde(1.6, .35, .45, K, .1), kutu(0, .45, 0, .34, .03, .2, S),
    kutu(0, .48, 0, .07, .14, .04, S), kutu(0, .6, 0, 1.3, .75, .05, S, .012), on(0, .63, .025, 1.24, .69, CAM, .012),
    on(-.39, .15, .225, .7, .25, A), on(.39, .15, .225, .7, .25, A)])
ekle('Living Room', 'Bookcase', lambda: raflar(1.0, 1.8, .34, 5))
ekle('Living Room', 'Display Cabinet', lambda: [*kapakli(1.0, .7, .45, 2), *[kutu(s * .47, .7, -.05, .05, 1.1, .34, K) for s in (-1, 1)],
    kutu(0, .7, -.2, .94, 1.1, .03, K), *[kutu(0, y, -.05, .98, .035, .34, K) for y in (1.1, 1.45, 1.8)],
    *[silindir(x, y, -.03, .11, .17, c, .15) for y in (.7, 1.13, 1.48) for x, c in ((-.3, SU), (0, B), (.3, T))]])
ekle('Living Room', 'Fireplace', lambda: [kutu(0, 0, 0, 1.4, .1, .55, G), govde(1.2, 1.0, .4, "#a0523d", .1), kutu(0, 1.1, 0, 1.42, .09, .52, B),
    on(0, .15, .2, .7, .65, S), *[silindir(x, .2, .23, c, h, col, .01) for x, c, h, col in ((-.14, .18, .3, "#f0932b"), (.04, .2, .42, "#f5e04a"), (.18, .14, .26, "#e2734b"))],
    kutu(0, 1.19, -.06, .5, .9, .3, "#a0523d")])
ekle('Living Room', 'Rug', lambda: [kutu(0, 0, 0, 2, .015, 1.4, R, .006), kutu(0, .012, 0, 1.6, .007, 1.05, T, .003)])
ekle('Living Room', 'Floor Lamp', lambda: [silindir(0, 0, 0, .3, .035, S), silindir(0, .03, 0, .035, 1.4, G), donel([(.2, 0), (.215, 0), (.135, .3), (.12, .3)], T, 0, 1.36, 0)])
ekle('Living Room', 'Potted Plant', saksi)
ekle('Living Room', 'Dining Table', lambda: [*masa(1.5, .9, .72), silindir(0, .78, 0, .28, .09, B, .34), kure(-.05, .9, 0, .09, R), kure(.06, .9, .02, .09, T)])
ekle('Living Room', 'Chair', lambda: sandalye())
ekle('Living Room', 'Piano', lambda: [govde(1.4, 1.2, .35, S), kutu(0, .7, .28, 1.4, .1, .24, S), kutu(0, .79, .3, 1.28, .03, .18, "#ffffff", .004),
    *[kutu(-.58 + .09 * k, .815, .26, .035, .02, .1, S, .003) for k in range(14)], *ayaklar(1.4, .7, .72, S)[1::2]])
ekle('Living Room', 'Fan', lambda: [silindir(0, 0, 0, .4, .05, S), silindir(0, .04, 0, .05, 1.1, G), yuvarlak(0, 1.3, 0, .12, S, .1),
    boru(np.array([0, 1.3, .09]), .24, .012, 0, 2*np.pi, KROM), *[kutu(x, y, .08, w, h, .015, M, .006) for x, y, w, h in ((0, 1.3, .1, .2), (-.14, 1.2, .2, .09), (.04, 1.27, .2, .09))]])
ekle('Living Room', 'Air Conditioner', lambda: [govde(.45, 1.75, .35, B), *[on(0, 1.25 + .07 * k, .175, .36, .03, G) for k in range(5)], on(0, 1.05, .175, .18, .09, CAM)])
ekle('Living Room', 'Aquarium', lambda: [*kapakli(1.0, .7, .45, 2), kutu(0, .7, 0, .95, .06, .42, S), kutu(0, .76, 0, .9, .5, .38, SU), kutu(0, 1.26, 0, .95, .06, .42, S),
    *[kure(x, y, .2, .09, c) for x, y, c in ((-.2, .95, "#f0932b"), (.15, 1.1, R), (.28, .9, T))]])
ekle('Living Room', 'Grandfather Clock', lambda: [govde(.45, 1.9, .3, K), yuvarlak(0, 1.6, .15, .3, B), on(0, 1.6, .17, .02, .12, S, .012),
    on(.04, 1.59, .17, .09, .02, S, .012), on(0, .4, .15, .22, .8, CAM), yuvarlak(0, .65, .17, .13, T)])

# Yatak odası
ekle('Bedroom', 'Double Bed', lambda: yatak(1.6, M))
ekle('Bedroom', 'Single Bed', lambda: yatak(1.0, Y))
ekle('Bedroom', 'Bunk Bed', lambda: [*yatak(1.0, R), *yatak(1.0, M, 1.0), *[kutu(i * .5, 0, j * 1.03, .08, 1.75, .08, K) for i in (-1, 1) for j in (-1, 1)],
    *[kutu(.55, .25 + .28 * k, .75, .05, .05, .35, A) for k in range(5)]])
ekle('Bedroom', 'Crib', lambda: [*ayaklar(.7, 1.2, .35, K), kutu(0, .35, 0, .7, .12, 1.2, A), kutu(0, .46, 0, .62, .1, 1.1, SU, .04),
    *[kutu(i * .33, .45, -.55 + .157 * k, .035, .42, .035, B) for i in (-1, 1) for k in range(8)], *[kutu(i * .33, .86, 0, .05, .05, 1.2, K) for i in (-1, 1)],
    *[kutu(0, .45, j * .58, .7, .46, .04, K) for j in (-1, 1)]])
ekle('Bedroom', 'Nightstand', lambda: cekmece(.5, .55, .45, 2))
ekle('Bedroom', 'Dresser', lambda: cekmece(1.1, .9, .48, 3, B))
ekle('Bedroom', 'Wardrobe', lambda: kapakli(1.2, 2.0, .6, 2))
ekle('Bedroom', 'Sliding Wardrobe', lambda: [*kapakli(1.8, 2.1, .65, 3, B, kulp=False), on(0, .1, .328, .5, 1.9, "#bcd6e6")])
ekle('Bedroom', 'Vanity Table', lambda: [*masa(1.0, .45, .72, B), kutu(0, .78, -.18, .62, .7, .05, K), on(0, .82, -.155, .54, .62, SU),
    *[silindir(x, .78, .05, .06, h, c) for x, h, c in ((-.3, .14, R), (-.2, .1, T), (.3, .12, "#e0507a"))]])
ekle('Bedroom', 'Desk', lambda: [*masa(1.3, .65, .72), kutu(.42, .1, 0, .38, .62, .58, B), *[on(.42, .14 + .19 * k, .29, .32, .16, A) for k in range(3)]])
ekle('Bedroom', 'Computer', lambda: [*masa(1.2, .65, .72, B), kutu(0, .78, -.16, .22, .02, .16, S), kutu(0, .8, -.18, .05, .14, .04, S),
    kutu(0, .9, -.18, .7, .42, .04, S, .01), on(0, .92, -.16, .66, .38, "#4aa3e0", .012), kutu(-.04, .78, .12, .44, .025, .15, S, .006),
    kutu(.3, .78, .12, .07, .035, .11, S, .015), kutu(.45, .78, -.1, .18, .4, .4, S), on(.45, 1.05, .1, .1, .03, "#43d17a")])
ekle('Bedroom', 'Office Chair', lambda: [*[kutu(0, .03, 0, w, .05, d, S) for w, d in ((.6, .07), (.07, .6))],
    *[kure(x, .03, z, .06, G) for x, z in ((.3, 0), (-.3, 0), (0, .3), (0, -.3))], silindir(0, .06, 0, .08, .38, KROM),
    kutu(0, .44, 0, .5, .09, .48, S, .04), kutu(0, .6, -.23, .46, .6, .08, S, .04)])
ekle('Bedroom', 'Tall Mirror', lambda: [kutu(0, 0, 0, .55, .05, .35, K), kutu(0, .05, 0, .6, 1.65, .07, K), on(0, .1, .035, .52, 1.55, SU)])
ekle('Bedroom', 'Coat Stand', lambda: [silindir(0, 0, 0, .45, .04, K), silindir(0, .03, 0, .05, 1.7, K), kure(0, 1.76, 0, .09, K),
    *[kutu(x, 1.55, z, w, .035, d, K) for x, z, w, d in ((0, 0, .4, .035), (0, 0, .035, .4))], kutu(.19, .95, 0, .08, .65, .26, R, .03)])

# Mutfak
ekle('Kitchen', 'Fridge', lambda: [govde(.75, 1.85, .68, KROM), on(0, 1.22, .34, .71, .59, B), on(0, .05, .34, .71, 1.14, B),
    silindir(.27, 1.3, .39, .035, .35, G), silindir(.27, .65, .39, .035, .45, G), on(-.15, 1.45, .36, .18, .22, CAM)])
ekle('Kitchen', 'Stove', lambda: [govde(.65, .86, .6, G), *ocak_ust(.86), *[yuvarlak(-.22 + .146 * k, .76, .3, .065, S, .035) for k in range(4)],
    on(0, .1, .3, .55, .55, KROM), on(0, .18, .315, .43, .32, S), kutu(0, .6, .345, .48, .03, .03, S)])
ekle('Kitchen', 'Oven', lambda: [*kapakli(.65, .7, .6, 1, B, kulp=False), govde(.65, .62, .6, S, .7), on(0, .75, .3, .55, .36, CAM),
    kutu(0, 1.15, .33, .48, .03, .03, KROM), *[yuvarlak(x, 1.24, .3, .06, KROM, .03) for x in (-.2, -.1)], on(.14, 1.21, .3, .2, .07, "#43d17a"),
    kutu(0, 1.32, 0, .67, .05, .62, A)])
ekle('Kitchen', 'Microwave', lambda: [*kapakli(.7, .8, .5, 2, B), kutu(0, .8, 0, .76, .05, .55, S), govde(.55, .32, .4, KROM, .85),
    on(-.07, .89, .2, .36, .24, CAM), on(.19, .89, .2, .11, .24, S), yuvarlak(.19, .93, .215, .05, KROM)])
ekle('Kitchen', 'Dishwasher', lambda: [govde(.6, .85, .6, B), on(0, .08, .3, .55, .6, KROM), on(0, .7, .3, .55, .13, S), kutu(0, .63, .345, .42, .03, .03, G),
    on(-.14, .74, .32, .16, .05, "#43d17a", .012), *[yuvarlak(x, .765, .32, .04, B, .02) for x in (.08, .16)]])
ekle('Kitchen', 'Counter', lambda: [*kapakli(1.6, .86, .6, 3, A), kutu(0, .86, 0, 1.66, .05, .66, S), silindir(-.45, .91, -.1, .14, .2, B),
    kutu(.4, .91, 0, .4, .025, .28, K), kure(.35, .97, 0, .09, R), kure(.47, .96, .03, .08, Y)])
ekle('Kitchen', 'Kitchen Sink', lambda: [*kapakli(1.0, .86, .6, 2, B), *[kutu(x, .86, 0, w, .05, .66, S) for x, w in ((-.36, .34), (.36, .34))],
    *[kutu(0, .86, z, .4, .05, .14, S) for z in (-.26, .26)], kutu(0, .85, 0, .4, .02, .4, KROM),
    silindir(0, .9, -.25, .045, .26, KROM), kutu(0, 1.14, -.17, .045, .04, .2, KROM)])
ekle('Kitchen', 'Wall Cabinet', lambda: kapakli(1.2, .7, .35, 3, A, y=1.45))
ekle('Kitchen', 'Range Hood', lambda: [kutu(0, 1.5, 0, .7, .1, .5, KROM), kutu(0, 1.58, -.04, .5, .14, .38, KROM), kutu(0, 1.7, -.1, .28, .9, .26, KROM),
    *[yuvarlak(x, 1.55, .25, .035, S) for x in (-.1, 0, .1)]])
ekle('Kitchen', 'Coffee Maker', lambda: [*kapakli(.6, .86, .5, 1, B), kutu(0, .86, 0, .66, .05, .55, S), kutu(0, .91, -.08, .26, .36, .16, S),
    kutu(0, 1.2, .03, .26, .09, .2, R), silindir(0, .91, .08, .11, .11, B, .14), yuvarlak(0, 1.245, .13, .04, KROM)])
ekle('Kitchen', 'Water Cooler', lambda: [govde(.34, 1.0, .34, B), on(0, .62, .17, .24, .24, S), *[silindir(x, .76, .2, .035, .06, c) for x, c in ((-.06, M), (.06, R))],
    silindir(0, 1.0, 0, .28, .36, SU), silindir(0, 1.35, 0, .12, .07, M)])
ekle('Kitchen', 'Kitchen Table', lambda: [*masa(1.0, 1.0, .72, B), silindir(0, .78, 0, .12, .17, M, .09), kure(0, 1.0, 0, .14, "#e0507a")])
ekle('Kitchen', 'Stool', lambda: [*ayaklar(.36, .36, .62, K, .05), silindir(0, .62, 0, .38, .07, A), boru(np.array([0, .22, 0]), .16, .012, 0, 2*np.pi, G, "xz")])
ekle('Kitchen', 'Pantry Shelf', lambda: [*raflar(.9, 1.8, .4, 5, A, False), *[silindir(-.3 + .2 * k, y + .05, 0, .14, .22, (R, T, Y, B)[k]) for y in (0, .4375, .875, 1.3125) for k in range(4)]])

# Banyo / tuvalet
ekle('Bathroom', 'Toilet', lambda: [silindir(0, 0, .04, .28, .34, B, .38), silindir(0, .33, .06, .44, .09, B), silindir(0, .415, .07, .42, .025, "#dfe4e8"),
    silindir(0, .437, .07, .27, .008, SU), kutu(0, .34, -.25, .46, .48, .2, B, .06), silindir(0, .815, -.25, .09, .03, KROM)])
ekle('Bathroom', 'Squat Toilet', lambda: [kutu(0, 0, 0, .7, .06, .85, B, .025), silindir(0, .055, .02, .3, .012, S),
    *[kutu(x, .055, .05, .17, .025, .42, G, .008) for x in (-.23, .23)], kutu(0, 1.5, -.37, .36, .3, .15, B, .04), silindir(0, .06, -.39, .04, 1.45, KROM)])
ekle('Bathroom', 'Washbasin', lambda: [silindir(0, 0, 0, .24, .74, B, .18), donel([(0, 0), (.22, 0), (.3, .16), (.26, .16), (.2, .05), (0, .05)], B, 0, .72, 0),
    silindir(0, .86, -.24, .045, .2, KROM), kutu(0, 1.03, -.17, .045, .035, .17, KROM)])
ekle('Bathroom', 'Bathtub', lambda: [kutu(0, .06, 0, 1.6, .12, .75, B), *[kutu(0, .15, z, 1.6, .45, .08, B, .035) for z in (.34, -.34)],
    *[kutu(x, .15, 0, .09, .45, .72, B, .035) for x in (.76, -.76)], kutu(0, .17, 0, 1.45, .2, .62, SU), silindir(.68, .58, -.2, .05, .2, KROM), kutu(.62, .74, -.2, .16, .04, .04, KROM)])
ekle('Bathroom', 'Shower Cabin', lambda: [kutu(0, 0, 0, .95, .12, .95, B, .03), *[kutu(i * .45, .1, j * .45, .05, 2.0, .05, KROM) for i in (-1, 1) for j in (-1, 1)],
    *[kutu(0, 2.07, j * .45, .95, .05, .05, KROM) for j in (-1, 1)], *[kutu(i * .45, 2.07, 0, .05, .05, .95, KROM) for i in (-1, 1)],
    kutu(0, .12, -.45, .86, 1.95, .02, SU), kutu(-.45, .12, 0, .02, 1.95, .86, SU), silindir(.28, .1, -.4, .03, 1.8, KROM), silindir(.28, 1.86, -.27, .2, .04, KROM), kutu(.28, 1.88, -.34, .04, .03, .14, KROM)])
ekle('Bathroom', 'Washer', beyaz_esya)
ekle('Bathroom', 'Dryer', lambda: beyaz_esya("#c5ccd4"))
ekle('Bathroom', 'Bath Cabinet', lambda: [*kapakli(.9, .8, .45, 2, "#7fb6c9"), kutu(0, .8, 0, .96, .06, .5, B), donel([(0, 0), (.15, 0), (.2, .11), (.17, .11), (.12, .03), (0, .03)], B, 0, .86, 0),
    silindir(0, .86, -.2, .04, .2, KROM), kutu(0, 1.04, -.15, .04, .03, .13, KROM), kutu(0, 1.25, -.21, .8, .65, .04, K), on(0, 1.29, -.19, .72, .57, SU)])
ekle('Bathroom', 'Towel Rack', lambda: [*[silindir(x, 0, 0, .05, 1.1, KROM) for x in (-.3, .3)], *[kutu(0, y, 0, .65, .035, .035, KROM) for y in (.7, 1.08)],
    kutu(-.1, .65, 0, .32, .47, .09, M, .03), kutu(.18, .4, 0, .2, .33, .08, T, .03), *[kutu(x, 0, 0, .06, .04, .35, KROM) for x in (-.3, .3)]])
ekle('Bathroom', 'Toilet Brush', lambda: [silindir(0, 0, 0, .14, .2, KROM, .16), silindir(0, .18, 0, .025, .38, G), kure(0, .57, 0, .06, B)])
ekle('Bathroom', 'Paper Holder', lambda: [silindir(0, 0, 0, .26, .03, KROM), silindir(0, .02, 0, .035, .7, KROM), silindir(0, .68, .02, .15, .12, B), on(0, .55, .075, .11, .15, B)])
ekle('Bathroom', 'Laundry Basket', lambda: [silindir(0, 0, 0, .36, .55, A, .44), *[boru(np.array([0, y, 0]), r, .012, 0, 2*np.pi, K, "xz") for y, r in ((.15, .19), (.32, .203), (.48, .216))],
    silindir(0, .55, 0, .48, .05, K), kure(0, .62, 0, .07, K)])
ekle('Bathroom', 'Bath Mat', lambda: [kutu(0, 0, 0, .8, .02, .5, "#2bb8a5", .008), *[kutu(x, .017, 0, .06, .008, .4, B, .002) for x in (-.24, 0, .24)]])

# Diğer
ekle('Other', 'Trash Can', lambda: [silindir(0, 0, 0, .28, .45, G, .32), silindir(0, .45, 0, .34, .05, S), kure(0, .52, 0, .06, KROM), on(0, .02, .15, .1, .04, S, .05)])
ekle('Other', 'Recycling Bins', lambda: [p for x, c in ((-.32, M), (0, Y), (.32, T)) for p in (kutu(x, 0, 0, .28, .6, .34, c), kutu(x, .6, 0, .3, .06, .36, S), on(x, .42, .17, .14, .08, B))])
ekle('Other', 'Shelf', lambda: raflar(.9, 1.5, .3, 4, A, False))
ekle('Other', 'Wall Shelf', lambda: [*[kutu(0, y, 0, 1.0, .04, .25, A) for y in (1.25, 1.65)], *[kutu(x, 1.14, -.1, .04, .55, .04, S) for x in (-.4, .4)],
    *[kutu(-.3 + .08 * k, 1.29, 0, .06, .22 + .03 * (k % 3), .17, (R, M, Y, T)[k % 4]) for k in range(5)], silindir(.3, 1.69, 0, .13, .13, B, .16), kure(.3, 1.88, 0, .17, Y)])
ekle('Other', 'Shoe Cabinet', lambda: [*kapakli(1.0, .8, .35, 3, B), kutu(0, .8, 0, 1.04, .04, .38, K)])
ekle('Other', 'Hall Tree', lambda: [kutu(0, 0, 0, 1.0, .45, .38, A), on(0, .05, .19, .92, .35, K), kutu(0, .45, -.16, 1.0, 1.45, .05, A),
    *[kutu(x, 1.55, -.1, .04, .04, .09, KROM) for x in (-.33, -.11, .11, .33)], kutu(-.22, .95, -.07, .28, .65, .09, M, .04)])
ekle('Other', 'Ironing Board', lambda: [*[silindir(x, 0, 0, .04, .82, G) for x in (-.35, .35)], *[kutu(x, 0, 0, .06, .04, .42, G) for x in (-.35, .35)],
    kutu(0, .82, 0, 1.2, .05, .36, M, .02), kutu(.3, .87, 0, .22, .09, .14, B, .04), kutu(.3, .95, 0, .15, .035, .04, S)])
ekle('Other', 'Vacuum', lambda: [kutu(0, .03, 0, .34, .24, .46, R, .09), *[kure(x, .07, -.12, .14, S) for x in (-.18, .18)], silindir(0, .2, .18, .045, .9, KROM),
    kutu(0, 1.08, .18, .06, .05, .16, S), kutu(0, 0, .36, .34, .06, .14, S)])
ekle('Other', 'Bicycle', lambda: [*[boru(np.array([x, .33, 0]), .3, .025, 0, 2*np.pi, S) for x in (-.5, .5)], kutu(0, .33, 0, 1.0, .045, .045, R),
    kutu(-.14, .32, 0, .045, .46, .045, R), kutu(.16, .55, 0, .63, .045, .045, R), kutu(.48, .32, 0, .045, .6, .045, R),
    kutu(-.16, .77, 0, .24, .05, .1, S, .02), kutu(.48, .9, 0, .05, .04, .45, S)])

# ---------- 3D yazıcı için normal eşyalar (santimetre)
def _kalp():
    t = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    return np.stack([16 * np.sin(t)**3, -(13*np.cos(t) - 5*np.cos(2*t) - 2*np.cos(3*t) - np.cos(4*t)) - 2], 1) * .2

def _yildiz(d, ic):
    return [((d if k % 2 == 0 else ic) * np.sin(k * np.pi / 5), -(d if k % 2 == 0 else ic) * np.cos(k * np.pi / 5)) for k in range(10)]

def _zar():
    p = [kutu(0, 0, 0, 2, 2, 2, B, .25)]
    k = .5
    yerler = {1: [(0, 0)], 2: [(-k, -k), (k, k)], 3: [(-k, -k), (0, 0), (k, k)], 4: [(-k, -k), (-k, k), (k, -k), (k, k)]}
    yerler[5] = yerler[4] + yerler[1]; yerler[6] = yerler[4] + [(-k, 0), (k, 0)]
    yuzler = [(1, 0, 1), (1, 0, -1), (2, 0, 1), (2, 0, -1), (0, 1, 1), (0, 1, -1)]  # eksenler ve yön
    for sayi, (e, _, yon) in zip((1, 6, 2, 5, 3, 4), yuzler):
        for a, b in yerler[sayi]:
            m = [0, 0, 0]; m[e] = yon * .98
            d1, d2 = [q for q in range(3) if q != e]
            m[d1], m[d2] = a, b
            p.append(kure(m[0], m[1] + 1, m[2], .36, S))
    return p

NORMAL = {
 'Vase': lambda: [donel([(0, 0), (2.6, 0), (3.8, 2.5), (3.6, 5), (1.8, 8.5), (1.7, 10), (2.6, 12), (2.3, 12), (1.4, 10), (1.5, 8.5), (3.3, 5), (3.5, 2.6), (2.4, .4), (0, .4)], "#4aa3a2")],
 'Cup': lambda: [donel([(0, 0), (2.8, 0), (3.6, 9), (3.3, 9), (2.55, .5), (0, .5)], "#e2734b")],
 'Mug': lambda: [donel([(0, 0), (3.6, 0), (4, .4), (4, 9), (3.55, 9), (3.55, .8), (0, .8)], R),
                  boru(np.array([3.75, 4.6, 0]), 2.5, .55, -np.pi/2, np.pi/2, R)],
 'Bowl': lambda: [donel([(0, 0), (2.5, 0), (2.6, .5), (5, 2.2), (6, 4.5), (5.6, 4.5), (4.6, 2.5), (2.2, .9), (0, .9)], T)],
 'Flower Pot': lambda: [donel([(.8, 0), (3, 0), (4, 6), (4.4, 6), (4.4, 7), (3.7, 7), (2.6, .7), (.8, .7)], "#c96f4a")],
 'Pen Holder': lambda: [kutu(0, 0, 0, 8, .5, 8, M), kutu(0, .3, 3.7, 8, 9, .6, M), kutu(0, .3, -3.7, 8, 9, .6, M),
                      kutu(3.7, .3, 0, .6, 9, 7.2, M), kutu(-3.7, .3, 0, .6, 9, 7.2, M), kutu(0, .3, 0, .5, 7, 7.2, M)],
 'Box': lambda: [kutu(0, 0, 0, 10, .5, 7, A), kutu(0, .3, 3.25, 10, 4, .5, A), kutu(0, .3, -3.25, 10, 4, .5, A),
                  kutu(4.75, .3, 0, .5, 4, 6.2, A), kutu(-4.75, .3, 0, .5, 4, 6.2, A)],
 'Phone Stand': lambda: [kutu(0, 0, 0, 8, 1, 10, S), kutu(0, .7, 3.6, 8, 2, 1, S), kutu(0, .7, .4, 8, 1.6, 1.2, S), kutu(0, .7, -2.4, 8, 9, 1.2, S)],
 'Heart Keychain': lambda: [cokgen(_kalp(), .7, "#e0507a"), boru(np.array([0, .35, -3.3]), .75, .22, 0, 2*np.pi, G, "xz")],
 'Star': lambda: [cokgen(_yildiz(5, 2.2), 1.2, "#f2c230")],
 'Dice': _zar,
 'Chess Pawn': lambda: [donel([(0, 0), (2, 0), (2, .6), (1.3, 1.2), (.7, 3.6), (1.3, 3.9), (1.3, 4.2), (.6, 4.4), (0, 4.4)], B), kure(0, 5.1, 0, 2.2, B)],
}
