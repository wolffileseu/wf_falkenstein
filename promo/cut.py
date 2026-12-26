"""Cut the filmed takes to the song and grade them. Usage: cut.py [--fast]   -> build/promo/clip.mp4

Times are seconds of the song. Everything is computed from the frame number, so a second run gives the same film."""
import subprocess
import sys
import wave
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import moderngl
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledwall import wall

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "build" / "promo"
FF = str(ROOT / "_tools" / "ffmpeg" / "ffmpeg.exe")
FAST = "--fast" in sys.argv
W, H, FPS = (1280, 720, 30) if FAST else (2560, 1440, 60)
BEAT, DROP = .4294, 29.55                  # measured from the drop to the last hit at 144.6 s
b = lambda n: DROP + n * BEAT
START, END = b(-13), b(18)
BOOM = int((P / "boom_frame.txt").read_text()) if (P / "boom_frame.txt").exists() else 60       # frame of the take in which the gate goes off
# start, take, first frame of the take, speed; EXPOSURE keeps the night dark and the white vault from burning out
EXPOSURE = {"fence": .62, "gate": .72, "boom": .72, "facade": .78, "noc": .72, "racks": .85, "vault": .52, None: 1}
CUTS = [(b(-13), "fence", 8, 1), (b(-9), "gate", 10, 1), (b(-5), "noc", 10, 1), (b(-2), "boom", BOOM - 26, .5), (DROP, "boom", BOOM, .8),
        (b(4), "racks", 6, 1.2), (b(6), "vault", 6, 1.2), (b(8), "facade", 6, 1.2), (b(10), None, 0, 1)]
FLASH = {b(-9): .15, b(-5): .15, DROP: 1.6, b(4): .3, b(6): .22, b(8): .25, b(10): .4}            # white flashes that fade quickly
LIGHTNING = [b(-11.5), b(-11.2), b(-7), b(-6.7)]
SHAKE = {DROP: 1.0, b(4): .25, b(6): .25, b(8): .25, b(10): .7}
fall = lambda t, t0, k: np.exp(-(t - t0) * k) if t >= t0 else 0.
rng = np.random.default_rng(7)
SPARKS = np.c_[rng.normal(0, 1, 900), rng.random(900) ** .6, rng.random(900), rng.random(900)]    # direction, speed, lifetime, brightness


