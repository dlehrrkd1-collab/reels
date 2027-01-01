"""@healthdailry.jp 릴스 생성기.

그림(배경, 카드, 이모지)과 배경음악을 모두 코드로 직접 만들어서
외부 소재나 저작권 걱정 없이 9:16 릴스를 만든다.

사용법:  python3 make_reels.py            # 10편 전부
         python3 make_reels.py 01 07      # 번호로 일부만
"""
import math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from content import REELS

W, H, FPS = 1080, 1920, 30
HANDLE = "@healthdailry.jp"
SERIES = "1日1習慣"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
INK = (43, 43, 51)

HOOK_T, TIP_T, CTA_T, FADE_T, POP_T = 2.4, 3.0, 2.8, 0.25, 0.38


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def font(path, size):
    return ImageFont.truetype(path, size, index=0)  # index 0 = Noto Sans CJK JP


# ---------- 그림 요소 ----------
def text_img(text, path, size, fill, max_w=900, spacing=0.22):
    while True:
        f = font(path, size)
        lines = text.split("\n")
        widths = [f.getlength(l) for l in lines]
        if max(widths) <= max_w or size <= 30:
            break
        size -= 4
    lh = int(size * (1 + spacing))
    w = int(max(widths)) + 8
    h = lh * len(lines) + int(size * 0.3)
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        d.text(((w - widths[i]) / 2, i * lh), l, font=f, fill=fill)
    return im.crop(im.getbbox())


def card(content, pad_x=64, pad_y=48, radius=48, bg=(255, 255, 255, 235), shadow=True):
    cw, ch = content.size
    w, h = cw + pad_x * 2, ch + pad_y * 2
    m = 30
    im = Image.new("RGBA", (w + m * 2, h + m * 2))
    if shadow:
        sh = Image.new("RGBA", im.size)
        ImageDraw.Draw(sh).rounded_rectangle((m, m + 10, m + w, m + h + 10), radius, fill=(0, 0, 0, 40))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(14)))
    ImageDraw.Draw(im).rounded_rectangle((m, m, m + w, m + h), radius, fill=bg)
    im.alpha_composite(content, (m + pad_x, m + pad_y))
    return im


def pill(text, size, fg, bg, pad_x=34, pad_y=14):
    t = text_img(text, BOLD, size, fg, max_w=980)
    w, h = t.width + pad_x * 2, t.height + pad_y * 2
    im = Image.new("RGBA", (w, h))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=bg)
    im.alpha_composite(t, (pad_x, pad_y))
    return im


def emoji_img(e, size):
    f = ImageFont.truetype(EMOJI, 109)
    im = Image.new("RGBA", (160, 160))
    ImageDraw.Draw(im).text((10, 10), e, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    s = size / max(im.size)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)


