"""Colourful Pro drawings decided pixel by pixel (v1.9, 8.12.2026): the
helpers studio_pxicons draws with.

Every mark is placed in device pixels at the icon's own size: bodies (pages,
boxes, polygons) are filled pixel sets with a 1 px edge in their own darker
shade; lines, rings, arrows, slashes and dots are flat colour, 1 px wide (the
user's rule: every line 1 px at every size). Shapes marked data-line="1" are
drawn exactly as given by studio_pro (no outline, shading or accent boost).
A few bodies shared with the older drawings (the label tag, abc letters) go
through body_at: studio_pixel's placement on the 24 unit grid, plus
data-min="N" (a stroke or filled rect at least N px), rect rx scaled and dash
lengths of at least 1 px.
"""
import colorsys
import math
import os
import re

try:
    from . import studio_pixel as sp_px
    from . import studio_pro as sp
    from . import studio_sharp as sp_sharp
except ImportError:  # imported on its own (tools/)
    import studio_pixel as sp_px  # pylint: disable=import-error
    import studio_pro as sp  # pylint: disable=import-error
    import studio_sharp as sp_sharp  # pylint: disable=import-error

_fmt, _ATTR, _TAG = sp_px._fmt, sp_px._ATTR, sp_px._TAG  # pylint: disable=protected-access


def body_at(body, size):
    scale, snap = sp_px._snapper(size)
    centre = size / 2

    def element(match):
        tag, attrs, close = match.group(1), dict(_ATTR.findall(match.group(2))), match.group(3)
        free = attrs.pop("data-free", None) is not None
        least = int(attrs.pop("data-min", "1"))
        stroke = attrs.get("stroke", "#000000")
        width = max(1, round(float(attrs.get("stroke-width", 24 / size)) * scale))
        if "stroke-width" in attrs:
            width = max(width, least)
            attrs["stroke-width"] = str(width)
        half = stroke != "none" and width % 2 == 1

        def place(value):
            return value * scale if free else snap(value, half)
        if "stroke-dasharray" in attrs:
            attrs["stroke-dasharray"] = " ".join(_fmt(max(1, round(float(v) * scale)))
                                                 for v in attrs["stroke-dasharray"].split())
        if tag == "path":
            attrs["d"] = sp_px._path_at(attrs["d"], place, scale)
        elif tag == "rect":
            x, y = float(attrs["x"]), float(attrs["y"])
            w, h = float(attrs["width"]), float(attrs["height"])
            left, top = place(x), place(y)
            right, bottom = place(x + w), place(y + h)
            if stroke == "none":
                if right - left < least:
                    if (left + right) / 2 < centre: right = left + least
                    else: left = right - least
                if bottom - top < least:
                    if (top + bottom) / 2 < centre: bottom = top + least
                    else: top = bottom - least
            attrs.update(x=_fmt(left), y=_fmt(top), width=_fmt(max(1, right - left)),
                         height=_fmt(max(1, bottom - top)))
            for k in ("rx", "ry"):
                if k in attrs:
                    attrs[k] = _fmt(float(attrs[k]) * scale)
        elif tag in ("circle", "ellipse"):
            cx, cy = float(attrs["cx"]), float(attrs["cy"])
            rx, ry = (float(attrs["r"]),) * 2 if tag == "circle" else (float(attrs["rx"]), float(attrs["ry"]))
            x, y = place(cx), place(cy)
            if free:
                rx, ry = rx * scale, ry * scale
            else:
                rx, ry = place(cx + rx) - x, place(cy + ry) - y
                if not half:
                    rx, ry = round(rx), round(ry)
            attrs.update(cx=_fmt(x), cy=_fmt(y))
            if tag == "circle":
                attrs["r"] = _fmt(min(rx, ry))
            else:
                attrs.update(rx=_fmt(rx), ry=_fmt(ry))
        elif tag == "text":
            for key in ("x", "y", "font-size"):
                attrs[key] = _fmt(float(attrs[key]) * scale)
        return "<" + tag + "".join(f' {k}="{v}"' for k, v in attrs.items()) + close + ">"
    return _TAG.sub(element, body)


WHITE = "#ffffff"


def f(v):
    return f"{v:.3f}".rstrip("0").rstrip(".")


def edge_of(col):
    return sp._exterior_color(sp.soften(col))


