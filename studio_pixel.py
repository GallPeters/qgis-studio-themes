"""Colourful Pro drawings placed exactly on the pixel grid (v1.9).

Each drawing is an SVG body on studio_icons' 24 unit grid. body_at()
draws it straight in device pixels at the icon's size: every coordinate
is moved by its distance from the centre, so a symmetric drawing stays
exactly symmetric at 16, 20, 24 or 32 px. Outlined edges (odd line widths)
land on pixel centres, fills and even lines on pixel edges. The plugin
draws these without its fill-the-square resize and without studio_sharp's
geometry steps (they would move the points again), see studio_icons
PIXEL_EXACT.

Elements marked data-free="1" (arcs and slanted shapes whose points are
not meant to sit on pixels: rings of arrows, the cloud) are scaled only.

Arrows are solid shapes in one language: green forward / up / redo /
out, orange back / down / undo, blue neutral, slate for tree expanders.
"""
import math
import re

# Marks the root of an exact drawing: studio_sharp.finish leaves its
# geometry alone (only the palette is applied).
EXACT_MARK = 'data-exact="1"'

_TAG = re.compile(r"<(path|rect|circle|ellipse|text)\b([^>]*?)(/?)>")
_ATTR = re.compile(r'([\w-]+)="([^"]*)"')
_PATH_TOKEN = re.compile(r"[MLHVZAQC]|-?\d*\.?\d+(?:e-?\d+)?")


def _fmt(value):
    return f"{value:.3f}".rstrip("0").rstrip(".")


def _snapper(size):
    """scale, snap(value, half): a 24 unit value moved to the pixel grid at
    `size` px, the same distance either side of the centre."""
    scale, centre = size / 24, size / 2

    def snap(value, half):
        offset = value * scale - centre
        if half:
            if abs(offset) < 0.25:  # on the axis (an arrow's tip)
                return centre
            return centre + math.copysign(math.floor(abs(offset)) + 0.5, offset)
        return centre + math.copysign(math.floor(abs(offset) + 0.5), offset)
    return scale, snap


def body_at(body, size):
    """`body` (24 unit grid) in device pixels at `size` px."""
    scale, snap = _snapper(size)

    def element(match):
        tag, attrs, close = match.group(1), dict(_ATTR.findall(match.group(2))), match.group(3)
        free = attrs.pop("data-free", None) is not None
        stroke = attrs.get("stroke", "#000000")
        width = max(1, round(float(attrs.get("stroke-width", 24 / size)) * scale))
        if "stroke-width" in attrs:
            attrs["stroke-width"] = str(width)
        half = stroke != "none" and width % 2 == 1

        def place(value):
            return value * scale if free else snap(value, half)
        if "stroke-dasharray" in attrs:
            attrs["stroke-dasharray"] = " ".join(_fmt(max(1, round(float(v) * scale)))
                                                 for v in attrs["stroke-dasharray"].split())
        if tag == "path":
            attrs["d"] = _path_at(attrs["d"], place, scale)
        elif tag == "rect":
            x, y = float(attrs["x"]), float(attrs["y"])
            left, top = place(x), place(y)
            right, bottom = place(x + float(attrs["width"])), place(y + float(attrs["height"]))
            attrs.update(x=_fmt(left), y=_fmt(top), width=_fmt(max(1, right - left)),
                         height=_fmt(max(1, bottom - top)))
        elif tag in ("circle", "ellipse"):
            cx, cy = float(attrs["cx"]), float(attrs["cy"])
            rx, ry = (float(attrs["r"]),) * 2 if tag == "circle" else (float(attrs["rx"]), float(attrs["ry"]))
            x, y = place(cx), place(cy)
            if free:
                rx, ry = rx * scale, ry * scale
            else:  # both edges on the grid, the same radius either side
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


