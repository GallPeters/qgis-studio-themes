"""Colourful Pro, sharp and on the pixel grid (v1.8).

Applied to every Colourful Pro drawing before studio_pro's own steps:
- one palette: seven hue families (red, brown, amber, green, teal, blue,
  purple) and slate, fixed lightness steps, two saturations; black (the
  outline signal) and white kept;
- sharp geometry: rounded corners become pointed 90 degree corners and
  peaks (a curve between two straight sides becomes the point where they
  meet, the shape fitted back into its box); round joins mitred, round caps
  square, rect corners square. Whole circles and curves that are the
  object (EXEMPT_PREFIX: pan hand, magnifier, curved arrows, globes, pins,
  eye, letters...) keep their curves, only their small rounded corners
  squared. Line drawings stay lines;
- a clear gap (GAP_PX) between separate shapes that nearly touch;
- tag letters larger (cap height up to TAG_CAP_SHARE of the tag), a
  touch condensed so the letters keep their spacing;
- every vertex on a pixel centre at the size drawn;
- the raster hinted (`hinted`): straight edges and square corners exactly
  on pixel boundaries, one blended pixel on slanted and curved edges;
  square corner pixels solid; near-black ink in one slate ink.
"""
import colorsys
import contextlib
import math
import re
import threading

from qgis.PyQt.QtCore import QPointF, Qt
from qgis.PyQt.QtGui import QPainterPath, QPainterPathStroker

try:
    import numpy as np
except ImportError:  # pragma: no cover - QGIS ships numpy
    np = None

# Off: Colourful Pro as in v1.7.
ON = True

# ---- Sharp geometry ----------------------------------------------------------
EXEMPT_PREFIX = (
    "hand-stop", "zoom-", "search", "world", "web-", "browser-www", "network", "clock", "stopwatch", "history",
    "refresh", "repeat", "rotate", "feat-rotate", "arrow-back", "arrow-forward", "undo-all", "corner-down-right",
    "circle", "help-circle", "info-circle", "current-location", "compass", "target", "radar", "gps", "focus-",
    "lifebuoy", "map-pin", "pin", "pinned", "point", "droplet", "flame", "heart", "cloud", "eye", "sun",
    "brightness-", "contrast", "chart-pie", "chart-arcs", "oval", "sphere", "shape-circle", "shape-ellipse",
    "buffer", "cap-round", "join-round", "feat-chamfer", "wave-sine", "vector-spline", "vector-bezier", "lasso",
    "brand-python", "puzzle", "lock", "plant", "palette", "link", "paperclip", "magnet", "user", "circles", "chart-dots",
    "chart-scatter", "layer-point", "label-eye", "copyright", "tree-", "close-x", "bold", "italic",
    "strikethrough", "underline", "heading", "letter-case", "typography", "text-", "language",
    # 7.12.2026 (curve scan: large curves flattened): the bug's round body,
    # digits, a page's database drum, curved merge arrows (not the hammer:
    # its small round handle end came out pointed).
    "bug", "list-numbers", "file-database", "arrow-merge",
)


def exempt(spec):
    base = spec.split("+")[0]
    return any(base == p or base.startswith(p) for p in EXEMPT_PREFIX)


# Drawn in device pixels already (studio_icons PRO_PIXEL): left as drawn;
# the geometry steps pushed their triangles onto the square's edges.
UNTOUCHED = frozenset(("tree-expand", "tree-collapse"))
# Slanted curved drawings (the styling brush at 45 degrees): not put on
# the pixel grid; their curve ends snapped while the control points
# stayed, and the edges came out lumpy, every pixel showing.
OFF_GRID = frozenset(("palette", "brush", "settings"))
# Round all over (knobs and holes alike): no corner squared at all, only
# put on the pixel grid. Even small-corner squaring turned the puzzle's
# round holes square.
ROUND = ("puzzle",)


def round_all(spec):
    base = spec.split("+")[0]
    return any(base == p or base.startswith(p) for p in ROUND)


def _sharpened(svg, spec):
    if spec is None:
        return sharpen(svg)
    if round_all(spec):
        return svg
    return sharpen_corners(svg) if exempt(spec) else sharpen(svg)


_TOK = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
_ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}


def _f(v):
    return f"{round(v, 4):g}"


def _norm(v):
    n = math.hypot(*v)
    return (v[0] / n, v[1] / n) if n > 1e-9 else None


def _turn(t0, t1):
    c = max(-1.0, min(1.0, t0[0] * t1[0] + t0[1] * t1[1]))
    return math.degrees(math.acos(c))


def _meet(p0, t0, p1, t1):
    """Where the ray p0 + a*t0 (a>0) meets the ray p1 - b*t1 (b>0)."""
    # p0 + a*t0 = p1 - b*t1  ->  a*t0 + b*t1 = p1 - p0
    den = t0[0] * t1[1] - t0[1] * t1[0]
    if abs(den) < 1e-9:
        return None
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    a = (dx * t1[1] - dy * t1[0]) / den
    b = (t0[0] * dy - t0[1] * dx) / den
    if a <= 1e-6 or b <= 1e-6:
        return None
    chord = math.hypot(dx, dy)
    if a > 1.25 * chord + 1e-6 or b > 1.25 * chord + 1e-6:
        return None
    return (p0[0] + a * t0[0], p0[1] + a * t0[1])


def _cubic_pt(p, t):
    mt = 1 - t
    return tuple(mt ** 3 * p[0][k] + 3 * mt * mt * t * p[1][k] + 3 * mt * t * t * p[2][k] + t ** 3 * p[3][k]
                 for k in (0, 1))


def _split(p, t=0.5):
    def lerp(a, b):
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    a, b, c = lerp(p[0], p[1]), lerp(p[1], p[2]), lerp(p[2], p[3])
    d, e = lerp(a, b), lerp(b, c)
    m = lerp(d, e)
    return (p[0], a, d, m), (m, e, c, p[3])


def _tangents(p):
    t0 = _norm((p[1][0] - p[0][0], p[1][1] - p[0][1])) or _norm((p[2][0] - p[0][0], p[2][1] - p[0][1]))
    t1 = _norm((p[3][0] - p[2][0], p[3][1] - p[2][1])) or _norm((p[3][0] - p[1][0], p[3][1] - p[1][1]))
    return t0, t1


def _cubic_corners(p, depth=0):
    """Points (after p0) replacing the cubic p by straight lines and corners."""
    t0, t1 = _tangents(p)
    if t0 is None or t1 is None:
        return [p[3]]
    turn = _turn(t0, t1)
    if turn < 8:
        return [p[3]]
    corner = _meet(p[0], t0, p[3], t1) if turn <= 170 else None
    if corner is not None:
        return [corner, p[3]]
    if depth >= 3:
        return [p[3]]
    a, b = _split(p)
    return _cubic_corners(a, depth + 1) + _cubic_corners(b, depth + 1)


