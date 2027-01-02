"""오리지널 캐릭터 '헬시' (정면, 2등신 느낌) — cairo로 직접 그리는 관절 리그.

각도 규칙(팔·다리 공통): 0 = 아래, +pi/2 = 바깥쪽 수평, pi = 위, 음수 = 몸 안쪽.
"""
import math
import cairo

SKIN = (1.0, 0.87, 0.78)
SKIN_D = (0.93, 0.74, 0.64)
HAIR = (0.30, 0.20, 0.16)
PANTS = (0.24, 0.27, 0.40)
SHOE = (1.0, 1.0, 1.0)
INKC = (0.17, 0.15, 0.18)
BLUSH = (1.0, 0.55, 0.6)

DEFAULT = dict(
    x=540.0, y=1560.0, scale=1.0, dy=0.0, rot=0.0, head_tilt=0.0, chest=1.0, swell=0.0,
    l_sh=0.18, l_el=0.05, r_sh=0.18, r_el=0.05,
    l_hip=0.06, l_knee=0.0, r_hip=0.06, r_knee=0.0, l_toe=0.0, r_toe=0.0, l_foot=0.0, r_foot=0.0, l_thigh=1.0, r_thigh=1.0, l_shin=1.0, r_shin=1.0, socks=0.0,
    eyes="open", mouth="smile", cheeks=0.0, sweat=0.0, blink=True,
)
STYLE = {}  # hair, pants, glasses, gray, cardigan, sock

NUMERIC = {k for k, v in DEFAULT.items() if isinstance(v, float)}


def ease(p):
    p = max(0.0, min(1.0, p))
    return p * p * (3 - 2 * p)


def pose_at(keys, t):
    """keys: [(time, {partial pose})]. 숫자는 부드럽게 보간, 표정은 마지막 값."""
    pose = dict(DEFAULT)
    acc = dict(DEFAULT)
    states = []
    for kt, kp in keys:
        acc = {**acc, **kp}
        states.append((kt, dict(acc)))
    prev = states[0]
    for st in states:
        if st[0] <= t:
            prev = st
    nxt = next((s for s in states if s[0] > t), None)
    pose.update(prev[1])
    if nxt:
        p = ease((t - prev[0]) / max(1e-6, nxt[0] - prev[0]))
        for k in NUMERIC:
            pose[k] = prev[1][k] + (nxt[1][k] - prev[1][k]) * p
    return pose


def _dir(side, ang):
    return side * math.sin(ang), math.cos(ang)


def _limb(ctx, p0, a1, l1, a2, l2, side, w1, w2, c1, c2):
    d1 = _dir(side, a1)
    p1 = (p0[0] + d1[0] * l1, p0[1] + d1[1] * l1)
    d2 = _dir(side, a1 + a2)
    p2 = (p1[0] + d2[0] * l2, p1[1] + d2[1] * l2)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for (a, b, w, c) in ((p0, p1, w1, c1), (p1, p2, w2, c2)):
        ctx.set_source_rgb(*INKC); ctx.set_line_width(w + 8)
        ctx.move_to(*a); ctx.line_to(*b); ctx.stroke()
    for (a, b, w, c) in ((p0, p1, w1, c1), (p1, p2, w2, c2)):
        ctx.set_source_rgb(*c); ctx.set_line_width(w)
        ctx.move_to(*a); ctx.line_to(*b); ctx.stroke()
    return p2, a1 + a2


def _ellipse(ctx, x, y, rx, ry, fill, stroke=True, lw=6):
    ctx.save(); ctx.translate(x, y); ctx.scale(rx, ry)
    ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgb(*fill)
    if stroke:
        ctx.fill_preserve(); ctx.set_source_rgb(*INKC); ctx.set_line_width(lw); ctx.stroke()
    else:
        ctx.fill()


