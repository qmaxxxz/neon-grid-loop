import math, os, subprocess, sys, textwrap
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30

SCENES = [
    {"text": "Videos made entirely from code", "hl": "code", "panel": "phone", "dur": 4.0},
    {"text": "No camera. No footage. Just a script.", "hl": "script", "panel": "card", "dur": 5.0,
     "lines": ["> new_scene(crate, crane)", "> add_light(warm)", "> run()"]},
    {"text": "Three steps to a finished clip", "hl": "Three", "panel": "list", "dur": 6.0,
     "items": ["Describe the scene", "Script builds each frame", "Cloud renders the video"]},
    {"text": "The script draws every frame", "hl": "frame", "panel": "card", "dur": 5.0,
     "lines": ["> for frame in range(1200):", ">     draw(frame)", ">     save(frame)"]},
    {"text": "Rendering runs in the cloud", "hl": "cloud", "panel": "ring", "dur": 5.0,
     "items": ["Script", "Frames", "Encode", "Upload"]},
    {"text": "Perfect for stock footage", "hl": "stock", "panel": "phone", "dur": 5.0},
    {"text": "Loop it, export it, sell it", "hl": "sell", "panel": "list", "dur": 5.0,
     "items": ["Seamless loop", "4K export", "Upload to stock sites"]},
    {"text": "Follow for more code art", "hl": "Follow", "panel": "cta", "dur": 4.0,
     "items": ["Follow", "New clips every week"]},
]

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
]
MONO_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/dejavu/DejaVuSansMono.ttf",
]


def font(cands, size):
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


F_CAP = font(FONT_CANDIDATES, 72)
F_UI = font(FONT_CANDIDATES, 34)
F_SM = font(FONT_CANDIDATES, 28)
F_BIG = font(FONT_CANDIDATES, 56)
F_MONO = font(MONO_CANDIDATES, 32)


def make_bg():
    small = Image.new("RGB", (54, 96), (5, 7, 20))
    d = ImageDraw.Draw(small)
    d.ellipse([4, 22, 50, 80], fill=(18, 36, 112))
    small = small.filter(ImageFilter.GaussianBlur(9))
    bg = small.resize((W, H), Image.BICUBIC)
    d = ImageDraw.Draw(bg)
    for x in range(0, W, 90):
        d.line([(x, 0), (x, H)], fill=(10, 16, 44), width=1)
    for y in range(0, H, 90):
        d.line([(0, y), (W, y)], fill=(10, 16, 44), width=1)
    return bg


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def draw_caption(d, text, hl, progress):
    lines = textwrap.wrap(text, 20)
    words_total = sum(len(l.split()) for l in lines)
    shown = int(min(1.0, progress / 0.4) * words_total + 0.999)
    y = 170
    idx = 0
    for line in lines:
        words = line.split()
        space = d.textlength(" ", font=F_CAP)
        widths = [d.textlength(w, font=F_CAP) for w in words]
        total = sum(widths) + space * (len(words) - 1)
        x = (W - total) / 2
        for w, wd in zip(words, widths):
            if idx < shown:
                if w.strip(".,").lower() == hl.lower():
                    d.rounded_rectangle([x - 14, y - 8, x + wd + 14, y + 88], radius=10,
                                        fill=(28, 48, 150), outline=(110, 140, 255), width=3)
                d.text((x, y), w, font=F_CAP, fill=(255, 255, 255))
            x += wd + space
            idx += 1
        y += 110


