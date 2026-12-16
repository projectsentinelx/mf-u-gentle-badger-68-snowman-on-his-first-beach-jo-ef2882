#!/usr/bin/env python3
"""
Procedural PNG renderer: Snowman on his first beach job - the melting ice
cream seller.

A snowman in a paper vendor hat stands behind his cooler on a noon beach,
holding out a dripping cone to a tiny crab customer, and bravely pretends
that he is not melting. One 1024x1024 RGB image, written with the Python
standard library only, anti-aliased analytically so a whole render costs a
few seconds inside the sandbox's 60 s wall budget.
"""
import os
import math
import struct
import zlib
import random

W = H = 1024

# --------------------------------------------------------------- utilities --
def clamp01(v):
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)


def mixc(c1, c2, t):
    return (int(c1[0] + (c2[0] - c1[0]) * t),
            int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t))


def write_png(path, raw):
    """raw: W*H*3 bytes of RGB, top-left first."""
    out = bytearray(b'\x89PNG\r\n\x1a\n')
    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    out += struct.pack('>I', len(ihdr)) + b'IHDR' + ihdr
    out += struct.pack('>I', zlib.crc32(b'IHDR' + ihdr))
    stride = W * 3
    # one filter byte (0 = None) in front of every scanline
    scan = bytearray((stride + 1) * H)
    src = 0
    dst = 1
    for _ in range(H):
        scan[dst:dst + stride] = raw[src:src + stride]
        src += stride
        dst += stride + 1
    comp = zlib.compress(bytes(scan), 9)
    out += struct.pack('>I', len(comp)) + b'IDAT' + comp
    out += struct.pack('>I', zlib.crc32(b'IDAT' + comp))
    out += struct.pack('>I', 0) + b'IEND' + struct.pack('>I', zlib.crc32(b'IEND'))
    with open(path, 'wb') as f:
        f.write(bytes(out))
    return len(out)


# ----------------------------------------------------------------- palette --
SKY_TOP = (32, 104, 176)
SKY_MID = (110, 174, 218)
SKY_HOR = (254, 208, 178)
SUN_CORE = (255, 252, 226)
SUN_GLOW = (255, 206, 142)
SEA_FAR = (132, 194, 208)
SEA_NEAR = (22, 92, 152)
SAND_FAR = (250, 234, 196)
SAND_NEAR = (224, 194, 146)
SNOW_DARK = (170, 194, 224)
SNOW_LIT = (255, 255, 255)
TWIG = (126, 86, 54)
TWIG_DARK = (92, 60, 38)
CARROT = (255, 146, 34)
CARROT_DARK = (206, 92, 16)
INK = (44, 40, 56)
BLUSH = (255, 126, 138)
SWEAT = (196, 230, 255)
WAFFLE = (226, 168, 96)
WAFFLE_DARK = (172, 112, 58)
PINK = (255, 146, 182)
PINK_DARK = (222, 92, 138)
CHERRY = (206, 32, 56)
CRAB = (232, 88, 70)
CRAB_DARK = (172, 46, 42)
CRAB_LIT = (255, 152, 126)
CORAL = (214, 76, 92)
CREAM = (252, 246, 232)

# --------------------------------------------------------------- the canvas --
buf = bytearray(W * H * 3)

HORIZON = 422
SEA_END = 556
SUN_X, SUN_Y, SUN_R = 820.0, 164.0, 90.0

print("stage: background")
# 1. sky gradient, one row at a time (a row is a single colour, so a slice works)
for y in range(HORIZON):
    t = (y / (HORIZON - 1.0)) ** 1.55
    if t < 0.62:
        c = mixc(SKY_TOP, SKY_MID, t / 0.62)
    else:
        c = mixc(SKY_MID, SKY_HOR, (t - 0.62) / 0.38)
    buf[y * W * 3:(y + 1) * W * 3] = bytes(c) * W

# 2. the sun: core, bloom, and a warm wash over the corner
gx0 = max(0, int(SUN_X - SUN_R * 3.2))
gx1 = min(W, int(SUN_X + SUN_R * 3.2) + 2)
gy0 = max(0, int(SUN_Y - SUN_R * 3.2))
gy1 = min(HORIZON, int(SUN_Y + SUN_R * 3.2) + 2)
for y in range(gy0, gy1):
    dy = y + 0.5 - SUN_Y
    dy2 = dy * dy
    row = y * W * 3
    for x in range(gx0, gx1):
        dx = x + 0.5 - SUN_X
        d2 = dx * dx + dy2
        if d2 > (SUN_R * 3.2) ** 2:
            continue
        d = math.sqrt(d2)
        g = 1.0 - d / (SUN_R * 3.2)
        i = row + x * 3
        if g > 0.0:
            a = (g ** 2.2) * 0.60
            buf[i] = int(buf[i] + (255 - buf[i]) * a)
            buf[i + 1] = int(buf[i + 1] + (208 - buf[i + 1]) * a)
            buf[i + 2] = int(buf[i + 2] + (150 - buf[i + 2]) * a)
        cov = SUN_R - d + 0.5
        if cov > 0.0:
            if cov > 1.0:
                cov = 1.0
            buf[i] = int(buf[i] + (SUN_CORE[0] - buf[i]) * cov)
            buf[i + 1] = int(buf[i + 1] + (SUN_CORE[1] - buf[i + 1]) * cov)
            buf[i + 2] = int(buf[i + 2] + (SUN_CORE[2] - buf[i + 2]) * cov)

