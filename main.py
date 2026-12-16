#!/usr/bin/env python3
"""Sofa Fluff Denial: a golden retriever who definitely did not do it.

Pure-stdlib procedural cartoon. Renders at 2x and box-downsamples to
1024x1024 for anti-aliasing, then writes a PNG with a hand-rolled encoder.
"""
import math
import os
import struct
import zlib

S = 2                 # supersampling factor
W = 1024 * S
H = 1024 * S

# palette (r, g, b)
INK = (74, 44, 28)
WALL_TOP = (250, 226, 188)
WALL_BOT = (244, 199, 156)
FLOOR = (166, 106, 66)
FLOOR_D = (140, 86, 52)
RUG = (176, 62, 66)
RUG_D = (146, 46, 54)
CREAM = (255, 243, 214)
SOFA = (46, 128, 138)
SOFA_D = (32, 99, 110)
SOFA_L = (74, 156, 164)
GOLD = (232, 164, 76)
GOLD_D = (199, 128, 48)
GOLD_L = (247, 196, 112)
MUZZLE = (255, 228, 178)
FLUFF = (255, 252, 244)
FLUFF_S = (232, 222, 204)
FLUFF_O = (196, 182, 160)
PINK = (244, 150, 150)
BLACK = (38, 30, 28)
WHITE = (255, 255, 255)


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def span(self, y, x0, x1, color):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = bytes(color) * n

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * S), int(y1 * S) + 1):
            self.span(y, int(x0 * S), int(x1 * S), color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        y0, y1 = int(cy - ry), int(cy + ry)
        for y in range(y0, y1 + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(y, int(cx - dx), int(cx + dx), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, pts, color):
        p = [(x * S, y * S) for x, y in pts]
        ys = [q[1] for q in p]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(p)):
                x1, y1 = p[i]
                x2, y2 = p[(i + 1) % len(p)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, int(xs[i]), int(xs[i + 1]), color)

    def line(self, x0, y0, x1, y1, width, color):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / max(1.0, width * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2, color)

    def curve(self, x0, y0, cx, cy, x1, y1, width, color):
        steps = 40
        prev = (x0, y0)
        for i in range(1, steps + 1):
            t = i / steps
            x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t ** 2 * x1
            y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t ** 2 * y1
            self.line(prev[0], prev[1], x, y, width, color)
            prev = (x, y)

    def rrect(self, x0, y0, x1, y1, r, color):
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color)

    def outlined_ellipse(self, cx, cy, rx, ry, color, ow=5):
        self.ellipse(cx, cy, rx + ow, ry + ow, INK)
        self.ellipse(cx, cy, rx, ry, color)


def fluff_tuft(c, cx, cy, scale=1.0):
    """A puffy cluster of stuffing with a soft outline and shading."""
    blobs = [(-26, 6, 24), (0, -10, 30), (27, 5, 24), (-8, 12, 24),
             (14, 13, 20)]
    for dx, dy, r in blobs:
        c.circle(cx + dx * scale, cy + dy * scale, (r + 3) * scale, FLUFF_O)
    for dx, dy, r in blobs:
        c.circle(cx + dx * scale, cy + dy * scale, r * scale, FLUFF)
    for dx, dy, r in blobs[:3]:
        c.circle(cx + (dx - 6) * scale, cy + (dy - 8) * scale,
                 r * 0.42 * scale, WHITE)
    c.curve(cx - 18 * scale, cy + 20 * scale, cx, cy + 10 * scale,
            cx + 18 * scale, cy + 19 * scale, 3 * scale, FLUFF_S)
    c.curve(cx - 24 * scale, cy + 4 * scale, cx - 10 * scale,
            cy - 4 * scale, cx + 2 * scale, cy + 2 * scale,
            2.5 * scale, FLUFF_S)
    c.curve(cx + 6 * scale, cy + 12 * scale, cx + 18 * scale,
            cy + 5 * scale, cx + 28 * scale, cy + 13 * scale,
            2.5 * scale, FLUFF_S)


# tiny vector stroke font, only the glyphs the speech bubble needs.
# Each glyph: polylines in a 40x56 box.
GLYPHS = {
    "W": [[(1, 2), (9, 54), (20, 20), (31, 54), (39, 2)]],
    "A": [[(2, 54), (20, 2), (38, 54)], [(10, 38), (30, 38)]],
    "S": [[(36, 12), (26, 3), (13, 3), (5, 13), (8, 25), (20, 30),
           (32, 35), (36, 45), (28, 54), (13, 54), (4, 46)]],
    "N": [[(3, 54), (3, 2), (37, 54), (37, 2)]],
    "'": [[(22, 2), (17, 18)]],
    "T": [[(2, 3), (38, 3)], [(20, 3), (20, 54)]],
    "M": [[(3, 54), (3, 2), (20, 30), (37, 2), (37, 54)]],
    "E": [[(37, 3), (5, 3), (5, 53), (37, 53)], [(5, 28), (30, 28)]],
    ".": [],
    " ": [],
}