def crate_scene(t):
    sw, sh = 520, 960
    im = Image.new("RGB", (sw, sh), (215, 195, 165))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, sw, 300], fill=(78, 52, 42))
    d.rectangle([0, 150, sw, 190], fill=(52, 35, 29))
    d.rectangle([0, 300, sw, sh], fill=(215, 195, 165))
    for r in range(17):
        y = 300 + r * 40
        off = (r % 2) * 40
        for c in range(-1, 8):
            x = c * 80 + off
            d.rectangle([x + 3, y + 3, x + 77, y + 37], fill=(172, 82, 60))
    sway = math.sin(t * 1.6) * 14
    hook_y = 360 + math.sin(t * 1.1) * 55
    d.line([(260, 190), (260 + sway * 0.3, hook_y)], fill=(205, 172, 110), width=14)
    x0, x1 = 150 + sway, 370 + sway
    top = hook_y + 120
    ch = 230
    dx, dy = 40, 35
    for tx in (x0 + 10, x1 + dx - 10):
        d.line([(260 + sway * 0.3, hook_y), (tx, top - dy)], fill=(205, 172, 110), width=6)
    d.polygon([(x0, top), (x0 + dx, top - dy), (x1 + dx, top - dy), (x1, top)], fill=(240, 205, 140))
    d.polygon([(x1, top), (x1 + dx, top - dy), (x1 + dx, top + ch - dy), (x1, top + ch)], fill=(168, 128, 74))
    bands = 6
    bh = ch / bands
    for i in range(bands):
        c = (225, 180, 110) if i % 2 == 0 else (205, 160, 95)
        d.rectangle([x0, top + i * bh, x1, top + (i + 1) * bh], fill=c, outline=(110, 75, 40), width=2)
    d.rectangle([0, 880, sw, sh], fill=(28, 70, 50))
    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, sw, sh], radius=36, fill=255)
    out = Image.new("RGB", (sw, sh), (0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out, mask


def panel_phone(frame, d, t, dy, s):
    px, py, pw, ph = (W - 560) // 2, 420 + dy, 560, 1000
    d.rounded_rectangle([px, py, px + pw, py + ph], radius=48, fill=(4, 6, 14), outline=(40, 62, 150), width=4)
    scene, mask = crate_scene(t)
    frame.paste(scene, (px + 20, py + 20), mask)


def panel_card(frame, d, t, dy, s):
    cx, cy, cw, chh = 140, 640 + dy, 800, 460
    d.rounded_rectangle([cx, cy, cx + cw, cy + chh], radius=24, fill=(12, 16, 32), outline=(40, 52, 110), width=3)
    for i, c in enumerate([(235, 90, 80), (240, 190, 70), (90, 200, 110)]):
        d.ellipse([cx + 30 + i * 36, cy + 28, cx + 48 + i * 36, cy + 46], fill=c)
    d.text((cx + 250, cy + 22), "terminal", font=F_SM, fill=(130, 140, 180))
    lines = s.get("lines", [])
    chars = int(t * 16)
    y = cy + 100
    for ln in lines:
        d.text((cx + 40, y), ln[:max(0, chars)], font=F_MONO, fill=(170, 200, 255))
        chars -= len(ln) + 4
        y += 56
    frac = (t * 0.28) % 1.0
    d.rounded_rectangle([cx + 40, cy + 340, cx + cw - 40, cy + 366], radius=13, fill=(30, 38, 76))
    d.rounded_rectangle([cx + 40, cy + 340, cx + 40 + (cw - 80) * frac, cy + 366], radius=13, fill=(80, 120, 255))
    d.text((cx + 40, cy + 385), f"frame {int(frac * 1200)} / 1200", font=F_SM, fill=(130, 140, 180))


def panel_ring(frame, d, t, dy, s):
    cx, cy, r = W // 2, 960 + dy, 330
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(60, 90, 220), width=4)
    chips = s.get("items", [])
    n = max(1, len(chips))
    for i, name in enumerate(chips):
        a = t * 0.5 + i * 2 * math.pi / n - math.pi / 2
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        done = (t * 1.1) > i
        label = name + (" \u2713" if done else "")
        wd = d.textlength(label, font=F_UI)
        d.rounded_rectangle([x - wd / 2 - 24, y - 34, x + wd / 2 + 24, y + 34], radius=18,
                            fill=(16, 24, 60), outline=(110, 140, 255) if done else (50, 64, 120), width=3)
        d.text((x - wd / 2, y - 22), label, font=F_UI, fill=(255, 255, 255) if done else (130, 140, 180))
    d.ellipse([cx - 70, cy - 70, cx + 70, cy + 70], fill=(24, 44, 130))


def panel_list(frame, d, t, dy, s):
    items = s.get("items", [])
    for i, name in enumerate(items):
        a = ease((t - 0.3 - i * 0.7) / 0.4)
        if a <= 0:
            continue
        x0, y0 = 140, 600 + i * 210 + dy + int((1 - a) * 40)
        d.rounded_rectangle([x0, y0, x0 + 800, y0 + 160], radius=28, fill=(12, 16, 40),
                            outline=(70, 100, 230), width=3)
        d.ellipse([x0 + 28, y0 + 38, x0 + 112, y0 + 122], fill=(28, 48, 150))
        d.text((x0 + 58, y0 + 56), str(i + 1), font=F_BIG, fill=(255, 255, 255))
        d.text((x0 + 140, y0 + 56), name, font=F_UI, fill=(255, 255, 255))


def panel_cta(frame, d, t, dy, s):
    items = s.get("items", ["", ""])
    cx, cy, cw, chh = 140, 700 + dy, 800, 420
    d.rounded_rectangle([cx, cy, cx + cw, cy + chh], radius=32, fill=(12, 16, 40),
                        outline=(90, 120, 255), width=4)
    d.text((cx + 60, cy + 70), items[1], font=F_UI, fill=(170, 190, 255))
    pulse = 1 + 0.05 * math.sin(t * 6)
    bw, bh = 520 * pulse, 130 * pulse
    bx, by = W / 2 - bw / 2, cy + 230 - (bh - 130) / 2
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=65, fill=(60, 100, 255))
    wd = d.textlength(items[0], font=F_BIG)
    d.text((W / 2 - wd / 2, by + bh / 2 - 34), items[0], font=F_BIG, fill=(255, 255, 255))