def _arc_cubics(x1, y1, rx, ry, phi, fa, fs, x2, y2):
    """The SVG arc as one cubic Bezier per <= 90 degrees, and its sweep in degrees."""
    if rx == 0 or ry == 0 or (x1 == x2 and y1 == y2):
        return None
    rx, ry = abs(rx), abs(ry)
    cp, sp = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    dx2, dy2 = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = cp * dx2 + sp * dy2, -sp * dx2 + cp * dy2
    lam = x1p ** 2 / rx ** 2 + y1p ** 2 / ry ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    co = math.sqrt(max(0.0, num / den)) if den else 0.0
    if fa == fs:
        co = -co
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx = cp * cxp - sp * cyp + (x1 + x2) / 2
    cy = sp * cxp + cp * cyp + (y1 + y2) / 2

    def ang(ux, uy, vx, vy):
        return math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
    th1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dth = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not fs and dth > 0:
        dth -= 2 * math.pi
    elif fs and dth < 0:
        dth += 2 * math.pi
    n = max(1, math.ceil(abs(dth) / (math.pi / 2) - 1e-6))
    d = dth / n
    k = 4 / 3 * math.tan(d / 4)

    def pt(t):
        return (cx + rx * math.cos(t) * cp - ry * math.sin(t) * sp, cy + rx * math.cos(t) * sp + ry * math.sin(t) * cp)

    def dv(t):
        return (-rx * math.sin(t) * cp - ry * math.cos(t) * sp, -rx * math.sin(t) * sp + ry * math.cos(t) * cp)
    out = []
    for i in range(n):
        a, b = th1 + i * d, th1 + (i + 1) * d
        p0, p3 = pt(a), pt(b)
        da, db = dv(a), dv(b)
        out.append((p0, (p0[0] + k * da[0], p0[1] + k * da[1]), (p3[0] - k * db[0], p3[1] - k * db[1]), p3))
    return out, abs(math.degrees(dth))


def _whole_corners(cubics):
    """The arc (as cubics) replaced as a whole: the meeting point of its end
    tangents when it turns <= 170 degrees, else two halves (a semicircle
    -> two right angles)."""
    first, last = cubics[0], cubics[-1]
    t0, _ = _tangents(first)
    _, t1 = _tangents(last)
    if t0 and t1 and _turn(t0, t1) <= 170:
        c = _meet(first[0], t0, last[3], t1)
        if c is not None:
            return [c, last[3]]
    if len(cubics) >= 2:
        h = len(cubics) // 2
        return _whole_corners(cubics[:h]) + _whole_corners(cubics[h:])
    return _cubic_corners(cubics[0])


def _parse(d):
    """Absolute segments: (kind, start, end, data); kinds M L C A Z
    (H/V -> L, S/Q/T -> C)."""
    toks = _TOK.findall(d)
    segs, i, cmd = [], 0, None
    x = y = sx = sy = 0.0
    last_c = last_q = None
    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]
            i += 1
            if cmd in "Zz":
                segs.append(("Z", (x, y), (sx, sy), None))
                x, y = sx, sy
                last_c = last_q = None
                continue
        up, rel = cmd.upper(), cmd.islower()
        n = _ARGS[up]
        a = [float(t) for t in toks[i:i + n]]
        i += n
        if len(a) < n:
            break
        ox, oy = (x, y) if rel else (0.0, 0.0)
        pc, pq = last_c, last_q
        last_c = last_q = None
        s = (x, y)
        if up == "M":
            x, y = sx, sy = a[0] + ox, a[1] + oy
            segs.append(("M", s, (x, y), None))
            cmd = "l" if rel else "L"
            continue
        if up in "LHV":
            e = ((a[0] + ox, a[1] + oy) if up == "L" else (a[0] + ox, y) if up == "H" else (x, a[0] + oy))
            segs.append(("L", s, e, None))
        elif up in "CS":
            if up == "C":
                c1, c2, e = (a[0] + ox, a[1] + oy), (a[2] + ox, a[3] + oy), (a[4] + ox, a[5] + oy)
            else:
                c1 = (2 * x - pc[0], 2 * y - pc[1]) if pc else (x, y)
                c2, e = (a[0] + ox, a[1] + oy), (a[2] + ox, a[3] + oy)
            last_c = c2
            segs.append(("C", s, e, (c1, c2)))
        elif up in "QT":
            if up == "Q":
                q, e = (a[0] + ox, a[1] + oy), (a[2] + ox, a[3] + oy)
            else:
                q = (2 * x - pq[0], 2 * y - pq[1]) if pq else (x, y)
                e = (a[0] + ox, a[1] + oy)
            last_q = q
            c1 = (x + 2 / 3 * (q[0] - x), y + 2 / 3 * (q[1] - y))
            c2 = (e[0] + 2 / 3 * (q[0] - e[0]), e[1] + 2 / 3 * (q[1] - e[1]))
            segs.append(("C", s, e, (c1, c2)))
        else:
            e = (a[5] + ox, a[6] + oy)
            segs.append(("A", s, e, tuple(a[:5])))
        x, y = e
    return segs


def _line_dir(seg):
    return _norm((seg[2][0] - seg[1][0], seg[2][1] - seg[1][1]))


def _neighbour_dirs(segs, i):
    """Directions of the straight sides before and after curve i (None
    where there is no straight side)."""
    prev = _line_dir(segs[i - 1]) if i > 0 and segs[i - 1][0] in "LZ" else None
    nxt = None
    end = segs[i][2]
    if i + 1 < len(segs) and segs[i + 1][0] in "LZ":
        nxt = _line_dir(segs[i + 1])
    if nxt is None and (i + 1 >= len(segs) or segs[i + 1][0] in "MZ"):
        # Open subpath ending near its start: the side after the curve is
        # the subpath's first line.
        k = i
        while k > 0 and segs[k][0] != "M":
            k -= 1
        if segs[k][0] == "M" and k + 1 < len(segs) and segs[k + 1][0] == "L":
            st = segs[k][2]
            if math.hypot(end[0] - st[0], end[1] - st[1]) < 0.75:
                nxt = _line_dir(segs[k + 1])
    if prev is None and i > 0 and segs[i - 1][0] == "M":
        # A subpath starting on the curve and closing with a line into it.
        for k in range(i + 1, len(segs)):
            if segs[k][0] == "M":
                break
            if segs[k][0] in "LZ" and (k + 1 >= len(segs) or segs[k + 1][0] == "M"):
                if math.hypot(segs[k][2][0] - segs[i][1][0], segs[k][2][1] - segs[i][1][1]) < 0.75:
                    prev = _line_dir(segs[k])
    return prev, nxt


def _seg_len(seg):
    return math.hypot(seg[2][0] - seg[1][0], seg[2][1] - seg[1][1])


