"""v2: 7초 안팎, 첫 프레임부터 후킹, 빠른 컷, 반복 재생용.

배경음악 없이 전환 효과음만 넣는다 (인기 음원은 인스타 앱에서 얹기).
사용법:  python3 make_reels_v2.py [번호...]
"""
import math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from content import REELS
from make_reels import W, H, FPS, BOLD, HANDLE, font, emoji_img, hexrgb

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out_v2")
BG = (24, 24, 30)
WHITE = (255, 255, 255)
HOOK_T, TIP_T = 1.6, 1.8

# 더 센 후킹 문장 (마지막 줄이 강조 색)
HOOKS = {
    "01_morning": "朝だるい人が\nやってない\n3つのこと",
    "02_before_sleep": "寝る前スマホの人、\n今日から\nこれに変えて",
    "03_mukumi_stretch": "脚パンパンの人、\n30秒で\nできること",
    "04_jiritsu_signs": "3つ当てはまったら\n自律神経\n乱れてるかも",
    "05_konbini_chokatsu": "コンビニで買える\n腸活食品\nベスト3",
    "06_afternoon_sleepy": "午後の眠気、\nコーヒーの前に\nこれやって",
    "07_478_breathing": "眠れない夜は\nこの呼吸\n「4-7-8」",
    "08_water_timing": "水を飲むなら\nこの3回だけ\n覚えて",
    "09_neck_check": "あなたの首、\n壁で\nチェックして",
    "10_eating_order": "同じごはんでも\n食べる順番を\n変えるだけ",
}


def line_img(text, size, accent, highlight):
    f = font(BOLD, size)
    while f.getlength(text) > 960 and size > 60:
        size -= 6
        f = font(BOLD, size)
    tw = int(f.getlength(text))
    pad_x, pad_y = 28, 10
    im = Image.new("RGBA", (tw + pad_x * 2 + 20, int(size * 1.45) + pad_y * 2))
    d = ImageDraw.Draw(im)
    if highlight:
        d.rounded_rectangle((0, 8, im.width - 1, im.height - 4), 22, fill=accent + (255,))
        d.text((pad_x + 10, pad_y), text, font=f, fill=BG)
    else:
        d.text((pad_x + 10, pad_y), text, font=f, fill=WHITE, stroke_width=6, stroke_fill=BG)
    return im.crop(im.getbbox())


def rays(accent, t):
    """천천히 도는 방사형 줄무늬 배경."""
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    cx, cy, R = W / 2, H * 0.42, 2200
    dim = tuple(int(BG[i] * 0.7 + accent[i] * 0.3) for i in range(3))
    n = 16
    for k in range(n):
        a0 = 2 * math.pi * k / n + t * 0.25
        a1 = a0 + math.pi / n
        d.polygon([(cx, cy), (cx + R * math.cos(a0), cy + R * math.sin(a0)),
                   (cx + R * math.cos(a1), cy + R * math.sin(a1))], fill=dim)
    vign = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vign).ellipse((-300, -200, W + 300, H + 200), fill=255)
    vign = vign.filter(ImageFilter.GaussianBlur(200))
    return Image.composite(im, Image.new("RGB", (W, H), BG), vign)


def slam(p):
    """1.5배에서 1배로 꽂히는 크기 변화."""
    p = max(0.0, min(1.0, p))
    return 1 + 0.5 * (1 - p) ** 3


def put(frame, el, cx, cy, p, dx=0):
    if p <= 0:
        return
    s = slam(p)
    e = el if abs(s - 1) < 1e-3 else el.resize((int(el.width * s), int(el.height * s)), Image.BILINEAR)
    if p < 1:
        a = min(1, p * 2.5)
        e = e.copy()
        e.putalpha(e.getchannel("A").point(lambda v: int(v * a)))
    frame.alpha_composite(e, (int(cx - e.width / 2 + dx * (1 - min(1, p * 1.5)) ** 2), int(cy - e.height / 2)))


