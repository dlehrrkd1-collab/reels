"""v4: 50~60대 시청자용. 안경·흰머리 50대 캐릭터, 큰 글자, 느린 전개, 가족 공유 유도.

사용법:  python3 make_reels_v4.py [11 12 13]
"""
import math, sys
import cairo

import character as C
from character import pose_at, arms_to, ease
from make_reels import hexrgb, emoji_img
from make_reels_v3 import (Reel, caption, room, window, zzz, sparkles, glass_held, cushion,
                           motion_lines, num_badge, rgb)

C.STYLE.update(hair=(0.43, 0.39, 0.38), gray=True, glasses=(0.50, 0.33, 0.25),
               cardigan=(1, 1, 1), pants=(0.36, 0.34, 0.40))
WALL = (rgb("#FBF3E6"), rgb("#F1E2CC"), rgb("#C9A98A"))
SUBC = (85, 85, 95)
S = 0.75
BASE = dict(x=540.0, y=1560.0, scale=S)
SEAT_DY = 128 * S
LIE = dict(x=600.0, y=1400.0, scale=0.75, rot=-math.pi / 2, l_hip=-0.04, r_hip=0.04, blink=False)


def sub(text):
    return caption(text, 54, fg=SUBC)


def heads(acc, n, main, subt):
    return [(num_badge(n, acc), 540, 300, 0), (caption(main, 100), 540, 480, 0.1), (sub(subt), 540, 715, 0.5)]


def ending(acc, line, note):
    return [(caption(line, 92), 540, 400, 0), (caption("家族にも教えてあげてね", 76, accent=acc), 540, 610, 0.5),
            (sub(note), 540, 735, 0.8)]