def _straighten_runs(segs, short):
    """Rounded corners already flattened into many tiny lines: a run of 3+
    lines each shorter than `short` between two longer straight sides is
    replaced by the point where those sides meet."""
    out = list(segs)
    i = 0
    while i < len(out):
        if out[i][0] == "L" and _seg_len(out[i]) < short:
            j = i
            while j < len(out) and out[j][0] == "L" and _seg_len(out[j]) < short:
                j += 1
            run = j - i
            prev = out[i - 1] if i > 0 and out[i - 1][0] in "LZ" and _seg_len(out[i - 1]) >= short else None
            nxt = out[j] if j < len(out) and out[j][0] in "LZ" and _seg_len(out[j]) >= short else None
            if nxt is None and (j >= len(out) or out[j][0] == "M"):
                k = i
                while k > 0 and out[k][0] != "M":
                    k -= 1
                if out[k][0] == "M" and k + 1 < len(out) and out[k + 1][0] == "L" and _seg_len(out[k + 1]) >= short:
                    st = out[k][2]
                    if math.hypot(out[j - 1][2][0] - st[0], out[j - 1][2][1] - st[1]) < 2 * short:
                        nxt = out[k + 1]
            if run >= 3 and prev is not None and nxt is not None:
                s, e = out[i][1], out[j - 1][2]
                d0, d1 = _line_dir(prev), _line_dir(nxt)
                c = _meet(s, d0, e, d1) if d0 and d1 and 8 <= _turn(d0, d1) <= 170 else None
                if c is not None:
                    out[i:j] = [("L", s, c, None), ("L", c, e, None)]
                    i += 2
                    continue
            i = j
        else:
            i += 1
    return out


def _bbox(points):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def _shape_points(segs):
    """Points on the drawn outline (curves sampled), for its bounding box."""
    pts = []
    for kind, s, e, data in segs:
        if kind == "M":
            pts.append(e)
        elif kind in "LZ":
            pts.append(e)
        elif kind == "C":
            cub = (s, data[0], data[1], e)
            pts += [_cubic_pt(cub, t / 8) for t in range(1, 9)]
        else:
            res = _arc_cubics(s[0], s[1], *data[:3], int(data[3]), int(data[4]), e[0], e[1])
            for cub in (res[0] if res else []):
                pts += [_cubic_pt(cub, t / 8) for t in range(1, 9)]
            pts.append(e)
    return pts