def badge(n, accent, d=128):
    im = Image.new("RGBA", (d, d))
    ImageDraw.Draw(im).ellipse((0, 0, d - 1, d - 1), fill=accent + (255,))
    t = text_img(str(n), BOLD, 78, (255, 255, 255))
    im.alpha_composite(t, ((d - t.width) // 2, (d - t.height) // 2 - 4))
    return im


def background(c1, c2, accent, seed):
    bh = H + 400
    top, bot = np.array(hexrgb(c1), float), np.array(hexrgb(c2), float)
    g = np.linspace(0, 1, bh)[:, None]
    arr = (top * (1 - g) + bot * g)[:, None, :].repeat(W, axis=1).astype(np.uint8)
    im = Image.fromarray(arr, "RGB").convert("RGBA")
    blobs = Image.new("RGBA", im.size)
    d = ImageDraw.Draw(blobs)
    rnd = random.Random(seed)
    for _ in range(7):
        r = rnd.randint(140, 320)
        x, y = rnd.randint(-100, W + 100), rnd.randint(0, bh)
        col = accent if rnd.random() < 0.5 else (255, 255, 255)
        d.ellipse((x - r, y - r, x + r, y + r), fill=col + (rnd.randint(28, 60),))
    return Image.alpha_composite(im, blobs.filter(ImageFilter.GaussianBlur(60)))


# ---------- 애니메이션 ----------
def ease_out_back(p):
    c1, c3 = 1.4, 2.4
    return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2


def place(frame, el, cx, cy, p):
    if p <= 0:
        return
    if p >= 1:
        frame.alpha_composite(el, (int(cx - el.width / 2), int(cy - el.height / 2)))
        return
    s = 0.82 + 0.18 * ease_out_back(p)
    w, h = max(1, int(el.width * s)), max(1, int(el.height * s))
    e = el.resize((w, h), Image.BILINEAR)
    a = min(1.0, p * 1.6)
    if a < 1:
        e.putalpha(e.getchannel("A").point(lambda v: int(v * a)))
    frame.alpha_composite(e, (int(cx - w / 2), int(cy - h / 2)))


def build_scenes(r, accent):
    dark = tuple(int(c * 0.72) for c in accent)
    soft = accent + (46,)
    scenes = []
    # 1) 후킹
    scenes.append((HOOK_T, [
        (emoji_img(r["hook_emoji"], 300), 540, 640, 0.0),
        (card(text_img(r["hook"], BOLD, 108, INK, max_w=880), pad_y=56), 540, 1060, 0.12),
    ]))
    # 2~4) 팁
    for i, (e, main, sub) in enumerate(r["tips"], 1):
        scenes.append((TIP_T, [
            (badge(i, accent), 540, 450, 0.0),
            (emoji_img(e, 300), 540, 720, 0.08),
            (card(text_img(main, BOLD, 92, INK, max_w=860)), 540, 1090, 0.2),
            (pill(sub, 48, dark, soft), 540, 1330, 0.45),
        ]))
    # 5) 저장 유도
    els = [(emoji_img("🔖", 260), 540, 640, 0.0),
           (card(text_img("保存して\n試してみてね", BOLD, 104, INK), pad_y=56), 540, 1010, 0.12)]
    y = 1250
    if r.get("note"):
        els.append((pill(r["note"], 48, dark, soft), 540, y, 0.35))
        y += 110
    els.append((text_img("フォローで毎日ひとつ健康習慣", BOLD, 46, dark), 540, y, 0.5))
    scenes.append((CTA_T, els))
    return scenes


def render_scene(base, elements, t):
    f = base.copy()
    for el, cx, cy, delay in elements:
        place(f, el, cx, cy, (t - delay) / POP_T)
    return f


# ---------- 배경음악 (직접 합성) ----------
def music(path, dur, transpose, seed):
    sr = 44100
    n = int(sr * dur)
    t = np.arange(n) / sr
    base = 261.63 * 2 ** (transpose / 12)
    chords = [[0, 4, 7, 11], [-3, 0, 4, 7], [-7, -3, 0, 4], [-5, -1, 2, 7]]  # Cmaj7 Am7 Fmaj7 G
    seg = dur / len(chords)
    pad = np.zeros(n)
    for ci, ch in enumerate(chords):
        env = np.clip(np.minimum((t - ci * seg) / 0.6, (ci * seg + seg + 0.6 - t) / 0.8), 0, 1)
        for st in ch:
            fr = base * 2 ** (st / 12) / 2
            pad += env * (np.sin(2 * np.pi * fr * t) + 0.6 * np.sin(2 * np.pi * fr * 1.004 * t)) * 0.035
    pl = np.zeros(n)
    rnd = random.Random(seed)
    step = 0.375
    k = 0
    while k * step < dur - 0.3:
        s = int(k * step * sr)
        ch = chords[min(len(chords) - 1, int(k * step / seg))]
        fr = base * 2 ** (rnd.choice(ch) / 12) * (2 if rnd.random() < 0.35 else 1)
        L = int(sr * 1.2)
        tt = np.arange(min(L, n - s)) / sr
        note = (np.sin(2 * np.pi * fr * tt) + 0.25 * np.sin(4 * np.pi * fr * tt)) * np.exp(-tt * 5)
        pl[s:s + len(tt)] += note * (0.09 if k % 2 == 0 else 0.06)
        k += 1
    mix = pad + pl
    d = int(0.28 * sr)
    left = mix.copy(); left[d:] += 0.3 * mix[:-d]
    right = mix.copy(); right[d + 900:] += 0.3 * mix[:-(d + 900)]
    st = np.stack([left, right], 1)
    fade = np.minimum(1, np.minimum(t / 0.5, (dur - t) / 1.2))[:, None]
    st = st * fade
    st = st / (np.abs(st).max() + 1e-9) * 0.5
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


# ---------- 한 편 만들기 ----------
def make(idx, r):
    c1, c2, acc = r["colors"]
    accent = hexrgb(acc)
    no = f"#{idx:02d}"
    bg = background(c1, c2, accent, seed=idx)
    overlay = Image.new("RGBA", (W, H))
    tag = pill(f"{SERIES} {no}｜{r['tag']}", 40, (255, 255, 255), accent + (255,))
    overlay.alpha_composite(tag, ((W - tag.width) // 2, 150))
    wm = text_img(HANDLE, BOLD, 38, INK + (120,))
    overlay.alpha_composite(wm, ((W - wm.width) // 2, 1480))

    scenes = build_scenes(r, accent)
    total = sum(d for d, _ in scenes)
    os.makedirs(OUT, exist_ok=True)
    base_name = os.path.join(OUT, r["slug"])
    wav = base_name + ".wav"
    music(wav, total, transpose=[0, 2, -3, 5, -1][idx % 5], seed=idx)

    ff = subprocess.Popen([
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", base_name + ".mp4",
    ], stdin=subprocess.PIPE)

    nframes = int(round(total * FPS))
    starts = np.cumsum([0] + [d for d, _ in scenes])
    transparent = Image.new("RGBA", (W, H))
    prev_final = None
    cur = -1
    for fi in range(nframes):
        t = fi / FPS
        si = int(np.searchsorted(starts, t, side="right") - 1)
        si = min(si, len(scenes) - 1)
        if si != cur:
            if cur >= 0:
                prev_final = render_scene(transparent, scenes[cur][1], 99)
            cur = si
        lt = t - starts[si]
        y_off = int(200 + 160 * math.sin(2 * math.pi * t / 14))
        frame = bg.crop((0, y_off, W, y_off + H))
        frame.alpha_composite(overlay)
        layer = render_scene(transparent, scenes[si][1], lt)
        if prev_final is not None and lt < FADE_T:
            k = lt / FADE_T
            old = prev_final.copy()
            old.putalpha(old.getchannel("A").point(lambda v: int(v * (1 - k))))
            frame.alpha_composite(old)
        frame.alpha_composite(layer)
        # 진행 바
        d = ImageDraw.Draw(frame)
        d.rounded_rectangle((60, 90, W - 60, 100), 5, fill=(255, 255, 255, 160))
        d.rounded_rectangle((60, 90, 60 + int((W - 120) * (t / total)), 100), 5, fill=accent + (255,))
        if fi == int(HOOK_T * FPS * 0.8):
            frame.convert("RGB").save(base_name + "_cover.jpg", quality=92)
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait()
    os.remove(wav)
    with open(base_name + "_caption.txt", "w", encoding="utf-8") as fp:
        fp.write(f"{r['caption']}\n\n保存して、今日ひとつ試してみてね🌿\nフォローで毎日ひとつ健康習慣をお届けします\n\n{r['tags']}\n")
    print("done", r["slug"], f"{total:.1f}s")


if __name__ == "__main__":
    want = set(sys.argv[1:])
    for i, r in enumerate(REELS, 1):
        if not want or f"{i:02d}" in want:
            make(i, r)
