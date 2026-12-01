import math, os, subprocess, sys
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageChops, ImageFilter

Q = float(os.environ.get("QUALITY_SCALE", "1"))
W, H = int(3840 * Q), int(2160 * Q)
SS = 1.5 if Q >= 1 else 2.0
FPS = 30
DUR = 12
FRAMES = FPS * DUR
VARIANT = int(os.environ.get("VARIANT", "0")) % 4

PALETTES = [
    {"low": (14, 52, 74), "mid": (31, 163, 160), "high": (255, 184, 107), "top": (6, 18, 30), "bot": (10, 44, 60)},
    {"low": (28, 20, 64), "mid": (112, 70, 200), "high": (255, 150, 190), "top": (10, 6, 26), "bot": (34, 16, 58)},
    {"low": (10, 56, 40), "mid": (60, 170, 100), "high": (240, 230, 130), "top": (4, 22, 18), "bot": (10, 50, 38)},
    {"low": (30, 40, 56), "mid": (90, 130, 170), "high": (255, 140, 80), "top": (10, 14, 22), "bot": (26, 34, 50)},
]
WAVES = [(1, 1), (2, 1), (1, -2), (2, 2)]
PAL = PALETTES[VARIANT]
KX, KY = WAVES[VARIANT]

TW = 120 * Q
TH = TW / 2
MAXH = 430 * Q
N = int(W / TW) + int((H / 2 + MAXH + 4 * TH) / (TH / 2)) + 8

_bg = None
_vig = None


def lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def init():
    global _bg, _vig
    small = Image.new("RGB", (4, 64))
    d = ImageDraw.Draw(small)
    for y in range(64):
        c = lerp(PAL["top"], PAL["bot"], y / 63)
        d.line([(0, y), (3, y)], fill=tuple(int(v) for v in c))
    _bg = small.resize((int(W * SS), int(H * SS)), Image.BICUBIC)
    v = Image.new("L", (96, 54), 150)
    ImageDraw.Draw(v).ellipse([-10, -6, 106, 60], fill=255)
    v = v.filter(ImageFilter.GaussianBlur(12)).resize((W, H), Image.BICUBIC)
    _vig = Image.merge("RGB", (v, v, v))


def height(i, j, tt):
    a = math.sin(2 * math.pi * (tt - (KX * i + KY * j) / N))
    b = math.sin(2 * math.pi * (2 * tt + (KY * i - KX * j) / N))
    return max(0.0, min(1.0, 0.5 + 0.34 * a + 0.14 * b))


def color(h, haze):
    if h < 0.5:
        c = lerp(PAL["low"], PAL["mid"], h / 0.5)
    else:
        c = lerp(PAL["mid"], PAL["high"], (h - 0.5) / 0.5)
    return tuple(c[k] * haze for k in range(3))


def shade(c, f):
    return tuple(int(max(0, min(255, v * f))) for v in c)


def render(k):
    if _bg is None:
        init()
    tt = (k % FRAMES) / FRAMES
    s_ = SS
    img = _bg.copy()
    d = ImageDraw.Draw(img)
    cx, cy = W / 2, H / 2 + 20 * Q
    tw, th = TW * s_, TH * s_
    for s in range(0, 2 * N - 1):
        haze = 0.5 + 0.5 * (s / (2 * N - 2))
        for i in range(max(0, s - N + 1), min(N - 1, s) + 1):
            j = s - i
            x = (cx + (i - j) * TW / 2 - 0) * 1.0
            y = cy + (s - (N - 1)) * TH / 2
            if x < -TW or x > W + TW or y < -MAXH - TH or y > H + MAXH + TH * 3:
                continue
            h = height(i, j, tt)
            hp = (22 * Q + h * MAXH)
            base = color(h, haze)
            X, Y = x * s_, y * s_
            Ht = hp * s_
            top = [(X, Y - Ht - th / 2), (X + tw / 2, Y - Ht), (X, Y - Ht + th / 2), (X - tw / 2, Y - Ht)]
            left = [(X - tw / 2, Y - Ht), (X, Y - Ht + th / 2), (X, Y + th / 2), (X - tw / 2, Y)]
            right = [(X + tw / 2, Y - Ht), (X, Y - Ht + th / 2), (X, Y + th / 2), (X + tw / 2, Y)]
            d.polygon(left, fill=shade(base, 0.60))
            d.polygon(right, fill=shade(base, 0.80))
            d.polygon(top, fill=shade(base, 1.0))
    out = img.resize((W, H), Image.LANCZOS)
    out = ImageChops.multiply(out, _vig)
    return out


def render_bytes(k):
    return render(k).tobytes()


def main():
    if "--test" in sys.argv:
        os.makedirs("test4k", exist_ok=True)
        a = render(0)
        a.save("test4k/f0.png")
        render(FRAMES // 4).save("test4k/f1.png")
        b = render(FRAMES)
        diff = ImageChops.difference(a, b).getbbox()
        print("loop identical:", diff is None, "size", a.size, "N", N)
        return
    os.makedirs("out", exist_ok=True)
    name = f"out/stock_v{VARIANT}.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv",
           "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-movflags", "+faststart", name]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    workers = max(1, os.cpu_count() or 1)
    batch = workers * 2
    with Pool(workers, initializer=init) as pool:
        for start in range(0, FRAMES, batch):
            for b in pool.imap(render_bytes, range(start, min(start + batch, FRAMES))):
                p.stdin.write(b)
    p.stdin.close()
    p.wait()
    print("done", name)


if __name__ == "__main__":
    main()
