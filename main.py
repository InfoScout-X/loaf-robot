#!/usr/bin/env python3
# Loaf Achieved: a flour-dusted robot resting in loaf pose.
"""Loaf Achieved: a flour-dusted kitchen robot hoists its first sourdough.

Writes a deterministic 1024x1024 PNG to /output/entry.png (or argv[1]).
Pure standard library: a supersampled rasteriser plus a hand-rolled PNG
encoder, so it needs no Pillow, no fonts, no network and no input.
Two runs write byte-identical output.
"""

import math
import os
import struct
import sys
import zlib

S = 1024
SS = 2
W = S * SS


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self):
        self.px = bytearray(W * W * 3)
        self._tables = {}

    def span(self, x0, x1, y, color, alpha=255):
        if y < 0 or y >= W:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        base = (y * W + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.px[base:base + n * 3] = bytes(color) * n
            return
        key = (color, alpha)
        tables = self._tables.get(key)
        if tables is None:
            a = alpha / 255.0
            tables = tuple(bytes(int(v * (1 - a) + c * a)
                                 for v in range(256)) for c in color)
            self._tables[key] = tables
        px = self.px
        end = base + n * 3
        for ch in range(3):
            px[base + ch:end:3] = bytes(px[base + ch:end:3]).translate(
                tables[ch])

    def rect(self, x0, y0, x1, y1, color, alpha=255):
        for y in range(int(y0 * SS), int(y1 * SS)):
            self.span(int(x0 * SS), int(x1 * SS) - 1, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        for dy in range(-int(ry * SS), int(ry * SS) + 1):
            t = dy / (ry * SS)
            if abs(t) > 1:
                continue
            half = rx * SS * math.sqrt(1 - t * t)
            self.span(int(cx * SS - half), int(cx * SS + half),
                      int(cy * SS) + dy, color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def ring(self, cx, cy, rx, ry, width, color, alpha=255,
             a0=0.0, a1=360.0):
        steps = max(24, int(abs(a1 - a0) * 2))
        for i in range(steps + 1):
            ang = math.radians(a0 + (a1 - a0) * i / steps)
            self.circle(cx + rx * math.cos(ang), cy + ry * math.sin(ang),
                        width / 2, color, alpha)

    def polygon(self, pts, color, alpha=255):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = yy / SS
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(int(nodes[i] * SS), int(nodes[i + 1] * SS),
                          yy, color, alpha)

    def line(self, x0, y0, x1, y1, width, color, alpha=255):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(dist / max(1.5, width / 3)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2, color, alpha)

    def rrect(self, x0, y0, x1, y1, r, color, alpha=255):
        self.rect(x0 + r, y0, x1 - r, y1, color, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, color, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                        (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color, alpha)

    def blob(self, cx, cy, rx, ry, color, alpha=255, lean=0.0,
             sag=0.0, wobble=0.0, phase=0.0):
        """Asymmetric rounded blob: a loaf / cloud silhouette."""
        pts = []
        for i in range(72):
            ang = 2 * math.pi * i / 72
            c, s = math.cos(ang), math.sin(ang)
            rmod = 1 + wobble * math.sin(3 * ang + phase)
            x = cx + rx * c * rmod + lean * max(0.0, -s)
            y = cy + ry * s * rmod + sag * max(0.0, c) ** 2 * max(0.0, s)
            pts.append((x, y))
        self.polygon(pts, color, alpha)
        return pts

    def save(self, path):
        raw = bytearray()
        px = self.px
        for y in range(S):
            raw.append(0)
            row0 = (2 * y) * W * 3
            row1 = (2 * y + 1) * W * 3
            for x in range(S):
                i0 = row0 + 6 * x
                i1 = row1 + 6 * x
                for ch in range(3):
                    raw.append((px[i0 + ch] + px[i0 + ch + 3] +
                                px[i1 + ch] + px[i1 + ch + 3]) // 4)

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data +
                    struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        png = (b"\x89PNG\r\n\x1a\n" +
               chunk(b"IHDR", struct.pack(">IIBBBBB", S, S, 8, 2, 0, 0, 0)) +
               chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
               chunk(b"IEND", b""))
        with open(path, "wb") as fh:
            fh.write(png)


# palette: warm bakery tones against a cool steel robot
INK = (74, 44, 32)
CREAM = (255, 243, 214)
WALL_T = (250, 214, 160)
WALL_B = (238, 164, 110)
WOOD = (146, 90, 52)
WOOD_D = (110, 64, 36)
TEAL = (64, 156, 158)
TEAL_D = (38, 110, 118)
TEAL_L = (150, 216, 208)
METAL = (238, 240, 235)
APRON = (255, 250, 238)
CRUST = (196, 116, 44)
CRUST_L = (232, 164, 82)
CRUST_D = (146, 78, 30)
FLOUR = (255, 252, 244)
GLOW = (255, 214, 110)
PINK = (244, 140, 130)


def flour_dust(cv, cx, cy, rx, ry, count, seed, rmax=9, alpha=170):
    """Deterministic speckles of flour inside an ellipse."""
    state = seed
    for _ in range(count):
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        a = (state % 6283) / 1000.0
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        rr = math.sqrt((state % 1000) / 1000.0)
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        r = 2 + (state % 1000) / 1000.0 * rmax
        cv.circle(cx + rx * rr * math.cos(a), cy + ry * rr * math.sin(a),
                  r, FLOUR, alpha)


def draw():
    cv = Canvas()

    # --- warm kitchen wall, vertical gradient + soft centre glow
    for y in range(S):
        cv.rect(0, y, S, y + 1, mix(WALL_T, WALL_B, y / S))
    for r, a in ((520, 14), (420, 16), (320, 18)):
        cv.ellipse(512, 430, r, r * 0.82, GLOW, a)
    # tile hints
    for x in range(64, S, 128):
        cv.line(x, 0, x, 760, 3, (255, 255, 255), 20)
    for y in range(96, 760, 128):
        cv.line(0, y, S, y, 3, (255, 255, 255), 20)

    # --- arched window, left, evening light
    cv.rrect(56, 92, 252, 430, 90, INK)
    cv.rrect(68, 104, 240, 418, 80, (255, 196, 120))
    cv.ellipse(154, 250, 78, 120, (255, 226, 160))
    cv.circle(196, 176, 34, (255, 244, 200))
    cv.line(154, 104, 154, 418, 10, INK)
    cv.line(68, 262, 240, 262, 10, INK)
    cv.rect(44, 424, 264, 444, WOOD_D)
    # plant on the sill
    cv.polygon([(118, 424), (190, 424), (178, 376), (130, 376)], (188, 96, 62))
    for ang, ln in ((-60, 62), (-30, 78), (0, 86), (30, 74), (58, 58)):
        ex = 154 + ln * math.sin(math.radians(ang))
        ey = 378 - ln * math.cos(math.radians(ang))
        cv.line(154, 378, ex, ey, 9, (74, 140, 84))
        cv.ellipse(ex, ey, 17, 10, (96, 168, 96))

    # --- shelf with jars, right
    cv.rect(760, 300, 986, 320, WOOD_D)
    cv.rect(760, 300, 986, 308, WOOD)
    for x, w, h, col in ((782, 52, 92, (214, 120, 84)),
                         (852, 44, 70, (120, 172, 160)),
                         (912, 56, 104, (238, 196, 110))):
        cv.rrect(x, 300 - h, x + w, 300, 10, INK)
        cv.rrect(x + 5, 300 - h + 5, x + w - 5, 295, 8, col)
        cv.rect(x + 4, 300 - h - 12, x + w - 4, 300 - h + 2, WOOD_D)
    # hanging utensils
    for x in (800, 872, 944):
        cv.line(x, 336, x, 392, 7, INK)
    cv.circle(800, 414, 24, (176, 186, 190))
    cv.circle(800, 414, 15, (206, 214, 216))
    cv.rrect(856, 392, 888, 442, 12, (176, 186, 190))
    cv.polygon([(928, 392), (960, 392), (950, 448), (938, 448)], (214, 140, 84))

    # --- pendant lamp
    cv.line(512, 0, 512, 54, 8, INK)
    cv.polygon([(452, 118), (572, 118), (536, 52), (488, 52)], TEAL_D)
    cv.ellipse(512, 120, 62, 14, GLOW)
    cv.circle(512, 132, 17, (255, 240, 190))

    # --- counter and floor shadow
    cv.rect(0, 756, S, 792, WOOD)
    cv.rect(0, 756, S, 766, (178, 118, 70))
    cv.rect(0, 792, S, S, (196, 128, 82))
    for x in range(40, S, 170):
        cv.line(x, 792, x - 60, S, 5, (170, 104, 64), 120)
    cv.ellipse(512, 930, 330, 52, (120, 66, 36), 90)

    # --- flour sack, slumped and spilling, left of the robot
    cv.ellipse(196, 922, 128, 24, FLOUR, 190)
    cv.polygon([(116, 914), (128, 772), (264, 772), (282, 914)], INK)
    cv.polygon([(126, 906), (136, 782), (256, 782), (272, 906)], (226, 196, 152))
    cv.polygon([(128, 772), (264, 772), (252, 734), (142, 734)], INK)
    cv.polygon([(138, 766), (254, 766), (244, 742), (150, 742)], (240, 216, 178))
    cv.ellipse(196, 742, 52, 15, FLOUR)
    cv.circle(196, 844, 42, (250, 240, 218))
    cv.ring(196, 844, 42, 42, 6, (188, 140, 96))
    cv.line(196, 872, 196, 820, 7, CRUST)
    for dy in (0, 16, 32):
        cv.line(196, 828 + dy, 176, 812 + dy, 7, CRUST_L)
        cv.line(196, 828 + dy, 216, 812 + dy, 7, CRUST_L)
    cv.ellipse(300, 896, 74, 22, FLOUR, 215)
    cv.ellipse(268, 866, 44, 17, FLOUR, 200)
    flour_dust(cv, 290, 880, 80, 34, 20, 41, 6, 140)

    # --- mixing bowl + rolling pin, right
    cv.ellipse(836, 916, 118, 30, (120, 66, 36), 90)
    cv.polygon([(736, 838), (936, 838), (892, 918), (780, 918)], INK)
    cv.polygon([(746, 842), (926, 842), (888, 908), (784, 908)], TEAL)
    cv.ellipse(836, 842, 92, 22, TEAL_L)
    cv.ellipse(836, 840, 76, 16, (250, 232, 196))
    cv.line(884, 842, 952, 770, 16, WOOD)
    cv.circle(954, 768, 15, WOOD_D)
    cv.line(700, 946, 900, 922, 30, (222, 172, 116))
    cv.line(664, 950, 706, 946, 17, WOOD_D)
    cv.line(896, 923, 940, 918, 17, WOOD_D)
    flour_dust(cv, 800, 936, 110, 20, 18, 97, 6, 140)

    # ================= robot =================
    # stool it stands on to be tall enough for glory
    cv.polygon([(404, 896), (620, 896), (648, 946), (376, 946)], INK)
    cv.polygon([(414, 900), (610, 900), (632, 938), (392, 938)], WOOD)
    cv.rect(420, 946, 452, 990, WOOD_D)
    cv.rect(572, 946, 604, 990, WOOD_D)

    # legs and feet (one foot triumphantly forward)
    cv.line(472, 806, 462, 884, 34, TEAL_D)
    cv.line(552, 806, 586, 878, 34, TEAL_D)
    cv.ellipse(452, 894, 46, 17, INK)
    cv.ellipse(452, 889, 42, 15, (214, 96, 72))
    cv.ellipse(606, 888, 48, 17, INK)
    cv.ellipse(606, 883, 44, 15, (214, 96, 72))

    # raised arms, behind the board (drawn before torso top / board)
    cv.line(428, 640, 332, 486, 40, TEAL_D)
    cv.line(332, 486, 386, 340, 36, TEAL)
    cv.line(596, 640, 692, 492, 40, TEAL_D)
    cv.line(692, 492, 652, 348, 36, TEAL)
    # elbow joints
    cv.circle(332, 486, 25, INK)
    cv.circle(332, 486, 19, METAL)
    cv.circle(692, 492, 25, INK)
    cv.circle(692, 492, 19, METAL)

    # torso: round teal body
    cv.ellipse(512, 716, 138, 128, INK)
    cv.ellipse(512, 712, 130, 120, TEAL)
    cv.ellipse(462, 656, 62, 44, TEAL_L, 120)
    # apron, flour-dusted, with a pocket
    cv.polygon([(446, 640), (578, 640), (606, 820), (418, 820)], INK)
    cv.polygon([(454, 648), (570, 648), (596, 812), (428, 812)], APRON)
    cv.line(458, 650, 446, 612, 13, APRON)
    cv.line(566, 650, 578, 612, 13, APRON)
    cv.rrect(474, 736, 550, 796, 12, (240, 228, 204))
    cv.ring(512, 766, 24, 18, 6, (214, 180, 140))
    flour_dust(cv, 512, 726, 76, 78, 46, 1234, 10, 190)
    # flour handprints on the apron
    for hx, hy in ((466, 700), (562, 764)):
        cv.circle(hx, hy, 13, FLOUR, 210)
        for dx in (-14, -5, 5, 14):
            cv.line(hx + dx, hy - 8, hx + dx * 1.25, hy - 26, 7, FLOUR, 210)

    # neck + head: big cream dome
    cv.rect(488, 566, 536, 606, TEAL_D)
    cv.ellipse(512, 492, 128, 112, INK)
    cv.ellipse(512, 488, 120, 104, METAL)
    cv.ellipse(464, 432, 58, 36, (255, 255, 255), 150)
    # ear caps
    cv.circle(390, 508, 22, INK)
    cv.circle(390, 508, 16, (214, 96, 72))
    cv.circle(634, 508, 22, INK)
    cv.circle(634, 508, 16, (214, 96, 72))
    # face screen
    cv.ellipse(512, 500, 96, 78, (44, 52, 66))
    cv.ellipse(512, 494, 90, 72, (56, 68, 86))
    # one big glowing eye, squinting with pride; the other a happy arc
    cv.ellipse(466, 490, 30, 34, GLOW)
    cv.ellipse(466, 496, 17, 21, (255, 244, 200))
    cv.circle(473, 482, 6, (255, 255, 255))
    cv.polygon([(430, 452), (504, 444), (504, 464), (430, 474)],
               (56, 68, 86))  # proud squint lid over the top of the eye
    cv.line(434, 472, 500, 462, 7, GLOW)
    cv.ring(562, 494, 25, 21, 11, GLOW, a0=195, a1=345)
    # raised brows
    cv.line(536, 446, 590, 440, 9, GLOW)
    # open delighted smile
    cv.polygon([(482, 532), (546, 532), (538, 568), (490, 568)], (122, 52, 48))
    cv.ellipse(514, 560, 17, 9, PINK)
    cv.ring(514, 530, 32, 28, 8, GLOW, a0=12, a1=168)
    # rosy cheeks, one flour-smudged
    cv.ellipse(438, 536, 19, 12, PINK, 190)
    cv.ellipse(588, 536, 19, 12, PINK, 190)
    cv.ellipse(598, 514, 20, 10, FLOUR, 140)
    flour_dust(cv, 512, 438, 100, 34, 16, 777, 6, 150)
    flour_dust(cv, 428, 552, 34, 24, 8, 555, 5, 140)

    # chef hat, tilted jauntily to one side, dusted white
    cv.blob(428, 392, 74, 46, INK, lean=-14, wobble=0.06, phase=0.4)
    cv.blob(428, 389, 68, 41, (255, 255, 255), lean=-14, wobble=0.06, phase=0.4)
    cv.circle(384, 372, 34, (255, 255, 255))
    cv.circle(436, 356, 40, (255, 255, 255))
    cv.circle(482, 380, 30, (250, 248, 240))
    cv.polygon([(376, 420), (486, 402), (490, 432), (380, 450)], INK)
    cv.polygon([(384, 420), (478, 404), (481, 426), (388, 442)], APRON)
    flour_dust(cv, 428, 384, 66, 34, 16, 31337, 6, 140)

    # ================= board + loaf, hoisted =================
    # motion arcs: it is wobbling up there
    cv.ring(512, 290, 336, 150, 5, (255, 255, 255), 90, a0=212, a1=244)
    cv.ring(512, 290, 336, 150, 5, (255, 255, 255), 90, a0=298, a1=330)
    # wooden board, tilted, loaf sliding toward the low end
    cv.polygon([(300, 340), (724, 300), (732, 332), (308, 374)], INK)
    cv.polygon([(308, 342), (716, 304), (722, 328), (314, 366)], (222, 172, 116))
    cv.line(330, 352, 700, 318, 5, (196, 144, 88), 160)
    # hands gripping the board underside
    for hx, hy in ((386, 350), (652, 328)):
        cv.circle(hx, hy, 27, INK)
        cv.circle(hx, hy, 21, METAL)
        for dx in (-13, 0, 13):
            cv.line(hx + dx, hy - 14, hx + dx, hy - 30, 10, METAL)
    flour_dust(cv, 512, 332, 190, 14, 18, 2024, 5, 150)

    # the lopsided loaf: huge, sagging to the right, leaning off the board
    cv.blob(530, 222, 224, 112, INK, lean=34, sag=46, wobble=0.045, phase=2.0)
    cv.blob(530, 218, 215, 105, CRUST, lean=34, sag=46, wobble=0.045, phase=2.0)
    cv.blob(500, 198, 182, 82, CRUST_L, lean=30, sag=30, wobble=0.04, phase=2.0)
    cv.blob(452, 172, 118, 50, (244, 190, 112), lean=22, wobble=0.05, phase=1.0)
    # drooping tip hanging over the board's edge
    cv.blob(714, 282, 56, 62, INK, sag=30, wobble=0.05)
    cv.blob(712, 278, 48, 54, CRUST, sag=30, wobble=0.05)
    cv.ellipse(702, 254, 28, 22, CRUST_L)
    # scoring slashes, opening pale
    for sx, sy, ln in ((408, 182, 66), (512, 158, 78), (612, 178, 66)):
        cv.line(sx - ln // 2, sy + 13, sx + ln // 2, sy - 13, 17,
                (250, 226, 182))
        cv.line(sx - ln // 2, sy + 15, sx + ln // 2, sy - 11, 5, CRUST_D, 130)
    # flour dusting on top + a heroic crumb falling
    flour_dust(cv, 512, 152, 165, 34, 34, 4242, 6, 170)
    cv.circle(768, 392, 10, CRUST_L)
    cv.circle(744, 436, 7, CRUST)
    cv.line(768, 368, 768, 380, 5, INK, 110)
    cv.line(744, 414, 744, 426, 5, INK, 110)

    # flour cloud puffs around the triumph
    for cx, cy, r in ((262, 316, 30), (306, 272, 22), (792, 206, 28),
                      (826, 254, 20), (322, 580, 20), (712, 576, 22)):
        cv.circle(cx, cy, r, FLOUR, 45)
        cv.circle(cx - r // 3, cy - r // 4, r * 2 // 3, FLOUR, 55)
    flour_dust(cv, 512, 430, 370, 300, 46, 9001, 3, 90)

    # sparkles of pride
    for cx, cy, r in ((238, 150, 20), (806, 120, 24), (872, 470, 18),
                      (168, 560, 16)):
        cv.polygon([(cx, cy - r), (cx + r // 4, cy - r // 4),
                    (cx + r, cy), (cx + r // 4, cy + r // 4),
                    (cx, cy + r), (cx - r // 4, cy + r // 4),
                    (cx - r, cy), (cx - r // 4, cy - r // 4)],
                   (255, 226, 140), 230)


    return cv


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    folder = os.path.dirname(out)
    if folder:
        os.makedirs(folder, exist_ok=True)
    draw().save(out)


if __name__ == "__main__":
    main()