def sparks(im, t, x0, y0, force):
    """Glowing pieces thrown from (x0, y0), drawn as short streaks along their way."""
    if not 0 <= t < 1.8:
        return
    lay = np.zeros((H // 2, W // 2, 3), np.float32)
    s = H / 1440
    for a, v, life, br in SPARKS:
        T = .35 + 1.3 * life
        if t > T:
            continue
        ang, sp = -np.pi / 2 + a * .75, (300 + 2300 * v) * force
        q = []
        for u in (t, max(0, t - .022)):
            d = (1 - np.exp(-1.6 * u)) / 1.6
            q.append((int((x0 + np.cos(ang) * sp * d * s) / 2), int((y0 + (np.sin(ang) * sp * d + 620 * u * u) * s) / 2)))
        k = (1 - t / T) * (.5 + br) * 2.4
        cv2.line(lay, q[0], q[1], (.22 * k, .62 * k * (1 - .4 * t / T), 1.25 * k), 1 + int(2 * br * s), cv2.LINE_AA)
    im += lay + cv2.GaussianBlur(lay, (0, 0), 7 * s) * 2.2


def prepare(i):
    """Everything the processor does for one frame: load, sparks, end card, blurred highlights at quarter size."""
    t = START + i / FPS
    c = [q for q in CUTS if q[0] <= t + 1e-6][-1]
    s = H / 1440
    expo = EXPOSURE[c[1]] * np.prod([1 + 2.2 * fall(t, q, 11) for q in LIGHTNING])
    add = np.zeros((H // 2, W // 2, 3), np.float32)
    if c[1]:
        f = c[2] + (t - c[0]) * 60 * c[3]
        files = sorted((P / "takes" / c[1]).glob("m*.jpg"))
        lo = min(int(f), len(files) - 1); hi = min(lo + 1, len(files) - 1); m = f - int(f)
        rd = lambda q: cv2.resize(cv2.imread(str(files[q])), (W, H), interpolation=cv2.INTER_AREA)
        im = rd(lo)
        if m > .02 and hi != lo:
            im = cv2.addWeighted(im, 1 - m, rd(hi), m, 0)
        if c[1] == "boom" and t >= DROP:
            sparks(add, t - DROP, W * .5, H * .56, 1)
        sm = (cv2.resize(im, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32) / 255) ** 2.2
    else:
        lin = wall(t - c[0], W, H, BEAT)
        sm = cv2.resize(lin, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        top = np.clip(lin / 4, 0, 1)                                    # lights brighter than white fit into the 8 bits as a quarter
        im = (top ** (1 / 2.2) * 255 + .5).astype(np.uint8); expo *= 4
    sm = sm * (expo / 4 if not c[1] else expo) + cv2.resize(add, (W // 4, H // 4)) * EXPOSURE[c[1]]
    hot = np.maximum(sm - .42, 0) * 1.4
    bl = sum(cv2.GaussianBlur(hot, (0, 0), r * s) * g for r, g in ((4, .5), (14, .5), (45, .55)))
    st = cv2.GaussianBlur(np.maximum(sm.max(2) - .62, 0), (0, 0), sigmaX=90 * s, sigmaY=.8)
    bl += st[..., None] * np.array([1.5, .75, .45], np.float32) * .8
    amp = sum(v * fall(t, q, 4.5) for q, v in SHAKE.items())
    u = dict(expo=expo, spark=EXPOSURE[c[1]], flash=sum(v * fall(t, q, 14) for q, v in FLASH.items()), zoom=1.03 + sum(.05 * v * fall(t, q, 6) for q, v in SHAKE.items()),
             rot=np.radians(1.1 * amp * np.sin(t * 59)), move=(34 * amp * s * np.sin(t * 71) / W, 34 * amp * s * np.sin(t * 83 + 1.3) / H),
             split=(1.5 * s + 7 * s * amp) / W, seed=float(i % 997), fade=min(1., max(0., (END - t) / .5)))
    return im.tobytes(), add.astype(np.float16).tobytes(), bl.astype(np.float16).tobytes(), u


SHADER = """#version 330
uniform sampler2D pic, sparks, bloom; uniform float expo, spark, flash, zoom, rot, split, seed, fade, aspect; uniform vec2 move, size; in vec2 uv; out vec4 o;
vec3 look(vec2 p) {                                     // channels in the order blue, green, red
    vec2 q = p - .5 - move; q.x *= aspect; q = mat2(cos(rot), sin(rot), -sin(rot), cos(rot)) * q / zoom; q.x /= aspect; q += .5;
    vec3 c = pow(texture(pic, q).rgb, vec3(2.2)) * expo + texture(sparks, q).rgb * spark + texture(bloom, q).rgb + flash * vec3(.86, .95, 1.);
    c *= 1.55; c = c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14);
    float l = dot(c, vec3(1. / 3.));
    c = l + (c - l) * vec3(1.08, 1.06, 1.14);
    c.g -= max(0., c.g - max(c.r, c.b)) * .55;            // calmer grass and fence, red stays red
    c = c * (1. + (l - .35) * vec3(-.30, .02, .26)) + pow(1. - min(l, 1.), 6.) * vec3(.018, .008, .002);
    c = pow(clamp(c, 0., 1.), vec3(1. / 2.2));
    return c + (c - .5) * .10;
}
float hash(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031 + seed * .0137); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
void main() {
    vec3 c = vec3(look(uv + vec2(split, 0)).r, look(uv).g, look(uv - vec2(split, 0)).b);
    vec2 v = uv * 2. - 1.; float e = min(v.x * v.x * .75 + v.y * v.y * .55, 1.2);
    c *= 1. - .34 * pow(e, 1.5);
    vec2 g = floor(uv * size); c += (hash(g) + hash(g + 71.7) + hash(g + 151.3) - 1.5) * .032;
    float bar = (1. - aspect / 2.39) / 2.;
    if (uv.y < bar || uv.y > 1. - bar) c = vec3(0);
    o = vec4(clamp(c, 0., 1.) * fade, 1);
}"""


def render(n, sink):
    g = moderngl.create_standalone_context()
    print("graphics card:", g.info["GL_RENDERER"], flush=True)
    pr = g.program(vertex_shader="#version 330\nin vec2 p; out vec2 uv; void main() { uv = p * .5 + .5; gl_Position = vec4(p, 0, 1); }", fragment_shader=SHADER)
    va = g.vertex_array(pr, [(g.buffer(np.array([-1, -1, 3, -1, -1, 3], "f4").tobytes()), "2f", "p")])
    tex = [g.texture((W, H), 3), g.texture((W // 2, H // 2), 3, dtype="f2"), g.texture((W // 4, H // 4), 3, dtype="f2")]
    fb = g.framebuffer([g.texture((W, H), 3)])
    for k, (q, name) in enumerate(zip(tex, ("pic", "sparks", "bloom"))):
        q.repeat_x = q.repeat_y = False; q.use(k); pr[name] = k
    pr["aspect"] = W / H; pr["size"] = (W, H)
    fb.use()
    with ThreadPoolExecutor(6) as ex:
        todo, wait = iter(range(n)), deque()
        for i in todo:
            wait.append(ex.submit(prepare, i))
            if len(wait) < 14 and i < n - 1:
                continue
            while wait and (len(wait) >= 14 or i == n - 1):
                im, add, bl, u = wait.popleft().result()
                for q, d in zip(tex, (im, add, bl)):
                    q.write(d, alignment=1)
                for k, v in u.items():
                    pr[k] = tuple(map(float, v)) if isinstance(v, tuple) else float(v)
                va.render(vertices=3)
                sink.write(fb.read(components=3, alignment=1))


def audio():
    r = 48000
    n = int((END - START) * r)
    raw = subprocess.run([FF, "-v", "error", "-ss", f"{START}", "-t", f"{END - START}", "-i", str(P / "operation_uplink.mp3"), "-f", "s16le", "-ac", "2", "-ar", str(r), "-"], capture_output=True, check=True).stdout
    a = np.zeros((n, 2)); q = np.frombuffer(raw, "<i2").reshape(-1, 2)[:n] / 32768; a[:len(q)] = q * .82
    t = np.arange(n) / r + START
    gen = np.random.default_rng(3)

    def hit(at, g):
        u = np.clip(t - at, 0, None); on = t >= at
        low = np.sin(2 * np.pi * (28 * u + 60 * (1 - np.exp(-u * 9)) / 9)) * np.exp(-u * 2.2)
        nz = gen.normal(0, 1, n); nz = np.convolve(nz, np.ones(40) / 40, "same") * 4 * np.exp(-u * 3.4)
        return (low * .5 + nz * .22) * on * g
    fx = hit(DROP, 1) + hit(b(10), .6)
    a += fx[:, None]
    a[:int(.15 * r)] *= np.linspace(0, 1, int(.15 * r))[:, None]; a[-int(.5 * r):] *= np.linspace(1, 0, int(.5 * r))[:, None]
    a = np.tanh(a * 1.05) * .95
    with wave.open(str(P / "clip.wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(r); w.writeframes((a * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    cv2.setNumThreads(1)
    n = int((END - START) * FPS)
    audio()
    out = P / ("draft.mp4" if FAST else "clip.mp4")
    enc = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(P / "clip.wav"), "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", "-shortest", str(out)], stdin=subprocess.PIPE)
    render(n, enc.stdin)
    enc.stdin.close()
    if enc.wait():
        sys.exit("encoder failed")
    print(n, "frames", round(END - START, 2), "s", round(out.stat().st_size / 1e6, 1), "MB")
