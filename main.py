#!/usr/bin/env python3
"""Caught Red-Pawed: a guilty dog, one ruined Christmas dinner.

Pure-standard-library storybook illustration. The whole picture is
drawn from primitives (ellipses, polygons, capsules) on a 2x
supersampled pixel buffer, downsampled, and encoded as a PNG with
zlib/struct -- no external dependencies, fully reproducible.

The joke, readable at a glance: a big golden dog sits in the wreckage
of Christmas dinner wearing the roast turkey as a hat, gravy on its
paws, paw-prints trailing from the tilted table, eyes sliding as far
away from the evidence as they will go. The little plaque says the
rest: IT WASN'T ME.
"""

import math
import os
import struct
import sys
import zlib
from pathlib import Path

SIZE = 1024
SS = 2  # supersampling factor for smooth edges
MAX_BYTES = 1_048_576

# ---------------------------------------------------------------- palette
WALL = (38, 84, 70)
WALL_D = (30, 68, 57)
FLOOR = (122, 79, 48)
FLOOR_D = (102, 64, 38)
CREAM = (252, 240, 214)
DOG = (222, 158, 74)
DOG_D = (196, 128, 52)
DOG_L = (240, 186, 104)
EAR = (122, 72, 38)
EAR_D = (100, 56, 28)
NOSE = (52, 36, 34)
INK = (43, 30, 26)
WHITE = (255, 252, 246)
RED = (190, 44, 44)
RED_D = (152, 32, 38)
GREEN = (36, 110, 66)
GREEN_D = (26, 86, 52)
GREEN_L = (56, 140, 84)
GOLD = (244, 190, 64)
TURKEY = (176, 96, 44)
TURKEY_D = (146, 72, 32)
TURKEY_L = (205, 128, 62)
GRAVY = (128, 66, 30)
GRAVY_L = (162, 92, 44)
SAUCE = (168, 30, 44)
WOOD = (96, 58, 34)
PEA = (92, 168, 72)
SHADOW = (24, 40, 34)


