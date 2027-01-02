"""v3: 오리지널 캐릭터 '헬시'가 직접 움직이는 애니메이션 릴스 + 효과음.

사용법:  python3 make_reels_v3.py [01 03 07]
"""
import math, os, random, subprocess, sys, wave
import numpy as np
import cairo
from PIL import Image, ImageDraw

import character as C
from character import pose_at, arms_to, ease
from make_reels import W, H, FPS, BOLD, HANDLE, font, emoji_img, hexrgb, music

OUT = os.environ.get("REELS_OUT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "out_v3")
INK = (43, 43, 51)
SR = 44100


# ---------------- 글자 ----------------
def caption(text, size, accent=None, fg=INK):
    """흰 테두리 굵은 글자. accent가 있으면 색 배경 강조."""
    lines = text.split("\n")
    imgs = []
    for ln in lines:
        s = size
        f = font(BOLD, s)
        while f.getlength(ln) > 960 and s > 50:
            s -= 4; f = font(BOLD, s)
        tw = int(f.getlength(ln))
        im = Image.new("RGBA", (tw + 80, int(s * 1.5) + 20))
        d = ImageDraw.Draw(im)
        if accent:
            d.rounded_rectangle((0, 6, im.width - 1, im.height - 2), 24, fill=accent + (255,))
            d.text((40, 8), ln, font=f, fill=(255, 255, 255))
        else:
            d.text((40, 8), ln, font=f, fill=fg, stroke_width=10, stroke_fill=(255, 255, 255))
        imgs.append(im.crop(im.getbbox()))
    gap = 12
    w = max(i.width for i in imgs); h = sum(i.height for i in imgs) + gap * (len(imgs) - 1)
    out = Image.new("RGBA", (w, h)); y = 0
    for i in imgs:
        out.alpha_composite(i, ((w - i.width) // 2, y)); y += i.height + gap
    return out


def pop_in(frame, el, cx, cy, p):
    if p <= 0:
        return
    p = min(1.0, p)
    s = 1 + 0.35 * (1 - p) ** 3 * (1 if p < 1 else 0)
    e = el if p >= 1 else el.resize((max(1, int(el.width * s)), max(1, int(el.height * s))), Image.BILINEAR)
    if p < 1:
        e = e.copy(); e.putalpha(e.getchannel("A").point(lambda v: int(v * min(1, p * 2.5))))
    frame.alpha_composite(e, (int(cx - e.width / 2), int(cy - e.height / 2)))


# ---------------- 효과음 ----------------
def _env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t * d)


def snd(name):
    rng = np.random.default_rng(abs(hash(name)) % 1000)
    if name == "pop":
        n = int(.12 * SR); t = np.arange(n) / SR
        return np.sin(2 * np.pi * (500 + 900 * t / .12) * t) * _env(n, .003, 35) * .6
    if name == "whoosh":
        n = int(.35 * SR); t = np.arange(n) / SR
        x = rng.standard_normal(n); k = np.ones(25) / 25; x = np.convolve(x, k, "same")
        return x * np.sin(np.pi * t / .35) ** 2 * .9
    if name == "sparkle":
        out = np.zeros(int(.8 * SR))
        for i, f in enumerate([1568, 2093, 2637, 3136]):
            s = int(i * .07 * SR); n = len(out) - s; t = np.arange(n) / SR
            out[s:] += np.sin(2 * np.pi * f * t) * np.exp(-t * 7) * .22
        return out
    if name == "gulp":
        n = int(.18 * SR); t = np.arange(n) / SR
        return np.sin(2 * np.pi * (320 - 900 * t) * t) * _env(n, .005, 18) * .7
    if name == "slide_up":
        n = int(.7 * SR); t = np.arange(n) / SR
        f = 300 + 900 * (t / .7) ** 1.5
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / .7) * .35
    if name == "boing":
        n = int(.5 * SR); t = np.arange(n) / SR
        f = 180 + 120 * np.exp(-t * 6) * np.sin(2 * np.pi * 12 * t)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5) * .6
    if name == "ding":
        n = int(1.2 * SR); t = np.arange(n) / SR
        return (np.sin(2 * np.pi * 1318 * t) + .5 * np.sin(2 * np.pi * 2636 * t)) * np.exp(-t * 4) * .3
    if name == "tick":
        n = int(.05 * SR); t = np.arange(n) / SR
        return np.sin(2 * np.pi * 2200 * t) * np.exp(-t * 90) * .45
    if name in ("breath_in", "breath_out"):
        n = int(1.2 * SR); t = np.arange(n) / SR
        x = np.convolve(rng.standard_normal(n), np.ones(40) / 40, "same")
        env = (t / 1.2) if name == "breath_in" else (1 - t / 1.2)
        return x * np.sin(np.pi * t / 1.2) * (0.4 + 0.6 * env) * 1.2
    if name == "snore":
        n = int(1.0 * SR); t = np.arange(n) / SR
        return np.sin(2 * np.pi * 90 * t) * (1 + np.sin(2 * np.pi * 30 * t)) * np.sin(np.pi * t) * .25
    if name == "bubble":
        n = int(.1 * SR); t = np.arange(n) / SR
        return np.sin(2 * np.pi * (700 + 2500 * t) * t) * _env(n, .002, 40) * .4
    if name == "yawn":
        n = int(.9 * SR); t = np.arange(n) / SR
        f = 220 + 80 * np.sin(np.pi * t / .9) - 60 * t
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) + .3 * np.sin(4 * np.pi * np.cumsum(f) / SR)
        return x * np.sin(np.pi * t / .9) * .3
    raise KeyError(name)