PANELS = {"phone": panel_phone, "card": panel_card, "ring": panel_ring,
          "list": panel_list, "cta": panel_cta}


def render_frame(bg, scene, t):
    frame = bg.copy()
    d = ImageDraw.Draw(frame)
    dur = scene["dur"]
    draw_caption(d, scene["text"], scene["hl"], t / dur)
    dy = int((1 - ease(t / 0.45)) * 90)
    PANELS[scene["panel"]](frame, d, t, dy, scene)
    a = min(1.0, t / 0.25, (dur - t) / 0.25)
    if a < 1.0:
        frame = Image.blend(bg, frame, max(0.0, a))
    return frame


def make_audio(path, starts, total):
    import array, random, wave
    sr = 44100
    n = int(total * sr)
    buf = [0.0] * n
    beat = 60 / 100
    bar = beat * 4
    chords = [(220.00, 261.63, 329.63), (174.61, 220.00, 261.63),
              (261.63, 329.63, 392.00), (196.00, 246.94, 293.66)]
    bass = [110.0, 87.31, 130.81, 98.0]
    tp = 2 * math.pi
    for b in range(int(total / bar) + 1):
        i0 = int(b * bar * sr)
        ch, bs = chords[b % 4], bass[b % 4]
        for k in range(int(bar * sr)):
            i = i0 + k
            if i >= n:
                break
            t = k / sr
            env = min(1.0, t / 0.4) * min(1.0, (bar - t) / 0.4)
            v = sum(math.sin(tp * f * t) for f in ch) * 0.05
            v += 0.12 * math.sin(tp * bs * t)
            buf[i] += v * env
        for bt in (0, 2):
            j0 = i0 + int(bt * beat * sr)
            for k in range(int(0.25 * sr)):
                if j0 + k >= n:
                    break
                t = k / sr
                ph = tp * (50 * t + 90 * (1 - math.exp(-30 * t)) / 30)
                buf[j0 + k] += 0.32 * math.sin(ph) * math.exp(-t * 14)
        for h in range(8):
            if h % 2 == 0:
                continue
            j0 = i0 + int(h * beat / 2 * sr)
            for k in range(int(0.05 * sr)):
                if j0 + k >= n:
                    break
                buf[j0 + k] += random.uniform(-1, 1) * math.exp(-k / sr * 60) * 0.035
    for s0 in starts:
        j0 = int(s0 * sr)
        for k in range(int(0.15 * sr)):
            if j0 + k >= n:
                break
            t = k / sr
            buf[j0 + k] += 0.22 * math.sin(tp * (500 + 700 * t / 0.15) * t) * math.exp(-t * 20)
    out = array.array("h")
    for i, v in enumerate(buf):
        t = i / sr
        g = min(1.0, t / 0.5, (total - t) / 1.0)
        v = max(-1.0, min(1.0, v * g))
        out.append(int(v * 30000))
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(out.tobytes())


