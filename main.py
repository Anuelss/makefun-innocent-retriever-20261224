"""Render an original illustration of an innocent golden retriever.

Pure Python standard library only. The scene is drawn with scanline
shapes at double resolution, averaged down to 1024 by 1024, and encoded
as a PNG with zlib and struct. No image assets and no text are used.
"""

import math
import os
import random
import struct
import zlib

SIZE = 1024
SS = 2
W = SIZE * SS


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self):
        self.buf = bytearray(W * W * 3)

    def span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= W:
            return
        x0 = max(0, int(round(x0)))
        x1 = min(W - 1, int(round(x1)))
        if x1 < x0:
            return
        base = (y * W + x0) * 3
        count = x1 - x0 + 1
        if alpha >= 255:
            self.buf[base:base + count * 3] = bytes(color) * count
            return
        inv = 255 - alpha
        r, g, b = color
        buf = self.buf
        for i in range(base, base + count * 3, 3):
            buf[i] = (r * alpha + buf[i] * inv) // 255
            buf[i + 1] = (g * alpha + buf[i + 1] * inv) // 255
            buf[i + 2] = (b * alpha + buf[i + 2] * inv) // 255

    def rect(self, x, y, w, h, color, alpha=255):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x * SS, (x + w) * SS - 1, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        y0 = int((cy - ry) * SS)
        y1 = int((cy + ry) * SS)
        for yy in range(y0, y1 + 1):
            t = ((yy / SS) - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(max(0.0, 1.0 - t * t))
            self.span(yy, (cx - dx) * SS, (cx + dx) * SS, color, alpha)

    def ring(self, cx, cy, rx, ry, width, color, alpha=255):
        y0 = int((cy - ry) * SS)
        y1 = int((cy + ry) * SS)
        irx = max(1.0, rx - width)
        iry = max(1.0, ry - width)
        for yy in range(y0, y1 + 1):
            t = ((yy / SS) - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(max(0.0, 1.0 - t * t))
            ti = ((yy / SS) - cy) / iry
            if abs(ti) < 1:
                idx = irx * math.sqrt(max(0.0, 1.0 - ti * ti))
                self.span(yy, (cx - dx) * SS, (cx - idx) * SS, color, alpha)
                self.span(yy, (cx + idx) * SS, (cx + dx) * SS, color, alpha)
            else:
                self.span(yy, (cx - dx) * SS, (cx + dx) * SS, color, alpha)

    def polygon(self, points, color, alpha=255):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for yy in range(max(0, int(min(ys))), min(W - 1, int(max(ys))) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(yy, nodes[i], nodes[i + 1], color, alpha)

    def rounded(self, x, y, w, h, r, color, alpha=255):
        for yy in range(int(y * SS), int((y + h) * SS)):
            py = yy / SS
            inset = 0.0
            if py < y + r:
                d = y + r - py
                inset = r - math.sqrt(max(0.0, r * r - d * d))
            elif py > y + h - r:
                d = py - (y + h - r)
                inset = r - math.sqrt(max(0.0, r * r - d * d))
            self.span(yy, (x + inset) * SS, (x + w - inset) * SS, color, alpha)

    def line(self, x1, y1, x2, y2, width, color, alpha=255):
        dx, dy = x2 - x1, y2 - y1
        length = max(1.0, math.hypot(dx, dy))
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                      (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color, alpha)
        self.ellipse(x1, y1, width / 2, width / 2, color, alpha)
        self.ellipse(x2, y2, width / 2, width / 2, color, alpha)

    def curve(self, points, width, color, alpha=255):
        for a, b in zip(points, points[1:]):
            self.line(a[0], a[1], b[0], b[1], width, color, alpha)


def bezier(p0, p1, p2, p3, steps=28):
    out = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        out.append((
            u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1],
        ))
    return out


def arc(cx, cy, rx, ry, start, end, steps=28):
    return [(cx + rx * math.cos(start + (end - start) * i / steps),
             cy + ry * math.sin(start + (end - start) * i / steps))
            for i in range(steps + 1)]


# Palette
INK = (74, 47, 35)
WALL_TOP = (250, 233, 205)
WALL_LOW = (243, 205, 168)
FLOOR = (176, 116, 78)
FLOOR_DARK = (145, 89, 58)
TEAL = (43, 122, 124)
TEAL_DARK = (29, 91, 96)
TEAL_LIGHT = (76, 154, 151)
RUST = (196, 96, 64)
CREAM = (255, 246, 226)
FLUFF = (255, 252, 244)
FLUFF_SHADE = (226, 216, 199)
GOLD = (222, 158, 76)
GOLD_LIGHT = (242, 190, 104)
GOLD_PALE = (250, 219, 160)
GOLD_DARK = (184, 113, 48)
EAR = (196, 124, 52)


def puff(c, cx, cy, r, rng, shade=True):
    """One cloud of cushion stuffing made from overlapping circles."""
    blobs = [(0, 0, 0.72), (-0.55, 0.18, 0.52), (0.55, 0.16, 0.55),
              (-0.28, -0.34, 0.5), (0.3, -0.36, 0.52), (0, 0.34, 0.55)]
    if shade:
        for dx, dy, s in blobs:
            c.ellipse(cx + dx * r, cy + dy * r + r * 0.16, r * s, r * s * 0.82, FLUFF_SHADE)
    for dx, dy, s in blobs:
        c.ellipse(cx + dx * r, cy + dy * r, r * s, r * s * 0.82, FLUFF)
    for _ in range(3):
        x = cx + rng.uniform(-0.45, 0.45) * r
        y = cy + rng.uniform(-0.25, 0.3) * r
        c.curve(arc(x, y, r * 0.22, r * 0.13, 0.2, 2.7, 10), max(2.0, r * 0.045), FLUFF_SHADE)


def fluff_pile(c, cx, cy, width, rng, rows=3):
    for row in range(rows):
        n = max(2, int(width / 62) - row)
        for i in range(n):
            x = cx - width / 2 + width * (i + 0.5) / n + rng.uniform(-14, 14)
            y = cy - row * 34 + rng.uniform(-7, 7)
            puff(c, x, y, rng.uniform(38, 58), rng)


def draw_room(c, rng):
    for y in range(SIZE):
        t = y / SIZE
        color = mix(WALL_TOP, WALL_LOW, min(1.0, t * 1.25)) if y < 780 else mix(FLOOR, FLOOR_DARK, (y - 780) / 244)
        c.rect(0, y, SIZE, 1, color)
    # Floor boards and baseboard.
    for x in range(-80, 1120, 150):
        c.line(x, 1024, x + 190, 782, 4, FLOOR_DARK, 120)
    c.rect(0, 782, SIZE, 5, FLOOR_DARK, 110)
    c.rect(0, 748, SIZE, 34, (255, 240, 214))
    c.rect(0, 748, SIZE, 5, (219, 183, 145))
    # Window with daylight on the left.
    c.rounded(62, 74, 218, 292, 18, (255, 250, 235))
    c.rounded(80, 92, 182, 256, 12, (174, 219, 226))
    c.ellipse(205, 155, 38, 38, (255, 222, 120))
    c.ellipse(140, 258, 44, 24, (238, 250, 250))
    c.ellipse(206, 288, 46, 26, (225, 243, 244))
    c.rect(164, 92, 12, 256, (255, 250, 235))
    c.rect(80, 210, 182, 12, (255, 250, 235))
    c.polygon([(280, 130), (620, 330), (470, 560), (150, 370)], (255, 238, 180), 42)
    # Crooked picture frame, knocked askew by the incident.
    frame = [(742, 92), (942, 130), (918, 292), (718, 254)]
    c.polygon(frame, (132, 82, 52))
    inner = [(762, 116), (918, 146), (900, 268), (744, 238)]
    c.polygon(inner, (247, 226, 190))
    c.ellipse(876, 158, 20, 20, (244, 190, 74))
    c.polygon([(748, 238), (812, 178), (856, 214), (884, 192), (900, 268)], TEAL_LIGHT)
    c.polygon([(748, 238), (792, 200), (832, 232), (900, 268)], TEAL)
    # Rug.
    c.ellipse(512, 918, 470, 112, (169, 74, 58))
    c.ellipse(512, 918, 430, 96, (205, 112, 78))
    c.ring(512, 918, 382, 80, 7, (240, 198, 145), 170)
    c.ring(512, 918, 310, 62, 5, (240, 198, 145), 130)
    for x in range(170, 880, 72):
        c.polygon([(x, 918), (x + 16, 900), (x + 32, 918), (x + 16, 936)], (240, 198, 145), 110)


def draw_sofa(c, rng):
    c.ellipse(512, 838, 438, 54, (90, 45, 30), 70)
    # Back and back cushions.
    c.rounded(118, 342, 788, 330, 58, TEAL_DARK)
    c.rounded(142, 362, 372, 268, 46, TEAL)
    c.rounded(524, 362, 358, 268, 46, TEAL)
    c.rounded(164, 382, 328, 92, 38, TEAL_LIGHT, 120)
    c.rounded(546, 382, 314, 92, 38, TEAL_LIGHT, 100)
    # Stitching.
    for x in range(180, 500, 34):
        c.line(x, 606, x + 16, 606, 4, TEAL_DARK, 130)
    for x in range(560, 860, 34):
        c.line(x, 606, x + 16, 606, 4, TEAL_DARK, 130)
    # Seat base and front.
    c.rounded(150, 622, 724, 118, 34, TEAL)
    c.rounded(150, 700, 724, 104, 30, TEAL_DARK)
    c.line(512, 632, 512, 724, 6, TEAL_DARK, 150)
    # Arms.
    for x in (82, 812):
        c.rounded(x, 478, 130, 330, 52, TEAL_DARK)
        c.rounded(x + 14, 492, 102, 120, 44, TEAL)
        c.ellipse(x + 65, 520, 48, 34, TEAL_LIGHT)
    for x in (168, 820):
        c.polygon([(x, 804), (x + 34, 804), (x + 26, 852), (x + 6, 852)], (96, 58, 38))
    # The exploded right cushion: dark tear, fabric flaps, bursting fill.
    c.ellipse(742, 535, 112, 82, (24, 55, 58))
    c.ellipse(742, 535, 88, 62, (35, 35, 34))
    flaps = [[(660, 480), (716, 528), (646, 552)],
             [(824, 468), (782, 534), (852, 548)],
             [(700, 612), (748, 552), (800, 616)],
             [(650, 560), (706, 548), (676, 620)]]
    for flap in flaps:
        c.polygon(flap, TEAL_LIGHT)
        c.curve(flap + [flap[0]], 5, TEAL_DARK)
    puff(c, 750, 566, 62, rng)
    puff(c, 676, 580, 44, rng)
    puff(c, 818, 584, 46, rng)
    puff(c, 756, 452, 42, rng)
    # A smaller tear on the left cushion for balance.
    c.ellipse(272, 548, 58, 38, (35, 35, 34))
    c.polygon([(226, 520), (272, 548), (232, 578)], TEAL_LIGHT)
    c.polygon([(320, 522), (282, 550), (326, 580)], TEAL_LIGHT)
    puff(c, 282, 564, 52, rng)
    puff(c, 338, 590, 42, rng)
    # Fluff settled along the seat, kept low so both tears stay visible.
    fluff_pile(c, 252, 692, 210, rng, rows=1)
    fluff_pile(c, 776, 696, 210, rng, rows=1)


def draw_dog(c, rng):
    # Tail sweeping out to the right, mid wag.
    tail = bezier((650, 800), (790, 820), (872, 760), (884, 656))
    c.curve(tail, 58, GOLD_DARK)
    c.curve(tail, 44, GOLD)
    c.curve(bezier((838, 742), (878, 716), (888, 686), (884, 656)), 40, GOLD_PALE)
    # Haunches and hind paws.
    c.ellipse(356, 806, 112, 104, GOLD)
    c.ellipse(668, 806, 112, 104, GOLD)
    c.ellipse(356, 806, 88, 82, GOLD_LIGHT)
    c.ellipse(668, 806, 88, 82, GOLD_LIGHT)
    for cx in (318, 706):
        c.ellipse(cx, 918, 78, 38, GOLD_PALE)
        c.ring(cx, 918, 78, 38, 5, GOLD_DARK, 120)
        for dx in (-28, 0, 28):
            c.line(cx + dx, 896, cx + dx, 922, 5, GOLD_DARK, 150)
    # Upright proud body.
    body = (bezier((392, 540), (350, 700), (372, 850), (430, 918)) +
            bezier((430, 918), (500, 946), (560, 946), (606, 918))[1:] +
            bezier((606, 918), (662, 850), (676, 690), (632, 540))[1:] +
            bezier((632, 540), (560, 500), (462, 500), (392, 540))[1:])
    c.polygon(body, GOLD)
    c.ellipse(512, 716, 128, 205, GOLD_LIGHT)
    # Cream chest with a zigzag feathered edge.
    chest = [(512, 556), (448, 596), (470, 632), (440, 682), (474, 706),
             (452, 764), (486, 786), (478, 844), (512, 866), (546, 844),
             (538, 786), (572, 764), (550, 706), (584, 682), (554, 632),
             (576, 596)]
    c.polygon(chest, CREAM)
    c.ellipse(512, 688, 84, 124, CREAM)
    c.ellipse(512, 806, 58, 52, CREAM)
    # Fur strokes on the body sides.
    for i in range(16):
        side = -1 if i % 2 == 0 else 1
        x = 512 + side * rng.uniform(118, 152)
        y = rng.uniform(610, 850)
        c.curve(bezier((x, y), (x + side * 8, y + 22), (x + side * 4, y + 42), (x - side * 4, y + 58), 10),
                5, GOLD_DARK, 110)
    # Straight front legs, planted like nothing happened.
    for x in (420, 548):
        c.rounded(x, 700, 58, 206, 26, GOLD_LIGHT)
        c.line(x + 8, 726, x + 8, 884, 5, GOLD_DARK, 90)
        c.ellipse(x + 29, 918, 52, 34, GOLD_PALE)
        c.ring(x + 29, 918, 52, 34, 5, GOLD_DARK, 120)
        for dx in (-18, 8):
            c.line(x + 29 + dx, 898, x + 29 + dx, 926, 5, GOLD_DARK, 150)
    # Ears behind the head.
    left_ear = (bezier((402, 292), (300, 316), (282, 478), (336, 580)) +
                bezier((336, 580), (388, 608), (430, 548), (434, 452))[1:] +
                bezier((434, 452), (436, 366), (428, 316), (402, 292))[1:])
    right_ear = [(1024 - x, y) for x, y in reversed(left_ear)]
    c.polygon(left_ear, EAR)
    c.polygon(right_ear, EAR)
    for side in (-1, 1):
        for i in range(5):
            x = 512 + side * (138 + i * 9)
            c.curve(bezier((x, 360 + i * 8), (x + side * 16, 440), (x + side * 10, 510), (x - side * 8, 552), 12),
                    6, GOLD_DARK, 120)
    # Head held high.
    c.ellipse(512, 392, 176, 158, GOLD_LIGHT)
    c.ellipse(512, 350, 150, 118, (246, 202, 124))
    c.ellipse(404, 452, 62, 58, GOLD_LIGHT)
    c.ellipse(620, 452, 62, 58, GOLD_LIGHT)
    # Forehead tuft.
    for dx, dy, r in ((-34, -6, 30), (0, -20, 36), (36, -6, 30)):
        c.ellipse(512 + dx, 248 + dy, r, r * 0.72, GOLD_PALE)
    # Muzzle, nose and a smug little smile.
    c.ellipse(512, 466, 104, 74, CREAM)
    c.ellipse(512, 440, 58, 40, (66, 42, 38))
    c.ellipse(492, 426, 20, 11, (150, 116, 104))
    c.line(512, 478, 512, 498, 6, INK)
    c.curve(bezier((512, 498), (486, 522), (452, 520), (438, 500)), 7, INK)
    c.curve(bezier((512, 498), (544, 526), (586, 522), (596, 494)), 7, INK)
    # A tiny tongue tip peeking out at one corner of the smile.
    c.ellipse(584, 514, 17, 11, (240, 140, 140))
    # Side glance eyes with raised innocent brows. The pupils sit well
    # toward the torn cushion, the classic guilty dog tell.
    for cx in (440, 584):
        c.ellipse(cx, 382, 31, 35, (255, 252, 246))
        c.ellipse(cx + 13, 388, 19, 25, (58, 36, 28))
        c.ellipse(cx + 7, 376, 7, 9, (255, 255, 255))
        c.curve(arc(cx, 382, 33, 37, math.pi * 1.08, math.pi * 1.92, 16), 7, INK)
        c.curve(bezier((cx - 38, 322), (cx - 12, 302), (cx + 24, 302), (cx + 42, 320)), 9, GOLD_DARK)
    # Rosy cheeks.
    c.ellipse(398, 474, 34, 20, (244, 160, 132), 110)
    c.ellipse(626, 474, 34, 20, (244, 160, 132), 110)
    # Collar and tag, worn with pride.
    c.curve(arc(512, 512, 118, 62, math.pi * 0.12, math.pi * 0.88, 30), 26, TEAL_DARK)
    c.curve(arc(512, 512, 118, 62, math.pi * 0.12, math.pi * 0.88, 30), 16, TEAL)
    c.ellipse(512, 584, 24, 24, (244, 190, 74))
    c.ring(512, 584, 24, 24, 5, (190, 132, 36))
    c.ellipse(512, 584, 8, 8, (190, 132, 36))
    # Evidence worn on the head and ear.
    puff(c, 588, 244, 52, rng)
    puff(c, 356, 500, 34, rng)
    puff(c, 452, 902, 30, rng)


def draw_chaos(c, rng):
    # Torn cushion shell abandoned on the floor.
    shell = [(96, 884), (214, 842), (286, 884), (250, 946), (128, 950)]
    c.polygon(shell, TEAL_DARK)
    c.polygon([(122, 886), (212, 856), (258, 888), (232, 928), (146, 930)], (35, 35, 34))
    puff(c, 196, 884, 52, rng)
    c.polygon([(250, 884), (330, 918), (262, 946)], TEAL_LIGHT)
    # Fabric scrap near the right paw.
    c.polygon([(742, 936), (826, 904), (872, 946), (786, 972)], TEAL)
    c.curve([(742, 936), (826, 904), (872, 946)], 5, TEAL_DARK)
    puff(c, 806, 934, 38, rng)
    # Foreground piles framing the suspect.
    fluff_pile(c, 138, 990, 280, rng, rows=2)
    fluff_pile(c, 900, 990, 280, rng, rows=2)
    puff(c, 512, 1012, 56, rng)
    puff(c, 392, 1020, 44, rng)
    puff(c, 640, 1020, 44, rng)
    # Floating fluff still settling through the air.
    spots = [(150, 430, 30), (238, 300, 24), (330, 190, 20), (700, 210, 26),
             (812, 356, 34), (900, 520, 30), (120, 620, 34), (918, 700, 26),
             (646, 128, 20), (420, 128, 18), (276, 724, 26), (760, 764, 24)]
    for x, y, r in spots:
        puff(c, x, y, r, rng)
    for _ in range(46):
        x = rng.uniform(40, 984)
        y = rng.uniform(90, 900)
        if 350 < x < 680 and 220 < y < 950:
            continue
        r = rng.uniform(5, 13)
        c.ellipse(x, y, r, r * 0.75, FLUFF, 220)


def render():
    rng = random.Random(20261224)
    c = Canvas()
    draw_room(c, rng)
    draw_sofa(c, rng)
    draw_dog(c, rng)
    draw_chaos(c, rng)
    # Average each double resolution block and add a gentle vignette.
    out = bytearray(SIZE * SIZE * 3)
    src = c.buf
    for y in range(SIZE):
        dy = (y - 512) / 512
        for x in range(SIZE):
            dx = (x - 512) / 512
            shade = 1.0 - 0.10 * max(0.0, dx * dx + dy * dy - 0.55)
            base = ((y * 2) * W + x * 2) * 3
            dst = (y * SIZE + x) * 3
            for ch in range(3):
                total = (src[base + ch] + src[base + 3 + ch] +
                         src[base + W * 3 + ch] + src[base + W * 3 + 3 + ch])
                out[dst + ch] = min(255, round(total / 4 * shade))
    return bytes(out)


def write_png(path, pixels):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw.extend(pixels[y * stride:(y + 1) * stride])

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(png)


def main():
    output = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    write_png(output, render())
    print("Wrote " + output)


if __name__ == "__main__":
    main()
