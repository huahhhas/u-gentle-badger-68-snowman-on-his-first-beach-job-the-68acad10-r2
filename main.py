#!/usr/bin/env python3
"""Snowman on his first beach job: the melting ice-cream seller.
Original procedural picture, stdlib only. Writes /output/entry.png (1024x1024).
Rendered at 2x and box-downscaled for smooth edges.
"""
import math, os, struct, zlib

S = 2                 # supersample factor
W = H = 1024
PW, PH = W * S, H * S
buf = bytearray(PW * PH * 3)

def C(hexs):
    return tuple(int(hexs[i:i+2], 16) for i in (0, 2, 4))

INK    = C("17324a")   # deep navy outline
SKY_T  = C("2fa8e0"); SKY_B = C("bfeef7")
SEA_T  = C("0e7fb8"); SEA_B = C("37c4c9")
SAND_T = C("ffe9a8"); SAND_B = C("f7c873")
SUN    = C("ffd23f"); SUN_O = C("ff9f1c")
SNOW   = C("ffffff"); SNOW_SH = C("cfe6f5"); SNOW_DP = C("9fc6e8")
RED    = C("ef476f"); RED_D = C("c9184a")
TEAL   = C("06d6a0"); CREAM = C("fff3d6")
BROWN  = C("7a4a21"); BROWN_D = C("54300f")
ORANGE = C("fb8500"); PINK = C("ffafcc"); CHOCO = C("6f4518")
MINT   = C("95d5b2"); LEMON = C("ffe45e"); BERRY = C("ff5d8f")

def px(x, y, col):
    if 0 <= x < PW and 0 <= y < PH:
        i = (y * PW + x) * 3
        buf[i], buf[i+1], buf[i+2] = col

def blend_px(x, y, col, a):
    if 0 <= x < PW and 0 <= y < PH:
        i = (y * PW + x) * 3
        buf[i]   = int(buf[i]   * (1-a) + col[0] * a)
        buf[i+1] = int(buf[i+1] * (1-a) + col[1] * a)
        buf[i+2] = int(buf[i+2] * (1-a) + col[2] * a)

def hline(y, x0, x1, col, a=1.0):
    # one logical row covers S physical rows (supersampling)
    y0 = int(round(y * S)); x0 = int(round(x0 * S)); x1 = int(round(x1 * S))
    x0 = max(0, x0); x1 = min(PW - 1, x1)
    if x1 < x0: return
    for y in range(y0, y0 + S):
        if y < 0 or y >= PH: continue
        if a >= 1.0:
            row = bytes(col) * (x1 - x0 + 1)
            i = (y * PW + x0) * 3
            buf[i:i+len(row)] = row
        else:
            for x in range(x0, x1 + 1):
                blend_px(x, y, col, a)

def rect(x0, y0, x1, y1, col, a=1.0):
    for y in range(int(y0), int(y1) + 1):
        hline(y, x0, x1, col, a)

def ellipse(cx, cy, rx, ry, col, a=1.0):
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1: continue
        dx = rx * math.sqrt(1 - t * t)
        hline(yy, cx - dx, cx + dx, col, a)

def circle(cx, cy, r, col, a=1.0):
    ellipse(cx, cy, r, r, col, a)

def ring(cx, cy, r, wdt, col, a0=0.0, a1=360.0):
    steps = max(24, int(r * 2))
    for i in range(steps + 1):
        ang = math.radians(a0 + (a1 - a0) * i / steps)
        circle(cx + r * math.cos(ang), cy + r * math.sin(ang), wdt / 2, col)

def polygon(pts, col, a=1.0):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % n]
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hline(yy, xs[i], xs[i+1], col, a)