MUSIC = False
VOICE = "en-US-AndrewNeural"


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def tts(text, base):
    mp3 = base + ".mp3"
    try:
        subprocess.run(["edge-tts", "--voice", VOICE, "--rate=-5%", "--text", text, "--write-media", mp3],
                       check=True, timeout=90)
        if os.path.exists(mp3) and os.path.getsize(mp3) > 1000:
            return mp3
    except Exception as e:
        print("edge-tts failed, using espeak-ng:", e)
    wav = base + ".wav"
    subprocess.run(["espeak-ng", "-v", "en-us", "-s", "150", "-w", wav, text], check=True)
    return wav


def build_voice(starts, files, total, out):
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for f in files:
        cmd += ["-i", f]
    parts = []
    for i, st in enumerate(starts):
        ms = int((st + 0.4) * 1000)
        parts.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=mono,adelay={ms}|{ms}[a{i}]")
    ins = "".join(f"[a{i}]" for i in range(len(files)))
    parts.append(f"{ins}amix=inputs={len(files)}:normalize=0,apad=whole_dur={total},"
                 f"atrim=0:{total},loudnorm=I=-16:TP=-1.5:LRA=11[v]")
    cmd += ["-filter_complex", ";".join(parts), "-map", "[v]", "-ar", "44100", out]
    subprocess.run(cmd, check=True)


def main():
    bg = make_bg()
    if "--test" in sys.argv:
        os.makedirs("test", exist_ok=True)
        for i, sc in enumerate(SCENES):
            render_frame(bg, sc, sc["dur"] * 0.75).save(f"test/scene{i + 1}.png")
        return
    os.makedirs("out/voice", exist_ok=True)
    files = []
    for i, sc in enumerate(SCENES):
        f = tts(sc.get("say", sc["text"]), f"out/voice/{i}")
        sc["dur"] = max(sc["dur"], probe(f) + 1.0)
        files.append(f)
    starts, acc = [], 0.0
    for sc in SCENES:
        starts.append(acc)
        acc += sc["dur"]
    print("total duration:", round(acc, 1), "s")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
           "-pix_fmt", "yuv420p", "-crf", "18", "out/silent.mp4"]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for sc in SCENES:
        for i in range(int(sc["dur"] * FPS)):
            p.stdin.write(render_frame(bg, sc, i / FPS).tobytes())
    p.stdin.close()
    p.wait()
    build_voice(starts, files, round(acc, 2), "out/voice.wav")
    audio = "out/voice.wav"
    if MUSIC:
        make_audio("out/music.wav", starts, acc)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", audio, "-i", "out/music.wav",
                        "-filter_complex", "[1:a]volume=0.15[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[o]",
                        "-map", "[o]", "out/mix.wav"], check=True)
        audio = "out/mix.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "out/silent.mp4", "-i", audio,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "out/video.mp4"], check=True)


if __name__ == "__main__":
    main()