def draw_text(c, text, cx, cy, scale=1.0, color=INK):
    advance = 52 * scale
    w = len(text) * advance - 12 * scale
    x = cx - w / 2
    y = cy - 28 * scale
    for ch in text:
        if ch == ".":
            c.circle(x + 10 * scale, y + 50 * scale, 5.5 * scale, color)
        for stroke in GLYPHS[ch]:
            for i in range(len(stroke) - 1):
                c.line(x + stroke[i][0] * scale, y + stroke[i][1] * scale,
                       x + stroke[i + 1][0] * scale,
                       y + stroke[i + 1][1] * scale, 8 * scale, color)
        x += advance


def draw_room(c):
    # wall gradient
    for y in range(0, 690, 6):
        t = y / 690
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        c.rect(0, y, 1024, y + 6, col)
    # skirting + floor planks
    c.rect(0, 672, 1024, 692, (255, 240, 216))
    c.rect(0, 692, 1024, 1024, FLOOR)
    for i, y in enumerate(range(730, 1024, 58)):
        c.rect(0, y, 1024, y + 4, FLOOR_D)
        for x in range((i * 173) % 340, 1024, 340):
            c.rect(x, y - 54, x + 4, y, FLOOR_D)
    # rug
    c.ellipse(512, 905, 452, 128, RUG_D)
    c.ellipse(512, 900, 438, 118, RUG)
    c.ellipse(512, 900, 372, 92, (196, 84, 80))
    c.ellipse(512, 900, 300, 68, RUG)
    # window, left
    c.rrect(56, 56, 316, 356, 14, INK)
    c.rrect(68, 68, 304, 344, 10, (168, 216, 238))
    c.circle(248, 122, 34, (255, 224, 110))
    c.polygon([(68, 344), (68, 292), (130, 262), (210, 292),
               (250, 344)], (150, 205, 150))
    c.polygon([(170, 344), (230, 286), (304, 306), (304, 344)],
              (128, 190, 138))
    for dx, dy, r in ((-40, 0, 26), (0, -12, 32), (42, 0, 24)):
        c.circle(150 + dx, 140 + dy, r, WHITE)
    c.rect(180, 68, 192, 344, (255, 248, 232))
    c.rect(68, 200, 304, 212, (255, 248, 232))
    # curtains
    c.polygon([(56, 48), (118, 48), (100, 360), (62, 372)], (196, 84, 80))
    c.polygon([(316, 48), (258, 48), (276, 360), (312, 372)], (196, 84, 80))
    c.line(44, 48, 330, 48, 10, INK)
    # little framed bone picture, right of window
    c.rrect(356, 78, 486, 208, 8, INK)
    c.rrect(366, 88, 476, 198, 6, (255, 248, 232))
    c.line(396, 168, 446, 118, 17, (214, 178, 128))
    for bx, by in ((388, 158), (388, 178), (454, 108), (454, 128)):
        c.circle(bx, by, 15, (214, 178, 128))