def line(x0, y0, x1, y1, wdt, col):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(2, int(dist * 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, wdt / 2, col)

def grad(y0, y1, top, bot):
    for y in range(int(y0), int(y1) + 1):
        t = (y - y0) / max(1, (y1 - y0))
        col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        hline(y, 0, W - 1, col)

def outlined_ellipse(cx, cy, rx, ry, col, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, col)

def snowball(cx, cy, rx, ry):
    outlined_ellipse(cx, cy, rx, ry, SNOW, 7)
    ellipse(cx + rx * 0.45, cy + ry * 0.38, rx * 0.50, ry * 0.50, SNOW_SH, 0.38)
    ellipse(cx - rx * 0.38, cy - ry * 0.42, rx * 0.34, ry * 0.26, SNOW, 0.9)
    # re-stroke bottom rim so shading stays inside the silhouette feel
    ring(cx, cy, (rx + ry) / 2 + 3, 5, INK, 25, 155)

def drip(x, y, ln, col=C("8fd0f5")):
    # slim melt streak running down the silhouette, ending in a bead
    line(x, y, x, y + ln, 9, col)
    circle(x, y + ln + 6, 10, col)
    ellipse(x - 3, y + ln + 2, 3, 4, SNOW, 0.9)

def cone(cx, cy, scoop, scale=1.0):
    """Ice-cream cone, scoop centre at (cx, cy)."""
    w = 34 * scale; h = 78 * scale
    polygon([(cx - w, cy + 18 * scale), (cx + w, cy + 18 * scale), (cx, cy + 18 * scale + h)], C("e0a458"))
    line(cx - w, cy + 18 * scale, cx, cy + 18 * scale + h, 5, INK)
    line(cx + w, cy + 18 * scale, cx, cy + 18 * scale + h, 5, INK)
    for t in (0.3, 0.55, 0.8):
        yy = cy + 18 * scale + h * t
        ww = w * (1 - t)
        line(cx - ww, yy, cx + ww, yy, 3, C("b97a35"))
    outlined_ellipse(cx, cy, 42 * scale, 38 * scale, scoop, 6)
    circle(cx - 26 * scale, cy + 26 * scale, 15 * scale, scoop)
    circle(cx + 4 * scale, cy + 32 * scale, 16 * scale, scoop)
    circle(cx + 28 * scale, cy + 24 * scale, 14 * scale, scoop)
    ellipse(cx - 14 * scale, cy - 14 * scale, 14 * scale, 9 * scale, SNOW, 0.65)
    circle(cx, cy - 42 * scale, 11 * scale, RED_D)          # cherry
    line(cx, cy - 50 * scale, cx + 12 * scale, cy - 66 * scale, 4, BROWN_D)

# ---------------------------------------------------------------- background
grad(0, 470, SKY_T, SKY_B)
grad(470, 640, SEA_T, SEA_B)
grad(640, 1023, SAND_T, SAND_B)

# sun with rays (top right), sweating the hero
sx, sy = 862, 148
for k in range(12):
    ang = math.radians(k * 30 + 8)
    line(sx + 92 * math.cos(ang), sy + 92 * math.sin(ang),
         sx + 138 * math.cos(ang), sy + 138 * math.sin(ang), 15, SUN_O)
circle(sx, sy, 88, INK); circle(sx, sy, 80, SUN)
ellipse(sx - 26, sy - 30, 30, 20, C("ffe98a"), 0.9)
circle(sx - 26, sy - 8, 8, INK); circle(sx + 26, sy - 8, 8, INK)
ring(sx, sy + 8, 34, 8, INK, 20, 160)                      # smug grin
ellipse(sx - 48, sy + 18, 13, 9, ORANGE, 0.55)
ellipse(sx + 48, sy + 18, 13, 9, ORANGE, 0.55)

# clouds
for (cx, cy, s) in [(170, 120, 1.0), (520, 84, 0.75), (700, 240, 0.6)]:
    for (dx, dy, r) in [(-70, 14, 42), (-24, -12, 56), (34, -6, 50), (78, 16, 38)]:
        circle(cx + dx * s, cy + dy * s, r * s, SNOW)
    ellipse(cx, cy + 26 * s, 105 * s, 26 * s, SNOW)

# distant sailboat + gulls
polygon([(120, 545), (196, 545), (178, 572), (136, 572)], RED_D)
line(158, 545, 158, 462, 6, BROWN_D)
polygon([(164, 470), (164, 540), (206, 540)], SNOW)
polygon([(152, 478), (152, 540), (118, 540)], CREAM)
for (gx, gy) in [(300, 210), (392, 168), (640, 150)]:
    ring(gx - 18, gy, 20, 6, INK, 200, 335)
    ring(gx + 18, gy, 20, 6, INK, 205, 340)

# sea sparkle + foam edge
for i in range(46):
    x = (i * 173) % 1000 + 12
    y = 492 + (i * 67) % 128
    line(x, y, x + 34 + (i % 4) * 12, y, 5, SNOW)
for x in range(0, 1024, 8):
    y = 640 + 14 * math.sin(x / 90.0)
    ellipse(x, y, 26, 13, SNOW, 0.85)
# sand speckles + shells / starfish
for i in range(90):
    x = (i * 211) % 1000 + 10; y = 680 + (i * 97) % 320
    ellipse(x, y, 7, 4, C("e8b25e"), 0.7)
def starfish(cx, cy, r, col):
    pts = []
    for k in range(10):
        ang = math.radians(-90 + k * 36)
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    polygon(pts, INK)
    pts2 = [(cx + (x - cx) * 0.86, cy + (y - cy) * 0.86) for x, y in pts]
    polygon(pts2, col)
    circle(cx, cy, 6, CREAM)
starfish(120, 918, 46, ORANGE)
starfish(918, 856, 36, BERRY)
ellipse(210, 806, 30, 20, PINK); ring(210, 806, 18, 4, RED_D, 180, 360)

# ------------------------------------------------------------- beach umbrella
ux, uy = 196, 330
line(ux + 66, uy + 210, ux, uy, 13, BROWN_D)               # pole, tilted
for k in range(6):                                          # striped canopy
    a0 = math.radians(180 + k * 30); a1 = math.radians(180 + (k + 1) * 30)
    pts = [(ux, uy)]
    for j in range(9):
        ang = a0 + (a1 - a0) * j / 8
        pts.append((ux + 215 * math.cos(ang), uy + 150 * math.sin(ang)))
    polygon(pts, RED if k % 2 == 0 else CREAM)
ring(ux, uy, 1, 1, INK)  # noop keep
for k in range(7):                                          # canopy ribs / rim
    ang = math.radians(180 + k * 30)
    line(ux, uy, ux + 215 * math.cos(ang), uy + 150 * math.sin(ang), 5, INK)
circle(ux, uy - 6, 13, SUN_O)
ellipse(300, 884, 230, 34, C("d99a4e"), 0.45)               # umbrella shade

# ------------------------------------------------------------------- the cart
cart_x, cart_y = 742, 700                                  # body top-left
ellipse(cart_x + 118, cart_y + 238, 170, 30, C("d99a4e"), 0.5)
# canopy
for k in range(6):
    x0 = cart_x - 26 + k * 48
    polygon([(x0, cart_y - 96), (x0 + 48, cart_y - 96),
             (x0 + 40, cart_y - 30), (x0 + 8, cart_y - 30)],
            TEAL if k % 2 == 0 else CREAM)
    line(x0, cart_y - 96, x0 + 8, cart_y - 30, 4, INK)
polygon([(cart_x - 26, cart_y - 96), (cart_x + 118, cart_y - 150), (cart_x + 262, cart_y - 96)], RED)
line(cart_x - 26, cart_y - 96, cart_x + 118, cart_y - 150, 7, INK)
line(cart_x + 118, cart_y - 150, cart_x + 262, cart_y - 96, 7, INK)
cone(cart_x + 118, cart_y - 122, LEMON, 0.5)
line(cart_x - 26, cart_y - 96, cart_x + 262, cart_y - 96, 7, INK)
line(cart_x - 18, cart_y - 30, cart_x + 254, cart_y - 30, 6, INK)
for x in range(cart_x - 10, cart_x + 250, 32):              # scalloped valance
    circle(x, cart_y - 28, 15, RED)
line(cart_x + 6, cart_y - 30, cart_x + 6, cart_y + 10, 9, BROWN_D)
line(cart_x + 230, cart_y - 30, cart_x + 230, cart_y + 10, 9, BROWN_D)
# body
rect(cart_x, cart_y, cart_x + 236, cart_y + 168, CREAM)
rect(cart_x, cart_y, cart_x + 236, cart_y + 34, RED)
for x in range(cart_x, cart_x + 237, 8):
    hline(cart_y, x, x + 4, INK); hline(cart_y + 168, x, x + 4, INK)
line(cart_x, cart_y, cart_x, cart_y + 168, 8, INK)
line(cart_x + 236, cart_y, cart_x + 236, cart_y + 168, 8, INK)
line(cart_x, cart_y + 168, cart_x + 236, cart_y + 168, 8, INK)
# tubs of flavours in the window
for i, col in enumerate([BERRY, MINT, LEMON, CHOCO]):
    bx = cart_x + 22 + i * 52
    ellipse(bx + 20, cart_y + 66, 24, 17, INK)
    ellipse(bx + 20, cart_y + 64, 20, 14, col)
    ellipse(bx + 12, cart_y + 58, 8, 5, SNOW, 0.7)
cone(cart_x + 118, cart_y + 118, BERRY, 0.62)               # display cone
# wheels
for wx in (cart_x + 42, cart_x + 194):
    circle(wx, cart_y + 196, 34, INK); circle(wx, cart_y + 196, 24, RED)
    circle(wx, cart_y + 196, 9, CREAM)
line(cart_x + 236, cart_y + 120, cart_x + 282, cart_y + 84, 11, BROWN_D)  # handle

# ------------------------------------------------------------------ snowman
mx = 452                                                    # hero centre x
ellipse(mx, 916, 268, 44, C("d99a4e"), 0.5)                 # ground shadow
ellipse(mx, 902, 250, 46, SNOW_DP, 0.85)                    # melt puddle
ellipse(mx - 40, 892, 180, 34, C("dff3ff"))
ellipse(mx + 150, 918, 74, 18, C("dff3ff"), 0.9)
ellipse(mx - 205, 922, 56, 14, C("dff3ff"), 0.9)
ring(mx - 90, 900, 40, 5, SNOW_DP, 15, 165)

# stick arm (left) waving a scoop, before body so shoulder tucks in
line(mx - 118, 620, mx - 238, 508, 17, BROWN_D)
line(mx - 238, 508, mx - 276, 452, 11, BROWN_D)
line(mx - 238, 508, mx - 196, 446, 11, BROWN_D)
line(mx - 238, 508, mx - 252, 440, 11, BROWN_D)

snowball(mx, 742, 168, 150)                                 # base (squashed, melting)
snowball(mx, 540, 128, 122)                                 # belly
snowball(mx, 372, 104, 100)                                 # head
drip(mx - 140, 786, 58); drip(mx + 108, 812, 44); drip(mx + 156, 730, 52)

# apron + bow tie: he dressed for the job
polygon([(mx - 78, 486), (mx + 78, 486), (mx + 104, 690), (mx - 104, 690)], C("fff8e7"))
line(mx - 78, 486, mx - 104, 690, 6, INK)
line(mx + 78, 486, mx + 104, 690, 6, INK)
line(mx - 104, 690, mx + 104, 690, 6, INK)
rect(mx - 104, 640, mx + 104, 690, RED)
rect(mx - 46, 548, mx + 46, 612, C("ffe3ec"))
line(mx - 46, 548, mx + 46, 548, 5, INK)
line(mx - 46, 548, mx - 46, 612, 5, INK)
line(mx + 46, 548, mx + 46, 612, 5, INK)
cone(mx, 566, MINT, 0.42)                                   # pocket cone emblem
for bx, by in [(mx - 58, 512), (mx + 58, 512)]:
    circle(bx, by, 9, INK)
polygon([(mx, 466), (mx - 52, 440), (mx - 52, 492)], RED)   # bow tie
polygon([(mx, 466), (mx + 52, 440), (mx + 52, 492)], RED)
circle(mx, 466, 15, RED_D)

# right arm holding a tray of three cones out to customers
line(mx + 112, 612, mx + 232, 566, 17, BROWN_D)
line(mx + 232, 566, mx + 262, 520, 11, BROWN_D)
line(mx + 232, 566, mx + 286, 548, 11, BROWN_D)
ellipse(mx + 252, 512, 118, 20, INK)
ellipse(mx + 252, 506, 112, 17, C("c0c8d0"))
ellipse(mx + 252, 502, 96, 12, C("e8eef4"))
cone(mx + 176, 420, BERRY, 0.85)
cone(mx + 252, 404, LEMON, 0.92)
cone(mx + 328, 420, MINT, 0.85)

# face: brave grin, carrot nose, rosy cheeks, sweat of effort
circle(mx - 38, 352, 13, INK); circle(mx + 38, 352, 13, INK)
circle(mx - 34, 347, 4, SNOW); circle(mx + 42, 347, 4, SNOW)
ring(mx - 38, 330, 24, 7, INK, 195, 320)                    # raised brows
ring(mx + 38, 330, 24, 7, INK, 220, 345)
polygon([(mx + 2, 366), (mx + 118, 388), (mx + 2, 396)], ORANGE)
line(mx + 2, 366, mx + 118, 388, 5, C("c25e00"))
line(mx + 2, 396, mx + 118, 388, 5, C("c25e00"))
for t in (0.35, 0.6):
    line(mx + 2 + 116 * t, 366 + 22 * t + 4, mx + 2 + 116 * t, 396 - 8 * t - 4, 4, C("c25e00"))
ring(mx - 6, 398, 46, 9, INK, 18, 128)                      # big grin
circle(mx - 44, 428, 7, INK); circle(mx - 14, 440, 7, INK); circle(mx + 18, 434, 7, INK)
ellipse(mx - 70, 402, 22, 14, PINK, 0.85)
ellipse(mx + 66, 404, 20, 13, PINK, 0.85)
for (dx, dy, s) in [(-128, 330, 1.0), (126, 316, 0.85), (-108, 268, 0.7)]:
    polygon([(mx + dx, 372 + dy - 372), (mx + dx - 13 * s, dy + 26 * s), (mx + dx + 13 * s, dy + 26 * s)], C("57c7f2"))
    circle(mx + dx, dy + 30 * s, 14 * s, C("57c7f2"))
    ellipse(mx + dx - 4 * s, dy + 26 * s, 5 * s, 7 * s, SNOW, 0.8)

# seller's straw boater hat, tilted, with a mini cone badge
hx, hy = mx - 18, 272
polygon([(hx - 118, hy + 18), (hx + 118, hy - 14), (hx + 128, hy + 8), (hx - 108, hy + 40)], C("f4d35e"))
line(hx - 118, hy + 18, hx + 118, hy - 14, 6, INK)
line(hx - 108, hy + 40, hx + 128, hy + 8, 6, INK)
polygon([(hx - 72, hy + 12), (hx - 62, hy - 58), (hx + 66, hy - 74), (hx + 76, hy - 6)], C("f7dc6f"))
polygon([(hx - 68, hy - 6), (hx + 72, hy - 24), (hx + 76, hy - 6), (hx - 72, hy + 12)], RED)
line(hx - 62, hy - 58, hx + 66, hy - 74, 6, INK)
cone(hx + 2, hy - 46, BERRY, 0.34)

# sunscreen bottle he clearly should have used more of
bx, by = 252, 838
rect(bx - 34, by, bx + 34, by + 84, SUN)
rect(bx - 34, by, bx + 34, by + 22, ORANGE)
rect(bx - 16, by - 26, bx + 16, by, RED)
line(bx - 34, by, bx - 34, by + 84, 6, INK)
line(bx + 34, by, bx + 34, by + 84, 6, INK)
line(bx - 34, by + 84, bx + 34, by + 84, 6, INK)
circle(bx, by + 52, 17, SNOW); circle(bx, by + 52, 11, SUN_O)

# bucket + spade, beach ball
polygon([(96, 820), (196, 820), (182, 912), (110, 912)], TEAL)
line(96, 820, 196, 820, 8, INK)
ring(146, 820, 50, 7, INK, 180, 360)
line(196, 838, 252, 772, 12, BROWN)
polygon([(252, 772), (292, 736), (316, 762), (276, 798)], RED)
circle(884, 936, 50, INK); circle(884, 936, 43, SNOW)
polygon([(884, 893), (918, 915), (905, 972), (884, 979)], RED)
polygon([(884, 893), (850, 915), (863, 972), (884, 979)], TEAL)
circle(884, 936, 12, SUN)

# --------------------------------------------------------------------- output
def downscale():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            acc = [0, 0, 0]
            for dy in range(S):
                base = ((y * S + dy) * PW + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    acc[0] += buf[i]; acc[1] += buf[i+1]; acc[2] += buf[i+2]
            j = (y * W + x) * 3
            n = S * S
            out[j], out[j+1], out[j+2] = acc[0] // n, acc[1] // n, acc[2] // n
    return out

def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

if __name__ == "__main__":
    out_path = os.environ.get("ENTRY_PNG", "/output/entry.png")
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    size = write_png(out_path, downscale())
    print(f"wrote {out_path} {W}x{H} {size} bytes")