# ---- round 4 (user, 9.12.2026) ---------------------------------------------------
# Body edges one palette step lighter and deep fills a step lighter at every
# size (small icons read too dark on a 14" laptop); at 32 px lines inside
# bodies a step lighter. Edges stay 1 px (a 2 px edge at 32 px was tried and
# dropped, user 9.12.2026). STUDIO_PX_ROUND4=0 turns these off (previews).
_R4 = os.environ.get("STUDIO_PX_ROUND4", "1") != "0"
EDGE_STEP = 0.12 if _R4 else 0.0     # studio_sharp.LIGHT steps are 0.12 apart
THICK_FROM = 10 ** 6   # px: bodies would get a 2 px edge from this size (tried at 32, user: keep 1 px)
LINE_FROM = 32 if _R4 else 10 ** 6   # px: lines inside bodies a step lighter from this size
LINE_STEP = 0.12 if _R4 else 0.0     # lines inside bodies, from THICK_FROM
EDGE_TOP = 0.56   # edges never lighter than this: white and pale bodies keep a clear edge
DEEP_BELOW = 0.47 if _R4 else 0.0    # body fills darker than this (after the palette) a step lighter


def _hls(col):
    return colorsys.rgb_to_hls(*(int(col[i:i + 2], 16) / 255 for i in (1, 3, 5)))


def lighter(col, step, below=None, top=1.0):
    """`col` `step` lighter (HLS), kept a step darker than `below` (a fill)
    and at most `top` light."""
    if not step or not col.startswith("#") or len(col) != 7:
        return col
    h, l, s = _hls(col)  # noqa: E741
    l2 = l + step
    if below:
        l2 = min(l2, _hls(below)[1] - 0.12)
    l2 = min(l2, top)
    if l2 <= l:
        return col
    r, g, b = colorsys.hls_to_rgb(h, min(l2, 0.97), s)
    return "#" + "".join(f"{round(c * 255):02x}" for c in (r, g, b))


N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


# ---- pixel sets (px coordinates; a pixel is (x, y), its centre x+.5, y+.5) --
def rect_set(x0, y0, x1, y1):
    return {(x, y) for x in range(int(x0), int(x1)) for y in range(int(y0), int(y1))}


def disc_set(cx, cy, d):
    r2 = (d / 2) ** 2 + d * .08
    pix = {(x, y) for x in range(int(cx - d) - 1, int(cx + d) + 2) for y in range(int(cy - d) - 1, int(cy + d) + 2)
           if (x + .5 - cx) ** 2 + (y + .5 - cy) ** 2 <= r2}
    _record_circle(cx, cy, d, pix)
    return pix


def _record_circle(cx, cy, d, pix):
    """v2.0: every circle a pixel drawing uses, kept with the canvas it was
    drawn on, so studio_pro.smooth_circles can anti-alias its true edge on
    the finished icon (sp.AA.circles[px]: (cx, cy, radius as disc_set
    decides pixels, d, the set itself for G.shape to find a disc's inner
    edge))."""
    px = getattr(sp.AA, "canvas", None)
    if px is None or d <= 0:
        return
    if not hasattr(sp.AA, "circles"):
        sp.AA.circles = {}
    # [cx, cy, radius, d, its pixel set, first and last drawing step that
    # painted it (set by G.pixels / G.shape; None: never drawn as itself)]
    sp.AA.circles.setdefault(px, []).append([cx, cy, math.sqrt((d / 2) ** 2 + d * .08), d, pix, None, None])


def ring_set(cx, cy, d, w):
    return disc_set(cx, cy, d) - disc_set(cx, cy, d - 2 * w)