def mix_audio(path, events, dur, bgm_seed):
    n = int(dur * SR)
    tmp = path + ".bgm.wav"
    music(tmp, dur, transpose=bgm_seed % 5, seed=bgm_seed)
    with wave.open(tmp) as w:
        bg = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(float) / 32767
    os.remove(tmp)
    out = np.zeros((n, 2))
    out[:len(bg)] += bg[:n] * 0.35
    for t0, name, vol in events:
        s = int(t0 * SR)
        x = snd(name) * vol
        L = min(len(x), n - s)
        if L > 0:
            out[s:s + L, 0] += x[:L]; out[s:s + L, 1] += x[:L]
    out = np.clip(out / max(1.0, np.abs(out).max() / 0.9), -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())


# ---------------- 배경·소품 (cairo) ----------------
def rgb(h):
    return tuple(c / 255 for c in hexrgb(h))


def room(ctx, wall_top, wall_bot, floor, dark=0.0):
    g = cairo.LinearGradient(0, 0, 0, 1560)
    g.add_color_stop_rgb(0, *wall_top); g.add_color_stop_rgb(1, *wall_bot)
    ctx.set_source(g); ctx.rectangle(0, 0, W, 1560); ctx.fill()
    ctx.set_source_rgb(*floor); ctx.rectangle(0, 1540, W, H - 1540); ctx.fill()
    ctx.set_source_rgba(0, 0, 0, .08); ctx.rectangle(0, 1540, W, 14); ctx.fill()
    if dark > 0:
        ctx.set_source_rgba(0.05, 0.05, 0.2, dark); ctx.paint()