def sharpen_path(d, mode="full", small=4.0):
    """mode "full": every curve straight; "corners": only short rounded
    corners (<= 100 degrees, chord <= `small`) made pointy. A curve between
    two straight sides becomes the point where those sides meet; the shape
    is then fitted back into its original bounding box (same size, only
    the corners change)."""
    orig = _parse(d)
    segs = _straighten_runs(orig, small * 0.8 / 4.5) if mode == "full" else orig
    items = []  # (cmd, [points], extra)
    changed = segs is not orig and len(segs) != len(orig)
    # Subpaths drawn only with curves (a hole, a ring, a dot, a lens) stay
    # round: they are circles, not rounded corners.
    round_sub, sub, has_line = set(), [], False
    for i, seg in enumerate(segs + [("M", None, None, None)]):
        if seg[0] == "M":
            if sub and not has_line:
                round_sub.update(sub)
            sub, has_line = [], False
        elif seg[0] == "L" or (seg[0] == "Z" and _seg_len(seg) > 1e-6):
            has_line = True
        else:
            sub.append(i)
    for i, (kind, s, e, data) in enumerate(segs):
        if kind in "MLZ":
            items.append((kind, [e], None))
            continue
        if i in round_sub and mode == "full":
            items.append(("C", [data[0], data[1], e], None) if kind == "C" else ("A", [e], data))
            continue
        chord = math.hypot(e[0] - s[0], e[1] - s[1])
        if kind == "C":
            cub = (s, data[0], data[1], e)
            cubics, sweep = [cub], None
        else:
            res = _arc_cubics(s[0], s[1], *data[:3], int(data[3]), int(data[4]), e[0], e[1])
            cubics, sweep = (res[0], res[1]) if res else (None, None)
        if cubics is None:
            items.append(("L", [e], None))
            continue
        t0, _ = _tangents(cubics[0])
        _, t1 = _tangents(cubics[-1])
        prev, nxt = _neighbour_dirs(segs, i)
        d0, d1 = prev or t0, nxt or t1
        turn = _turn(d0, d1) if d0 and d1 else None
        if mode == "full":
            if sweep is not None and sweep > 200:
                pts = None
            elif turn is not None and turn < 8:
                pts = [e]
            else:
                c = _meet(s, d0, e, d1) if turn is not None and turn <= 170 else None
                if c is not None:
                    # A rounded corner bulges towards its corner point; when
                    # the sides meet on the other side of the chord (the
                    # concave gap between gear teeth), it is no corner.
                    mid = cubics[len(cubics) // 2]
                    m = _cubic_pt(mid, 0.5 if len(cubics) % 2 else 0.0)
                    cx_ = (e[0] - s[0]) * (m[1] - s[1]) - (e[1] - s[1]) * (m[0] - s[0])
                    cc_ = (e[0] - s[0]) * (c[1] - s[1]) - (e[1] - s[1]) * (c[0] - s[0])
                    if cx_ * cc_ < 0:
                        c = None
                if c is not None:
                    pts = [c, e]
                elif prev and nxt and turn is not None and turn > 150 and chord > small:
                    # A wide curve between two parallel sides: a drum's or
                    # cylinder's round bottom (database). Flattened, the
                    # drum read as cut off: it keeps its curve.
                    pts = None
                elif prev and nxt:
                    # Straight sides that do not meet (a gear tooth's top,
                    # the gap between teeth): a straight chord.
                    pts = [e]
                else:
                    pts = _whole_corners(cubics) if kind == "A" else _cubic_corners(cub)
        else:
            ok = turn is not None and turn <= 100 and chord <= small and (sweep is None or sweep <= 100)
            c = _meet(s, d0, e, d1) if ok else None
            pts = [c, e] if c is not None else None
        if pts is None:
            items.append(("C", [data[0], data[1], e], None) if kind == "C" else ("A", [e], data))
            continue
        changed = True
        pts[-1] = e
        items += [("L", [q], None) for q in pts]
    if changed:
        ob = _bbox(_shape_points(orig))
        nb = _bbox([q for _k, qs, _x in items for q in qs])
        def fit(v, n0, n1, o0, o1):
            if n1 - n0 < 1e-6 or (n0 >= o0 - 0.05 and n1 <= o1 + 0.05):
                return v
            return o0 + (v - n0) * (o1 - o0) / (n1 - n0)
        if nb[0] < ob[0] - 0.05 or nb[2] > ob[2] + 0.05 or nb[1] < ob[1] - 0.05 or nb[3] > ob[3] + 0.05:
            items = [(k, [(fit(q[0], nb[0], nb[2], ob[0], ob[2]), fit(q[1], nb[1], nb[3], ob[1], ob[3])) for q in qs], x)
                     for k, qs, x in items]
    out = []
    for k, qs, x in items:
        if k == "Z":
            out.append("Z")
        elif k == "C":
            out.append("C" + " ".join(f"{_f(q[0])} {_f(q[1])}" for q in qs))
        elif k == "A":
            rx, ry, rot, fa, fs = x
            out.append(f"A{_f(rx)} {_f(ry)} {_f(rot)} {int(fa)} {int(fs)} {_f(qs[0][0])} {_f(qs[0][1])}")
        else:
            out.append(f"{k}{_f(qs[0][0])} {_f(qs[0][1])}")
    return "".join(out)


def _num_attr(tag, name):
    m = re.search(rf'\s{name}="([-\d.eE+]+)"', tag)
    return float(m.group(1)) if m else None


def _rect(m):
    tag = m.group(0)
    w, h = _num_attr(tag, "width"), _num_attr(tag, "height")
    rx = _num_attr(tag, "rx") or _num_attr(tag, "ry")
    if rx and w and h and rx < 0.49 * min(w, h):
        tag = re.sub(r'\s+r[xy]="[^"]*"', "", tag)
    return tag


def _paths(svg, mode, small):
    return re.sub(r'(<path\b[^>]*?\sd=")([^"]*)(")',
                  lambda m: m.group(1) + sharpen_path(m.group(2), mode, small) + m.group(3), svg)


def _small(svg):
    vb = re.search(r'viewBox="[-\d.]+ [-\d.]+ ([\d.]+)', svg)
    return (float(vb.group(1)) if vb else 24) * 4.5 / 24


def sharpen(svg):
    svg = re.sub(r'stroke-linejoin(="|:\s*)round', r"stroke-linejoin\1miter", svg)
    svg = re.sub(r'stroke-linecap(="|:\s*)round', r"stroke-linecap\1square", svg)
    svg = re.sub(r'stroke-miterlimit="[\d.]+"', 'stroke-miterlimit="10"', svg)
    svg = svg.replace("<svg ", '<svg stroke-miterlimit="10" ', 1) if "stroke-miterlimit" not in svg else svg
    svg = re.sub(r"<rect\b[^>]*>", _rect, svg)
    # Round brackets drawn as text: square brackets (real 90 degree corners).
    svg = re.sub(r">([^<]*)<", lambda m: ">" + m.group(1).replace("(", "[").replace(")", "]") + "<", svg)
    return _paths(svg, "full", _small(svg))


def sharpen_corners(svg):
    """Exempt icons: rounded rects and small rounded corners only."""
    svg = re.sub(r"<rect\b[^>]*>", _rect, svg)
    return _paths(svg, "corners", _small(svg))

# ---- Palette -----------------------------------------------------------------
# Seven hue families + slate; fixed lightness steps; two saturations
# (muted, vivid). Black (#000000, the outline signal) and white untouched.
FAMILIES = {"red": 4, "brown": 26, "amber": 42, "green": 110, "teal": 178, "blue": 212, "purple": 266}
LIGHT = (0.26, 0.38, 0.50, 0.62, 0.74, 0.85, 0.94)
# The flat look: one saturation, lively but not loud (was muted 0.55 or
# vivid 0.85); small accents stronger (studio_pro.ACCENT_SATURATION).
SATS = (0.70,)
# Per family: yellow (amber) needs more to read as yellow, not khaki;
# green and teal less, or they turn loud.
# Coloured fills from mid-tone up this much darker (lightness): the
# lighter ones glared at this saturation.
FILL_DARKER = 0.06
# Every colour (not white, not the greys) a touch darker again (user, on a
# large office screen, 7.12.2026). Light themes only (v1.9 round 4, user:
# icons muted and pale on Premium Dark; the step was asked for on a bright
# screen with a light theme).
COLOUR_DARKER = 0.025
# 7.12.2026: all a little calmer, red and green most (they read loud on a
# large office screen): was red .64, brown .62, amber .86, green .54,
# teal .58, blue .62, purple .58.
FAMILY_SATS = {"red": 0.55, "brown": 0.57, "amber": 0.80, "green": 0.45, "teal": 0.53, "blue": 0.57,
               "purple": 0.53}
# Per family: fills from mid-tone up this much lighter again (user,
# 7.12.2026: the lines inside blue fills, database drums, the transparency
# drop, were hard to see).
FAMILY_LIGHTER = {"blue": 0.06}
SLATE_H, SLATE_S = 213 / 360, 0.13
HEX = re.compile(r"#([0-9a-fA-F]{6})\b")


# Inputs mapped to a fixed colour, past the families (v1.9, user: one
# brighter selection / label yellow; the amber family's steps are too
# orange or too pale for it). Filled in by studio_pxicons.
EXACT_COLOURS = {}


def palette(hexcol, mode=None):
    """The palette colour of an input colour, for a `mode` ("light"/"dark")
    theme: by default the mode of the drawing in progress (drawing())."""
    if mode is None:
        mode = getattr(_STATE, "mode", "light")
    v = hexcol.lower()
    if v in ("000000", "ffffff"):
        return "#" + v
    if v in EXACT_COLOURS:
        return EXACT_COLOURS[v]
    r, g, b = (int(v[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, l, s = colorsys.rgb_to_hls(r, g, b)  # noqa: E741
    l2 = min(LIGHT, key=lambda x: abs(x - l))
    if l > 0.975:
        l2 = l
    if s < 0.2 or l2 >= 0.94 and s < 0.3:
        h2, s2 = SLATE_H, SLATE_S
    else:
        deg = h * 360
        fam = min(FAMILIES.values(), key=lambda f: min(abs(deg - f), 360 - abs(deg - f)))
        # Brown is the muted orange; vivid orange goes to amber.
        if fam == FAMILIES["brown"] and s > 0.55 and l2 >= 0.5:
            fam = FAMILIES["amber"]
        name = next(k for k, v in FAMILIES.items() if v == fam)
        h2, s2 = fam / 360, FAMILY_SATS.get(name, SATS[0])
        # Colours a step darker from mid-tone up: light vivid fills glared.
        if l2 >= 0.5 and l <= 0.975:
            l2 -= FILL_DARKER - FAMILY_LIGHTER.get(name, 0.0)
        if l <= 0.975 and mode != "dark":
            l2 -= COLOUR_DARKER
    r, g, b = colorsys.hls_to_rgb(h2, l2, s2)
    return "#" + "".join(f"{round(c * 255):02x}" for c in (r, g, b))


def recolour(svg):
    return HEX.sub(lambda m: palette(m.group(1)), svg)


def _qpath(d):
    path = QPainterPath()
    for kind, s, e, data in _parse(d):
        if kind == "M":
            path.moveTo(QPointF(*e))
        elif kind == "L":
            path.lineTo(QPointF(*e))
        elif kind == "Z":
            path.closeSubpath()
        elif kind == "C":
            path.cubicTo(QPointF(*data[0]), QPointF(*data[1]), QPointF(*e))
        else:
            res = _arc_cubics(s[0], s[1], *data[:3], int(data[3]), int(data[4]), e[0], e[1])
            if not res:
                path.lineTo(QPointF(*e))
                continue
            for cub in res[0]:
                path.cubicTo(QPointF(*cub[1]), QPointF(*cub[2]), QPointF(*cub[3]))
    return path


def _d(path):
    out = []
    i, n = 0, path.elementCount()
    while i < n:
        el = path.elementAt(i)
        if el.type == QPainterPath.ElementType.MoveToElement:
            out.append(f"M{el.x:.3f} {el.y:.3f}")
        elif el.type == QPainterPath.ElementType.LineToElement:
            out.append(f"L{el.x:.3f} {el.y:.3f}")
        elif el.type == QPainterPath.ElementType.CurveToElement:
            c2, e = path.elementAt(i + 1), path.elementAt(i + 2)
            out.append(f"C{el.x:.3f} {el.y:.3f} {c2.x:.3f} {c2.y:.3f} {e.x:.3f} {e.y:.3f}")
            i += 2
        i += 1
    return "".join(out) + "Z"


def _attr(tag, name):
    m = re.search(rf'\s{name}="([^"]*)"', tag)
    return m.group(1) if m else None


def _num(tag, name, default=0.0):
    v = _attr(tag, name)
    try:
        return float(v) if v is not None else default
    except ValueError:
        return default


# ---- Pixel grid --------------------------------------------------------------
def grid(svg, px):
    """Every path vertex (and control point) moved to the nearest pixel
    centre at `px`, slanted ones too, when the drawing has no scaling
    transforms; tiny shapes (< 3 px) left alone."""
    if re.search(r'transform="[^"]*(scale|matrix|rotate)', re.sub(r"<text\b.*?</text>", "", svg, flags=re.S)):
        return svg
    vb = re.search(r'viewBox="([-\d.]+) ([-\d.]+) ([\d.]+)', svg)
    if not vb:
        return svg
    ox, oy, units = float(vb.group(1)), float(vb.group(2)), float(vb.group(3))
    sc = px / units

    def snap(v, o):
        # Kept inside the canvas: a vertex on its edge went half a pixel
        # out and was cut off (Collapse All's triangles).
        k = min(max(math.floor((v - o) * sc), 0), math.ceil(units * sc) - 1)
        return ((k + 0.5) / sc) + o

    def centred(v, c, o, on_axis):
        # A pixel centre counted from the shape's own centre `c`: points
        # mirrored about it stay mirrored (a triangle's apex stays in the
        # middle of its base); each snapped alone, they rounded one way.
        # Each point's distance from the true centre is rounded the same
        # way on both sides, so mirrored points stay the same distance
        # from the axis (rounded from a pixel centre beside the true one,
        # a 20 and 28 px triangle came out a pixel wider on one side).
        c_px = (c - o) * sc
        d = (v - o) * sc - c_px
        side = 1 if d >= 0 else -1
        if abs(c_px - round(c_px)) < 0.25 and not on_axis:
            # Centre on a pixel boundary, no point on it: the axis stays
            # there, each side half a pixel more than whole pixels.
            k = round(c_px) + side * (math.floor(abs(d) + 1e-6) + 0.5)
        else:
            # A point on the axis (a triangle's apex) needs a pixel centre
            # there.
            k = math.floor(c_px) + 0.5 + side * math.floor(abs(d) + 0.5 + 1e-6)
        k = min(max(k, 0.5), math.ceil(units * sc) - 0.5)
        return k / sc + o

    def edge(v, o):
        # The nearest pixel boundary, inside the canvas.
        return min(max(round((v - o) * sc), 0), math.floor(units * sc)) / sc + o

    def cap_at(m):
        """The path's line cap: its own, else its innermost group's that
        sets one, else the drawing's."""
        tag = m.group(0) + m.string[m.end():m.string.find(">", m.end()) + 1]
        own = _attr(tag, "stroke-linecap")
        if own:
            return own
        head, prev = svg[:m.start()], None
        while prev != head:
            prev = head
            head = re.sub(r"<g[^>]*>(?:(?!<g).)*?</g>", "", head, flags=re.S)
        caps = re.findall(r'stroke-linecap="([^"]*)"', re.sub(r"<[^>]*/>", "", head))
        return caps[-1] if caps else None

    def open_ends(segs):
        """The ends of open sub-paths drawn straight along an axis: index
        -> the segment's other point."""
        ends, n, i = {}, len(segs), 0
        while i < n:
            if segs[i][0] != "M":
                i += 1
                continue
            j = i + 1
            while j < n and segs[j][0] not in "MZ":
                j += 1
            if not (j < n and segs[j][0] == "Z") and j - 1 > i:
                if segs[i + 1][0] == "L":
                    ends[i] = segs[i + 1][2]
                if segs[j - 1][0] == "L":
                    ends[j - 1] = segs[j - 1][1]
            i = j + 1 if j < n and segs[j][0] == "Z" else j
        return ends

    def end_point(e, other, across_x, across_y):
        """A butt-capped line's end on the pixel boundary along the line
        (its width still centred on a pixel): a pixel centre there pushed
        the end half a pixel further, out through the frame it stops at
        (the ticks on the raster calculator's grid)."""
        if abs(e[0] - other[0]) * sc < 0.05 and abs(e[1] - other[1]) * sc >= 1:
            return across_x(e[0]), edge(e[1], oy)
        if abs(e[1] - other[1]) * sc < 0.05 and abs(e[0] - other[0]) * sc >= 1:
            return edge(e[0], ox), across_y(e[1])
        return None

    # A drawing mirror-symmetric as a whole (arrow-merge's legs, split and
    # join arrows): every shape snapped about the drawing's own axis, so
    # mirrored shapes stay mirrored (snapped about their own centres, the
    # left and right legs rounded differently, one came out bent).
    every = []
    for d_all in re.findall(r'<path\b[^>]*?\sd="([^"]*)"', svg):
        try:
            every += [q for _k, _s, e, data in _parse(d_all) for q in ([e] + (list(data) if _k == "C" else []))]
        except (ValueError, IndexError):
            pass
    # Up to a pixel off still counts: outline drawings come here already
    # rounded to pixels once (studio_icons), mirrored points a pixel apart.
    tol = 1.05 / sc

    def symmetric(axis):
        """(the mirror axis, each coordinate's distance from it averaged
        with its mirror partner's) when every point has a partner, else
        None. The axis is the half-pixel line that pairs the points best
        (arrow-merge came with its stem on one axis and its leg ends
        rounded about another)."""
        if len(every) < 2:
            return None
        o = ox if axis == 0 else oy
        vals = [q[axis] for q in every]
        base = math.floor(((min(vals) + max(vals)) / 2 - o) * sc * 2) / 2
        best = None
        for a_px in (base - 0.5, base, base + 0.5, base + 1.0):
            a_u = a_px / sc + o
            # An axis between pixels cannot hold points lying on it (an
            # arrow's tip and stem went half a pixel aside, past the head).
            if a_px % 1 == 0 and any(abs(q[axis] - a_u) * sc < 0.25 for q in every):
                continue
            total, table = 0.0, {}
            for q in every:
                want, other = 2 * a_u - q[axis], q[1 - axis]
                partner = min(every, key=lambda r: abs(r[axis] - want) + abs(r[1 - axis] - other))
                if abs(partner[axis] - want) >= tol or abs(partner[1 - axis] - other) >= tol:
                    break
                total += abs(partner[axis] - want)
                table[round(q[axis], 4)] = (abs(q[axis] - a_u) + abs(partner[axis] - a_u)) / 2
            else:
                if best is None or total < best[0]:
                    best = (total, a_u, table)
        return None if best is None else (best[1], best[2])
    sym_x, sym_y = symmetric(0), symmetric(1)

    def mirrored(v, sym, o):
        # About the mirror axis (a pixel centre or boundary): each side the
        # same whole distance, the pair's averaged one, exactly mirrored.
        a_u, table = sym
        axis = round((a_u - o) * sc * 2) / 2
        avg = table.get(round(v, 4))
        dist = (v - o) * sc - axis if avg is None else math.copysign(avg * sc, v - a_u)
        side = 1 if dist >= 0 else -1
        if (axis * 2) % 2 == 1:
            k = axis + side * math.floor(abs(dist) + 0.5)
        else:
            k = axis + side * (math.floor(abs(dist)) + 0.5)
        k = min(max(k, 0.5), math.ceil(units * sc) - 0.5)
        return k / sc + o

    def one(m):
        d = m.group(2)
        segs = _parse(d)
        ends = open_ends(segs) if cap_at(m) in (None, "butt") else {}
        pts = [q for _k, _s, e, data in segs for q in ([e] + (list(data) if _k == "C" else []))]
        if not pts:
            return m.group(0)
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        if (max(xs) - min(xs)) * sc < 3 and (max(ys) - min(ys)) * sc < 3:
            return m.group(0)
        on_x = any(abs(x - cx) * sc < 0.25 for x in xs)
        on_y = any(abs(y - cy) * sc < 0.25 for y in ys)
        # Only points on a horizontal or vertical straight edge go on the
        # grid (those edges stay hard and crisp). A point joining nothing
        # but slanted lines and curves keeps its true place: snapped, a
        # diagonal's slope and a curve's shape bent by up to half a pixel
        # and their antialiasing came out uneven, stepped.
        # Line ends and the corners and tips of straight slanted lines
        # still go on pixel centres (left off them, an arrowhead's tip
        # and a triangle's apex went soft and lopsided): only points on a
        # curve or arc and on no axis-aligned edge stay free.
        axial, curved = set(), set()
        for kind, s, e, _data in segs:
            keys = ((round(s[0], 4), round(s[1], 4)), (round(e[0], 4), round(e[1], 4)))
            if kind in "LZ" and (abs(e[0] - s[0]) * sc < 0.05 or abs(e[1] - s[1]) * sc < 0.05):
                axial.update(keys)
            elif kind in "CA":
                curved.update(keys)
        out = []
        # Where each point went: a curve's control points move with the
        # end they belong to, so the curve keeps its shape (left behind,
        # they bent circles and the brush unevenly, lumps showing).
        moved = {}

        def shift(p):
            q = moved.get((round(p[0], 4), round(p[1], 4)))
            return (0.0, 0.0) if q is None else (q[0] - p[0], q[1] - p[1])
        for index, (kind, start, e, data) in enumerate(segs):
            if kind == "Z":
                out.append("Z")
                continue
            key = (round(e[0], 4), round(e[1], 4))
            if key in curved and key not in axial:
                ex, ey = e
            else:
                # The line's width across it rounded like the rest of
                # the shape (a pixel centre of its own, a straight edge
                # came out bent where it met the next line).
                def fx(v):
                    return mirrored(v, sym_x, ox) if sym_x is not None else centred(v, cx, ox, on_x)

                def fy(v):
                    return mirrored(v, sym_y, oy) if sym_y is not None else centred(v, cy, oy, on_y)
                ex, ey = (index in ends and end_point(e, ends[index], fx, fy)) or (
                    mirrored(e[0], sym_x, ox) if sym_x is not None else centred(e[0], cx, ox, on_x),
                    mirrored(e[1], sym_y, oy) if sym_y is not None else centred(e[1], cy, oy, on_y))
            if kind in "ML":
                out.append(f"{kind}{ex:.3f} {ey:.3f}")
            elif kind == "C":
                (c1x, c1y), (c2x, c2y) = data
                (d1x, d1y), (d2x, d2y) = shift(start), (ex - e[0], ey - e[1])
                out.append(f"C{c1x + d1x:.3f} {c1y + d1y:.3f} {c2x + d2x:.3f} {c2y + d2y:.3f} {ex:.3f} {ey:.3f}")
            else:
                # Arcs: the end on the grid too and the radii scaled with the
                # chord, so a circle of two half arcs stays a true circle
                # (its start snapped, its end and radius not, the halves
                # differed).
                rx, ry, rot, fa, fs = data
                (sx, sy), (dx, dy) = start, shift(start)
                old = math.hypot(e[0] - sx, e[1] - sy)
                if fa and abs(rx - ry) < 1e-6 and old < rx and out and out[-1].startswith("M"):
                    # Most of a circle on a short chord (history's 330
                    # degree arc): scaled by its snapped chord it doubled
                    # and ran off the square. Its centre goes on a pixel
                    # centre, its radius whole pixels, both ends back on it.
                    h2 = (old / 2) ** 2
                    coef = math.sqrt(max(rx * rx - h2, 0.0) / h2) * (-1 if fa == fs else 1)
                    hx, hy = (sx - e[0]) / 2, (sy - e[1]) / 2
                    ccx, ccy = coef * hy + (sx + e[0]) / 2, -coef * hx + (sy + e[1]) / 2
                    ncx, ncy = snap(ccx, ox), snap(ccy, oy)
                    r = max(1, round(rx * sc)) / sc

                    def on_circle(p):
                        vx, vy = p[0] - ccx, p[1] - ccy
                        n = math.hypot(vx, vy) or 1.0
                        return ncx + r * vx / n, ncy + r * vy / n
                    (nsx, nsy), (ex, ey) = on_circle(start), on_circle(e)
                    out[-1] = f"M{nsx:.3f} {nsy:.3f}"
                    moved[(round(sx, 4), round(sy, 4))] = (nsx, nsy)
                    out.append(f"A{r:.4f} {r:.4f} {rot:g} {int(fa)} {int(fs)} {ex:.3f} {ey:.3f}")
                    moved[(round(e[0], 4), round(e[1], 4))] = (ex, ey)
                    continue
                new = math.hypot(ex - sx - dx, ey - sy - dy)
                k = new / old if old > 1e-6 else 1.0
                out.append(f"A{rx * k:.4f} {ry * k:.4f} {rot:g} {int(fa)} {int(fs)} {ex:.3f} {ey:.3f}")
            moved[(round(e[0], 4), round(e[1], 4))] = (ex, ey)
        return m.group(1) + "".join(out) + m.group(3)
    return _pointed_tips(_round_dots(re.sub(r'(<path\b[^>]*?\sd=")([^"]*)(")', one, svg), sc))


_LINE_TAG = re.compile(r'<path\b([^>]*?)\sd="([^"]*)"([^>]*)/>')


def _pointed_tips(svg):
    """Two slanted open lines of one stroke ending at the same point (an
    arrowhead's arms) joined into one line through it: the mitred corner
    comes to a single-pixel point, where the two square caps overlapped
    into a flat 2x2 block. No point moves, so the grid and the mirror
    symmetry stay as they were."""
    lines = []
    for m in _LINE_TAG.finditer(svg):
        try:
            segs = _parse(m.group(2))
        except (ValueError, IndexError):
            continue
        if len(segs) < 2 or any(k not in "ML" for k, *_ in segs) or sum(k == "M" for k, *_ in segs) != 1:
            continue
        pts = [segs[0][2]] + [e for _k, _s, e, _d in segs[1:]]
        lines.append((m, m.group(1) + "\0" + m.group(3), pts))

    def slant(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        return abs(dx) > 1e-3 and abs(dy) > 1e-3

    def key(p):
        return round(p[0], 2), round(p[1], 2)
    used, joins = set(), []
    for i, (_m, attrs, pts) in enumerate(lines):
        for j in range(i + 1, len(lines)):
            if i in used or j in used or lines[j][1] != attrs:
                continue
            other = lines[j][2]
            for a in (pts, pts[::-1]):
                for b in (other, other[::-1]):
                    # a ends where b starts, both slanted there, at least
                    # 60 degrees apart (a sharper corner mitres too long).
                    if key(a[-1]) != key(b[0]) or not (slant(a[-2], a[-1]) and slant(b[0], b[1])):
                        continue
                    u = (a[-2][0] - a[-1][0], a[-2][1] - a[-1][1])
                    v = (b[1][0] - b[0][0], b[1][1] - b[0][1])
                    cos = (u[0] * v[0] + u[1] * v[1]) / (math.hypot(*u) * math.hypot(*v))
                    if cos > 0.5 or i in used:
                        continue
                    used.update((i, j))
                    joins.append((i, j, a + b[1:]))
    if not joins:
        return svg
    out = svg
    for i, j, pts in joins:
        m = lines[i][0]
        d = "M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in pts)
        out = out.replace(m.group(0), f'<path{m.group(1)} d="{d}"{m.group(3)}/>', 1)
        out = out.replace(lines[j][0].group(0), "", 1)
    return out


_DOT =re.compile(r'<circle\b[^>]*\sdata-dot="1"[^>]*/>')


def _round_dots(svg, sc):
    """Dots (circles marked data-dot, 1 px outline) round at every size:
    one radius for all of them, on a half-pixel step, and each centre
    placed so the dot's outer edge lies on pixel boundaries both ways (a
    centre on a pixel boundary one way and a pixel centre the other drew
    an oval)."""
    dots = _DOT.findall(svg)
    if not dots:
        return svg
    radii = [float(_attr(d, "r")) * sc for d in dots]
    r = max(1.0, round(2 * sum(radii) / len(radii)) / 2)

    def place(v):
        edge = round(v * sc - r - 0.5)
        return (edge + r + 0.5) / sc

    for d in dots:
        cx, cy = float(_attr(d, "cx")), float(_attr(d, "cy"))
        new = re.sub(r'\scx="[^"]*"', f' cx="{place(cx):.3f}"', d)
        new = re.sub(r'\scy="[^"]*"', f' cy="{place(cy):.3f}"', new)
        new = re.sub(r'\sr="[^"]*"', f' r="{r / sc:.3f}"', new)
        svg = svg.replace(d, new, 1)
    return svg


# ---- Gaps --------------------------------------------------------------------
GAP_PX = 2.2


def _scale(svg, px):
    vb = re.search(r'viewBox="([-\d.]+) ([-\d.]+) ([\d.]+)', svg)
    return px / (float(vb.group(3)) if vb else px)


def gaps(svg, px):
    """Separate filled shapes that do not touch but come closer than
    GAP_PX get the later one cut back, so a clear pixel always shows
    between them. Touching / overlapping shapes are left as drawn."""
    sc = _scale(svg, px)
    defs = re.search(r"<defs>.*?</defs>", svg, re.S)
    body = svg.replace(defs.group(0), "") if defs else svg
    if re.search(r'transform="[^"]*(scale|matrix|rotate)', body):
        return svg
    leaves = []
    for m in re.finditer(r'<path\b[^>]*?\sd="([^"]*)"[^>]*/>', body):
        tag = m.group(0)
        fill = _attr(tag, "fill")
        if fill in (None, "none") or _attr(tag, "data-flat"):
            continue
        leaves.append(m.group(1))
    seen, uniq = set(), []
    for d in leaves:
        if d not in seen:
            seen.add(d)
            uniq.append(d)
    if len(uniq) < 2:
        return svg
    paths = [_qpath(d) for d in uniq]
    touch = QPainterPathStroker()
    touch.setWidth(0.2 / sc)
    near = QPainterPathStroker()
    near.setWidth(2 * GAP_PX / sc)
    near.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    new = {}
    for j in range(1, len(paths)):
        cur = paths[j]
        for i in range(j):
            a = paths[i]
            if a.intersects(cur) or touch.createStroke(a).united(a).intersects(cur):
                continue
            zone = near.createStroke(a).united(a)
            if zone.intersects(cur):
                cur = cur.subtracted(zone)
        if cur is not paths[j]:
            paths[j] = cur
            new[uniq[j]] = _d(cur.simplified())
    for old, d in new.items():
        svg = svg.replace(f'd="{old}"', f'd="{d}"')
    return svg


# ---- Tag letters -------------------------------------------------------------
LETTER_MARGIN_PX = 2.0
# Cap height at most this share of the tag height (was ~52 %).
TAG_CAP_SHARE = 0.62
CAP = 0.727


def big_letters(svg, px):
    """Letters on a flat type tag as tall as the tag allows (cap height =
    tag height less LETTER_MARGIN_PX each side), condensed so the word keeps
    its width: bigger letters, same tag."""
    m = re.search(r"<rect\b[^>]*data-flat=\"1\"[^>]*/>", svg)
    if not m:
        return svg
    tag = m.group(0)
    ty, th = _num(tag, "y"), _num(tag, "height")
    sc = _scale(svg, px)
    cap = th - 2 * LETTER_MARGIN_PX / sc
    base = ty + th / 2 + cap / 2

    def one(t):
        text = t.group(0)
        y = _num(text, "y")
        if not ty - 1 <= y <= ty + th + 1:
            return text
        fs = _num(text, "font-size", 10)
        k = min(min(cap, th * TAG_CAP_SHARE) / (CAP * fs), 1.15)
        # Larger only by whole pixels of cap height (studio_pro snaps the
        # cap height to whole pixels: a smaller step was rounded back
        # while the letters stayed condensed, thin and spaced).
        old_px = CAP * fs * sc
        new_px = math.floor(old_px * k + 0.25)
        if new_px <= round(old_px):
            return text
        k = new_px / old_px
        x = _num(text, "x")
        text = re.sub(r'\sfont-size="[^"]*"', f' font-size="{fs * k:.2f}"', text, count=1)
        cap_k = CAP * fs * k
        text = re.sub(r'\sy="[^"]*"', f' y="{ty + th / 2 + cap_k / 2:.2f}"', text, count=1)
        # Each letter no wider than before (a touch narrower): the gaps
        # between letters stay at least as wide as they were.
        sx = min(1.0, 0.95 / k)
        return text.replace("<text ", f'<text transform="translate({x:.3f} 0) scale({sx:.4f} 1) translate({-x:.3f} 0)" ', 1)
    return re.sub(r"<text\b[^>]*>[^<]*</text>", one, svg)


# ---- Drawing in progress -----------------------------------------------------
# The spec being drawn, per thread (masks are drawn in a worker thread):
# set by studio_icons around Colourful Pro drawings, so the steps above and
# the raster below apply to those only; with the theme's mode ("light" /
# "dark"), which the palette follows.
_STATE = threading.local()


@contextlib.contextmanager
def drawing(spec, mode="light"):
    old = getattr(_STATE, "spec", None), getattr(_STATE, "mode", "light")
    _STATE.spec, _STATE.mode = spec, mode
    try:
        yield
    finally:
        _STATE.spec, _STATE.mode = old


def active():
    return getattr(_STATE, "spec", None) is not None


def finish(svg, px):
    """The drawing SVG at `px` with every geometry step: one palette, sharp
    corners (round things keep their curves), clear gaps, larger tag
    letters, vertices on pixel centres. Line drawings stay lines."""
    spec = getattr(_STATE, "spec", None)
    if spec is None or not ON or spec.split("+")[0] in UNTOUCHED:
        return svg
    if 'data-exact="1"' in svg[:200]:
        # Drawn exactly on the pixel grid (studio_pixel): the palette only.
        return recolour(svg)
    try:
        svg = recolour(svg)
        svg = _sharpened(svg, spec)
        svg = gaps(svg, px)
        svg = big_letters(svg, px)
        return svg if spec.split("+")[0] in OFF_GRID else grid(svg, px)
    except (ValueError, IndexError, ZeroDivisionError, TypeError, KeyError, AttributeError):
        return svg


def badge_svg(svg):
    """An accent-mask badge drawing (dot, arrow) sharpened like its icon."""
    spec = getattr(_STATE, "spec", None)
    if not ON:
        return svg
    return _sharpened(svg, spec)


# ---- Raster ------------------------------------------------------------------
# Hinted the way hand-made small icons are: drawn SUB times larger, then
# each pixel is decided from its SUB x SUB samples. Where the pixel holds
# a horizontal or vertical edge (or a square corner), it takes the colour
# at its centre: the edge is exactly on the pixel boundary, no half-tone.
# Where a slanted or curved edge crosses it, it keeps the blend of its
# samples: one in-between pixel, so diagonals and curves do not step
# like a staircase. Blends of less than MIN_BLEND are dropped.
SUB = 5
TOL = 0.06
MIN_BLEND = 0.2
STRAIGHT_INK = 0.45


def hinted(big, size):
    """`big` (float RGBA, straight alpha, size*SUB square) down to `size`."""
    pre = big.copy()
    pre[..., :3] *= pre[..., 3:4]
    blocks = pre.reshape(size, SUB, size, SUB, 4).transpose(0, 2, 1, 3, 4)
    centre = blocks[:, :, SUB // 2, SUB // 2]
    other = np.abs(blocks - centre[:, :, None, None]).max(-1) > TOL
    count = other.sum((2, 3))
    rows, cols = other.any(3), other.any(2)
    box = rows.sum(2) * cols.sum(2)
    border = rows[..., 0] | rows[..., -1] | cols[..., 0] | cols[..., -1]
    # The other colour fills an axis-aligned box from the pixel's edge:
    # a straight edge or a square corner.
    straight = (count == box) & border
    hard = straight | (count < MIN_BLEND * SUB * SUB)
    # A straight edge between drawing and background: the pixel is ink
    # from STRAIGHT_INK coverage on, else clear. The centre sample alone
    # failed for a 1 px line centred on a pixel boundary (2 px line
    # screens): the centre fell on the line's edge, both rows came out
    # half drawn and the edge firming erased them (align icons blank).
    flat = blocks.reshape(size, size, SUB * SUB, 4)
    alpha = flat[..., 3]
    mean = blocks.mean((2, 3))
    edge = straight & (alpha.max(-1) - alpha.min(-1) > 0.5)
    pick = np.where(mean[..., 3] >= STRAIGHT_INK, alpha.argmax(-1), alpha.argmin(-1))
    chosen = np.take_along_axis(flat, pick[..., None, None], axis=2)[:, :, 0]
    centre = np.where(edge[..., None], chosen, centre)
    out = np.where(hard[..., None], centre, mean)
    alpha = out[..., 3:4]
    out[..., :3] = np.where(alpha > 1e-6, out[..., :3] / np.maximum(alpha, 1e-6), 0)
    return np.ascontiguousarray(out.clip(0, 1))


def square_corners(out):
    """A corner pixel left partly drawn between two solid sides made solid
    (90 degree corners read square)."""
    a = out[..., 3]
    h, w = a.shape
    pad = np.pad(a, 1)
    rgb = np.pad(out[..., :3], ((1, 1), (1, 1), (0, 0)), mode="edge")
    fixed = out.copy()
    for dy in (-1, 1):
        for dx in (-1, 1):
            inx = pad[1:h + 1, 1 + dx:w + 1 + dx]
            iny = pad[1 + dy:h + 1 + dy, 1:w + 1]
            outx = pad[1:h + 1, 1 - dx:w + 1 - dx]
            outy = pad[1 - dy:h + 1 - dy, 1:w + 1]
            diag = pad[1 + dy:h + 1 + dy, 1 + dx:w + 1 + dx]
            # Both sides go on straight past the corner: clear beyond each
            # (on a curve's 45 degree step the next step is drawn there,
            # and squaring it put a dark pixel out on circles' diagonals).
            besidex = pad[1 - dy:h + 1 - dy, 1 + dx:w + 1 + dx]
            besidey = pad[1 + dy:h + 1 + dy, 1 - dx:w + 1 - dx]
            # And both sides solid a pixel further on too: an arrowhead's
            # apex (its arms slanting away) is no corner, squared it grew
            # into a flat 2x2 block.
            pad2 = np.pad(a, 2)
            farx = pad2[2:h + 2, 2 + 2 * dx:w + 2 + 2 * dx]
            fary = pad2[2 + 2 * dy:h + 2 + 2 * dy, 2:w + 2]
            hit = ((a > 0.05) & (a < 0.97) & (inx > 0.97) & (iny > 0.97) & (diag > 0.97) & (outx < 0.05)
                   & (outy < 0.05) & (besidex < 0.05) & (besidey < 0.05) & (farx > 0.97) & (fary > 0.97))
            if hit.any():
                c = (rgb[1:h + 1, 1 + dx:w + 1 + dx] + rgb[1 + dy:h + 1 + dy, 1:w + 1]) / 2
                fixed[..., :3][hit] = c[hit]
                fixed[..., 3][hit] = 1.0
    return fixed


# Near-black neutral ink drawn in one slate ink; edge pixels firmed (the
# faintest dropped, the strongest made solid), blends kept.
INK = (0x3a / 255, 0x46 / 255, 0x55 / 255)
ALPHA_FIRM = (0.12, 0.76)


def pixel_finish(a):
    rgb, al = a[..., :3], a[..., 3]
    mx, mn = rgb.max(-1), rgb.min(-1)
    light = (mx + mn) / 2
    sat = (mx - mn) / np.maximum(1e-6, 1 - np.abs(2 * light - 1))
    ink = (al > 0) & (light < 0.3) & (sat < 0.25)
    a = a.copy()
    a[..., :3][ink] = np.array(INK, np.float32)
    low, span = ALPHA_FIRM
    a[..., 3] = np.where((al > 0) & (al < 1), np.clip((al - low) / span, 0, 1), al)
    return a