def poly_set(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    out = set()
    for y in range(int(min(ys)) - 1, int(max(ys)) + 2):
        for x in range(int(min(xs)) - 1, int(max(xs)) + 2):
            px, py, inside = x + .5, y + .5, False
            for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
                if (ay > py) != (by > py) and px < ax + (py - ay) * (bx - ax) / (by - ay):
                    inside = not inside
            if inside:
                out.add((x, y))
    return out


def capsule_set(x0, y0, x1, y1):
    """A horizontal stadium filling [x0, x1) x [y0, y1)."""
    r = (y1 - y0) / 2
    cy, a, b = (y0 + y1) / 2, x0 + r, x1 - r
    r2 = r * r + 2 * r * .08
    out = set()
    for x in range(int(x0), int(x1)):
        for y in range(int(y0), int(y1)):
            px, py = x + .5, y + .5
            qx = min(max(px, a), b)
            if (px - qx) ** 2 + (py - cy) ** 2 <= r2:
                out.add((x, y))
    return out


def peel(pix, w):
    """The outer w px of a pixel set, layer by layer (each layer the pixels
    with a 4-neighbour outside): a clean ring, 8-connected, no doubled steps."""
    out, rest = set(), set(pix)
    for _ in range(w):
        e = edge_set(rest)
        out |= e
        rest -= e
    return out


def fit(pix, size):
    """`pix` moved by whole pixels into the square (nothing cut off)."""
    xs, ys = [x for x, _ in pix], [y for _, y in pix]
    dx = -min(xs) if min(xs) < 0 else min(0, size - 1 - max(xs))
    dy = -min(ys) if min(ys) < 0 else min(0, size - 1 - max(ys))
    return {(x + dx, y + dy) for x, y in pix}


def edge_set(pix):
    return {(x, y) for x, y in pix if any((x + dx, y + dy) not in pix for dx, dy in N4)}


def dilate(pix):
    return pix | {(x + dx, y + dy) for x, y in pix for dx in (-1, 0, 1) for dy in (-1, 0, 1)}


def odd_head(w, cx):
    """(width, centre) of a head of width w about cx, made odd (a 1 px point)."""
    w, cx = int(w), float(cx)
    if w % 2 == 0:
        w -= 1
    if cx == int(cx):   # centred on a pixel boundary: on the column before it
        cx -= .5
    return w, cx


def odd_axis(s, c):
    """(width, low edge) of a band s px wide (a shaft, a body) about c, on
    the same axis odd_head gives a head about c: odd, the same column."""
    s, c = int(s), float(c)
    if s % 2 == 0:
        s -= 1
        if c == int(c):
            c -= .5
    return s, math.floor(c - s / 2)   # an odd band about a boundary: the column before, as odd_head


def head_set(cx, base, w, d):
    """A stepped (45 degree) arrowhead: its base row/column w px wide centred
    on cx (cx - w/2 whole), starting at the edge `base` and pointing d
    ('u', 'd', 'l', 'r'). Returns (pixels, tip edge).
    Every head ends in a 1 px point (user, 10.12.2026: no flat 2 px tips):
    an even width is drawn one pixel narrower, on the pixel column just
    before cx (odd_axis gives a shaft under it the same axis); its length
    and tip stay."""
    w, cx = odd_head(w, cx)
    out, i, wid = set(), 0, w
    while wid > 0:
        lo = int(round(cx - wid / 2))
        for a in range(lo, lo + wid):
            if d == "d":
                out.add((a, base + i))
            elif d == "u":
                out.add((a, base - 1 - i))
            elif d == "r":
                out.add((base + i, a))
            else:
                out.add((base - 1 - i, a))
        i += 1
        wid -= 2
    tip = base + i if d in "dr" else base - i
    return out, tip


# ---- small labels: "abc" as two lines ------------------------------------------
ABC_LINES_MAX = 20   # px: at this size and under, label letters are two lines
_ABC = re.compile(r'<text\b[^>]*>[abc]</text>')
_FILL = re.compile(r'fill="(#[0-9a-fA-F]{6})"')
_SHAPE_FILL = re.compile(r'<(?:path|rect|circle|ellipse|polygon)\b[^>]*?fill="(#[0-9a-fA-F]{6})"')


def _fill_pixels(body, size):
    """The pixels of `body` (24 unit grid) in its last filled shape's fill colour."""
    fills = _SHAPE_FILL.findall(body)
    if not fills:
        return set()
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
           f'viewBox="0 0 {size} {size}" stroke-width="1">{body_at(body, size)}</svg>')
    image = sp._plain_raster(svg, size)
    want = sp.np.array(sp._rgb(fills[-1]), sp.np.float32)
    near = (sp.np.abs(image[..., :3] - want).max(-1) < 0.03) & (image[..., 3] > 0.99)
    ys, xs = sp.np.nonzero(near)
    return set(zip(xs.tolist(), ys.tolist()))