def draw_sofa(c):
    # shadow, legs
    c.ellipse(512, 782, 430, 42, (120, 72, 44))
    for x in (150, 850):
        c.rect(x, 742, x + 26, 792, INK)
    # backrest
    c.rrect(118, 392, 906, 640, 56, INK)
    c.rrect(128, 402, 896, 632, 50, SOFA)
    # back cushions: left intact, right one is the crime scene
    c.rrect(168, 428, 470, 618, 36, SOFA_D)
    c.rrect(180, 440, 458, 606, 32, SOFA_L)
    c.rrect(554, 428, 856, 618, 36, SOFA_D)
    c.rrect(566, 440, 844, 606, 32, SOFA_L)
    # button tufts on intact cushion
    for bx in (248, 320, 392):
        for by in (492, 556):
            c.circle(bx, by, 8, SOFA_D)
    # torn hole in the right cushion, kept clear of the dog so it reads
    hole = [(716, 462), (776, 440), (812, 478), (862, 452), (876, 522),
            (832, 554), (856, 602), (782, 596), (742, 620), (716, 558),
            (682, 532), (700, 492)]
    c.polygon(hole, (24, 58, 64))
    # fabric flaps peeling back
    c.polygon([(716, 462), (776, 440), (742, 508)], SOFA)
    c.polygon([(862, 452), (876, 522), (812, 506)], SOFA)
    c.polygon([(856, 602), (782, 596), (818, 544)], SOFA_D)
    c.polygon([(716, 558), (742, 620), (772, 554)], SOFA)
    for a, b in (((716, 462), (742, 508)), ((862, 452), (812, 506)),
                 ((856, 602), (818, 544))):
        c.line(a[0], a[1], b[0], b[1], 5, INK)
    # cream fabric teeth lining the tear, so the dark hole reads as a
    # ripped cushion rather than more shadow behind the stuffing
    for tx, ty, dx, dy in ((716, 462, 26, 30), (812, 478, -8, 34),
                           (876, 522, -34, 4), (856, 602, -26, -28),
                           (742, 620, 10, -34), (682, 532, 34, -6),
                           (700, 492, 30, 18), (782, 596, -4, -34)):
        c.polygon([(tx, ty), (tx + dx, ty + dy),
                   (tx + dy * 0.7, ty - dx * 0.7)], CREAM)
    # stuffing bursting from the hole and erupting over the backrest;
    # kept smaller / offset so the jagged dark rim stays visible
    fluff_tuft(c, 768, 532, 1.02)
    fluff_tuft(c, 868, 458, 0.72)
    fluff_tuft(c, 718, 576, 0.68)
    fluff_tuft(c, 834, 588, 0.62)
    fluff_tuft(c, 788, 388, 0.92)
    fluff_tuft(c, 716, 418, 0.72)
    # a sprung spring boinging out of the hole, up past the backrest;
    # drawn AFTER the stuffing (it was buried under it) with a dark
    # under-stroke so it reads against both fluff and wall
    pts = []
    for i in range(29):
        t = i / 28
        pts.append((798 + 78 * t + 16 * math.sin(t * 24),
                    522 - 172 * t + 9 * math.cos(t * 24)))
    for width, col in ((11, INK), (6, (168, 176, 186))):
        for i in range(len(pts) - 1):
            c.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                   width, col)
    c.circle(pts[-1][0], pts[-1][1], 9, INK)
    c.circle(pts[-1][0], pts[-1][1], 5, (168, 176, 186))
    # explosion tick marks around the tear
    for a, b in (((884, 430), (908, 404)), ((900, 500), (932, 492)),
                 ((688, 420), (668, 392)), ((906, 576), (934, 592))):
        c.line(a[0], a[1], b[0], b[1], 8, INK)
    # seat base + front
    c.rrect(118, 600, 906, 762, 44, INK)
    c.rrect(128, 610, 896, 752, 40, SOFA)
    c.rrect(168, 612, 470, 690, 28, SOFA_L)
    c.rrect(554, 612, 856, 690, 28, SOFA_L)
    c.line(512, 618, 512, 742, 6, SOFA_D)
    # arms
    for x0, x1 in ((92, 216), (808, 932)):
        c.rrect(x0, 500, x1, 752, 52, INK)
        c.rrect(x0 + 10, 510, x1 - 10, 742, 46, SOFA)
        c.ellipse((x0 + x1) / 2, 528, 52, 30, SOFA_L)
    # fluff draped over the right arm, torn flap hanging over it
    c.polygon([(824, 500), (884, 486), (862, 586), (828, 560)], SOFA_D)
    c.line(824, 500, 862, 586, 5, INK)
    fluff_tuft(c, 872, 512, 0.95)
    fluff_tuft(c, 820, 566, 0.7)
    # second tear in the right seat cushion, stuffing spilling out
    c.polygon([(706, 636), (772, 622), (806, 656), (768, 688),
               (712, 682), (692, 656)], (24, 58, 64))
    fluff_tuft(c, 750, 652, 0.95)
    fluff_tuft(c, 806, 676, 0.65)



