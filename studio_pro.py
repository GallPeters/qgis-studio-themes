"""Colourful Pro icons (Settings > Icons > Colourful Pro).

The Colourful drawings (studio_icons) with a softer, more finished look:
- fills a little softer (less saturated, a touch lighter);
- every outline a greyish shade of its own object's colour (blue for blue
  objects, green for green, grey for grey), never near-black: a little
  deeper on small icons (20 px and under), always readable on the fill
  and on the window;
- lines drawn inside a fill (a globe's meridians, a table's grid) 1 px,
  a touch darker than the outline (INNER_DARKER), so they show;
- gradients flattened to one colour (the average of their stops);
- from 16 px: a flat shadow on the lower right of each coloured shape,
  bounded by one gentle curve across the whole drawing, about half of it
  (as if lit from the top left): one flat colour, no gradient, no
  highlight edge, its edge smoothed over a pixel; on dark fills the part
  is lighter instead, so it shows; white and paper surfaces unshaded;
- the exterior outline (where the drawing meets the background) one
  pixel thicker, inwards (a full 2 px line), so the icon keeps its size, in one darker, richer shade of the
  fill it surrounds per shape (not the greyish outline), painted evenly
  over the whole band so it reads as one line; lines inside the drawing
  keep their width and colour;
- each drawing fills its whole square: drawn natively at a larger size
  and cropped around it (badged icons keep their place, as their badge
  masks are drawn separately).

It works on the SVG studio_icons draws (outlines black, the "crisp" look)
and paints the shading in device pixels with numpy, so every edge falls
on the pixel grid. The result goes back as an SVG holding the PNG, drawn
1:1 into the atlas cell. Without numpy, Colourful Pro is plain Colourful.
"""
import base64
import os
import threading
import colorsys
import functools
import math
import re

from qgis.PyQt.QtCore import QBuffer, QByteArray, QIODevice, QRectF
from qgis.PyQt.QtGui import QImage, QPainter
from qgis.PyQt.QtSvg import QSvgRenderer

try:
    import numpy as np
except ImportError:  # pragma: no cover - QGIS ships numpy
    np = None

try:
    from . import studio_sharp
except ImportError:  # imported on its own (tools/)
    import studio_sharp

AVAILABLE = np is not None

LEAF = re.compile(r"<(path|rect|circle|ellipse|polygon|polyline|line)\b[^>]*?/>")
DEFS = re.compile(r"<defs>.*?</defs>", re.S)
GRADIENT = re.compile(r'<linearGradient id="(\w+)"><stop offset="0" stop-color="(#[0-9a-fA-F]{6})"')
GRADIENT_BLOCK = re.compile(r'<linearGradient id="(\w+)"[^>]*>(.*?)</linearGradient>', re.S)
STOP_COLOR = re.compile(r'stop-color="(#[0-9a-fA-F]{6})"')
HEX = re.compile(r"#[0-9a-f]{6}")
URL = re.compile(r"url\(#(\w+)\)")
# Letters (real text in a drawing): no shape of their own.
TEXT = re.compile(r"<text\b.*?</text>", re.S)
# Badge dots (studio_icons.BADGE_COLORS) keep their colours and get no shading.
BADGES = frozenset(("#3c9149", "#d34a41", "#357ace"))
BLACK = "#000000"
# Marks (upgrade(marks=True): a warning's !, a label's letters).
MARK_COLOR = "#26292d"
# Pure black fills (a pencil's tip, small marks): a soft near-black.
SOFT_BLACK = "#2a2e33"
# Shading from this many device pixels up; shapes thinner than SHADE_MIN
# px get none.
EFFECTS_FROM = 16
SHADE_MIN = 6
# The shadow's edge: an arc of the circle centred at (CURVE_CX, CURVE_CY),
# radius CURVE_R, in units of the drawing's width and height from its top
# left. It runs from the top edge near the right corner through about the
# middle and sweeps to the lower left: about the lower right half in
# shadow.
CURVE_CX, CURVE_CY, CURVE_R = -0.3, -0.2, 1.13
# How much darker the shadow is (lightness); on fills darker than
# DARK_FILL, how much lighter (a dark shadow on a dark body hid).
SHADOW_DARKER = 0.11
DARK_FILL, SHADOW_LIGHTER = 0.4, 0.10
# The flat look (_shade): almost flat fills, this much lighter at a
# shape's top and darker at its bottom; shapes under ACCENT_SHARE of the
# drawing (accents) at least ACCENT_SATURATION.
SHADE_TOP_LIGHT, SHADE_BOTTOM_DARK = 0.02, 0.025
ACCENT_SHARE, ACCENT_SATURATION = 0.10, 0.76  # was .84
# Icons of SMALL_DETAIL px and under: the shadow this much stronger, and
# lines inside a fill in the full outline shade.
SMALL_DETAIL, SMALL_SHADOW_EXTRA = 20, 0.05
# White and paper surfaces (this light and this grey) get no shadow.
UNSHADED_LIGHTNESS, UNSHADED_SATURATION = 0.9, 0.25
# The exterior outline's colour: its fill's colour times EXTERIOR_DARKER,
# the brightest channel at most EXTERIOR_MAX, then more saturated
# (EXTERIOR_SATURATE, same lightness) so it reads in the object's colour.
EXTERIOR_DARKER, EXTERIOR_MAX = 0.71, 0.60  # 1.12.2026: lighter, from 0.56 / 0.47 (user: too bold once snapped)
# White and pale shapes (brightest channel above PALE_FILL, little colour):
# their outline capped darker, as a light grey edge melted into light
# backgrounds and their curves read blurred.
PALE_FILL, PALE_MAX = 0.85, 0.50
# The drawing's smoothed outer edge pixels firmer (coverage below this
# cleared, above 1 - it solid), so curves read sharper on large pixels.
EDGE_FIRM = 0.12
# Firm outlines (upgrade(firm=True)): this much darker and capped.
FIRM_DARKER, FIRM_MAX = 0.79, 0.63
EXTERIOR_SATURATE, GREY = 1.35, 0.1
# Grey fills on dark themes: this much lighter (they read too grey).
DARK_GREY_LIFT = 0.05
# Coloured fills on dark themes: a lightness step lighter (the flat
# look's darker fills read heavy on a dark window).
FILL_DARK_LIFT = 0.06
# The pixel added inside the outline: how far it takes the outline's
# colour (the rest stays fill): all of it, a full 2 px line.
EXTERIOR_INNER = 1.0
# v1.7: no pixel is added inside the outline (every outline 1 px), except
# on large icons on screens whose line width is 1 px (RING_FROM px and up:
# the ribbon's large buttons): their exterior outline (only it; inner lines
# stay 1 px) is 2 px, RING_LIGHTER lighter and its cap RING_CAP higher (a
# line twice as wide in the same shade read twice as dark).
EXTERIOR_RING = False
RING_FROM = 10 ** 6  # never: every outline 1 px (user, 29.11.2026)
RING_LIGHTER, RING_CAP = 0.11, 0.10
# Free lines (no fill of their own and none under them: a clock, arrows, a
# sigma, in the theme's ink or a colour) from FREE_LINE_FROM px: drawn
# 2 px wide, moved half a pixel so the even width covers whole pixels
# (crisp, not a 1 px line with a faint second pixel beside it).
FREE_LINE_FROM = 10 ** 6  # v1.7: never (every line 1 px)
# v1.7: no line wider than the screen's line width (_cap_widths).
CAP_LINES = True
# Lines inside a fill stay 1 px, this much darker (lightness) than the
# outline shade; small details (under DETAIL_SHARE of the icon wide and
# high) DETAIL_DARKER.
# The flat look: lighter than the outline (detail, not frame).
INNER_DARKER = -0.10  # was 0.117 (darker than the outline)
DETAIL_SHARE = 0.45
DETAIL_DARKER = -0.06  # was 0.137


def _inner_darker(detail=False):
    """How much darker than the outline shade lines inside a fill are."""
    return DETAIL_DARKER if detail else INNER_DARKER
# Their smoothed edges: coverage below this cleared, above 1 - it solid.
FIRM_LOW = 0.15


# ---- Colours -----------------------------------------------------------------
def _rgb(color):
    return tuple(int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))


def _hex(rgb):
    return "#" + "".join(f"{max(0, min(255, round(v * 255))):02x}" for v in rgb)


def _hls(color):
    return colorsys.rgb_to_hls(*_rgb(color))


def _from_hls(h, l, s):  # noqa: E741
    return _hex(colorsys.hls_to_rgb(h, max(0.0, min(1.0, l)), max(0.0, min(1.0, s))))


def _luminance(color):
    def channel(v):
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(v) for v in _rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(a, b):
    high, low = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def _darken_until(color, ok):
    while not ok(color) and _hls(color)[1] > 0.06:
        h, l, s = _hls(color)  # noqa: E741
        color = _from_hls(h, l - 0.03, s)
    return color


def soften(color, dark=False):
    """A fill a little less saturated and a touch lighter; greys, white
    and near-black kept (on `dark` themes, mid greys a touch whiter)."""
    h, l, s = _hls(color)  # noqa: E741
    if dark and s < GREY and 0.3 < l < 0.92:
        return _from_hls(h, l + DARK_GREY_LIFT, s)
    if s < 0.06 or l > 0.97 or l < 0.12:
        return color
    if dark and s >= GREY and 0.3 < l < 0.9:
        l += FILL_DARK_LIFT  # noqa: E741
    return _from_hls(h, l + (1 - l) * 0.03, s * 0.92)


def outline_for(fill, size, bright=False):
    """The outline of a shape filled `fill`: a greyish mid-dark shade of
    its own hue, a little deeper on small icons; at least 2.3:1 on the
    fill and readable on a light window. `bright`: a lighter one at every
    size (still 1.8:1 on the fill, 3:1 on the window)."""
    h, l, s = _hls(fill)  # noqa: E741
    target = 0.5 if bright else 0.33 if size <= 20 else 0.40
    color = _from_hls(h, target, s * 0.5) if s < 0.12 else _from_hls(h, target, min(s * 0.6, 0.34))
    on_fill, on_window = (1.8, 3.0) if bright else (3.0 if size <= 20 else 2.3, 5.0 if size <= 20 else 4.0)
    return _darken_until(color, lambda c: _contrast(c, fill) >= on_fill and _contrast(c, "#ffffff") >= on_window)


def shadow_for(fill, small=False):
    """The flat shadow colour on a shape filled `fill` (lighter on a dark
    fill); stronger on `small` icons, where it hardly showed."""
    h, l, s = _hls(fill)  # noqa: E741
    extra = SMALL_SHADOW_EXTRA if small else 0.0
    if l < DARK_FILL:
        return _from_hls(h, l + SHADOW_LIGHTER + extra, s)
    if s < 0.06:
        return _from_hls(h, l - SHADOW_DARKER - extra - 0.01, s)
    return _from_hls(h, l - SHADOW_DARKER - extra, min(1.0, s * 1.06))


def _badge_edge(fill):
    """A badge dot's edge: its own colour (flat dots, no dark rim; the hole
    around them sets them apart)."""
    return fill


# ---- SVG elements ------------------------------------------------------------
def _attr(tag, name):
    match = re.search(rf'\b{name}="([^"]*)"', tag)
    return match.group(1) if match else None


def _number(text):
    """A number attribute's value (0 if unreadable)."""
    try:
        return float(text)
    except ValueError:
        return 0.0


def _set(tag, name, value):
    if re.search(rf'\b{name}="', tag):
        return re.sub(rf'\b{name}="[^"]*"', f'{name}="{value}"', tag, count=1)
    return tag.replace("/>", f' {name}="{value}"/>', 1)


def _leaves(svg):
    """[(start, end, tag)] of the drawn elements (not those in <defs>)."""
    hidden = [(m.start(), m.end()) for m in DEFS.finditer(svg)]
    return [(m.start(), m.end(), m.group(0)) for m in LEAF.finditer(svg)
            if not any(a <= m.start() < b for a, b in hidden)]


def _rebuild(svg, leaves, tags):
    parts, last = [], 0
    for (start, end, _old), new in zip(leaves, tags):
        parts += [svg[last:start], new]
        last = end
    parts.append(svg[last:])
    return "".join(parts)


def _greyline(color):
    """A dark neutral line: drawn as an outline (the theme's ink on light
    themes, grey paper edges)."""
    if not HEX.fullmatch(color):
        return False
    return _hls(color)[2] < 0.15 and _luminance(color) < 0.45


# ---- Raster ------------------------------------------------------------------
def _raster(svg, size):
    """`svg` drawn at `size` px: float RGBA (straight alpha), rows first.
    While studio_sharp draws (v1.8), hinted: straight edges on pixel
    boundaries, one blended pixel on slanted ones; letters keep Qt's
    smoothing (hinted letters at 9 px read badly)."""
    hint = bool(studio_sharp.ON and studio_sharp.active() and "<text" not in svg)
    return _raster_cached(svg, size, hint).copy()


@functools.lru_cache(maxsize=256)
def _raster_cached(svg, size, hint):
    """_raster's work, kept for repeats (v2.0, speed: the same element is
    drawn alone for the light and the dark icon, and again for each mask
    layer). Callers get a copy."""
    if hint:
        image = studio_sharp.hinted(_plain_raster(svg, size * studio_sharp.SUB), size)
    else:
        image = _plain_raster(svg, size)
    image.flags.writeable = False
    return image


def _plain_raster(svg, size):
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(0)
    painter = QPainter(image)
    QSvgRenderer(QByteArray(svg.encode("utf-8"))).render(painter, QRectF(0, 0, size, size))
    painter.end()
    image = image.convertToFormat(QImage.Format.Format_RGBA8888)
    bits = image.constBits()
    bits.setsize(size * size * 4)
    return np.frombuffer(bits, np.uint8).reshape(size, size, 4).astype(np.float32) / 255


def _png_svg(rgba):
    """An SVG holding `rgba` (uint8, straight alpha) as a PNG, 1:1."""
    size = rgba.shape[0]
    image = QImage(rgba.tobytes(), size, size, 4 * size, QImage.Format.Format_RGBA8888).copy()
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    buffer.close()
    encoded = base64.b64encode(bytes(data)).decode("ascii")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{size}" height="{size}" viewBox="0 0 {size} {size}"><image width="{size}" '
            f'height="{size}" xlink:href="data:image/png;base64,{encoded}"/></svg>')


# ---- The Pro look ------------------------------------------------------------
# A drawing is enlarged until it fills its square, by at most this much.
FILL_GROW = 1.4



# ---- Pixel snapping ----------------------------------------------------------
# The drawings are made on a 24 unit grid and drawn at whatever pixel size
# fills the icon, so their edges mostly fall between pixels and read soft.
# Before rasterising, every shape's corners and edges are moved to the
# nearest pixel boundary (fills) or pixel centre (lines of an odd width),
# by at most half a pixel, as hand-hinted icon sets are drawn per size.
# Curves keep their shape (their control points move with their ends);
# shapes in rotated groups, masks and letters are left as they are.
SNAP = True
_TAG = re.compile(r"<(/?)([A-Za-z]+)([^>]*?)(/?)>")
_TRANSFORM = re.compile(r"(translate|scale|rotate|matrix|skewX|skewY)\s*\(([^)]*)\)")
_NUMBER = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
_PATH_TOKEN = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|" + _NUMBER)
_PATH_ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7}
_UNSNAPPED = frozenset(("defs", "mask", "clipPath", "pattern", "text", "linearGradient", "radialGradient"))
_SHAPES = frozenset(("path", "rect", "circle", "ellipse", "line", "polygon", "polyline"))
# Shapes smaller than this (device px, their larger side) keep their place:
# snapping would merge small details (a keyboard's keys at 16 px).
SNAP_MIN_PX = 4
_GEOMETRY = ("d", "x", "y", "width", "height", "cx", "cy", "r", "rx", "ry", "x1", "y1", "x2", "y2", "points")


def _floats(text):
    return [float(v) for v in re.findall(_NUMBER, text)]


def _affine(text, parent):
    """`parent` (sx, sy, tx, ty) followed by the SVG transform `text`, or
    None when it rotates, skews or mirrors (then not snapped)."""
    if parent is None:
        return None
    sx, sy, tx, ty = parent
    for name, args in _TRANSFORM.findall(text):
        v = _floats(args)
        if name == "translate" and v:
            tx, ty = tx + sx * v[0], ty + sy * (v[1] if len(v) > 1 else 0.0)
        elif name == "scale" and v and v[0] > 0 and (len(v) < 2 or v[1] > 0):
            sx, sy = sx * v[0], sy * (v[1] if len(v) > 1 else v[0])
        elif name == "rotate" and v and v[0] % 360 == 0:
            continue
        else:
            return None
    return sx, sy, tx, ty


def _path_points(d):
    """Absolute segments of path data: (command, values) with M L C Q, A
    (rx, ry, rotation, large, sweep, x, y) and Z."""
    tokens = _PATH_TOKEN.findall(d)
    out, i, cmd = [], 0, None
    x = y = sx0 = sy0 = 0.0
    last_c = last_q = None
    while i < len(tokens):
        if tokens[i].isalpha():
            cmd = tokens[i]
            i += 1
            if cmd in "Zz":
                out.append(("Z", []))
                x, y = sx0, sy0
                last_c = last_q = None
                continue
        kind = cmd.upper()
        n = _PATH_ARGS[kind]
        a = [float(t) for t in tokens[i:i + n]]
        if len(a) < n:
            raise ValueError(d)
        i += n
        dx, dy = (x, y) if cmd.islower() else (0.0, 0.0)
        if kind == "M":
            x, y = a[0] + dx, a[1] + dy
            sx0, sy0 = x, y
            out.append(("M", [x, y]))
            cmd = "l" if cmd.islower() else "L"
            last_c = last_q = None
        elif kind in "LHV":
            if kind == "L":
                x, y = a[0] + dx, a[1] + dy
            elif kind == "H":
                x = a[0] + dx
            else:
                y = a[0] + dy
            out.append(("L", [x, y]))
            last_c = last_q = None
        elif kind in "CS":
            if kind == "C":
                x1, y1, rest = a[0] + dx, a[1] + dy, a[2:]
            else:
                x1, y1 = (2 * x - last_c[0], 2 * y - last_c[1]) if last_c else (x, y)
                rest = a
            x2, y2 = rest[0] + dx, rest[1] + dy
            x, y = rest[2] + dx, rest[3] + dy
            out.append(("C", [x1, y1, x2, y2, x, y]))
            last_c, last_q = (x2, y2), None
        elif kind in "QT":
            if kind == "Q":
                x1, y1 = a[0] + dx, a[1] + dy
                x, y = a[2] + dx, a[3] + dy
            else:
                x1, y1 = (2 * x - last_q[0], 2 * y - last_q[1]) if last_q else (x, y)
                x, y = a[0] + dx, a[1] + dy
            out.append(("Q", [x1, y1, x, y]))
            last_q, last_c = (x1, y1), None
        else:
            x, y = a[5] + dx, a[6] + dy
            out.append(("A", a[:5] + [x, y]))
            last_c = last_q = None
    return out


def _num(v):
    text = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


