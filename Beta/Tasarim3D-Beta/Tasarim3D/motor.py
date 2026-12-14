# SDL2 penceresi + OpenGL (ctypes ile). Ek olarak yalnızca numpy ve pillow gerekir.
import ctypes as C, ctypes.util, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def _sdl_yukle():
    adaylar = []
    for paket, alt, ad in (("sdl2dll", "dll", "SDL2.dll"), ("pygame", "", "SDL2.dll")):
        try:
            m = __import__(paket)
            adaylar.append(os.path.join(os.path.dirname(m.__file__), alt, ad))
        except Exception:
            pass
    adaylar += ["SDL2.dll", ctypes.util.find_library("SDL2"), "libSDL2-2.0.so.0"]
    for a in adaylar:
        if a:
            try:
                return C.CDLL(a)
            except OSError:
                pass
    sys.exit("SDL2 bulunamadı. Şunu çalıştır:  pip install pysdl2-dll")

SDL = None
def _f(ad, res, *args):
    f = getattr(SDL, ad); f.restype = res; f.argtypes = list(args); return f

def pencere_ac(baslik, w, h):
    global SDL, GetProc
    if sys.platform == "win32":
        try: C.windll.user32.SetProcessDPIAware()
        except Exception: pass
    SDL = _sdl_yukle()
    for ad, res, args in (
        ("SDL_Init", C.c_int, [C.c_uint32]), ("SDL_GL_SetAttribute", C.c_int, [C.c_int, C.c_int]),
        ("SDL_CreateWindow", C.c_void_p, [C.c_char_p, C.c_int, C.c_int, C.c_int, C.c_int, C.c_uint32]),
        ("SDL_GL_CreateContext", C.c_void_p, [C.c_void_p]), ("SDL_GL_SwapWindow", None, [C.c_void_p]),
        ("SDL_GL_GetProcAddress", C.c_void_p, [C.c_char_p]), ("SDL_GL_SetSwapInterval", C.c_int, [C.c_int]),
        ("SDL_PollEvent", C.c_int, [C.c_void_p]), ("SDL_GetWindowSize", None, [C.c_void_p, C.c_void_p, C.c_void_p]),
        ("SDL_GL_GetDrawableSize", None, [C.c_void_p, C.c_void_p, C.c_void_p]),
        ("SDL_SetRelativeMouseMode", C.c_int, [C.c_int]), ("SDL_GetKeyboardState", C.POINTER(C.c_uint8), [C.c_void_p]),
        ("SDL_Delay", None, [C.c_uint32]), ("SDL_Quit", None, []), ("SDL_StartTextInput", None, []),
        ("SDL_GetError", C.c_char_p, [])):
        _f(ad, res, *args)
    if SDL.SDL_Init(0x20):
        sys.exit("SDL başlatılamadı: %s" % SDL.SDL_GetError())
    for attr, v in ((5, 1), (6, 24), (13, 1), (14, 4), (17, 2), (18, 1)):
        SDL.SDL_GL_SetAttribute(attr, v)
    def dene():
        win = SDL.SDL_CreateWindow(baslik.encode(), 0x2FFF0000, 0x2FFF0000, w, h, 0x2 | 0x20 | 0x2000)
        return win, (SDL.SDL_GL_CreateContext(win) if win else None)
    win, ctx = dene()
    if not ctx:  # kenar yumuşatma desteklenmiyorsa
        SDL.SDL_GL_SetAttribute(13, 0); SDL.SDL_GL_SetAttribute(14, 0)
        win, ctx = dene()
    if not ctx:
        sys.exit("OpenGL penceresi açılamadı: %s" % SDL.SDL_GetError())
    SDL.SDL_GL_SetSwapInterval(1); SDL.SDL_StartTextInput()
    _gl_yukle()
    return win