def window(ctx, x, y, w, h, sky, open_p, night=False):
    ctx.set_source_rgb(*sky); ctx.rectangle(x, y, w, h); ctx.fill()
    if night:
        ctx.set_source_rgb(1, .95, .7)
        ctx.arc(x + w * .7, y + h * .3, 50, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgb(*sky); ctx.arc(x + w * .7 + 24, y + h * .3 - 16, 46, 0, 2 * math.pi); ctx.fill()
        for sx, sy in ((.2, .2), (.35, .6), (.5, .15), (.15, .75)):
            star(ctx, x + w * sx, y + h * sy, 10, (1, 1, .85, .9))
    else:
        ctx.set_source_rgba(1, .9, .4, .9 * open_p)
        ctx.arc(x + w * .65, y + h * .35, 60, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(18); ctx.rectangle(x, y, w, h); ctx.stroke()
    ctx.set_line_width(10); ctx.move_to(x + w / 2, y); ctx.line_to(x + w / 2, y + h); ctx.stroke()
    # 커튼
    cw = (w / 2 + 30) * (1 - 0.78 * open_p)
    for side in (-1, 1):
        cx0 = x - 30 if side < 0 else x + w + 30 - cw
        ctx.set_source_rgb(.98, .6, .55); ctx.rectangle(cx0, y - 40, cw, h + 80); ctx.fill()
        ctx.set_source_rgba(0, 0, 0, .12); ctx.set_line_width(6)
        for k in range(1, 4):
            xx = cx0 + cw * k / 4; ctx.move_to(xx, y - 40); ctx.line_to(xx, y + h + 40); ctx.stroke()
    ctx.set_source_rgb(.55, .4, .3); ctx.set_line_width(14)
    ctx.move_to(x - 50, y - 40); ctx.line_to(x + w + 50, y - 40); ctx.stroke()


def sunbeams(ctx, x, y, a):
    if a <= 0:
        return
    for k in range(5):
        ang = 0.5 + k * 0.12
        ctx.move_to(x, y)
        ctx.line_to(x + 1800 * math.cos(ang - .04), y + 1800 * math.sin(ang - .04))
        ctx.line_to(x + 1800 * math.cos(ang + .04), y + 1800 * math.sin(ang + .04))
        ctx.close_path()
        ctx.set_source_rgba(1, .95, .6, .18 * a); ctx.fill()


def star(ctx, x, y, r, rgba, rot=0.0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    ctx.move_to(0, -r)
    for k in range(4):
        a1 = math.pi / 2 * k + math.pi / 4; a2 = math.pi / 2 * (k + 1)
        ctx.line_to(r * .3 * math.sin(a1), -r * .3 * math.cos(a1)); ctx.line_to(r * math.sin(a2), -r * math.cos(a2))
    ctx.close_path(); ctx.set_source_rgba(*rgba); ctx.fill(); ctx.restore()


def sparkles(ctx, cx, cy, t, n=6, spread=300, col=(1, .85, .2)):
    rnd = random.Random(int(cx + cy))
    for k in range(n):
        ph = rnd.random() * 6
        a = max(0, math.sin(t * 5 + ph))
        star(ctx, cx + rnd.uniform(-spread, spread), cy + rnd.uniform(-spread * .6, spread * .6), 18 + 16 * a,
             col + (a,), rot=t)


def zzz(ctx, x, y, t, a=1.0):
    ctx.select_font_face("Noto Sans CJK JP", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    for k in range(3):
        ph = (t * .8 + k / 3) % 1
        ctx.set_font_size(50 + 30 * k)
        ctx.set_source_rgba(.35, .4, .8, a * math.sin(math.pi * ph))
        ctx.move_to(x + 40 * k + 20 * ph, y - 70 * k - 80 * ph); ctx.show_text("Z")


def motion_lines(ctx, x, y, a, n=3, length=60, vertical=False):
    if a <= 0:
        return
    ctx.set_source_rgba(.3, .3, .35, .6 * a); ctx.set_line_width(8); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(n):
        off = (k - (n - 1) / 2) * 34
        if vertical:
            ctx.move_to(x + off, y); ctx.line_to(x + off, y + length)
        else:
            ctx.move_to(x, y + off); ctx.line_to(x + length, y + off)
        ctx.stroke()


def glass_held(level, tilt):
    def f(ctx, hand, ang, side):
        ctx.save(); ctx.translate(hand[0] - 10, hand[1] - 40); ctx.rotate(tilt)
        w, h = 70, 110
        ctx.move_to(-w / 2, -h / 2); ctx.line_to(w / 2, -h / 2); ctx.line_to(w / 2 - 10, h / 2); ctx.line_to(-w / 2 + 10, h / 2)
        ctx.close_path(); ctx.set_source_rgba(.85, .95, 1, .8); ctx.fill_preserve()
        ctx.set_source_rgb(.2, .2, .25); ctx.set_line_width(5); ctx.stroke()
        if level > 0.02:
            top = h / 2 - h * .85 * level
            ctx.move_to(-w / 2 + 8, top); ctx.line_to(w / 2 - 8, top); ctx.line_to(w / 2 - 12, h / 2 - 4); ctx.line_to(-w / 2 + 12, h / 2 - 4)
            ctx.close_path(); ctx.set_source_rgba(.35, .7, 1, .85); ctx.fill()
        ctx.restore()
    return f


def air_stream(ctx, x0, y0, x1, y1, t, inward, col=(.45, .75, 1)):
    for k in range(6):
        ph = (t * 1.6 + k / 6) % 1
        p = ph if inward else ph
        x = x1 + (x0 - x1) * (1 - p) if inward else x0 + (x1 - x0) * p
        y = y1 + (y0 - y1) * (1 - p) if inward else y0 + (y1 - y0) * p
        y += 18 * math.sin(p * 8 + k)
        ctx.set_source_rgba(*col, math.sin(math.pi * p) * .9)
        ctx.arc(x, y, 14 - 6 * p if inward else 8 + 8 * p, 0, 2 * math.pi); ctx.fill()


def cushion(ctx, x, y):
    ctx.save(); ctx.translate(x, y); ctx.scale(150, 60)
    ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgb(.6, .8, .95); ctx.fill_preserve()
    ctx.set_source_rgb(.2, .2, .25); ctx.set_line_width(6); ctx.stroke()


def counter_ring(ctx, x, y, r, p, col):
    ctx.set_line_width(18); ctx.set_source_rgba(1, 1, 1, .7); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.stroke()
    ctx.set_source_rgb(*col); ctx.arc(x, y, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * p); ctx.stroke()


# ---------------- 렌더러 ----------------
class Reel:
    def __init__(self, slug, accent, shirt, seed):
        self.slug, self.accent, self.shirt, self.seed = slug, hexrgb(accent), rgb(shirt), seed
        self.scenes, self.sfx = [], []

    def scene(self, dur, draw, texts, sfx=()):
        t0 = sum(s[0] for s in self.scenes)
        self.scenes.append((dur, draw, texts))
        for t, name, *v in sfx:
            self.sfx.append((t0 + t, name, v[0] if v else 1.0))

    def render(self):
        os.makedirs(OUT, exist_ok=True)
        name = os.path.join(OUT, self.slug)
        total = sum(s[0] for s in self.scenes)
        wav = name + ".wav"
        mix_audio(wav, self.sfx, total, self.seed)
        ff = subprocess.Popen([
            "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
            "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
            name + ".mp4"], stdin=subprocess.PIPE)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        wm = caption(HANDLE, 34, fg=(90, 90, 100))
        save = emoji_img("🔖", 56)
        save_t = caption("保存推奨", 40)
        nf = int(round(total * FPS)); t0 = 0.0; si = 0
        starts = np.cumsum([0] + [s[0] for s in self.scenes])
        for fi in range(nf):
            t = fi / FPS
            si = min(len(self.scenes) - 1, int(np.searchsorted(starts, t, side="right") - 1))
            lt = t - starts[si]
            dur, draw, texts = self.scenes[si]
            ctx = cairo.Context(surf)
            ctx.set_operator(cairo.OPERATOR_SOURCE); ctx.set_source_rgb(1, 1, 1); ctx.paint()
            ctx.set_operator(cairo.OPERATOR_OVER)
            draw(ctx, lt, t)
            # 진행 바
            ctx.set_source_rgba(1, 1, 1, .8); ctx.rectangle(60, 88, W - 120, 12); ctx.fill()
            ctx.set_source_rgb(*[c / 255 for c in self.accent]); ctx.rectangle(60, 88, (W - 120) * t / total, 12); ctx.fill()
            surf.flush()
            buf = np.ndarray((H, W, 4), np.uint8, surf.get_data()).copy()
            # cairo BGRA → PIL RGBA 로 글자 합성
            img = Image.fromarray(buf[:, :, [2, 1, 0, 3]], "RGBA")
            for el, cx, cy, at in texts:
                pop_in(img, el, cx, cy, (lt - at) / 0.25)
            img.alpha_composite(save, (66, 140)); img.alpha_composite(save_t, (136, 140 + (save.height - save_t.height) // 2))
            img.alpha_composite(wm, ((W - wm.width) // 2, 1600))
            if lt < 0.06 and si > 0 and getattr(self, "flash", True):
                img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 90)))
            if fi == 12:
                img.convert("RGB").save(name + "_cover.jpg", quality=92)
            ff.stdin.write(np.asarray(img)[:, :, [2, 1, 0, 3]].tobytes())
        ff.stdin.close(); ff.wait(); os.remove(wav)
        print("done", self.slug, f"{total:.1f}s")


def num_badge(n, accent):
    return caption(f"{n} / 3", 60, accent=accent)


# ================= 01 아침 습관 =================
def reel_01():
    A = "#F08A24"; acc = hexrgb(A)
    R = Reel("01_morning", A, "#FFB45E", 1)
    WALL = (rgb("#FFF3DD"), rgb("#FFE2B8"), rgb("#D9A777"))
    SHIRT = R.shirt
    base = dict(x=600.0, y=1545.0, scale=0.8)
    hook_txt = caption("朝だるい人が\nやってない", 104)
    hook_hl = caption("3つのこと", 104, accent=acc)

    def hook(ctx, lt, t):
        room(ctx, *WALL, dark=0.35)
        window(ctx, 90, 760, 340, 440, rgb("#8FA7C9"), 0)
        keys = [(0, dict(base, eyes="sleepy", mouth="yawn", head_tilt=0.12, dy=10.0,
                         **arms_to(left=(-135, -250), right=(135, -250)))),
                (1.0, dict(eyes="sleepy", mouth="flat", head_tilt=-0.08)), (2.2, dict(head_tilt=0.1))]
        C.draw(ctx, pose_at(keys, lt), SHIRT, t)
        zzz(ctx, 780, 930, t)
    R.scene(2.2, hook, [(hook_txt, 540, 390, 0), (hook_hl, 540, 600, 0)], [(0, "yawn", .9), (0.05, "pop")])

    t1 = caption("カーテンを開けて\n朝日を浴びる", 92)
    def curtain(ctx, lt, t):
        p = ease((lt - 0.4) / 0.7)
        room(ctx, *WALL, dark=0.35 * (1 - p))
        window(ctx, 90, 760, 340, 440, tuple(a + (b - a) * p for a, b in zip(rgb("#8FA7C9"), rgb("#9FD8FF"))), p)
        sunbeams(ctx, 330, 860, p)
        keys = [(0, dict(base, eyes="sleepy", mouth="flat", **arms_to(left=(-250, -760), right=(150, -330)))),
                (0.4, dict(**arms_to(left=(-270, -800), right=(150, -330)))),
                (1.1, dict(eyes="wide", mouth="open", head_tilt=-0.1, **arms_to(left=(-440, -820), right=(150, -330)))),
                (1.6, dict(eyes="happy", mouth="open", **arms_to(left=(-200, -560), right=(260, -780)))),
                (2.6, dict(head_tilt=0.08))]
        C.draw(ctx, pose_at(keys, lt), SHIRT, t)
        if lt > 1.1:
            sparkles(ctx, 620, 720, t, n=6, spread=260)
    R.scene(2.6, curtain, [(num_badge(1, acc), 540, 300, 0), (t1, 540, 460, 0.1)],
            [(0.4, "whoosh"), (1.05, "sparkle"), (1.1, "ding", .6)])

    t2 = caption("コップ1杯の\n水を飲む", 92)
    def water(ctx, lt, t):
        room(ctx, *WALL)
        window(ctx, 90, 760, 340, 440, rgb("#9FD8FF"), 1)
        mouth = (0, -685)
        drink = ease((lt - 0.5) / 0.4) - ease((lt - 1.9) / 0.3)
        hand = (170 + (mouth[0] + 40 - 170) * drink, -420 + (mouth[1] + 30 + 420) * drink)
        level = 1 - 0.9 * ease((lt - 0.9) / 1.0)
        keys = [(0, dict(base, eyes="open", mouth="smile"))]
        pose = pose_at(keys, lt)
        pose.update(arms_to(left=(-150, -330), right=hand, rb=-1))
        drinking = 0.9 < lt < 1.9
        if drinking:
            pose.update(eyes="closed", mouth="o", head_tilt=-0.12)
        elif lt >= 1.9:
            pose.update(eyes="happy", mouth="open")
        C.draw(ctx, pose, SHIRT, t, held=glass_held(level, -0.9 * drink))
        if lt > 2.0:
            sparkles(ctx, 600, 760, t, n=4, spread=220, col=(.4, .75, 1))
    gulps = [(1.0 + 0.3 * k, "gulp", .8) for k in range(3)]
    R.scene(2.6, water, [(num_badge(2, acc), 540, 300, 0), (t2, 540, 460, 0.1), (caption("ぷはー！", 80, accent=acc), 860, 900, 2.0)],
            [(0.45, "whoosh", .6)] + gulps + [(2.0, "pop")])

    t3 = caption("ベッドの上で\n大きく伸び", 92)
    def stretch(ctx, lt, t):
        room(ctx, *WALL)
        window(ctx, 90, 760, 340, 440, rgb("#9FD8FF"), 1)
        keys = [(0, dict(base, eyes="open", mouth="smile")),
                (0.35, dict(l_sh=2.55, l_el=0.1, r_sh=2.55, r_el=0.1, dy=-25.0, eyes="closed", mouth="open", chest=1.05)),
                (1.3, dict(rot=0.12)), (1.8, dict(rot=-0.12)), (2.3, dict(rot=0.0, eyes="happy"))]
        C.draw(ctx, pose_at(keys, lt), SHIRT, t)
        if lt > 0.4:
            motion_lines(ctx, 330, 760, 1, vertical=True, length=-70)
            motion_lines(ctx, 870, 760, 1, vertical=True, length=-70)
    R.scene(2.4, stretch, [(num_badge(3, acc), 540, 300, 0), (t3, 540, 460, 0.1), (caption("ぐーっ", 84, accent=acc), 880, 1080, 0.5)],
            [(0.3, "slide_up", .9), (1.3, "pop", .5), (1.8, "pop", .5)])

    def end(ctx, lt, t):
        room(ctx, *WALL)
        window(ctx, 90, 760, 340, 440, rgb("#9FD8FF"), 1)
        wave_a = 2.4 + 0.35 * math.sin(lt * 12)
        pose = pose_at([(0, dict(base, eyes="wink", mouth="open", blink=False))], lt)
        pose.update(r_sh=wave_a, r_el=0.4)
        C.draw(ctx, pose, SHIRT, t)
        sparkles(ctx, 600, 760, t, n=6, spread=300)
    R.scene(1.6, end, [(caption("保存して\n明日の朝やってみてね", 84), 540, 440, 0)], [(0.0, "ding", .7), (0.1, "sparkle")])
    R.render()


# ================= 03 붓기 =================
def reel_03():
    A = "#1F9E89"; acc = hexrgb(A)
    R = Reel("03_mukumi_stretch", A, "#7FD6C2", 3)
    WALL = (rgb("#E9FBF6"), rgb("#CDEFE6"), rgb("#B08B6A"))
    SHIRT = R.shirt
    base = dict(x=540.0, y=1545.0, scale=0.8)

    def hook(ctx, lt, t):
        room(ctx, *WALL)
        k = ease(lt / 0.5)
        pose = pose_at([(0, dict(base, eyes="open", mouth="wavy", sweat=1.0)),
                        (1.2, dict(head_tilt=0.1)), (2.2, dict(head_tilt=-0.05))], lt)
        pose["swell"] = k
        pose.update(arms_to(left=(-190, -180), right=(190, -180)))
        C.draw(ctx, pose, SHIRT, t)
    R.scene(2.2, hook, [(caption("夕方、脚が\nパンパンの人", 104), 540, 380, 0),
                        (caption("30秒でできること", 96, accent=acc), 540, 600, 0), (caption("パンパン…", 64), 860, 1380, 0.5)],
            [(0.05, "boing"), (0.6, "boing", .7)])

    def heels(ctx, lt, t):
        room(ctx, *WALL)
        ph = max(0, lt - 0.3)
        up = 0.5 - 0.5 * math.cos(ph * 2 * math.pi * 1.5)
        pose = pose_at([(0, dict(base, eyes="open", mouth="smile"))], lt)
        pose.update(dy=-45 * up, l_toe=up, r_toe=up, swell=max(0, 1 - lt / 2.4),
                    **arms_to(left=(-230, -420), right=(230, -420)))
        if up > .6:
            pose.update(eyes="happy", mouth="open")
        C.draw(ctx, pose, SHIRT, t)
        motion_lines(ctx, 420, 1470, up, n=2, length=50, vertical=True)
        motion_lines(ctx, 660, 1470, up, n=2, length=50, vertical=True)
        cnt = min(20, int(ph * 1.5 * 20 / 3.3) + 1) if lt > 0.3 else 0
        if cnt:
            ctx.select_font_face("Noto Sans CJK JP", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(110); ctx.set_source_rgb(*[c / 255 for c in acc])
            ctx.move_to(780, 1000); ctx.show_text(str(cnt))
    pops = [(0.3 + k / 1.5, "pop", .7) for k in range(4)]
    R.scene(2.8, heels, [(num_badge(1, acc), 540, 300, 0), (caption("かかとの上げ下げ\n20回", 92), 540, 470, 0.1)], pops)

    def ankle(ctx, lt, t):
        room(ctx, *WALL)
        a = lt * 2 * math.pi * 1.2
        pose = pose_at([(0, dict(base, eyes="open", mouth="smile"))], lt)
        pose.update(r_hip=0.55, r_knee=-0.35, r_foot=0.5 * math.sin(a), l_hip=0.0, dy=0.0,
                    **arms_to(left=(-260, -480), right=(260, -480)))
        C.draw(ctx, pose, SHIRT, t)
        # 회전 화살표
        fx, fy = 540 + 0.8 * 250, 1545 - 0.8 * 60
        ctx.set_source_rgb(*[c / 255 for c in acc]); ctx.set_line_width(12); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(fx, fy, 95, a, a + 4.6); ctx.stroke()
        ex, ey = fx + 95 * math.cos(a + 4.6), fy + 95 * math.sin(a + 4.6)
        ctx.arc(ex, ey, 16, 0, 2 * math.pi); ctx.fill()
    R.scene(2.8, ankle, [(num_badge(2, acc), 540, 300, 0), (caption("足首をゆっくり回す\n左右10回ずつ", 88), 540, 470, 0.1)],
            [(0.2, "whoosh", .6), (1.0, "whoosh", .6), (1.8, "whoosh", .6)])

    def legs_up(ctx, lt, t):
        room(ctx, rgb("#DCE6FF"), rgb("#C2D0F5"), rgb("#8D7BAA"))
        window(ctx, 650, 700, 300, 360, rgb("#2B3A6B"), 1, night=True)
        up = ease((lt - 0.3) / 0.6)
        # 침대
        ctx.set_source_rgb(.55, .42, .35); ctx.rectangle(70, 1290, 940, 200); ctx.fill()
        ctx.set_source_rgb(1, 1, 1); ctx.rectangle(70, 1270, 940, 60); ctx.fill()
        ctx.set_source_rgb(.2, .2, .25); ctx.set_line_width(6); ctx.rectangle(70, 1270, 940, 60); ctx.stroke()
        ctx.set_source_rgb(.55, .42, .35); ctx.rectangle(70, 1180, 30, 310); ctx.fill()
        cushion(ctx, 800, 1240 - 180 * up)
        pose = pose_at([(0, dict(x=600.0, y=1400.0 + 0, scale=0.75, rot=-math.pi / 2, eyes="closed", mouth="smile", blink=False))], lt)
        pose.update(l_hip=-0.15 - 0.55 * up, r_hip=0.15 + 0.55 * up, l_knee=0.0, r_knee=0.0,
                    l_sh=0.1, r_sh=0.1)
        C.draw(ctx, pose, SHIRT, t)
        zzz(ctx, 330, 1050, t, a=up)
    R.scene(2.6, legs_up, [(num_badge(3, acc), 540, 300, 0), (caption("寝る前に足を\n少し高くする", 92), 540, 470, 0.1)],
            [(0.3, "slide_up", .6), (1.2, "snore", .8)])

    def end(ctx, lt, t):
        room(ctx, *WALL)
        pose = pose_at([(0, dict(base, eyes="wink", mouth="open", blink=False))], lt)
        pose.update(r_sh=2.4 + 0.35 * math.sin(lt * 12), r_el=0.4)
        C.draw(ctx, pose, SHIRT, t)
        sparkles(ctx, 540, 900, t, n=6, spread=300, col=(.3, .85, .7))
    R.scene(1.6, end, [(caption("保存して\n今夜やってみてね", 88), 540, 440, 0)], [(0, "ding", .7), (0.1, "sparkle")])
    R.render()


# ================= 07 4-7-8 호흡 =================
def reel_07():
    A = "#7A5BD1"; acc = hexrgb(A)
    R = Reel("07_478_breathing", A, "#B9A6F0", 7)
    NIGHT = (rgb("#3A3F73"), rgb("#2A2E5A"), rgb("#4B4470"))
    SHIRT = R.shirt
    base = dict(x=540.0, y=1545.0, scale=0.8)
    nose = (540, 1545 - 0.8 * 745)

    def hook(ctx, lt, t):
        room(ctx, *NIGHT)
        window(ctx, 80, 720, 300, 380, rgb("#1B2147"), 1, night=True)
        pose = pose_at([(0, dict(base, eyes="wide", mouth="flat", sweat=.8, blink=False)),
                        (1.0, dict(head_tilt=0.1)), (2.0, dict(head_tilt=-0.1))], lt)
        pose.update(arms_to(left=(-150, -330), right=(150, -330)))
        C.draw(ctx, pose, SHIRT, t)
        ctx.select_font_face("Noto Sans CJK JP", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(70); ctx.set_source_rgba(1, 1, 1, .85); ctx.move_to(740, 860); ctx.show_text("2:00 AM")
    R.scene(2.2, hook, [(caption("眠れない夜は", 104), 540, 360, 0), (caption("この呼吸", 104), 540, 520, 0),
                        (caption("「4-7-8」", 110, accent=acc), 540, 700, 0.15)], [(0.0, "tick"), (0.5, "tick"), (1.0, "tick"), (1.5, "tick"), (0.15, "pop")])

    def phase(label, secs, kind):
        def draw(ctx, lt, t):
            room(ctx, *NIGHT)
            window(ctx, 80, 720, 300, 380, rgb("#1B2147"), 1, night=True)
            p = min(1, lt / 2.4)
            if kind == "in":
                chest, mouth, cheeks = 1.0 + 0.12 * ease(p), "flat", 0.0
            elif kind == "hold":
                chest, mouth, cheeks = 1.12, "flat", 0.8
            else:
                chest, mouth, cheeks = 1.12 - 0.12 * ease(p), "o", 0.0
            pose = pose_at([(0, dict(base, eyes="closed", blink=False))], lt)
            pose.update(chest=chest, mouth=mouth, cheeks=cheeks, dy=-10 * (chest - 1) * 8,
                        **arms_to(left=(-70, -400), right=(70, -400)))
            C.draw(ctx, pose, SHIRT, t)
            if kind == "in":
                air_stream(ctx, nose[0] - 330, nose[1] - 60, nose[0], nose[1] + 10, t, True)
            elif kind == "out":
                air_stream(ctx, nose[0], nose[1] + 80, nose[0] + 380, nose[1] + 40, t, False, col=(.8, .8, 1))
            # 카운트 링 (실제 초를 빨리 감아서 표시)
            k = min(secs, int(p * secs) + 1)
            counter_ring(ctx, 860, 1040, 95, p, [c / 255 for c in acc])
            ctx.select_font_face("Noto Sans CJK JP", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(100); ctx.set_source_rgb(1, 1, 1)
            ext = ctx.text_extents(str(k)); ctx.move_to(860 - ext.width / 2 - ext.x_bearing, 1040 + ext.height / 2); ctx.show_text(str(k))
        return draw

    ticks = lambda n: [(2.4 * k / n, "tick", .6) for k in range(n)]
    R.scene(2.6, phase("in", 4, "in"), [(num_badge(1, acc), 540, 300, 0), (caption("4秒かけて\n鼻から吸う", 92), 540, 470, 0.1)],
            [(0.1, "breath_in", 1.0), (1.3, "breath_in", .6)] + ticks(4))
    R.scene(2.6, phase("hold", 7, "hold"), [(num_badge(2, acc), 540, 300, 0), (caption("7秒\n息を止める", 92), 540, 470, 0.1)],
            [(0.05, "pop")] + ticks(7))
    R.scene(2.6, phase("out", 8, "out"), [(num_badge(3, acc), 540, 300, 0), (caption("8秒かけて\n口からゆっくり吐く", 88), 540, 470, 0.1)],
            [(0.1, "breath_out", 1.0), (1.3, "breath_out", .7)] + ticks(8))

    def end(ctx, lt, t):
        room(ctx, *NIGHT, dark=0.15)
        window(ctx, 80, 720, 300, 380, rgb("#1B2147"), 1, night=True)
        pose = pose_at([(0, dict(base, eyes="closed", mouth="smile", blink=False, head_tilt=0.25,
                                 **arms_to(left=(-70, -400), right=(70, -400))))], lt)
        C.draw(ctx, pose, SHIRT, t)
        zzz(ctx, 730, 1000, t)
    R.scene(1.8, end, [(caption("3〜4回くり返して\nおやすみなさい", 88), 540, 440, 0),
                       (caption("※動画は早送りです", 48), 540, 640, 0.2)], [(0.1, "snore", .8), (0, "ding", .5)])
    R.render()


if __name__ == "__main__":
    want = set(sys.argv[1:]) or {"01", "03", "07"}
    for k, fn in (("01", reel_01), ("03", reel_03), ("07", reel_07)):
        if k in want:
            fn()