def abc_lines(inside, size):
    """Two 1 px lines, one under the other, centred on the fill `inside`
    (its full-width rows), never touching its edge."""
    if not inside:
        return set()
    rows = {}
    for x, y in inside:
        rows.setdefault(y, set()).add(x)
    widest = max(len(v) for v in rows.values())
    body = sorted(y for y, v in rows.items() if len(v) >= 0.6 * widest)
    y0, y1 = body[0], body[-1]
    h = y1 - y0 + 1
    block = 3 if (h - 3) % 2 == 0 else 4      # a 1 px gap, or 2 px to stay centred
    if h - block < 2:
        block = 3 if h - 3 >= 2 else h
    top = y0 + (h - block) // 2
    pair = (top, top + block - 1)
    lo = max(min(rows[y]) for y in pair)
    hi = min(max(rows[y]) for y in pair)
    for y in pair:  # the run of fill through the middle of both rows
        xs = rows[y]
        mid = (lo + hi) // 2
        a = b = mid
        while a - 1 in xs:
            a -= 1
        while b + 1 in xs:
            b += 1
        lo, hi = max(lo, a), min(hi, b)
    m = 1 if size <= 16 else 2
    return {(x, y) for y in pair for x in range(lo + m, hi - m + 1)}


DROPPED = []   # pixels a drawing put outside its square (a cut-off mark): must stay empty
KEEP_LINES = set()   # line colours never lightened inside a body (studio_pxicons._v20_exact)
HALOS = ("#fefefe",)   # studio_pxicons.HALO: the white ring laid round marks over other shapes


# ---- real font glyphs (round 7, user 10.12.2026) --------------------------------
# Letters, numbers and signs are Inter's own outlines, anti-aliased (not
# pixel sets): the baseline and the cap height on whole pixels, the ink's
# left edge on a pixel boundary. They reach studio_pro.finish_icon as an
# overlay (aa_split), so the solid-pixel pass never touches them.
FONTS = {"semibold": "Inter-SemiBold.ttf", "regular": "Inter-Regular.ttf", "italic": "Inter-Italic.ttf"}
_RAW = {}


def _raw_font(face, size):
    key = (face, round(size, 3))
    if key not in _RAW:
        from qgis.PyQt.QtGui import QRawFont, QFont  # pylint: disable=import-outside-toplevel
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", FONTS[face])
        _RAW[key] = QRawFont(path, size, QFont.HintingPreference.PreferNoHinting)
    return _RAW[key]


def glyph_path(text, face, size):
    """(QPainterPath of `text` at `size` px, baseline at y 0, pen at x 0)."""
    from qgis.PyQt.QtGui import QPainterPath  # pylint: disable=import-outside-toplevel
    raw = _raw_font(face, size)
    idx = raw.glyphIndexesForString(text)
    adv = raw.advancesForGlyphIndexes(idx)
    out, x = QPainterPath(), 0.0
    for i, a in zip(idx, adv):
        out.addPath(raw.pathForGlyph(i).translated(x, 0))
        x += a.x()
    return out


def path_d(path, dx=0.0, dy=0.0, sx=1.0, sy=1.0, skew=0.0):
    """SVG path data of a QPainterPath (x' = x*sx + skew*y + dx, y' = y*sy + dy)."""
    out, i, n = [], 0, path.elementCount()
    while i < n:
        e = path.elementAt(i)
        kind = getattr(e.type, "value", e.type)

        def pt(el):
            return f"{f(el.x * sx + skew * el.y + dx)} {f(el.y * sy + dy)}"
        if kind == 0:
            out.append("M" + pt(e))
        elif kind == 1:
            out.append("L" + pt(e))
        elif kind == 2:
            out.append("C" + pt(e) + " " + pt(path.elementAt(i + 1)) + " " + pt(path.elementAt(i + 2)))
            i += 2
        i += 1
    return "".join(out) + "Z"


def cap_ratio(face="semibold"):
    raw = _raw_font(face, 100)
    return raw.capHeight() / 100