def sfx(path, cuts, dur):
    sr = 44100
    n = int(sr * dur)
    out = np.zeros(n)
    rng = np.random.default_rng(7)
    for c in cuts:
        s = int(c * sr)
        L = min(int(0.22 * sr), n - s)
        if L <= 0:
            continue
        tt = np.arange(L) / sr
        whoosh = rng.standard_normal(L) * np.exp(-tt * 18) * 0.25
        whoosh = np.convolve(whoosh, np.ones(12) / 12, "same")
        pop = np.sin(2 * np.pi * (900 - 2500 * tt) * tt) * np.exp(-tt * 30) * 0.35
        out[s:s + L] += whoosh + pop
    out = out / (np.abs(out).max() + 1e-9) * 0.45
    st = np.stack([out, out], 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


def make(idx, r):
    accent = hexrgb(r["colors"][2])
    accent = tuple(min(255, int(c * 1.15)) for c in accent)
    os.makedirs(OUT, exist_ok=True)
    name = os.path.join(OUT, r["slug"])

    hook_lines = HOOKS[r["slug"]].split("\n")
    hook_els = [line_img(l, 118, accent, i == len(hook_lines) - 1) for i, l in enumerate(hook_lines)]
    hook_emoji = emoji_img(r["hook_emoji"], 250)
    tips = []
    for i, (e, main, _) in enumerate(r["tips"], 1):
        lines = main.split("\n")
        tips.append(dict(
            num=line_img(f"{i} / 3", 64, accent, True),
            emoji=emoji_img(e, 420),
            lines=[line_img(l, 104, accent, False) for l in lines],
        ))
    save = emoji_img("🔖", 64)
    save_txt = line_img("保存推奨", 44, accent, False)
    wm = font(BOLD, 36)

    total = HOOK_T + TIP_T * 3
    cuts = [0.0] + [HOOK_T + TIP_T * k for k in range(3)]
    wav = name + ".wav"
    sfx(wav, cuts, total)
    ff = subprocess.Popen([
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "19",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart",
        name + ".mp4"], stdin=subprocess.PIPE)

    nf = int(round(total * FPS))
    for fi in range(nf):
        t = fi / FPS
        fr = rays(accent, t).convert("RGBA")
        if t < HOOK_T:
            lt = t
            # 첫 프레임부터 후킹 문장 전체가 보이도록 p를 높게 시작
            put(fr, hook_emoji, 540, 560, 0.55 + lt / 0.25)
            ys = [900 + k * 190 for k in range(len(hook_els))]
            for k, el in enumerate(hook_els):
                put(fr, el, 540, ys[k], 0.8 + (lt - k * 0.04) / 0.22)
        else:
            k = int((t - HOOK_T) // TIP_T)
            k = min(k, 2)
            lt = t - HOOK_T - k * TIP_T
            tp = tips[k]
            put(fr, tp["num"], 540, 420, lt / 0.18)
            bob = 14 * math.sin(lt * 5)
            put(fr, tp["emoji"], 540, 760 + bob, lt / 0.22)
            for j, el in enumerate(tp["lines"]):
                put(fr, el, 540, 1130 + j * 160, (lt - 0.1 - j * 0.07) / 0.2, dx=300 if j % 2 == 0 else -300)
            # 컷 직후 하얀 번쩍임
            if lt < 0.08:
                fl = Image.new("RGBA", (W, H), (255, 255, 255, int(110 * (1 - lt / 0.08))))
                fr.alpha_composite(fl)
        # 고정 요소: 저장 추천, 계정명, 진행 바
        fr.alpha_composite(save, (70, 150))
        fr.alpha_composite(save_txt, (150, 150 + (save.height - save_txt.height) // 2))
        d = ImageDraw.Draw(fr)
        d.text((W / 2, 1520), HANDLE, font=wm, fill=(255, 255, 255, 150), anchor="mm")
        d.rounded_rectangle((60, 90, W - 60, 100), 5, fill=(255, 255, 255, 60))
        d.rounded_rectangle((60, 90, 60 + int((W - 120) * t / total), 100), 5, fill=accent + (255,))
        if fi == 20:
            fr.convert("RGB").save(name + "_cover.jpg", quality=92)
        ff.stdin.write(fr.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait()
    os.remove(wav)
    print("done", r["slug"], f"{total:.1f}s")


if __name__ == "__main__":
    want = set(sys.argv[1:])
    for i, r in enumerate(REELS, 1):
        if not want or f"{i:02d}" in want:
            make(i, r)