# 3. the sea, with glitter under the sun and a few lazy wave dashes
print("stage: sea")
for y in range(HORIZON, SEA_END):
    t = (y - HORIZON) / float(SEA_END - HORIZON)
    c = mixc(SEA_FAR, SEA_NEAR, t ** 0.85)
    buf[y * W * 3:(y + 1) * W * 3] = bytes(c) * W

RNG = random.Random(20261216)
for i in range(90):
    gy = HORIZON + int(RNG.random() ** 1.7 * (SEA_END - HORIZON - 2))
    spread = 40.0 + 150.0 * (gy - HORIZON) / float(SEA_END - HORIZON)
    gx = SUN_X + (RNG.random() - 0.5) * spread
    ln = 3 + int(RNG.random() * 9)
    a = 0.16 + RNG.random() * 0.30
    for k in range(ln):
        x = int(gx) + k
        if 0 <= x < W and HORIZON <= gy < SEA_END:
            i2 = (gy * W + x) * 3
            buf[i2] = int(buf[i2] + (255 - buf[i2]) * a)
            buf[i2 + 1] = int(buf[i2 + 1] + (250 - buf[i2 + 1]) * a)
            buf[i2 + 2] = int(buf[i2 + 2] + (235 - buf[i2 + 2]) * a)
for i in range(46):
    gy = HORIZON + int(RNG.random() * (SEA_END - HORIZON - 4)) + 2
    gx = int(RNG.random() * (W - 60))
    ln = 8 + int(RNG.random() * 26)
    for k in range(ln):
        x = gx + k
        if 0 <= x < W:
            i2 = (gy * W + x) * 3
            buf[i2] = int(buf[i2] + (255 - buf[i2]) * 0.10)
            buf[i2 + 1] = int(buf[i2 + 1] + (255 - buf[i2 + 1]) * 0.10)
            buf[i2 + 2] = int(buf[i2 + 2] + (255 - buf[i2 + 2]) * 0.10)

# 4. sand: gradient, a wet band, a foam edge and grain (grain goes down first so
#    it never speckles the characters drawn on top of it)
print("stage: sand")
for y in range(SEA_END, H):
    t = (y - SEA_END) / float(H - SEA_END)
    c = mixc(SAND_FAR, SAND_NEAR, t ** 0.7)
    buf[y * W * 3:(y + 1) * W * 3] = bytes(c) * W

for y in range(SEA_END, SEA_END + 22):
    a = 0.30 * (1.0 - (y - SEA_END) / 22.0)
    row = y * W * 3
    for x in range(W):
        i = row + x * 3
        buf[i] = int(buf[i] + (SEA_NEAR[0] - buf[i]) * a)
        buf[i + 1] = int(buf[i + 1] + (SEA_NEAR[1] - buf[i + 1]) * a)
        buf[i + 2] = int(buf[i + 2] + (SEA_NEAR[2] - buf[i + 2]) * a)

seed = 12345
for y in range(SEA_END + 16, H, 2):
    row = y * W * 3
    for x in range(1, W, 3):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        k = ((seed >> 17) & 7) - 3
        i = row + x * 3
        buf[i] = 0 if buf[i] + k < 0 else (255 if buf[i] + k > 255 else buf[i] + k)
        buf[i + 1] = 0 if buf[i + 1] + k < 0 else (255 if buf[i + 1] + k > 255 else buf[i + 1] + k)
        buf[i + 2] = 0 if buf[i + 2] + k < 0 else (255 if buf[i + 2] + k > 255 else buf[i + 2] + k)


# ---------------------------------------------------------------- primitives --
def blend(i, r, g, b, a):
    if r > 255:
        r = 255
    elif r < 0:
        r = 0
    if g > 255:
        g = 255
    elif g < 0:
        g = 0
    if b > 255:
        b = 255
    elif b < 0:
        b = 0
    if a >= 0.996:
        buf[i] = r
        buf[i + 1] = g
        buf[i + 2] = b
        return
    buf[i] = int(buf[i] + (r - buf[i]) * a)
    buf[i + 1] = int(buf[i + 1] + (g - buf[i + 1]) * a)
    buf[i + 2] = int(buf[i + 2] + (b - buf[i + 2]) * a)