def aa_split(svg_text, px):
    """Moves the anti-aliased glyphs (data-aa) of a pixel drawing, and the
    marks drawn after them (data-top), into studio_pro.AA for finish_icon."""
    if 'data-aa="1"' not in svg_text or getattr(sp.AA, "keep", False):
        getattr(sp.AA, "layers", {}).pop(px, None)
        return svg_text
    moved = []

    def take(m):
        moved.append(m.group(0))
        return ""
    rest = re.sub(r'<(?:path|rect)\b[^>]*data-(?:aa|top)="1"[^>]*/>', take, svg_text)
    if not hasattr(sp.AA, "layers"):
        sp.AA.layers = {}
    sp.AA.layers[px] = [sp_sharp.recolour(m) for m in moved]   # the palette the drawing gets
    return rest


def _grow(a, b, r):
    """b (a table's largest size's value) for a size r times that size, value
    by value (tuples and lists element-wise; anything else as b): a value
    that grew from a (the smallest size) grows in proportion; one that stayed
    (1 px lines, gaps) or shrank (margins) stays."""
    if isinstance(b, (tuple, list)) and isinstance(a, (tuple, list)) and len(a) == len(b):
        return type(b)(_grow(x, y, r) for x, y in zip(a, b))
    if isinstance(b, bool) or not isinstance(b, (int, float)) or not isinstance(a, (int, float)):
        return b
    if abs(b) <= abs(a):
        return b
    v = b * r
    if isinstance(b, float):
        return v
    # rounded down, so a grown drawing never runs past its square
    if (b - a) % 2 == 0:            # an even step keeps the parity (odd widths stay centred)
        return b + 2 * int(math.floor((v - b) / 2))
    return int(math.floor(v))


