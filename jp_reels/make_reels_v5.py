"""v5: 기존 10개 주제를 50~60대 시청자용(50대 캐릭터, 큰 글자, 느린 전개)으로 다시 만든 버전.

사용법:  python3 make_reels_v5.py [21 22 ... 30]
"""
import math, os, sys

os.environ.setdefault("REELS_OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "out_v5"))

import cairo
import character as C
from character import pose_at, arms_to, ease
from make_reels import hexrgb, emoji_img
from make_reels_v3 import (Reel, caption, room, window, zzz, sparkles, glass_held, cushion, motion_lines,
                           air_stream, counter_ring, sunbeams, num_badge, rgb)
from make_reels_v4 import (bed, blanket, chair, clock, cross, warm_lines, heads, ending, sub,
                           BASE, LIE, SEAT_DY, S, WALL, NIGHT_WALL, NIGHT_SKY, EVE_SKY)

DAY_SKY = rgb("#9FD8FF")
EVE_WALL = (rgb("#FFF0DF"), rgb("#F8DCC0"), rgb("#C9A98A"))
SEATP = dict(dy=SEAT_DY, l_thigh=.25, r_thigh=.25)
CUR = {"shirt": (0.6, 0.7, 0.8)}


def sx(X):
    return 540 + X * S


def sy(Y, seat=False):
    return 1560 + (SEAT_DY if seat else 0) + Y * S


# ---------- 배경 ----------
def BG(kind):
    def f(ctx, lt, t):
        if kind == "day":
            room(ctx, *WALL); window(ctx, 90, 840, 300, 340, DAY_SKY, 1)
        elif kind == "eve":
            room(ctx, *EVE_WALL); window(ctx, 90, 840, 300, 340, EVE_SKY, 1)
        elif kind == "night":
            room(ctx, *WALL); window(ctx, 90, 840, 300, 340, NIGHT_SKY, 1, night=True)
        elif kind == "dark":
            room(ctx, *NIGHT_WALL); window(ctx, 640, 830, 300, 320, NIGHT_SKY, 1, night=True)
        elif kind == "eve_bed":
            room(ctx, *EVE_WALL); window(ctx, 650, 830, 300, 320, EVE_SKY, 1)
        elif kind == "morning_bed":
            room(ctx, *WALL, dark=0.25); window(ctx, 650, 830, 300, 320, rgb("#8FA7C9"), 0)
        elif kind == "bath":
            room(ctx, rgb("#E3F1F8"), rgb("#CFE6F0"), rgb("#9EC3D3"))
            ctx.set_source_rgba(1, 1, 1, .5); ctx.set_line_width(4)
            for k in range(0, 1560, 90):
                ctx.move_to(0, k); ctx.line_to(1080, k); ctx.stroke()
        else:
            room(ctx, *WALL)
    return f


def actor(bg, mod=None, props=None, seat=False, chair_on=True, lie=False, cover=False, pre=None):
    def draw(ctx, lt, t):
        bg(ctx, lt, t)
        if pre:
            pre(ctx, lt, t)
        if seat and chair_on:
            chair(ctx)
        if lie:
            bed(ctx)
        base = dict(LIE) if lie else dict(BASE, **(SEATP if seat else {}))
        pose = pose_at([(0, base)], lt)
        held = mod(pose, lt, t) if mod else None
        C.draw(ctx, pose, CUR["shirt"], t, held=held)
        if cover:
            blanket(ctx)
        if props:
            props(ctx, lt, t)
    return draw


# ---------- 자주 쓰는 동작 ----------
def drink_mod(level=0.9, start=0.6, end=2.0, warm=False):
    def mod(pose, lt, t):
        sip = ease((lt - start) / 0.5) - ease((lt - end) / 0.4)
        hand = (170 + (40 - 170) * sip, -420 + (-655 + 420) * sip)
        pose.update(arms_to(left=(-150, -330), right=hand, rb=-1))
        if start + 0.4 < lt < end:
            pose.update(eyes="closed", mouth="o")
        elif lt > end + 0.4:
            pose.update(eyes="happy", mouth="open")
        g = glass_held(level - 0.5 * ease((lt - start - 0.4) / (end - start)), -0.9 * sip)
        if not warm:
            return g
        def hw(ctx, hand_xy, ang, side):
            g(ctx, hand_xy, ang, side)
            if sip < 0.3:
                warm_lines(ctx, hand_xy[0] - 10, hand_xy[1] - 110, t, 1.0)
        return hw
    return mod


DRINK_SFX = [(0.6, "whoosh", .4), (1.1, "gulp", .6), (1.45, "gulp", .6), (2.4, "pop", .5)]


def point_mod(after=1.5):
    """오른팔로 오른쪽 소품을 가리키고, 나중엔 냠냠."""
    def mod(pose, lt, t):
        p = ease((lt - 0.3) / 0.4)
        pose.update(arms_to(left=(-150, -330), right=(150 + 150 * p, -330 - 370 * p)))
        if lt > after:
            pose.update(eyes="happy", mouth="open" if int(lt * 4) % 2 else "smile")
    return mod


EAT_SFX = [(0.3, "pop", .6), (1.5, "ding", .4), (1.6, "bubble", .5), (1.85, "bubble", .5), (2.1, "bubble", .5)]


def food_texts(emoji, size=230):
    return [(emoji_img(emoji, size), 830, 1060, 0.3)]


def wave_mod(pose, lt, t):
    pose.update(eyes="happy", mouth="open", blink=False, r_sh=2.4 + 0.3 * math.sin(lt * 8), r_el=0.4)


def walk_mod(pose, lt, t):
    ph = max(0, lt - 0.3) * math.pi * 1.8
    a, b = max(0, math.sin(ph)), max(0, -math.sin(ph))
    pose.update(r_thigh=1 - .45 * a, l_thigh=1 - .45 * b, eyes="open", mouth="open",
                r_sh=0.2 + 0.5 * b, l_sh=0.2 + 0.5 * a, r_el=-0.6, l_el=-0.6)


def sleep_end(ctx, lt, t):
    zzz(ctx, 300, 1020, t)


def cloud(ctx, x, y, a=1.0):
    ctx.set_source_rgba(.55, .58, .65, .9 * a)
    for dx, dy, r in ((-60, 10, 45), (0, -15, 60), (60, 10, 45), (0, 25, 45)):
        ctx.new_sub_path(); ctx.arc(x + dx, y + dy, r, 0, 2 * math.pi)
    ctx.fill()
    ctx.set_source_rgba(.4, .55, .9, .8 * a); ctx.set_line_width(6)
    for k in range(3):
        xx = x - 40 + k * 40; ctx.move_to(xx, y + 80); ctx.line_to(xx - 8, y + 110); ctx.stroke()


def squiggle(ctx, x, y, t, col=(0.9, 0.3, 0.3)):
    ctx.set_source_rgba(*col, .9); ctx.set_line_width(6); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(3):
        a = k * 2.1 + t * 3
        ctx.move_to(x + 50 * math.cos(a), y + 40 * math.sin(a))
        ctx.line_to(x + 80 * math.cos(a), y + 64 * math.sin(a)); ctx.stroke()


def hook_texts(acc, line, accent_line=None, extra=()):
    out = [(caption(line, 104), 540, 370, 0)]
    if accent_line:
        out.append((caption(accent_line, 88, accent=acc), 540, 640, 0.3))
    return out + list(extra)


# ---------- 조립 ----------
def build(slug, accent, shirt, seed, hook, tips, end):
    acc = hexrgb(accent)
    R = Reel(slug, accent, shirt, seed); R.flash = False
    CUR["shirt"] = R.shirt
    draw, texts, sfx = hook(acc)
    R.scene(3.2, draw, texts, sfx)
    for i, tp in enumerate(tips, 1):
        draw, main, subt, extra, sfx = tp
        R.scene(4.0, draw, heads(acc, i, main, subt) + list(extra), sfx)
    draw, line, note, sfx = end
    R.scene(3.4, draw, ending(acc, line, note), sfx)
    R.render()


# ================= 21 아침 몸이 무거움 =================
def reel_21():
    def hook(acc):
        def mod(pose, lt, t):
            pose.update(eyes="sleepy", mouth="yawn" if lt < 1.6 else "flat")
        def props(ctx, lt, t):
            clock(ctx, 180 + (6 * math.sin(lt * 60) if lt < 1.0 else 0), 900, "6:30", night=False)
        return (actor(BG("morning_bed"), mod, props, lie=True, cover=True),
                hook_texts(acc, "朝起きても\n体が重い人へ", "起きてすぐの3つの習慣"),
                [(0.1, "tick", .6), (0.35, "tick", .6), (0.6, "tick", .6), (1.0, "yawn", .8)])

    def curtain(ctx, lt, t):
        p = ease((lt - 0.6) / 0.8)
        room(ctx, *WALL, dark=0.3 * (1 - p))
        sky = tuple(a + (b - a) * p for a, b in zip(rgb("#8FA7C9"), DAY_SKY))
        window(ctx, 90, 840, 300, 340, sky, p)
        sunbeams(ctx, 330, 930, p)
        pose = pose_at([(0, dict(BASE, eyes="sleepy", mouth="flat"))], lt)
        reach = ease(lt / 0.6)
        pose.update(arms_to(left=(-150 - 290 * reach, -330 - 450 * reach), right=(150, -330)))
        if p > 0.7:
            pose.update(eyes="wide" if lt < 2.0 else "happy", mouth="open")
        C.draw(ctx, pose, CUR["shirt"], t)
        if p > 0.7:
            sparkles(ctx, 600, 900, t, n=5, spread=240)
    tips = [
        (curtain, "カーテンを開けて\n朝日を浴びる", "体内時計が整いやすいと言われています", [],
         [(0.6, "whoosh", .5), (1.3, "sparkle", .6)]),
        (actor(BG("day"), drink_mod(warm=True)), "コップ1杯の\n白湯を飲む", "寝ている間に失った水分を補給", [], DRINK_SFX),
        (actor(BG("day"), lambda p, lt, t: p.update(
            l_sh=0.2 + 2.35 * ease((lt - .4) / .5), r_sh=0.2 + 2.35 * ease((lt - .4) / .5), l_el=0.1, r_el=0.1,
            rot=0.1 * math.sin(max(0, lt - 1.2) * 2.5), eyes="closed" if lt > .5 else "open", mouth="open" if lt > .5 else "smile"),
            seat=True), "座ったまま\n大きく伸び", "いきなり立たず、ゆっくり体を起こそう", [(caption("ぐーっ", 76), 820, 1000, 0.8)],
         [(0.4, "slide_up", .6)]),
    ]
    end = (actor(BG("day"), wave_mod), "保存して\n明日の朝やってみてね", "※無理のない範囲で続けてね", [(0, "ding", .5)])
    build("21_asa_omoi", "#E08A2E", "#F2C48D", 21, hook, tips, end)


# ================= 22 잠이 얕음 =================
def reel_22():
    def hook(acc):
        def mod(pose, lt, t):
            if lt > 0.8:
                pose.update(eyes="wide", mouth="wavy", sweat=1.0)
            else:
                pose.update(eyes="closed", mouth="flat")
        return (actor(BG("dark"), mod, lambda c, lt, t: clock(c, 180, 900, "2:00"), lie=True, cover=True),
                hook_texts(acc, "夜中に目が覚めて\n眠りが浅い人へ", "寝る前の3つの習慣"),
                [(0.2, "tick", .5), (0.7, "tick", .5), (0.8, "boing", .5)])

    def lamp_props(ctx, lt, t):
        p = ease((lt - 0.9) / 0.8)
        ctx.set_source_rgba(0.05, 0.05, 0.2, 0.45 * p); ctx.rectangle(0, 0, 1080, 1920); ctx.fill()
        g = cairo.RadialGradient(880, 1130, 10, 880, 1130, 360)
        g.add_color_stop_rgba(0, 1, .8, .45, .55 * p + .15); g.add_color_stop_rgba(1, 1, .8, .45, 0)
        ctx.set_source(g); ctx.arc(880, 1130, 360, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgb(.45, .35, .3); ctx.rectangle(872, 1170, 16, 370); ctx.fill(); ctx.rectangle(820, 1530, 120, 16); ctx.fill()
        ctx.move_to(820, 1170); ctx.line_to(940, 1170); ctx.line_to(910, 1080); ctx.line_to(850, 1080); ctx.close_path()
        ctx.set_source_rgb(1, .88, .6); ctx.fill_preserve(); ctx.set_source_rgb(.2, .2, .25); ctx.set_line_width(5); ctx.stroke()

    def lamp_mod(pose, lt, t):
        r = ease((lt - 0.3) / 0.5) - ease((lt - 1.3) / 0.5)
        pose.update(arms_to(left=(-150, -330), right=(150 + 240 * r, -330 - 250 * r)))
        if lt > 1.6:
            pose.update(eyes="closed", mouth="smile")

    def tub(ctx, lt, t):
        ctx.set_source_rgb(1, 1, 1)
        ctx.move_to(250, 1300); ctx.line_to(830, 1300); ctx.line_to(800, 1545); ctx.line_to(280, 1545); ctx.close_path()
        ctx.fill_preserve(); ctx.set_source_rgb(.2, .2, .25); ctx.set_line_width(7); ctx.stroke()
        ctx.set_source_rgba(.55, .8, .95, .9); ctx.rectangle(262, 1300, 556, 26); ctx.fill()
        for k in range(5):
            ph = (t * .6 + k / 5) % 1
            ctx.set_source_rgba(1, 1, 1, .8 * math.sin(math.pi * ph)); ctx.set_line_width(8)
            xx = 330 + k * 105; ctx.move_to(xx, 1280)
            for j in range(1, 7):
                ctx.line_to(xx + 12 * math.sin(t * 4 + j + k), 1280 - j * 30 * ph - j * 8)
            ctx.stroke()

    def phone_mod(pose, lt, t):
        pose.update(arms_to(left=(-150, -330), right=(250, -560)))
        if 1.2 < lt < 2.4:
            pose.update(head_tilt=0.12 * math.sin((lt - 1.2) * 14), eyes="closed", mouth="flat")
        elif lt >= 2.4:
            pose.update(eyes="happy")
    tips = [
        (actor(BG("night"), lamp_mod, lamp_props), "寝る1時間前から\n明かりを落とす", "暖色のやわらかい明かりがおすすめ", [],
         [(0.8, "tick", .6), (1.0, "sparkle", .4)]),
        (actor(BG("bath"), lambda p, lt, t: p.update(eyes="closed", mouth="smile"), tub, seat=True, chair_on=False),
         "ぬるめのお風呂に\nゆっくりつかる", "38〜40℃で15分ほどが目安と言われています", [(caption("ふぅ〜", 76), 800, 1000, 0.8)],
         [(0.3, "bubble", .6), (0.6, "bubble", .6), (0.9, "bubble", .6), (1.2, "sparkle", .4)]),
        (actor(BG("night"), phone_mod, lambda c, lt, t: cross(c, sx(250), sy(-560) - 40, 75, ease((lt - 1.0) / 0.2))),
         "寝る前のスマホ・テレビは\n早めにおしまい", "画面の光で目がさえやすくなります",
         [(emoji_img("📱", 140), int(sx(250)), int(sy(-560)) - 40, 0.2)], [(0.2, "pop", .5), (1.0, "tick", .8), (2.4, "ding", .4)]),
    ]
    end = (actor(BG("dark"), lambda p, lt, t: p.update(eyes="closed", mouth="smile"), sleep_end, lie=True, cover=True),
           "保存して\n今夜から試してみてね", "※眠れない日が続く時は医療機関へ", [(0, "ding", .5), (0.3, "snore", .6)])
    build("22_nemuri_asai", "#5B5FA8", "#A9ABDB", 22, hook, tips, end)


# ================= 23 붓기 =================
def reel_23():
    def hook(acc):
        def mod(pose, lt, t):
            pose.update(swell=ease(lt / 0.8), eyes="open", mouth="wavy", sweat=1.0,
                        **arms_to(left=(-190, -200), right=(190, -200)))
        return (actor(BG("eve"), mod), hook_texts(acc, "夕方になると\n足がむくむ人へ", "30秒でできるケア",
                                                  [(caption("パンパン…", 64), 850, 1400, 0.8)]),
                [(0.2, "boing", .7), (0.9, "boing", .5)])

    def heel(pose, lt, t):
        up = 0.5 - 0.5 * math.cos(max(0, lt - 0.3) * 2 * math.pi * 1.0)
        pose.update(dy=-40 * up, l_toe=up, r_toe=up, swell=max(0, 1 - lt / 3), eyes="happy" if up > .6 else "open",
                    **arms_to(left=(-230, -420), right=(230, -420)))

    def ankle(pose, lt, t):
        pose.update(r_foot=0.55 * math.sin(lt * 2 * math.pi * 0.9), eyes="open", mouth="smile",
                    **arms_to(left=(-160, -330), right=(160, -330)))

    def arrow(ctx, lt, t):
        a = lt * 2 * math.pi * 0.9
        col = [c / 255 for c in hexrgb("#1F9E89")]
        ctx.set_source_rgb(*col); ctx.set_line_width(12); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(600, 1530, 80, a, a + 4.6); ctx.stroke()

    def legs(pose, lt, t):
        up = ease((lt - 0.5) / 0.8)
        pose.update(l_hip=-0.04 - 0.66 * up, r_hip=0.04 + 0.66 * up, eyes="closed", mouth="smile")

    tips = [
        (actor(BG("eve"), heel), "かかとの上げ下げ\n20回", "ふくらはぎは「第二の心臓」", [], [(0.8 + k, "pop", .5) for k in range(3)]),
        (actor(BG("eve"), ankle, arrow, seat=True), "座ったまま\n足首を回す", "左右10回ずつ ゆっくりと", [],
         [(0.3, "whoosh", .4), (1.4, "whoosh", .4), (2.5, "whoosh", .4)]),
        (actor(BG("eve_bed"), legs, lie=True, pre=lambda c, lt, t: cushion(c, 800, 1240 - 180 * ease((lt - 0.5) / 0.8))),
         "寝る前に\n足を少し高くする", "クッションやたたんだタオルで", [], [(0.5, "slide_up", .5)]),
    ]
    end = (actor(BG("eve"), wave_mod), "保存して\n今夜やってみてね", "※急なむくみや痛みは医療機関へ", [(0, "ding", .5)])
    build("23_mukumi50", "#1F9E89", "#8FD3C3", 23, hook, tips, end)


# ================= 24 자율신경 =================
def reel_24():
    def hook(acc):
        def mod(pose, lt, t):
            pose.update(eyes="sleepy", mouth="wavy", head_tilt=0.08 * math.sin(lt * 1.5),
                        **arms_to(left=(-140, -300), right=(140, -300)))
        return (actor(BG("none"), mod, lambda c, lt, t: cloud(c, 800, 900, ease(lt / 0.5))),
                hook_texts(acc, "なんとなく不調が\n続く50代へ", "自律神経を整える3つの習慣"),
                [(0.2, "boing", .4)])

    def alarm(pose, lt, t):
        u = ease((lt - 1.0) / 0.5)
        pose.update(l_sh=0.2 + 2.35 * u, r_sh=0.2 + 2.35 * u, l_el=0.1, r_el=0.1,
                    eyes="happy" if u > .5 else "sleepy", mouth="open" if u > .5 else "flat")

    def breathe(pose, lt, t):
        inhale = lt < 2.0
        p = ease(lt / 1.8) if inhale else 1 - ease((lt - 2.0) / 1.8)
        pose.update(chest=1 + 0.12 * p, eyes="closed", mouth="flat" if inhale else "o",
                    **arms_to(left=(-70, -400), right=(70, -400)))

    def breathe_props(ctx, lt, t):
        nx, ny = 540, sy(-745)
        if lt < 2.0:
            air_stream(ctx, nx - 330, ny - 60, nx, ny + 10, t, True)
        else:
            air_stream(ctx, nx, ny + 80, nx + 380, ny + 40, t, False, col=(.6, .6, .9))

    def scarf(ctx, lt, t):
        p = ease((lt - 0.6) / 0.5)
        if p <= 0:
            return
        col = [c / 255 for c in hexrgb("#8A6BB8")]
        y0 = sy(-598)
        ctx.set_source_rgba(*col, p)
        ctx.rectangle(sx(-125), y0, 250 * S, 48 * S); ctx.fill()
        ctx.rectangle(sx(40), y0 + 30 * S, 55 * S, 170 * S); ctx.fill()
        ctx.set_source_rgba(.2, .2, .25, p); ctx.set_line_width(5)
        ctx.rectangle(sx(-125), y0, 250 * S, 48 * S); ctx.stroke()
        ctx.rectangle(sx(40), y0 + 30 * S, 55 * S, 170 * S); ctx.stroke()
        warm_lines(ctx, sx(-170), y0, t, p); warm_lines(ctx, sx(170), y0, t, p)

    tips = [
        (actor(BG("day"), alarm, lambda c, lt, t: clock(c, 860 + (6 * math.sin(lt * 60) if lt < 1.0 else 0), 950, "7:00", night=False)),
         "毎朝 同じ時間に\n起きる", "休みの日もなるべく同じリズムで", [],
         [(0.1, "tick", .6), (0.35, "tick", .6), (0.6, "tick", .6), (1.0, "slide_up", .5)]),
        (actor(BG("day"), breathe, breathe_props), "1日3回\nゆっくり深呼吸", "吐く息を長くするのがコツ", [],
         [(0.1, "breath_in", .9), (2.0, "breath_out", .9), (2.9, "breath_out", .6)]),
        (actor(BG("eve"), lambda p, lt, t: p.update(eyes="happy" if lt > 1.1 else "open", mouth="smile"), scarf),
         "首元を\nあたためる", "ストールやタオルでじんわりと", [(caption("ぽかぽか", 72, accent=hexrgb("#8A6BB8")), 830, 1250, 1.1)],
         [(0.6, "whoosh", .5), (1.1, "sparkle", .5)]),
    ]
    end = (actor(BG("day"), wave_mod), "保存して\n今日からやってみてね", "※つらい症状が続く時は医療機関へ", [(0, "ding", .5)])
    build("24_jiritsu50", "#8A6BB8", "#C7B5E3", 24, hook, tips, end)


# ================= 25 장 건강 =================
def reel_25():
    def hook(acc):
        def mod(pose, lt, t):
            pose.update(eyes="open", mouth="wavy", sweat=1.0, **arms_to(left=(-40, -420), right=(40, -420)))
        return (actor(BG("day"), mod), hook_texts(acc, "お通じが気になる\n50代へ", "朝ごはんにプラス1品"),
                [(0.2, "boing", .5)])
    tips = [
        (actor(BG("day"), point_mod()), "みそ汁で\n発酵食品をプラス", "わかめやきのこを入れるとさらに◎", food_texts("🍲"), EAT_SFX),
        (actor(BG("day"), point_mod()), "ヨーグルトに\nバナナをのせて", "食物繊維もいっしょにとれます", food_texts("🍌"), EAT_SFX),
        (actor(BG("day"), point_mod(after=9)), "朝ごはんのあと\nトイレに座る習慣", "出なくても座るだけでOK",
         food_texts("🚽", 200), [(0.3, "pop", .6)]),
    ]
    end = (actor(BG("day"), wave_mod), "保存して\n明日の朝やってみてね", "※続く時は医療機関に相談を", [(0, "ding", .5)])
    build("25_chokatsu50", "#C98A1E", "#F0CD8A", 25, hook, tips, end)


# ================= 26 식후 졸음 =================
def reel_26():
    def hook(acc):
        def mod(pose, lt, t):
            pose.update(eyes="sleepy", mouth="flat", head_tilt=0.15 * max(0, math.sin(lt * 3)))
        return (actor(BG("day"), mod, lambda c, lt, t: zzz(c, 700, 1010, t), seat=True),
                hook_texts(acc, "お昼ごはんのあと\n眠くなる人へ", "午後をラクにする3つのこと"),
                [(0.3, "snore", .5)])
    tips = [
        (actor(BG("day"), point_mod()), "ごはんは\n腹八分目に", "食べすぎると眠くなりやすいと言われています", food_texts("🍚"), EAT_SFX),
        (actor(BG("day"), walk_mod), "食後に\n5分だけ歩く", "家の中の足踏みでもOK", [(caption("てくてく", 72), 830, 1250, 0.5)],
         [(0.3 + k * 0.55, "tick", .5) for k in range(6)]),
        (actor(BG("day"), lambda p, lt, t: p.update(eyes="closed", mouth="smile", head_tilt=0.2),
               lambda c, lt, t: (zzz(c, 700, 1010, t), clock(c, 860, 1150, "15分", night=False)), seat=True),
         "15分だけ\n座ってうたた寝", "長く寝すぎないのがポイント", [], [(0.3, "snore", .5), (2.5, "ding", .4)]),
    ]
    end = (actor(BG("day"), wave_mod), "保存して\n明日のお昼に試してね", "※強い眠気が続く時は医療機関へ", [(0, "ding", .5)])
    build("26_shokugo_nemuke", "#2F8FB5", "#9ACBE0", 26, hook, tips, end)


# ================= 27 4-7-8 호흡 =================
def reel_27():
    A = "#7A5BD1"; col = [c / 255 for c in hexrgb(A)]

    def hook(acc):
        def mod(pose, lt, t):
            pose.update(eyes="wide", mouth="flat", sweat=.8)
        return (actor(BG("dark"), mod, lambda c, lt, t: clock(c, 180, 900, "1:00"), lie=True, cover=True),
                hook_texts(acc, "布団に入っても\nなかなか眠れない人へ", "「4-7-8呼吸」"),
                [(0.0, "tick"), (0.5, "tick"), (1.0, "tick"), (1.5, "tick")])

    def phase(kind, secs):
        def mod(pose, lt, t):
            p = min(1, lt / 3.6)
            chest = {"in": 1 + .12 * ease(p), "hold": 1.12, "out": 1.12 - .12 * ease(p)}[kind]
            pose.update(chest=chest, eyes="closed", blink=False, mouth="o" if kind == "out" else "flat",
                        cheeks=0.8 if kind == "hold" else 0.0, **arms_to(left=(-70, -400), right=(70, -400)))

        def props(ctx, lt, t):
            p = min(1, lt / 3.6)
            nx, ny = 540, sy(-745)
            if kind == "in":
                air_stream(ctx, nx - 330, ny - 60, nx, ny + 10, t, True)
            elif kind == "out":
                air_stream(ctx, nx, ny + 80, nx + 380, ny + 40, t, False, col=(.8, .8, 1))
            k = min(secs, int(p * secs) + 1)
            counter_ring(ctx, 200, 1060, 95, p, col)
            ctx.select_font_face("Noto Sans CJK JP", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(100); ctx.set_source_rgb(1, 1, 1)
            e = ctx.text_extents(str(k)); ctx.move_to(200 - e.width / 2 - e.x_bearing, 1060 + e.height / 2); ctx.show_text(str(k))
        return actor(BG("dark"), mod, props)

    ticks = lambda n: [(3.6 * k / n, "tick", .5) for k in range(n)]
    tips = [
        (phase("in", 4), "4秒かけて\n鼻から吸う", "お腹をふくらませるイメージで", [], [(0.1, "breath_in", 1.0), (1.8, "breath_in", .6)] + ticks(4)),
        (phase("hold", 7), "7秒\n息を止める", "苦しい時は短くしてもOK", [], ticks(7)),
        (phase("out", 8), "8秒かけて\n口からゆっくり吐く", "細く長く吐き切りましょう", [], [(0.1, "breath_out", 1.0), (1.8, "breath_out", .7)] + ticks(8)),
    ]
    end = (actor(BG("dark"), lambda p, lt, t: p.update(eyes="closed", mouth="smile"), sleep_end, lie=True, cover=True),
           "3〜4回くり返して\nおやすみなさい", "※動画は早送りです", [(0, "ding", .5), (0.3, "snore", .6)])
    build("27_kokyu50", A, "#B9A6F0", 27, hook, tips, end)


# ================= 28 물 마시는 타이밍 =================
def reel_28():
    def hook(acc):
        def mod(pose, lt, t):
            pose.update(arms_to(left=(-150, -330), right=(170, -420), rb=-1), eyes="open", mouth="o")
            return glass_held(0.8, 0)
        return (actor(BG("day"), mod), hook_texts(acc, "50代は\nのどが渇く前に", "水を飲むタイミング3つ",
                                                  [(caption("？", 110), 780, 900, 0.6)]), [(0.6, "pop", .6)])
    tips = [
        (actor(BG("day"), drink_mod(), lambda c, lt, t: clock(c, 880, 950, "6:30", night=False)),
         "起きてすぐ\nコップ1杯", "寝ている間に失った水分を補給", [], DRINK_SFX),
        (actor(BG("night"), drink_mod(), lambda c, lt, t: clock(c, 880, 950, "20:00", night=False)),
         "お風呂の前と後に\nコップ1杯", "汗で出ていく水分をおぎなおう", [(emoji_img("🛁", 150), 870, 1200, 0.3)], DRINK_SFX),
        (actor(BG("day"), drink_mod(), lambda c, lt, t: clock(c, 880, 950, "12:00", night=False)),
         "食事のときに\nゆっくり1杯", "一度にたくさんより こまめに", [(emoji_img("🍱", 150), 870, 1200, 0.3)], DRINK_SFX),
    ]
    end = (actor(BG("day"), wave_mod), "保存して\n今日から意識してみてね", "※水分制限がある方は医師の指示に従ってね", [(0, "ding", .5)])
    build("28_mizu50", "#2A8BD0", "#9CCBEE", 28, hook, tips, end)


# ================= 29 어깨·목 결림 =================
def reel_29():
    def hook(acc):
        def mod(pose, lt, t):
            pose.update(arms_to(left=(95, -565), lb=-1), eyes="closed", mouth="wavy", head_tilt=-0.1)
        return (actor(BG("none"), mod, lambda c, lt, t: squiggle(c, sx(100), sy(-560), t)),
                hook_texts(acc, "肩こり・首こりが\nつらい人へ", "座ったままできる3つのケア"),
                [(0.3, "boing", .6)])

    def roll(pose, lt, t):
        ph = max(0, lt - 0.3) * 2 * math.pi * 0.6
        a = 1.25 + 0.55 * math.sin(ph)
        pose.update(l_sh=a, r_sh=a, l_el=-2.6, r_el=-2.6, eyes="closed", mouth="smile")

    def tilt(pose, lt, t):
        pose.update(head_tilt=0.35 * math.sin(max(0, lt - 0.3) * 1.6), eyes="closed", mouth="smile",
                    **arms_to(left=(-160, -330), right=(160, -330)))

    def phone(pose, lt, t):
        pose.update(arms_to(left=(-160, -330), right=(210, -760)), eyes="open", mouth="smile")

    tips = [
        (actor(BG("day"), roll, seat=True), "肩をゆっくり\n後ろに回す", "大きな円をえがくように10回", [],
         [(0.3 + k * 1.67, "whoosh", .4) for k in range(3)]),
        (actor(BG("day"), tilt, seat=True), "首をゆっくり\n左右に倒す", "痛くない範囲で10秒ずつ", [], [(0.3, "whoosh", .3), (2.2, "whoosh", .3)]),
        (actor(BG("day"), phone, seat=True), "スマホは\n目の高さで見る", "下を向く時間を減らそう",
         [(emoji_img("📱", 130), int(sx(225)), int(sy(-790, True)), 0.2), (caption("◎", 100, fg=(40, 150, 80)), 880, 900, 0.8)],
         [(0.2, "pop", .5), (0.8, "ding", .5)]),
    ]
    end = (actor(BG("day"), wave_mod), "保存して\n今日からやってみてね", "※しびれや強い痛みがある時は医療機関へ", [(0, "ding", .5)])
    build("29_katakori50", "#D0574B", "#EDA79F", 29, hook, tips, end)


# ================= 30 먹는 순서 =================
def reel_30():
    def hook(acc):
        def mod(pose, lt, t):
            pose.update(arms_to(left=(-150, -330), right=(60, -640)), eyes="open", mouth="o")
        return (actor(BG("day"), mod), hook_texts(acc, "血糖値が\n気になる人へ", "食べる順番を変えるだけ",
                                                  [(caption("？", 110), 780, 900, 0.6)]), [(0.6, "pop", .6)])
    tips = [
        (actor(BG("day"), point_mod()), "まずは\n野菜・きのこ・海藻", "食物繊維を先にとろう", food_texts("🥗"), EAT_SFX),
        (actor(BG("day"), point_mod()), "次に\n魚・肉・大豆製品", "たんぱく質をしっかりと", food_texts("🐟"), EAT_SFX),
        (actor(BG("day"), point_mod(after=1.2)), "最後に\nごはん・パン", "ひと口30回 よく噛んで",
         food_texts("🍚") + [(caption("もぐもぐ", 68), 800, 1330, 1.2)], EAT_SFX),
    ]
    end = (actor(BG("day"), wave_mod), "保存して\n今日のごはんから", "※治療中の方は医師の指示に従ってね", [(0, "ding", .5)])
    build("30_taberu_junban50", "#3E8E5A", "#A3D1B0", 30, hook, tips, end)


REELS = {"21": reel_21, "22": reel_22, "23": reel_23, "24": reel_24, "25": reel_25,
         "26": reel_26, "27": reel_27, "28": reel_28, "29": reel_29, "30": reel_30}

if __name__ == "__main__":
    want = sys.argv[1:] or list(REELS)
    for k in want:
        REELS[k]()
