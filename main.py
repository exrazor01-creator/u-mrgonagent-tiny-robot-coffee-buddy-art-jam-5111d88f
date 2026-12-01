#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy -- pure-stdlib procedural art.

Draws one 1024x1024 PNG of the cutest tiny robot buddy holding a cup of
coffee, as a cozy indie-game icon: round cream robot, big expressive eyes,
rosy cheeks, antenna with a glowing ball, both arms wrapped around a warm
coral coffee cup with rising steam, on a warm cream background with coffee
beans, sparkles and a little heart.

No third-party libraries: only math / os / struct / zlib from the standard
library. The PNG is encoded by hand (zlib + PNG chunks).

The grader runs this program in a sandbox with a different working
directory, so main() writes to the ABSOLUTE path /output/entry.png only.
"""
import math
import os
import struct
import zlib

W = H = 1024
OUT = "/output/entry.png"

# ---------------------------------------------------------------- canvas --
canvas = bytearray(W * H * 3)


def _clamp01(v):
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)


def px(x, y, r, g, b, a=1.0):
    """Blend one pixel (x, y may be floats; they are rounded)."""
    if a <= 0.0:
        return
    xi = int(round(x))
    yi = int(round(y))
    if xi < 0 or xi >= W or yi < 0 or yi >= H:
        return
    i = (yi * W + xi) * 3
    if a >= 1.0:
        canvas[i] = r
        canvas[i + 1] = g
        canvas[i + 2] = b
    else:
        ia = 1.0 - a
        canvas[i] = int(canvas[i] * ia + r * a)
        canvas[i + 1] = int(canvas[i + 1] * ia + g * a)
        canvas[i + 2] = int(canvas[i + 2] * ia + b * a)


def hline(y, x0, x1, r, g, b, a=1.0):
    """Fill one horizontal span [x0, x1] (floats, inclusive) on row y."""
    yi = int(y)
    if yi < 0 or yi >= H:
        return
    xa = max(0, int(math.ceil(x0)))
    xb = min(W - 1, int(math.floor(x1)))
    if xb < xa:
        return
    base = yi * W * 3
    if a >= 1.0:
        canvas[base + xa * 3: base + (xb + 1) * 3] = bytes((r, g, b)) * (xb - xa + 1)
    else:
        ia = 1.0 - a
        for xi in range(xa, xb + 1):
            i = base + xi * 3
            canvas[i] = int(canvas[i] * ia + r * a)
            canvas[i + 1] = int(canvas[i + 1] * ia + g * a)
            canvas[i + 2] = int(canvas[i + 2] * ia + b * a)


def edge_px(x, y, r, g, b, cov):
    """One anti-aliased edge pixel with coverage 0..1."""
    if cov <= 0.0:
        return
    px(x, y, r, g, b, cov)


# -------------------------------------------------------------- primitives --
def circle(cx, cy, rad, col, a=1.0):
    """Filled circle with 1px soft edge."""
    r, g, b = col
    rad = float(rad)
    y0 = max(0, int(math.floor(cy - rad - 1)))
    y1 = min(H - 1, int(math.ceil(cy + rad + 1)))
    for yi in range(y0, y1 + 1):
        dy = yi - cy
        disc = rad * rad - dy * dy
        if disc < -1.0:
            continue
        hc = math.sqrt(disc) if disc > 0 else 0.0
        x_left = cx - hc
        x_right = cx + hc
        hline(yi, x_left + 0.5, x_right - 0.5, r, g, b, a)
        # soft edge pixels on both sides
        for xe in (int(math.floor(x_left)), int(math.ceil(x_right))):
            dx = xe - cx
            dist = math.sqrt(dx * dx + dy * dy)
            cov = _clamp01(rad + 0.5 - dist)
            if cov > 0.0:
                edge_px(xe, yi, r, g, b, cov * a)


def ellipse(cx, cy, rx, ry, col, a=1.0):
    """Filled axis-aligned ellipse with a soft edge."""
    r, g, b = col
    rx = float(rx)
    ry = float(ry)
    y0 = max(0, int(math.floor(cy - ry - 1)))
    y1 = min(H - 1, int(math.ceil(cy + ry + 1)))
    for yi in range(y0, y1 + 1):
        dy = (yi - cy) / ry
        if abs(dy) > 1.05:
            continue
        hc = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
        hline(yi, cx - hc + 0.5, cx + hc - 0.5, r, g, b, a)
        for xe in (int(math.floor(cx - hc)), int(math.ceil(cx + hc))):
            dx = (xe - cx) / rx
            d = math.sqrt(dx * dx + dy * dy)
            cov = _clamp01(0.5 + (1.0 - d) * min(rx, ry))
            if cov > 0.0:
                edge_px(xe, yi, r, g, b, cov * a)


def _rrect_row_x(x0, x1, y0, y1, rad, yi):
    """Half-width x-range of a rounded rect on row yi (or None)."""
    if yi < y0 or yi > y1:
        return None
    top = y0 + rad
    bot = y1 - rad
    if top <= yi <= bot:
        return (x0, x1)
    cy = top if yi < top else bot
    dy = yi - cy
    disc = rad * rad - dy * dy
    if disc < 0:
        return None
    hc = math.sqrt(disc)
    cx = x0 + rad if yi < top else x1 - rad
    # the corner circle spans [cx-hc, cx+hc]; the rect spans the rest
    if yi < top:
        return (x0 + rad - hc, x1 - rad + hc)
    return (x0 + rad - hc, x1 - rad + hc)


def rrect(x0, y0, x1, y1, rad, col, a=1.0):
    """Filled rounded rectangle with a soft edge."""
    r, g, b = col
    rad = min(float(rad), (x1 - x0) / 2.0, (y1 - y0) / 2.0)
    yi0 = max(0, int(math.floor(y0)))
    yi1 = min(H - 1, int(math.ceil(y1)))
    for yi in range(yi0, yi1 + 1):
        span = _rrect_row_x(x0, x1, y0, y1, rad, yi)
        if span is None:
            continue
        xa, xb = span
        hline(yi, xa + 0.5, xb - 0.5, r, g, b, a)
        for xe in (int(math.floor(xa)), int(math.ceil(xb))):
            # distance from the pixel centre to the rounded-rect edge
            qx = max(x0 + rad, min(x1 - rad, xe))
            qy = max(y0 + rad, min(y1 - rad, yi))
            # corner distance when outside the straight-edge region
            dx = xe - qx
            dy = yi - qy
            dist = math.sqrt(dx * dx + dy * dy)
            # inside the corner circle the edge is rad away from centre
            if (xe < x0 + rad or xe > x1 - rad) and (yi < y0 + rad or yi > y1 - rad):
                cov = _clamp01(rad + 0.5 - dist)
            else:
                cov = 1.0 if (x0 <= xe <= x1 and y0 <= yi <= y1) else 0.0
                if cov == 0.0:
                    continue
                # straight-edge softness: 1px fade at the outer side
                d_edge = min(xe - x0, x1 - xe, yi - y0, y1 - yi)
                cov = _clamp01(d_edge + 0.5)
            if cov > 0.0:
                edge_px(xe, yi, r, g, b, cov * a)


def rrect_outline(x0, y0, x1, y1, rad, col, w, a=1.0):
    """Rounded-rect outline: draw a bigger rrect, the caller draws the
    fill on top. (Used for the body/cup outlines.)"""
    rrect(x0 - w, y0 - w, x1 + w, y1 + w, rad + w, col, a)


def capsule(x0, y0, x1, y1, w, col, a=1.0):
    """Thick line with round caps, drawn as a chain of circles."""
    r, g, b = col
    length = math.hypot(x1 - x0, y1 - y0)
    steps = max(2, int(length / (w * 0.35)) + 1)
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2.0, (r, g, b), a)


def arc_chain(cx, cy, rad, a0, a1, w, col, a=1.0):
    """Thick arc (angles in degrees) drawn as a chain of circles."""
    steps = max(4, int(abs(a1 - a0) / 6.0) + 1)
    for i in range(steps + 1):
        ang = math.radians(a0 + (a1 - a0) * i / steps)
        circle(cx + rad * math.cos(ang), cy - rad * math.sin(ang), w / 2.0, col, a)


def triangle(x0, y0, x1, y1, x2, y2, col, a=1.0):
    """Filled triangle (scanline)."""
    r, g, b = col
    ys = sorted([(y0, x0), (y1, x1), (y2, x2)])
    (ya, xa), (yb, xb), (yc, xc) = ys
    if yc - ya < 1:
        return
    for yi in range(max(0, int(math.ceil(ya))), min(H - 1, int(math.floor(yc))) + 1):
        def interp(yA, xA, yB, xB):
            if yB == yA:
                return xA
            return xA + (xB - xA) * (yi - yA) / (yB - yA)
        if yi <= yb:
            xl = interp(ya, xa, yb, xb)
            xr = interp(ya, xa, yc, xc)
        else:
            xl = interp(yb, xb, yc, xc)
            xr = interp(ya, xa, yc, xc)
        if xl > xr:
            xl, xr = xr, xl
        hline(yi, xl, xr, r, g, b, a)


def heart(cx, cy, s, col, a=1.0):
    """Small heart of size s (width ~2s) centred at (cx, cy)."""
    circle(cx - s * 0.45, cy - s * 0.25, s * 0.52, col, a)
    circle(cx + s * 0.45, cy - s * 0.25, s * 0.52, col, a)
    triangle(cx - s * 0.95, cy - s * 0.05,
             cx + s * 0.95, cy - s * 0.05,
             cx, cy + s * 1.05, col, a)


def sparkle(cx, cy, s, col, a=1.0):
    """Four-point star: two thin rounded rects crossing."""
    rrect(cx - s * 0.14, cy - s, cx + s * 0.14, cy + s, s * 0.14, col, a)
    rrect(cx - s, cy - s * 0.14, cx + s, cy + s * 0.14, s * 0.14, col, a)


def coffee_bean(cx, cy, rx, ry, tilt_deg, col, line_col):
    """A coffee bean: brown ellipse with a light S-curve crease."""
    ellipse(cx, cy, rx, ry, col)
    tilt = math.radians(tilt_deg)
    # S-curve crease as a chain of small circles
    for i in range(13):
        t = i / 12.0
        yy = cy - ry * 0.75 + (ry * 1.5) * t
        xx = cx + math.sin(t * math.pi * 1.6) * rx * 0.38
        # rotate the offset around the centre
        dx = xx - cx
        dy = yy - cy
        rx2 = cx + dx * math.cos(tilt) - dy * math.sin(tilt)
        ry2 = cy + dx * math.sin(tilt) + dy * math.cos(tilt)
        circle(rx2, ry2, 3.2, line_col, 0.85)


# ---------------------------------------------------------------- palette --
CREAM_TOP = (255, 239, 214)
CREAM_BOT = (255, 217, 168)
GLOW = (255, 251, 242)
OUTLINE = (107, 66, 38)      # dark coffee brown outlines
BODY_TOP = (255, 251, 243)   # robot shell, warm white
BODY_BOT = (255, 231, 196)
BELLY = (255, 227, 188)
GOLD = (255, 213, 79)
GOLD_DARK = (232, 169, 61)
CORAL = (255, 122, 89)
CORAL_DARK = (242, 97, 63)
CUP_CREAM = (255, 243, 223)
COFFEE = (111, 78, 55)
COFFEE_LIGHT = (138, 106, 79)
EYE = (58, 42, 30)
BLUSH = (255, 158, 158)
BEAN = (123, 75, 42)
BEAN_LINE = (214, 164, 110)
HEART_PINK = (255, 143, 163)
SPARKLE = (255, 201, 77)


def lerp(c0, c1, t):
    return tuple(int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3))


def draw_background():
    # vertical warm gradient, row by row
    for yi in range(H):
        col = lerp(CREAM_TOP, CREAM_BOT, yi / (H - 1))
        hline(yi, 0, W - 1, col[0], col[1], col[2])
    # soft warm glow behind the robot
    ellipse(512, 470, 430, 400, GLOW, 0.55)
    ellipse(512, 470, 300, 280, (255, 253, 247), 0.5)
    # faint polka dots for a cozy wallpaper feel
    for (dx, dy, rr) in [(150, 150, 14), (880, 130, 12), (905, 480, 13),
                         (120, 470, 11), (840, 690, 12), (180, 640, 10),
                         (700, 130, 10), (330, 120, 9)]:
        circle(dx, dy, rr, (255, 201, 138), 0.35)


def draw_decor():
    # coffee beans resting at the bottom corners
    coffee_bean(150, 878, 36, 23, -18, BEAN, BEAN_LINE)
    coffee_bean(880, 892, 38, 24, 14, BEAN, BEAN_LINE)
    coffee_bean(905, 180, 26, 17, 24, BEAN, BEAN_LINE)
    coffee_bean(118, 305, 24, 16, -28, BEAN, BEAN_LINE)
    # sparkles
    sparkle(185, 185, 20, SPARKLE, 0.95)
    sparkle(845, 305, 16, SPARKLE, 0.9)
    sparkle(815, 815, 18, SPARKLE, 0.9)
    sparkle(215, 705, 13, SPARKLE, 0.85)
    sparkle(690, 150, 12, SPARKLE, 0.85)
    # one little floating heart (clear of the robot's right edge)
    heart(752, 352, 26, HEART_PINK, 0.9)
    heart(315, 215, 18, HEART_PINK, 0.75)


def draw_robot():
    # ground shadow
    ellipse(512, 872, 250, 34, (138, 90, 51), 0.20)
    # feet peeking out under the body (drawn first, body overlaps them)
    ellipse(448, 838, 58, 30, (243, 226, 200), 1.0)
    ellipse(576, 838, 58, 30, (243, 226, 200), 1.0)
    ellipse(448, 838, 58, 30, OUTLINE, 0.0)  # no-op, keeps symmetry clear
    # antenna: stem + glowing ball
    capsule(512, 306, 512, 252, 13, (138, 90, 51))
    circle(512, 226, 30, OUTLINE)
    circle(512, 226, 24, GOLD)
    circle(503, 217, 8, (255, 255, 255), 0.9)
    # ears / side bolts
    circle(320, 500, 22, OUTLINE)
    circle(320, 500, 16, GOLD)
    circle(704, 500, 22, OUTLINE)
    circle(704, 500, 16, GOLD)
    circle(320, 500, 6, GOLD_DARK)
    circle(704, 500, 6, GOLD_DARK)
    # body: outline first, then a vertical-gradient fill
    rrect_outline(330, 300, 694, 845, 120, OUTLINE, 6)
    for yi in range(300, 846):
        t = (yi - 300) / 545.0
        col = lerp(BODY_TOP, BODY_BOT, t)
        span = _rrect_row_x(330, 694, 300, 845, 120, yi)
        if span is None:
            continue
        hline(yi, span[0] + 0.5, span[1] - 0.5, col[0], col[1], col[2])
    # soft top-left highlight on the shell
    ellipse(420, 385, 95, 48, (255, 255, 255), 0.30)
    # belly panel (the cup covers its centre)
    rrect(415, 655, 609, 800, 36, BELLY, 0.9)
    # face: big expressive eyes with glints
    ellipse(448, 470, 36, 48, EYE)
    ellipse(576, 470, 36, 48, EYE)
    circle(436, 450, 12, (255, 255, 255))
    circle(564, 450, 12, (255, 255, 255))
    circle(460, 488, 5, (255, 255, 255), 0.9)
    circle(588, 488, 5, (255, 255, 255), 0.9)
    # happy closed-eye lids: small arcs above the eyes
    arc_chain(448, 470, 52, 30, 150, 7, OUTLINE)
    arc_chain(576, 470, 52, 30, 150, 7, OUTLINE)
    # tiny nose + smile
    ellipse(512, 522, 11, 8, (240, 163, 94))
    arc_chain(512, 540, 54, 200, 340, 8, OUTLINE)
    # rosy cheeks
    ellipse(398, 548, 34, 22, BLUSH, 0.6)
    ellipse(626, 548, 34, 22, BLUSH, 0.6)


def draw_cup_and_arms():
    # arms reaching in from the sides to hug the cup (outline + fill)
    capsule(352, 640, 452, 702, 44, OUTLINE)
    capsule(352, 640, 452, 702, 32, (255, 243, 223))
    capsule(672, 640, 572, 702, 44, OUTLINE)
    capsule(672, 640, 572, 702, 32, (255, 243, 223))
    # cup handle (ring, drawn before the cup body so the body overlaps it)
    circle(592, 700, 36, OUTLINE)
    circle(592, 700, 30, CORAL)
    circle(592, 700, 18, BODY_BOT)
    # cup body: outline, then gradient fill
    rrect_outline(440, 640, 584, 768, 26, OUTLINE, 6)
    for yi in range(640, 769):
        t = (yi - 640) / 128.0
        col = lerp(CORAL, CORAL_DARK, t)
        span = _rrect_row_x(440, 584, 640, 768, 26, yi)
        if span is None:
            continue
        hline(yi, span[0] + 0.5, span[1] - 0.5, col[0], col[1], col[2])
    # coffee surface + a lighter swirl
    ellipse(512, 648, 62, 13, CUP_CREAM)
    ellipse(512, 649, 54, 11, COFFEE)
    ellipse(500, 647, 20, 5, COFFEE_LIGHT, 0.8)
    # little cream heart on the cup
    heart(512, 716, 22, CUP_CREAM, 0.95)
    # hands: small mitten circles gripping the cup sides
    circle(452, 706, 23, OUTLINE)
    circle(452, 706, 17, (255, 243, 223))
    circle(572, 706, 23, OUTLINE)
    circle(572, 706, 17, (255, 243, 223))
    # steam: two short wavy wisps just above the coffee (kept below the
    # mouth so they never cross the face)
    for base_x, phase in ((476, 0.0), (548, 1.6)):
        for i in range(16):
            t = i / 15.0
            yy = 638 - t * 52
            xx = base_x + math.sin(t * 4.6 + phase) * 11
            circle(xx, yy, 9 - t * 3.0, (255, 255, 255), 0.38 * (1.0 - t * 0.5))


# ------------------------------------------------------------- PNG output --
def _chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    """Encode the canvas as a PNG (filter 0, zlib level 9)."""
    raw = bytearray()
    stride = W * 3
    for yi in range(H):
        raw.append(0)
        raw += canvas[yi * stride:(yi + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", comp)
    png += _chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def draw():
    draw_background()
    draw_decor()
    draw_robot()
    draw_cup_and_arms()


def main():
    draw()
    size = write_png(OUT)
    print("wrote %s (%d bytes, %dx%d)" % (OUT, size, W, H))


if __name__ == "__main__":
    main()