class Canvas:
    """RGB pixel buffer with flat storybook primitives (scaled coords)."""

    def __init__(self):
        self.w = SIZE * SS
        self.buf = bytearray(self.w * self.w * 3)

    def _blend(self, x, y, color, alpha=1.0):
        if 0 <= x < self.w and 0 <= y < self.w:
            i = (y * self.w + x) * 3
            if alpha >= 1.0:
                self.buf[i:i + 3] = bytes(color)
            else:
                for k in range(3):
                    self.buf[i + k] = int(
                        self.buf[i + k] * (1 - alpha) + color[k] * alpha)

    def _span(self, x0, x1, y, color, alpha=1.0):
        x0, x1 = max(0, int(x0)), min(self.w - 1, int(x1))
        if x1 < x0 or not (0 <= y < self.w):
            return
        if alpha >= 1.0:
            i = (y * self.w + x0) * 3
            self.buf[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)
        else:
            for x in range(x0, x1 + 1):
                self._blend(x, y, color, alpha)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        x0, y0, x1, y1 = (int(v * SS) for v in (x0, y0, x1, y1))
        row = bytes(color) * max(0, x1 - x0)
        for y in range(max(0, y0), min(self.w, y1)):
            i = (y * self.w + max(0, x0)) * 3
            if alpha >= 1.0:
                self.buf[i:i + len(row)] = row
            else:
                for x in range(max(0, x0), min(self.w, x1)):
                    self._blend(x, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0, alpha=1.0):
        """Filled ellipse, rot in degrees."""
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        if rot == 0.0:  # fast row spans for the big shapes
            for y in range(int(cy - ry), int(cy + ry) + 1):
                v = (y - cy) / ry
                if abs(v) <= 1.0:
                    half = rx * math.sqrt(1 - v * v)
                    self._span(cx - half, cx + half, y, color, alpha)
            return
        th = math.radians(rot)
        c, s = math.cos(th), math.sin(th)
        ext = math.hypot(rx, ry) + 2
        for y in range(int(cy - ext), int(cy + ext) + 1):
            for x in range(int(cx - ext), int(cx + ext) + 1):
                dx, dy = x - cx, y - cy
                u = (dx * c + dy * s) / rx
                v = (-dx * s + dy * c) / ry
                if u * u + v * v <= 1.0:
                    self._blend(x, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha=alpha)

    def polygon(self, pts, color, alpha=1.0):
        """Scanline polygon fill."""
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(nodes[i], nodes[i + 1], y, color, alpha)

    def line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        """Thick round-capped line: quad body + round caps (span fills)."""
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                      (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color, alpha)
        self.circle(x0, y0, width / 2, color, alpha)
        self.circle(x1, y1, width / 2, color, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
        """Thick elliptical arc, angles in degrees (0 = right, CW)."""
        steps = max(24, int(abs(a1 - a0) * 2))
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, color, alpha)
            prev = p

    def star(self, cx, cy, r_out, r_in, color, rot=-90.0):
        pts = []
        for i in range(10):
            r = r_out if i % 2 == 0 else r_in
            a = math.radians(rot + i * 36)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.polygon(pts, color)

    def downsample(self):
        """Average SSxSS blocks -> SIZE x SIZE RGB bytes."""
        out = bytearray(SIZE * SIZE * 3)
        w = self.w
        for y in range(SIZE):
            for x in range(SIZE):
                acc = [0, 0, 0]
                for dy in range(SS):
                    base = ((y * SS + dy) * w + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        acc[0] += self.buf[i]
                        acc[1] += self.buf[i + 1]
                        acc[2] += self.buf[i + 2]
                o = (y * SIZE + x) * 3
                n = SS * SS
                out[o] = acc[0] // n
                out[o + 1] = acc[1] // n
                out[o + 2] = acc[2] // n
        return bytes(out)


# ------------------------------------------------------------- tiny font
FONT = {
    "I": ["###", ".#.", ".#.", ".#.", "###"],
    "T": ["#####", "..#..", "..#..", "..#..", "..#.."],
    "W": ["#...#", "#...#", "#.#.#", "##.##", "#...#"],
    "A": [".#.", "#.#", "###", "#.#", "#.#"],
    "S": [".####", "#....", ".###.", "....#", "####."],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#"],
    "'": ["#", "#", ".", ".", "."],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"],
    "E": ["#####", "#....", "####.", "#....", "#####"],
    ".": [".", ".", ".", ".", "#"],
    " ": ["...", "...", "...", "...", "..."],
}


def draw_text(cv, text, cx, cy, px, color):
    """Blocky sign lettering, centred on (cx, cy); px = pixel size."""
    widths = [len(FONT[ch][0]) for ch in text]
    total = (sum(widths) + len(text) - 1) * px
    x = cx - total / 2
    for ch, wch in zip(text, widths):
        for r, row in enumerate(FONT[ch]):
            for c, cell in enumerate(row):
                if cell == "#":
                    cv.rect(x + c * px, cy - 2.5 * px + r * px,
                            x + (c + 1) * px - 1, cy - 2.5 * px + (r + 1) * px - 1,
                            color)
        x += (wch + 1) * px


# ------------------------------------------------------------------ scene
def paw_print(cv, cx, cy, scale, rot, color=GRAVY, alpha=0.9):
    cv.ellipse(cx, cy, 17 * scale, 13 * scale, color, rot=rot, alpha=alpha)
    th = math.radians(rot)
    for dx, dy in ((-20, -13), (-7, -19), (7, -19), (20, -13)):
        rx = cx + (dx * math.cos(th) - dy * math.sin(th)) * scale
        ry = cy + (dx * math.sin(th) + dy * math.cos(th)) * scale
        cv.ellipse(rx, ry, 6.5 * scale, 8.5 * scale, color,
                   rot=rot, alpha=alpha)


def broken_plate(cv, cx, cy, r):
    cv.ellipse(cx, cy + 6, r, r * 0.34, SHADOW, alpha=0.35)
    cv.ellipse(cx, cy, r, r * 0.36, WHITE)
    cv.ellipse(cx, cy, r * 0.72, r * 0.24, (226, 222, 210))
    # crack + missing wedge + shards
    cv.line(cx - r * 0.6, cy - 2, cx - r * 0.1, cy + 4, 4, (150, 146, 136))
    cv.line(cx - r * 0.1, cy + 4, cx + r * 0.35, cy - 3, 4, (150, 146, 136))
    cv.polygon([(cx + r * 0.45, cy - r * 0.2), (cx + r * 1.05, cy - r * 0.05),
                (cx + r * 0.8, cy + r * 0.28)], (240, 236, 224))
    cv.polygon([(cx - r * 1.25, cy + r * 0.3), (cx - r * 0.85, cy + r * 0.12),
                (cx - r * 0.95, cy + r * 0.45)], (240, 236, 224))


def draw_scene(cv):
    # ---- room
    cv.rect(0, 0, SIZE, 730, WALL)
    for x in range(0, SIZE, 128):  # wall panels
        cv.rect(x, 0, x + 5, 730, WALL_D, alpha=0.55)
    cv.rect(0, 718, SIZE, 742, WOOD)  # skirting
    cv.rect(0, 742, SIZE, SIZE, FLOOR)
    for i, y in enumerate(range(770, SIZE, 52)):  # floorboards
        cv.rect(0, y, SIZE, y + 5, FLOOR_D, alpha=0.8)
    for x in (140, 470, 800):
        cv.line(x, 742, x - 90, SIZE, 5, FLOOR_D, alpha=0.55)

    # ---- string lights sagging across the top
    for sag, y0 in ((70, 26), (52, 96)):
        prev = None
        for i in range(41):
            x = -20 + i * (1064 / 40)
            y = y0 + sag * math.sin(math.pi * (i % 10) / 10) ** 1.5 \
                if i % 10 else y0
            y = y0 + sag * (1 - abs((i % 10) / 5 - 1)) ** 1.6
            if prev:
                cv.line(prev[0], prev[1], x, y, 4, (26, 44, 38))
            prev = (x, y)
            if i % 2 == 1:
                bulb = [RED, GOLD, (96, 190, 220), (240, 140, 180)][i % 4]
                cv.circle(x, y + 13, 17, bulb, alpha=0.28)
                cv.circle(x, y + 13, 9, bulb)
                cv.circle(x - 3, y + 10, 3, WHITE, alpha=0.9)

    # ---- tilted Christmas tree, left
    cv.ellipse(132, 742, 118, 22, SHADOW, alpha=0.35)
    cv.polygon([(112, 742), (168, 742), (156, 640), (124, 640)], WOOD)
    lean = 46  # whole tree tips to the right
    for i, (cy, half, col) in enumerate(
            ((648, 168, GREEN_D), (548, 140, GREEN),
             (452, 110, GREEN_D), (362, 80, GREEN))):
        cx = 132 + lean * i / 3
        cv.polygon([(cx - half, cy), (cx + half, cy),
                    (cx + lean * 0.55, cy - 168)], col)
        for j in range(9):  # scalloped branch tips
            bx = cx - half + (2 * half) * j / 8
            cv.circle(bx, cy - 4, 17, col)
    ornaments = [(96, 600, RED), (210, 612, GOLD), (150, 540, (96, 190, 220)),
                 (248, 512, RED), (120, 462, GOLD), (205, 430, RED),
                 (168, 372, (240, 140, 180)), (238, 338, GOLD),
                 (86, 668, GOLD), (262, 660, (96, 190, 220))]
    for x, y, col in ornaments:
        cv.circle(x, y, 15, col)
        cv.circle(x - 5, y - 5, 4.5, WHITE, alpha=0.95)
    cv.star(196, 238, 42, 18, GOLD, rot=-72)  # star, knocked askew
    cv.circle(196, 238, 9, (255, 224, 130))
    # fallen bauble + toppled gift at the tree's foot
    cv.circle(318, 806, 19, RED)
    cv.circle(311, 799, 6, WHITE, alpha=0.95)
    cv.polygon([(24, 790), (128, 764), (146, 838), (42, 864)], RED_D)
    cv.line(76, 777, 94, 851, 13, GOLD)
    cv.line(33, 827, 137, 801, 13, GOLD)

    # ---- dining table, right, sliding cloth and all
    cv.ellipse(800, 756, 220, 30, SHADOW, alpha=0.35)
    cv.line(664, 596, 628, 756, 20, WOOD)     # legs, one splayed
    cv.line(950, 548, 988, 744, 20, WOOD)
    cv.line(664, 596, 946, 560, 16, WOOD)
    cv.line(706, 612, 686, 752, 18, WOOD)     # front leg, still standing
    cloth = [(600, 528), (978, 452), (1012, 552), (668, 648),
             (640, 596), (612, 620)]
    cv.polygon(cloth, CREAM)
    cv.polygon([(600, 528), (978, 452), (994, 500), (626, 584)], WHITE)
    for i in range(7):  # red cloth stripes sliding off the edge
        x = 668 + i * 48
        cv.line(x, 540 - i * 7, x + 26, 622 - i * 8, 9, RED, alpha=0.75)
    # the empty platter where the turkey used to be
    cv.ellipse(828, 516, 118, 34, (214, 210, 198))
    cv.ellipse(828, 510, 118, 34, WHITE)
    cv.ellipse(828, 510, 88, 23, (232, 228, 216))
    cv.ellipse(800, 508, 42, 13, GRAVY_L, alpha=0.85)  # gravy ghost
    cv.ellipse(866, 514, 26, 9, SAUCE, alpha=0.8)
    # tipped gravy boat, pouring onto the cloth edge
    cv.ellipse(668, 560, 46, 26, WHITE, rot=38)
    cv.ellipse(668, 560, 32, 16, (226, 222, 210), rot=38)
    cv.arc(640, 534, 22, 22, 120, 330, 9, WHITE)
    cv.polygon([(694, 584), (722, 596), (706, 640), (688, 612)], GRAVY_L)
    # fallen candle + candlestick, peas everywhere
    cv.line(934, 512, 968, 470, 15, CREAM)
    cv.circle(972, 462, 10, GOLD)
    cv.circle(972, 462, 5, (255, 236, 170))
    cv.ellipse(922, 522, 26, 9, GOLD)
    for x, y in ((724, 566), (760, 540), (902, 552), (940, 536),
                 (700, 600), (880, 580), (780, 586)):
        cv.circle(x, y, 8, PEA)
        cv.circle(x - 2, y - 3, 2.5, WHITE, alpha=0.8)
    # wine glass on its side (juice, presumably)
    cv.ellipse(626, 520, 30, 17, (190, 222, 232), alpha=0.85, rot=-24)
    cv.line(652, 532, 686, 548, 7, (190, 222, 232))
    cv.ellipse(640, 548, 44, 12, SAUCE, alpha=0.75)

    # ---- wreckage on the floor
    cv.ellipse(792, 848, 150, 34, GRAVY, alpha=0.92)      # gravy lake
    cv.ellipse(748, 838, 74, 17, GRAVY_L, alpha=0.9)
    cv.ellipse(872, 862, 40, 11, GRAVY_L, alpha=0.8)
    for x, y, r in ((668, 884, 15), (926, 816, 12), (700, 800, 10),
                    (958, 896, 14), (640, 836, 9)):
        cv.circle(x, y, r, GRAVY, alpha=0.9)
    broken_plate(cv, 866, 756, 78)
    broken_plate(cv, 168, 918, 64)
    for x, y in ((724, 792), (756, 812), (912, 908), (660, 928),
                 (982, 780), (596, 876)):
        cv.circle(x, y, 9, PEA)
    # cranberry sauce splat
    for x, y, r in ((596, 806, 30), (562, 828, 16), (632, 830, 13),
                    (588, 776, 11)):
        cv.ellipse(x, y, r, r * 0.45, SAUCE, alpha=0.92)
    # gravy paw-prints: table -> dog. The evidence trail.
    paw_print(cv, 918, 918, 1.1, -38)
    paw_print(cv, 806, 958, 1.25, -20)
    paw_print(cv, 700, 918, 1.05, -8)

    # ============================================================ THE DOG
    cv.ellipse(438, 918, 252, 40, SHADOW, alpha=0.38)
    # tail thumping guiltily behind
    cv.line(238, 838, 118, 762, 52, DOG_D)
    cv.circle(112, 758, 30, CREAM)
    # haunches + body
    cv.ellipse(272, 800, 108, 128, DOG_D, rot=18)
    cv.ellipse(604, 800, 108, 128, DOG_D, rot=-18)
    cv.ellipse(438, 716, 216, 238, DOG)
    cv.ellipse(438, 762, 138, 168, CREAM)          # belly
    cv.ellipse(438, 716, 216, 238, DOG_D, alpha=0.0)
    # back feet with gravy toes
    for fx in (286, 590):
        cv.ellipse(fx, 916, 84, 40, DOG)
        for t in (-44, 0, 44):
            cv.line(fx + t, 890, fx + t, 916, 6, DOG_D)
        cv.ellipse(fx + 30, 928, 34, 15, GRAVY, alpha=0.85)
    # front legs planted, paws red-pawed with gravy
    for lx in (356,):
        cv.line(lx, 760, lx, 896, 74, DOG)
        cv.ellipse(lx, 908, 62, 36, DOG_L)
        for t in (-30, 0, 30):
            cv.line(lx + t, 884, lx + t, 910, 6, DOG_D)
        cv.ellipse(lx - 8, 920, 44, 19, GRAVY, alpha=0.88)
        cv.ellipse(lx + 26, 902, 20, 12, GRAVY_L, alpha=0.9)
    # red collar + bell, splashed with sauce
    cv.arc(438, 560, 168, 96, 18, 162, 40, RED)
    cv.circle(438, 652, 27, GOLD)
    cv.line(420, 660, 456, 660, 7, (176, 128, 32))
    cv.circle(438, 642, 7, (176, 128, 32))
    cv.ellipse(540, 606, 26, 15, SAUCE, alpha=0.9, rot=24)

    # ---- head: huge, caught, looking ANYWHERE but at you
    cv.ellipse(438, 398, 238, 212, DOG)
    cv.ellipse(438, 330, 200, 140, DOG_L, alpha=0.55)
    # floppy ears, one flipped inside-out over the turkey
    cv.ellipse(214, 420, 74, 168, EAR, rot=16)
    cv.ellipse(228, 452, 42, 118, EAR_D, rot=16)
    cv.ellipse(664, 408, 74, 162, EAR, rot=-18)
    cv.ellipse(650, 442, 42, 112, (196, 130, 96), rot=-18)  # flipped lining
    # muzzle
    cv.ellipse(438, 502, 142, 96, CREAM)
    cv.ellipse(438, 470, 88, 58, WHITE, alpha=0.65)
    # cranberry sauce on one cheek: the smoking gun
    for x, y, r in ((566, 492, 26), (596, 516, 15), (548, 524, 12)):
        cv.circle(x, y, r, SAUCE, alpha=0.92)
    cv.circle(558, 484, 7, WHITE, alpha=0.55)
    cv.line(578, 514, 584, 548, 11, SAUCE)
    # nose + guilty little mouth, whistling innocence
    cv.ellipse(438, 458, 52, 36, NOSE)
    cv.ellipse(420, 446, 17, 10, WHITE, alpha=0.5, rot=-18)
    cv.line(438, 494, 438, 522, 8, INK)
    cv.arc(404, 512, 36, 24, 15, 150, 8, INK)       # wobbly half-smile
    cv.circle(492, 534, 15, INK)                    # whistle 'o'
    cv.circle(492, 534, 8, CREAM)
    # drumstick bone poking from the corner of the mouth
    cv.line(500, 542, 566, 578, 17, WHITE)
    cv.circle(574, 584, 17, WHITE)
    cv.circle(560, 596, 15, WHITE)
    cv.ellipse(508, 540, 22, 15, TURKEY, rot=30)
    # eyes: enormous, pupils slid hard to the side
    for ex in (348, 528):
        cv.ellipse(ex, 382, 62, 72, WHITE)
        cv.ellipse(ex, 382, 62, 72, INK, alpha=0.0)
        cv.arc(ex, 382, 62, 72, 0, 360, 5, DOG_D, alpha=0.55)
        cv.circle(ex - 34, 366, 27, INK)            # pupil, far left-up
        cv.circle(ex - 43, 356, 9, WHITE)
        cv.circle(ex - 24, 378, 4.5, WHITE, alpha=0.9)
    # raised, asymmetric guilty eyebrows
    cv.arc(348, 316, 58, 34, 195, 330, 15, EAR_D)
    cv.arc(528, 300, 58, 34, 205, 345, 15, EAR_D)

    # ---- THE TURKEY, worn as a hat. Case closed.
    cv.ellipse(452, 196, 168, 96, TURKEY_D, rot=-9)   # body shadow side
    cv.ellipse(446, 186, 168, 96, TURKEY, rot=-9)
    cv.ellipse(408, 152, 104, 54, TURKEY_L, rot=-12, alpha=0.9)
    cv.ellipse(372, 138, 52, 24, (232, 164, 96), rot=-14, alpha=0.9)
    for sx, sy in ((356, 176), (470, 132), (548, 196), (430, 220)):
        cv.ellipse(sx, sy, 30, 13, TURKEY_D, rot=-10, alpha=0.55)
    # drumsticks up like a crown, bones bare
    for bx, by, ang in ((330, 116, -32), (566, 104, 30)):
        cv.ellipse(bx, by + 34, 46, 62, TURKEY, rot=ang)
        cv.ellipse(bx, by + 22, 30, 44, TURKEY_L, rot=ang, alpha=0.85)
        ex = bx + math.sin(math.radians(ang)) * -58
        ey = by - 34
        cv.line(bx, by + 6, ex, ey, 16, WHITE)
        cv.circle(ex - 10, ey - 8, 15, WHITE)
        cv.circle(ex + 12, ey - 6, 14, WHITE)
    # parsley garnish still on top, gravy dripping onto the forehead
    for x, y in ((420, 96), (452, 86), (484, 98), (436, 112), (468, 114)):
        cv.circle(x, y, 15, GREEN_L)
        cv.circle(x, y, 8, GREEN)
    cv.polygon([(292, 240), (312, 246), (306, 298), (296, 296)], GRAVY_L)
    cv.circle(302, 304, 9, GRAVY_L)
    cv.polygon([(580, 226), (600, 220), (600, 270), (588, 272)], GRAVY_L)
    cv.circle(594, 278, 8, GRAVY_L)

    # ---- one paw raised: "who, me?" (gravy still on it)
    cv.line(640, 700, 716, 560, 66, DOG)
    cv.ellipse(724, 528, 58, 66, DOG_L, rot=-14)
    for t, ty in ((-36, 478), (0, 464), (36, 478)):
        cv.circle(724 + t, ty, 19, DOG_L)
    cv.ellipse(724, 540, 34, 28, (214, 138, 128))     # paw pads
    for t, ty in ((-36, 492), (0, 480), (36, 492)):
        cv.ellipse(724 + t, ty, 12, 14, (214, 138, 128))
    cv.ellipse(706, 566, 30, 16, GRAVY, alpha=0.9, rot=-20)

    # ---- the plaque. The defence rests.
    cv.line(438, 986, 438, 962, 10, WOOD)
    cv.rect(142, 946, 734, 1014, WOOD)
    cv.rect(154, 954, 722, 1006, (116, 74, 42))
    for x, y in ((166, 966), (710, 966), (166, 994), (710, 994)):
        cv.circle(x, y, 5, GOLD)
    draw_text(cv, "IT WASN'T ME.", 438, 981, 8, CREAM)


# ------------------------------------------------------------------- PNG
def encode_png(rgb: bytes) -> bytes:
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main() -> int:
    cv = Canvas()
    draw_scene(cv)
    png = encode_png(cv.downsample())
    if len(png) > MAX_BYTES:
        print(f"entry.png would be {len(png)} bytes, over 1 MiB",
              file=sys.stderr)
        return 1
    dest_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / "entry.png"
    dest.write_bytes(png)
    print(f"entry.png written: {SIZE}x{SIZE}, {len(png)} bytes -> {dest}")
    print("the dog was never near the table. the turkey hat is fashion.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