class G:
    def __init__(self, px):
        self.px, self.k, self.c = px, px / 24, px / 2
        sp.AA.canvas = px                     # circles drawn from now on belong to this size
        # A new drawing: earlier circles of this size are stale (the theme
        # build's render_icon_color path never pops them; they piled up).
        if not hasattr(sp.AA, "circles"):
            sp.AA.circles = {}
        sp.AA.circles[px] = []
        # The drawing step that last painted each pixel (studio_pro.smooth_circles
        # leaves pixels painted over a circle afterwards alone).
        self.step = 0
        self.steps = {}
        if not hasattr(sp.AA, "steps"):
            sp.AA.steps = {}
        sp.AA.steps[px] = self.steps
        if not hasattr(sp.AA, "curves"):
            sp.AA.curves = {}
        self.curves = sp.AA.curves[px] = []   # studio_pro.true_curves
        self.T = 1                            # every line 1 px (iron rule)
        self.V = 3 if px < 20 else (4 if px < 32 else 5)   # vertex square
        self.out = []
        self.text = False   # letters drawn: later pixel marks go above them (data-top)
        self.inside = set()  # the last body's fill pixels (where small "abc" lines go)
        self.under = {}      # pixel -> the body fill drawn there (round 4: lines inside bodies)

    def by(self, table):
        if self.px in table:
            return table[self.px]
        keys = sorted(k for k in table if isinstance(k, int))
        if len(keys) >= 2 and self.px > keys[-1]:
            # Past the table's largest size (the ribbon's large buttons:
            # 44 px at QGIS icon size 32, 64 at 48): the values that grow
            # with the size grow in proportion, so the drawing fills its
            # square like the others instead of staying the largest size's
            # drawing in a bigger square (Pan, Attribute Table, Plugins).
            k0, k1 = keys[0], keys[-1]
            return _grow(table[k0], table[k1], self.px / k1)
        return table[min(table, key=lambda s: abs(s - self.px))]

    # ---- placing ------------------------------------------------------------
    def sym(self, v):
        o = v - self.c
        return self.c + math.copysign(math.floor(abs(o) + .5), o)

    def p(self, u):
        return int(self.sym(u * self.k))

    def start(self, u, d):
        """Left/top px edge of a d px wide thing centred on unit u, mirror-consistent."""
        v = u * self.k
        if abs(v - self.c) < 1e-6:
            return int(math.floor(self.c - d / 2))
        return int(self.sym(v - d / 2) if v < self.c else self.sym(v + d / 2) - d)

    def span(self, centre_u, t):
        a = self.start(centre_u, t)
        return a, a + t

    def mid(self, u, d):
        return self.start(u, d) + d / 2

    # ---- emitting -----------------------------------------------------------
    def add(self, s):
        self.out.append(s)
        return self

    def pixels(self, pix, col, line=True):
        self.step += 1
        for p in pix:
            self.steps[p] = self.step
        if not getattr(self, "_in_shape", False):
            self._mark_circle(pix, self.step, self.step)
        rows = {}
        for x, y in pix:
            if 0 <= x < self.px and 0 <= y < self.px:
                rows.setdefault(y, set()).add(x)
            elif col not in HALOS:   # a halo past the edge separates nothing: clipped, not a lost mark
                DROPPED.append((self.px, x, y, col))
        if (line and self.px >= LINE_FROM and LINE_STEP and col not in (WHITE, "#fefefe") and col not in KEEP_LINES
                and pix and not getattr(self, "_in_shape", False)):
            fills = [self.under[p] for p in pix if p in self.under]
            if len(fills) >= .7 * len(pix):
                below = max(set(fills), key=fills.count)
                col = lighter(col, LINE_STEP, below)
        d = []
        for y, xs in sorted(rows.items()):
            xs = sorted(xs)
            start = prev = xs[0]
            for x in xs[1:] + [None]:
                if x is None or x != prev + 1:
                    d.append(f"M{start} {y}H{prev + 1}V{y + 1}H{start}Z")
                    if x is not None:
                        start = x
                prev = x if x is not None else prev
        if d:
            flag = (' data-line="1"' if line else "") + (' data-top="1"' if self.text else "")
            self.add(f'<path d="{"".join(d)}" fill="{col}" stroke="none"{flag}/>')
        return self

    def curves_in(self, room, first, ovals, silhouette=None):
        """1 px oval lines drawn inside the pixels `room` since step `first`,
        for studio_pro.true_curves to draw as true curves: `ovals` holds
        (pixels, cx, cy, rx, ry, lower half only) with the radii of the
        line's middle; `silhouette` a drum's (X0, X1, Y0, Y1, H)."""
        self.curves.append((set(room), first, self.step, list(ovals), silhouette))

    def _mark_circle(self, pix, first, last):
        """A recorded circle drawn as itself: the steps that painted it."""
        for rec in reversed(getattr(sp.AA, "circles", {}).get(self.px, [])):
            if len(rec) < 7:                     # an arc record (cx, cy, r, span): no pixel set
                continue
            disc = rec[4]
            if disc is pix or (disc is not None and len(disc) == len(pix) and disc == pix):
                rec[5] = first if rec[5] is None else rec[5]
                rec[6] = last
                return

    def shape(self, pix, col, edge=None):
        """A body: its fill, and an edge in its own darker shade: 1 px, 2 px
        at THICK_FROM when that leaves most of the body filled (round 4);
        the edge EDGE_STEP lighter than before, still darker than the fill."""
        if DEEP_BELOW and col.startswith("#") and _hls(sp_sharp.palette(col[1:], "light"))[1] < DEEP_BELOW:
            col = lighter(col, EDGE_STEP)   # deep fills (type tags, slate) one step lighter
        e, w = edge_set(pix), 1
        if self.px >= THICK_FROM:
            e2 = peel(pix, 2)
            if len(pix - e2) >= .45 * len(pix):
                e, w = e2, 2
        self.inside = pix - e
        first = self.step + 1
        inner = None
        for rec in reversed(getattr(sp.AA, "circles", {}).get(self.px, [])):
            if len(rec) < 7:
                continue
            disc = rec[4]
            if disc is pix or (disc is not None and len(disc) == len(pix) and disc == pix):
                _record_circle(rec[0], rec[1], rec[3] - 2 * w, None)   # the edge's inner side: a circle too
                inner = sp.AA.circles[self.px][-1]
                break
        edge = lighter(edge or edge_of(col), EDGE_STEP, col, EDGE_TOP)
        self._in_shape = True
        self.pixels(pix - e, col)
        self.pixels(e, edge)
        self._in_shape = False
        self._mark_circle(pix, first, self.step)
        if inner is not None:
            inner[5], inner[6] = first, self.step
        for p in pix - e:
            self.under[p] = col
        for p in e:
            self.under.pop(p, None)
        return self

    def rect_px(self, x0, y0, x1, y1, fill, outline=False):
        if outline:
            return self.shape(rect_set(x0, y0, x1, y1), fill)
        return self.pixels(rect_set(x0, y0, x1, y1), fill)

    def fill(self, x0, y0, x1, y1, col):
        return self.rect_px(self.p(x0), self.p(y0), self.p(x1), self.p(y1), col)

    def box(self, x0, y0, x1, y1, col):
        return self.rect_px(self.p(x0), self.p(y0), self.p(x1), self.p(y1), col, True)

    def hl(self, y, x0, x1, col, t=None):
        a, b = self.span(y, t or self.T)
        return self.rect_px(self.p(x0), a, self.p(x1), b, col)

    def vl(self, x, y0, y1, col, t=None):
        a, b = self.span(x, t or self.T)
        return self.rect_px(a, self.p(y0), b, self.p(y1), col)

    def sq(self, cx, cy, n, col, outline=False):
        x0, y0 = self.start(cx, n), self.start(cy, n)
        return self.rect_px(x0, y0, x0 + n, y0 + n, col, outline)

    def vertex(self, cx, cy, n=None):
        return self.sq(cx, cy, n or self.V, WHITE, True)

    def disc(self, cx, cy, d, col, body=False):
        x, y = self.mid(cx, d), self.mid(cy, d)
        s = disc_set(x, y, d)
        return self.shape(s, col) if body else self.pixels(s, col)

    def dot(self, cx, cy, col, d=None):
        return self.disc(cx, cy, d or self.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 8}), col)

    def brush(self, samples, w, col):
        pix = set()
        for x, y in samples:
            x0, y0 = math.floor(x - w / 2 + .5), math.floor(y - w / 2 + .5)
            pix.update((x0 + i, y0 + j) for i in range(w) for j in range(w))
        return pix

    def seg_set(self, pts, w=None):
        w = w or self.T
        smp = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            X0, Y0, X1, Y1 = x0 * self.k, y0 * self.k, x1 * self.k, y1 * self.k
            n = int(max(abs(X1 - X0), abs(Y1 - Y0)) * 4) + 1
            smp += [(X0 + (X1 - X0) * i / n, Y0 + (Y1 - Y0) * i / n) for i in range(n + 1)]
        return self.brush(smp, w, None)

    def seg(self, pts, col, w=None):
        return self.pixels(self.seg_set(pts, w), col)

    def diag(self, x0, y0, n, t, col, down=True):
        """A 45 degree bar from px (x0, y0), n steps, t px thick: each row t px."""
        pix = {(x0 + i + j, y0 + (i if down else -i)) for i in range(n) for j in range(t)}
        return self.pixels(pix, col)

    def arrow(self, cx, tail, tip, col, s=None, n=None, horizontal=False):
        """A straight arrow along x = cx (or y = cx), from the unit tail to the tip,
        shaft s px, head s + 2n wide, its sides 45 degree steps."""
        s = s or self.T
        n = n or self.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
        w = s + 2 * n
        c = self.mid(cx, s)
        t0, t1 = self.p(tail), self.p(tip)
        L = (w + 1) // 2
        if t1 > t0:  # pointing down / right
            base = t1 - L
            hd, _ = head_set(c, base, w, "r" if horizontal else "d")
            shaft = (t0, base)
        else:
            base = t1 + L
            hd, _ = head_set(c, base, w, "l" if horizontal else "u")
            shaft = (base, t0)
        s, a = odd_axis(s, c)
        sh = rect_set(shaft[0], a, shaft[1], a + s) if horizontal else rect_set(a, shaft[0], a + s, shaft[1])
        return self.pixels(hd | sh, col)

    def ring(self, cx, cy, d, col, w=None):
        x, y = self.mid(cx, d), self.mid(cy, d)
        return self.pixels(ring_set(x, y, d, w or self.T), col)

    RING_W = 2   # ring arrows 2 px at every size (user, 8.12.2026: 1 px circles read thin and broken)

    def ring_n(self):
        return self.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})

    def ring_arrow_px(self, X, Y, d, cw=True, w=None, n=None):
        """A ring arrow round the px point (X, Y) (whole numbers, d even): a
        clean ring open in its upper right quarter, a stepped head at its top
        end pointing right (cw) or mirrored. The head stands n px above the ring."""
        w = w or self.RING_W
        n = n or self.ring_n()
        r = peel(disc_set(X, Y, d), w)
        r = {(x, y) for x, y in r if not (x + .5 > X and y + .5 < Y)}
        top = Y - d // 2
        # 10.12.2026 (user): the head wider, odd, a 1 px point
        hd, _ = head_set(top + w / 2, X, w + 2 * n + 3, "r")
        pix = r | hd
        if not cw:
            pix = {(2 * X - 1 - x, y) for x, y in pix}
        return pix

    def ring_arrow_set(self, cx, cy, d, cw=True, w=None, n=None):
        """ring_arrow_px about the unit point (cx, cy), moved into the square."""
        X, Y = int(round(self.mid(cx, d))), int(round(self.mid(cy, d)))
        return fit(self.ring_arrow_px(X, Y, d, cw, w, n), self.px)

    def units(self, body, letters=False):
        """A body on the 24 unit grid. Up to ABC_LINES_MAX px, a label's
        "abc" (unreadable there) becomes two lines in its colour, centred
        on the tag's fill (user, 8.12.2026); `letters` keeps the letters."""
        abc = _ABC.findall(body)
        if abc and not letters and self.px <= ABC_LINES_MAX:
            rest = _ABC.sub("", body)
            if rest.strip():
                self.add(body_at(rest, self.px))
                self.inside = _fill_pixels(rest, self.px)
            ink = _FILL.search(abc[0]).group(1)
            return self.pixels(abc_lines(self.inside, self.px), ink)
        self.text = self.text or "<text" in body
        return self.add(body_at(body, self.px))

    def path(self, d, col, outline=True, extra=""):
        toks, out, cmd, i = re.findall(r"[MLHVACQZ]|-?\d*\.?\d+", d), [], "", 0
        while i < len(toks):
            t = toks[i]
            if t.isalpha():
                cmd = t; out.append(t); i += 1; continue
            if cmd == "A":
                rx, ry, rot, lg, sw, x, y = toks[i:i + 7]
                out.append(f"{f(float(rx) * self.k)} {f(float(ry) * self.k)} {rot} {lg} {sw} "
                           f"{f(float(x) * self.k)} {f(float(y) * self.k)}")
                i += 7
            else:
                out.append(f(float(t) * self.k)); i += 1
        stroke = 'stroke="#000000"' if outline else 'stroke="none"'
        return self.add(f'<path d="{" ".join(out)}" fill="{col}" {stroke}{extra}/>')

    def glyph(self, text, col, cap, cx=None, x0=None, base=None, cy=None, face="semibold", bold=0.0,
              wide=1.0, skew=0.0, snap=True, maxw=None):
        """Real font text (Inter's outlines): capitals `cap` px tall (a whole
        number), the baseline `base` (px) or the caps centred on `cy`; the
        ink centred on `cx` or starting at `x0` (px). `bold` thickens every
        stroke by that many px, `wide` stretches it across. Returns its
        ink box (x0, top, x1, base)."""
        steps = 0
        while True:
            size = cap / cap_ratio(face)
            path = glyph_path(text, face, size)
            r = path.boundingRect()
            w = (r.width() * wide) + bold
            if maxw is None or w <= maxw or cap <= 4:
                break
            if wide > .82 and w * .82 / wide <= maxw:   # first a little narrower
                steps += 1
                if steps > 8:
                    # the ratio of widths ignores the bold width, which does
                    # not narrow, and can creep towards maxw forever: exactly
                    # as narrow as needed
                    wide = max(.82, (maxw - bold) / r.width() - 1e-9)
                    if r.width() * wide + bold > maxw:
                        cap -= 1
                        continue
                else:
                    wide = max(.82, wide * maxw / w)
                continue
            cap -= 1   # too wide for maxw: a pixel lower
        if base is None:
            base = int(round(cy + cap / 2))
        left = x0 if x0 is not None else cx - w / 2
        if snap:
            left = math.floor(left + .5)
        dx = left + bold / 2 - r.left() * wide
        d = path_d(path, dx, base, wide, 1.0, skew)
        stroke = (f' stroke="{col}" stroke-width="{f(bold)}" stroke-linejoin="round"' if bold
                  else ' stroke="none"')
        self.add(f'<path d="{d}" fill="{col}"{stroke} data-aa="1"/>')
        self.text = True
        return left, base - cap, left + w, base

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" data-exact="1" width="{self.px}" height="{self.px}" '
                f'viewBox="0 0 {self.px} {self.px}" stroke-width="1" stroke-linejoin="miter" '
                f'stroke-miterlimit="2.5">{"".join(self.out)}</svg>')