def draw_dog(c):
    # big feathery tail curling out on the left, wagging innocently
    c.curve(396, 806, 250, 838, 232, 680, 76, INK)
    c.curve(396, 806, 250, 838, 232, 680, 60, GOLD)
    c.curve(306, 800, 244, 766, 236, 686, 38, GOLD_L)
    c.curve(352, 820, 282, 812, 252, 740, 22, GOLD_D)
    # haunches
    c.outlined_ellipse(382, 764, 104, 112, GOLD)
    c.outlined_ellipse(642, 764, 104, 112, GOLD)
    c.ellipse(356, 800, 66, 62, GOLD_L)
    c.ellipse(668, 800, 66, 62, GOLD_L)
    # body, chest out with pride
    c.outlined_ellipse(512, 636, 168, 198, GOLD)
    c.ellipse(392, 660, 52, 140, GOLD_D)           # side shading
    c.ellipse(632, 660, 52, 140, GOLD_D)
    c.ellipse(512, 668, 100, 158, MUZZLE)          # cream chest
    c.ellipse(512, 700, 74, 118, (255, 238, 200))
    # chest fur zigzags
    for i, y in enumerate(range(586, 770, 36)):
        c.polygon([(462, y), (512, y + 30), (562, y), (512, y + 12)],
                  (255, 238, 200) if i % 2 else MUZZLE)
    # left front leg planted firmly beside the chest
    c.line(406, 684, 396, 846, 90, INK)
    c.line(406, 684, 396, 846, 74, GOLD)
    c.line(376, 720, 368, 830, 10, GOLD_D)
    c.outlined_ellipse(394, 860, 64, 38, GOLD_L)
    for tx in (362, 394, 426):
        c.line(tx, 842, tx, 876, 5, GOLD_D)
    # right front leg raised in a shrug: "who, me?"
    c.line(592, 648, 694, 562, 78, INK)
    c.line(592, 648, 694, 562, 62, GOLD)
    c.outlined_ellipse(716, 546, 54, 48, GOLD_L)   # raised paw pad-up
    c.ellipse(716, 556, 28, 22, PINK)
    for tx, ty in ((682, 518), (714, 506), (746, 518)):
        c.ellipse(tx, ty, 13, 16, PINK)
    # floppy ears (behind head)
    for sign in (-1, 1):
        cx = 512 + sign * 138
        ear = [(cx - sign * 24, 258), (cx + sign * 34, 272),
               (cx + sign * 62, 316), (cx + sign * 70, 392),
               (cx + sign * 60, 462), (cx + sign * 30, 510),
               (cx - sign * 16, 508), (cx - sign * 44, 452),
               (cx - sign * 52, 372), (cx - sign * 46, 300)]
        c.polygon([(x + sign * 6, y + 4) for x, y in ear], INK)
        c.polygon(ear, GOLD_D)
        inner = [(cx + sign * 8, 320), (cx + sign * 44, 356),
                 (cx + sign * 42, 452), (cx + sign * 6, 478),
                 (cx - sign * 18, 400)]
        c.polygon(inner, (176, 104, 40))
    # head, chin up
    c.outlined_ellipse(512, 372, 156, 142, GOLD)
    c.ellipse(512, 316, 120, 84, GOLD_L)           # forehead light
    # cheek fluff
    for sign in (-1, 1):
        c.polygon([(512 + sign * 128, 420), (512 + sign * 168, 486),
                   (512 + sign * 96, 500)], GOLD)
    # muzzle
    c.outlined_ellipse(512, 452, 92, 64, MUZZLE)
    # nose
    c.outlined_ellipse(512, 424, 36, 26, BLACK, ow=3)
    c.ellipse(498, 414, 13, 8, (120, 112, 108))
    # smug closed mouth: a self-satisfied little curve, off to one side
    c.curve(512, 450, 512, 478, 478, 484, 7, INK)
    c.curve(512, 450, 530, 486, 574, 470, 7, INK)
    c.curve(574, 470, 584, 464, 588, 452, 6, INK)  # smirk hook
    # rosy cheeks
    c.ellipse(408, 452, 26, 16, (246, 178, 140))
    c.ellipse(616, 452, 26, 16, (246, 178, 140))
    # eyes looking up and away to the left: never seen that sofa before
    for ex in (448, 576):
        c.outlined_ellipse(ex, 356, 34, 38, WHITE, ow=4)
        c.circle(ex - 13, 340, 16, BLACK)          # pupil up-left
        c.circle(ex - 19, 333, 6, WHITE)
        c.circle(ex - 6, 348, 3, WHITE)
    # raised innocent brows, deliberately uneven: one arched high in
    # theatrical innocence, the other flatter and smugger
    c.curve(406, 302, 446, 268, 492, 296, 12, GOLD_D)
    c.curve(534, 306, 576, 290, 618, 306, 11, GOLD_D)
    # one guilty sweat drop flying off clear of the left ear
    c.polygon([(282, 302), (264, 338), (300, 338)], INK)
    c.polygon([(282, 311), (270, 336), (294, 336)], (140, 205, 240))
    c.circle(282, 338, 18, INK)
    c.circle(282, 338, 14, (140, 205, 240))
    c.circle(276, 332, 5, WHITE)
    # evidence: fluff stuck on head, ear and nose
    fluff_tuft(c, 468, 238, 0.72)
    fluff_tuft(c, 612, 300, 0.5)
    fluff_tuft(c, 548, 418, 0.38)



