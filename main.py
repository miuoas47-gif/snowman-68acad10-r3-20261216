#!/usr/bin/env python3
"""Snowman on His First Beach Job: The Melting Ice Cream Seller.

A deterministic, stdlib-only 1024x1024 illustration rendered pixel by pixel.
No randomness from the clock, no external assets: same bytes every run.
"""
import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)

# palette
NAVY = (23, 52, 74)
INK = (31, 45, 61)
WHITE = (255, 255, 255)
SNOW = (250, 253, 255)
SNOW_SH = (196, 226, 242)
ICE_BLUE = (120, 205, 240)
CORAL = (255, 92, 92)
CORAL_D = (214, 55, 72)
CREAM = (255, 243, 214)
YELLOW = (255, 201, 60)
ORANGE = (255, 140, 42)
PINK = (255, 138, 178)
MINT = (105, 219, 178)
TEAL = (20, 165, 178)
BROWN = (122, 78, 45)
CHOC = (101, 62, 42)
SAND = (250, 222, 160)


def _set(x, y, c, a=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = c
        else:
            buf[i] = int(buf[i] * (1 - a) + c[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def rect(x0, y0, x1, y1, c, a=1.0):
    for y in range(max(0, int(y0)), min(H, int(y1))):
        for x in range(max(0, int(x0)), min(W, int(x1))):
            _set(x, y, c, a)


def ellipse(cx, cy, rx, ry, c, a=1.0):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        for x in range(int(cx - dx), int(cx + dx) + 1):
            _set(x, y, c, a)


def circle(cx, cy, r, c, a=1.0):
    ellipse(cx, cy, r, r, c, a)


def rrect(x0, y0, x1, y1, r, c, a=1.0):
    for y in range(int(y0), int(y1)):
        for x in range(int(x0), int(x1)):
            qx = min(max(x, x0 + r), x1 - r)
            qy = min(max(y, y0 + r), y1 - r)
            if (x - qx) ** 2 + (y - qy) ** 2 <= r * r:
                _set(x, y, c, a)


def poly(pts, c, a=1.0):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        for x in range(int(min(xs)), int(max(xs)) + 1):
            inside = False
            j = len(pts) - 1
            for i in range(len(pts)):
                xi, yi = pts[i]; xj, yj = pts[j]
                if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                    inside = not inside
                j = i
            if inside:
                _set(x, y, c, a)


def line(x0, y0, x1, y1, w, c, a=1.0):
    r = w / 2
    for y in range(int(min(y0, y1) - r - 1), int(max(y0, y1) + r + 2)):
        for x in range(int(min(x0, x1) - r - 1), int(max(x0, x1) + r + 2)):
            vx, vy = x1 - x0, y1 - y0
            t = max(0.0, min(1.0, ((x - x0) * vx + (y - y0) * vy) / (vx * vx + vy * vy)))
            if (x - (x0 + t * vx)) ** 2 + (y - (y0 + t * vy)) ** 2 <= r * r:
                _set(x, y, c, a)


def arc(cx, cy, r, w, a0, a1, c, alpha=1.0):
    for y in range(int(cy - r - w), int(cy + r + w) + 1):
        for x in range(int(cx - r - w), int(cx + r + w) + 1):
            d = math.hypot(x - cx, y - cy)
            if abs(d - r) <= w / 2:
                ang = math.degrees(math.atan2(y - cy, x - cx)) % 360
                lo, hi = a0 % 360, a1 % 360
                if (lo <= ang <= hi) if lo <= hi else (ang >= lo or ang <= hi):
                    _set(x, y, c, alpha)


def outlined_ellipse(cx, cy, rx, ry, fill, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, NAVY)
    ellipse(cx, cy, rx, ry, fill)


def drip(x, y, s, c=ICE_BLUE):
    poly([(x - s * 0.55, y), (x + s * 0.55, y), (x, y - s * 1.5)], c)
    circle(x, y, s * 0.58, c)
    circle(x - s * 0.18, y - s * 0.18, s * 0.16, WHITE, 0.85)


FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'Y': ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    '!': ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    ' ': ["00000"] * 7,
}


def text(s, cx, cy, scale, c):
    w = len(s) * 6 * scale - scale
    x = cx - w // 2
    for ch in s:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    rect(x + gx * scale, cy + gy * scale,
                         x + (gx + 1) * scale, cy + (gy + 1) * scale, c)
        x += 6 * scale


def cone(cx, cy, s, scoops):
    """Ice-cream cone: tip at (cx, cy+s), scoops stacked upward."""
    poly([(cx - s * 0.52, cy), (cx + s * 0.52, cy), (cx, cy + s * 1.45)], (232, 170, 92))
    for t in (-0.3, 0.0, 0.3):
        line(cx + t * s, cy + 4, cx + t * s * 0.25, cy + s * 1.05, 4, BROWN, 0.55)
    line(cx - s * 0.52, cy, cx, cy + s * 1.45, 6, NAVY)
    line(cx + s * 0.52, cy, cx, cy + s * 1.45, 6, NAVY)
    y = cy
    for col in scoops:
        outlined_ellipse(cx, y - s * 0.28, s * 0.58, s * 0.5, col, 6)
        for dx in (-0.38, -0.12, 0.16, 0.4):
            circle(cx + dx * s, y + s * 0.12, s * 0.14, col)
        y -= s * 0.72
    circle(cx, y - s * 0.05, s * 0.16, CORAL_D)  # cherry
    line(cx, y - s * 0.18, cx + s * 0.22, y - s * 0.42, 5, (46, 140, 80))


def cloud(cx, cy, s):
    for dx, dy, r in [(-70, 12, 42), (-25, -14, 56), (35, -8, 50), (82, 14, 38)]:
        circle(cx + dx * s, cy + dy * s, r * s, WHITE, 0.95)
    ellipse(cx, cy + 26 * s, 105 * s, 30 * s, WHITE, 0.95)


def gull(cx, cy, s, flip=1):
    ellipse(cx, cy, 46 * s, 26 * s, WHITE)
    circle(cx + flip * 42 * s, cy - 16 * s, 20 * s, WHITE)
    poly([(cx + flip * 58 * s, cy - 18 * s), (cx + flip * 92 * s, cy - 8 * s),
          (cx + flip * 56 * s, cy - 4 * s)], ORANGE)
    circle(cx + flip * 46 * s, cy - 20 * s, 4.5 * s, INK)
    arc(cx - flip * 6 * s, cy - 26 * s, 52 * s, 13 * s, 195, 330, (210, 228, 240))
    line(cx - flip * 44 * s, cy + 4 * s, cx - flip * 78 * s, cy - 8 * s, 12 * s, (210, 228, 240))


def draw():
    # ---- sky, sea, sand (row gradients) ----
    for y in range(0, 470):
        t = y / 470
        rect(0, y, W, y + 1, (int(64 + 120 * t), int(190 + 45 * t), int(235 + 15 * t)))
    for y in range(470, 660):
        t = (y - 470) / 190
        rect(0, y, W, y + 1, (int(18 + 40 * t), int(160 + 55 * t), int(205 + 30 * t)))
    for y in range(660, H):
        t = (y - 660) / 364
        rect(0, y, W, y + 1, (int(253 - 12 * t), int(228 - 28 * t), int(168 - 42 * t)))

    # sun with rays and a smug grin (he knows exactly what he's doing)
    for k in range(12):
        a = math.radians(k * 30 + 12)
        line(862 + 108 * math.cos(a), 138 + 108 * math.sin(a),
             862 + 148 * math.cos(a), 138 + 148 * math.sin(a), 17, YELLOW)
    outlined_ellipse(862, 138, 96, 96, YELLOW, 7)
    ellipse(862, 138, 96, 96, (255, 214, 92))
    arc(828, 122, 17, 8, 180, 360, INK)
    arc(898, 122, 17, 8, 180, 360, INK)
    arc(862, 148, 42, 9, 15, 165, INK)
    circle(806, 162, 15, ORANGE, 0.55); circle(918, 162, 15, ORANGE, 0.55)

    cloud(190, 120, 1.0); cloud(520, 78, 0.72); cloud(700, 215, 0.55)

    # distant sailboat
    poly([(120, 540), (205, 540), (185, 568), (140, 568)], CORAL_D)
    line(162, 540, 162, 452, 7, BROWN)
    poly([(170, 458), (170, 532), (222, 532)], WHITE)
    poly([(154, 470), (154, 532), (112, 532)], CREAM)

    # sea sparkles + foam edge
    seed = 1234567
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 1024; y = 485 + (seed >> 8) % 155
        line(x, y, x + 26 + seed % 30, y, 5, WHITE, 0.5)
    for x in range(0, 1024, 64):
        ellipse(x + 32, 662, 44, 13, WHITE, 0.9)

    # sand speckles
    for _ in range(260):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        circle(seed % 1024, 690 + (seed >> 8) % 320, 3, (232, 196, 128), 0.8)

    # palm tree, far left, leaning in for shade that doesn't reach him
    line(38, 700, 118, 300, 34, BROWN)
    line(38, 700, 118, 300, 12, (160, 108, 64))
    for ang, ln in [(195, 190), (235, 205), (275, 185), (315, 200), (350, 175), (160, 150)]:
        a = math.radians(ang)
        mx, my = 118 + ln * 0.55 * math.cos(a), 292 + ln * 0.42 * math.sin(a)
        ex, ey = 118 + ln * math.cos(a), 292 + ln * 0.62 * math.sin(a) + 62
        line(118, 292, mx, my, 17, (38, 168, 96))
        line(mx, my, ex, ey, 12, (38, 168, 96))
    circle(102, 312, 19, BROWN); circle(138, 318, 17, BROWN)

    # beach towel + ball, bottom left
    poly([(70, 930), (330, 905), (375, 990), (105, 1018)], CORAL)
    for i, col in enumerate([WHITE, TEAL, WHITE, YELLOW]):
        t = 0.18 + i * 0.2
        line(70 + 260 * t, 930 - 25 * t, 105 + 270 * t, 1018 - 28 * t, 15, col)
    outlined_ellipse(96, 958, 46, 46, WHITE, 6)
    arc(96, 958, 32, 20, 90, 270, CORAL)
    arc(96, 958, 32, 20, 270, 90, TEAL)
    circle(96, 958, 12, YELLOW)

    # ============================ THE CART ============================
    # umbrella pole behind cart
    line(792, 880, 760, 330, 13, BROWN)
    # cart shadow
    ellipse(775, 918, 235, 34, (214, 176, 108), 0.85)
    # cart body
    rrect(588, 628, 968, 872, 26, NAVY)
    rrect(598, 638, 958, 862, 20, (255, 251, 240))
    rrect(598, 638, 958, 706, 20, CORAL)
    rect(598, 690, 958, 706, CORAL)
    text("ICE CREAM", 778, 650, 6, WHITE)
    # glass display with three tubs
    rrect(626, 722, 930, 818, 16, NAVY)
    rrect(636, 732, 920, 808, 12, (205, 240, 250))
    for i, col in enumerate([PINK, MINT, CHOC]):
        tx = 692 + i * 92
        poly([(tx - 40, 806), (tx + 40, 806), (tx + 33, 762), (tx - 33, 762)], (240, 244, 248))
        ellipse(tx, 762, 40, 17, col)
        circle(tx - 14, 752, 15, col); circle(tx + 13, 750, 16, col)
        circle(tx, 742, 7, CORAL_D if i != 2 else PINK)
    line(650, 800, 760, 740, 12, WHITE, 0.55)
    line(800, 804, 895, 744, 9, WHITE, 0.45)
    # little menu flags on the cart front
    for i, col in enumerate([PINK, MINT, YELLOW, TEAL, CORAL]):
        fx = 640 + i * 68
        line(fx, 826, fx + 58, 826, 4, NAVY)
        poly([(fx + 4, 826), (fx + 54, 826), (fx + 29, 852)], col)
    # wheels + handle
    for wx in (660, 896):
        outlined_ellipse(wx, 884, 40, 40, INK, 5)
        circle(wx, 884, 17, (200, 214, 226)); circle(wx, 884, 6, NAVY)
    line(588, 700, 540, 660, 13, NAVY)
    circle(538, 658, 13, CORAL)

    # striped umbrella canopy over the cart (scalloped edge)
    cxu, cyu, ru = 762, 392, 268
    for i in range(8):
        a0 = math.radians(180 + i * 22.5); a1 = math.radians(180 + (i + 1) * 22.5)
        pts = [(cxu, cyu)]
        for k in range(9):
            a = a0 + (a1 - a0) * k / 8
            pts.append((cxu + ru * math.cos(a), cyu + ru * 0.62 * math.sin(a)))
        poly(pts, CORAL if i % 2 == 0 else WHITE)
    for i in range(8):
        a = math.radians(180 + (i + 0.5) * 22.5)
        sx, sy = cxu + ru * math.cos(a), cyu + ru * 0.62 * math.sin(a)
        ellipse(sx, sy + 4, 34, 15, CORAL if i % 2 == 0 else WHITE)
    prev = None
    for k in range(49):
        a = math.radians(180 + k * 180 / 48)
        pt = (cxu + ru * math.cos(a), cyu + ru * 0.62 * math.sin(a))
        if prev:
            line(prev[0], prev[1], pt[0], pt[1], 8, NAVY)
        prev = pt
    line(cxu - ru, cyu, cxu + ru, cyu, 7, NAVY)
    circle(cxu, cyu - ru * 0.62 - 8, 15, YELLOW)
    line(cxu, cyu - ru * 0.62 - 20, cxu, cyu - ru * 0.62 + 4, 8, NAVY)

    # seagull thief perched on the canopy, eyeing the stock
    gull(905, 300, 0.85, flip=-1)

    # ============================ THE SNOWMAN ============================
    # melting puddle he is slowly becoming
    ellipse(392, 928, 265, 52, ICE_BLUE, 0.75)
    ellipse(392, 920, 225, 42, (168, 226, 250), 0.9)
    ellipse(300, 906, 90, 18, WHITE, 0.55)
    for dx, dy, r in [(-245, 18, 22), (238, 26, 18), (-150, 46, 15), (165, 48, 14)]:
        ellipse(392 + dx, 928 + dy, r * 1.7, r * 0.55, ICE_BLUE, 0.7)

    # stick arms first (behind body): left arm waves a cone, right reaches to cart
    line(300, 612, 168, 500, 15, BROWN)
    line(210, 548, 168, 566, 10, BROWN)
    line(168, 500, 138, 452, 10, BROWN)
    line(478, 626, 596, 560, 15, BROWN)
    line(548, 588, 596, 612, 10, BROWN)
    line(596, 560, 628, 528, 10, BROWN)

    # body: three slumping tiers, each leaning a little further right
    outlined_ellipse(378, 792, 178, 148, SNOW, 8)
    ellipse(470, 856, 82, 66, SNOW_SH, 0.45)
    ellipse(320, 726, 70, 44, WHITE, 0.9)
    outlined_ellipse(398, 596, 132, 118, SNOW, 8)
    ellipse(472, 648, 54, 50, SNOW_SH, 0.42)
    ellipse(350, 540, 52, 34, WHITE, 0.9)
    # head, sliding sideways like a scoop about to fall
    outlined_ellipse(430, 420, 108, 100, SNOW, 8)
    ellipse(486, 458, 52, 52, SNOW_SH, 0.55)
    ellipse(386, 362, 42, 26, WHITE, 0.95)
    # melt drips running down the tiers
    for x, y, s in [(330, 520, 17), (486, 548, 14), (300, 700, 19), (520, 742, 15),
                    (404, 884, 16), (262, 828, 13)]:
        drip(x, y, s)
    drip(505, 392, 15); drip(352, 398, 12)

    # coal buttons, one already sliding off
    circle(404, 566, 13, INK); circle(414, 626, 13, INK)
    circle(458, 700, 12, INK)
    drip(458, 726, 10, (90, 120, 150))

    # Hawaiian lei: he dressed for the job, bless him
    lei_cols = [PINK, YELLOW, CORAL, MINT, (255, 170, 60)]
    for i in range(11):
        a = math.radians(18 + i * 14.5)
        lx, ly = 414 + 104 * math.cos(a), 500 + 56 * math.sin(a)
        for k in range(5):
            pa = math.radians(k * 72 + i * 20)
            circle(lx + 11 * math.cos(pa), ly + 11 * math.sin(pa), 10, lei_cols[i % 5])
        circle(lx, ly, 6, WHITE)

    # face: tilted sunglasses, droopy carrot, worried little 'o'
    line(336, 404, 512, 378, 10, INK)
    rrect(352, 388, 428, 442, 20, INK)
    rrect(440, 380, 516, 434, 20, INK)
    line(364, 432, 404, 396, 10, ICE_BLUE, 0.8)
    line(452, 424, 492, 388, 10, ICE_BLUE, 0.8)
    # carrot nose, wilting downward in the heat
    poly([(452, 448), (452, 478), (580, 516)], ORANGE)
    line(452, 448, 580, 516, 6, NAVY)
    line(452, 478, 580, 516, 6, NAVY)
    line(492, 468, 500, 488, 5, CORAL_D)
    line(528, 486, 534, 500, 5, CORAL_D)
    ellipse(428, 492, 17, 21, INK)
    ellipse(428, 492, 8, 12, CORAL_D)
    circle(360, 476, 22, PINK, 0.75); circle(512, 462, 18, PINK, 0.65)

    # vendor cap, slipping over one side
    arc(424, 348, 92, 58, 185, 352, CORAL)
    ellipse(424, 330, 94, 44, CORAL)
    arc(392, 348, 58, 10, 190, 330, WHITE, 0.85)
    arc(462, 348, 52, 10, 215, 345, WHITE, 0.85)
    ellipse(516, 356, 62, 16, CORAL_D)  # brim
    circle(424, 292, 15, YELLOW)

    # cone in his raised left hand, already dripping on him
    cone(150, 372, 62, [PINK, MINT])
    drip(150, 486, 13, PINK)
    drip(118, 470, 10, MINT)

    # scoop in his right hand, mid-serve toward the cart
    cone(624, 500, 40, [(255, 214, 120)])
    drip(652, 552, 10, (255, 214, 120))

    # ============================ FOREGROUND GAGS ============================
    # chalkboard sign planted in the sand
    line(120, 820, 104, 910, 12, BROWN); line(238, 820, 254, 910, 12, BROWN)
    rrect(78, 716, 282, 836, 14, NAVY)
    rrect(90, 728, 270, 824, 10, (38, 84, 84))
    text("MELTY!", 180, 744, 5, CREAM)
    text("ICE", 180, 794, 4, MINT)

    # tip jar with one hopeful coin
    poly([(700, 952), (762, 952), (754, 1012), (708, 1012)], (205, 240, 250))
    line(700, 952, 708, 1012, 6, NAVY); line(762, 952, 754, 1012, 6, NAVY)
    ellipse(731, 952, 32, 9, NAVY)
    outlined_ellipse(731, 992, 17, 17, YELLOW, 4)
    text("TIPS", 731, 920, 3, NAVY)

    # crab customer with a coin, patiently queueing
    ellipse(872, 972, 52, 34, CORAL)
    ellipse(872, 960, 40, 24, (255, 122, 110))
    for dx in (-16, 16):
        line(872 + dx, 940, 872 + dx * 1.4, 912, 7, CORAL_D)
        circle(872 + dx * 1.4, 906, 13, WHITE); circle(872 + dx * 1.4, 906, 6, INK)
    circle(806, 948, 26, CORAL); circle(938, 948, 26, CORAL)
    poly([(806, 948), (772, 922), (788, 962)], CORAL_D)
    poly([(938, 948), (972, 922), (956, 962)], CORAL_D)
    outlined_ellipse(938, 912, 16, 16, YELLOW, 4)
    for dx in (-42, -24, 24, 42):
        line(872 + dx, 998, 872 + dx * 1.5, 1018, 8, CORAL_D)
    arc(872, 966, 20, 6, 20, 160, INK)

    # starfish + shells
    for k in range(5):
        a = math.radians(-90 + k * 72)
        line(560, 972, 560 + 40 * math.cos(a), 972 + 40 * math.sin(a), 20, ORANGE)
    circle(560, 972, 17, (255, 170, 80))
    for dx, dy in [(-8, 0), (8, -6), (0, 9)]:
        circle(560 + dx, 972 + dy, 4, CORAL_D)
    ellipse(470, 986, 26, 17, PINK)
    arc(470, 986, 17, 5, 180, 360, CORAL_D)
    ellipse(640, 1000, 20, 13, (255, 214, 170))

    # thermometer stuck in the sand: dangerously cheerful
    rrect(972, 700, 1006, 848, 17, NAVY)
    rrect(979, 707, 999, 841, 11, WHITE)
    rect(984, 728, 994, 824, CORAL_D)
    circle(989, 830, 14, CORAL_D)
    for ty in (728, 760, 792):
        line(962, ty, 974, ty, 5, NAVY)

    for hx, hy in [(300, 300), (560, 300), (618, 420)]:
        pts = [(hx + 16 * math.sin(k * 1.4), hy - k * 13) for k in range(6)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            line(x0, y0, x1, y1, 7, ORANGE, 0.75)
    for dx, dy in [(-128, -38), (132, -52), (-118, 44), (126, 30)]:
        drip(430 + dx, 420 + dy, 11)

    # flying gull with a stolen mini cone
    gull(300, 205, 0.62, flip=1)
    cone(352, 232, 26, [PINK])


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    out = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.environ.get("OUTPUT_DIR") or "/output"
    os.makedirs(out, exist_ok=True)
    draw()
    write_png(os.path.join(out, "entry.png"))


if __name__ == "__main__":
    main()
