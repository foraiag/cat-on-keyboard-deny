#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

A deterministic pure-stdlib cartoon renderer: shapes are drawn into a
2048x2048 buffer, box-downscaled, and written as a 1024x1024 PNG to
/output/entry.png (or output/entry.png beside this file locally).
"""

import math
import os
import struct
import zlib

SCALE = 2
SIZE = 1024
W = H = SIZE * SCALE
pixels = bytearray(W * H * 3)


def paint_row(y, x0, x1, colour):
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    start = (y * W + x0) * 3
    pixels[start:start + (x1 - x0 + 1) * 3] = bytes(colour) * (x1 - x0 + 1)


def rect(x, y, w, h, colour):
    for yy in range(int(y * SCALE), int((y + h) * SCALE)):
        paint_row(yy, int(x * SCALE), int((x + w) * SCALE) - 1, colour)


def ellipse(cx, cy, rx, ry, colour, rot=0.0):
    cx, cy, rx, ry = cx * SCALE, cy * SCALE, rx * SCALE, ry * SCALE
    co, si = math.cos(rot), math.sin(rot)
    ex = math.sqrt((rx * co) ** 2 + (ry * si) ** 2)
    ey = math.sqrt((rx * si) ** 2 + (ry * co) ** 2)
    for yy in range(int(cy - ey), int(cy + ey) + 1):
        dy = yy - cy
        a = (co / rx) ** 2 + (si / ry) ** 2
        b = 2 * dy * co * si * (1 / rx ** 2 - 1 / ry ** 2)
        c = (dy * si / rx) ** 2 + (dy * co / ry) ** 2 - 1
        disc = b * b - 4 * a * c
        if disc < 0:
            continue
        root = math.sqrt(disc)
        paint_row(yy, int(cx + (-b - root) / (2 * a)),
                  int(cx + (-b + root) / (2 * a)), colour)


def circle(cx, cy, r, colour):
    ellipse(cx, cy, r, r, colour)


def rounded_rect(x, y, w, h, r, colour):
    rect(x + r, y, w - 2 * r, h, colour)
    rect(x, y + r, w, h - 2 * r, colour)
    for cx, cy in [(x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)]:
        circle(cx, cy, r, colour)


def polygon(points, colour):
    ys = [p[1] for p in points]
    for yy in range(int(min(ys) * SCALE), int(max(ys) * SCALE) + 1):
        y = yy / SCALE
        crossings = []
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                crossings.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        crossings.sort()
        for i in range(0, len(crossings) - 1, 2):
            paint_row(yy, int(crossings[i] * SCALE),
                      int(crossings[i + 1] * SCALE), colour)


def thick_line(x1, y1, x2, y2, width, colour):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, colour)


def arc(cx, cy, r, a0, a1, width, colour):
    steps = max(8, int(abs(a1 - a0) * r / 4))
    for i in range(steps + 1):
        angle = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(angle), cy + r * math.sin(angle),
               width / 2, colour)


def ring(cx, cy, rx, ry, width, colour, rot=0.0):
    for i in range(141):
        angle = 2 * math.pi * i / 140
        x, y = rx * math.cos(angle), ry * math.sin(angle)
        circle(cx + x * math.cos(rot) - y * math.sin(rot),
               cy + x * math.sin(rot) + y * math.cos(rot), width / 2, colour)


GLYPHS = {
    'A': "01110 10001 10001 11111 10001 10001 10001",
    'B': "11110 10001 10001 11110 10001 10001 11110",
    'C': "01110 10001 10000 10000 10000 10001 01110",
    'D': "11100 10010 10001 10001 10001 10010 11100",
    'E': "11111 10000 10000 11110 10000 10000 11111",
    'F': "11111 10000 10000 11110 10000 10000 10000",
    'G': "01110 10001 10000 10111 10001 10001 01111",
    'H': "10001 10001 10001 11111 10001 10001 10001",
    'I': "01110 00100 00100 00100 00100 00100 01110",
    'J': "00111 00010 00010 00010 00010 10010 01100",
    'K': "10001 10010 10100 11000 10100 10010 10001",
    'L': "10000 10000 10000 10000 10000 10000 11111",
    'M': "10001 11011 10101 10101 10001 10001 10001",
    'N': "10001 11001 10101 10011 10001 10001 10001",
    'O': "01110 10001 10001 10001 10001 10001 01110",
    'P': "11110 10001 10001 11110 10000 10000 10000",
    'Q': "01110 10001 10001 10001 10101 10010 01101",
    'R': "11110 10001 10001 11110 10100 10010 10001",
    'S': "01111 10000 10000 01110 00001 00001 11110",
    'T': "11111 00100 00100 00100 00100 00100 00100",
    'U': "10001 10001 10001 10001 10001 10001 01110",
    'V': "10001 10001 10001 10001 10001 01010 00100",
    'W': "10001 10001 10001 10101 10101 10101 01010",
    'X': "10001 01010 00100 00100 00100 01010 10001",
    'Y': "10001 10001 01010 00100 00100 00100 00100",
    'Z': "11111 00001 00010 00100 01000 10000 11111",
    ';': "00000 00100 00100 00000 00100 00100 01000",
    ',': "00000 00000 00000 00000 00100 00100 01000",
    '.': "00000 00000 00000 00000 00000 00100 00100",
    ' ': "00000 00000 00000 00000 00000 00000 00000",
    '!': "00100 00100 00100 00100 00100 00000 00100",
}


def draw_text(x, y, message, scale, colour):
    cursor = x
    for char in message.upper():
        rows = GLYPHS.get(char, GLYPHS[' ']).split()
        for r, row in enumerate(rows):
            for col, bit in enumerate(row):
                if bit == '1':
                    rect(cursor + col * scale, y + r * scale, scale, scale, colour)
        cursor += 6 * scale
    return cursor


def write_png():
    out = bytearray(SIZE * SIZE * 3)
    for y in range(SIZE):
        for x in range(SIZE):
            i = (y * SIZE + x) * 3
            for k in range(3):
                out[i + k] = (
                    pixels[((2 * y) * W + 2 * x) * 3 + k]
                    + pixels[((2 * y) * W + 2 * x + 1) * 3 + k]
                    + pixels[((2 * y + 1) * W + 2 * x) * 3 + k]
                    + pixels[((2 * y + 1) * W + 2 * x + 1) * 3 + k]
                ) // 4
    raw = b''.join(b'\x00' + bytes(out[y * SIZE * 3:(y + 1) * SIZE * 3])
                   for y in range(SIZE))

    def chunk(tag, data):
        body = tag + data
        return (struct.pack('>I', len(data)) + body
                + struct.pack('>I', zlib.crc32(body) & 0xffffffff))

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 6))
           + chunk(b'IEND', b''))
    if os.path.isdir('/output'):
        dest = '/output/entry.png'
    else:
        dest = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            'output', 'entry.png')
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, 'wb') as handle:
        handle.write(png)
    print('wrote', dest, len(png), 'bytes')


INK = (43, 32, 48)
TEAL = (18, 74, 92)
TEAL_DARK = (12, 52, 68)
GLOW = (190, 240, 235)
SCREEN = (235, 252, 246)
ORANGE = (244, 140, 52)
ORANGE_DARK = (214, 102, 30)
CREAM = (255, 238, 214)
PINK = (248, 150, 160)
RED = (220, 60, 60)
KEY = (238, 234, 222)
KEY_DARK = (196, 190, 172)
DESK = (120, 76, 48)
GOLD = (250, 200, 70)
WHITE = (255, 255, 255)

# Night room washed in monitor glow.
rect(0, 0, SIZE, SIZE, TEAL_DARK)
for i in range(16):
    rect(0, i * 64, SIZE, 32, TEAL if i % 2 == 0 else TEAL_DARK)
ellipse(300, 270, 360, 300, (30, 110, 125))
rect(0, 800, SIZE, 224, DESK)
rect(0, 800, SIZE, 18, (150, 98, 60))

# Monitor showing the gibberish email that already went out.
rounded_rect(36, 54, 540, 420, 26, INK)
rounded_rect(58, 76, 496, 376, 14, SCREEN)
rect(58, 76, 496, 54, (170, 225, 220))
circle(92, 103, 13, RED)
circle(132, 103, 13, GOLD)
circle(172, 103, 13, (90, 200, 130))
draw_text(84, 152, "DEAR BOSS,", 5, (90, 110, 120))
draw_text(84, 206, "ASDFJKL;QWE", 6, INK)
draw_text(84, 268, "ZXCVBNM,,,,", 6, INK)
draw_text(84, 330, "QWERTYUIOP;", 6, (120, 130, 140))
ring(188, 398, 86, 50, 9, RED, -0.28)
draw_text(138, 380, "SENT", 6, RED)
rect(262, 474, 90, 64, INK)
rounded_rect(196, 532, 220, 20, 8, INK)

# Striped tail curling in from the left.
for i in range(41):
    t = i / 40
    circle(120 + 330 * t, 760 - 150 * math.sin(t * 2.4) + 40 * t, 34,
           ORANGE if (i // 5) % 2 == 0 else ORANGE_DARK)

# Body settled behind the keyboard, cream belly showing.
ellipse(668, 700, 272, 252, ORANGE)
ellipse(668, 742, 168, 176, CREAM)
for dx in (-190, -120, 120, 190):
    arc(668 + dx, 640, 44, 0.4, 2.6, 13, ORANGE_DARK)

# Ears, then the round head over them.
polygon([(500, 268), (540, 110), (648, 208)], ORANGE)
polygon([(836, 268), (796, 110), (688, 208)], ORANGE)
polygon([(528, 240), (550, 152), (612, 208)], PINK)
polygon([(808, 240), (786, 152), (724, 208)], PINK)
circle(668, 382, 216, ORANGE)
ellipse(668, 452, 150, 104, CREAM)
for dx in (-72, 0, 72):
    thick_line(668 + dx, 182, 668 + dx, 238, 15, ORANGE_DARK)
for dx in (-196, 196):
    thick_line(668 + dx, 382, 668 + dx * 0.82, 382, 13, ORANGE_DARK)
    thick_line(668 + dx, 442, 668 + dx * 0.84, 430, 13, ORANGE_DARK)

# A tilted halo: innocence, claimed a little too hard, slipping sideways.
ring(668, 128, 104, 30, 15, GOLD, -0.16)
arc(668, 128, 118, 2.6, 3.4, 6, GLOW)

# Huge eyes flicked up-left, brows raised.
for cx in (584, 752):
    ellipse(cx, 368, 58, 72, WHITE)
    circle(cx - 16, 344, 27, INK)
    circle(cx - 26, 330, 10, WHITE)
    arc(cx, 300, 58, 3.5, 5.9, 10, INK)
circle(668, 438, 17, PINK)
ellipse(668, 492, 24, 30, (120, 50, 60))
ellipse(668, 502, 14, 16, PINK)
for sign in (-1, 1):
    for dy, tilt in [(-16, -26), (4, 0), (24, 26)]:
        thick_line(668 + sign * 70, 452 + dy,
                   668 + sign * 252, 452 + dy + tilt, 6, (255, 250, 240))
ellipse(522, 468, 42, 24, PINK)
ellipse(814, 468, 42, 24, PINK)

# Keyboard in the foreground; the cat is sitting on it.
polygon([(70, 1024), (120, 796), (904, 796), (954, 1024)], (52, 46, 72))
polygon([(120, 796), (904, 796), (954, 1024), (70, 1024)], (66, 58, 92))
for row in range(3):
    y = 824 + row * 58
    inset = row * 16
    for col in range(11):
        rounded_rect(140 + inset + col * 68, y, 56, 42, 8,
                     KEY if (row + col) % 5 else KEY_DARK)
rounded_rect(330, 982, 364, 34, 9, KEY)

# One paw still planted on a glowing red key.
ellipse(512, 872, 58, 44, RED)
thick_line(560, 690, 520, 836, 86, ORANGE)
ellipse(512, 856, 72, 52, ORANGE)
for dx in (-42, -14, 14, 42):
    circle(512 + dx, 838, 15, CREAM)
ellipse(512, 872, 26, 18, PINK)

# The other paw raised, palm out: it was not me.
thick_line(856, 668, 922, 548, 82, ORANGE)
circle(932, 512, 64, ORANGE)
for dx, dy in [(-38, -34), (0, -48), (38, -34)]:
    circle(932 + dx, 512 + dy, 19, ORANGE)
ellipse(932, 528, 28, 22, PINK)
for dx in (-34, 0, 34):
    circle(932 + dx, 486, 11, PINK)
for radius in (96, 126):
    arc(920, 512, radius, -1.2, 0.5, 9, GLOW)

write_png()