# ---------- 소품 ----------
def clock(ctx, x, y, text, night=True):
    ctx.new_path()
    ctx.set_source_rgb(*(rgb("#1E2446") if night else (1, 1, 1))); ctx.arc(x, y, 90, 0, 2 * math.pi); ctx.fill_preserve()
    ctx.set_source_rgb(.2, .2, .25); ctx.set_line_width(8); ctx.stroke()
    ctx.select_font_face("Noto Sans CJK JP", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(52); e = ctx.text_extents(text)
    ctx.set_source_rgb(*((1, .9, .5) if night else (.2, .2, .25)))
    ctx.move_to(x - e.width / 2 - e.x_bearing, y + e.height / 2); ctx.show_text(text)


def cross(ctx, x, y, r, a):
    if a <= 0:
        return
    ctx.set_source_rgba(.9, .2, .2, a); ctx.set_line_width(22); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(x - r, y - r); ctx.line_to(x + r, y + r); ctx.move_to(x + r, y - r); ctx.line_to(x - r, y + r); ctx.stroke()


def bolt(ctx, x, y, s, a):
    if a <= 0:
        return
    pts = [(0, -60), (30, -60), (10, -10), (40, -10), (-20, 70), (0, 10), (-30, 10)]
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path(); ctx.set_source_rgba(1, .85, .1, a); ctx.fill_preserve()
    ctx.set_source_rgba(.2, .2, .25, a); ctx.set_line_width(5); ctx.stroke(); ctx.restore()


def bed(ctx, blanket=0.0, col=(.62, .75, .9)):
    ctx.set_source_rgb(.55, .42, .35); ctx.rectangle(70, 1290, 940, 200); ctx.fill()
    ctx.set_source_rgb(1, 1, 1); ctx.rectangle(70, 1270, 940, 60); ctx.fill()
    ctx.set_source_rgb(.2, .2, .25); ctx.set_line_width(6); ctx.rectangle(70, 1270, 940, 60); ctx.stroke()
    ctx.set_source_rgb(.55, .42, .35); ctx.rectangle(70, 1120, 34, 370); ctx.fill()
    ctx.save(); ctx.translate(235, 1250); ctx.scale(120, 40); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgb(1, 1, 1); ctx.fill_preserve(); ctx.set_source_rgb(.2, .2, .25); ctx.set_line_width(5); ctx.stroke()


def blanket(ctx, a=1.0):
    if a <= 0:
        return
    ctx.set_source_rgba(.62, .75, .9, a)
    ctx.move_to(430, 1290); ctx.curve_to(430, 1110, 470, 1100, 560, 1100); ctx.line_to(1010, 1110); ctx.line_to(1010, 1290)
    ctx.close_path(); ctx.fill_preserve()
    ctx.set_source_rgba(.2, .2, .25, a); ctx.set_line_width(6); ctx.stroke()


def chair(ctx, back=True):
    y0 = 1560; top = y0 - 202 * S
    ctx.set_source_rgb(.58, .42, .3)
    if back:
        ctx.rectangle(540 - 150, top - 330, 300, 60); ctx.fill()
        ctx.rectangle(540 - 150, top - 330, 26, 330); ctx.fill(); ctx.rectangle(540 + 124, top - 330, 26, 330); ctx.fill()
    ctx.rectangle(540 - 175, top + 10, 24, 202 * S - 10); ctx.fill()
    ctx.rectangle(540 + 151, top + 10, 24, 202 * S - 10); ctx.fill()
    ctx.set_source_rgb(.68, .5, .36); ctx.rectangle(540 - 190, top - 6, 380, 30); ctx.fill()
    ctx.set_source_rgb(.2, .2, .25); ctx.set_line_width(5); ctx.rectangle(540 - 190, top - 6, 380, 30); ctx.stroke()


def warm_lines(ctx, x, y, t, a):
    if a <= 0:
        return
    ctx.set_source_rgba(1, .5, .3, .8 * a); ctx.set_line_width(7); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(3):
        xx = x + (k - 1) * 40
        ctx.move_to(xx, y)
        for j in range(1, 8):
            ctx.line_to(xx + 10 * math.sin(t * 6 + j + k), y - j * 12)
        ctx.stroke()


EVE_SKY = rgb("#F7B27A")
NIGHT_SKY = rgb("#1B2147")
NIGHT_WALL = (rgb("#3A3F73"), rgb("#2A2E5A"), rgb("#4B4470"))


# ================= 11 밤중 화장실 =================
def reel_11():
    A = "#3B6EA5"; acc = hexrgb(A)
    R = Reel("11_yakan_hinnyo", A, "#8FB3D9", 11); R.flash = False
    SH = R.shirt
    toilet = emoji_img("🚽", 150)

    def hook(ctx, lt, t):
        room(ctx, *NIGHT_WALL)
        window(ctx, 640, 830, 300, 320, NIGHT_SKY, 1, night=True)
        bed(ctx)
        pose = pose_at([(0, dict(LIE, eyes="closed", mouth="flat")), (0.9, dict(eyes="wide", mouth="wavy", sweat=1.0))], lt)
        C.draw(ctx, pose, SH, t)
        blanket(ctx)
        clock(ctx, 180, 900, "3:00")
    R.scene(3.2, hook, [(caption("夜中に何度も", 104), 540, 360, 0), (caption("トイレで起きる人へ", 100, accent=acc), 540, 540, 0.2),
                        (toilet, 840, 960, 1.0), (caption("また…", 70), 600, 990, 1.3)],
            [(0.2, "tick", .5), (0.7, "tick", .5), (0.95, "boing", .6), (1.3, "pop", .5)])

    def water(ctx, lt, t):
        room(ctx, *WALL)
        window(ctx, 90, 840, 300, 340, NIGHT_SKY, 1, night=True)
        clock(ctx, 880, 920, "21:00", night=False)
        sip = ease((lt - 0.6) / 0.5) - ease((lt - 1.8) / 0.4)
        hand = (170 + (40 - 170) * sip, -420 + (-655 + 420) * sip)
        pose = pose_at([(0, dict(BASE, eyes="open", mouth="smile"))], lt)
        pose.update(arms_to(left=(-150, -330), right=hand, rb=-1))
        if 1.0 < lt < 1.8:
            pose.update(eyes="closed", mouth="o")
        elif lt > 2.3:
            pose.update(eyes="happy")
        C.draw(ctx, pose, SH, t, held=glass_held(0.35, -0.9 * sip))
    R.scene(4.0, water, heads(acc, 1, "寝る2〜3時間前は\n水分ひかえめに", "日中はこまめに飲むのが大切です"),
            [(0.6, "whoosh", .4), (1.1, "gulp", .6), (2.3, "pop", .5)])

    def legs(ctx, lt, t):
        room(ctx, rgb("#FFF0DF"), rgb("#F8DCC0"), rgb("#C9A98A"))
        window(ctx, 650, 830, 300, 320, EVE_SKY, 1)
        bed(ctx)
        up = ease((lt - 0.5) / 0.8)
        cushion(ctx, 800, 1240 - 180 * up)
        pose = pose_at([(0, dict(LIE, eyes="closed", mouth="smile"))], lt)
        pose.update(l_hip=-0.04 - 0.66 * up, r_hip=0.04 + 0.66 * up)
        C.draw(ctx, pose, SH, t)
        clock(ctx, 180, 900, "18:00", night=False)
    R.scene(4.0, legs, heads(acc, 2, "夕方に30分\n脚を高くして休む", "脚にたまった水分が\n夜に出やすいと言われています"),
            [(0.5, "slide_up", .5)])

    cof, beer = emoji_img("☕", 150), emoji_img("🍺", 150)
    def drinks(ctx, lt, t):
        room(ctx, *WALL)
        window(ctx, 90, 840, 300, 340, EVE_SKY, 1)
        pose = pose_at([(0, dict(BASE, eyes="open", mouth="smile"))], lt)
        shake = math.sin((lt - 1.2) * 14) * 0.12 if 1.2 < lt < 2.4 else 0
        pose.update(head_tilt=shake, **arms_to(left=(-230, -470), right=(230, -470)))
        if 1.2 < lt < 2.4:
            pose.update(eyes="closed", mouth="flat")
        elif lt >= 2.4:
            pose.update(eyes="happy", mouth="open")
        C.draw(ctx, pose, SH, t)
        cross(ctx, 235, 1110, 80, ease((lt - 1.0) / 0.2))
        cross(ctx, 845, 1110, 80, ease((lt - 1.2) / 0.2))
    R.scene(4.0, drinks, heads(acc, 3, "夕方からは\nカフェイン・お酒を控えめに", "寝る前のお茶やコーヒーにも注意")
            + [(cof, 235, 1110, 0.3), (beer, 845, 1110, 0.5)],
            [(0.3, "pop", .5), (0.5, "pop", .5), (1.0, "tick", .8), (1.2, "tick", .8), (2.4, "ding", .4)])

    def end(ctx, lt, t):
        room(ctx, *NIGHT_WALL)
        window(ctx, 640, 830, 300, 320, NIGHT_SKY, 1, night=True)
        bed(ctx)
        C.draw(ctx, pose_at([(0, dict(LIE, eyes="closed", mouth="smile"))], lt), SH, t)
        blanket(ctx)
        zzz(ctx, 300, 1020, t)
    R.scene(3.4, end, ending(acc, "保存して\n今夜から試してみてね", "※続く時は医療機関に相談を"),
            [(0, "ding", .5), (0.3, "snore", .6)])
    R.render()


# ================= 12 다리 쥐 =================
def reel_12():
    A = "#C0603A"; acc = hexrgb(A)
    R = Reel("12_ashi_tsuru", A, "#E8A68A", 12); R.flash = False
    SH = R.shirt

    def hook(ctx, lt, t):
        room(ctx, *NIGHT_WALL)
        window(ctx, 640, 830, 300, 320, NIGHT_SKY, 1, night=True)
        bed(ctx)
        hit = lt > 0.8
        pose = pose_at([(0, dict(LIE, eyes="closed", mouth="smile"))], lt)
        if hit:
            pose.update(eyes="wide", mouth="wavy", sweat=1.0, y=1400 + 6 * math.sin(lt * 50), r_hip=0.35, r_knee=-0.6)
        C.draw(ctx, pose, SH, t)
        bolt(ctx, 880, 1130, 1.3, 1.0 if hit else 0)
        zzz(ctx, 300, 1020, t, a=0 if hit else 1)
    R.scene(3.2, hook, [(caption("寝ている時に", 104), 540, 360, 0), (caption("足がつる人へ", 104, accent=acc), 540, 540, 0.2),
                        (caption("ピキーン！", 84, accent=(230, 180, 20)), 760, 960, 0.8)],
            [(0.3, "snore", .5), (0.8, "boing", .9), (0.85, "pop", .7)])

    def water(ctx, lt, t):
        room(ctx, *WALL)
        window(ctx, 90, 840, 300, 340, NIGHT_SKY, 1, night=True)
        sip = ease((lt - 0.6) / 0.5) - ease((lt - 2.0) / 0.4)
        hand = (170 + (40 - 170) * sip, -420 + (-655 + 420) * sip)
        pose = pose_at([(0, dict(BASE, eyes="open", mouth="smile"))], lt)
        pose.update(arms_to(left=(-150, -330), right=hand, rb=-1))
        if 1.0 < lt < 2.0:
            pose.update(eyes="closed", mouth="o")
        elif lt > 2.4:
            pose.update(eyes="happy", mouth="open")
        C.draw(ctx, pose, SH, t, held=glass_held(0.5 - 0.35 * ease((lt - 1.0) / 0.9), -0.9 * sip))
    R.scene(4.0, water, heads(acc, 1, "寝る前に\nコップ半分の水", "寝ている間も汗で水分が出ていきます"),
            [(0.6, "whoosh", .4), (1.1, "gulp", .6), (1.45, "gulp", .6), (2.4, "pop", .5)])

    def toes(ctx, lt, t):
        room(ctx, *WALL)
        chair(ctx)
        k = max(0.0, math.sin(max(0, lt - 0.5) * math.pi * 1.2))
        pose = pose_at([(0, dict(BASE, dy=SEAT_DY, l_thigh=.25, r_thigh=.25, eyes="open", mouth="smile"))], lt)
        pose.update(l_toe=-1.2 * k, r_toe=-1.2 * k, **arms_to(left=(-160, -330), right=(160, -330)))
        if k > .6:
            pose.update(eyes="happy")
        C.draw(ctx, pose, SH, t)
        motion_lines(ctx, 470, 1450, k, n=2, length=-50, vertical=True)
        motion_lines(ctx, 610, 1450, k, n=2, length=-50, vertical=True)
    R.scene(4.0, toes, heads(acc, 2, "座ったまま\nつま先の上げ下げ20回", "ふくらはぎをやさしくほぐそう"),
            [(0.5 + k / 1.2, "pop", .4) for k in range(4)])

    def socks(ctx, lt, t):
        room(ctx, *WALL)
        window(ctx, 90, 840, 300, 340, NIGHT_SKY, 1, night=True)
        s = ease((lt - 0.7) / 0.4)
        pose = pose_at([(0, dict(BASE, eyes="open", mouth="smile"))], lt)
        pose.update(socks=s, **arms_to(left=(-180, -360), right=(180, -360)))
        if s > .9:
            pose.update(eyes="happy", mouth="open")
        C.draw(ctx, pose, SH, t)
        warm_lines(ctx, 455, 1480, t, s); warm_lines(ctx, 625, 1480, t, s)
        if lt > 1.1:
            sparkles(ctx, 540, 1400, t, n=4, spread=200, col=(1, .6, .3))
    R.scene(4.0, socks, heads(acc, 3, "足首を\n冷やさない", "レッグウォーマーや靴下で")
            + [(caption("ぽかぽか", 76, accent=acc), 830, 1250, 1.2)],
            [(0.7, "whoosh", .5), (1.1, "sparkle", .6)])

    def end(ctx, lt, t):
        room(ctx, *WALL)
        pose = pose_at([(0, dict(BASE, eyes="happy", mouth="open", blink=False, socks=1.0))], lt)
        pose.update(r_sh=2.4 + 0.3 * math.sin(lt * 8), r_el=0.4)
        C.draw(ctx, pose, SH, t)
    R.scene(3.4, end, ending(acc, "保存して\n今夜やってみてね", "※くり返す時は医療機関に相談を"), [(0, "ding", .5)])
    R.render()


# ================= 13 의자 다리 운동 =================
def reel_13():
    A = "#4E8A3E"; acc = hexrgb(A)
    R = Reel("13_isu_ashitore", A, "#A8CF96", 13); R.flash = False
    SH = R.shirt
    seat = dict(BASE, dy=SEAT_DY, l_thigh=.25, r_thigh=.25)

    def hook(ctx, lt, t):
        room(ctx, *WALL)
        # 문턱
        ctx.set_source_rgb(.5, .38, .3); ctx.rectangle(560, 1520, 260, 26); ctx.fill()
        keys = [(0, dict(BASE, x=380.0, eyes="open", mouth="smile")), (0.8, dict(x=470.0)),
                (1.1, dict(rot=0.28, eyes="wide", mouth="o", sweat=1.0, **arms_to(left=(-300, -700), right=(300, -700)))),
                (1.5, dict(rot=-0.08)), (1.9, dict(rot=0.0, eyes="open", mouth="wavy"))]
        C.draw(ctx, pose_at(keys, lt), SH, t)
    R.scene(3.2, hook, [(caption("最近", 104), 540, 330, 0), (caption("つまずきやすい人へ", 100), 540, 480, 0),
                        (caption("椅子でできる脚トレ", 92, accent=acc), 540, 650, 0.3), (caption("おっと！", 76), 820, 900, 1.1)],
            [(1.05, "boing", .8), (1.1, "pop", .6)])

    def knee(ctx, lt, t):
        room(ctx, *WALL)
        chair(ctx)
        r = ease((lt - 0.4) / 0.4) - ease((lt - 1.8) / 0.4)
        l = ease((lt - 2.3) / 0.4) - ease((lt - 3.6) / 0.3)
        pose = pose_at([(0, dict(seat, eyes="open", mouth="smile"))], lt)
        pose.update(r_shin=1 - 0.85 * r, l_shin=1 - 0.85 * l, **arms_to(left=(-160, -330), right=(160, -330)))
        if r > .9 or l > .9:
            pose.update(eyes="closed", mouth="flat")
        C.draw(ctx, pose, SH, t)
        cnt = "5" if (r > .9 or l > .9) else ""
        if cnt:
            ctx.select_font_face("Noto Sans CJK JP", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(64); ctx.set_source_rgb(*[c / 255 for c in acc]); ctx.move_to(780, 1000)
            ctx.show_text("キープ！")
    R.scene(4.0, knee, heads(acc, 1, "座って膝を伸ばす\n左右10回ずつ", "伸ばしたまま5秒キープ"),
            [(0.4, "slide_up", .5), (2.3, "slide_up", .5)])

    def march(ctx, lt, t):
        room(ctx, *WALL)
        chair(ctx)
        ph = max(0, lt - 0.4) * math.pi * 1.6
        a, b = max(0, math.sin(ph)), max(0, -math.sin(ph))
        pose = pose_at([(0, dict(seat, eyes="open", mouth="open"))], lt)
        pose.update(r_thigh=.25 - .17 * a, r_shin=1 - .35 * a, l_thigh=.25 - .17 * b, l_shin=1 - .35 * b,
                    r_sh=0.35 - 0.5 * b, r_el=-1.2, l_sh=0.35 - 0.5 * a, l_el=-1.2)
        C.draw(ctx, pose, SH, t)
        motion_lines(ctx, 470, 1470, b, n=2, length=-45, vertical=True)
        motion_lines(ctx, 610, 1470, a, n=2, length=-45, vertical=True)
    R.scene(4.0, march, heads(acc, 2, "座ったまま\n足踏み30秒", "太ももを上げる意識で"),
            [(0.4 + k / 1.6, "pop", .45) for k in range(6)])

    def stand(ctx, lt, t):
        room(ctx, *WALL)
        chair(ctx)
        u = ease((lt - 0.4) / 0.9) - ease((lt - 2.2) / 1.0)
        pose = pose_at([(0, dict(BASE, eyes="open", mouth="smile"))], lt)
        pose.update(dy=SEAT_DY * (1 - u), l_thigh=.25 + .75 * u, r_thigh=.25 + .75 * u,
                    **arms_to(left=(-70, -470), right=(70, -470)))
        if u > .9:
            pose.update(eyes="happy", mouth="open")
        C.draw(ctx, pose, SH, t)
        if u > .9:
            sparkles(ctx, 540, 900, t, n=4, spread=250, col=(.4, .75, .3))
    R.scene(4.0, stand, heads(acc, 3, "ゆっくり立つ・座る\n10回", "机に手をついてもOK"),
            [(0.4, "slide_up", .5), (1.3, "ding", .4), (2.2, "whoosh", .4)])

    def end(ctx, lt, t):
        room(ctx, *WALL)
        chair(ctx)
        pose = pose_at([(0, dict(BASE, eyes="happy", mouth="open", blink=False))], lt)
        pose.update(r_sh=2.4 + 0.3 * math.sin(lt * 8), r_el=0.4)
        C.draw(ctx, pose, SH, t)
    R.scene(3.4, end, ending(acc, "保存して\n今日からやってみてね", "※痛みがある時は無理をしないでね"), [(0, "ding", .5)])
    R.render()


if __name__ == "__main__":
    want = set(sys.argv[1:]) or {"11", "12", "13"}
    for k, fn in (("11", reel_11), ("12", reel_12), ("13", reel_13)):
        if k in want:
            fn()