def _path_at(d, place, scale):
    """A path (absolute M L H V Q C A Z only) with its points placed."""
    out, tokens, i, command = [], _PATH_TOKEN.findall(d), 0, None
    while i < len(tokens):
        token = tokens[i]
        if token.isalpha():
            command = token
            out.append(token)
            i += 1
        elif command in "MLQC":
            out.append(f"{_fmt(place(float(token)))} {_fmt(place(float(tokens[i + 1])))}")
            i += 2
        elif command in "HV":
            out.append(_fmt(place(float(token))))
            i += 1
        elif command == "A":
            rx, ry, rotation, large, sweep, x, y = tokens[i:i + 7]
            out.append(f"{_fmt(float(rx) * scale)} {_fmt(float(ry) * scale)} {rotation} {large} {sweep} "
                       f"{_fmt(place(float(x)))} {_fmt(place(float(y)))}")
            i += 7
        else:
            raise ValueError(f"path command {command}")
    return "".join(part if part.isalpha() else f" {part} " for part in out).replace("  ", " ").strip()


def svg_at(body, size):
    """The drawing as an SVG of `size` px, its lines one device pixel."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" {EXACT_MARK} width="{size}" height="{size}" '
            f'viewBox="0 0 {size} {size}" stroke-width="1" stroke-linejoin="miter" stroke-miterlimit="2.5">'
            f'{body_at(body, size)}</svg>')


# ---- Shapes ------------------------------------------------------------------
K = 'stroke="#000000"'
GREEN, ORANGE, BLUE, SLATE = "#5fae5a", "#ec7a2e", "#4f86c6", "#5d6874"


def poly(points, fill):
    return f'<path d="M{"L".join(f"{x:g} {y:g}" for x, y in points)}Z" fill="{fill}" {K}/>'


def _free(svg):
    return svg.replace("<path ", '<path data-free="1" ', 1)


def rot(points, degrees, centre=(12, 12)):
    a = math.radians(degrees)
    ca, sa = round(math.cos(a), 9), round(math.sin(a), 9)
    cx, cy = centre
    return [(round(cx + (x - cx) * ca - (y - cy) * sa, 3), round(cy + (x - cx) * sa + (y - cy) * ca, 3))
            for x, y in points]


def right(x0, x1, cy, shaft, head, head_length):
    """A right-pointing block arrow: shaft and head half heights."""
    h = x1 - head_length
    return [(x0, cy - shaft), (h, cy - shaft), (h, cy - head), (x1, cy), (h, cy + head), (h, cy + shaft),
            (x0, cy + shaft)]


BIG = right(1.5, 22.5, 12, 3.5, 9.5, 10)


def arrow(degrees, fill, points=BIG):
    """degrees: 0 right, 90 down, 180 left, 270 up."""
    return poly(rot(points, degrees), fill)


def _bar(degrees, at):
    return poly(rot([(at, 2.5), (at + 3, 2.5), (at + 3, 21.5), (at, 21.5)], degrees), SLATE)


def _bar_to(degrees, fill):
    return _bar(degrees, 19.5) + arrow(degrees, fill, right(1.5, 18, 12, 3.5, 8.5, 8.5))


def _bar_from(degrees, fill):
    return _bar(degrees, 1.5) + arrow(degrees, fill, right(6, 22.5, 12, 3.5, 8.5, 8.5))


def _path(d, fill):
    return f'<path d="{d}" fill="{fill}" {K}/>'


def sector(a0, a1, fill, outer=8.5, inner=4.5, cx=12, cy=12, tip=36, ext=2):
    """A ring arrow from angle a0 to a1 (degrees, clockwise), its head at a1."""
    def at(radius, degrees):
        return cx + radius * math.cos(math.radians(degrees)), cy + radius * math.sin(math.radians(degrees))
    large = 1 if (a1 - a0) % 360 > 180 else 0
    (sx, sy), (ox, oy) = at(outer, a0), at(outer, a1)
    (hx, hy), (tx, ty), (jx, jy) = at(outer + ext, a1), at((outer + inner) / 2, a1 + tip), at(inner - ext, a1)
    (ex, ey), (ix, iy) = at(inner, a1), at(inner, a0)
    d = (f"M{sx:.3f} {sy:.3f}A{outer} {outer} 0 {large} 1 {ox:.3f} {oy:.3f}L{hx:.3f} {hy:.3f}"
         f"L{tx:.3f} {ty:.3f}L{jx:.3f} {jy:.3f}L{ex:.3f} {ey:.3f}A{inner} {inner} 0 {large} 0 {ix:.3f} {iy:.3f}Z")
    return f'<path data-free="1" d="{d}" fill="{fill}" {K}/>'


def _vertical(cx, tail, tip, shaft, head, head_length, fill):
    d = 1 if tip > tail else -1
    b = tip - d * head_length
    return poly([(cx - shaft, tail), (cx - shaft, b), (cx - head, b), (cx, tip), (cx + head, b), (cx + shaft, b),
                 (cx + shaft, tail)], fill)


def _small(x0, x1, cy):
    return right(x0, x1, cy, 2.5, 6.5, 6) if cy == int(cy) else right(x0, x1, cy, 3, 6, 6)


def _cloud():
    """A symmetric cloud: two equal side bumps and a larger middle one."""
    left, top, rightc = (6.5, 12, 5), (12, 8.5, 7), (17.5, 12, 5)

    def meet(a, b):  # the upper crossing of two circles
        (x0, y0, r0), (x1, y1, r1) = a, b
        dx, dy = x1 - x0, y1 - y0
        dist = math.hypot(dx, dy)
        k = (r0 * r0 - r1 * r1 + dist * dist) / (2 * dist)
        h = math.sqrt(r0 * r0 - k * k)
        px, py = x0 + k * dx / dist, y0 + k * dy / dist
        return min(((px + h * dy / dist, py - h * dx / dist), (px - h * dy / dist, py + h * dx / dist)),
                   key=lambda q: q[1])
    a, b = meet(left, top), meet(top, rightc)
    return (f'<path data-free="1" d="M6.5 17A5 5 0 0 1 {a[0]:.3f} {a[1]:.3f}A7 7 0 0 1 {b[0]:.3f} {b[1]:.3f}'
            f'A5 5 0 0 1 17.5 17Z" fill="#a3c4eb" {K}/>')


MOVE = [(12, 1.5), (16.5, 6), (13.5, 6), (13.5, 10.5), (18, 10.5), (18, 7.5), (22.5, 12), (18, 16.5), (18, 13.5),
        (13.5, 13.5), (13.5, 18), (16.5, 18), (12, 22.5), (7.5, 18), (10.5, 18), (10.5, 13.5), (6, 13.5), (6, 16.5),
        (1.5, 12), (6, 7.5), (6, 10.5), (10.5, 10.5), (10.5, 6), (7.5, 6)]
_MOVE_H = [(1.5, 12), (7.5, 5.5), (7.5, 9.5), (16.5, 9.5), (16.5, 5.5), (22.5, 12), (16.5, 18.5), (16.5, 14.5),
           (7.5, 14.5), (7.5, 18.5)]
_MERGE = [(1.5, 2.5), (6, 2.5), (11.5, 9.5), (14.5, 9.5), (14.5, 4.5), (22.5, 12), (14.5, 19.5), (14.5, 14.5),
          (11.5, 14.5), (6, 21.5), (1.5, 21.5), (8.5, 12)]
_SPLIT = [(1.5, 10.5), (8.5, 10.5), (8.5, 4.5), (16.5, 4.5), (16.5, 1.5), (22.5, 6), (16.5, 10.5), (16.5, 7.5),
          (11.5, 7.5), (11.5, 16.5), (16.5, 16.5), (16.5, 13.5), (22.5, 18), (16.5, 22.5), (16.5, 19.5), (8.5, 19.5),
          (8.5, 13.5), (1.5, 13.5)]
_CORNER = [(1.5, 1.5), (10.5, 1.5), (7.5, 4.5), (11, 8), (8, 11), (4.5, 7.5), (1.5, 10.5)]
_UP_RIGHT = [(22.5, 1.5), (22.5, 13.5), (18.5, 9.5), (5.5, 22.5), (1.5, 18.5), (14.5, 5.5), (10.5, 1.5)]
_CHEVRON = [(5.5, 2.5), (10.5, 2.5), (18.5, 12), (10.5, 21.5), (5.5, 21.5), (13.5, 12)]
_CHEVRONS = ([(2, 3.5), (6.5, 3.5), (13, 12), (6.5, 20.5), (2, 20.5), (8.5, 12)],
             [(11, 3.5), (15.5, 3.5), (22, 12), (15.5, 20.5), (11, 20.5), (17.5, 12)])
_TRIANGLE = [(7.5, 3.5), (16.5, 12), (7.5, 20.5)]
_UNDO = "M1.5 8L10 1V5.5H14A7.5 7.5 0 0 1 14 20.5H7.5V17H14A4 4 0 0 0 14 9H10V15Z"
_REDO = "M22.5 8L14 1V5.5H10A7.5 7.5 0 0 0 10 20.5H16.5V17H10A4 4 0 0 1 10 9H14V15Z"
_PAGE = ('<path d="M2.5 1.5H11.5L15.5 5.5V22.5H2.5Z" fill="#ffffff" stroke="#000000"/>'
         '<path d="M11.5 1.5V5.5H15.5" fill="none" stroke="#000000"/>'
         '<path d="M5 9.5H10M5 13H9M5 16.5H10" fill="none" stroke="#9aa5b1"/>')
_DRUM = ('<path d="M1.5 5V19A6.5 3 0 0 0 14.5 19V5Z" fill="#a3c4eb" stroke="#000000"/>'
         '<ellipse cx="8" cy="5" rx="6.5" ry="3" fill="#dbe8f7" stroke="#000000"/>')
_DOOR = ('<path d="M1.5 1.5H13.5V22.5H1.5Z" fill="#c9a27a" stroke="#000000"/>'
         '<path d="M3.5 3.5H11.5V20.5H3.5Z" fill="#e2c4a2" stroke="#000000"/>')
_BARS = "".join(f'<rect x="1.5" y="{y}" width="{w}" height="3" fill="{SLATE}" {K}/>'
                for y, w in ((3.5, 4), (10.5, 7), (17.5, 10)))


def arrows():
    """Every arrow glyph, by name (replacing the thin Tabler line arrows)."""
    def mirrored(points):
        return "".join(poly([(fx(x), fy(y)) for x, y in points], BLUE)
                       for fx in (lambda v: v, lambda v: 24 - v) for fy in (lambda v: v, lambda v: 24 - v))
    import_arrow = rot(_small(9.5, 22.5, 15.5), 180, (16, 15.5))
    return {
        "arrow-right": arrow(0, GREEN), "arrow-left": arrow(180, ORANGE),
        "arrow-up": arrow(270, GREEN), "arrow-down": arrow(90, ORANGE),
        "arrow-bar-up": _bar_from(270, GREEN), "arrow-bar-down": _bar_from(90, ORANGE),
        "arrow-bar-to-up": _bar_to(270, GREEN), "arrow-bar-to-down": _bar_to(90, ORANGE),
        "arrow-bar-to-left": _bar_to(180, ORANGE), "arrow-bar-to-right": _bar_to(0, GREEN),
        "arrow-back-up": _path(_UNDO, ORANGE), "arrow-forward-up": _path(_REDO, GREEN),
        "undo-all": _path("M6 8L13 2V5.5H14.5A7.5 7.5 0 0 1 14.5 20.5H9V17H14.5A4 4 0 0 0 14.5 9H13V14Z", ORANGE)
        + poly([(1, 8), (7.5, 2.5), (7.5, 13.5)], ORANGE),
        "refresh": sector(200, 318, BLUE) + sector(20, 138, BLUE),
        "repeat": sector(200, 318, GREEN) + sector(20, 138, GREEN),
        "rotate": sector(130, 400, BLUE),
        "rotate-dot": sector(130, 400, BLUE) + f'<circle cx="12" cy="12" r="2.2" fill="#e3922f" {K}/>',
        "arrows-move": poly(MOVE, BLUE), "arrows-move-horizontal": poly(_MOVE_H, BLUE),
        "arrows-exchange": poly(right(1.5, 22.5, 6.5, 2, 5, 6), GREEN)
        + poly(rot(right(1.5, 22.5, 6.5, 2, 5, 6), 180), ORANGE),
        "arrows-join": poly(_MERGE, GREEN), "arrow-merge": poly(_MERGE, GREEN), "arrows-split": poly(_SPLIT, BLUE),
        "arrows-maximize": mirrored(_CORNER), "arrows-up-right": poly(_UP_RIGHT, BLUE),
        "arrow-narrow-right": poly(right(1.5, 22.5, 12, 1.5, 6.5, 8), BLUE),
        "chevron-right": poly(_TRIANGLE, SLATE), "chevron-down": poly(rot(_TRIANGLE, 90), SLATE),
        "chevron-left": poly(rot(_CHEVRON, 180), ORANGE), "chevron-next": poly(_CHEVRON, GREEN),
        "chevrons-left": "".join(poly(rot(p, 180), ORANGE) for p in _CHEVRONS),
        "chevrons-right": "".join(poly(p, GREEN) for p in _CHEVRONS),
        "chevrons-down": "".join(poly(rot(p, 90), BLUE) for p in _CHEVRONS),
        "file-export": _PAGE + poly(_small(9.5, 22.5, 15.5), GREEN),
        "file-import": _PAGE + poly(import_arrow, BLUE),
        "database-export": _DRUM + poly(_small(9.5, 22.5, 15.5), GREEN),
        "database-import": _DRUM + poly(import_arrow, BLUE),
        "cloud-download": _cloud() + _vertical(12, 10.5, 22.5, 1.5, 4.5, 5, BLUE),
        "cloud-upload": _cloud() + _vertical(12, 22.5, 10.5, 1.5, 4.5, 5, GREEN),
        "logout": _DOOR + poly(_small(7.5, 22.5, 12), ORANGE),
        "sort-ascending": _BARS + _vertical(17.5, 22.5, 1.5, 2, 5, 7, GREEN),
        "sort-descending": _BARS + _vertical(17.5, 1.5, 22.5, 2, 5, 7, ORANGE),
    }


def drawings(h):
    """Every exact drawing by glyph name. `h` holds studio_icons' helpers
    and colours (vertex, dot, label_tag, abc, font, glass, blue, green,
    pale_green, yellow, slate, red)."""
    blue, green, yellow, slate, red = h["blue"], h["green"], h["yellow"], h["slate"], h["red"]

    def magnifier(inner):
        return (f'<circle cx="9.5" cy="9.5" r="8" fill="{h["glass"]}" {K}/>' + inner
                + f'<path d="M16 13.5L13.5 16L20 22.5L22.5 20Z" fill="{slate}" {K}/>')

    def table(x0, x1, y0, y1, rows, row=None, row_fill="#b9d3f0"):
        svg = (f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="#ffffff" {K}/>'
               f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="4" fill="#6193c9" {K}/>')
        if row is not None:
            svg += f'<rect x="{x0}" y="{row[0]}" width="{x1 - x0}" height="{row[1] - row[0]}" fill="{row_fill}" {K}/>'
        return svg + "".join(f'<path d="M{x0} {y}H{x1}" fill="none" stroke="{slate}"/>' for y in rows)

    def frame(edge, inside, fill):  # a square band
        return (f'<path d="M{edge} {edge}H{24 - edge}V{24 - edge}H{edge}Z'
                f'M{inside} {inside}V{24 - inside}H{24 - inside}V{inside}Z" fill="{fill}" fill-rule="evenodd" {K}/>')

    def solid(d):
        return f'<path d="{d}" fill="{blue}" {K}/>'
    tag = h["label_tag"]("#eccc78")
    hole = "M8.5 8.5V15.5H15.5V8.5Z"
    ring = f'<path d="M1.5 1.5H22.5V22.5H1.5Z{hole}" fill="{green}" fill-rule="evenodd" {K}/>'
    turn = "M9 10.5H11V7.5L14.5 12L11 16.5V13.5H9Z"
    checker = "".join(f'<rect x="{2 + 5 * i}" y="{2 + 5 * j}" width="5" height="5" '
                      f'fill="{"#c9ced4" if (i + j) % 2 else "#ffffff"}" stroke="none"/>'
                      for i in range(4) for j in range(4))
    found = {
        # Polygons with holes: a square, its square hole in the middle.
        "ring-polygon": ring,
        "ring-filled": ring + f'<path d="{hole}" fill="{h["pale_green"]}" {K}/>',
        "ring-exterior": ring + frame(1.5, 4.5, blue),
        "ring-interior": ring + frame(5.5, 8.5, blue),
        "ring-all": ring + frame(1.5, 4.5, blue) + frame(6.5, 8.5, blue),
        "inverted-polygon": f'<path d="M1.5 1.5H22.5V22.5H1.5ZM6.5 6.5V17.5H17.5V6.5Z" fill="#8aa9c9" '
                            f'fill-rule="evenodd" {K}/>',
        # A label cutting a gap in the road under it.
        "label-mask": (f'<path d="M-.8 21.2L5.2 15.2L8.8 18.8L2.8 24.8Z" fill="{blue}" {K}/>'
                       f'<path d="M15.2 5.2L21.2 -.8L24.8 2.8L18.8 8.8Z" fill="{blue}" {K}/>'
                       f'<path d="M7.2 16.8L5.5 18.5M16.8 7.2L18.5 5.5" fill="none" stroke="{slate}" '
                       'stroke-dasharray="1.2 1"/>' + h["abc"](12, 15, 8.6, "#26292d", gap=0.0)),
        # Opacity: the checkerboard, half covered by a see-through colour.
        "transparency": checker + f'<rect x="1.5" y="1.5" width="21" height="21" fill="none" {K}/>'
        + f'<path d="M1.5 22.5L22.5 1.5V22.5Z" fill="{blue}" fill-opacity=".6" {K}/>',
        # Joins: two tables, the matching rows joined.
        "table-join": table(1.5, 10.5, 3.5, 20.5, (11.5, 15.5), (11.5, 15.5))
        + table(13.5, 22.5, 3.5, 20.5, (11.5, 15.5), (11.5, 15.5))
        + f'<rect x="10.5" y="12.5" width="3" height="2" fill="{blue}" {K}/>',
        # Relations: one parent row, many child rows.
        "table-relations": table(1.5, 11.5, 1.5, 10.5, (), (5.5, 10.5))
        + table(13.5, 22.5, 9.5, 22.5, (16.5, 19.5), (13.5, 16.5))
        + f'<path d="M7 10.5V21H13.5M7 15H13.5M7 18H13.5" fill="none" stroke="{blue}" stroke-width="2"/>',
        # Gamma: the curve over the straight line.
        "gamma": (f'<rect x="1.5" y="1.5" width="21" height="21" fill="#ffffff" {K}/>'
                  f'<path d="M1.5 22.5C3 9 9 3 22.5 1.5V22.5Z" fill="#a3c4eb" {K}/>'
                  f'<path d="M4.5 19.5L19.5 4.5" fill="none" stroke="{slate}" stroke-dasharray="1.6 1.2"/>'),
        # Hillshade: a lit and a shaded mountain side, the sun.
        "hillshade": (f'<circle cx="4.5" cy="4.5" r="3" fill="{yellow}" {K}/>'
                      f'<path d="M1.5 21.5L12 4.5L10 21.5Z" fill="#ece5d3" {K}/>'
                      f'<path d="M12 4.5L22.5 21.5H10Z" fill="#8a7d66" {K}/>'),
        # Zooms: a magnifier over what it zooms to.
        "zoom-selected": magnifier(f'<path d="M5.5 7.5L10.5 4.5L14 8.5L12 14L6 13Z" fill="{yellow}" {K}/>'),
        "zoom-layer": magnifier(f'<path d="M3.5 11L9.5 8L15.5 11L9.5 14Z" fill="#7fb0e0" {K}/>'
                                f'<path d="M3.5 8L9.5 5L15.5 8L9.5 11Z" fill="#cfe2f5" {K}/>'),
        "zoom-last": magnifier(solid("M4 9.5L8.5 5V8H14.5V11H8.5V14Z")),
        "zoom-next": magnifier(solid("M15 9.5L10.5 5V8H4.5V11H10.5V14Z")),
        "zoom-native": magnifier(f'<text x="9.5" y="12.6" text-anchor="middle" font-size="8.5" {h["font"]} '
                                 f'fill="{blue}" stroke="none">1:1</text>'),
        # Pan to selection: the selection brought to the centre.
        "pan-selected": f'<rect x="7.5" y="7.5" width="9" height="9" fill="{yellow}" {K}/>'
        + "".join(f'<path d="{d}" fill="{slate}" {K}/>' for d in (
            "M8.5 1.5H15.5L12 5.5Z", "M8.5 22.5H15.5L12 18.5Z", "M1.5 8.5V15.5L5.5 12Z", "M22.5 8.5V15.5L18.5 12Z")),
        # Label tools: the label tag and what the tool does to it.
        "label-move": tag + poly([(17.5 + (x - 12) * .5, 17.5 + (y - 12) * .5) for x, y in MOVE], blue),
        "label-rotate": tag + sector(130, 400, blue, outer=5.5, inner=3, cx=17, cy=17, tip=40, ext=1.5),
        "label-props": tag + f'<path d="M8.5 17.5H22.5M8.5 21H22.5" fill="none" stroke="{slate}"/>'
        + f'<rect x="16.5" y="15.5" width="3" height="4" fill="#ffffff" {K}/>'
        + f'<rect x="10.5" y="19" width="3" height="3.5" fill="#ffffff" {K}/>',
        "label-placement": tag + h["dot"](4.5, 19.5, 2.6, red)
        + f'<path d="M8.5 21.5H22.5M12.5 17.5H19.5" fill="none" stroke="{slate}" stroke-dasharray="1.6 1.2"/>',
        # Move selection to top: a table, the selected row on top.
        "selection-top": table(1.5, 15.5, 2.5, 21.5, (14.5, 18.5), (6.5, 10.5), yellow)
        + solid("M19.5 1.5L22.5 7.5H20.5V21.5H18.5V7.5H16.5Z"),
        # Decorations: a map with a north arrow and a scale bar.
        "decorations": (f'<rect x="1.5" y="2.5" width="21" height="19" fill="#e6eef6" {K}/>'
                         f'<path d="M17.5 4.5L20.5 12L17.5 10L14.5 12Z" fill="#3a3d42" {K}/>'
                         f'<rect x="4.5" y="16.5" width="4" height="3" fill="#26292d" {K}/>'
                         f'<rect x="8.5" y="16.5" width="4" height="3" fill="#ffffff" {K}/>'
                         f'<rect x="12.5" y="16.5" width="4" height="3" fill="#26292d" {K}/>'),
        # Reselect: the selection, again.
        "reselect": f'<path d="M2 4L9 1.5L13.5 6L11 12.5L3.5 11.5Z" fill="{yellow}" {K}/>'
        + sector(130, 400, blue, outer=6, inner=3, cx=16.5, cy=16.5, tip=40, ext=1.5),
        # Start georeferencing: control points on a grid, run.
        "georef-run": (f'<rect x="1.5" y="3.5" width="17" height="15" fill="#e6eef6" {K}/>'
                       '<path d="M1.5 8.5H18.5M1.5 13.5H18.5M7.5 3.5V18.5M12.5 3.5V18.5" fill="none" stroke="#9aa5b1"/>'
                       + h["dot"](7.5, 8.5, 2.2, red) + h["dot"](12.5, 13.5, 2.2, red)
                       + f'<path d="M14.5 13.5V23.5L23 18.5Z" fill="#3c9149" {K}/>'),
        # Conversions: from, an arrow, to.
        "line-to-polygon": (f'<rect x="3.5" y="5.5" width="2" height="13" fill="{blue}" stroke="none"/>'
                            + h["vertex"](4.5, 5.5, 3) + h["vertex"](4.5, 18.5, 3)
                            + f'<path d="{turn}" fill="{slate}" {K}/>'
                            + f'<path d="M16.5 5.5H22.5V18.5H16.5Z" fill="{green}" {K}/>'),
        "polygon-to-line": (f'<path d="M1.5 5.5H7.5V18.5H1.5Z" fill="{green}" {K}/>'
                            + f'<path d="{turn}" fill="{slate}" {K}/>'
                            + f'<path d="M17 6H22V18H17Z" fill="none" stroke="{blue}" stroke-width="2"/>'),
    }
    found.update(arrows())
    return found