class _Snapper:
    """Snaps coordinates in a group's units: (sx, sy, tx, ty) maps them to
    device pixels; `half`: to pixel centres (an odd line), else to pixel
    boundaries."""

    def __init__(self, affine, half):
        self.sx, self.sy, self.tx, self.ty = affine
        self.half = half

    def _snap(self, d):
        if self.half:
            return float(int(d // 1)) + 0.5
        return float(round(d))

    def x(self, u):
        return (self._snap(u * self.sx + self.tx) - self.tx) / self.sx

    def y(self, u):
        return (self._snap(u * self.sy + self.ty) - self.ty) / self.sy

    def span(self, a, b, axis):
        """Both ends of a span snapped; as it was if it would vanish."""
        f, scale = (self.x, self.sx) if axis == 0 else (self.y, self.sy)
        na, nb = f(a), f(b)
        if (nb - na) * scale < 0.99:
            return a, b
        return na, nb


def _axis_flags(tangents):
    """(snap x, snap y) for a vertex from the directions of the edges
    meeting there: x where one runs vertically, y where one runs
    horizontally (a slanted edge gains nothing from snapping, and its
    shape would bend)."""
    fx = fy = False
    for t in tangents:
        if t is None:
            continue
        tx, ty = abs(t[0]), abs(t[1])
        if tx + ty < 1e-9:
            continue
        fx = fx or tx <= 0.02 * (tx + ty)
        fy = fy or ty <= 0.02 * (tx + ty)
    return fx, fy


def _tangents(kind, v, start):
    """(direction leaving `start`, direction arriving at the end)."""
    end = (v[-2], v[-1])
    chord = (end[0] - start[0], end[1] - start[1])
    if kind == "L":
        return chord, chord
    if kind == "C":
        t0 = (v[0] - start[0], v[1] - start[1])
        t1 = (end[0] - v[2], end[1] - v[3])
    elif kind == "Q":
        t0 = (v[0] - start[0], v[1] - start[1])
        t1 = (end[0] - v[0], end[1] - v[1])
    else:
        return None, None
    zero = (0.0, 0.0)
    return (chord if t0 == zero else t0), (chord if t1 == zero else t1)


def _snap_path(d, sn):
    """Path data with its horizontal and vertical edges (and the flat tops
    and sides of its curves) on the pixel grid."""
    items, cur, first = [], (0.0, 0.0), (0.0, 0.0)
    for kind, v in _path_points(d):
        if kind == "M":
            first = cur = (v[0], v[1])
            items.append(["M", v, cur, None, None])
        elif kind == "Z":
            chord = (first[0] - cur[0], first[1] - cur[1])
            items.append(["Z", [], cur, chord, chord])
            cur = first
        else:
            t0, t1 = _tangents(kind, v, cur)
            items.append([kind, v, cur, t0, t1])
            cur = (v[-2], v[-1])
    # Each item's end point: its arriving direction and the next one's
    # leaving direction (a subpath's start: its closing edge's too).
    flags = []
    for j, (kind, v, _start, _t0, t1) in enumerate(items):
        nxt = items[j + 1] if j + 1 < len(items) and items[j + 1][0] != "M" else None
        dirs = [t1 if kind != "M" else None, nxt[3] if nxt is not None else None]
        if kind == "M":
            k = j + 1
            while k < len(items) and items[k][0] != "M":
                if items[k][0] == "Z":
                    dirs.append(items[k][4])
                    # An explicit last point on the start: its directions too.
                    last = items[k - 1]
                    if last[0] not in ("M", "Z") and (last[1][-2], last[1][-1]) == (v[0], v[1]):
                        dirs.append(last[4])
                    break
                k += 1
        flags.append(_axis_flags(dirs))
    # The start of a closed subpath and an explicit last point on it share flags.
    for j, item in enumerate(items):
        if item[0] == "Z" and j >= 2:
            k = j - 1
            while k >= 0 and items[k][0] != "M":
                k -= 1
            last = items[j - 1]
            if k >= 0 and last[0] not in ("M", "Z") and (last[1][-2], last[1][-1]) == tuple(items[k][1][:2]):
                both = (flags[k][0] or flags[j - 1][0], flags[k][1] or flags[j - 1][1])
                flags[k] = flags[j - 1] = both
    parts = []
    moved = (0.0, 0.0)  # how far the current point moved
    start_moved = (0.0, 0.0)
    for (kind, v, _start, _t0, _t1), (fx, fy) in zip(items, flags):
        if kind == "Z":
            parts.append("Z")
            moved = start_moved
            continue
        ex, ey = v[-2], v[-1]
        nx = sn.x(ex) if fx else ex
        ny = sn.y(ey) if fy else ey
        mx, my = nx - ex, ny - ey
        if kind == "M":
            parts.append(f"M{_num(nx)} {_num(ny)}")
            start_moved = (mx, my)
        elif kind == "L":
            parts.append(f"L{_num(nx)} {_num(ny)}")
        elif kind == "C":
            parts.append(f"C{_num(v[0] + moved[0])} {_num(v[1] + moved[1])} {_num(v[2] + mx)} {_num(v[3] + my)} "
                         f"{_num(nx)} {_num(ny)}")
        elif kind == "Q":
            parts.append(f"Q{_num(v[0] + (moved[0] + mx) / 2)} {_num(v[1] + (moved[1] + my) / 2)} "
                         f"{_num(nx)} {_num(ny)}")
        else:
            parts.append(f"A{_num(v[0])} {_num(v[1])} {_num(v[2])} {int(v[3])} {int(v[4])} {_num(nx)} {_num(ny)}")
        moved = (mx, my)
    return " ".join(parts)


def _attr_value(attrs, name):
    m = re.search(r'(?:^|\s)' + name + r'="([^"]*)"', attrs)
    return None if m is None else m.group(1)


def _with(attrs, name, value):
    if _attr_value(attrs, name) is None:
        return attrs + f' {name}="{value}"'
    return re.sub(r'((?:^|\s)' + name + r'=")[^"]*(")', lambda m: m.group(1) + value + m.group(2), attrs, count=1)


def _snap_leaf(tag, attrs, sn):
    """`attrs` of a leaf shape with its geometry snapped."""
    def g(name):
        return float(_attr_value(attrs, name) or 0.0)
    if tag == "path":
        d = _attr_value(attrs, "d")
        return attrs if not d else _with(attrs, "d", _snap_path(d, sn))
    if tag == "rect":
        x, y, w, h = g("x"), g("y"), g("width"), g("height")
        x0, x1 = sn.span(x, x + w, 0)
        y0, y1 = sn.span(y, y + h, 1)
        for name, value in (("x", x0), ("y", y0), ("width", x1 - x0), ("height", y1 - y0)):
            attrs = _with(attrs, name, _num(value))
        return attrs
    if tag in ("circle", "ellipse"):
        cx, cy = g("cx"), g("cy")
        rx, ry = (g("r"), g("r")) if tag == "circle" else (g("rx"), g("ry"))
        x0, x1 = sn.span(cx - rx, cx + rx, 0)
        y0, y1 = sn.span(cy - ry, cy + ry, 1)
        attrs = _with(_with(attrs, "cx", _num((x0 + x1) / 2)), "cy", _num((y0 + y1) / 2))
        if tag == "circle":
            # A circle stays round: the mean of its snapped width and height.
            return _with(attrs, "r", _num(((x1 - x0) + (y1 - y0)) / 4))
        return _with(_with(attrs, "rx", _num((x1 - x0) / 2)), "ry", _num((y1 - y0) / 2))
    if tag == "line":
        d = f'M{g("x1")} {g("y1")}L{g("x2")} {g("y2")}'
    else:
        v = _floats(_attr_value(attrs, "points") or "")
        d = "M" + "L".join(f"{v[i]} {v[i + 1]}" for i in range(0, len(v) - 1, 2)) + ("Z" if tag == "polygon" else "")
    values = _floats(_snap_path(d, sn))
    if tag == "line":
        for name, value in zip(("x1", "y1", "x2", "y2"), values):
            attrs = _with(attrs, name, _num(value))
        return attrs
    return _with(attrs, "points", " ".join(f"{_num(values[i])},{_num(values[i + 1])}"
                                           for i in range(0, len(values) - 1, 2)))


def _extent_px(tag, attrs, affine):
    """The larger side of a shape in device px (None if unknown)."""
    sx, sy = affine[0], affine[1]
    def g(name):
        return float(_attr_value(attrs, name) or 0.0)
    if tag == "rect":
        return max(g("width") * sx, g("height") * sy)
    if tag == "circle":
        return 2 * g("r") * max(sx, sy)
    if tag == "ellipse":
        return max(2 * g("rx") * sx, 2 * g("ry") * sy)
    if tag == "line":
        return max(abs(g("x2") - g("x1")) * sx, abs(g("y2") - g("y1")) * sy)
    if tag == "path":
        xs, ys = [], []
        for kind, v in _path_points(_attr_value(attrs, "d") or ""):
            if kind in ("M", "L", "C", "Q", "A") and v:
                xs.append(v[-2]); ys.append(v[-1])
        return max((max(xs) - min(xs)) * sx, (max(ys) - min(ys)) * sy) if xs else None
    v = _floats(_attr_value(attrs, "points") or "")
    xs, ys = v[0::2], v[1::2]
    return max((max(xs) - min(xs)) * sx, (max(ys) - min(ys)) * sy) if xs and ys else None


def _geometry_key(tag, attrs, affine):
    return (tag, affine) + tuple(_attr_value(attrs, n) for n in _GEOMETRY)


def snap_svg(svg, px, line_px=1):
    """`svg` (drawn at `px` px) with its shapes on the pixel grid (SNAP)."""
    if not SNAP:
        return svg
    root = re.search(r"<svg\b([^>]*)>", svg)
    if root is None:
        return svg
    box = _floats(_attr_value(root.group(1), "viewBox") or "")
    if len(box) != 4 or box[2] <= 0 or box[3] <= 0:
        return svg
    kx, ky = px / box[2], px / box[3]
    stack = [((kx, ky, -box[0] * kx, -box[1] * ky), False, False)]
    odd = line_px % 2 == 1
    shapes = list(_walk(svg, stack))
    # A fill drawn twice (a fill alone, then its outline: a magnifier's
    # glass) snaps as its outline, or the two would part by half a pixel.
    outlined = {_geometry_key(tag, attrs, local) for _m, tag, attrs, local, stroked in shapes if stroked}
    out, last = [], 0
    for m, tag, attrs, local, stroked in shapes:
        if tag == "text":
            end = svg.find("</text>", m.end())
            new = _snap_text(attrs, svg[m.end():end if end >= 0 else m.end()], local)
            if new != attrs:
                out.append(svg[last:m.start(3)])
                out.append(new)
                last = m.end(3)
            continue
        try:
            extent = _extent_px(tag, attrs, local)
            if extent is None or extent < SNAP_MIN_PX:
                continue
            half = odd and (stroked or _geometry_key(tag, attrs, local) in outlined)
            new = _snap_leaf(tag, attrs, _Snapper(local, half))
        except (ValueError, IndexError, ZeroDivisionError, TypeError, KeyError):
            continue
        if new != attrs:
            out.append(svg[last:m.start(3)])
            out.append(new)
            last = m.end(3)
    out.append(svg[last:])
    return "".join(out)


# Inter's cap height (em): capital letters' tops and the baseline on whole
# pixels need a font size giving a whole number of pixels for it.
CAP_HEIGHT = 0.727
_CAPS = re.compile(r"^[A-Z0-9 ./+&;-]+$")


def _snap_text(attrs, content, affine):
    """A text's baseline on a pixel boundary; for capitals (tags: PDF, PG)
    its font size too, so their tops are on one as well (crisp top and
    bottom edges), the text's middle kept."""
    _sx, sy, _tx, ty = affine
    y, size = _attr_value(attrs, "y"), _attr_value(attrs, "font-size")
    if y is None or size is None:
        return attrs
    try:
        y, size = float(y), float(size)
    except ValueError:
        return attrs
    plain = re.sub(r"<[^>]+>", "", content).strip()
    base = y * sy + ty
    if plain and _CAPS.match(plain):
        cap = CAP_HEIGHT * size * sy
        if cap >= 4:
            new_cap = float(round(cap))
            middle = base - cap / 2
            size = new_cap / (CAP_HEIGHT * sy)
            base = round(middle + new_cap / 2)
            attrs = _with(attrs, "font-size", _num(size))
            return _with(attrs, "y", _num((base - ty) / sy))
    return _with(attrs, "y", _num((round(base) - ty) / sy))


def _walk(svg, stack):
    """(match, tag, attrs, affine, stroked) of each shape to snap."""
    for m in _TAG.finditer(svg):
        closing, tag, attrs, selfclose = m.group(1), m.group(2), m.group(3), m.group(4)
        if tag == "svg" or tag.startswith("!"):
            continue
        if closing:
            if len(stack) > 1:
                stack.pop()
            continue
        affine, stroked, frozen = stack[-1]
        own = _attr_value(attrs, "stroke")
        stroked = (own != "none") if own is not None else stroked
        frozen = frozen or tag in _UNSNAPPED
        transform = _attr_value(attrs, "transform")
        local = _affine(transform, affine) if transform is not None else affine
        if not selfclose:
            if tag == "text" and not stack[-1][2] and local is not None:
                yield m, tag, attrs, local, False
            stack.append((local, stroked, frozen))
            continue
        if frozen or local is None or tag not in _SHAPES:
            continue
        yield m, tag, attrs, local, stroked


def upgrade(draw, size, ink, fill=True, bright=False, line=1, shade=True, firm=False, marks=False, text=False,
            dark=False):
    """A Colourful icon at `size` px in the Pro look, as an SVG of that
    size. draw(px) is its studio_icons SVG at px (black outlines, ink parts
    in `ink`). With `fill`, drawn at the largest size whose drawing still
    fits `size` px and cropped around it, so it fills the whole square.
    With `bright`, lighter outlines at every size (a small drawing of
    small shapes turned dark). `line`: the drawing's line width in px.
    Without `shade`, no shadow (flat symbols); with `firm`, darker exterior
    outlines (light objects that faded into dark themes); with `marks`,
    lines keep their own colour; with `text`, lines are not widened;
    `dark`: for a dark theme (greys a touch whiter)."""
    if np is None:
        return draw(size)
    unsnapped = draw

    def draw(px):  # pylint: disable=function-redefined
        return snap_svg(studio_sharp.finish(unsnapped(px), px), px, line)
    svg = draw(size)
    big, box = size, None
    if fill:
        # A pixel to spare (right and bottom) where free lines widen
        # (FREE_LINE_FROM), so they are not cut off at the edge.
        big, svg, box = _filling(draw, size, svg, size - 1 if size >= FREE_LINE_FROM else size)
    arcs = _svg_circles(svg) if SMOOTH_CIRCLES else []
    image = _upgrade(svg, big, ink, bright, line, shade, firm, marks, text, dark, ring=size >= RING_FROM and line == 1)
    dx = dy = 0
    if box is not None and big > size:
        x0, y0, x1, y1 = box
        # Centred, an odd spare pixel on the right and at the bottom.
        left = min(max(0, (x0 + x1 - size + 1) // 2), big - size)
        top = min(max(0, (y0 + y1 - size + 1) // 2), big - size)
        image = image[top:top + size, left:left + size]
        dx, dy = -left, -top
    elif box is not None and big < size:
        # Drawn smaller to fit the padding grid: centred on the square.
        x0, y0, x1, y1 = box
        canvas = np.zeros((size, size, 4), image.dtype)
        left = min(max(0, (size - (x1 - x0)) // 2 - x0), size - big)
        top = min(max(0, (size - (y1 - y0)) // 2 - y0), size - big)
        canvas[top:top + big, left:left + big] = image
        image = canvas
        dx, dy = left, top
    if arcs:
        if not hasattr(AA, "circles"):
            AA.circles = {}
        AA.circles.setdefault(size, []).extend((cx + dx, cy + dy, rad, span) for cx, cy, rad, span in arcs)
    return _png_svg((image.clip(0, 1) * 255 + 0.5).astype(np.uint8))


_SVG_PATH = re.compile(r"<path\b[^>]*/>")
_SVG_ATTR = re.compile(r'\b(d|stroke|stroke-width)="([^"]*)"')
_SVG_TOKEN = re.compile(r"[MLHVAZCQSTmlhvazcqst]|-?(?:\d+\.?\d*|\.\d+)(?:e-?\d+)?")
_SVG_ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "A": 7, "C": 6, "Q": 4, "S": 4, "T": 2, "Z": 0}


def _svg_circles(svg):
    """v2.0: the circles of a vector drawing (smooth_circles): every
    circular arc (rx = ry) of its paths, as (cx, cy, radius) of each edge it
    makes: a stroked arc's two sides (radius +/- half the stroke), a filled
    one's own line. Absolute and relative commands."""
    out, fills, stroked = [], [], []
    for tag in _SVG_PATH.findall(svg):
        attrs = dict(_SVG_ATTR.findall(tag))
        tokens = _SVG_TOKEN.findall(attrs.get("d", ""))
        if not tokens:
            continue
        stroke = attrs.get("stroke", "") not in ("", "none")
        try:
            width = float(attrs.get("stroke-width", "1"))
        except ValueError:
            width = 1.0
        x = y = 0.0
        sx = sy = 0.0
        i, cmd, rel = 0, None, False
        while i < len(tokens):
            if tokens[i].isalpha():
                rel = tokens[i].islower()
                cmd = tokens[i].upper()
                i += 1
                if cmd == "Z":
                    x, y = sx, sy
                    continue
            n = _SVG_ARGS.get(cmd)
            if n is None or i + n > len(tokens):
                break
            try:
                a = [float(t) for t in tokens[i:i + n]]
            except ValueError:
                break
            i += n
            if rel:   # relative: points from the current one
                if cmd == "H":
                    a[0] += x
                elif cmd == "V":
                    a[0] += y
                elif cmd == "A":
                    a[5] += x
                    a[6] += y
                else:
                    a = [v + (x if k % 2 == 0 else y) for k, v in enumerate(a)]
            if cmd == "M":
                x, y = sx, sy = a
                cmd = "L"
            elif cmd == "L":
                x, y = a
            elif cmd == "H":
                x = a[0]
            elif cmd == "V":
                y = a[0]
            elif cmd == "A":
                rx, ry, _rot, large, sweep, ex, ey = a
                c = _arc_centre(x, y, rx, ry, large, sweep, ex, ey)
                if c is not None:
                    cx, cy, r = c
                    a1, a2 = math.atan2(y - cy, x - cx), math.atan2(ey - cy, ex - cx)
                    start, end = (a1, a2) if sweep else (a2, a1)   # increasing angle (y down)
                    span = (start, (end - start) % (2 * math.pi) or 2 * math.pi)
                    if stroke:
                        out += [(cx, cy, r + width / 2, span), (cx, cy, r - width / 2, span)]
                        stroked.append((cx, cy, r))
                    else:
                        fills.append((cx, cy, r, span))
                x, y = ex, ey
            else:
                x, y = a[-2], a[-1]
    # a fill under its own stroked outline (studio_sharp draws them as two
    # paths) has no edge of its own
    out += [f for f in fills if not any(abs(f[0] - c[0]) < .1 and abs(f[1] - c[1]) < .1 and abs(f[2] - c[2]) < .6
                                        for c in stroked)]
    return out


def _arc_centre(x1, y1, rx, ry, large, sweep, x2, y2):
    """The centre and radius of an SVG arc with rx = ry (None otherwise)."""
    if rx <= 0 or abs(rx - ry) > 1e-3 * rx:
        return None
    mx, my = (x1 - x2) / 2, (y1 - y2) / 2
    half = math.hypot(mx, my)
    if half < 1e-9:
        return None
    r = max(rx, half)
    h = math.sqrt(max(0.0, r * r - half * half))
    sign = -1 if bool(large) == bool(sweep) else 1
    ux, uy = my / half, -mx / half          # perpendicular to the chord (SVG F.6.5)
    cx = (x1 + x2) / 2 + sign * h * ux
    cy = (y1 + y2) / 2 + sign * h * uy
    return cx, cy, r


def _extent(svg, px):
    """(left, top, right, bottom) of what `svg` draws at `px` px, or None."""
    # Measured smoothed (as v1.7) even while studio_sharp hints: the hinted
    # raster drops faint edge pixels, so drawings grew a pixel further and
    # touched the square's edges (read as cut off, issue of 6.12.2026).
    ys, xs = np.nonzero(_plain_raster(svg, px)[..., 3] > 0.15)
    if not len(xs):
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def _padding(size, svg):
    """The clear pixels round a drawing at `size` (the padding grid): 1
    under 24 px, 2 from 24 px; 1 there too for round and slanted drawings
    (little of their box filled), which look smaller than square ones."""
    pad = 1 if size < 24 else 2
    alpha = _plain_raster(svg, size)[..., 3] > 0.15
    ys, xs = np.nonzero(alpha)
    if size >= 24 and len(xs) and alpha.sum() / ((np.ptp(xs) + 1) * (np.ptp(ys) + 1)) < 0.62:
        pad -= 1
    return pad


def _filling(draw, size, svg, room=None):
    """(px, SVG at px, its extent): the largest px up to FILL_GROW times
    `size` whose drawing fits the padding grid (at most `room` px too);
    a smaller px (down to 80 %) when the drawing at `size` does not fit."""
    room = min(size if room is None else room, size - 2 * _padding(size, svg))
    box = _extent(svg, size)
    if box is None:
        return size, svg, None
    if (max(box[2] - box[0], box[3] - box[1]) > room or min(box[0], box[1]) <= 0
            or max(box[2], box[3]) >= size):
        for small in range(size - 1, int(size * 0.8) - 1, -1):
            candidate = draw(small)
            found = _extent(candidate, small)
            if found is not None and max(found[2] - found[0], found[3] - found[1]) <= room:
                return small, candidate, found
        return size, svg, box
    span = max(box[2] - box[0], box[3] - box[1])
    # A first guess from the drawing's span, then down until it fits.
    big = min(int(size * FILL_GROW), size * room // max(1, span))
    while big > size:
        candidate = draw(big)
        found = _extent(candidate, big)
        if found is not None and max(found[2] - found[0], found[3] - found[1]) <= room:
            return big, candidate, found
        big -= 1
    return size, svg, box


def _upgrade(svg, size, ink, bright=False, line_px=1, shade=True, firm=False, marks=False, text=False,
             dark=False, ring=False):
    gradients = dict(GRADIENT.findall(svg))
    # Each gradient as one flat colour: the average of its stops.
    flat = {}
    for gid, stops in GRADIENT_BLOCK.findall(svg):
        colors = [_rgb(c) for c in STOP_COLOR.findall(stops)]
        if colors:
            flat[gid] = _hex(tuple(sum(c[k] for c in colors) / len(colors) for k in range(3)))

    def fill_of(tag):
        fill = _attr(tag, "fill")
        if not fill or fill == "none":
            return None
        match = URL.match(fill)
        if match:
            return gradients.get(match.group(1))
        return fill.lower() if fill.startswith("#") else None

    # Dark neutral lines are outlines too: black, recoloured below.
    leaves = _leaves(svg)
    tags = []
    for _start, _end, tag in leaves:
        stroke = (_attr(tag, "stroke") or "").lower()
        # Marks (`marks`: lines without a fill) keep their own dark colour.
        keep = marks and (_attr(tag, "fill") or "none") == "none"
        tags.append(_set(tag, "stroke", BLACK) if _greyline(stroke) and not keep else tag)
    svg = _rebuild(svg, leaves, tags)

    # Soft fills.
    leaves = _leaves(svg)
    tags = []
    for _start, _end, tag in leaves:
        fill, raw = fill_of(tag), _attr(tag, "fill") or ""
        url = URL.match(raw)
        if url and url.group(1) in flat:
            tag = _set(tag, "fill", soften(flat[url.group(1)], dark))
        elif fill == BLACK:
            tag = _set(tag, "fill", SOFT_BLACK)
        elif fill and fill not in BADGES and not raw.startswith("url"):
            tag = _set(tag, "fill", soften(fill, dark))
        tags.append(tag)
    svg = _rebuild(svg, leaves, tags)
    svg = STOP_COLOR.sub(lambda m: f'stop-color="{soften(m.group(1), dark)}"', svg)
    gradients = dict(GRADIENT.findall(svg))
    leaves = _leaves(svg)
    count = len(leaves)
    fills = [fill_of(tag) for _s, _e, tag in leaves]
    # Shapes marked data-flat (type tags under white letters): no shadow,
    # one even colour, so the letters read crisp on it.
    flat = ['data-flat="1"' in tag for _s, _e, tag in leaves]
    # Shapes marked data-line (studio_pxkit: lines, rings, arrows, dots and
    # bodies decided pixel by pixel) are drawn exactly as given: no shading,
    # accent boost or exterior outline.
    exact = ['data-line="1"' in tag for _s, _e, tag in leaves]
    # data-top (studio_pxkit): pixel marks drawn after a label's letters
    # (a badge arrow and its halo) stay above them.
    over_text = [i for i, (_s, _e, tag) in enumerate(leaves) if 'data-top="1"' in tag]
    styled = [None if exact[i] else fill for i, fill in enumerate(fills)]
    strokes = [(_attr(tag, "stroke") or "").lower() for _s, _e, tag in leaves]

    def alone(index, fill, stroke):
        """Coverage of element `index` alone: its fill or its line."""
        tags = []
        for j, (_s, _e, tag) in enumerate(leaves):
            if j != index:
                tags.append("")
                continue
            tag = _set(tag, "fill", "#ffffff" if fill else "none")
            tags.append(_set(tag, "stroke", "#ffffff" if stroke else "none"))
        return _raster(TEXT.sub("", _rebuild(svg, leaves, tags)), size)[..., 3]

    fill_masks = [alone(i, True, False) if fills[i] else None for i in range(count)]
    stroke_masks = [alone(i, False, True) if strokes[i] not in ("", "none") else None for i in range(count)]
    # The topmost fill at each pixel.
    top = np.full((size, size), -1)
    for i, mask in enumerate(fill_masks):
        if mask is not None:
            top[mask > 0.5] = i

    # Free lines (FREE_LINE_FROM): no fill, none within a pixel of them.
    free = set()
    if size >= FREE_LINE_FROM and not text:
        near_fill = _dilated(top >= 0)
        for i in range(count):
            if fills[i] is None and stroke_masks[i] is not None:
                drawn = stroke_masks[i] > 0.4
                if drawn.any() and (near_fill & drawn).sum() < 0.3 * drawn.sum():
                    free.add(i)
    # Small details (a gear on a page, a lock's plate): their lines a
    # touch darker so they stay readable.
    details = set()
    for i in range(count):
        if fills[i] not in BADGES and stroke_masks[i] is not None and i not in free:
            drawn = stroke_masks[i] > 0.4
            if drawn.any():
                ys, xs = np.nonzero(drawn)
                if max(xs.max() - xs.min(), ys.max() - ys.min()) + 1 < DETAIL_SHARE * size:
                    details.add(i)
    # Free lines widened towards the right and bottom, or inwards where
    # they already touch that edge (never cut off).
    bold = set(free)
    shift = [".5", ".5"]
    if bold:
        reach = np.maximum.reduce([stroke_masks[i] for i in bold]) > 0.1
        if reach[-1, :].any():
            shift[1] = "-.5"
        if reach[:, -1].any():
            shift[0] = "-.5"

    # Outlines in each object's own colour; lines on a fill from that fill.
    inner = set()
    tags = []
    for i, (_s, _e, tag) in enumerate(leaves):
        if marks and fills[i] is None and strokes[i] == BLACK:
            tag = _set(tag, "stroke", MARK_COLOR)
        elif strokes[i] == BLACK:
            if fills[i] in BADGES:
                tag = _set(tag, "stroke", _badge_edge(fills[i]))
            elif fills[i]:
                edge = outline_for(fills[i], size, bright)
                if i in details:
                    h, l, s = _hls(edge)  # noqa: E741
                    edge = _from_hls(h, l - _inner_darker(True), s)
                tag = _set(tag, "stroke", edge)
            elif stroke_masks[i] is not None:
                line = stroke_masks[i] > 0.4
                under = [j for j in top[line].tolist() if j >= 0 and j != i]
                if under and len(under) >= 0.3 * line.sum():
                    j = max(set(under), key=under.count)
                    inside = (fill_masks[j] > 0.99)[line].mean()
                    # Lines on a fill in the full outline shade at every
                    # size (the softer inner shade vanished in the fill).
                    # Lines inside a fill stay 1 px (2 px read heavy), a
                    # touch darker than the outline so they show; small
                    # details a little more.
                    if inside > 0.5:
                        inner.add(i)
                    edge = outline_for(fills[j], size, bright)
                    h, l, s = _hls(edge)  # noqa: E741
                    edge = _from_hls(h, l - _inner_darker(i in details), s)
                    tag = _set(tag, "stroke", edge)
                else:
                    tag = _set(tag, "stroke", ink)
        if i in bold:
            moved = _attr(tag, "transform")
            tag = _set(tag, "stroke-width", "2")
            tag = _set(tag, "transform", f"translate({shift[0]} {shift[1]})" + (f" {moved}" if moved else ""))
        tags.append(tag)
    svg = _cap_widths(_rebuild(svg, leaves, tags), line_px)
    # Without the letters: they are painted on top at the end (drawn in,
    # the outline and shadow steps tinted their smoothed edges, which
    # showed as coloured fringes round them).
    out = _raster(TEXT.sub("", svg) if CLEAN_LETTERS else svg, size)
    _trim_inner(out, size, inner, fill_masks, stroke_masks)
    badges = np.zeros((size, size), bool)
    for i, mask in enumerate(fill_masks):
        if mask is not None and fills[i] in BADGES:
            badges |= mask > 0.25
    if shade and size >= EFFECTS_FROM:
        _shade(out, size, styled, fill_masks, stroke_masks, flat)
    if free:
        # Free lines' smoothed edge pixels firmer, so curves read as one
        # solid colour, not a lighter rim like a shadow.
        alone = ~_dilated(top >= 0) & (out[..., 3] < 1)
        out[..., 3] = np.where(alone, np.clip((out[..., 3] - FIRM_LOW) / (1 - 2 * FIRM_LOW), 0, 1), out[..., 3])
    if any(exact):
        keep = np.isin(top, [i for i, e in enumerate(exact) if e])
        kept = out[keep].copy()
        out = _exterior(out, size, top, styled, badges, line_px, firm, ring)
        out[keep] = kept
    else:
        out = _exterior(out, size, top, fills, badges, line_px, firm, ring)
    # Firmer outer edges: the smoothed pixels around the drawing.
    alpha = out[..., 3]
    out[..., 3] = np.where((alpha > 0) & (alpha < 1), np.clip((alpha - EDGE_FIRM) / (1 - 2 * EDGE_FIRM), 0, 1),
                           alpha)
    # Letters (real text) on top, as drawn: the shadow and outlines above
    # repainted the shapes under them.
    over = np.isin(top, over_text) if over_text else None
    if over is not None:
        above = out[over].copy()
    if TEXT.search(svg):
        layers = _letter_layers(LEAF.sub("", svg), size)
        # One move for all of them: the word (its letters may be separate
        # texts) centred on its tag.
        move = _tag_move([letters for _colour, letters in layers], fill_masks, flat) if CLEAN_LETTERS else None
        for colour, letters in layers:
            if move is not None:
                letters = _moved(letters, *move)
            a = letters[..., 3:4]
            if CLEAN_LETTERS:
                # Firmer smoothed edges: crisp, solid letters.
                a = np.clip((a - LETTER_FIRM[0]) / LETTER_FIRM[1], 0, 1)
            rgb = letters[..., :3] if colour is None else np.array(_rgb(colour), np.float32)
            top_alpha = a + out[..., 3:4] * (1 - a)
            out[..., :3] = (rgb * a + out[..., :3] * out[..., 3:4] * (1 - a)) / np.maximum(top_alpha, 1e-6)
            out[..., 3:4] = top_alpha
    if over is not None:
        out[over] = above
    if studio_sharp.ON and studio_sharp.active():
        out = studio_sharp.square_corners(out)
    return out


HALO_CUT = 254.0   # studio_pxicons.HALO, #fefefe: a colour nothing else is drawn in


def finish_icon(svg, size, mode="light", page=None, line=1):
    """A finished Colourful Pro icon (an SVG holding its PNG, maybe a badge
    on it) with studio_sharp's last pixel step: one slate ink, firm edges;
    its colours in the calm look for a `mode` ("light"/"dark") theme whose
    icons sit on `page` (RGB 0-1, default CALM_PAGE[mode]). `line`: the
    screen's line width (px) in vector drawings; pixel drawings' is 1."""
    if np is None or not studio_sharp.ON or "<image" not in svg:
        return svg
    image = studio_sharp.pixel_finish(_plain_raster(svg, size))
    # v1.9 (user, 8.12.2026): no half-transparent pixels: each pixel drawn
    # or clear (the smoothed rims read soft and blurred).
    image[..., 3] = _solid_alpha(image[..., 3])
    # v2.0: the halo round a mark laid over another shape is a gap, not a
    # white (or dark) ring: it takes whatever the icon sits on, ribbon,
    # grey panel, hovered or selected row, light or dark.
    image[..., 3] *= np.abs(image[..., :3] * 255 - HALO_CUT).max(-1) > 0.6
    image[..., :3] *= image[..., 3:4] > 0
    spec = getattr(studio_sharp._STATE, "spec", None)  # pylint: disable=protected-access
    if spec and spec.split("+")[0] not in EXACT_SPECS:
        image = _crisp(image)
    spec = getattr(studio_sharp._STATE, "spec", None)  # pylint: disable=protected-access
    if spec and "+" not in spec and spec not in NOT_MIRRORED:
        image = _symmetric(image)
    spec = getattr(studio_sharp._STATE, "spec", None)  # pylint: disable=protected-access
    if spec and "+" in spec and spec.rsplit("+", 1)[1] not in DRAWN_BADGES:
        image = _no_specks(image)
    if CALM:
        exact = bool(spec) and spec.split("+")[0] in EXACT_SPECS
        image = calm(image, mode, page, 1 if exact else line)
    plain = image
    if SHADE:
        image = shade(image)
    circles = getattr(AA, "circles", {}).pop(size, None)
    steps = getattr(AA, "steps", {}).pop(size, None)
    curves = getattr(AA, "curves", {}).pop(size, None)
    flat = image
    round_ = hole = None
    if 'mask="url(#b)"' in svg:
        hole = _masked_area(svg, size) < 0.5
    if SMOOTH_CIRCLES and circles:
        round_ = smooth_circles(image, circles, hole, steps)
    if SMOOTH_EDGES:
        image = smooth_edges(image)
        image = smooth_lines(plain, flat, image)
    if round_ is not None:
        image[round_[1]] = round_[0][round_[1]]
    if curves and steps:
        image = true_curves(flat, image, curves, steps, hole)
    image = _aa_over(svg, size, image, mode, page)
    return _png_svg((image.clip(0, 1) * 255 + 0.5).astype(np.uint8))


def _no_specks(image, most=8):
    """A badge's hole cut through a mark can leave a pixel or three of it
    beside the hole, cut off from everything (vector+dot): those go. Only
    detached bits of at most `most` pixels in the badge's (lower right)
    quarter are removed."""
    al = image[..., 3] > 0
    size = al.shape[0]
    seen = np.zeros_like(al)
    lo = size // 2
    for y0 in range(lo, size):
        for x0 in range(lo, size):
            if not al[y0, x0] or seen[y0, x0]:
                continue
            comp, stack = [], [(y0, x0)]
            seen[y0, x0] = True
            while stack and len(comp) <= most:
                y, x = stack.pop()
                comp.append((y, x))
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        v, u = y + dy, x + dx
                        if 0 <= v < size and 0 <= u < size and al[v, u] and not seen[v, u]:
                            seen[v, u] = True
                            stack.append((v, u))
            if len(comp) <= most and not stack and all(v >= lo and u >= lo for v, u in comp):
                for v, u in comp:
                    image[v, u] = 0
    return image


# ---- Calm look (user, 10.12.2026: variant E of the soft-style previews) --------
# Softer colours, comfortable all day: only colours change; no pixel is
# added, moved or cleared, every line stays 1 px. Runs on the finished solid
# pixels, before shade(). Colour maths in OKLab; contrast is WCAG's ratio.
#  - Fills: chroma CALM_CHROMA_CUT less, lightness CALM_LIFT of the way to
#    white (on dark themes only coloured fills are lifted: whites and greys
#    glared). Pure functions of the drawn colour: the same at every size.
#  - Lines of a fill (pixels without an inside, darker than the fill beside
#    them and of its hue, or neutral): recoloured from that fill ("own
#    tone": its softened colour moved in OKLab L, hue and chroma kept).
#    Outer edge: none (the fill's own colour) when the fill stands off the
#    theme's page by CALM_BARE_FROM; pale fills keep a soft edge, on light
#    themes darker until CALM_EDGE_FILL on the fill and CALM_EDGE_PAGE on
#    the page, on dark themes CALM_EDGE_DARK lighter (near-white fills that
#    much darker). Inner lines CALM_INNER on their fill (CALM_INNER_16 up to
#    16 px); dark ink on near-white fills (a clock's hands, a label's lines)
#    CALM_INK, CALM_INK_SMALL_EXTRA more up to 16 px.
#  - Marks of their own colour (a red X, a blue plus on glass, a text line
#    on paper) and halos are only softened.
CALM = os.environ.get("STUDIO_CALM", "1") != "0"
CALM_CHROMA_CUT, CALM_LIFT = 0.10, 0.06
# v1.9 round 5 (user, 15.12.2026: colours a tiny bit more alive on light and
# dark themes): the light cut .18 -> .10, the lift .08 -> .06; dark themes
# gain a little colour (a negative cut).
# v1.9 round 4 (user, 13.12.2026: v1.9 muted, pale and faded on Premium
# Dark): the cut and the lift were made against a light page; on a dark
# page they read milky. Dark themes keep the palette's colour.
CALM_DARK_CHROMA_CUT, CALM_DARK_LIFT = -0.06, 0.0
CALM_BARE_FROM = 1.38   # was 1.5: yellow, alone among the colours, had an outline on light themes
CALM_EDGE_FILL, CALM_EDGE_PAGE, CALM_EDGE_DARK = 1.25, 3.0, 1.10
CALM_INNER, CALM_INNER_16, CALM_INK, CALM_INK_SMALL_EXTRA = 1.6, 2.0, 3.0, 0.5
# The page the icons are judged against: Pro Light's grey panels (@bg_window;
# v2.0, user: judged against the white ribbon, pale fills such as the label
# ticket got no edge and faded on the panels) and Premium Dark's ribbon
# (mix(@bg_window, @text, .035)). calm / finish_icon take another `page`.
# v1.9 round 4: Dark's (#202020) and Web Dark's (#152030) ribbons were tried
# as pages of their own: every icon (567 specs x 16/24/32 px) came out
# identical to Premium Dark's, so the dark themes share one colour layer.
CALM_PAGE = {"light": (0xf2 / 255, 0xf2 / 255, 0xf2 / 255), "dark": (0x33 / 255, 0x34 / 255, 0x34 / 255)}
# v2.0 (user: icons too bright on dark themes): on dark themes, the large
# light surfaces (fills of a colour covering at least CALM_DARK_AREA of the
# square: paper, clock faces, label tickets, folders) and their edge lines,
# where lighter than OKLab L CALM_DARK_FROM, come down to CALM_DARK_KEEP of
# their distance above it: they glare less. Small marks on them (a "?",
# letters, keys) keep their brightness, so they stay clear; darker colours,
# shapes and lines are unchanged.
# v1.9 round 4: only neutral surfaces (paper, sheets, clock faces: OKLab
# chroma up to CALM_DARK_NEUTRAL) come down so; lowering a coloured fill's
# lightness alone turned it muddy (yellow went khaki, cyan grey). Large
# coloured fills instead keep their lightness up to CALM_DARK_CAP, half of
# what lies above it (yellow stays light enough to read as yellow), and
# gain CALM_DARK_CHROMA_UP colour, at most up to OKLab chroma
# CALM_DARK_CHROMA_MAX (the strongest palette colour so boosted, green;
# fills already stronger, such as the web services' raspberry, come down to
# it: they read neon on dark).
CALM_DARK_FROM, CALM_DARK_KEEP, CALM_DARK_AREA = 0.55, 0.75, 0.06
CALM_DARK_NEUTRAL, CALM_DARK_CAP, CALM_DARK_CAP_KEEP, CALM_DARK_CHROMA_UP = 0.03, 0.80, 0.5, 1.15
CALM_DARK_CHROMA_MAX = 0.19
# v2.0 (user, 26.12.2026: Save, Identify and the databases look muted on
# Premium Dark): blue fills, pale by the palette, go deeper and stronger on
# dark themes: OKLab lightness above CALM_DARK_BLUE_L comes down to
# CALM_DARK_BLUE_KEEP of its distance, chroma gains CALM_DARK_BLUE_CHROMA up
# to CALM_DARK_BLUE_MAX; faded in from chroma .05 to .09, so glass, paper and
# drum lids stay pale. Lines inside them are worked out from the new fill.
CALM_DARK_BLUE_HUES = (235.0, 280.0)
CALM_DARK_BLUE_L, CALM_DARK_BLUE_KEEP = 0.655, 0.25
CALM_DARK_BLUE_CHROMA, CALM_DARK_BLUE_MAX = 1.42, 0.134
# v2.0: on dark themes, dark marks standing on the page itself (a
# magnifier's handle, a toolbox's grip, frames, a tag's body) are lifted in
# their own tone to this contrast with it; marks on a fill are left alone.
CALM_DARK_PAGE_NEUTRAL, CALM_DARK_PAGE_COLOUR = 3.6, 2.9
# v2.0 (user, 27.12.2026: Deselect's and the labels' yellow shout, other
# icons are muted; not one same yellow, but one feel): yellows and ambers
# (hues GOLD_HUES) keep their own hue and GOLD_KEEP of their difference from
# one lightness and chroma (GOLD_L, GOLD_C); so light a colour then stands
# off a light page without an outline, as the others do. And every colour's
# chroma levels off below one limit (_even), gold's lower (it looks
# strongest), blue's higher (it looks weakest).
GOLD_HUES, GOLD_KEEP = (60.0, 114.0), 0.35
GOLD_L, GOLD_C = {"light": 0.815, "dark": 0.805}, {"light": 0.122, "dark": 0.118}
EVEN_FROM = 0.80
EVEN_ORANGE = {"light": .110, "dark": .115}
EVEN_GOLD, EVEN_BLUE, EVEN_MAX = {"light": .140, "dark": .132}, {"light": .135, "dark": .145}, {"light": .128, "dark": .135}
CALM_DARK_HALO_L = 0.32       # as dark as the page or darker: a halo, meant to vanish
CALM_DARK_TOP = 0.152
CALM_DARK_PAGE_SHARE = 0.25   # of a colour's pixels at the drawing's outside
# studio_pxicons.HALO and HALO_DARK: left as drawn.
CALM_HALOS = ((0xfe, 0xfe, 0xfe), (0x20, 0x23, 0x27))
# Colours left exactly as drawn (studio_pxicons adds to it: Pan's near-black
# and near-white arrowheads, which the pass lifted to grey or dimmed).
CALM_KEEP = set()
_EIGHT_STEPS = tuple((dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)


def _lin(c):
    c = np.asarray(c, np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _to_oklab(rgb):
    r, g, b = np.moveaxis(_lin(rgb), -1, 0)
    l_ = np.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m_ = np.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s_ = np.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    return np.stack([0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
                     1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
                     0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_], -1)


def _from_oklab(lab):
    lightness, a, b = np.moveaxis(np.asarray(lab, np.float64), -1, 0)
    l_ = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (lightness - 0.0894841775 * a - 1.2914855480 * b) ** 3
    rgb = np.stack([4.0767416621 * l_ - 3.3077118013 * m_ + 0.2309699845 * s_,
                    -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
                    -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076949654 * s_], -1)
    rgb = np.clip(rgb, 0, 1)
    return np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - 0.055)


def _ratio(a, b):
    """WCAG contrast of two RGB colours (0-1)."""
    la, lb = (float(0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]) for v in (_lin(a), _lin(b)))
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _calm_soften(rgb, lift, mode="light"):
    """Fill colours softer: chroma cut everywhere, lightness lifted where
    `lift` (on dark themes neither, by default: CALM_DARK_*)."""
    cut, up = (CALM_DARK_CHROMA_CUT, CALM_DARK_LIFT) if mode == "dark" else (CALM_CHROMA_CUT, CALM_LIFT)
    lab = _to_oklab(rgb)
    lab[..., 1:] *= 1 - cut
    lab[..., 0] = np.where(lift, lab[..., 0] + (1 - lab[..., 0]) * up, lab[..., 0])
    if mode == "dark":
        chroma = np.hypot(lab[..., 1], lab[..., 2])
        hue = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360
        blue = (hue >= CALM_DARK_BLUE_HUES[0]) & (hue <= CALM_DARK_BLUE_HUES[1])
        share = np.where(blue, np.clip((chroma - 0.05) / 0.04, 0, 1), 0.0)
        above = np.maximum(lab[..., 0] - CALM_DARK_BLUE_L, 0)
        lab[..., 0] -= share * above * (1 - CALM_DARK_BLUE_KEEP)
        gain = np.maximum(1.0, np.minimum(CALM_DARK_BLUE_CHROMA, CALM_DARK_BLUE_MAX / np.maximum(chroma, 1e-6)))
        gain = 1 + share * (gain - 1) * (above > 0)
        lab[..., 1:] *= gain[..., None]
    return _from_oklab(_level_gold(lab, mode))


def _level_gold(lab, mode):
    """Yellows and ambers of one strength, each in its own hue: lightness
    and chroma brought towards GOLD_L and GOLD_C (vivid ones calmer, muted
    ones livelier); creams, wood and olive lines stay as they are."""
    chroma = np.hypot(lab[..., 1], lab[..., 2])
    hue = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360
    share = (np.clip((hue - GOLD_HUES[0]) / 8, 0, 1) * np.clip((GOLD_HUES[1] - hue) / 8, 0, 1)
             * np.clip((chroma - 0.05) / 0.03, 0, 1) * np.clip((lab[..., 0] - 0.60) / 0.08, 0, 1)) * (1 - GOLD_KEEP)
    gain = (chroma + (GOLD_C[mode] - chroma) * share) / np.maximum(chroma, 1e-6)
    return np.stack([lab[..., 0] + (GOLD_L[mode] - lab[..., 0]) * share, lab[..., 1] * gain, lab[..., 2] * gain], -1)


# The contrast rule (v2.0, user, 27.12.2026: a minimum contrast between lines
# and fills, on every icon): the last step on the colours. Every line or mark
# lying in a fill (each of its colours, wherever it touches one) stands off
# that fill by CONTRAST_MIN (WCAG ratio); short of it, it moves in its own
# tone, away from the fill. Outlines against the page keep their own rule
# (_calm_edge). A white mark cannot go lighter: the fill under it goes deeper.
CONTRAST_MIN = 2.3
FILL_SHADE = 0.045          # OKLab distance up to which a colour is a fill's shade, no line
CONTRAST_WHITE = 0.93       # OKLab lightness from which a mark counts as white


def _deeper_under(rgb, fill, mark):
    """`rgb` (an image's colours) with the colour `fill`, its shading's tints
    too, deep enough for the white `mark` on it."""
    fill, mark = np.array(fill, np.float64), np.array(mark, np.float64)
    if _ratio(mark, fill) >= CONTRAST_MIN:
        return rgb
    down = _to_oklab(_own_tone(fill, lambda c: _ratio(mark, c) >= CONTRAST_MIN, -1))[0] - _to_oklab(fill)[0]
    mask = np.abs(rgb - fill).max(-1) < 0.07
    lab = _to_oklab(rgb[mask])
    lab[:, 0] += down
    out = rgb.copy()
    out[mask] = _from_oklab(lab)
    return out


@functools.lru_cache(maxsize=8192)
def _standing_off(colour, fills, need):
    """`colour` (RGB 0-1) moved in its own tone until it stands off every one
    of `fills`: the smallest move that does, else the best there is."""
    lab = _to_oklab(np.array(colour))

    def worst(c):
        return min(_ratio(c, fill) for fill in fills)
    best = (worst(colour), tuple(colour))
    if best[0] >= need:
        return best[1]
    side = 1 if lab[0] > np.mean([_to_oklab(np.array(f))[0] for f in fills]) else -1
    for step in range(1, 201):
        for direction in (side, -side):
            lightness = lab[0] + 0.005 * step * direction
            # The other way round only when its own way has run out.
            if not 0.12 <= lightness <= 1.0 or (direction != side and 0.12 <= lab[0] + 0.005 * step * side <= 1.0):
                continue
            moved = _from_oklab(np.array([lightness, lab[1], lab[2]]))
            low = worst(moved)
            if low >= need:
                return tuple(moved)
            if low > best[0]:
                best = (low, tuple(moved))
    return best[1]


def _one_shade(image):
    """`image` with the shades hardly apart (FILL_SHADE) that touch each other
    made one, the larger's: the older drawings' own light and dark parts of a
    fill, which showed as a faint patch inside a flat icon."""
    q = (image[..., :3] * 255 + 0.5).astype(np.int64)
    code = np.where(image[..., 3] > 0, q @ np.array([1 << 16, 1 << 8, 1]), -1)
    keys, counts = np.unique(code[code >= 0], return_counts=True)
    if len(keys) < 2:
        return image
    tones = _to_oklab(np.stack([keys >> 16 & 255, keys >> 8 & 255, keys & 255], -1) / 255.0)
    order = [int(i) for i in np.argsort(counts, kind="stable")]
    out = None
    for at, i in enumerate(order[:-1]):
        apart = np.sqrt(((tones - tones[i]) ** 2).sum(-1))
        for j in sorted(order[at + 1:], key=lambda n: apart[n]):
            if apart[j] >= FILL_SHADE:
                break
            mask, other = code == keys[i], code == keys[j]
            if any((_moved(mask, dy, dx) & other).any() for dy, dx in _FOUR):
                out = image.copy() if out is None else out
                out[mask, :3] = np.array([keys[j] >> 16 & 255, keys[j] >> 8 & 255, keys[j] & 255]) / 255.0
                code[mask] = keys[j]
                break
    return image if out is None else out


def _blocks(mask):
    """The pixels of `mask` in a block of 2 x 2 of them: no thin lines."""
    square = mask & _moved(mask, 1, 0) & _moved(mask, 0, 1) & _moved(mask, 1, 1)
    return square | _moved(square, -1, 0) | _moved(square, 0, -1) | _moved(square, -1, -1)


def _near(mask, steps):
    for _step in range(steps):
        mask = mask | (sum(_moved(mask, dy, dx).astype(np.int32) for dy, dx in _EIGHT_STEPS) > 0)
    return mask


def _is_dot(mask, colour, fill):
    """A small shape (2 x 2 px or more all through) of a hue of its own:
    seen by its colour, no line."""
    a, b = _to_oklab(np.array(colour)), _to_oklab(np.array(fill))
    if np.hypot(a[1], a[2]) < 0.07 or np.hypot(a[1] - b[1], a[2] - b[2]) < 0.10:
        return False
    return bool((_blocks(mask) & mask).sum() >= 0.8 * mask.sum())


def _contrast_rule(new, q, solid, fill, keymap, outer, halo):
    """The contrast rule on the colours `new` of a finished drawing."""
    drawn = q[..., :3].astype(np.int64) @ np.array([1 << 16, 1 << 8, 1])
    # A fill all in 2 px strips between its lines (16 px) is one too.
    found = np.unique(keymap[fill])
    for k, n in zip(*np.unique(drawn[solid & ~halo], return_counts=True)):
        if n >= 0.2 * solid.sum() and k not in found:
            strips = solid & ~halo & (drawn == k)
            if (_blocks(strips) & strips).sum() >= 0.6 * n:
                fill, keymap = fill | strips, np.where(strips, k, keymap)
    marks = solid & ~fill & ~outer & ~halo
    if not marks.any() or not fill.any():
        return new
    keys = np.unique(keymap[fill])
    # Bits of a fill too narrow to have an inside are that fill, no lines,
    # and so are its near shades (one step of an old drawing's shading).
    new = new.copy()
    shades = _to_oklab(q[..., :3] / 255.0)
    for k in keys:
        own = _to_oklab(np.array([k >> 16 & 255, k >> 8 & 255, k & 255]) / 255.0)
        alike = marks & (np.sqrt(((shades - own) ** 2).sum(-1)) < FILL_SHADE)
        # (lines drawn in the colour of a small fill elsewhere stay lines)
        bits = (marks & (drawn == k) | alike & _blocks(alike)) & _near(keymap == k, 2)
        if bits.any():
            new[bits] = np.median(new[keymap == k], 0)
            marks &= ~bits
    # Two fills hardly apart are one (the same leftover shading).
    size_of = {int(k): int((keymap == k).sum()) for k in keys}
    tone_of = {int(k): _to_oklab(np.array([k >> 16 & 255, k >> 8 & 255, k & 255]) / 255.0) for k in keys}
    for k in sorted(size_of, key=size_of.get):
        for other in sorted(size_of, key=size_of.get, reverse=True):
            if size_of[other] <= size_of[k] or np.sqrt(((tone_of[k] - tone_of[other]) ** 2).sum()) > FILL_SHADE * .67:
                continue
            near_ = sum(_moved(keymap == other, dy, dx).astype(np.int32) for dy, dx in _FOUR) > 0
            if (near_ & ((keymap == k) | (drawn == k))).any():
                part = (keymap == k) | (drawn == k) & solid & _near(keymap == k, 2)
                new[part] = np.median(new[keymap == other], 0)
            break
    white = marks & (_to_oklab(new)[..., 0] >= CONTRAST_WHITE)
    beside = {int(k): sum(_moved(keymap == k, dy, dx).astype(np.int32) for dy, dx in _FOUR) > 0 for k in keys}
    # White lines between three fills or more (a raster's cells, a mesh) only
    # part them: the fills differ, none goes deeper.
    parting = sum(int((white & near).sum()) >= 2 for near in beside.values()) > 2
    for k in keys if white.any() and not parting else ():
        near = white & beside[int(k)]
        tone = np.median(new[keymap == k], 0)
        if near.sum() >= 2 and _to_oklab(tone)[0] < 0.86:
            new = _deeper_under(new, tone, np.median(new[near], 0))
    tones = {int(k): tuple(np.median(new[keymap == k], 0)) for k in keys}
    code = np.round(new * 255).astype(np.int64) @ np.array([1 << 16, 1 << 8, 1])
    out = new.copy()
    for tone in np.unique(code[marks]):
        same = marks & (code == tone)
        for source in np.unique(drawn[same]):
            mask = same & (drawn == source)
            n = int(mask.sum())
            fills = tuple(tones[k] for k in tones if int((mask & beside[k]).sum()) >= max(2, 0.25 * n))
            if not fills or parting and _to_oklab(new[mask][0])[0] >= CONTRAST_WHITE:
                continue
            # A line between two fills: standing off the one it mostly lies
            # in, else the lighter one, is enough (off both, it went black).
            touch = {k: int((mask & beside[k]).sum()) for k in tones}
            main = max(touch, key=touch.get)
            fills = ((tones[main],) if touch[main] >= 0.6 * sum(touch.values())
                     else (max(fills, key=lambda f: _to_oklab(np.array(f))[0]),))
            # In the fill's own colour it is none (an edge left bare).
            # (by the colour, not the lightness: red on a blue as light is a line)
            apart = np.sqrt(((_to_oklab(new[mask][0]) - _to_oklab(np.array(fills[0]))) ** 2).sum())
            if apart >= 0.02 and not _is_dot(mask, new[mask][0], fills[0]):
                out[mask] = _standing_off(tuple(np.round(new[mask][0], 4)), fills, CONTRAST_MIN)
    return out


def _even(rgb, mode):
    """No colour much stronger than the others: from EVEN_FROM of its hue's
    limit (EVEN_GOLD, EVEN_ORANGE, EVEN_BLUE, EVEN_MAX) the chroma levels off below it."""
    lab = _to_oklab(rgb)
    chroma = np.hypot(lab[..., 1], lab[..., 2])
    hue = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360
    top = np.where((hue > GOLD_HUES[0]) & (hue < GOLD_HUES[1]), EVEN_GOLD[mode],
                   np.where((hue > 235) & (hue < 280), EVEN_BLUE[mode],
                            np.where((hue > 38) & (hue <= GOLD_HUES[0]), EVEN_ORANGE[mode], EVEN_MAX[mode])))
    knee, room = top * EVEN_FROM, top * (1 - EVEN_FROM)
    level = np.where(chroma > knee, knee + room * np.tanh((chroma - knee) / room), chroma)
    lab[..., 1:] *= (level / np.maximum(chroma, 1e-6))[..., None]
    return np.where((chroma > knee)[..., None], _from_oklab(lab), rgb)


def _rim(lines, outer, drawn, width, clear):
    """The pixels of outlines `width` px wide: the line pixels at the
    drawing's outside, and those behind them in the same colour. (Taken for
    lines inside the shape, they made a darker frame a pixel in from the
    edge on scaled screens, where lines are 2 or 3 px wide.)"""
    rim = lines & outer
    # The corners of a stepped outline touch the outside only diagonally:
    # left out, they stood as dark dots along slanted edges.
    corner = np.zeros_like(rim)
    for dy, dx in _EIGHT_STEPS:
        corner |= _moved(clear, dy, dx)
    for step in range(width):
        grown = rim.copy()
        for dy, dx in _EIGHT_STEPS:
            same = np.abs(_moved(drawn, dy, dx) - drawn).max(-1) <= (60 if step == 0 and not (dy and dx) else 6)
            grown |= lines & _moved(rim, dy, dx) & same & (corner if step == 0 else True)
        rim = grown
        if step == 0:
            # and those in the angle of a step (two edge pixels beside them)
            level = _moved(rim, 0, 1) | _moved(rim, 0, -1)
            rim = rim | (lines & level & (_moved(rim, 1, 0) | _moved(rim, -1, 0)))
    # Crumbs of the outline left behind it: one or two pixels in its colour.
    rest = lines & ~rim
    count = sum((_moved(rest, dy, dx) & rest).astype(np.int32) for dy, dx in _EIGHT_STEPS)
    pair = np.zeros_like(rest)
    for dy, dx in _EIGHT_STEPS:
        pair |= _moved(rest & (count == 1), dy, dx)
    crumb = rest & (np.ptp(drawn[..., :3], axis=-1) > 45) & ((count == 0) | (count == 1) & pair)
    touch = crumb & _like_beside(drawn, rim)
    for dy, dx in _EIGHT_STEPS:
        touch |= crumb & _moved(touch, dy, dx)
    return rim | touch


def _like_beside(drawn, rim):
    """Pixels coloured much as an edge pixel right beside them."""
    out = np.zeros(rim.shape, bool)
    for dy, dx in _FOUR:
        out |= _moved(rim, dy, dx) & (np.abs(_moved(drawn, dy, dx) - drawn).max(-1) <= 60)
    return out


def _thin_edges(rim, cores, lab, width):
    """{edge pixel: the pixel inside whose colour it takes}: bars and small
    boxes too thin to hold a fill besides their edges: without this they
    showed as a dark frame round a light line."""
    out = {}
    size = rim.shape[0]
    near = [(dy, dx) for dy in range(-3, 4) for dx in range(-3, 4)]
    near.sort(key=lambda o: o[0] ** 2 + o[1] ** 2)
    chroma = np.hypot(lab[..., 1], lab[..., 2])
    for y, x in np.argwhere(rim):
        for dy, dx in near:
            v, u = y + dy, x + dx
            if not (0 <= v < size and 0 <= u < size and cores[v, u]):
                continue
            turn = math.degrees(math.atan2(lab[v, u, 2], lab[v, u, 1]) - math.atan2(lab[y, x, 2], lab[y, x, 1]))
            alike = (abs((turn + 180) % 360 - 180) < 30 if min(chroma[v, u], chroma[y, x]) > 0.04
                     else max(chroma[v, u], chroma[y, x]) < 0.07 and lab[v, u, 0] < 0.9)
            # Grey ones right behind the edge, no farther: a page's outline
            # must not take the colour of the text lines beside it.
            alike = alike and (chroma[y, x] > 0.04 or max(abs(dy), abs(dx)) <= width)
            if alike and lab[v, u, 0] > lab[y, x, 0] + 0.03:
                out[(int(y), int(x))] = (v, u)
            break
    return out


def _own_tone(fill, ok, direction):
    """`fill` moved darker (-1) or lighter (+1) in OKLab L, .005 a step, hue
    and chroma kept, until ok(colour)."""
    lab = _to_oklab(fill)
    for _step in range(200):
        colour = _from_oklab(lab)
        if ok(colour):
            return colour
        lab[0] += 0.005 * direction
        if not 0.02 < lab[0] <= 1.0:
            break
    return _from_oklab(lab)


def _calm_edge(fill, mode, page):
    if _ratio(fill, page) >= CALM_BARE_FROM:
        return fill
    if mode == "dark":
        if _to_oklab(fill)[0] > 0.88:
            return _own_tone(fill, lambda c: _ratio(c, fill) >= CALM_EDGE_DARK, -1)
        return _own_tone(fill, lambda c: _ratio(c, fill) >= CALM_EDGE_DARK and _ratio(c, page) >= CALM_EDGE_PAGE, +1)
    return _own_tone(fill, lambda c: _ratio(c, fill) >= CALM_EDGE_FILL and _ratio(c, page) >= CALM_EDGE_PAGE, -1)


def _calm_inner(fill, target):
    return _own_tone(fill, lambda c: _ratio(c, fill) >= target, -1 if _to_oklab(fill)[0] > 0.45 else +1)


@functools.lru_cache(maxsize=4096)
def _calm_line(key, kind, mode, small, page):
    """The colour of a line (kind 0 outer edge, 1 ink on paper, 2 inner
    line) of the fill coloured `key` (0xRRGGBB) on the page `page` (RGB
    0-1): worked out once per colour, then shared by every icon and size
    (colours repeat)."""
    under = np.array([(key >> 16) & 255, (key >> 8) & 255, key & 255]) / 255
    lf = _to_oklab(under)
    base = _calm_soften(under, mode == "light" or float(np.hypot(lf[1], lf[2])) > 0.03, mode)
    if kind == 0:
        return _calm_edge(base, mode, np.array(page))
    if kind == 1:
        return _calm_inner(base, CALM_INK + (CALM_INK_SMALL_EXTRA if small else 0.0))
    return _calm_inner(base, CALM_INNER_16 if small else CALM_INNER)


def _moved(mask, dy, dx):
    out = np.zeros_like(mask)
    h, w = mask.shape
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = mask[ys, xs]
    return out


def _owners(keymap, keys):
    """Each pixel's fill: the fill colour most common among its 8
    neighbours, else among those of its neighbours (-1: none near)."""
    size = keymap.shape[0]
    if not keys:
        return np.full((size, size), -1, np.int64)
    near = np.stack([sum(_moved(keymap == k, dy, dx).astype(np.int32) for dy, dx in _EIGHT_STEPS)
                     for k in keys], -1)
    far = np.stack([sum(_moved(near[..., i] > 0, dy, dx).astype(np.int32) for dy, dx in _EIGHT_STEPS)
                    for i in range(len(keys))], -1)
    keys = np.array(keys)
    return np.where(near.max(-1) > 0, keys[near.argmax(-1)],
                    np.where(far.max(-1) > 0, keys[far.argmax(-1)], -1))


@functools.lru_cache(maxsize=4096)
def _page_tone(colour, page):
    """`colour` (RGB 0-1) lifted in its own tone until it stands off the
    dark `page`."""
    lab = _to_oklab(np.array(colour))
    need = CALM_DARK_PAGE_NEUTRAL if np.hypot(lab[1], lab[2]) <= 0.045 else CALM_DARK_PAGE_COLOUR
    if _ratio(colour, page) >= need:
        return None
    return tuple(_own_tone(np.array(colour), lambda c: _ratio(c, page) >= need, +1))


def _off_page(new, q, on, outer, page):
    """On dark themes: the colours that lie on the page itself (at least
    CALM_DARK_PAGE_SHARE of their pixels at the drawing's outside), lifted
    where they would sink into it."""
    drawn = (q[..., 0] << 16) | (q[..., 1] << 8) | q[..., 2]
    for key in np.unique(drawn[on & outer]):
        mask = on & (drawn == key)
        if (mask & outer).sum() < CALM_DARK_PAGE_SHARE * mask.sum():
            continue
        # One drawn colour may show in several tones (edges of two fills).
        for tone in {tuple(np.round(c, 4)) for c in new[mask]}:
            lifted = _page_tone(tone, page)
            if lifted is not None:
                new[mask & (np.abs(new - np.array(tone)).max(-1) < 1e-3)] = lifted
    return new


def calm(image, mode="light", page=None, line=1):
    """The calm look's colours on a finished icon (see above), in place of
    the drawn ones, judged against the theme's `page` (RGB 0-1; default
    CALM_PAGE[mode]); shapes untouched. `line`: how many pixels wide the
    drawing's outlines are."""
    page = tuple(float(v) for v in (CALM_PAGE[mode] if page is None else page))
    size = image.shape[0]
    solid = image[..., 3] > 0
    if not solid.any():
        return image
    image = _one_shade(image)
    rgb = image[..., :3].astype(np.float64)
    regions = _fill_regions(image)
    fill = np.zeros((size, size), bool)
    keymap = np.full((size, size), -1, np.int64)
    for k, mask in regions:
        fill |= mask
        keymap[mask] = k
    lab = _to_oklab(rgb)
    chroma = np.hypot(lab[..., 1], lab[..., 2])
    new = _calm_soften(rgb, (fill & (mode == "light")) | (chroma > 0.03), mode)
    q = (rgb * 255 + 0.5).astype(np.int32)
    halo = np.zeros((size, size), bool)
    for colour in CALM_HALOS:
        halo |= (q[..., 0] == colour[0]) & (q[..., 1] == colour[1]) & (q[..., 2] == colour[2])
    owner = _owners(keymap, sorted({k for k, _mask in regions}))
    big, dim = set(), np.zeros((size, size), bool)
    if mode == "dark":
        area = {}
        for k, mask in regions:
            area[k] = area.get(k, 0) + int(mask.sum())
        big = {k for k, n in area.items() if n >= CALM_DARK_AREA * size * size}
        for k, mask in regions:
            if k in big:
                dim |= mask
    pad = np.pad(solid, 1)
    outer = ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    rim = _rim(solid & ~fill & ~halo, outer, q, line, ~solid)
    beside_fill = np.zeros_like(fill)
    for dy, dx in _EIGHT_STEPS:
        beside_fill |= _moved(fill, dy, dx)
    # (An outline with its fill beside it is no thin bar: where an inner line
    # met it, it took that line's colour.)
    thin = _thin_edges(rim & ~beside_fill, solid & ~fill & ~halo & ~rim, lab, line)
    # Lines of a fill, all pixels at once (no per-pixel Python: speed).
    ys, xs = np.nonzero(solid & ~fill & ~halo & (owner >= 0))
    if len(ys):
        k = owner[ys, xs]
        under = np.stack([(k >> 16) & 255, (k >> 8) & 255, k & 255], -1) / 255
        lf, lp = _to_oklab(under), lab[ys, xs]
        cf, cp = np.hypot(lf[:, 1], lf[:, 2]), chroma[ys, xs]
        hue = np.abs((np.degrees(np.arctan2(lp[:, 2], lp[:, 1])) - np.degrees(np.arctan2(lf[:, 2], lf[:, 1]))
                      + 180) % 360 - 180)
        mark = (cp > cf + 0.05) & (cf < 0.04)
        lines = (lp[:, 0] < lf[:, 0] - 0.04) & ((cp < 0.06) | (cf < 0.04) | (hue < 40)) & ~mark
        edge = rim[ys, xs]
        ink = ~edge & (lp[:, 0] < 0.6) & (cp < 0.06) & (lf[:, 0] > 0.85)
        kind = np.where(edge, 0, np.where(ink, 1, 2))
        for i in np.nonzero(lines)[0]:
            new[ys[i], xs[i]] = _calm_line(int(k[i]), int(kind[i]), mode, size <= 16, page)
            if mode == "dark" and int(k[i]) in big:
                dim[ys[i], xs[i]] = True
    for target, source in thin.items():
        new[target] = new[source]
    if mode == "dark":
        lab = _to_oklab(new)
        neutral = np.hypot(lab[..., 1], lab[..., 2]) <= CALM_DARK_NEUTRAL
        # Neutral surfaces: lighter than CALM_DARK_FROM come down (glare).
        high = dim & neutral & (lab[..., 0] > CALM_DARK_FROM)
        lab[..., 0] = np.where(high, CALM_DARK_FROM + (lab[..., 0] - CALM_DARK_FROM) * CALM_DARK_KEEP, lab[..., 0])
        # Coloured surfaces: lightness capped softly, colour kept stronger.
        rich = dim & ~neutral
        cap = rich & (lab[..., 0] > CALM_DARK_CAP)
        lab[..., 0] = np.where(cap, CALM_DARK_CAP + (lab[..., 0] - CALM_DARK_CAP) * CALM_DARK_CAP_KEEP, lab[..., 0])
        chroma = np.hypot(lab[..., 1], lab[..., 2])
        gain = np.minimum(CALM_DARK_CHROMA_UP, CALM_DARK_CHROMA_MAX / np.maximum(chroma, 1e-6))
        lab[..., 1:] = np.where(rich[..., None], lab[..., 1:] * gain[..., None], lab[..., 1:])
        changed = high | rich
        new = np.where(changed[..., None], _from_oklab(lab), new)
        # Lines and small marks: never more colour than CALM_DARK_TOP (amber
        # and red edges glowed at small sizes).
        lab = _to_oklab(new)
        chroma = np.hypot(lab[..., 1], lab[..., 2])
        loud = chroma > CALM_DARK_TOP
        lab[..., 1:] *= np.where(loud, CALM_DARK_TOP / np.maximum(chroma, 1e-6), 1.0)[..., None]
        new = np.where(loud[..., None], _from_oklab(lab), new)
        new = _off_page(new, q, solid & ~halo & (lab[..., 0] > CALM_DARK_HALO_L), outer, page)
    new = _contrast_rule(_even(new, mode), q, solid, fill, keymap, outer | rim, halo)
    if CALM_KEEP:
        keep = np.zeros((size, size), bool)
        for colour in CALM_KEEP:
            keep |= np.abs(q[..., :3] - np.array(colour)).max(-1) <= 3
        keep &= ~rim | outer      # the outline's inner corners go with it
        new = np.where(keep[..., None], rgb, new)
    out = image.copy()
    out[..., :3] = np.where(solid[..., None], new, image[..., :3]).astype(image.dtype)
    return out


# ---- Shading (side branch shading-v1.9, 10.12.2026) -----------------------------
# Light from the top left, as on desktop ribbons. Only the colours of filled
# areas change; no pixel is added, moved or cleared, so every shape, line and
# space stays exactly as drawn. A fill is a solid region of one colour with
# an inside (a pixel whose 8 neighbours are all in it): 1-2 px lines,
# outlines and halos have none and keep their one colour.
#  - Gradient (every size): each fill colour lighter at the top, darker at
#    the bottom, tilted a little towards the lower right, +/- SHADE_LIGHT
#    around the drawn colour, so its average stays the drawn colour. Up to
#    SHADE_TWO_TONE px it is two tones (upper part lighter, lower part as
#    drawn): a smooth blend over 6-12 px only bands or blurs.
#  - Shadow (from SHADOW_FROM px): the fill's own bottom and right edge
#    pixels, solid, SHADOW_DARKER darker: the thickness under the light.
SHADE = os.environ.get("STUDIO_SHADE", "1") != "0"
SHADE_LIGHT = 0.03         # calm look (10.12.2026): almost flat, was .07
SHADE_TILT = 0.25          # share of the gradient running left to right
SHADE_TWO_TONE = 16
SHADOW_FROM = 10 ** 6      # never: calm look, no hard shadow (was 32 px)
SHADOW_DARKER = 0.16


def _fill_regions(image):
    """Same-colour solid regions (4-connected) that have an inside pixel:
    a list of (colour key, boolean mask)."""
    size = image.shape[0]
    solid = image[..., 3] >= 0.999
    q = (image[..., :3].clip(0, 1) * 255 + 0.5).astype(np.int32)
    key = (q[..., 0] << 16) | (q[..., 1] << 8) | q[..., 2]
    key = np.where(solid, key, -1)
    # 4-connected labels by min-label propagation (vectorised)
    big = size * size
    label = np.where(key >= 0, np.arange(big, dtype=np.int32).reshape(size, size), big)
    same_v = (key[1:, :] == key[:-1, :]) & (key[1:, :] >= 0)
    same_h = (key[:, 1:] == key[:, :-1]) & (key[:, 1:] >= 0)
    while True:
        new = label.copy()
        m = np.minimum(label[1:, :], label[:-1, :])
        new[1:, :] = np.where(same_v, np.minimum(new[1:, :], m), new[1:, :])
        new[:-1, :] = np.where(same_v, np.minimum(new[:-1, :], m), new[:-1, :])
        m = np.minimum(new[:, 1:], new[:, :-1])
        new[:, 1:] = np.where(same_h, np.minimum(new[:, 1:], m), new[:, 1:])
        new[:, :-1] = np.where(same_h, np.minimum(new[:, :-1], m), new[:, :-1])
        if np.array_equal(new, label):
            break
        label = new
    ids = np.unique(label[label < big])
    remap = np.full(big + 1, -1, np.int32)
    remap[ids] = np.arange(len(ids), dtype=np.int32)
    label = remap[label]
    flat = key.ravel()
    regions = [int(flat[i]) for i in ids]
    out = []
    pad = np.pad(label, 1, constant_values=-1)
    inner = np.ones((size, size), bool)
    for dy in (0, 1, 2):
        for dx in (0, 1, 2):
            inner &= pad[dy:dy + size, dx:dx + size] == label
    inner &= label >= 0
    for n, k in enumerate(regions):
        mask = label == n
        if (inner & mask).any():
            out.append((k, mask))
    return out


def shade(image):
    size = image.shape[0]
    regions = _fill_regions(image)
    if not regions:
        return image
    out = image.copy()
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    d = (1 - SHADE_TILT) * yy + SHADE_TILT * xx
    # one gradient per fill colour, over all its regions together, so a
    # fill split by a line (table rows, cells) shades as one surface
    by_key = {}
    for k, mask in regions:
        by_key[k] = by_key.get(k, np.zeros_like(mask)) | mask
    for k, mask in by_key.items():
        vals = d[mask]
        lo, hi = float(vals.min()), float(vals.max())
        if hi - lo < 1:
            continue
        t = (d - lo) / (hi - lo)
        rgb = image[..., :3][mask]
        tm = t[mask][:, None]
        if size <= SHADE_TWO_TONE:
            lit = tm < 0.5
            new = np.where(lit, rgb + (1 - rgb) * SHADE_LIGHT, rgb)
        else:
            f = SHADE_LIGHT * (1 - 2 * tm)
            new = np.where(f > 0, rgb + (1 - rgb) * f, rgb * (1 + f))
        out[..., :3][mask] = new
    if size >= SHADOW_FROM:
        for _k, mask in regions:
            m = np.pad(mask, 1)
            below, above = m[2:, 1:-1], m[:-2, 1:-1]
            right, left = m[1:-1, 2:], m[1:-1, :-2]
            rim = mask & ((~below & above) | (~right & left))
            out[..., :3][rim] = out[..., :3][rim] * (1 - SHADOW_DARKER)
    return out


# ---- Anti-aliased marks (round 7, 10.12.2026) -----------------------------------
# Letters and numbers are real font glyphs (studio_pxkit.G.glyph, Inter's
# outlines): smooth, never forced solid pixel by pixel. studio_pxicons.svg
# moves them (and the pixel marks drawn after them, such as a strike line)
# out of the drawing into AA.layers[px]; finish_icon lays them over the
# finished icon, anti-aliased, inside a badge's hole mask.
DRAWN_BADGES = set()   # badges drawn into the icon (studio_icons.COLOR_BADGE_MARKS): no speck clean-up
AA = threading.local()
AA_LOW, AA_SPAN = 0.12, 0.76


def aa_clear():
    AA.layers = {}
    AA.circles = {}
    AA.steps = {}
    AA.curves = {}
    AA.canvas = None


# ---- Smooth circles (v2.0, user: "all the circle icons smooth") -----------------
# Every circle a pixel drawing uses (studio_pxkit.disc_set, so rings, dots,
# discs, a disc's inner edge line) is recorded with its true centre and
# diameter. On the finished icon (colours, shading done) each pixel that
# circle's true edge crosses takes the colours on its two sides in
# proportion to how much of the pixel lies inside (exact coverage, 5 x 5
# samples): the colour inside is the pixel's own (if inside the drawn disc)
# or the next pixel inwards, the colour outside likewise (maybe clear).
# Only where the two differ and the inside one is solid, so a circle under
# a badge's hole, hidden under its own colour or covered by another shape
# stays as it is. Straight parts (cuts, ticks, hands) are untouched.
SMOOTH_CIRCLES = os.environ.get("STUDIO_CIRCLES", "1") != "0"
CIRCLE_MIN = 6          # smaller dots stay crisp
_CIRCLE_SAMPLES = (np.arange(5) + .5) / 5 - .5 if np is not None else None


_RADIUS_SHIFTS = (0.0, -.25, .25, -.5, .5, -.75, .75, -1.0, 1.0, -1.25, 1.25, -1.5, 1.5)


def smooth_circles(image, circles, hole=None, steps=None):
    """(image, changed mask): `image` with the recorded circles' edges
    anti-aliased (later circles drawn over earlier ones win). Circles of
    pixel drawings (disc_set: its pixels are exactly those whose centre is
    inside) take the colours from the pixel itself and the next one across
    the edge; circles of vector drawings (their pixels only roughly follow
    the arc) from the nearest solid pixel clearly inside and the nearest
    pixel clearly outside, and their whole edge band is redrawn (bulges
    and dents of up to a pixel go), only where a pixel shows one of the
    two colours. `hole`: a badge's hole (never drawn into). `steps`: the
    drawing step that last painted each pixel (studio_pxkit.G): a pixel
    circle with known steps only touches its own pixels and those painted
    before it (never a shape drawn over it afterwards)."""
    size = image.shape[0]
    out = image.copy()
    order = None
    if steps:
        order = np.zeros((size, size), np.int64)
        for (x, y), n in steps.items():
            if 0 <= x < size and 0 <= y < size:
                order[y, x] = n
    done = np.zeros((size, size), bool)
    prem = np.concatenate([image[..., :3] * image[..., 3:4], image[..., 3:4]], -1)
    seen = set()
    for rec in reversed(circles):
        cx, cy, rad = rec[:3]
        span = rec[3] if len(rec) == 4 else None   # vector arcs: (start angle, length)
        drawn = (rec[5], rec[6]) if len(rec) == 7 and rec[5] is not None else None
        vector = span is not None
        key = (round(cx, 3), round(cy, 3), round(rad, 3), span)
        if 2 * rad < CIRCLE_MIN or key in seen:
            continue
        seen.add(key)
        r2 = rad * rad
        x0, x1 = max(0, int(cx - rad) - 3), min(size, int(cx + rad) + 4)
        y0, y1 = max(0, int(cy - rad) - 3), min(size, int(cy + rad) + 4)
        if x0 >= x1 or y0 >= y1:
            continue
        ys, xs = np.mgrid[y0:y1, x0:x1]
        dx, dy = xs + .5 - cx, ys + .5 - cy
        sx = dx[..., None, None] + _CIRCLE_SAMPLES[None, None, :, None]
        sy = dy[..., None, None] + _CIRCLE_SAMPLES[None, None, None, :]
        cov = (sx * sx + sy * sy <= r2).mean((-1, -2))
        rho = np.hypot(dx, dy)
        own = prem[y0:y1, x0:x1]
        if vector:
            along = ~done[y0:y1, x0:x1]
            if span[1] < 2 * math.pi - 1e-6:       # a partial arc: only along it, a pixel short of its ends
                trim = min(span[1] / 2, 1.0 / max(rad, 1e-6))
                ang = (np.arctan2(dy, dx) - span[0] - trim) % (2 * math.pi)
                along &= ang <= span[1] - 2 * trim
            # The drawn edge can sit up to a pixel or so off the arc (lines
            # widened on large icons): the radius the pixels follow best.
            best = None
            for shift in _RADIUS_SHIFTS:
                r_try = rad + shift
                if r_try <= 1:
                    continue
                band = along & (np.abs(rho - r_try) < 1.2)
                c_in, f_in = _nearest_across(prem, xs, ys, cx, cy, r_try, inward=True)
                c_out, f_out = _nearest_across(prem, xs, ys, cx, cy, r_try, inward=False)
                close_in = np.abs(own - c_in).max(-1) < 0.06
                close_out = np.abs(own - c_out).max(-1) < 0.06
                ok = band & f_in & f_out & (close_in ^ close_out)
                agree = int((ok & (close_in == (rho <= r_try))).sum()) - int((ok & (close_in != (rho <= r_try))).sum())
                # the drawn radius unless another fits clearly better
                if best is None or agree > best[0] + max(2, .05 * int(band.sum())):
                    best = (agree, r_try, band, c_in, c_out, f_in & f_out, close_in, close_out)
            _agree, r_fit, band, c_in, c_out, found, close_in, close_out = best
            r2 = r_fit * r_fit
            sx = dx[..., None, None] + _CIRCLE_SAMPLES[None, None, :, None]
            sy = dy[..., None, None] + _CIRCLE_SAMPLES[None, None, None, :]
            cov = (sx * sx + sy * sy <= r2).mean((-1, -2))
            # a pixel gains or gives up at most about half its coverage:
            # gaps (a badge's hole) are never painted over
            use = band & found & ((close_in & (cov >= .4)) | (close_out & (cov <= .6)))
            # clear pixels well inside the arc (a badge's hole, a gap) and
            # their neighbours stay as drawn
            gap = (own[..., 3] < .5) & (rho <= r_fit - .7)
            if gap.any():
                pad = np.pad(gap, 1)
                near = np.zeros_like(gap)
                for oy in (0, 1, 2):
                    for ox in (0, 1, 2):
                        near |= pad[oy:oy + gap.shape[0], ox:ox + gap.shape[1]]
                use &= ~near
            if hole is not None:
                use &= ~hole[y0:y1, x0:x1]
        else:
            band = (cov > 0) & (cov < 1) & ~done[y0:y1, x0:x1]
            inside = dx * dx + dy * dy <= r2
            safe = np.maximum(rho, 1e-6)
            ux, uy = dx / safe, dy / safe
            other = np.zeros_like(own)
            found = np.zeros(own.shape[:2], bool)
            for step in (1.0, 1.5, 2.0):             # the nearest pixel across the edge
                sign = np.where(inside, 1.0, -1.0)
                nx = np.floor(xs + .5 + sign * ux * step).astype(int)
                ny = np.floor(ys + .5 + sign * uy * step).astype(int)
                n_in = (nx + .5 - cx) ** 2 + (ny + .5 - cy) ** 2 <= r2
                inb = (nx >= 0) & (nx < size) & (ny >= 0) & (ny < size)
                ok = ~found & (n_in != inside) & (inb | inside)   # off the square: clear, outwards only
                val = np.where(inb[..., None], prem[ny.clip(0, size - 1), nx.clip(0, size - 1)], 0.0)
                other = np.where(ok[..., None], val, other)
                found |= ok
            c_in = np.where(inside[..., None], own, other)
            c_out = np.where(inside[..., None], other, own)
            use = band & found
            if drawn is not None and order is not None:
                # inside: still this circle's paint; outside: painted before it
                mine = order[y0:y1, x0:x1]
                across = np.zeros_like(mine)
                for step in (1.0, 1.5, 2.0):
                    sign = np.where(inside, 1.0, -1.0)
                    nx = np.floor(xs + .5 + sign * ux * step).astype(int).clip(0, size - 1)
                    ny = np.floor(ys + .5 + sign * uy * step).astype(int).clip(0, size - 1)
                    n_in = (nx + .5 - cx) ** 2 + (ny + .5 - cy) ** 2 <= r2
                    across = np.where((n_in != inside) & (across == 0), order[ny, nx], across)
                o_in = np.where(inside, mine, across)
                o_out = np.where(inside, across, mine)
                use &= (o_in >= drawn[0]) & (o_in <= drawn[1]) & (o_out < drawn[0])
        use &= (c_in[..., 3] >= 0.999) & (np.abs(c_in - c_out).max(-1) > 0.05)
        if not use.any():
            continue
        mix = cov[..., None] * c_in + (1 - cov[..., None]) * c_out
        a = mix[..., 3:4]
        rgb = np.where(a > 1e-6, mix[..., :3] / np.maximum(a, 1e-6), 0.0)
        blk = out[y0:y1, x0:x1]
        blk[use] = np.concatenate([rgb, a], -1)[use]
        done[y0:y1, x0:x1] |= use
    return out, done


_NEAR = sorted(((ox, oy) for ox in range(-3, 4) for oy in range(-3, 4)), key=lambda o: o[0] ** 2 + o[1] ** 2)


def _nearest_across(prem, xs, ys, cx, cy, rad, inward):
    """For each pixel of the block, the colour of the nearest pixel (within
    3 px) clearly inside the circle (centre .4 to 1 px in, solid) or
    clearly outside it (.4 to 1 px out; off the square counts as clear), and
    whether one was found."""
    size = prem.shape[0]
    colour = np.zeros(xs.shape + (4,))
    found = np.zeros(xs.shape, bool)
    for ox, oy in _NEAR:
        nx, ny = xs + ox, ys + oy
        r = np.hypot(nx + .5 - cx, ny + .5 - cy)
        inb = (nx >= 0) & (nx < size) & (ny >= 0) & (ny < size)
        val = np.where(inb[..., None], prem[ny.clip(0, size - 1), nx.clip(0, size - 1)], 0.0)
        # only the next layer (a 1 px stroke is never jumped across)
        if inward:
            ok = inb & (r <= rad - .4) & (r >= rad - 1.0) & (val[..., 3] >= 0.999)
        else:
            ok = (r >= rad + .4) & (r <= rad + 1.0)
        ok &= ~found
        colour = np.where(ok[..., None], val, colour)
        found |= ok
    return colour, found


def _masked_area(svg, size):
    """Coverage of a badged icon's masked group (all but the badge's hole):
    the hole's shape, without the badge drawn after it."""
    whole = re.sub(r"<image\b[^>]*/>", f'<rect width="{size}" height="{size}" fill="#ffffff"/>', svg)
    end = whole.find("</g>", whole.index('mask="url(#b)"'))
    if end >= 0:
        whole = whole[:end + 4] + "</svg>"
    return _plain_raster(whole, size)[..., 3]


def _aa_over(svg, size, image, mode="light", page=None):
    frags = getattr(AA, "layers", {}).pop(size, None)
    if not frags:
        return image
    # Halos (HALO_CUT's colour) cut what lies below them, the rest is laid over.
    group, cut = [], False
    for frag in frags + [None]:
        halo = frag is not None and "#fefefe" in frag.lower()
        if group and (frag is None or halo != cut):
            image = _aa_layer(svg, size, image, group, cut, mode, page)
            group = []
        group.append(frag)
        cut = halo
    return image


CALM_DARK_GLYPH = 4.3   # contrast of the glyph layer's marks on a dark page


def _glyphs_off_page(rgb, oa, under, page):
    """On dark themes: glyph layer colours (thin strokes, letters) lying
    mostly on the page itself, lifted in their own tone until they read."""
    solid = oa > 0.95
    if not solid.any():
        solid = oa > 0.5
    keys = (rgb * 255 + 0.5).astype(np.int32)
    keys = (keys[..., 0] << 16) | (keys[..., 1] << 8) | keys[..., 2]
    for key in np.unique(keys[solid]):
        tone = np.array([key >> 16 & 255, key >> 8 & 255, key & 255], np.float32) / 255
        mask = (oa > 0) & (np.abs(rgb - tone).max(-1) < 0.05)
        if not mask.any() or under[mask].mean() > 0.6 or _ratio(tuple(tone), page) >= CALM_DARK_GLYPH:
            continue
        lab = _to_oklab(np.array(tone))
        if lab[0] < CALM_DARK_HALO_L:
            continue
        # On another shape of the same layer (a clock's hands on its face).
        ring = _dilated(mask) & ~mask
        if ring.any() and (oa[ring] > 0.9).mean() > 0.7:
            continue
        rgb[mask] = _own_tone(np.array(tone), lambda c: _ratio(c, page) >= CALM_DARK_GLYPH, +1)
    return rgb


def _glyphs_on_fill(rgb, oa, image):
    """The contrast rule for glyph layer colours lying mostly on fills."""
    solid = oa > 0.95
    if not solid.any():
        solid = oa > 0.5
    under = image[..., 3] > 0.9
    keys = (rgb * 255 + 0.5).astype(np.int32)
    keys = (keys[..., 0] << 16) | (keys[..., 1] << 8) | keys[..., 2]
    for key in np.unique(keys[solid]):
        tone = np.array([key >> 16 & 255, key >> 8 & 255, key & 255], np.float32) / 255
        mask = (oa > 0) & (np.abs(rgb - tone).max(-1) < 0.05)
        # Blends of two colours are none of the drawing's.
        if (keys[solid] == key).sum() < 0.1 * solid.sum() or under[mask].mean() < 0.6:
            continue
        # The colour most of the glyph lies on (shading's tints are one).
        below = image[mask & under][:, :3]
        codes = np.round(below * 12).astype(np.int64) @ np.array([10000, 100, 1])
        most = np.bincount(np.unique(codes, return_inverse=True)[1].ravel())
        fill = np.median(below[np.unique(codes, return_inverse=True)[1].ravel() == most.argmax()], 0)
        if _to_oklab(tone)[0] >= CONTRAST_WHITE and _to_oklab(fill)[0] < 0.88:
            if (np.abs(below - fill).max(-1) < 0.12).mean() < 0.6:
                continue
            image[..., :3] = _deeper_under(image[..., :3], fill, tone)
            continue
        if (np.abs(below - fill).max(-1) < 0.12).mean() < 0.6:
            continue                                # across several fills
        moved = _standing_off(tuple(float(v) for v in np.round(tone, 4)), (tuple(float(v) for v in np.round(fill, 3)),),
                              CONTRAST_MIN)
        rgb[mask] = moved
    return rgb


def _aa_layer(svg, size, image, frags, cut, mode="light", page=None):
    over = _plain_raster(f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
                         f'viewBox="0 0 {size} {size}">{"".join(frags)}</svg>', size)
    rgb, oa = over[..., :3], over[..., 3]
    oa = np.clip((oa - AA_LOW) / AA_SPAN, 0, 1)   # edges a little firmer: smooth, not soft
    light = (rgb.max(-1) + rgb.min(-1)) / 2
    neutral = (rgb.max(-1) - rgb.min(-1)) < 0.08
    rgb[(oa > 0) & (light < 0.3) & neutral] = np.array(studio_sharp.INK, np.float32)
    if 'mask="url(#b)"' in svg:
        oa = oa * _masked_area(svg, size)
    if cut:
        out = image.copy()
        out[..., 3] *= 1 - oa
        return out
    if CALM:
        rgb = _even(rgb, mode).astype(np.float32)
    if mode == "dark" and CALM:
        rgb = _glyphs_off_page(rgb, oa, image[..., 3], tuple(float(v) for v in (CALM_PAGE[mode] if page is None else page)))
    if CALM:
        image = image.copy()
        rgb = _glyphs_on_fill(rgb, oa, image)
    ia = image[..., 3]
    out_a = oa + ia * (1 - oa)
    out = np.zeros_like(image)
    safe = np.maximum(out_a, 1e-6)[..., None]
    out[..., :3] = (rgb * oa[..., None] + image[..., :3] * (ia * (1 - oa))[..., None]) / safe
    out[..., 3] = out_a
    return out


# ---- Smoothed diagonals (10.12.2026) -------------------------------------------
# Both kinds of drawing (vector drawings hinted by studio_sharp, and the
# pixel drawings of studio_pixel / studio_pxicons) reach finish_icon as solid
# pixels, so their slanted edges, curves and circles step like a staircase.
# smooth_edges gives those staircases back their line, the way
# morphological antialiasing does, on the finished pixels: where runs of
# pixels meet in 1 px steps (a staircase: at least one short run with a step
# at both ends), the edge is rebuilt as the line through the steps'
# midpoints, and the pixels it crosses take their share of coverage.
# Everything else stays exactly as drawn: straight edges, square corners,
# single 1 px jogs and corner cuts, symmetry, colours. A 1 px line or
# outline is never weakened or tinted (only faint pixels added beside it),
# so every line keeps its 1 px weight. Works on whatever pixel size is
# drawn, so on every icon size and screen scale.
SMOOTH_EDGES = os.environ.get("STUDIO_SMOOTH", "1") != "0"
SMOOTH_STRENGTH = 1.0   # share of the rebuilt line's coverage used
SMOOTH_ADD_MAX = 0.55   # most coverage a clear pixel takes
SMOOTH_CUT_MAX = 0.45   # most coverage a solid pixel gives up
SMOOTH_MIX_MAX = 0.40   # most of a neighbouring colour mixed into a pixel
# An even 45 degree staircase: smoothed fully on the drawing's outline
# (user, 10.12.2026: every curve and slant smooth), colours inside the
# drawing mixed across it at SMOOTH_45_MIX.
SMOOTH_45 = 1.0
SMOOTH_45_MIX = 0.5   # colours mixed across a 45 degree step at this share
SMOOTH_SMALL = 20     # px: icons this small mix colours only into areas 3 px deep


def _run_ends(m):
    """Bottom edges of mask `m` (drawn above, clear below), padded by 2:
    {row: [(x0, x1, left, right)]}, each end +1 (the edge steps 1 px
    outwards past it), -1 (1 px inwards) or 0 (a corner: no step).
    (v2.0: worked out for all rows at once; same table as before.)"""
    h = m.shape[0] - 2
    if h <= 2:
        return {}
    edge = (m[2:h] & ~m[3:h + 1]).view(np.int8)
    step = np.diff(edge, axis=1, prepend=0, append=0)
    rows, x0s = np.nonzero(step == 1)
    _rows, x1s = np.nonzero(step == -1)
    if not len(rows):
        return {}
    ys = rows + 2
    x1s = x1s - 1

    def end(x):
        below = m[ys + 1, x]
        return np.where(below, np.where(m[ys + 2, x], 0, 1), np.where(m[ys - 1, x], -1, 0))
    left, right = end(x0s - 1), end(x1s + 1)
    runs = {}
    for y, x0, x1, el, er in zip(ys.tolist(), x0s.tolist(), x1s.tolist(), left.tolist(), right.tolist()):
        runs.setdefault(y, []).append((x0, x1, el, er))
    return runs


def _run_at(runs, y, x):
    for run in runs.get(y, ()):
        if run[0] <= x <= run[1]:
            return run
    return None


def _cover(f0, f1):
    """Area under max(f, 0) and max(-f, 0) for f linear from f0 to f1 over one pixel."""
    if f0 * f1 >= 0:
        return (max(f0 + f1, 0) / 2, max(-(f0 + f1), 0) / 2)
    t = f0 / (f0 - f1)
    a, b = abs(f0) * t / 2, abs(f1) * (1 - t) / 2
    return (a, b) if f0 > 0 else (b, a)


def _staircase(m, short, diagonal=SMOOTH_45):
    """Coverage the rebuilt edge adds below (outside) and takes above
    (inside) each bottom edge of `m` (bool, unpadded): two float maps.
    Steps of an even 45 degree staircase count `diagonal` times."""
    h, w = m.shape
    p = np.zeros((h + 4, w + 4), bool)
    p[2:-2, 2:-2] = m
    runs = _run_ends(p)
    add, cut = np.zeros((h + 4, w + 4), np.float32), np.zeros((h + 4, w + 4), np.float32)

    def across(y, run, side):
        """The run on the other side of `run`'s step at `side` (0 left, 1 right)."""
        x = run[0] - 1 if side == 0 else run[1] + 1
        return _run_at(runs, y + run[2 + side], x)

    def stair(run):
        return run is not None and run[2] != 0 and run[3] != 0 and run[1] - run[0] + 1 <= short

    for y, row in runs.items():
        for run in row:
            x0, x1 = run[0], run[1]
            n = x1 - x0 + 1
            spans = []
            for side in (0, 1):
                e = run[2 + side]
                other = across(y, run, side) if e else None
                # A step belongs to a staircase when a short run stepped at
                # both ends sits beside it: a lone jog between two long
                # edges, or a single cut corner, stays as drawn.
                if other is None or not (stair(run) or stair(other)):
                    spans.append((0, 1.0))
                    continue
                far = run[3 - side] != 0 and n > 1
                h_ = min(n / 2 if far else n, other[1] - other[0] + 1, short)
                if n == 1 and other[1] == other[0]:
                    e *= diagonal
                spans.append((e * 0.5, max(h_, 0.5)))
            if spans[0][0] == 0 and spans[1][0] == 0:
                continue
            # Points stay sharp (user, 10.12.2026: arrowheads pointed, not
            # cropped): a solid pixel gives coverage up only inside a
            # staircase's own short runs, never at a point (a run of 1-2 px
            # stepping in at both ends: arrow tips, apexes) nor along a long
            # straight edge where it meets a slant (an arrowhead's wings).
            keep = not stair(run) or (run[2] == -1 and run[3] == -1 and n <= 2)

            def f(t):
                (el, hl), (er, hr) = spans
                return el * max(0.0, 1 - t / hl) + er * max(0.0, 1 - (n - t) / hr)
            # piecewise linear: integrate each pixel in two halves (kinks at
            # the spans' ends fall on half pixels at most for n <= 2*short)
            for i in range(n):
                a = b = 0.0
                for t0, t1 in ((i, i + 0.5), (i + 0.5, i + 1)):
                    up, down = _cover(f(t0), f(t1))
                    a += up * (t1 - t0)
                    b += down * (t1 - t0)
                add[y + 1, x0 + i] += a
                if not keep:
                    cut[y, x0 + i] += b
    return add[2:-2, 2:-2], cut[2:-2, 2:-2]


def smooth_edges(image):
    """`image` (float RGBA, every pixel drawn or clear) with its staircase
    edges smoothed (see SMOOTH_EDGES)."""
    z = image.shape[0]
    alpha = image[..., 3] > 0.5
    if not alpha.any():
        return image
    short = max(4, z // 6)
    rgb = image[..., :3]
    key = np.round(rgb * 255).astype(np.int32) @ np.array([1 << 16, 1 << 8, 1], np.int32)
    label = np.where(alpha, key, -1)
    add_w = np.zeros((z, z), np.float32)
    add_c = np.zeros((z, z, 3), np.float32)
    cut_w = np.zeros((z, z), np.float32)
    mix_w = np.zeros((z, z), np.float32)
    mix_c = np.zeros((z, z, 3), np.float32)

    def oriented(mask, k, diagonal=SMOOTH_45):
        """_staircase of `mask` for the edges facing direction k (rot90 k)."""
        a, c = _staircase(np.rot90(mask, k), short, diagonal)
        return np.rot90(a, -k), np.rot90(c, -k)

    def neighbour(values, k, steps):
        """`values` taken from `steps` pixels inwards (behind) of each pixel
        for the edges facing k; outside the image: -1."""
        r = np.rot90(values, k)
        out = np.full_like(r, -1)
        if steps > 0:
            out[steps:] = r[:-steps]
        else:
            out[:steps] = r[-steps:]
        return np.rot90(out, -k)

    for k in range(4):
        # the drawing's outline against the background
        a, c = oriented(alpha, k)
        src = neighbour(np.arange(z * z).reshape(z, z), k, 1)
        gain = (a > 0) & ~alpha & (src >= 0)
        add_w[gain] += a[gain]
        add_c[gain] += a[gain, None] * rgb.reshape(-1, 3)[src[gain]]
        # a solid pixel gives coverage up only where the drawing goes on
        # behind it (a body's outline over its fill): a free 1 px line never
        # thins. Gained and given up balance, so edges keep their weight.
        thick = (c > 0) & alpha & (neighbour(label, k, 1) >= 0)
        cut_w[thick] += c[thick]
        # edges between two colours inside the drawing: each colour mixed
        # into its neighbour, only where that neighbour is 2 px deep or
        # more (3 px on small icons: tiny holes and gaps stay clean; no 1 px
        # line tinted)
        # (speed, v2.0: same result) a pixel can only take a colour from the
        # pixel behind it, and only where the one in front matches it: the
        # staircase is worked out only for colours that have such a pixel
        behind, ahead = neighbour(label, k, 1), neighbour(label, k, -1) == label
        if z <= SMOOTH_SMALL:
            ahead &= neighbour(label, k, -2) == label
        can = alpha & ahead & (behind >= 0) & (behind != label)
        for colour in np.unique(behind[can]):
            own = label == colour
            a, _ = oriented(own, k, SMOOTH_45_MIX)
            hit = (a > 0) & alpha & ~own & ahead
            if hit.any():
                mix_w[hit] += a[hit]
                mix_c[hit] += a[hit, None] * rgb[own][0]
    out = image.copy()
    s = SMOOTH_STRENGTH
    gain = add_w > 0
    out[..., :3][gain] = add_c[gain] / add_w[gain, None]
    out[..., 3][gain] = np.minimum(add_w[gain] * s, SMOOTH_ADD_MAX)
    cut = cut_w > 0
    out[..., 3][cut] = 1 - np.minimum(cut_w[cut] * s, SMOOTH_CUT_MAX)
    mix = (mix_w > 0) & alpha
    w = np.minimum(mix_w[mix] * s, SMOOTH_MIX_MAX)[:, None]
    out[..., :3][mix] = (1 - w) * rgb[mix] + w * mix_c[mix] / mix_w[mix, None]
    return out


# ---- Smooth thin lines (v2.0, user, 27.12.2026: curves look pixelated) ---------
# smooth_edges never touches 1 px lines, so slanted and curved ones showed
# their steps. Here each stepped 1 px line is rebuilt as the line through its
# steps' midpoints, and shares its weight between the two rows (columns) it
# runs through: as heavy as before, without the steps. Straight lines, single
# jogs, corners and dots stay as drawn.
LINE_STEPS = 3      # runs a stepped line has at least


def _line_runs(line):
    """[(row, x0, x1)] of the runs of `line` one pixel high."""
    h, w = line.shape
    pad = np.pad(line, 1)
    thin = line & ~pad[:-2, 1:-1] & ~pad[2:, 1:-1]
    step = np.diff(thin.astype(np.int8), axis=1, prepend=0, append=0)
    rows, starts = np.nonzero(step == 1)
    _rows, ends = np.nonzero(step == -1)
    return list(zip(rows.tolist(), starts.tolist(), (ends - 1).tolist())), h, w


def _line_shift(line, short):
    """How far (px, + down) the middle of each pixel of the stepped, mostly
    level lines in `line` lies from the pixel's own; 0 elsewhere. And the
    line's slope there."""
    runs, h, w = _line_runs(line)
    shift, slope = np.zeros((h, w)), np.zeros((h, w))
    starts = {(y, x0): i for i, (y, x0, _x1) in enumerate(runs)}
    right, left = [None] * len(runs), [None] * len(runs)
    for i, (y, _x0, x1) in enumerate(runs):
        ways = [d for d in (-1, 1) if (y + d, x1 + 1) in starts]
        if len(ways) == 1:
            j = starts[(y + ways[0], x1 + 1)]
            right[i], left[j] = (j, ways[0]), (i, -ways[0])
    seen = set()
    for i in range(len(runs)):
        if left[i] is not None or i in seen:
            continue
        chain = [i]
        while right[chain[-1]] is not None:
            chain.append(right[chain[-1]][0])
        seen.update(chain)
        if len(chain) < LINE_STEPS:
            continue
        inner = [runs[j][2] - runs[j][1] + 1 for j in chain[1:-1]]
        # 45 degrees and steeper: the other direction's business, or both's.
        if np.mean(inner) < 1 or max(inner) > 2 * short + 4:
            continue
        for j in chain:
            y, x0, x1 = runs[j]
            n = x1 - x0 + 1
            el = left[j][1] if left[j] else 0
            er = right[j][1] if right[j] else 0
            hl = min(n / 2 if er else n, short)
            hr = min(n / 2 if el else n, short)
            for x in range(x0, x1 + 1):
                t = x - x0 + .5
                shift[y, x] = .5 * el * max(0., 1 - t / hl) + .5 * er * max(0., 1 - (n - t) / hr)
                slope[y, x] = min(1.0, (.5 / hl if el and t < hl else .5 / hr if er and n - t < hr else 0.0))
    return shift, slope


def smooth_lines(plain, flat, image):
    """`image` with the stepped 1 px lines of the solid drawing `flat`
    smooth; `plain` is the drawing before shading (one colour a fill)."""
    size = flat.shape[0]
    alpha = flat[..., 3] > 0.5
    prem = np.concatenate([flat[..., :3] * flat[..., 3:4], flat[..., 3:4]], -1)
    key = np.where(alpha, np.round(plain[..., :3] * 255).astype(np.int64) @ np.array([1 << 16, 1 << 8, 1]), -1)
    out = np.concatenate([image[..., :3] * image[..., 3:4], image[..., 3:4]], -1)
    touched = np.zeros((size, size), bool)
    short = max(4, size // 6)
    for colour in np.unique(key[alpha]):
        line = key == colour
        for turned in (False, True):
            m = line.T if turned else line
            shift, slope = _line_shift(m, short)
            ys, xs = np.nonzero(np.abs(shift) > 0.02)
            for y, x in zip(ys.tolist(), xs.tolist()):
                d, s = shift[y, x], slope[y, x]
                # a 45 degree line is seen by both directions: once is enough
                if turned and s > 0.99:
                    continue
                side = 1 if d > 0 else -1
                y2, y3 = y + side, y - side
                if not (0 <= y2 < size and 0 <= y3 < size):
                    continue
                at = (lambda v, u=x: (u, v)) if turned else (lambda v, u=x: (v, u))
                here, to, back = at(y), at(y2), at(y3)
                if key[to] == colour or key[back] == colour:
                    continue
                half = .5 * math.sqrt(1 + s * s)      # the line keeps its width when slanted
                reach = abs(d) + half - .5            # into the next row
                lose = max(0.0, .5 - (half - abs(d)))  # of its own row, at the back
                reach, lose = min(reach, 1.0), min(lose, 1.0)
                out[here] = prem[here] * (1 - lose) + prem[back] * lose
                base = out[to] if touched[to] else prem[to]
                out[to] = prem[here] * reach + base * (1 - reach)
                touched[here] = touched[to] = True
    if not touched.any():
        return image
    a = out[..., 3:4]
    rgb = np.where(a > 1e-6, out[..., :3] / np.maximum(a, 1e-6), 0.0)
    done = np.concatenate([rgb, a], -1).astype(image.dtype)
    return np.where(touched[..., None], done, image)


# ---- True curves (v2.0) ---------------------------------------------------------
# The oval lines of drums and globes, recorded by the pixel drawings
# (studio_pxkit.G.curves_in), drawn from their exact ovals: 1 px wide, each
# pixel its exact share of line, lid and body; a drum's top and bottom edges
# likewise. Only pixels the shape still shows are touched.
_CURVE_SAMPLES = (np.arange(8) + .5) / 8 if np is not None else None


def true_curves(flat, image, curves, steps, hole=None):
    size = flat.shape[0]
    out = image.copy()
    order = np.zeros((size, size), np.int64)
    for (x, y), n in steps.items():
        if 0 <= x < size and 0 <= y < size:
            order[y, x] = n
    gx = np.arange(size)[None, :, None, None] + _CURVE_SAMPLES[None, None, None, :]
    gy = np.arange(size)[:, None, None, None] + _CURVE_SAMPLES[None, None, :, None]
    gx, gy = np.broadcast_arrays(gx, gy)
    solid = flat[..., 3] > 0.5
    if hole is not None:       # a badge and its gap
        solid = solid & ~hole
        order[hole] = np.iinfo(np.int64).max
    for room, first, last, ovals, drum in curves:
        mine = np.zeros((size, size), bool)
        for x, y in room:
            if 0 <= x < size and 0 <= y < size:
                mine[y, x] = first <= order[y, x] <= last and solid[y, x]
        drawn = np.zeros((size, size), bool)
        for pix, *_rest in ovals:
            for x, y in pix:
                if 0 <= x < size and 0 <= y < size:
                    drawn[y, x] = mine[y, x]
        if not drawn.any():
            continue
        colour = np.median(flat[drawn][:, :3], 0)
        # Straight lines of the same colour stay; everything else is fill.
        straight = mine & ~drawn & (np.abs(flat[..., :3] - colour).max(-1) < 0.02)
        plain = mine & ~drawn & ~straight
        pys, pxs = np.nonzero(plain)
        if not len(pys):
            continue
        share = np.zeros((size, size, 8, 8), bool)
        side = np.zeros((size, size, 8, 8), bool)      # inside the first oval (a drum's lid)
        for n, (_pix, cx, cy, rx, ry, low) in enumerate(ovals):
            dx, dy = (gx - cx), (gy - cy)
            rho = np.sqrt((dx / rx) ** 2 + (dy / ry) ** 2)
            slope = np.sqrt((dx / rx ** 2) ** 2 + (dy / ry ** 2) ** 2) / np.maximum(rho, 1e-6)
            near = np.abs(rho - 1) / np.maximum(slope, 1e-6) <= .5
            if low:
                near &= dy > 0
            share |= near
            if n == 0:
                side = (rho <= 1) | ((dy <= 0) & low)
        line = share.mean((-1, -2))
        within = side.mean((-1, -2))
        centre = side[:, :, 4, 4]
        # What smooth_edges mixed in beside the drawn steps goes.
        beside = sum(_moved(drawn, dy, dx).astype(np.int32) for dy, dx in _EIGHT_STEPS) > 0
        clean = plain & beside & (image[..., 3] > 0.999)
        out[clean, :3] = flat[clean, :3]
        todo = mine & ~straight & ((line > 0) | drawn | ((within > 0) & (within < 1)))
        for y, x in np.argwhere(todo):
            far = (pys - y) ** 2 + (pxs - x) ** 2
            tones = []
            for inside in (True, False):
                ok = np.nonzero((centre[pys, pxs] == inside) & (line[pys, pxs] < 0.05))[0]
                if not len(ok):
                    ok = np.nonzero(centre[pys, pxs] == inside)[0]
                tones.append(flat[pys[ok[far[ok].argmin()]], pxs[ok[far[ok].argmin()]], :3] if len(ok) else None)
            if tones[0] is None or tones[1] is None:
                tones = [tones[0] if tones[0] is not None else tones[1]] * 2
            free = ~share[y, x]
            a, b = float((free & side[y, x]).mean()), float((free & ~side[y, x]).mean())
            out[y, x, :3] = line[y, x] * colour + a * tones[0] + b * tones[1]
        if drum is None:
            continue
        x0, x1, y0, y1, h = drum
        cx, rx, ry = (x0 + x1) / 2, (x1 - x0) / 2, h / 2
        body = (gx >= x0) & (gx <= x1) & (gy >= y0 + ry) & (gy <= y1 - ry)
        for cy in (y0 + ry, y1 - ry):
            body |= ((gx - cx) / rx) ** 2 + ((gy - cy) / ry) ** 2 <= 1
        cover = body.mean((-1, -2))
        ys, xs = np.nonzero(mine)
        for y, x in np.argwhere((cover > 0) | mine):
            if mine[y, x]:
                out[y, x, 3] = max(cover[y, x], 0.0)
            elif not solid[y, x] and order[y, x] < first:
                k = ((ys - y) ** 2 + (xs - x) ** 2).argmin()
                out[y, x, :3] = out[ys[k], xs[k], :3]
                out[y, x, 3] = cover[y, x]
    return out


# v1.9 (8.12.2026): drawings meant to be symmetric that came out a pixel or
# two off (rounding on the grid: bookmark, pins, droplet, star, octagons)
# are made exactly symmetric. An icon whose shape and colours match its own
# mirror image (about its own middle) but for a few pixels gets one half
# mirrored onto the other, the fuller half kept. Badged icons are left alone.
PALETTE_NEAR = 0.05   # colours closer than this are one colour
THIN_FROM = 0.2       # a thin line's fainter pixels kept from here (see _solid_alpha)
SOLID_FROM = 0.5      # alpha at which a pixel is drawn (below: clear)
MIRROR_SHAPE = 0.03    # at most this share of the drawing's pixels differ (at least 2)
MIRROR_COLOUR = 0.07   # a pixel differs from its mirror by more than this: it counts as different
NOT_MIRRORED = frozenset()


def _solid_alpha(al):
    """Each pixel drawn or clear. Drawn from SOLID_FROM; a fainter pixel
    (from THIN_FROM) stays when it is the stronger of a thin line's two
    halves (a 1 px line between two pixel rows becomes one solid row, not
    none), which a smoothed rim never is (its inner neighbour is solid)."""
    p = np.pad(al, 1)
    up, down, left, right = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
    peak = ((al >= up) & (al > down)) | ((al >= left) & (al > right))
    keep = (al >= SOLID_FROM) | ((al >= THIN_FROM) & peak)
    return np.where(keep, 1.0, 0.0)


EXACT_SPECS = set()   # drawn pixel by pixel already (studio_icons fills it): no clean-up


_N4 = ((-1, 0), (1, 0), (0, -1), (0, 1))
_N8 = _N4 + ((-1, -1), (-1, 1), (1, -1), (1, 1))


def _blend_of(c, a, b):
    """t when colour c is t*a + (1-t)*b (within a little), else None."""
    d = b - a
    n = float((d * d).sum())
    if n < 0.004:
        return None
    t = float(((c - a) * d).sum()) / n
    if not 0.12 < t < 0.88 or np.abs(a + t * d - c).max() > 0.045:
        return None
    return t


def _palette(rgb, on):
    """The drawing's colours, most used first, colours closer than
    PALETTE_NEAR taken as one."""
    q = np.round(rgb[on] * 64) / 64
    uniq, counts = np.unique(q, axis=0, return_counts=True)
    palette = []
    for idx in np.argsort(-counts):
        c = uniq[idx]
        if not any(np.abs(c - p).max() < PALETTE_NEAR for p in palette):
            palette.append(c)
    return np.array(palette, np.float32)


def _crisp(image):
    """Vector drawings made crisp after their smoothed rims went solid
    (user, 8.12.2026: mixed pixels in lines, broken diagonal outlines,
    bumps and bites): near colours made one; a pixel mixed from two of its
    neighbours' colours (an edge or line smoothed into its neighbour) takes
    the nearer one; one-pixel bumps on flat edges removed, one-pixel bites
    filled. Points (arrow tips, V notches) are kept."""
    z = image.shape[0]
    on = image[..., 3] > 0.5
    if not on.any():
        return image
    pal = _palette(image[..., :3], on)
    d = np.abs(image[..., :3][:, :, None, :] - pal[None, None]).max(-1)
    idx = np.where(on, d.argmin(-1), -1)

    def opaque(y, x):
        return 0 <= y < z and 0 <= x < z and on[y, x]
    for _ in range(3):
        new = idx.copy()
        changed = False
        for y in range(z):
            for x in range(z):
                if not on[y, x]:
                    continue
                c = pal[idx[y, x]]
                nb = sorted({int(idx[y + dy, x + dx]) for dy, dx in _N8 if opaque(y + dy, x + dx)} - {int(idx[y, x])})
                best = None
                for i in range(len(nb)):
                    for j in range(i + 1, len(nb)):
                        t = _blend_of(c, pal[nb[i]], pal[nb[j]])
                        if t is not None:
                            k = nb[i] if t < 0.5 else nb[j]
                            err = float(np.abs(pal[k] - c).max())
                            if best is None or err < best[0]:
                                best = (err, k)
                if best is not None:
                    new[y, x] = best[1]
                    changed = True
        idx = new
        if not changed:
            break
    # bumps and bites
    for y in range(z):
        for x in range(z):
            if not on[y, x]:
                continue
            nbs = [(dy, dx) for dy, dx in _N8 if opaque(y + dy, x + dx)]
            n4 = [q for q in nbs if q in _N4]
            if len(n4) != 1:
                continue
            dy, dx = n4[0]
            if any(q != (dy, dx) and not (q[0] == dy if dy else q[1] == dx) for q in nbs):
                continue
            py, px_ = y + dy, x + dx
            if all(opaque(py + (k if dx else 0), px_ + (0 if dx else k)) for k in (-2, -1, 1, 2)):
                on[y, x] = False
    for y in range(z):
        for x in range(z):
            if on[y, x]:
                continue
            n4 = [q for q in _N4 if opaque(y + q[0], x + q[1])]
            if len(n4) != 3:
                continue
            oy, ox = [q for q in _N4 if q not in n4][0]
            if not any(opaque(y + oy + (k if ox == 0 else 0), x + ox + (0 if ox == 0 else k)) for k in range(-2, 3)):
                on[y, x] = True
                idx[y, x] = min((idx[y + q[0], x + q[1]] for q in n4), key=lambda i: float(pal[i].sum()))
    out = np.zeros_like(image)
    out[..., :3] = np.where(on[..., None], pal[np.clip(idx, 0, None)], 0)
    out[..., 3] = on
    return out


def _mirror_axis(alpha, axis):
    on = (alpha > 0.5).any(axis=1 - axis)
    idx = np.nonzero(on)[0]
    return (idx[0], idx[-1]) if len(idx) else None


def _symmetric(image):
    for axis in (1, 0):  # left/right, then top/bottom
        span = _mirror_axis(image[..., 3], axis)
        if span is None:
            continue
        a, b = span
        part = image[:, a:b + 1] if axis == 1 else image[a:b + 1]
        flip = part[:, ::-1] if axis == 1 else part[::-1]
        mask, fmask = part[..., 3] > 0.5, flip[..., 3] > 0.5
        n = int(mask.sum())
        differ = int((mask ^ fmask).sum())
        if differ == 0 or differ > max(2, MIRROR_SHAPE * n):
            if differ:
                continue
        both = mask & fmask
        colour = np.abs(part[..., :3] - flip[..., :3]).max(-1)[both]
        if differ == 0 and (colour.size == 0 or colour.max() < 0.02):
            continue  # already symmetric
        # letters and one-sided details: their pixels differ from the mirror
        if differ + int((colour > MIRROR_COLOUR).sum()) > max(2, MIRROR_SHAPE * n):
            continue
        w = part.shape[1] if axis == 1 else part.shape[0]
        half = w // 2
        if axis == 1:
            first, second = part[:, :half], part[:, w - half:]
        else:
            first, second = part[:half], part[w - half:]
        keep_first = first[..., 3].sum() >= second[..., 3].sum()
        out = part.copy()
        if axis == 1:
            if keep_first:
                out[:, w - half:] = part[:, :half][:, ::-1]
            else:
                out[:, :half] = part[:, w - half:][:, ::-1]
            image = image.copy(); image[:, a:b + 1] = out
        else:
            if keep_first:
                out[w - half:] = part[:half][::-1]
            else:
                out[:half] = part[w - half:][::-1]
            image = image.copy(); image[a:b + 1] = out
    return image


def crisp_mask(svg, size):
    """An accent-mask badge (dot, arrow) for Colourful Pro, sharpened and
    hinted like the icons."""
    if np is None or not studio_sharp.ON:
        return svg
    image = studio_sharp.hinted(_plain_raster(studio_sharp.badge_svg(svg), size * studio_sharp.SUB), size)
    image = studio_sharp.pixel_finish(image)
    return _png_svg((image.clip(0, 1) * 255 + 0.5).astype(np.uint8))


# Letters in one even colour: Qt draws text with LCD (subpixel)
# smoothing, which left red and blue fringes along the letters, read as
# pixelated on large pixels. Each text is drawn alone and only its
# coverage kept, painted in its own colour.
CLEAN_LETTERS = True
# The letters' coverage firmed: (cleared below, then stretched over).
# Strong: white letters on a tag read grey at 20 px otherwise (thin strokes
# only partly cover their pixels).
LETTER_FIRM = (0.18, 0.5)


def _tag_move(layers, fill_masks, flat):
    """(dx, dy) in whole pixels moving the letters of `layers` (RGBA) to
    the middle of the flat tag under them (data-flat), so the word sits
    centred in it both ways, as crisp as drawn; None when there is none."""
    if not layers:
        return None
    ink = np.zeros(layers[0].shape[:2], bool)
    for letters in layers:
        ink |= letters[..., 3] > 0.3
    ys, xs = np.nonzero(ink)
    if not len(xs):
        return None
    cx, cy = (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2
    for i, mask in enumerate(fill_masks):
        if mask is None or not flat[i]:
            continue
        ty, tx = np.nonzero(mask > 0.5)
        if not len(tx) or not (tx.min() <= cx <= tx.max() + 1 and ty.min() <= cy <= ty.max() + 1):
            continue
        dx = int(round((tx.min() + tx.max() + 1) / 2 - cx))
        dy = int(round((ty.min() + ty.max() + 1) / 2 - cy))
        return (dx, dy) if dx or dy else None
    return None


def _moved(letters, dx, dy):
    """`letters` (RGBA) moved by whole pixels."""
    moved = np.zeros_like(letters)
    h, w = letters.shape[:2]
    moved[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = \
        letters[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
    return moved
_TEXT_FILL = re.compile(r'<text[^>]*?fill="(#[0-9a-fA-F]{6})"')


def _letter_layers(svg, size):
    """(colour, RGBA) of each text in `svg` (shapes removed); colour None
    when the text holds parts of other colours (drawn as it is)."""
    texts = list(TEXT.finditer(svg))
    if not CLEAN_LETTERS:
        return [(None, _raster(svg, size))]
    layers = []
    for i, m in enumerate(texts):
        # The other texts left out, everything between them kept.
        parts, last = [], 0
        for k, t in enumerate(texts):
            parts.append(svg[last:t.start()])
            if k == i:
                parts.append(t.group(0))
            last = t.end()
        alone = "".join(parts) + svg[last:]
        fill = _TEXT_FILL.match(m.group(0))
        mixed = "<tspan" in m.group(0) and 'fill="' in m.group(0).split(">", 1)[1]
        layers.append((None if fill is None or mixed else fill.group(1), _raster(alone, size)))
    return layers


_FOUR = ((-1, 0), (1, 0), (0, -1), (0, 1))
_EIGHT = _FOUR + ((-1, -1), (-1, 1), (1, -1), (1, 1))


def _trim_inner(out, size, inner, fill_masks, stroke_masks):
    """Lines drawn inside a fill (a brush's ferrule, a box's straps) stop at
    the fill's edge: pixels where only such a line is drawn, outside every
    fill and every other line, are cleared, in place."""
    if not inner:
        return
    others = np.zeros((size, size), np.float32)
    for i, mask in enumerate(fill_masks):
        if mask is not None:
            others = np.maximum(others, mask)
    for i, mask in enumerate(stroke_masks):
        if mask is not None and i not in inner:
            others = np.maximum(others, mask)
    lines = np.zeros((size, size), np.float32)
    for i in inner:
        lines = np.maximum(lines, stroke_masks[i])
    stray = (lines > 0.1) & (others < 0.25)
    out[..., 3][stray] = 0


_WIDTH = re.compile(r'stroke-width="([\d.]+)"')


def _cap_widths(svg, line_px):
    """Every line at most `line_px` wide (the screen's line width: every
    outline 1 px at 100 percent), the drawings' own wider lines (a handle,
    a slash, a river) included; masks (in <defs>) are left as drawn."""
    if not CAP_LINES:
        return svg

    def cap(match):
        return f'stroke-width="{line_px}"' if float(match.group(1)) > line_px else match.group(0)
    parts, last = [], 0
    for block in DEFS.finditer(svg):
        parts += [_WIDTH.sub(cap, svg[last:block.start()]), block.group(0)]
        last = block.end()
    parts.append(_WIDTH.sub(cap, svg[last:]))
    return "".join(parts)


def _neighbours(mask, steps=_FOUR):
    """Shifted copies of `mask` (False beyond its border), as (copy, dy,
    dx): copy[y, x] is mask[y + dy, x + dx]."""
    result = []
    for dy, dx in steps:
        shifted = np.zeros_like(mask)
        ys = slice(max(0, -dy), mask.shape[0] - max(0, dy))
        xs = slice(max(0, -dx), mask.shape[1] - max(0, dx))
        yt = slice(max(0, dy), mask.shape[0] - max(0, -dy))
        xt = slice(max(0, dx), mask.shape[1] - max(0, -dx))
        shifted[ys, xs] = mask[yt, xt]
        result.append((shifted, dy, dx))
    return result


def _shifted(values, dy, dx):
    """values[y + dy, x + dx] at each pixel (edge pixels repeated)."""
    h, w = values.shape[:2]
    ys = np.clip(np.arange(h) + dy, 0, h - 1)
    xs = np.clip(np.arange(w) + dx, 0, w - 1)
    return values[ys][:, xs]


def _eroded(mask):
    result = mask.copy()
    for shifted, _dy, _dx in _neighbours(mask):
        result &= shifted
    return result


def _dilated(mask, steps=_EIGHT):
    result = mask.copy()
    for shifted, _dy, _dx in _neighbours(mask, steps):
        result |= shifted
    return result


def _exterior(out, size, top, fills, badges, line_px=1, firm=False, ring_on=False):
    """The exterior outline (where the drawing meets the background) one
    pixel thicker, inwards, in one colour per shape: a darker shade of the
    fill it surrounds (_exterior_color), on the whole band (the outline,
    the pixel added inside it, the smoothed pixels just outside), so it
    reads as one line. Thin parts keep their fill beyond the outline only
    where there is room. Outlines with no fill inside (lines) and badge
    dots are left as drawn."""
    # Each shape's outline colour, where that shape is the topmost fill.
    colour = np.zeros((size, size, 3), np.float32)
    known = np.zeros((size, size), bool)
    for i, fill in enumerate(fills):
        if fill is None or fill in BADGES or fill in (BLACK, SOFT_BLACK) or not fill.startswith("#"):
            continue
        where = top == i
        # Thin shapes (a text line, a bar a pixel or two high) keep their
        # own colour: an outline turned them dark and heavy.
        if where.any() and _eroded(where).any():
            colour[where] = np.array(_rgb(_exterior_color(fill, firm, ring_on)), np.float32)
            known |= where
    known &= ~badges
    if not known.any():
        return out
    alpha = out[..., 3]
    solid = alpha > 0.5
    inner = solid
    for _step in range(max(1, line_px)):
        inner = _eroded(inner)
    edge = solid & ~inner
    core = _eroded(inner)
    # The added pixel: just inside the outline, on a fill, with a fill
    # beyond it within two pixels (corners included), so a bar a few pixels
    # wide is not all outline.
    ring = inner & ~core & known & _dilated(_dilated(core))
    if not (EXTERIOR_RING or ring_on):
        ring &= False
    # Small shapes (a vector's corner squares, a few pixels across) keep a
    # 1 px outline: the added pixel left them all outline.
    ring &= _dilated(_dilated(_dilated(_eroded(core))))
    # The outline band and the smoothed pixels outside it.
    fringe = (alpha > 0.02) & ~solid & _dilated(solid, _FOUR)
    band = (edge | fringe) & ~_dilated(badges)
    # Carry each shape's colour outwards from its fill over the band.
    for _step in range(max(1, line_px) + 2):
        grow = band & ~known
        if not grow.any():
            break
        reached = np.zeros_like(known)
        for shifted, dy, dx in _neighbours(known, _EIGHT):
            take = grow & shifted & ~reached
            if take.any():
                colour[take] = _shifted(colour, dy, dx)[take]
                reached |= take
        known |= reached
    # Only bands that touch a shape's fill: outline-only drawings keep
    # their lines.
    near = ring | (known & inner)
    for _step in range(max(1, line_px) + 1):
        near = _dilated(near)
    band &= known & near
    out[..., :3][band] = colour[band]
    inner_only = ring & ~band
    out[..., :3][inner_only] = (out[..., :3][inner_only] * (1 - EXTERIOR_INNER)
                                + colour[inner_only] * EXTERIOR_INNER)
    return out


def _exterior_color(fill, firm=False, wide=False):
    """The exterior outline on a shape filled `fill` (hex): the fill's own
    colour darker (EXTERIOR_DARKER, the brightest channel at most
    EXTERIOR_MAX so white and pale fills still get a visible edge), then
    more saturated at that lightness (greys stay grey); `firm`: darker;
    `wide` (a 2 px outline): lighter."""
    rgb = _rgb(fill)
    exterior, exterior_max, pale, firm_darker, firm_max = (EXTERIOR_DARKER, EXTERIOR_MAX, PALE_MAX,
                                                           FIRM_DARKER, FIRM_MAX)
    darker, cap = (firm_darker, firm_max) if firm else (exterior, exterior_max)
    if wide:
        darker, cap, pale = darker + RING_LIGHTER, cap + RING_CAP, pale + RING_CAP
    if max(rgb) > PALE_FILL and colorsys.rgb_to_hls(*rgb)[2] < UNSHADED_SATURATION:
        cap = min(cap, pale)
    factor = min(darker, cap / max(max(rgb), 1e-3))
    h, l, sat = colorsys.rgb_to_hls(*(v * factor for v in rgb))  # noqa: E741
    if sat >= GREY:
        sat = min(1.0, sat * EXTERIOR_SATURATE)
    return _from_hls(h, l, sat)


_LEAF_FILL = re.compile(r'\bfill="(#[0-9a-fA-F]{6})"')
_LEAF_BLACK = re.compile(r'\bstroke="#000000"')


def fallback_outlines(svg):
    """A drawing's black sketch outlines in the colours Colourful Pro gives
    them (each shape's own exterior shade; a line on a shape the shade of
    the shape under it), for the scalable stand-in shown until the final
    icons are drawn: no black outlines flashing first."""
    out, last, under = [], 0, "#9ba3ac"
    for m in LEAF.finditer(svg):
        tag = m.group(0)
        fill = _LEAF_FILL.search(tag)
        if fill is not None:
            under = fill.group(1)
        if not _LEAF_BLACK.search(tag):
            continue
        colour = _exterior_color(under)
        out.append(svg[last:m.start()])
        out.append(_LEAF_BLACK.sub(f'stroke="{colour}"', tag))
        last = m.end()
    out.append(svg[last:])
    return "".join(out)


def _shade(out, size, fills, fill_masks, stroke_masks, flat=None):
    """Almost flat fills, in place (the flat look): each coloured shape a
    shade lighter at its top and darker at its bottom, hardly visible
    (SHADE_TOP_LIGHT, SHADE_BOTTOM_DARK); small shapes (accents: a pin's
    head, marks) in a stronger colour (ACCENT_SHARE, ACCENT_SATURATION).
    None on the shapes `flat` marks."""
    lines = np.zeros((size, size), np.float32)
    for mask in stroke_masks:
        if mask is not None:
            lines = np.maximum(lines, mask)
    drawn = np.zeros((size, size), bool)
    for mask in fill_masks:
        if mask is not None:
            drawn |= mask > 0.5
    total = max(1, int(drawn.sum()))
    rows = np.mgrid[0:size, 0:size][0].astype(np.float32) + 0.5
    for i, mask in enumerate(fill_masks):
        fill = fills[i]
        if mask is None or fill is None or fill in BADGES or fill in (BLACK, SOFT_BLACK):
            continue
        hue, light, saturation = _hls(fill)
        if saturation < 0.2:
            continue
        solid = mask > 0.5
        ys, xs = np.nonzero(solid)
        if not len(ys):
            continue
        # Later shapes cover it, translucent ones too (a toolbox's seam).
        later = np.zeros((size, size), bool)
        for other in fill_masks[i + 1:]:
            if other is not None:
                later |= other > 0.25
        where = (solid & ~later & (lines < 0.25)).astype(np.float32)
        if solid.sum() / total < ACCENT_SHARE and saturation < ACCENT_SATURATION:
            saturation = ACCENT_SATURATION
            base = np.array(_rgb(_from_hls(hue, light, saturation)), np.float32)
            out[..., :3] = out[..., :3] * (1 - where[..., None]) + base * where[..., None]
        if (flat is not None and flat[i]) or len(ys) < 30 or min(np.ptp(xs) + 1, np.ptp(ys) + 1) < SHADE_MIN:
            continue
        if light > UNSHADED_LIGHTNESS and saturation < UNSHADED_SATURATION:
            continue
        t = np.clip((rows - ys.min()) / max(1, np.ptp(ys)), 0, 1)
        top = np.array(_rgb(_from_hls(hue, light + SHADE_TOP_LIGHT, saturation)), np.float32)
        bottom = np.array(_rgb(_from_hls(hue, light - SHADE_BOTTOM_DARK, saturation)), np.float32)
        up = np.clip(1 - 2 * t, 0, 1) * where
        down = np.clip(2 * t - 1, 0, 1) * where
        out[..., :3] = out[..., :3] * (1 - up[..., None]) + top * up[..., None]
        out[..., :3] = out[..., :3] * (1 - down[..., None]) + bottom * down[..., None]