# ---------- OpenGL
u, i, f, p, z = C.c_uint, C.c_int, C.c_float, C.c_void_p, C.c_ssize_t
_GL = {
 "Viewport": (None, i, i, i, i), "ClearColor": (None, f, f, f, f), "Clear": (None, u), "Enable": (None, u),
 "Disable": (None, u), "BlendFunc": (None, u, u), "DepthMask": (None, C.c_ubyte), "DrawArrays": (None, u, i, i),
 "CreateShader": (u, u), "ShaderSource": (None, u, i, p, p), "CompileShader": (None, u),
 "GetShaderiv": (None, u, u, p), "GetShaderInfoLog": (None, u, i, p, p), "CreateProgram": (u,),
 "AttachShader": (None, u, u), "BindAttribLocation": (None, u, u, C.c_char_p), "LinkProgram": (None, u),
 "UseProgram": (None, u), "GetUniformLocation": (i, u, C.c_char_p), "UniformMatrix4fv": (None, i, i, C.c_ubyte, p),
 "Uniform1f": (None, i, f), "Uniform1i": (None, i, i), "Uniform3f": (None, i, f, f, f), "Uniform4f": (None, i, f, f, f, f),
 "GenBuffers": (None, i, p), "BindBuffer": (None, u, u), "BufferData": (None, u, z, p, u), "DeleteBuffers": (None, i, p),
 "EnableVertexAttribArray": (None, u), "DisableVertexAttribArray": (None, u),
 "VertexAttribPointer": (None, u, i, u, C.c_ubyte, i, p), "GenTextures": (None, i, p), "BindTexture": (None, u, u),
 "TexImage2D": (None, u, i, i, i, i, i, u, u, p), "TexParameteri": (None, u, u, i), "DeleteTextures": (None, i, p),
 "ActiveTexture": (None, u), "GenFramebuffers": (None, i, p), "BindFramebuffer": (None, u, u),
 "FramebufferTexture2D": (None, u, u, u, u, i), "CheckFramebufferStatus": (u, u), "DrawBuffer": (None, u),
 "ReadBuffer": (None, u), "ReadPixels": (None, i, i, i, i, u, u, p),
}
class gl: pass
def _gl_yukle():
    tip = C.WINFUNCTYPE if sys.platform == "win32" else C.CFUNCTYPE
    for ad, (res, *args) in _GL.items():
        adr = SDL.SDL_GL_GetProcAddress(("gl" + ad).encode())
        if not adr:
            sys.exit("Ekran kartı sürücüsü eski: gl%s yok" % ad)
        setattr(gl, ad, tip(res, *args)(adr))

def program(vs, fs, nitelikler):
    pr = gl.CreateProgram()
    for tur, kod in ((0x8B31, vs), (0x8B30, fs)):
        s = gl.CreateShader(tur)
        src = C.c_char_p(("#version 120\n" + kod).encode())
        gl.ShaderSource(s, 1, C.byref(src), None); gl.CompileShader(s)
        ok = i(); gl.GetShaderiv(s, 0x8B81, C.byref(ok))
        if not ok.value:
            log = C.create_string_buffer(2000); gl.GetShaderInfoLog(s, 2000, None, log)
            sys.exit("Gölgelendirici hatası: " + log.value.decode())
        gl.AttachShader(pr, s)
    for n, ad in enumerate(nitelikler):
        gl.BindAttribLocation(pr, n, ad.encode())
    gl.LinkProgram(pr)
    return pr

def yeni_id(fn):
    x = u(); fn(1, C.byref(x)); return x.value

class Tampon:
    def __init__(self, veri, boyutlar):
        veri = np.ascontiguousarray(veri, np.float32)
        self.boyutlar, self.adet = boyutlar, len(veri)
        self.id = yeni_id(gl.GenBuffers)
        gl.BindBuffer(0x8892, self.id)
        gl.BufferData(0x8892, veri.nbytes, veri.ctypes.data, 0x88E4)
    def ciz(self):
        if not self.adet: return
        gl.BindBuffer(0x8892, self.id)
        adim, kay = sum(self.boyutlar) * 4, 0
        for n in range(3):
            if n < len(self.boyutlar):
                gl.EnableVertexAttribArray(n)
                gl.VertexAttribPointer(n, self.boyutlar[n], 0x1406, 0, adim, kay)
                kay += self.boyutlar[n] * 4
            else:
                gl.DisableVertexAttribArray(n)
        gl.DrawArrays(4, 0, self.adet)
    def sil(self):
        x = u(self.id); gl.DeleteBuffers(1, C.byref(x))

def doku(w, h, veri, ic=0x1908, bicim=0x1908, tur=0x1401, filtre=0x2601):
    t = yeni_id(gl.GenTextures)
    gl.BindTexture(0x0DE1, t)
    for ad, v in ((0x2801, filtre), (0x2800, filtre), (0x2802, 0x812F), (0x2803, 0x812F)):
        gl.TexParameteri(0x0DE1, ad, v)
    gl.TexImage2D(0x0DE1, 0, ic, w, h, 0, bicim, tur, veri)
    return t

_fontlar, _yazilar = {}, {}
def font(boy, kalin=False):
    if (boy, kalin) not in _fontlar:
        for ad in (("segoeuib.ttf", "DejaVuSans-Bold.ttf") if kalin else ("segoeui.ttf", "DejaVuSans.ttf")):
            try:
                _fontlar[boy, kalin] = ImageFont.truetype(ad, boy); break
            except OSError:
                pass
        else:
            _fontlar[boy, kalin] = ImageFont.load_default(boy)
    return _fontlar[boy, kalin]

def yazi_dokusu(metin, boy, kalin):
    an = (metin, boy, kalin)
    if an not in _yazilar:
        fn = font(boy, kalin)
        w = max(1, int(fn.getlength(metin)) + 2); h = int(boy * 1.4)
        maske = Image.new("L", (w, h), 0)
        ImageDraw.Draw(maske).text((1, 0), metin, 255, font=fn)
        im = Image.new("RGBA", (w, h), (255, 255, 255, 0)); im.putalpha(maske)
        _yazilar[an] = (doku(w, h, im.tobytes()), w, h)
    return _yazilar[an]