def draw(ctx, pose, shirt, t, held=None):
    """held: callable(ctx, hand_xy, angle, side) — 오른손(화면 오른쪽)에 든 소품."""
    P = pose
    hair = STYLE.get("hair", HAIR); pants = STYLE.get("pants", PANTS)
    ctx.save()
    ctx.translate(P["x"], P["y"] + P["dy"])
    ctx.scale(P["scale"], P["scale"])
    ctx.translate(0, -330)
    ctx.rotate(P["rot"])
    ctx.translate(0, 330)

    # 다리
    lw = 50 + 26 * P["swell"]
    feet = []
    for side, hip, knee, toe, th, sh in ((-1, P["l_hip"], P["l_knee"], P["l_toe"], P["l_thigh"], P["l_shin"]),
                                         (1, P["r_hip"], P["r_knee"], P["r_toe"], P["r_thigh"], P["r_shin"])):
        end, ang = _limb(ctx, (side * 42, -330), hip, 170 * th, knee, 160 * sh, side, lw, lw - 4, pants, pants)
        feet.append((end, ang, side, toe, sh))
    sock = STYLE.get("sock", (0.85, 0.35, 0.35))
    shoe = tuple(a + (b - a) * P["socks"] for a, b in zip(SHOE, sock))
    for end, ang, side, toe, sh in feet:
        if sh < 0.6:  # 다리를 앞으로 뻗음 → 발바닥이 보임
            k = (0.6 - sh) / 0.6
            _ellipse(ctx, end[0], end[1] - 10 * k, 34 + 8 * k, 30 + 26 * k, shoe)
            continue
        ctx.save(); ctx.translate(*end)
        ctx.rotate(-side * math.sin(ang) * 0.6 + side * 0.15 + P["l_foot" if side < 0 else "r_foot"])
        ctx.scale(1, 1 - 0.45 * toe)
        _ellipse(ctx, side * 14, 6, 46, 24, shoe)
        ctx.restore()
        if P["swell"] > 0.05:  # 붓기 표시
            ctx.set_source_rgba(1, 0.4, 0.4, 0.8 * P["swell"]); ctx.set_line_width(5)
            for k in range(3):
                bx, by = end[0] + side * (48 + 10 * k), end[1] - 120 + k * 22
                ctx.move_to(bx, by); ctx.line_to(bx + side * 22, by - 8); ctx.stroke()

    # 몸통
    c = P["chest"]
    ctx.save(); ctx.scale(c, 1)
    ctx.move_to(-108, -560)
    ctx.curve_to(-130, -470, -105, -380, -92, -312)
    ctx.line_to(92, -312)
    ctx.curve_to(105, -380, 130, -470, 108, -560)
    ctx.curve_to(60, -590, -60, -590, -108, -560)
    ctx.close_path()
    ctx.restore()
    ctx.set_source_rgb(*shirt); ctx.fill_preserve()
    ctx.set_source_rgb(*INKC); ctx.set_line_width(7); ctx.stroke()
    if STYLE.get("cardigan"):  # 안쪽 셔츠 + 단추
        ctx.move_to(-34 * c, -578); ctx.line_to(34 * c, -578); ctx.line_to(22 * c, -318); ctx.line_to(-22 * c, -318); ctx.close_path()
        ctx.set_source_rgb(*STYLE["cardigan"]); ctx.fill_preserve()
        ctx.set_source_rgb(*INKC); ctx.set_line_width(5); ctx.stroke()
        for by in (-520, -450, -380):
            _ellipse(ctx, 40 * c, by, 8, 8, (1, 1, 1), lw=3)
    # 허리띠 느낌
    ctx.set_source_rgb(*pants); ctx.rectangle(-92 * c, -330, 184 * c, 24); ctx.fill()

    # 머리
    ctx.save()
    ctx.translate(0, -590); ctx.rotate(P["head_tilt"]); ctx.translate(0, 590)
    hx, hy, R = 0, -760, 165
    # 뒷머리 (단발)
    ctx.set_source_rgb(*hair)
    ctx.arc(hx, hy - 8, R + 18, math.pi, 2 * math.pi)
    ctx.line_to(hx + R + 18, hy + 95)
    ctx.curve_to(hx + R + 18, hy + 130, hx + R - 20, hy + 130, hx + R - 30, hy + 110)
    ctx.line_to(hx - R + 30, hy + 110)
    ctx.curve_to(hx - R + 20, hy + 130, hx - R - 18, hy + 130, hx - R - 18, hy + 95)
    ctx.close_path(); ctx.fill_preserve()
    ctx.set_source_rgb(*INKC); ctx.set_line_width(6); ctx.stroke()
    puff = P["cheeks"]
    _ellipse(ctx, hx, hy + 8, R + 10 * puff, R - 4, SKIN, lw=7)
    # 앞머리 (이마를 덮는 뱅)
    ctx.move_to(hx - R - 8, hy + 40)
    ctx.arc(hx, hy - 8, R + 10, math.pi * 0.93, math.pi * 2.07)
    ctx.line_to(hx + R + 8, hy + 40)
    ctx.curve_to(hx + R - 10, hy - 20, hx + 120, hy - 40, hx + 95, hy - 38)
    ctx.curve_to(hx + 75, hy - 10, hx + 45, hy - 45, hx + 30, hy - 42)
    ctx.curve_to(hx + 10, hy - 20, hx - 15, hy - 48, hx - 30, hy - 44)
    ctx.curve_to(hx - 50, hy - 15, hx - 80, hy - 48, hx - 100, hy - 40)
    ctx.curve_to(hx - 125, hy - 30, hx - R, hy - 10, hx - R - 8, hy + 40)
    ctx.close_path()
    ctx.set_source_rgb(*hair); ctx.fill_preserve()
    ctx.set_source_rgb(*INKC); ctx.set_line_width(6); ctx.stroke()
    if STYLE.get("gray"):  # 흰머리 결
        ctx.set_source_rgba(1, 1, 1, 0.55); ctx.set_line_width(7)
        for a0, r0 in ((1.08, R - 10), (1.3, R - 5), (1.62, R - 12), (1.8, R - 4)):
            ctx.arc(hx, hy - 8, r0, math.pi * a0, math.pi * (a0 + 0.1)); ctx.stroke()
    # 머리카락 하이라이트
    ctx.set_source_rgba(1, 1, 1, 0.35); ctx.set_line_width(10)
    ctx.arc(hx - 10, hy - 30, R - 35, math.pi * 1.18, math.pi * 1.42); ctx.stroke()
    # 볼터치
    ctx.set_source_rgba(*BLUSH, 0.55)
    for s in (-1, 1):
        ctx.save(); ctx.translate(hx + s * (100 + 8 * puff), hy + 62); ctx.scale(34 + 10 * puff, 18 + 6 * puff)
        ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); ctx.fill()
    # 눈
    eyes = P["eyes"]
    if P["blink"] and eyes == "open" and (t % 2.7) < 0.12:
        eyes = "closed"
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for s in (-1, 1):
        ex, ey = hx + s * 62, hy + 14
        if eyes in ("open", "wide"):
            k = 1.25 if eyes == "wide" else 1.0
            _ellipse(ctx, ex, ey, 20 * k, 29 * k, INKC, stroke=False)
            _ellipse(ctx, ex + 6, ey - 10, 7 * k, 8 * k, (1, 1, 1), stroke=False)
            if eyes == "wide":
                _ellipse(ctx, ex - 7, ey + 9, 4, 4, (1, 1, 1), stroke=False)
        elif eyes == "sleepy":
            _ellipse(ctx, ex, ey + 8, 20, 16, INKC, stroke=False)
            ctx.set_source_rgb(*SKIN); ctx.rectangle(ex - 26, ey - 30, 52, 32); ctx.fill()
            ctx.set_source_rgb(*INKC); ctx.set_line_width(7)
            ctx.move_to(ex - 24, ey + 2); ctx.line_to(ex + 24, ey + 2); ctx.stroke()
        elif eyes == "happy":
            ctx.set_source_rgb(*INKC); ctx.set_line_width(9)
            ctx.move_to(ex - 22, ey + 8); ctx.curve_to(ex - 10, ey - 18, ex + 10, ey - 18, ex + 22, ey + 8); ctx.stroke()
        elif eyes == "closed":
            ctx.set_source_rgb(*INKC); ctx.set_line_width(8)
            ctx.move_to(ex - 22, ey); ctx.curve_to(ex - 10, ey + 14, ex + 10, ey + 14, ex + 22, ey); ctx.stroke()
        elif eyes == "wink" :
            if s < 0:
                ctx.set_source_rgb(*INKC); ctx.set_line_width(9)
                ctx.move_to(ex - 22, ey + 8); ctx.curve_to(ex - 10, ey - 18, ex + 10, ey - 18, ex + 22, ey + 8); ctx.stroke()
            else:
                _ellipse(ctx, ex, ey, 20, 29, INKC, stroke=False)
                _ellipse(ctx, ex + 6, ey - 10, 7, 8, (1, 1, 1), stroke=False)
    if STYLE.get("glasses"):
        ctx.set_source_rgb(*STYLE["glasses"]); ctx.set_line_width(7)
        for s in (-1, 1):
            ctx.new_sub_path(); ctx.arc(hx + s * 62, hy + 14, 44, 0, 2 * math.pi); ctx.stroke()
        ctx.move_to(hx - 18, hy + 8); ctx.curve_to(hx - 8, hy - 2, hx + 8, hy - 2, hx + 18, hy + 8); ctx.stroke()
        for s in (-1, 1):
            ctx.move_to(hx + s * 106, hy + 8); ctx.line_to(hx + s * (R - 2), hy); ctx.stroke()
    # 입
    m = P["mouth"]
    mx, my = hx, hy + 88
    ctx.set_source_rgb(*INKC); ctx.set_line_width(7)
    if m == "smile":
        ctx.move_to(mx - 24, my - 4); ctx.curve_to(mx - 10, my + 14, mx + 10, my + 14, mx + 24, my - 4); ctx.stroke()
    elif m in ("open", "yawn"):
        ry = 30 if m == "yawn" else 18
        ctx.move_to(mx - 26, my - 6)
        ctx.curve_to(mx - 24, my + ry * 1.6, mx + 24, my + ry * 1.6, mx + 26, my - 6)
        ctx.close_path()
        ctx.set_source_rgb(0.75, 0.25, 0.3); ctx.fill_preserve(); ctx.set_source_rgb(*INKC); ctx.stroke()
    elif m == "o":
        _ellipse(ctx, mx, my + 6, 13, 16, (0.75, 0.25, 0.3), lw=6)
    elif m == "flat":
        ctx.move_to(mx - 18, my + 4); ctx.line_to(mx + 18, my + 4); ctx.stroke()
    elif m == "wavy":
        ctx.move_to(mx - 26, my + 6)
        for k in range(4):
            ctx.line_to(mx - 26 + 13 * (k + 1), my + (-4 if k % 2 == 0 else 8))
        ctx.stroke()
    if P["sweat"] > 0.05:
        a = P["sweat"]
        ctx.save(); ctx.translate(hx + R - 10, hy - 40 + 10 * math.sin(t * 6))
        ctx.move_to(0, -30); ctx.curve_to(18, 0, 18, 18, 0, 20); ctx.curve_to(-18, 18, -18, 0, 0, -30)
        ctx.set_source_rgba(0.55, 0.8, 1, a); ctx.fill_preserve()
        ctx.set_source_rgba(*INKC, a); ctx.set_line_width(4); ctx.stroke(); ctx.restore()
    ctx.restore()  # head

    # 팔 (머리 앞)
    hands = {}
    for side, sh, el in ((-1, P["l_sh"], P["l_el"]), (1, P["r_sh"], P["r_el"])):
        end, ang = _limb(ctx, (side * 100 * c, -545), sh, 135, el, 125, side, 42, 36, shirt, SKIN)
        hands[side] = (end, ang)
    for side, (end, ang) in hands.items():
        if held and side == 1:
            held(ctx, end, ang, side)
        _ellipse(ctx, end[0], end[1], 25, 25, SKIN, lw=6)
    ctx.restore()
    return hands


def arm_ik(side, tx, ty, bend=1.0, l1=135, l2=125, shoulder_x=100, shoulder_y=-545):
    """손을 (tx, ty)에 두는 어깨·팔꿈치 각도. 좌표는 캐릭터 기준(발 = 0)."""
    sx = side * shoulder_x
    dx, dy = tx - sx, ty - shoulder_y
    d = max(1e-3, min(l1 + l2 - 1, math.hypot(dx, dy)))
    base = math.atan2(side * dx, dy)
    alpha = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    sh = base + bend * alpha
    ex, ey = sx + side * math.sin(sh) * l1, shoulder_y + math.cos(sh) * l1
    el = math.atan2(side * (tx - ex), ty - ey) - sh
    el = (el + math.pi) % (2 * math.pi) - math.pi
    return sh, el


def arms_to(left=None, right=None, lb=1.0, rb=1.0):
    out = {}
    if left:
        out["l_sh"], out["l_el"] = arm_ik(-1, *left, bend=lb)
    if right:
        out["r_sh"], out["r_el"] = arm_ik(1, *right, bend=rb)
    return out