def disc(cx, cy, r, col, alpha=1.0):
    """Anti-aliased filled circle."""
    x0 = max(0, int(cx - r) - 1)
    x1 = min(W, int(cx + r) + 2)
    y0 = max(0, int(cy - r) - 1)
    y1 = min(H, int(cy + r) + 2)
    cr, cg, cb = col
    lim = (r + 0.7) * (r + 0.7)
    for y in range(y0, y1):
        dy = y + 0.5 - cy
        dy2 = dy * dy
        row = y * W * 3
        for x in range(x0, x1):
            dx = x + 0.5 - cx
            d2 = dx * dx + dy2
            if d2 > lim:
                continue
            cov = (r - math.sqrt(d2) + 0.5) * alpha
            if cov <= 0.0:
                continue
            blend(row + x * 3, cr, cg, cb, 1.0 if cov > 1.0 else cov)


def soft_ellipse(cx, cy, rx, ry, col, strength, power=1.0):
    """Radial falloff blob: shadows, blush, glow (power>1 softens the edge)."""
    x0 = max(0, int(cx - rx))
    x1 = min(W, int(cx + rx) + 1)
    y0 = max(0, int(cy - ry))
    y1 = min(H, int(cy + ry) + 1)
    cr, cg, cb = col
    for y in range(y0, y1):
        ny = (y + 0.5 - cy) / ry
        ny2 = ny * ny
        if ny2 >= 1.0:
            continue
        row = y * W * 3
        for x in range(x0, x1):
            nx = (x + 0.5 - cx) / rx
            d2 = nx * nx + ny2
            if d2 >= 1.0:
                continue
            a = strength * ((1.0 - d2) ** power)
            blend(row + x * 3, cr, cg, cb, a)


def taper(x0, y0, x1, y1, r0, r1, colf, alpha=1.0):
    """Anti-aliased capsule from (x0,y0) to (x1,y1) whose radius runs r0 -> r1.

    colf(x, y, t, dx, dy) returns the colour; a plain tuple is also accepted.
    One primitive covers twigs, carrot, cone, legs, stalks and drip ropes.
    """
    solid = not callable(colf)
    vx = x1 - x0
    vy = y1 - y0
    ll = vx * vx + vy * vy
    if ll < 1e-9:
        ll = 1e-9
    rmax = max(r0, r1)
    x0i = max(0, int(min(x0, x1) - rmax) - 1)
    x1i = min(W, int(max(x0, x1) + rmax) + 2)
    y0i = max(0, int(min(y0, y1) - rmax) - 1)
    y1i = min(H, int(max(y0, y1) + rmax) + 2)
    for y in range(y0i, y1i):
        py = y + 0.5 - y0
        py2 = py * py
        row = y * W * 3
        for x in range(x0i, x1i):
            px = x + 0.5 - x0
            t = (px * vx + py * vy) / ll
            if t < 0.0:
                t = 0.0
            elif t > 1.0:
                t = 1.0
            ax = px - vx * t
            ay = py - vy * t
            r = r0 + (r1 - r0) * t
            d2 = ax * ax + ay * ay
            if d2 > (r + 0.7) * (r + 0.7):
                continue
            cov = (r - math.sqrt(d2) + 0.5) * alpha
            if cov <= 0.0:
                continue
            if solid:
                col = colf
            else:
                col = colf(x, y, t, ax, ay)
            blend(row + x * 3, col[0], col[1], col[2], 1.0 if cov > 1.0 else cov)


def rrect(x0, y0, x1, y1, rad, col, alpha=1.0):
    """Anti-aliased rounded rectangle (SDF of a box)."""
    cr, cg, cb = col
    for y in range(max(0, int(y0)), min(H, int(y1) + 1)):
        row = y * W * 3
        for x in range(max(0, int(x0)), min(W, int(x1) + 1)):
            px = x + 0.5
            py = y + 0.5
            qx = abs(px - (x0 + x1) * 0.5) - ((x1 - x0) * 0.5 - rad)
            qy = abs(py - (y0 + y1) * 0.5) - ((y1 - y0) * 0.5 - rad)
            ox = qx if qx > 0.0 else 0.0
            oy = qy if qy > 0.0 else 0.0
            d = math.sqrt(ox * ox + oy * oy) + (0.0 if qx > qy else (qx if qx > 0.0 else qy))
            if qx > 0.0 and qy > 0.0:
                d = math.sqrt(qx * qx + qy * qy) - rad
            elif qx > qy:
                d = qx - rad
            else:
                d = qy - rad
            cov = (-d + 0.5) * alpha
            if cov <= 0.0:
                continue
            blend(row + x * 3, cr, cg, cb, 1.0 if cov > 1.0 else cov)