def draw_fluff_everywhere(c):
    # floating tufts still settling after the "explosion"
    for x, y, s in ((330, 300, 0.55), (700, 330, 0.6), (838, 392, 0.5),
                    (214, 452, 0.5), (906, 640, 0.65), (120, 650, 0.6),
                    (612, 196, 0.45), (386, 168, 0.42)):
        fluff_tuft(c, x, y, s)
    # big pile the dog is sitting in, burying the sofa front
    for x, y, s in ((196, 872, 1.5), (330, 916, 1.7), (512, 940, 1.9),
                    (694, 916, 1.7), (828, 872, 1.5), (262, 812, 1.2),
                    (762, 812, 1.2), (420, 866, 1.35), (604, 866, 1.35),
                    (512, 888, 1.45)):
        fluff_tuft(c, x, y, s)
    # a scrap of teal sofa fabric still airborne
    c.polygon([(852, 262), (912, 238), (930, 282), (878, 306),
               (848, 290)], INK)
    c.polygon([(856, 264), (908, 244), (922, 278), (880, 298),
               (854, 286)], SOFA)
    # paws planted proudly ON TOP of the pile (the pile otherwise
    # swallows both feet and the front leg ends in a pawless capsule):
    # planted front paw left, hind paw peeking out right
    # rounder, higher paws overlapping the legs so they connect, with
    # short toe creases at the front edge only (long straight lines on
    # a flat pale oval read as a loaf of bread)
    c.outlined_ellipse(390, 838, 57, 44, GOLD)
    c.ellipse(390, 824, 40, 26, GOLD_L)
    for tx in (362, 390, 418):
        c.curve(tx, 852, tx, 866, tx, 876, 6, GOLD_D)
    fluff_tuft(c, 444, 830, 0.34)      # stuffing stuck between toes
    c.outlined_ellipse(652, 850, 54, 40, GOLD)
    c.ellipse(652, 837, 37, 23, GOLD_L)
    for tx in (626, 652, 678):
        c.curve(tx, 864, tx, 876, tx, 884, 6, GOLD_D)
    fluff_tuft(c, 600, 844, 0.3)
    # stray bits on the rug
    for x, y, s in ((150, 962, 0.7), (880, 962, 0.7), (512, 986, 0.8)):
        fluff_tuft(c, x, y, s)


def draw_speech(c):
    # tail first so the bubble overlaps its base
    c.polygon([(700, 168), (758, 176), (636, 268)], INK)
    c.polygon([(706, 160), (752, 168), (644, 256)], WHITE)
    c.rrect(596, 52, 976, 186, 52, INK)
    c.rrect(606, 62, 966, 176, 46, WHITE)
    draw_text(c, "WASN'T", 786, 90, scale=0.88)
    draw_text(c, "ME.", 786, 146, scale=0.88)


def render():
    c = Canvas()
    draw_room(c)
    draw_sofa(c)
    draw_dog(c)
    draw_fluff_everywhere(c)
    draw_speech(c)
    return c


def downsample(c):
    """2x2 box filter: 2048x2048 -> 1024x1024 RGB bytes."""
    src = c.px
    out = bytearray(1024 * 1024 * 3)
    row = W * 3
    for y in range(1024):
        base = (2 * y) * row
        o = y * 1024 * 3
        for x in range(1024):
            i = base + 6 * x
            j = i + row
            out[o] = (src[i] + src[i + 3] + src[j] + src[j + 3]) >> 2
            out[o + 1] = (src[i + 1] + src[i + 4] + src[j + 1]
                          + src[j + 4]) >> 2
            out[o + 2] = (src[i + 2] + src[i + 5] + src[j + 2]
                          + src[j + 5]) >> 2
            o += 3
    return bytes(out)


def png_bytes(rgb):
    raw = bytearray()
    stride = 1024 * 3
    for y in range(1024):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + chunk(b"IEND", b""))


def main():
    data = png_bytes(downsample(render()))
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        with open(path, "wb") as f:
            f.write(data)
    except OSError:
        path = os.path.join(os.getcwd(), "entry.png")
        with open(path, "wb") as f:
            f.write(data)
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
