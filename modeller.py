# Tüm modeller: her parça = (köşeler (n,3,3), normaller (n,3,3), hücre no (n,), renk)
import numpy as np

def renk(h): return np.array([int(h[i:i+2], 16) / 255 for i in (1, 3, 5)], np.float32)

class Parca:
    def __init__(self, v, n, hucre, r):
        v, n, hucre = np.asarray(v, float), np.asarray(n, float), np.asarray(hucre)
        alan = np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1)
        k = alan > 1e-12
        self.v, self.n = v[k], n[k]
        _, self.hucre = np.unique(hucre[k], return_inverse=True)
        self.renkler = np.tile(renk(r), (self.hucre.max() + 1, 1))
        self.merkez = self.v.mean(axis=1)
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

# ---------- ev eşyaları (metre)
A, K, B, G, S = "#b98555", "#7a4f30", "#f1efea", "#9aa1ab", "#2b2f36"
M, Y, R, T = "#3f6fb5", "#4f9a58", "#bf4b43", "#eab854"

def ayaklar(w, d, h, r, c=.07):
    return [silindir(i * (w/2 - c), 0, j * (d/2 - c), c, h, r) for i in (-1, 1) for j in (-1, 1)]

def koltuk(w, r):
    ic = w - .4
    p = [kutu(0, .08, 0, w, .28, .85, r, .06), kutu(0, .36, -.31, w, .55, .22, r, .09), *ayaklar(w, .8, .08, K)]
    p += [kutu(s * (w/2 - .1), .36, .08, .2, .28, .68, r, .09) for s in (-1, 1)]
    n = 1 if ic < .8 else 2 if ic < 1.3 else 3
    p += [kutu(-ic/2 + ic/n*(k + .5), .36, .08, ic/n - .02, .14, .64, r, .06) for k in range(n)]
    return p