def ball(cx, cy, rx, ry, c_dark, c_lit, sag=0.0, gloss=0.0, warm=0.0):
    """Shaded ellipsoid lit from the upper right, the sun's direction."""
    x0 = max(0, int(cx - rx) - 2)
    x1 = min(W, int(cx + rx) + 3)
    y0 = max(0, int(cy - ry) - 2)
    y1 = min(H, int(cy + ry + sag) + 3)
    inv_rx = 1.0 / rx
    dr, dg, db = c_dark
    lr, lg, lb = c_lit
    for y in range(y0, y1):
        dy = y + 0.5 - cy
        yy = ry + sag if dy > 0.0 else ry
        inv_yy = 1.0 / yy
        ny = dy * inv_yy
        ny2 = ny * ny
        rmin = rx if rx < yy else yy
        row = y * W * 3
        for x in range(x0, x1):
            nx = (x + 0.5 - cx) * inv_rx
            d2 = nx * nx + ny2
            if d2 > 1.06:
                continue
            d = math.sqrt(d2)
            cov = (1.0 - d) * rmin + 0.5
            if cov <= 0.0:
                continue
            if cov > 1.0:
                cov = 1.0
            nz = math.sqrt(1.0 - d2) if d2 < 1.0 else 0.0
            diff = nx * 0.40 + ny * -0.36 + nz * 0.84
            if diff < 0.0:
                diff = 0.0
            t = 0.26 + 0.80 * diff
            if t > 1.0:
                t = 1.0
            r = int(dr + (lr - dr) * t)
            g = int(dg + (lg - dg) * t)
            b = int(db + (lb - db) * t)
            if warm > 0.0:
                k = (nx * 0.72 - ny * 0.52) * warm * diff
                if k > 0.0:
                    if k > 1.0:
                        k = 1.0
                    r = int(r + (255 - r) * k)
                    g = int(g + (247 - g) * k)
                    b = int(b + (224 - b) * k)
            if gloss > 0.0:
                sp = nx * 0.22 - ny * 0.16 + nz * 0.96
                if sp > 0.90:
                    k = (sp - 0.90) * gloss
                    if k > 1.0:
                        k = 1.0
                    r = int(r + (255 - r) * k)
                    g = int(g + (255 - g) * k)
                    b = int(b + (255 - b) * k)
            blend(row + x * 3, r, g, b, cov)


def smile(cx, cy, half, amp, r, col):
    """A U-shaped mouth: the middle dips, the corners lift. Rounded ends."""
    step = 2
    for i in range(-half, half + 1, step):
        t = i / float(half)
        y = cy + amp * (1.0 - t * t)
        disc(cx + i, y, r * (1.0 - 0.42 * t * t), col)