EV = {
 "Koltuk": lambda: koltuk(2.0, M),
 "Tekli Koltuk": lambda: koltuk(.95, R),
 "Yatak": lambda: [kutu(0, .08, 0, 1.6, .24, 2.1, K), kutu(0, .32, .04, 1.52, .2, 1.96, B, .08), kutu(0, .08, -1.06, 1.66, .95, .1, K),
                   kutu(0, .44, .38, 1.56, .12, 1.25, M, .05), kutu(-.38, .5, -.7, .6, .14, .38, B, .07), kutu(.38, .5, -.7, .6, .14, .38, B, .07), *ayaklar(1.6, 2.1, .08, K)],
 "Masa": lambda: [*ayaklar(1.4, .8, .72, K), kutu(0, .72, 0, 1.4, .06, .8, A)],
 "Sehpa": lambda: [*ayaklar(.9, .55, .38, K), kutu(0, .38, 0, .9, .05, .55, A), kutu(0, .15, 0, .74, .03, .4, K)],
 "Sandalye": lambda: [*ayaklar(.45, .45, .45, K, .05), kutu(0, .45, 0, .45, .06, .45, A), kutu(0, .66, -.2, .45, .34, .045, A),
                      kutu(-.18, .5, -.2, .045, .2, .045, K), kutu(.18, .5, -.2, .045, .2, .045, K)],
 "Dolap": lambda: [kutu(0, 0, -.02, 1.2, 2, .56, K), kutu(-.3, .06, .27, .57, 1.88, .04, A), kutu(.3, .06, .27, .57, 1.88, .04, A),
                   silindir(-.07, .95, .31, .035, .22, G), silindir(.07, .95, .31, .035, .22, G)],
 "Kitaplık": lambda: [kutu(-.48, 0, 0, .05, 1.8, .34, K), kutu(.48, 0, 0, .05, 1.8, .34, K),
                      *[kutu(0, y, 0, 1, .05, .34, K) for y in (0, .45, .9, 1.35, 1.75)],
                      *[kutu(-.4 + .075 * k, y, 0, .06, .24 + .05 * ((k + j) % 3), .22, (R, M, Y, T, B)[(k + j) % 5])
                        for j, y in enumerate((.05, .5, .95, 1.4)) for k in range(5 + j % 2 * 3)]],
 "Komodin": lambda: [*ayaklar(.5, .45, .1, K, .05), kutu(0, .1, 0, .5, .45, .45, A), kutu(0, .34, .225, .42, .17, .02, K), kure(0, .43, .25, .045, G)],
 "TV Ünitesi": lambda: [*ayaklar(1.6, .45, .1, S), kutu(0, .1, 0, 1.6, .35, .45, K), kutu(0, .45, 0, .34, .03, .2, S),
                        kutu(0, .48, 0, .07, .14, .04, S), kutu(0, .6, 0, 1.3, .75, .05, S, .012), kutu(0, .63, .027, 1.24, .69, .006, "#35506e", .002)],
 "Buzdolabı": lambda: [kutu(0, 0, 0, .75, 1.85, .68, B, .06), kutu(0, 1.2, .345, .73, .012, .01, G), silindir(.27, 1.3, .37, .035, .35, G), silindir(.27, .65, .37, .035, .45, G)],
 "Ocak": lambda: [kutu(0, 0, 0, .65, .86, .6, G), kutu(0, .15, .3, .5, .45, .02, S), kutu(0, .66, .32, .46, .025, .025, B),
                  *[silindir(i * .16, .86, j * .13, .2, .025, S) for i in (-1, 1) for j in (-1, 1)]],
 "Tezgah": lambda: [kutu(0, 0, 0, 1.6, .86, .6, B), kutu(0, .86, 0, 1.66, .05, .66, S), *[kutu(x, .08, .3, .5, .7, .02, A) for x in (-.53, 0, .53)],
                    *[kure(x + .18, .62, .32, .04, G) for x in (-.53, 0, .53)]],
 "Lavabo": lambda: [silindir(0, 0, 0, .24, .74, B, .18), donel([(0, 0), (.22, 0), (.3, .16), (.26, .16), (.2, .05), (0, .05)], B, 0, .72, 0),
                    silindir(0, .86, -.24, .045, .2, G), kutu(0, 1.03, -.18, .045, .035, .15, G)],
 "Klozet": lambda: [silindir(0, 0, .02, .28, .34, B, .38), silindir(0, .34, .04, .44, .09, B), kutu(0, .36, -.24, .44, .46, .18, B, .06), silindir(0, .82, -.24, .07, .025, G)],
 "Küvet": lambda: [kutu(0, .06, 0, 1.6, .12, .75, B), kutu(0, .15, .34, 1.6, .45, .08, B, .035), kutu(0, .15, -.34, 1.6, .45, .08, B, .035),
                   kutu(.76, .15, 0, .09, .45, .72, B, .035), kutu(-.76, .15, 0, .09, .45, .72, B, .035), kutu(0, .17, 0, 1.45, .2, .62, "#8fd0ea")],
 "Halı": lambda: [kutu(0, 0, 0, 2, .015, 1.4, R, .006), kutu(0, .012, 0, 1.6, .007, 1.05, T, .003)],
 "Lamba": lambda: [silindir(0, 0, 0, .3, .035, S), silindir(0, .03, 0, .035, 1.4, G), donel([(.2, 0), (.215, 0), (.135, .3), (.12, .3)], T, 0, 1.36, 0)],
 "Saksı Bitki": lambda: [silindir(0, 0, 0, .26, .34, R, .38), silindir(0, .3, 0, .06, .4, K),
                         kure(0, .82, 0, .48, Y), kure(.17, .7, .05, .3, "#5fae66"), kure(-.14, .72, -.08, .32, "#3f8a4a")],
 "Çamaşır Mak.": lambda: [kutu(0, 0, 0, .6, .85, .6, B, .04), boru(np.array([0, .4, .3]), .18, .025, 0, 2*np.pi, G),
                          kutu(0, .24, .29, .3, .32, .025, S, .1), kutu(.15, .72, .3, .14, .07, .02, M)],
}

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
 "Vazo": lambda: [donel([(0, 0), (2.6, 0), (3.8, 2.5), (3.6, 5), (1.8, 8.5), (1.7, 10), (2.6, 12), (2.3, 12), (1.4, 10), (1.5, 8.5), (3.3, 5), (3.5, 2.6), (2.4, .4), (0, .4)], "#4aa3a2")],
 "Bardak": lambda: [donel([(0, 0), (2.8, 0), (3.6, 9), (3.3, 9), (2.55, .5), (0, .5)], "#e2734b")],
 "Kupa": lambda: [donel([(0, 0), (3.6, 0), (4, .4), (4, 9), (3.55, 9), (3.55, .8), (0, .8)], R),
                  boru(np.array([3.75, 4.6, 0]), 2.5, .55, -np.pi/2, np.pi/2, R)],
 "Kase": lambda: [donel([(0, 0), (2.5, 0), (2.6, .5), (5, 2.2), (6, 4.5), (5.6, 4.5), (4.6, 2.5), (2.2, .9), (0, .9)], T)],
 "Saksı": lambda: [donel([(.8, 0), (3, 0), (4, 6), (4.4, 6), (4.4, 7), (3.7, 7), (2.6, .7), (.8, .7)], "#c96f4a")],
 "Kalemlik": lambda: [kutu(0, 0, 0, 8, .5, 8, M), kutu(0, .3, 3.7, 8, 9, .6, M), kutu(0, .3, -3.7, 8, 9, .6, M),
                      kutu(3.7, .3, 0, .6, 9, 7.2, M), kutu(-3.7, .3, 0, .6, 9, 7.2, M), kutu(0, .3, 0, .5, 7, 7.2, M)],
 "Kutu": lambda: [kutu(0, 0, 0, 10, .5, 7, A), kutu(0, .3, 3.25, 10, 4, .5, A), kutu(0, .3, -3.25, 10, 4, .5, A),
                  kutu(4.75, .3, 0, .5, 4, 6.2, A), kutu(-4.75, .3, 0, .5, 4, 6.2, A)],
 "Telefon Standı": lambda: [kutu(0, 0, 0, 8, 1, 10, S), kutu(0, .7, 3.6, 8, 2, 1, S), kutu(0, .7, .4, 8, 1.6, 1.2, S), kutu(0, .7, -2.4, 8, 9, 1.2, S)],
 "Kalp Anahtarlık": lambda: [cokgen(_kalp(), .7, "#e0507a"), boru(np.array([0, .35, -3.3]), .75, .22, 0, 2*np.pi, G, "xz")],
 "Yıldız": lambda: [cokgen(_yildiz(5, 2.2), 1.2, "#f2c230")],
 "Zar": _zar,
 "Satranç Piyonu": lambda: [donel([(0, 0), (2, 0), (2, .6), (1.3, 1.2), (.7, 3.6), (1.3, 3.9), (1.3, 4.2), (.6, 4.4), (0, 4.4)], B), kure(0, 5.1, 0, 2.2, B)],
}