def paper_hat(cx, base_y, w_bot, h, lean):
    """Striped paper vendor hat: a trapezoid sheared so it sits at an angle."""
    y_base = int(base_y)
    for i in range(h):
        y = y_base - h + i
        t = i / float(h - 1)
        w = w_bot * (0.56 + 0.44 * t)
        xc = cx + lean * (1.0 - t)
        xl = xc - w * 0.5
        xr = xc + w * 0.5
        base = CORAL if (i // 12) % 2 == 0 else CREAM
        row = y * W * 3
        for x in range(max(0, int(xl)), min(W, int(xr) + 1)):
            px = x + 0.5
            l = px - xl
            c = 1.0 if l > 1.0 else (l if l > 0.0 else 0.0)
            rr = xr - px
            if rr < c:
                c = rr if rr > 0.0 else 0.0
            if c <= 0.0:
                continue
            u = clamp01((px - xl) / w)
            k = 0.74 + 0.40 * math.sin(math.pi * u)
            blend(row + x * 3, int(base[0] * k), int(base[1] * k), int(base[2] * k), c)


def parasol(cx, cy, R, Ry):
    """Scalloped parasol canopy: radial panels, lit from above."""
    x0 = max(0, int(cx - R) - 2)
    x1 = min(W, int(cx + R) + 3)
    y0 = max(0, int(cy - Ry) - 2)
    y1 = min(H, int(cy) + 1)
    for y in range(y0, y1):
        dy = y + 0.5 - cy
        ny = dy / Ry
        ny2 = ny * ny
        row = y * W * 3
        for x in range(x0, x1):
            dx = x + 0.5 - cx
            nx = dx / R
            d2 = nx * nx + ny2
            if d2 > 1.0:
                continue
            d = math.sqrt(d2)
            cov = (1.0 - d) * (R if R < Ry else Ry) + 0.5
            if cov <= 0.0:
                continue
            if cov > 1.0:
                cov = 1.0
            u = dx / (abs(dx) + abs(dy) + 1e-6)
            panel = int((u + 1.0) * 3.0)
            col = CORAL if panel % 2 == 0 else CREAM
            k = 0.72 + 0.40 * (1.0 - d2)
            blend(row + x * 3, int(col[0] * k), int(col[1] * k), int(col[2] * k), cov)


# ------------------------------------------------------------- scene: props --
print("stage: props")
SM_CX = 500.0
HEAD_CY, HEAD_R = 288.0, 101.0
MID_CY, MID_R = 462.0, 129.0
BASE_CY, BASE_RX, BASE_RY = 622.0, 176.0, 113.0

# parasol: the stand's own parasol, pole plugged into the cart's lid
soft_ellipse(310, 756, 150, 22, (140, 108, 76), 0.16)
parasol(272.0, 168.0, 205.0, 118.0)
for j in range(7):
    u = -1.0 + (j + 0.5) * (2.0 / 7.0)
    disc(272.0 + u * 182.0, 172.0, 18.0, CORAL if j % 2 == 0 else CREAM)
taper(292.0, 164.0, 352.0, 660.0, 5.5, 4.0, TWIG)

# the vendor's ice-cream cart: white box, teal lid, two wheels,
# an open lid revealing three scoops inside, a handle, and a cone decal
soft_ellipse(322, 760, 96, 16, (140, 108, 78), 0.24)
disc(272.0, 754.0, 21.0, (74, 74, 82))
disc(272.0, 754.0, 8.0, (196, 198, 204))
disc(372.0, 754.0, 21.0, (74, 74, 82))
disc(372.0, 754.0, 8.0, (196, 198, 204))
# body
rrect(240.0, 668.0, 400.0, 744.0, 9.0, (248, 246, 240))
# open lid: a parallelogram hinged at the back, lifted to show the stock
for y in range(600, 651):
    t = (y - 600.0) / 51.0
    xl = 234.0 + (406.0 - 234.0) * t
    xr = 366.0 + (406.0 - 366.0) * t
    row = y * W * 3
    for x in range(int(xl), int(xr) + 1):
        u = (x - xl) / max(1.0, xr - xl)
        k = 0.88 + 0.18 * math.sin(math.pi * u)
        blend(row + x * 3, int(58 * k), int(168 * k), int(184 * k), 1.0)
# three scoops on a rack inside the open cart
for (scx, scy, scol) in ((300.0, 618.0, PINK), (332.0, 614.0, (255, 250, 230)), (364.0, 618.0, (146, 92, 52))):
    ball(scx, scy, 12.0, 11.0, scol, scol, gloss=0.45, warm=0.15)
# lid edge line
taper(234.0, 600.0, 366.0, 600.0, 1.5, 1.5, (58, 168, 184))
taper(366.0, 600.0, 406.0, 650.0, 1.5, 1.5, (58, 168, 184))
# the teal lid proper (back half)
rrect(234.0, 650.0, 406.0, 656.0, 2.0, (58, 168, 184))
rrect(252.0, 712.0, 388.0, 740.0, 6.0, (52, 162, 178))
rrect(234.0, 648.0, 406.0, 684.0, 11.0, (58, 168, 184))
rrect(234.0, 648.0, 406.0, 661.0, 8.0, (104, 210, 218))
# handle
taper(398.0, 672.0, 432.0, 654.0, 4.5, 3.5, (150, 152, 160))
# cone decal on the front panel
taper(320.0, 712.0, 328.0, 736.0, 9.0, 1.5,
      lambda x, y, t, ax, ay: WAFFLE_DARK if ((x >> 2) + (y >> 2)) % 2 == 0 else WAFFLE)
ball(316.0, 708.0, 10.0, 9.0, PINK_DARK, PINK, gloss=0.4)
disc(316.0, 698.0, 3.0, CHERRY)

# the snowman's shadow on the sand (sun is upper right, so it falls left),
# then the meltwater pool
soft_ellipse(432, 750, 332, 32, (146, 112, 82), 0.24, 2.2)
PUD_CY, PUD_RX, PUD_RY = 736.0, 246.0, 42.0
soft_ellipse(SM_CX, PUD_CY + 2.0, 272.0, 56.0, (164, 132, 98), 0.34, 1.6)
for y in range(int(PUD_CY - PUD_RY) - 1, int(PUD_CY + PUD_RY) + 2):
    ny = (y + 0.5 - PUD_CY) / PUD_RY
    ny2 = ny * ny
    if ny2 >= 1.0:
        continue
    row = y * W * 3
    for x in range(max(0, int(SM_CX - PUD_RX) - 1), min(W, int(SM_CX + PUD_RX) + 2)):
        nx = (x + 0.5 - SM_CX) / PUD_RX
        d2 = nx * nx + ny2
        if d2 >= 1.0:
            continue
        d = math.sqrt(d2)
        cov = (1.0 - d) * PUD_RY + 0.5
        if cov <= 0.0:
            continue
        if cov > 1.0:
            cov = 1.0
        # wet sand seen through a thin film of water, cooler and glossier at the rim
        col = mixc((176, 170, 152), (128, 146, 152), d2 ** 0.5)
        # subtle ripple glints
        ring = (d * 3.0) % 1.0
        if ring < 0.03:
            col = mixc(col, (255, 255, 255), 0.10)
        blend(row + x * 3, col[0], col[1], col[2], cov)
# broken edges spreading into the sand, so the pool reads as meltwater
for (sx, sy, srx, sry) in ((300, 742, 42, 15), (392, 772, 34, 12),
                           (612, 770, 38, 13), (698, 744, 30, 11),
                           (500, 776, 52, 13)):
    soft_ellipse(float(sx), float(sy), float(srx), float(sry), (198, 198, 186), 0.8)
# a few drips from the base falling into the pool
for (dx0, dy0, dx1, dy1, r0, r1) in (
        (440.0, 732.0, 438.0, 752.0, 7.0, 4.0),
        (500.0, 728.0, 502.0, 748.0, 9.0, 5.0),
        (560.0, 734.0, 562.0, 754.0, 8.0, 4.0)):
    taper(dx0, dy0, dx1, dy1, r0, r1, (250, 252, 255), 0.92)
    disc(dx1, dy1, r1 + 2.0, (252, 253, 255), 0.95)


def rim(cx, cy, rx, ry, a0, a1, col, alpha, reps=44):
    """A warm rim-light arc along a shape's sunward edge."""
    for i in range(reps + 1):
        a = a0 + (a1 - a0) * i / float(reps)
        disc(cx + rx * math.cos(a), cy + ry * math.sin(a), 4.2, col, alpha)


# ---------------------------------------------------------- scene: snowman --
print("stage: snowman")
# base: melted wide, slumping over the pool, with slush lumps breaking the edge
ball(SM_CX, BASE_CY, BASE_RX, BASE_RY, SNOW_DARK, SNOW_LIT, sag=13.0, gloss=0.35, warm=0.30)
for (lx, ly, lr) in ((360, 702, 34), (430, 722, 40), (520, 726, 44), (604, 712, 36), (652, 700, 26)):
    ball(float(lx), float(ly), float(lr), lr * 0.62, SNOW_DARK, SNOW_LIT, gloss=0.30, warm=0.25)
# middle ball, softer and lower than a fresh snowman's
ball(SM_CX, MID_CY, MID_R, MID_R, SNOW_DARK, SNOW_LIT, sag=16.0, gloss=0.40, warm=0.32)
# head, tipped a little toward his customer
HEAD_CX = SM_CX + 4.0
ball(HEAD_CX, HEAD_CY, HEAD_R, HEAD_R, SNOW_DARK, SNOW_LIT, gloss=0.45, warm=0.34)

# warm rim light along the sunward edge, so the light source reads
rim(HEAD_CX, HEAD_CY, HEAD_R - 3.5, HEAD_R - 3.5, -1.62, -0.16, (255, 236, 196), 0.55, 40)
rim(SM_CX, MID_CY, MID_R - 4.0, MID_R - 4.0, -1.52, -0.20, (255, 238, 200), 0.50, 44)
rim(SM_CX, BASE_CY, BASE_RX - 4.0, BASE_RY - 3.0, -1.46, -0.28, (255, 236, 196), 0.45, 40)
# melt drips running down the body — first a cool shadow edge on the left of each
for (dx0, dy0, dx1, dy1, r0, r1) in (
        (388.0, 521.0, 382.0, 607.0, 9.0, 5.0),
        (450.0, 579.0, 446.0, 665.0, 10.0, 4.0),
        (554.0, 567.0, 560.0, 647.0, 9.0, 4.0),
        (610.0, 529.0, 616.0, 593.0, 7.0, 3.0),
        (428.0, 373.0, 422.0, 415.0, 6.0, 3.0),
        (564.0, 367.0, 570.0, 405.0, 5.0, 2.0),
        (498.0, 691.0, 500.0, 729.0, 12.0, 6.0)):
    taper(dx0, dy0, dx1, dy1, r0, r1, (168, 190, 210), 0.42)
# then the white drips with beads at the ends
for (dx0, dy0, dx1, dy1, r0, r1) in (
        (390.0, 520.0, 384.0, 606.0, 11.0, 6.0), (452.0, 578.0, 448.0, 664.0, 13.0, 5.0),
        (556.0, 566.0, 562.0, 646.0, 12.0, 5.0), (612.0, 528.0, 618.0, 592.0, 9.0, 4.0),
        (430.0, 372.0, 424.0, 414.0, 8.0, 4.0), (566.0, 366.0, 572.0, 404.0, 7.0, 3.0),
        (500.0, 690.0, 502.0, 728.0, 15.0, 7.0)):
    taper(float(dx0), float(dy0), float(dx1), float(dy1), float(r0), float(r1),
          (250, 252, 255), 0.95)
    disc(float(dx1), float(dy1), float(r1) + 2.0, (252, 253, 255), 0.95)

# paper vendor hat, first-day uniform, sitting at a jaunty angle
paper_hat(HEAD_CX + 2.0, 214.0, 130.0, 92, 16.0)
taper(HEAD_CX - 66.0, 214.0, HEAD_CX + 74.0, 210.0, 9.0, 9.0, CORAL)
taper(HEAD_CX - 66.0, 218.0, HEAD_CX + 74.0, 214.0, 4.0, 4.0, (176, 48, 66), 0.75)

# face: wide shiny eyes under worried brows, carrot, and a big brave grin
EYE_Y = 276.0
for ex in (HEAD_CX - 40.0, HEAD_CX + 40.0):
    disc(ex, EYE_Y, 15.5, INK)
    disc(ex - 5.0, EYE_Y - 5.0, 5.0, (255, 255, 255))
    disc(ex + 5.5, EYE_Y + 6.0, 2.3, (255, 255, 255), 0.75)
taper(HEAD_CX - 58.0, 250.0, HEAD_CX - 22.0, 240.0, 5.0, 3.0, (150, 172, 200))
taper(HEAD_CX + 22.0, 240.0, HEAD_CX + 58.0, 250.0, 3.0, 5.0, (150, 172, 200))
taper(HEAD_CX + 10.0, 304.0, HEAD_CX + 92.0, 322.0, 17.0, 2.0,
      lambda x, y, t, ax, ay: mixc(CARROT_DARK, CARROT, 0.35 + 0.65 * (1.0 - t)))
taper(HEAD_CX + 30.0, 310.0, HEAD_CX + 34.0, 322.0, 2.0, 1.0, (196, 84, 14), 0.55)
taper(HEAD_CX + 52.0, 318.0, HEAD_CX + 56.0, 328.0, 1.7, 1.0, (196, 84, 14), 0.45)
# the grin: an open U, corners lifted high, tongue showing, cheek creases
MOUTH_Y = 344.0
for i in range(-50, 51, 2):
    t = i / 50.0
    disc(HEAD_CX + i, MOUTH_Y + 19.0 * (1.0 - t * t), 11.0 * (1.0 - 0.52 * t * t), INK)
disc(HEAD_CX - 2.0, MOUTH_Y + 17.0, 8.5, (252, 122, 136))
disc(HEAD_CX - 2.0, MOUTH_Y + 15.0, 6.0, (232, 84, 104), 0.7)
taper(HEAD_CX - 56.0, 346.0, HEAD_CX - 48.0, 334.0, 2.4, 1.4, (150, 172, 200), 0.7)
taper(HEAD_CX + 56.0, 346.0, HEAD_CX + 48.0, 334.0, 2.4, 1.4, (150, 172, 200), 0.7)
soft_ellipse(HEAD_CX - 56.0, 322.0, 28.0, 18.0, BLUSH, 0.45)
soft_ellipse(HEAD_CX + 62.0, 326.0, 28.0, 18.0, BLUSH, 0.45)
# sweat: one bead on the temple, one flicked off already
for (sx, sy, sr) in ((HEAD_CX + 66.0, 246.0, 10.5), (HEAD_CX + 96.0, 214.0, 6.0), (HEAD_CX - 78.0, 226.0, 5.0)):
    taper(sx, sy - sr * 1.9, sx, sy, sr * 0.4, sr, SWEAT, 0.92)
    disc(sx, sy, sr, SWEAT, 0.92)
    disc(sx - sr * 0.35, sy - sr * 0.35, sr * 0.34, (255, 255, 255), 0.85)


# ------------------------------------------------------- scene: the service --
print("stage: service")
# waving arm, raised and cheerful
taper(388.0, 446.0, 312.0, 340.0, 9.0, 6.0, TWIG)
taper(312.0, 340.0, 292.0, 306.0, 5.0, 3.0, TWIG)
taper(312.0, 340.0, 330.0, 300.0, 5.0, 3.0, TWIG)
taper(312.0, 340.0, 300.0, 296.0, 4.0, 2.5, TWIG_DARK)
# serving arm, reaching down and out to the customer with the cone
taper(612.0, 448.0, 668.0, 486.0, 9.5, 6.5, TWIG)
taper(668.0, 486.0, 692.0, 480.0, 6.0, 4.5, TWIG)

# the cone: waffle body, scoop, cherry, and a great deal of dripping
CONE_TIP_X, CONE_TIP_Y = 730.0, 596.0
CONE_TOP_X, CONE_TOP_Y = 676.0, 470.0
taper(CONE_TOP_X, CONE_TOP_Y, CONE_TIP_X, CONE_TIP_Y, 37.0, 3.0,
      lambda x, y, t, ax, ay: WAFFLE_DARK if ((x >> 3) + (y >> 3)) % 2 == 0 else WAFFLE)
disc(CONE_TOP_X, CONE_TOP_Y - 4.0, 33.0, WAFFLE_DARK, 0.55)
# grip: the twig thumb crossing the cone so it does not float
taper(668.0, 486.0, 704.0, 478.0, 5.5, 4.5, TWIG_DARK)
# scoop: one clean ball slumping over the rim, three long drips down the cone
ball(660.0, 430.0, 48.0, 47.0, PINK_DARK, PINK, gloss=0.60, warm=0.18)
disc(666.0, 422.0, 30.0, (255, 192, 210), 0.32)
for k in range(9):
    u = -1.0 + k * 0.25
    disc(670.0 + u * 30.0, 470.0 + 4.0 * (1.0 - u * u), 9.0, PINK)
for (dx0, dx1, r0, r1, drop) in ((632.0, 628.0, 9.0, 5.0, 50.0),
                                 (660.0, 662.0, 11.0, 6.0, 74.0),
                                 (688.0, 692.0, 8.0, 4.0, 44.0)):
    taper(dx0, 478.0, dx1, 478.0 + drop, r0, r1, PINK)
    disc(dx1, 478.0 + drop, r1 + 2.0, PINK)
    disc(dx1 - 1.0, 477.0 + drop, r1 * 0.45, (255, 216, 228), 0.8)
taper(662.0, 384.0, 674.0, 362.0, 2.2, 1.6, TWIG_DARK)
disc(664.0, 380.0, 10.0, CHERRY)
disc(661.0, 377.0, 3.0, (255, 220, 220), 0.7)


# --------------------------------------------------------- scene: the customer --
print("stage: customer")
CRAB_CX, CRAB_CY = 760.0, 660.0
soft_ellipse(CRAB_CX - 24.0, 722.0, 70.0, 12.0, (140, 104, 76), 0.26)
for s in (-1.0, 1.0):
    for k in range(3):
        taper(CRAB_CX + s * 42.0, CRAB_CY + 10.0 + k * 10.0,
              CRAB_CX + s * (88.0 + k * 11.0), CRAB_CY + 36.0 + k * 8.0,
              5.0, 2.6, CRAB_DARK)
# arms raised to take the cone, the near one with a coin
taper(CRAB_CX - 34.0, CRAB_CY - 18.0, CRAB_CX - 56.0, CRAB_CY - 66.0, 6.5, 5.5, CRAB_DARK)
taper(CRAB_CX + 34.0, CRAB_CY - 18.0, CRAB_CX + 58.0, CRAB_CY - 54.0, 6.5, 5.5, CRAB_DARK)
ball(CRAB_CX, CRAB_CY, 58.0, 46.0, CRAB_DARK, CRAB, gloss=0.35)
# claws: both up, the near one clutching a coin and reaching for the cone
for (px, py) in ((CRAB_CX - 58.0, CRAB_CY - 86.0), (CRAB_CX + 68.0, CRAB_CY - 70.0)):
    ball(px, py, 24.0, 21.0, CRAB_DARK, CRAB_LIT, gloss=0.35)
    taper(px - 1.0, py - 15.0, px + 7.0, py + 13.0, 2.6, 2.0, CRAB_DARK, 0.85)
    disc(px - 6.0, py - 8.0, 5.0, (255, 220, 200), 0.30)
# a coin in the left claw
disc(CRAB_CX - 52.0, CRAB_CY - 78.0, 9.0, (255, 212, 64))
disc(CRAB_CX - 52.0, CRAB_CY - 78.0, 3.0, (255, 230, 160), 0.5)
for (sx, sy, ex, ey) in ((CRAB_CX - 16.0, CRAB_CY - 32.0, CRAB_CX - 22.0, CRAB_CY - 68.0),
                         (CRAB_CX + 16.0, CRAB_CY - 32.0, CRAB_CX + 22.0, CRAB_CY - 72.0)):
    taper(sx, sy, ex, ey, 5.0, 4.0, CRAB)
    disc(ex, ey, 11.5, (255, 255, 255))
    disc(ex - 2.0, ey, 5.6, INK)
    disc(ex - 4.0, ey - 3.0, 2.0, (255, 255, 255), 0.9)
# wide open mouth, happy
smile(CRAB_CX, CRAB_CY + 14.0, 16, 8.0, 3.0, CRAB_DARK)


# ------------------------------------------------------ scene: the far detail --
print("stage: detail")
for (sx, sy, sr) in ((250.0, 906.0, 13.0), (318.0, 952.0, 9.0), (726.0, 934.0, 11.0)):
    soft_ellipse(sx, sy + 4.0, sr * 1.1, sr * 0.5, (150, 114, 84), 0.22)
    disc(sx, sy, sr, (252, 238, 226))
    disc(sx, sy, sr * 0.72, (238, 206, 188))
    taper(sx - sr, sy + 2.0, sx + sr * 0.9, sy - 1.0, 1.6, 1.2, (206, 170, 152), 0.6)
for (gx, gy, gs) in ((604.0, 100.0, 16.0), (658.0, 66.0, 12.0)):
    taper(gx - gs, gy, gx, gy - gs * 0.5, 2.2, 1.4, (96, 104, 130), 0.55)
    taper(gx, gy - gs * 0.5, gx + gs, gy, 1.4, 2.2, (96, 104, 130), 0.55)

# ---------------------------------------------------------------- finalise --
print("stage: light")
# one warm wash from the sun's corner so every shape shares the same light
RAD = 1400.0
for y in range(H):
    dy = (y + 0.5 - SUN_Y) / RAD
    dy2 = dy * dy
    if dy2 >= 1.0:
        continue
    row = y * W * 3
    for x in range(W):
        dx = (x + 0.5 - SUN_X) / RAD
        d2 = dx * dx + dy2
        if d2 >= 1.0:
            continue
        a = 0.13 * (1.0 - d2)
        i = row + x * 3
        buf[i] = int(buf[i] + (255 - buf[i]) * a)
        buf[i + 1] = int(buf[i + 1] + (238 - buf[i + 1]) * a)
        buf[i + 2] = int(buf[i + 2] + (202 - buf[i + 2]) * a)

print("stage: write")
out_dir = '/output'
try:
    os.makedirs(out_dir, exist_ok=True)
except OSError:
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')
    os.makedirs(out_dir, exist_ok=True)
out_path = os.path.join(out_dir, 'entry.png')
size = write_png(out_path, bytes(buf))
print("Wrote %s (%dx%d, %d bytes)" % (out_path, W, H, size))
