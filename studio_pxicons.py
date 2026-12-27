"""Colourful Pro icons redrawn in device pixels (v1.9, 8.12.2026), every mark
decided pixel by pixel at each size (helpers: studio_pxkit). Bodies get a 1 px edge in their own darker shade; lines, arrows,
rings and dots are flat colour (data-line), every line 1 px."""
import math

try:
    from . import studio_icons as si
    from .studio_pxkit import G, peel, edge_of, rect_set, disc_set, ring_set, poly_set, capsule_set, dilate, head_set, odd_axis, aa_split, glyph_path, cap_ratio, path_d
    from .studio_pxkit import sp as _pxkit_sp
except ImportError:  # imported on its own (tools/)
    import studio_icons as si  # pylint: disable=import-error
    from studio_pxkit import (G, peel, edge_of, rect_set, disc_set, ring_set, poly_set, capsule_set,  # pylint: disable=import-error
                              dilate, head_set, odd_axis, aa_split, glyph_path, cap_ratio, path_d)
    from studio_pxkit import sp as _pxkit_sp  # pylint: disable=import-error

INK, SLATE, MID, LINE = "#2b3036", "#5d6874", "#8b96a3", "#6b7682"
LETTER_INK = "#2b3037"
BLUE, BLUE_L, PALE_BLUE, BOX = "#4f86c6", "#2f6fb5", "#a3c4eb", "#b9d3f0"
GREEN, ORANGE, RED, AMBER, YELLOW = "#5fae5a", "#ec7a2e", "#d9534a", "#e3922f", "#f2cf63"
SAGE, PALE_GREEN, WHITE, GREY = "#a7c19a", "#d6e3cd", "#ffffff", "#9aa5b1"
SEL = "#f2cf63"
ICONS = {}
HALO = "#fefefe"   # cut out of the finished icon as a gap (studio_pro.finish_icon)
DARK_SWAP = {}     # colour -> its replacement on dark themes (svg()); exact strings, used nowhere else


def icon(*names):
    def reg(fn):
        for n in names:
            ICONS[n] = fn
        return fn
    return reg


def halo(g, pix):
    """A 1 px white ring round a mark laid over other shapes."""
    return g.pixels(dilate(pix) - pix, HALO)


# ============================================================================ Text
@icon("align-left")
def _(g):
    g.vl(2, 1, 23, BLUE)
    g.hl(6, 6, 23, LINE).hl(12, 6, 16, LINE).hl(18, 6, 23, LINE)


@icon("align-right")
def _(g):
    g.vl(22, 1, 23, BLUE)
    g.hl(6, 1, 18, LINE).hl(12, 8, 18, LINE).hl(18, 1, 18, LINE)


@icon("align-center")
def _(g):
    g.hl(6, 1, 23, LINE).hl(12, 6, 18, BLUE).hl(18, 1, 23, LINE)


@icon("align-justified")
def _(g):
    g.vl(2, 1, 23, BLUE).vl(22, 1, 23, BLUE)
    g.hl(6, 6, 18, LINE).hl(12, 6, 18, LINE).hl(18, 6, 18, LINE)


def _bullets(g, marker):
    for y in (5, 12, 19):
        marker(y)
        g.hl(y, 9, 23, LINE)


@icon("list")
def _(g):
    _bullets(g, lambda y: g.sq(3.5, y, g.by({16: 4, 20: 4, 24: 4, 28: 6, 32: 6}), BLUE))


@icon("list-check")
def _(g):
    def check(y):
        n = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
        x0 = g.p(1)
        yb = g.span(y, 1)[1] + n // 2
        pix = {(x0 + i, yb - n + i) for i in range(n)}
        pix |= {(x0 + n + i, yb - 1 - i) for i in range(2 * n)}
        g.pixels(pix, GREEN)
    _bullets(g, check)


@icon("list-numbers")
def _(g):
    def digit(rows, x0, y0, cell):
        pix = set()
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch == "#":
                    pix |= rect_set(x0 + i * cell, y0 + j * cell, x0 + (i + 1) * cell, y0 + (j + 1) * cell)
        g.pixels(pix, BLUE)
    one = [".#", "##", ".#", ".#", ".#"]
    two = ["###", "..#", "###", "#..", "###"]
    cell = g.by({16: 1, 20: 1, 24: 2, 28: 2, 32: 2})
    for rows, y in ((one, 6), (two, 18)):
        y0 = int(g.mid(y, 5 * cell) - 5 * cell / 2)
        digit(rows, g.p(2), y0, cell)
        g.hl(y, 9, 23, LINE)


@icon("list-tree")
def _(g):
    T = g.T
    g.box(1, 1, 8, 8, BLUE)
    g.hl(4.5, 10, 23, LINE)
    x0, x1 = g.span(4.5, T)
    g.rect_px(x0, g.p(8), x1, g.span(19, T)[1], LINE)
    for y in (12.5, 19):
        ya, yb = g.span(y, T)
        g.rect_px(x0, ya, g.p(10), yb, LINE)
    g.box(10, 9.5, 15.5, 15.5, GREEN).box(10, 16, 15.5, 22, AMBER)
    g.hl(12.5, 17.5, 23, LINE).hl(19, 17.5, 23, LINE)


def _indent(g, right):
    for y in (5, 12, 19):
        g.hl(y, 11, 23, LINE)
    w = g.by({16: 9, 20: 11, 24: 13, 28: 15, 32: 17})
    c = g.mid(12, w)
    if right:
        g.pixels(head_set(c, g.p(2), w, "r")[0], GREEN)
    else:
        g.pixels(head_set(c, g.p(2) + (w + 1) // 2, w, "l")[0], ORANGE)


icon("indent-increase")(lambda g: _indent(g, True))
icon("indent-decrease")(lambda g: _indent(g, False))


def _R(x0, y0, x1, y1):
    return rect_set(x0, y0, x1, y1)


def _glyph(g, ch):
    h = g.by({16: 12, 20: 14, 24: 16, 28: 20, 32: 22})
    s = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    w = g.by({16: 9, 20: 10, 24: 12, 28: 14, 32: 16})
    m = (h - s) // 2
    if ch == "B":
        w1 = w - 1 - s // 2
        P = (_R(0, 0, s, h) | _R(0, 0, w1 - 1, s) | _R(w1 - s, 1, w1, m + 1) | _R(0, m, w1 - 1, m + s)
             | _R(w - s, m + 1, w, h - 1) | _R(0, h - s, w - 1, h))
    elif ch == "U":
        P = _R(0, 0, s, h - 1) | _R(w - s, 0, w, h - 1) | _R(1, h - s, w - 1, h)
    elif ch == "S":
        P = (_R(1, 0, w, s) | _R(0, 1, s, m + 1) | _R(1, m, w - 1, m + s) | _R(w - s, m + 1, w, h - 1)
             | _R(0, h - s, w - 1, h))
    else:  # italic I: a slanted stem in steps, serifs top and bottom
        slant = h // 4
        P = set()
        for y in range(h):
            off = round((h - 1 - y) * slant / (h - 1))
            P |= {(x, y) for x in range(off + (w - s - slant) // 2, off + (w - s - slant) // 2 + s)}
        sw = s + 2 * g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
        st = max(1, s - 1)
        for row, ys in ((0, range(0, st)), (h - 1, range(h - st, h))):
            xs = [x for x, y in P if y == row]
            c0 = (min(xs) + max(xs) + 1) // 2
            P |= {(x, y) for x in range(c0 - sw // 2, c0 - sw // 2 + sw) for y in ys}
    return P, w, h


def _letter_px(g, ch, top=None):
    P, w, h = _glyph(g, ch)
    x0 = (g.px - w) // 2
    y0 = (g.px - h) // 2 if top is None else top
    g.pixels({(x + x0, y + y0) for x, y in P}, LETTER_INK)
    return x0, y0, w, h


@icon("bold")
def _(g):
    _letter_px(g, "B")


@icon("italic")
def _(g):
    _letter_px(g, "I")


@icon("underline")
def _(g):
    x0, y0, w, h = _letter_px(g, "U", (g.px - g.by({16: 12, 20: 14, 24: 16, 28: 20, 32: 22})) // 2 - 1)
    y = y0 + h + 1
    g.rect_px(x0 - 1, y, x0 + w + 1, y + 1, BLUE)


@icon("strikethrough")
def _(g):
    _letter_px(g, "S")
    y = g.px // 2
    g.rect_px(g.p(2), y - 1, g.px - g.p(2), y, RED)


@icon("heading")
def _(g):
    g.box(1, 3, 23, 21, WHITE).box(1, 3, 23, 9, BLUE)
    g.hl(13, 4, 20, GREY).hl(17.5, 4, 15, GREY)


@icon("copyright")
def _(g):
    d = g.p(23) - g.p(1)
    X = Y = g.c
    g.shape(disc_set(X, Y, d), SLATE)
    cd = 2 * round(d * .3)
    ring = {(x, y) for x, y in ring_set(X, Y, cd, g.T) if not (x + .5 - X > 0 and abs(y + .5 - Y) < cd * .3)}
    g.pixels(ring, WHITE)


@icon("cursor-text")
def _(g):
    g.box(1, 6, 23, 18, WHITE)
    g.hl(12, 4, 9, MID)
    g.vl(15, 3, 21, BLUE)
    g.hl(3, 11.5, 18.5, BLUE).hl(21, 11.5, 18.5, BLUE)


@icon("separator-vertical")
def _(g):
    g.box(1, 1, 23, 6, BOX).box(1, 18, 23, 23, BOX)
    w = g.by({16: 6, 20: 8, 24: 10, 28: 10, 32: 12})
    c = g.mid(12, w)
    g.pixels(head_set(c, int(g.c) - 1, w, "u")[0], BLUE)
    g.pixels(head_set(c, int(g.c) + 1, w, "d")[0], BLUE)


@icon("backspace")
def _(g):
    x0, top, bot, right = g.p(1), g.p(4), g.p(20), g.p(23)
    mid = (top + bot) / 2
    pix = {(x, y) for y in range(top, bot) for x in range(x0, right) if (x + .5 - x0) >= abs(y + .5 - mid)}
    g.shape(pix, MID)
    _x(g, 15, 12, 3.5, WHITE)


def _x_set(g, cx, cy, r, t=None):
    t = t or g.T
    n = max(2, round(r * g.k))
    X, Y = round(cx * g.k), round(cy * g.k)
    pix = set()
    for i in range(-n, n):
        for j in range(t):
            o = j - t // 2
            pix.add((X + i + o, Y + i))
            pix.add((X - i - 1 - o, Y + i))
    return pix


def _x(g, cx, cy, r, col, t=None):
    return g.pixels(_x_set(g, cx, cy, r, t), col)


@icon("x")
def _(g):
    d = g.p(23) - g.p(1)
    g.shape(disc_set(g.c, g.c, d), RED)
    _x(g, 12, 12, 5, WHITE)


@icon("plus")
def _(g):
    g.units('<path d="M9.5 1.5H14.5V9.5H22.5V14.5H14.5V22.5H9.5V14.5H1.5V9.5H9.5Z" fill="#5fae5a" stroke="#000000"/>')


@icon("minus")
def _(g):
    g.box(1, 8.5, 23, 15.5, RED)


@icon("equal-not")
def _(g):
    g.hl(8, 3, 21, LINE).hl(16, 3, 21, LINE)
    g.pixels(_slash_set(g, 5, 19, flip=True), RED)


@icon("baseline-density-medium")
def _(g):
    g.hl(4, 2, 22, PALE_BLUE).hl(20, 2, 22, PALE_BLUE)
    g.hl(12, 3, 21, BLUE_L)
    n = g.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 8})
    g.sq(4, 12, n, BLUE_L).sq(20, 12, n, BLUE_L)


@icon("line-dashed")
def _(g):
    h = g.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 8})
    a, b = g.span(12, h)
    for x0, x1 in ((1, 7), (9, 15), (17, 23)):
        g.rect_px(g.p(x0), a, g.p(x1), b, BLUE, True)


# ============================================================================ Layout, pages
def _guided(g, boxes, guide):
    for b in boxes:
        g.box(*b, BOX)
    guide()


icon("layout-align-left")(lambda g: _guided(g, [(3, 3, 15, 10.5), (3, 13.5, 22, 21)], lambda: g.vl(2, 1, 23, RED)))
icon("layout-align-right")(lambda g: _guided(g, [(9, 3, 21, 10.5), (2, 13.5, 21, 21)], lambda: g.vl(22, 1, 23, RED)))
icon("layout-align-center")(lambda g: _guided(g, [(6, 3, 18, 10.5), (3, 13.5, 21, 21)], lambda: g.vl(12, 1, 23, RED)))
icon("layout-align-top")(lambda g: _guided(g, [(3, 3, 10.5, 15), (13.5, 3, 21, 22)], lambda: g.hl(2, 1, 23, RED)))
icon("layout-align-bottom")(lambda g: _guided(g, [(3, 9, 10.5, 21), (13.5, 2, 21, 21)], lambda: g.hl(22, 1, 23, RED)))
icon("layout-align-middle")(lambda g: _guided(g, [(3, 6, 10.5, 18), (13.5, 3, 21, 21)], lambda: g.hl(12, 1, 23, RED)))


def _window(g):
    g.box(1, 3, 23, 21, WHITE)


@icon("app-window")
def _(g):
    _window(g)
    g.box(1, 3, 23, 9, BLUE)
    g.hl(13, 4, 20, GREY).hl(17.5, 4, 14, GREY)


@icon("layout-sidebar")
def _(g):
    _window(g)
    g.box(1, 3, 9, 21, BLUE)
    g.hl(7.5, 11.5, 20, GREY).hl(12, 11.5, 20, GREY).hl(16.5, 11.5, 17, GREY)


@icon("layout-sidebar-right")
def _(g):
    _window(g)
    g.box(15, 3, 23, 21, BLUE)
    g.hl(7.5, 4, 12.5, GREY).hl(12, 4, 12.5, GREY).hl(16.5, 4, 10, GREY)


def _two_pages(g, front):
    g.box(1, 1, 15, 17, PALE_BLUE)
    g.box(8, 7, 23, 23, WHITE)
    front()


icon("copy", "files")(lambda g: _two_pages(g, lambda: g.hl(11.5, 11, 20, GREY).hl(15, 11, 20, GREY)
                                            .hl(18.5, 11, 17, GREY)))
icon("layout-board")(lambda g: _two_pages(g, lambda: g.box(10.5, 9.5, 20.5, 16.5, "#cfe2bf").hl(19, 11, 18, GREY)))


def _corner_cut(X0, Y0, X1, Y1, F, corner="tr"):
    """A rect [X0,X1)x[Y0,Y1) with one corner cut at 45 degrees (F px legs)."""
    def keep(x, y):
        a = x - (X1 - F) if corner[1] == "r" else (X0 + F - 1) - x
        b = (Y0 + F - 1) - y if corner[0] == "t" else y - (Y1 - F)
        return not (a >= 0 and b >= 0 and a + b >= F)
    return {(x, y) for x in range(X0, X1) for y in range(Y0, Y1) if keep(x, y)}


def _page(g, x0=3, x1=18):
    X0, X1, Y0, Y1 = g.p(x0), g.p(x1), g.p(1), g.p(23)
    F = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    g.shape(_corner_cut(X0, Y0, X1, Y1, F, "tr"), WHITE)
    flap = {(x, y) for x in range(X1 - F, X1) for y in range(Y0, Y0 + F) if (x - (X1 - F)) <= (y - Y0)}
    g.shape(flap, "#dfe4ea")
    return X0, X1


@icon("report")
def _(g):
    _page(g, 4, 20)
    g.hl(6, 7, 13, GREY)
    for x0, top in ((7, 15), (11, 10), (15, 13)):
        g.box(x0, top, x0 + 3.5, 20, BLUE)


@icon("notes")
def _(g):
    X0, X1, Y0, Y1 = g.p(3), g.p(21), g.p(3), g.p(21)
    F = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    g.shape(_corner_cut(X0, Y0, X1, Y1, F, "br"), "#f6dc8a")
    flap = {(x, y) for x in range(X1 - F, X1) for y in range(Y1 - F, Y1) if (x - (X1 - F)) + (y - (Y1 - F)) <= F - 1}
    g.shape(flap, "#e3c25e")
    for y, x1 in ((7.5, 18), (11.5, 18), (15.5, 12)):
        g.hl(y, 6, x1, "#9a8448")


@icon("forms")
def _(g):
    g.box(1, 1, 23, 23, "#e6eef6")
    g.hl(7, 4, 8, SLATE).box(10, 4, 20, 10, WHITE)
    g.hl(14, 4, 8, SLATE).box(10, 11, 20, 17, WHITE)
    g.box(13, 18.5, 20, 21.5, BLUE)


def _vcapsule_ring(x0, y0, x1, y1, w):
    """A vertical stadium ring in [x0,x1) x [y0,y1)."""
    o = capsule_set(y0, x0, y1, x1)
    i = capsule_set(y0 + w, x0 + w, y1 - w, x1 - w)
    return {(y, x) for x, y in o - i}


@icon("paperclip")
def _(g):
    g.box(1, 7, 12, 23, WHITE)
    g.hl(12, 3.5, 9.5, GREY).hl(16, 3.5, 8, GREY)
    w = g.T
    X0, X1, Y0, Y1 = g.p(13), g.p(23), g.p(1), g.p(21)
    gap = g.by({16: 1, 20: 1, 24: 2, 28: 2, 32: 2})
    outer = _vcapsule_ring(X0, Y0, X1, Y1, w)
    inner = _vcapsule_ring(X0 + w + gap, Y0 + w + gap + (X1 - X0) // 3, X1 - w - gap, Y1 - w - gap, w)
    # open ends: the outer loop's left leg stops short of the top, the inner one's right leg
    mx = (X0 + X1) / 2
    outer = {(x, y) for x, y in outer if not (x + .5 < mx and y < Y0 + (Y1 - Y0) * .55)}
    inner = {(x, y) for x, y in inner if not (x + .5 > mx and y < Y0 + (Y1 - Y0) * .45)}
    g.pixels(outer | inner, BLUE_L)


def _callout(g, x0=10, y0=1, x1=23, y1=11):
    X0, Y0, X1, Y1 = g.p(x0), g.p(y0), g.p(x1), g.p(y1)
    t = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    tx = X0 + g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    tail = {(tx + i, Y1 + k) for k in range(t) for i in range(t - k)}
    g.shape(rect_set(X0, Y0, X1, Y1) | tail, WHITE)
    for y, xe in ((Y0 + (Y1 - Y0) // 3, X1 - 3), (Y0 + 2 * (Y1 - Y0) // 3, X1 - 3 - (X1 - X0) // 4)):
        g.rect_px(X0 + 2, y, xe, y + 1, GREY)


def _pencil_px(g, tx, ty, length):
    """A pencil at 45 degrees, its tip at the unit point (tx, ty), pointing down left."""
    X, Y = g.p(tx), g.p(ty)
    w = g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 6})
    n = round(length * g.k)
    n = min(n, g.px + 1 - X - w)          # its end stays inside the square at every size
    body, tip, lead = set(), set(), set()
    for i in range(n):
        for j in range(w):
            p = (X + i + j, Y - 1 - i)
            (tip if i + j < w else body).add(p)
    lead = {(x, y) for x, y in tip if (x - X) + (Y - 1 - y) < max(1, w // 2)}
    g.shape(body, AMBER)
    g.pixels(tip - lead, "#f0d7a8").pixels(lead, INK)


@icon("file-pencil")
def _(g):
    _page(g, 2, 17)
    g.hl(8, 5, 11, GREY).hl(12, 5, 11, GREY)
    _pencil_px(g, 7, 21.5, 13)


@icon("file-settings")
def _(g):
    _page(g, 2, 17)
    g.hl(8, 5, 11, GREY).hl(12, 5, 11, GREY)
    _gear(g, 16, 16, 6.5)


def _gear(g, cx, cy, r):
    d = 2 * round(r * g.k)
    X, Y = g.mid(cx, d), g.mid(cy, d)
    R = d / 2
    ri, rh = R * .66, max(1.1, R * .3)
    pix = set()
    for x in range(int(X - R) - 1, int(X + R) + 2):
        for y in range(int(Y - R) - 1, int(Y + R) + 2):
            dx, dy = x + .5 - X, y + .5 - Y
            dd = math.hypot(dx, dy)
            tooth = abs(dx) < R * .28 or abs(dy) < R * .28 or abs(abs(dx) - abs(dy)) < R * .3
            if (dd <= ri or (dd <= R and tooth)) and dd > rh:
                pix.add((x, y))
    halo(g, pix)
    return g.pixels(pix, BLUE)


def _bent_arrow(g, pts, s=None, n=None):
    """Pixels of an arrow along axis-aligned unit points, shaft s px, a stepped head at the end."""
    s = s or g.T
    n = n or g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    w = s + 2 * n
    L = (w + 1) // 2
    pix = set()
    last = len(pts) - 2
    for i, ((xa, ya), (xb, yb)) in enumerate(zip(pts, pts[1:])):
        horiz = ya == yb
        a, b = g.span(ya if horiz else xa, s)
        A, B = (g.p(xa), g.p(xb)) if horiz else (g.p(ya), g.p(yb))
        if i > 0:  # start on the previous segment's line
            A = g.span(xa if horiz else ya, s)[0]
        if i < last:  # run through the corner
            nb = g.span(xb if horiz else yb, s)
            B = nb[1] if B > A else nb[0]
        if i == last:
            c = g.mid(ya if horiz else xa, s)
            fwd = B > A
            d = ("r" if fwd else "l") if horiz else ("d" if fwd else "u")
            base = B - L if fwd else B + L
            pix |= head_set(c, base, w, d)[0]
            B = base
        lo, hi = min(A, B), max(A, B)
        pix |= rect_set(lo, a, hi, b) if horiz else rect_set(a, lo, b, hi)
    return pix


@icon("file-symlink")
def _(g):
    _page(g, 2, 16)
    g.hl(8, 5, 11, GREY)
    pix = _bent_arrow(g, [(8, 11), (8, 18), (23, 18)])
    halo(g, pix)
    g.pixels(pix, BLUE)


@icon("corner-down-right")
def _(g):
    s = 1
    g.pixels(_bent_arrow(g, [(5, 2), (5, 16), (23, 16)], s, g.by({16: 3, 20: 4, 24: 5, 28: 5, 32: 6})), BLUE)


@icon("maximize")
def _(g):
    g.box(7.5, 7.5, 16.5, 16.5, PALE_BLUE)
    L, t = 7, g.T
    for x, y, dx, dy in ((1, 1, 1, 1), (23, 1, -1, 1), (1, 23, 1, -1), (23, 23, -1, -1)):
        X, Y, Lx, Ly = g.p(x), g.p(y), g.p(x + dx * L), g.p(y + dy * L)
        xa, xb = (X, X + t) if dx > 0 else (X - t, X)
        ya, yb = (Y, Y + t) if dy > 0 else (Y - t, Y)
        g.rect_px(min(X, Lx), ya, max(X, Lx), yb, BLUE)
        g.rect_px(xa, min(Y, Ly), xb, max(Y, Ly), BLUE)


@icon("marquee-2")
def _(g):
    g.box(7.5, 7.5, 16.5, 16.5, SEL)
    a, b = g.p(2), g.px - g.p(2)
    L = b - a
    dash = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    gap = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    frame = rect_set(a, a, b, b) - rect_set(a + 1, a + 1, b - 1, b - 1)
    def on(t):  # dashes from each corner, gaps in between, mirrored
        t = min(t, L - 1 - t)
        return t % (dash + gap) < dash
    g.pixels({(x, y) for x, y in frame if (on(x - a) if y in (a, b - 1) else on(y - a))}, SLATE)


@icon("replace")
def _(g):
    g.box(1, 1, 11, 11, WHITE).hl(6, 3.5, 8.5, SLATE)
    g.box(13, 13, 23, 23, BLUE).hl(18, 15.5, 20.5, WHITE)
    g.pixels(_bent_arrow(g, [(12.5, 6), (18, 6), (18, 12.5)], 1, g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})), GREEN)


# ============================================================================ Charts
def _axes(g):
    g.rect_px(g.p(1), g.p(1), g.p(1) + 1, g.p(23), SLATE)
    g.rect_px(g.p(1), g.p(23) - 1, g.p(23), g.p(23), SLATE)


@icon("chart-histogram")
def _(g):
    _axes(g)
    base = g.p(23) - 1
    for x0, top in ((4.5, 14), (9, 7), (13.5, 4), (18, 10)):
        g.rect_px(g.p(x0), g.p(top), g.p(x0 + 4.5) + 1, base + 1, "#7fb0e0", True)


@icon("chart-dots")
def _(g):
    _axes(g)
    pts = ((6.5, 16), (11.5, 10), (16, 13.5), (20.5, 5))
    g.seg(pts, BLUE_L, 1)
    for x, y in pts:
        g.dot(x, y, AMBER, g.by({16: 4, 20: 4, 24: 4, 28: 6, 32: 6}))


@icon("chart-scatter")
def _(g):
    X0, X1 = g.p(1), g.p(23)
    g.shape(_corner_cut(X0, X0, X1, X1, g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 9})), SAGE)
    for x, y in ((6.5, 6.5), (13.5, 11), (6.5, 17.5), (17.5, 17.5)):
        g.dot(x, y, AMBER)


@icon("wave-sine")
def _(g):
    g.seg([(x / 4, 12 - 9 * math.sin(2 * math.pi * (x / 4 - 1.5) / 21)) for x in range(6, 91)], BLUE_L, 1)


# ============================================================================ Line styles
def _cap(g, kind):
    H = g.by({16: 8, 20: 10, 24: 12, 28: 14, 32: 16})
    a, b = g.span(12, H)
    end, x0 = g.p(14), g.p(1)
    if kind == "flat":
        band = rect_set(x0, a, end, b)
    elif kind == "square":
        band = rect_set(x0, a, end + H // 2, b)
    else:
        band = rect_set(x0, a, end, b) | {(x, y) for x, y in disc_set(end, (a + b) / 2, H) if x >= end}
    g.shape(band, PALE_BLUE)
    c0, c1 = g.span(12, 1)
    g.rect_px(x0 + 1, c0, end, c1, BLUE_L)          # the line's centre
    g.rect_px(end, g.p(2), end + 1, g.p(22), RED)  # where the line ends


icon("cap-flat")(lambda g: _cap(g, "flat"))
icon("cap-square")(lambda g: _cap(g, "square"))
icon("cap-round")(lambda g: _cap(g, "round"))


def _join(g, kind):
    W = g.by({16: 6, 20: 7, 24: 8, 28: 9, 32: 10})
    o, e = g.p(2), g.p(23)
    band = rect_set(o, o, e, o + W) | rect_set(o, o, o + W, e)
    if kind == "bevel":
        band = {(x, y) for x, y in band if (x - o) + (y - o) >= W - 1}
    elif kind == "round":
        band = {(x, y) for x, y in band
                if not (x < o + W and y < o + W and (x + .5 - o - W) ** 2 + (y + .5 - o - W) ** 2 > W * W + W * .16)}
    g.shape(band, "#6193c9")


icon("join-miter")(lambda g: _join(g, "miter"))
icon("join-bevel")(lambda g: _join(g, "bevel"))
icon("join-round")(lambda g: _join(g, "round"))


@icon("circle-dashed")
def _(g):
    d = g.p(21) - g.p(3)
    g.shape(disc_set(g.c, g.c, d), PALE_BLUE)
    g.rect_px(int(g.c), g.span(12, 1)[0], g.p(21), g.span(12, 1)[1], BLUE_L)
    g.dot(20.5, 12, AMBER, g.by({16: 4, 20: 4, 24: 4, 28: 6, 32: 6}))
    g.vertex(12, 12)


@icon("circle-half")
def _(g):
    d = g.p(22) - g.p(2)
    X, Y = g.c, g.p(19)
    g.pixels({(x, y) for x, y in ring_set(X, Y, d, g.T) if y < Y}, BLUE_L)
    g.rect_px(g.p(1), Y, g.p(23), Y + 1, MID)
    g.rect_px(int(X) - 1, g.p(10), int(X), Y, MID)
    g.dot(12, 19, AMBER)


def _slash_set(g, a=4.5, b=19.5, t=None, flip=False):
    """A 45 degree bar from (a, a) to (b, b) (units), t px thick, solid steps."""
    t = t or g.T
    x0 = g.p(a)
    n = g.p(b) - x0
    pix = {(x0 + i + j - t // 2, x0 + i) for i in range(n) for j in range(t)}
    if flip:
        pix = {(g.px - 1 - x, y) for x, y in pix}
    return pix


@icon("circle-off")
def _(g):
    d = g.p(23) - g.p(1)
    g.pixels(ring_set(g.c, g.c, d, g.T) | _slash_set(g, 4, 20), RED)


@icon("circles-relation")
def _(g):
    d = 2 * round(7.5 * g.k)
    off = round(3.5 * g.k)
    a, b = ring_set(g.c - off, g.c, d, 1), ring_set(g.c + off, g.c, d, 1)
    g.pixels(a, BLUE_L).pixels(b, GREEN)
    n = g.by({16: 4, 20: 4, 24: 4, 28: 6, 32: 6})
    R = d / 2 - .5
    dy = math.sqrt(max(0, R * R - off * off))
    for yc in (g.c - dy, g.c + dy):
        y0 = int(round(yc - n / 2))
        g.rect_px(int(g.c) - n // 2, y0, int(g.c) - n // 2 + n, y0 + n, AMBER)


@icon("angle")
def _(g):
    X, Y = g.p(2), g.p(21)
    R = 15 * g.k
    wedge = {(x, y) for x in range(X, g.px) for y in range(0, Y)
             if (x + .5 - X) > (Y - y - .5) and (x + .5 - X) ** 2 + (Y - y - .5) ** 2 <= R * R}
    g.shape(wedge, "#f6dc8a")
    g.rect_px(X, Y, g.p(23), Y + g.T, BLUE_L)
    n = g.p(21) - X
    g.pixels({(X + i + j, Y - 1 - i) for i in range(n) for j in range(g.T)}, BLUE_L)


@icon("border-corner-square")
def _(g):
    """Perpendicular: a base line, a line standing on it, the right-angle mark."""
    g.hl(19, 1, 23, BLUE_L)
    g.vl(9, 2, 19, BLUE_L)
    x0 = g.span(9, g.T)[1]
    y1 = g.span(19, g.T)[0]
    n = g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 9})
    g.pixels(rect_set(x0, y1 - n, x0 + n, y1 - n + 1) | rect_set(x0 + n - 1, y1 - n, x0 + n, y1), RED)


def _target(g, centre):
    """A ring on the pixel grid's centre column/row (odd sizes), ticks to the edges."""
    D = 2 * round(8 * g.k) + 1
    X = g.c - .5
    m = D // 2
    c = int(g.c) - 1
    g.pixels(disc_set(X, X, D - 2), WHITE)
    g.pixels(ring_set(X, X, D, 1), BLUE_L)
    a, e = g.p(1), g.px - g.p(1) - 1
    g.pixels(rect_set(c, a, c + 1, c - m) | rect_set(c, c + m + 1, c + 1, e)
             | rect_set(a, c, c - m, c + 1) | rect_set(c + m + 1, c, e, c + 1), BLUE_L)
    g.pixels(disc_set(X, X, g.by({16: 3, 20: 3, 24: 5, 28: 5, 32: 7})), centre)


icon("focus-2")(lambda g: _target(g, RED))
icon("current-location")(lambda g: _target(g, BLUE))


@icon("focus-centered")
def _(g):
    n = g.by({16: 2, 20: 2, 24: 4, 28: 4, 32: 4})
    for x in (3.5, 12, 20.5):
        for y in (3.5, 12, 20.5):
            if (x, y) != (12, 12):
                g.sq(x, y, n, GREY)
    g.sq(12, 12, g.by({16: 6, 20: 8, 24: 8, 28: 10, 32: 12}), RED, True)


@icon("crop")
def _(g):
    a, b, c, d = g.p(6), g.p(18), g.p(1), g.p(23)
    g.rect_px(a + 1, a + 1, b - 1, b - 1, "#cfe2bf")
    g.pixels(rect_set(a, c, a + 1, b) | rect_set(a, b - 1, d, b), SLATE)
    g.pixels(rect_set(c, a, b, a + 1) | rect_set(b - 1, a, b, d), BLUE)


@icon("route")
def _(g):
    s = g.T
    ya, yb, xm = g.span(19, s), g.span(5, s), g.span(12, s)
    g.pixels(rect_set(g.p(4), ya[0], xm[1], ya[1]) | rect_set(xm[0], yb[0], xm[1], ya[1])
             | rect_set(xm[0], yb[0], g.p(20), yb[1]), BLUE_L)
    d = g.by({16: 4, 20: 6, 24: 6, 28: 8, 32: 8})
    g.disc(4.5, 19.5, d, GREEN).disc(19.5, 4.5, d, RED)


@icon("contrast")
def _(g):
    d = g.p(23) - g.p(1)
    disc = disc_set(g.c, g.c, d)
    g.shape(disc, WHITE)
    g.pixels({(x, y) for x, y in disc if x >= g.c}, INK)


def _clock_hands(g, top=6, right=17, t=None):
    t = t or g.T
    x0 = int(g.c - t // 2)
    g.pixels(rect_set(x0, g.p(top), x0 + t, x0 + t) | rect_set(x0, x0, g.p(right), x0 + t), INK)


def _clock(g):
    d = g.p(23) - g.p(1)
    g.pixels(disc_set(g.c, g.c, d - 2 * g.T), WHITE)
    g.pixels(ring_set(g.c, g.c, d, g.T), BLUE)
    _clock_hands(g)


icon("clock")(_clock)


@icon("clock-play")
def _(g):
    _clock(g)
    w = g.by({16: 8, 20: 10, 24: 12, 28: 14, 32: 16})
    hd, _ = head_set(g.px - 1 - w / 2, g.px - 1 - w // 2, w, "r")
    halo(g, hd)
    g.pixels(hd, GREEN)


@icon("clock-off")
def _(g):
    d = g.p(23) - g.p(1)
    g.pixels(disc_set(g.c, g.c, d - 2), WHITE)
    g.pixels(ring_set(g.c, g.c, d, 1), BLUE)
    s = _slash_set(g, 3, 21)
    halo(g, s)
    _clock_hands(g)
    g.pixels(s, RED)


@icon("history")
def _(g):
    d = g.p(23) - g.p(1) - g.by({16: 2, 20: 2, 24: 4, 28: 4, 32: 4})
    g.pixels(g.ring_arrow_set(12, 13, d, cw=False), BLUE)
    X, Y = int(g.mid(12, d)), int(g.mid(13, d))
    g.pixels(rect_set(X - 1, Y - d // 4 - 1, X, Y) | rect_set(X - 1, Y - 1, X + d // 4, Y), INK)


# ============================================================================ Sun, misc
def _sun(g, bright):
    disc = g.by({16: 6, 20: 8, 24: 8, 28: 10, 32: 12})
    ray = g.by({16: 2, 20: 2, 24: 2, 28: 2, 32: 3})
    gap = g.by({16: 1, 20: 1, 24: 2, 28: 2, 32: 2})
    c = round(9 * g.k)
    g.shape(disc_set(c, c, disc), YELLOW if bright else "#e9c46a")
    reach = disc / 2 + gap
    pix = set()
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        rx = int(round(c + dx * (reach + ray / 2) - ray / 2))
        ry = int(round(c + dy * (reach + ray / 2) - ray / 2))
        pix |= rect_set(rx, ry, rx + ray, ry + ray)
    dd = (reach + ray / 2) * .7071 + .3
    for sx in (-1, 1):
        for sy in (-1, 1):
            rx, ry = int(round(c + sx * dd - ray / 2)), int(round(c + sy * dd - ray / 2))
            pix |= rect_set(rx, ry, rx + ray, ry + ray)
    g.pixels(pix, AMBER)


@icon("brightness-up")
def _(g):
    _sun(g, True)
    g.arrow(19.5, 23, 11, GREEN)


@icon("brightness-down")
def _(g):
    _sun(g, False)
    g.arrow(19.5, 11, 23, ORANGE)


@icon("dice")
def _(g):
    a, b = g.p(1), g.p(23)
    g.shape(rect_set(a, a, b, b) - {(a, a), (b - 1, a), (a, b - 1), (b - 1, b - 1)}, WHITE)
    n = g.by({16: 2, 20: 3, 24: 4, 28: 4, 32: 4})
    for x, y in ((6.5, 6.5), (17.5, 6.5), (12, 12), (6.5, 17.5), (17.5, 17.5)):
        g.sq(x, y, n, INK)


@icon("deselect")
def _(g):
    g.box(1, 7, 17, 23, SEL)
    x = _x_set(g, 18, 6, 4.5)
    halo(g, x)
    g.pixels(x, RED)


@icon("gps")
def _(g):
    d = g.p(23) - g.p(1)
    g.shape(disc_set(g.c, g.c, d), BLUE)
    k = g.k
    g.pixels(poly_set([(5.5 * k, 11.5 * k), (18.5 * k, 5.5 * k), (12.5 * k, 18.5 * k), (11 * k, 13 * k)]), WHITE)


@icon("antenna")
def _(g):
    top, bot = g.p(9), g.p(23)
    H = bot - top
    spread = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    c = int(g.c)
    pix = set()
    for i in range(H):
        half = 1 + (i * spread) // H
        pix |= {(x, top + i) for x in range(c - half, c + half)}
    g.shape(pix, MID)
    cy = g.p(8)
    g.pixels(disc_set(g.c, cy, g.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 8})), BLUE)
    for r in ((7,) if g.px < 24 else (6.5, 10.5)):
        D = 2 * round(r * g.k)
        g.pixels({(x, y) for x, y in ring_set(g.c, cy, D, 1) if abs(y + .5 - cy) < abs(x + .5 - g.c) * .8}, BLUE)


@icon("adjustments-alt")
def _(g):
    for x in (5, 12, 19):
        g.vl(x, 1, 23, LINE)
    n = g.by({16: 4, 20: 6, 24: 6, 28: 8, 32: 8})
    for x, y in ((5, 16), (12, 7), (19, 13)):
        g.sq(x, y, n, BLUE)


def _chain(g, x0, y0, x1, y1):
    X0, X1, Y0, Y1 = g.p(x0), g.p(x1), g.p(y0), g.p(y1)
    w = g.T
    return capsule_set(X0, Y0, X1, Y1) - capsule_set(X0 + w, Y0 + w, X1 - w, Y1 - w)


@icon("link")
def _(g):
    g.pixels(_chain(g, 1, 7, 15, 17), BLUE_L).pixels(_chain(g, 9, 7, 23, 17), BLUE)


@icon("link-off")
def _(g):
    g.pixels(_chain(g, 1, 7, 11, 17), BLUE_L).pixels(_chain(g, 13, 7, 23, 17), BLUE)
    s = _slash_set(g, 4, 20)
    halo(g, s)
    g.pixels(s, RED)


@icon("link_down")
def _(g):
    g.pixels(_chain(g, 1, 1, 15, 10), BLUE_L).pixels(_chain(g, 9, 1, 23, 10), BLUE)
    g.arrow(12, 11, 23, GREEN)


@icon("link_out")
def _(g):
    g.pixels(_chain(g, 1, 14, 15, 23), BLUE_L).pixels(_chain(g, 9, 14, 23, 23), BLUE)
    g.arrow(12, 13, 1, GREEN)


@icon("background")
def _(g):
    g.box(1, 5, 23, 19, "#f6dc8a")
    g.units(si._abc(12, 15, 8.5, INK))


@icon("border-outer")
def _(g):
    g.box(1, 1, 23, 23, "#6193c9")
    g.fill(3, 7, 21, 17, WHITE)
    g.units(si._abc(12, 15, 8.5, INK), letters=True)


# ============================================================================ Polygons
def _F(g, c):
    return max(2, round(c * g.k))


def cut(g, x0, y0, x1, y1, c, col):
    s = _corner_cut(g.p(x0), g.p(y0), g.p(x1), g.p(y1), _F(g, c), "tr")
    g.shape(s, col)
    return s


def _vx(g, x, y):
    V = g.V
    return g.rect_px(x, y, x + V, y + V, WHITE, True)


@icon("polygon", "field-geom")
def _(g):
    cut(g, 2, 2, 22, 22, 7, SAGE)
    a, b, F, V = g.p(2), g.p(22), _F(g, 7), g.V
    for x, y in ((a, a), (b - F - V // 2 - 1, a), (b - V, a + F - V // 2), (b - V, b - V), (a, b - V)):
        _vx(g, x, y)


@icon("layer-polygon")
def _(g):
    cut(g, 1, 1, 23, 23, 7, SAGE)


@icon("anno-polygon")
def _(g):
    _callout(g)
    cut(g, 1, 13, 13, 23, 4, SAGE)


@icon("centroids")
def _(g):
    cut(g, 1, 1, 23, 23, 7, SAGE)
    g.dot(11, 13, AMBER, g.by({16: 4, 20: 6, 24: 6, 28: 8, 32: 8}))


@icon("clip")
def _(g):
    g.box(1, 1, 16, 16, PALE_GREEN)
    g.fill(8, 8, 15.5, 15.5, SAGE)
    a, b = g.p(7), g.p(23)
    g.pixels(rect_set(a, a, b, b) - rect_set(a + 1, a + 1, b - 1, b - 1), SLATE)


def _move4(g, cx, cy, r, w, col):
    X, Y = g.mid(cx, 1), g.mid(cy, 1)
    R = round(r * g.k)
    L = (w + 1) // 2
    pix = (head_set(X, int(Y) - R + L, w, "u")[0] | head_set(X, int(Y) + R - L, w, "d")[0]
           | head_set(Y, int(X) - R + L, w, "l")[0] | head_set(Y, int(X) + R - L, w, "r")[0])
    if getattr(g, "halo_next", False):
        halo(g, pix)
    return g.pixels(pix, col)


@icon("feat-move")
def _(g):
    g.box(6, 6, 18, 18, SAGE)
    _move4(g, 12, 12, 11, g.by({16: 7, 20: 7, 24: 9, 28: 9, 32: 11}), BLUE)


def _ring_badge(g, cx, cy):
    d = g.by({16: 10, 20: 12, 24: 14, 28: 16, 32: 18})
    pix = g.ring_arrow_set(cx, cy, d)
    halo(g, pix)
    g.pixels(pix, BLUE)


@icon("feat-rotate")
def _(g):
    g.box(1, 9, 15, 23, SAGE)
    _ring_badge(g, 17, 7)


@icon("feat-split")
def _(g):
    g.box(1, 3, 10.5, 21, SAGE).box(13.5, 3, 23, 21, SAGE)
    for y0, y1 in ((1, 4), (6, 9), (11, 14), (16, 19), (21, 23)):
        g.vl(12, y0, y1, AMBER)


@icon("feat-parts")
def _(g):
    g.box(1, 1, 11, 11, SAGE).box(13, 13, 23, 23, SAGE)


@icon("feat-reshape")
def _(g):
    g.box(13, 1, 23, 11, PALE_GREEN)
    a, m, e, mid = g.p(1), g.p(13), g.p(23), g.p(11)
    g.shape(rect_set(a, a, m, e) | rect_set(m, mid, e, e), SAGE)
    V = g.V
    for x, y in ((m - V // 2 - 1, a), (m - V // 2 - 1, mid - V // 2 - 1), (e - V, mid - V // 2 - 1)):
        _vx(g, x, y)


def _points(g, pts):
    n = g.by({16: 2, 20: 2, 24: 4, 28: 4, 32: 4})
    for x, y in pts:
        g.sq(x, y, n, SLATE)


@icon("hull-convex")
def _(g):
    a, b = g.p(1), g.p(23)
    F = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    s = rect_set(a, a, b, b)
    for corner in ("tr", "br", "tl", "bl"):
        s &= _corner_cut(a, a, b, b, F, corner)
    g.shape(s, PALE_GREEN)
    _points(g, ((7.5, 7.5), (16.5, 7.5), (12, 12), (7.5, 16.5), (16.5, 16.5)))


@icon("hull-concave")
def _(g):
    a, b, l, r, m = g.p(1), g.p(23), g.p(9), g.p(15), g.p(13)
    g.shape(rect_set(a, a, b, b) - rect_set(l, a, r, m), PALE_GREEN)
    _points(g, ((5, 5), (5, 18), (12, 18), (19, 5), (19, 18)))


@icon("lasso-polygon")
def _(g):
    a, b, r, m = g.p(1), g.p(23), g.p(14), g.p(10)
    g.shape(rect_set(a, a, b, b) - rect_set(r, a, b, m), "#f6dc8a")
    V = g.V
    for x, y in ((a, a), (r - V, a), (r - V, m - V // 2 - 1), (b - V, m), (b - V, b - V), (a, b - V)):
        _vx(g, x, y)


@icon("reselect")
def _(g):
    g.box(1, 1, 14, 14, SEL)
    _ring_badge(g, 17, 17)


@icon("zoom-selected")
def _(g):
    d = g.by({16: 12, 20: 14, 24: 16, 28: 20, 32: 22})
    X = Y = g.p(1) + d / 2
    g.shape(disc_set(X, Y, d), "#dbe8f5")
    n = g.by({16: 6, 20: 6, 24: 8, 28: 10, 32: 10})
    x0 = int(X - n / 2)
    g.rect_px(x0, x0, x0 + n, x0 + n, SEL, True)
    t = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    s0 = int(X + d * .36)
    n2 = g.p(23) - s0 - t + 1
    g.pixels({(s0 + i + j, s0 + i) for i in range(n2) for j in range(t)}, SLATE)


@icon("dissolve")
def _(g):
    g.box(1, 4, 23, 20, SAGE)
    for y0, y1 in ((6, 9), (10.5, 13.5), (15, 18)):
        g.vl(12, y0, y1, WHITE)


@icon("measure-area")
def _(g):
    cut(g, 3, 1, 21, 14, 4, SAGE)
    g.box(1, 15, 23, 23, "#c9ced4")
    for i, x in enumerate((5.5, 9.5, 13.5, 17.5)):
        g.vl(x, 15, 19 if i % 2 else 20.5, INK)


@icon("vector-layer")
def _(g):
    cut(g, 1, 10, 14, 23, 4, SAGE)
    g.seg([(3, 4), (9, 4), (14, 9), (21, 9)], BLUE_L, 1)
    g.vertex(3, 4).vertex(21, 9)
    g.disc(19, 18, g.by({16: 6, 20: 6, 24: 8, 28: 8, 32: 10}), RED)


@icon("vector-tiles")
def _(g):
    g.box(1, 1, 23, 23, "#e6eef6")
    g.vl(12, 1, 23, GREY).hl(12, 1, 23, GREY)
    g.box(3.5, 14, 10, 20.5, SAGE).box(14, 14, 20.5, 20.5, SAGE)
    g.seg([(14, 9), (17.5, 5.5), (21, 5.5)], BLUE_L, 1)


@icon("hexagons")
def _(g):
    g.box(1, 5, 12.5, 19, SAGE).box(11.5, 5, 23, 19, SAGE)
    g.dot(12, 5.5, AMBER).dot(12, 18.5, AMBER)


# ============================================================================ Labels
TAG = si._label_tag("#eccc78")


@icon("label-eye")
def _(g):
    _tag_at(g)
    X0, X1 = g.p(7), g.p(23)
    cy = g.mid(18, 2)
    W = X1 - X0
    H = 2 * round(W * .28)
    R = (W * W / 4 + H * H / 4) / H
    eye = {(x, y) for x in range(X0, X1) for y in range(int(cy - H / 2) - 1, int(cy + H / 2) + 1)
           if (x + .5 - (X0 + X1) / 2) ** 2 + (abs(y + .5 - cy) + R - H / 2) ** 2 <= R * R}
    g.shape(eye, WHITE)
    g.pixels(disc_set((X0 + X1) / 2, cy, g.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 8})), BLUE_L)


@icon("label-move")
def _(g):
    _tag_at(g)
    w = g.by({16: 3, 20: 3, 24: 5, 28: 5, 32: 5})
    X, Y = g.mid(16, 1), g.mid(16, 1)
    R = round(7 * g.k)
    L = (w + 1) // 2
    x, y = int(X), int(Y)
    pix = (head_set(X, y - R + L, w, "u")[0] | head_set(X, y + 1 + R - L, w, "d")[0]
           | head_set(Y, x - R + L, w, "l")[0] | head_set(Y, x + 1 + R - L, w, "r")[0]
           | rect_set(x, y - R + L, x + 1, y + 1 + R - L) | rect_set(x - R + L, y, x + 1 + R - L, y + 1))
    halo(g, pix)
    g.pixels(pix, BLUE)


@icon("label-rotate")
def _(g):
    _tag_at(g)
    _ring_badge(g, 17, 17)


@icon("label-props")
def _(g):
    _tag_at(g)
    n = g.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 8})
    a, b = g.span(16.5, 1), g.span(21, 1)
    sl = rect_set(g.p(6), a[0], g.p(23), a[1]) | rect_set(g.p(6), b[0], g.p(23), b[1])
    kn = (rect_set(g.start(19, n), g.start(16.5, n), g.start(19, n) + n, g.start(16.5, n) + n)
          | rect_set(g.start(10.5, n), g.start(21, n), g.start(10.5, n) + n, g.start(21, n) + n))
    halo(g, sl | kn)
    g.pixels(sl - kn, LINE).pixels(kn, BLUE)


@icon("label-mask")
def _(g):
    g.fill(8, 0, 16, 6, BLUE).fill(8, 18, 16, 24, BLUE)
    g.units('<path d="M1 7.5H17L22.5 12L17 16.5H1Z" fill="#eccc78" stroke="#000000"/>' + si._abc(10, 15, 8, "#26292d"))


@icon("scalebar")
def _(g):
    g.box(1, 8, 23, 16, WHITE)
    a, b = g.p(8) + 1, g.p(16) - 1
    w = (g.p(23) - g.p(1) - 2) / 3
    x0 = g.p(1) + 1
    g.pixels(rect_set(x0, a, round(x0 + w), b) | rect_set(round(x0 + 2 * w), a, g.p(23) - 1, b), "#3a4655")


@icon("temp-layer")
def _(g):
    """Two stacked layers (stepped 2:1 diamonds) and a clock at the lower right."""
    W = g.by({16: 14, 20: 16, 24: 20, 28: 22, 32: 26})
    H = W // 2
    x0 = g.p(0.5)

    def diamond(y0):
        cx, cy = x0 + W / 2, y0 + H / 2
        return {(x, y) for x in range(x0, x0 + W) for y in range(y0, y0 + H)
                if abs(x + .5 - cx) / (W / 2) + abs(y + .5 - cy) / (H / 2) <= 1.0 + .5 / H}
    gap = g.by({16: 3, 20: 4, 24: 5, 28: 5, 32: 6})
    g.shape(diamond(g.p(1) + gap), "#6193c9")
    g.shape(diamond(g.p(1)), PALE_BLUE)
    d = g.by({16: 10, 20: 12, 24: 14, 28: 16, 32: 18})
    X = Y = g.px - 1 - d / 2
    disc = disc_set(X, Y, d)
    halo(g, disc)
    g.pixels(disc_set(X, Y, d - 2), WHITE)
    g.pixels(disc - disc_set(X, Y, d - 2), BLUE)
    c = int(X)  # hands: 1 px, from the centre up and to the right
    g.pixels(rect_set(c - 1, int(Y - d / 2) + 2, c, c) | rect_set(c - 1, c - 1, int(X + d / 2) - 2, c), INK)


# ============================================================================ Shape tools
SHAPE_FILL = si._PALE_GREEN


def _ellipse_set(X0, Y0, X1, Y1):
    cx, cy, rx, ry = (X0 + X1) / 2, (Y0 + Y1) / 2, (X1 - X0) / 2, (Y1 - Y0) / 2
    return {(x, y) for x in range(X0, X1) for y in range(Y0, Y1)
            if ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1 + .6 / min(rx, ry)}


def _oct_set(g):
    a, b = g.p(1.5), g.px - g.p(1.5)
    F = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    s = rect_set(a, a, b, b)
    for corner in ("tr", "br", "tl", "bl"):
        s &= _corner_cut(a, a, b, b, F, corner)
    return s, a, b, F


def _dashed(g, pts):
    g.seg(pts, MID, 1)


def _tool(name):
    def draw(g):
        k = name[len("shape-"):]
        V = lambda x, y: g.vertex(x, y)
        if k.startswith("circle"):
            if k == "circle-2tan":
                g.pixels(rect_set(g.p(2.5), g.p(1), g.p(2.5) + 1, g.p(23)) | rect_set(g.p(1), g.p(21), g.p(23), g.p(21) + 1),
                         BLUE_L)
                d = g.p(21) - g.p(3) + 1
                X = g.p(3) + 1 + (d - 1) / 2 - .5 + .5
                g.shape(disc_set(g.p(21) - d / 2, g.p(21) - d / 2, d), SHAPE_FILL)
                V(18.4, 5.6)
                return
            if k == "circle-3tan":
                g.seg([(12, 1.5), (22.5, 21), (1.5, 21), (12, 1.5)], BLUE_L, 1)
                d = 2 * round(6.2 * g.k)
                g.shape(disc_set(g.c, g.mid(14.6, d), d), SHAPE_FILL)
                return
            d = g.p(21) - g.p(3)
            g.shape(disc_set(g.c, g.c, d), SHAPE_FILL)
            if k == "circle-2p":
                g.hl(12, 3, 21, MID); V(3, 12); V(21, 12)
            elif k == "circle-center":
                g.rect_px(int(g.c), g.span(12, 1)[0], g.p(21), g.span(12, 1)[1], MID); V(12, 12); V(21, 12)
            else:
                V(12, 3); V(4.2, 16.5); V(19.8, 16.5)
        elif k.startswith("ellipse"):
            g.shape(_ellipse_set(g.p(2), g.p(6), g.p(22), g.p(18)), SHAPE_FILL)
            if k == "ellipse-center-2p":
                g.rect_px(int(g.c), g.span(12, 1)[0], g.p(22), g.span(12, 1)[1], MID)
                g.rect_px(g.span(12, 1)[0], g.p(6), g.span(12, 1)[1], int(g.c), MID)
                V(12, 12); V(22, 12); V(12, 6)
            elif k == "ellipse-center-point":
                _dashed(g, [(12, 12), (22, 18)]); V(12, 12); V(22, 18)
            elif k == "ellipse-extent":
                a, b, c, d = g.p(2), g.p(22), g.p(6), g.p(18)
                g.pixels(rect_set(a, c, b, d) - rect_set(a + 1, c + 1, b - 1, d - 1), MID)
                V(2, 6); V(22, 18)
            else:
                _dashed(g, [(4, 12), (12, 6), (20, 12)]); V(4, 12); V(20, 12); V(12, 6)
        elif k.startswith("rect"):
            g.shape(rect_set(g.p(3), g.p(6), g.p(21), g.p(18)), SHAPE_FILL)
            if k == "rect-3p-distance":
                V(3, 18); V(21, 18); V(21, 6)
            elif k == "rect-3p-projected":
                g.vl(14, 6, 18, MID); V(3, 18); V(21, 18); V(14, 6)
            elif k == "rect-center":
                _dashed(g, [(12, 12), (21, 18)]); V(12, 12); V(21, 18)
            else:
                _dashed(g, [(3, 6), (21, 18)]); V(3, 6); V(21, 18)
        else:  # octagons
            o, a, b, F = _oct_set(g)
            g.shape(o, SHAPE_FILL)
            if k == "polygon-2p":
                Vv = g.V
                for x in (a + F - Vv // 2 - 1, b - F - Vv // 2):
                    _vx(g, x, b - Vv)
            elif k == "polygon-center-corner":
                _dashed(g, [(12, 12), (22, 7.5)]); V(12, 12); _vx(g, b - g.V, a + F - g.V // 2 - 1)
            else:
                g.rect_px(int(g.c), g.span(12, 1)[0], b, g.span(12, 1)[1], MID); V(12, 12)
                _vx(g, b - g.V, g.start(12, g.V))
    return draw


for _n in si.SHAPE_TOOLS:
    ICONS[_n] = _tool(_n)

# ============================================================================ Round of 8.12.2026 (user review)
TAG_FILL, TAG_INK = "#eccc78", "#26292d"
GREEN_V = "#3a9a48"
GLASS = "#dbe8f5"
ZOOM_BLUE = "#1f5ea8"
STEEL, GEAR_EDGE = "#c6ccd4", "#66717d"
MAP_GREEN = "#a9cf98"
LAYER_GREEN = "#7db46c"


def _tag_at(g, dx=0, dy=0, fill=TAG_FILL, letters=TAG_INK):
    """The label tag (studio_icons._label_tag) moved by whole units."""
    g.units(f'<path d="M{1 + dx} {1.5 + dy}H{17 + dx}L{21.5 + dx} {8 + dy}L{17 + dx} {14.5 + dy}H{1 + dx}Z" '
            f'fill="{fill}" stroke="#000000"/>' + si._abc(10 + dx, 10.8 + dy, 8, letters))


# ---- gear ---------------------------------------------------------------------
def gear_px(px, corner=None):
    """An eight-toothed gear decided per size, symmetric about both axes and
    both diagonals: a round body, a round hole, four straight teeth on the
    axes and four square blocks on the diagonals, every tooth standing out
    the same number of pixels (the earlier one: diagonal teeth read longer,
    a plus)."""
    c = px // 2
    T = {16: (8, 5.1, 2.1, 2, 2), 20: (10, 6.3, 2.6, 2, 3), 24: (12, 7.6, 3.1, 3, 3),
         28: (14, 9.0, 3.7, 3, 4), 32: (16, 10.2, 4.2, 4, 4)}
    R, rb, rh, half, sq = T[min(T, key=lambda k: abs(k - px))]
    out = set()
    for x in range(px):
        for y in range(px):
            dx, dy = abs(x + .5 - c), abs(y + .5 - c)
            r2 = dx * dx + dy * dy
            if r2 <= rh * rh:
                continue
            body = r2 <= rb * rb
            axis = (dx <= half and dy <= R) or (dy <= half and dx <= R)
            # diagonal tooth: a square block whose outer corner reaches as far
            # past the body as the axis teeth do
            reach = (rb + (R - rb)) / math.sqrt(2) + (corner or .3)
            diag = reach - sq <= dx <= reach and reach - sq <= dy <= reach
            if body or axis or diag:
                out.add((x, y))
    return out


# ---- ring arrows ------------------------------------------------------------
def _ring_centred(g, cw):
    """A ring arrow centred in the square, its head included."""
    n, w = g.ring_n(), g.RING_W
    up = n + 1   # the head stands this far above the ring (wider heads, 10.12.2026)
    d = g.px - 2 - up
    d -= d % 2
    top = (g.px - d + up) // 2
    X = g.px // 2
    return X, top + d // 2, d, g.ring_arrow_px(X, top + d // 2, d, cw, w, n)


@icon("history")
def _(g):
    X, Y, d, pix = _ring_centred(g, False)
    g.pixels(pix, BLUE)
    a = d // 2 - g.RING_W - g.by({16: 2, 20: 2, 24: 2, 28: 3, 32: 3})
    g.pixels(rect_set(X - 1, Y - 1 - a, X, Y) | rect_set(X - 1, Y - 1, X - 1 + a - 1, Y), LETTER_INK)


REFRESH_GAP = 3.6   # px, between a refresh arrow's tail and the other head (user, 10.12.2026: a little more)


@icon("refresh")
def _(g):
    n, w = g.ring_n(), g.RING_W
    # 10.12.2026 (user): heads wider and pointed, more room between each
    # head and the other arrow's tail.
    hw = w + 2 * n + 3   # odd: a 1 px point
    d = g.px - 2 * n - 2
    X = Y = g.px // 2
    ring = peel(disc_set(X, Y, d), w)
    hd, _ = head_set(X + d / 2 - w / 2, Y, hw, "d")
    # the tail runs round until it comes within REFRESH_GAP of the other head
    other = {(2 * X - 1 - x, 2 * Y - 1 - y) for x, y in hd}
    arc = {(x, y) for x, y in ring if y < Y
           and (x >= X or min((x - a) ** 2 + (y - b) ** 2 for a, b in other) >= REFRESH_GAP ** 2)}
    half = arc | hd
    g.pixels(half | {(2 * X - 1 - x, 2 * Y - 1 - y) for x, y in half}, BLUE)


# ---- magnifiers ---------------------------------------------------------------
def _glass(g):
    """The zoom glass (odd diameter: a 1 px line runs through its middle) and handle."""
    d = g.by({16: 11, 20: 13, 24: 15, 28: 19, 32: 21})
    X = Y = g.p(1) + d / 2
    g.shape(disc_set(X, Y, d), GLASS)
    t = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    s0 = int(X + d * .36)
    n2 = g.p(23) - s0 - t + 1
    g.pixels({(s0 + i + j, s0 + i) for i in range(n2) for j in range(t)}, SLATE)
    return X, Y, d


def _glass_arrow(g, left):
    X, Y, d = _glass(g)
    n = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    w, L = 1 + 2 * n, n + 1
    a = int(d / 2) - 2
    row = int(Y)
    x0, x1 = int(X) - a, int(X) + a + 1
    if left:
        hd, _ = head_set(Y, x0 + L, w, "l")
        sh = rect_set(x0 + L, row, x1, row + 1)
    else:
        hd, _ = head_set(Y, x1 - L, w, "r")
        sh = rect_set(x0, row, x1 - L, row + 1)
    g.pixels(hd | sh, ZOOM_BLUE)


icon("zoom-last")(lambda g: _glass_arrow(g, True))
icon("zoom-next")(lambda g: _glass_arrow(g, False))


def _diamond(x0, y0, W, H):
    cx, cy = x0 + W / 2, y0 + H / 2
    return {(x, y) for x in range(x0, x0 + W) for y in range(y0, y0 + H)
            if abs(x + .5 - cx) / (W / 2) + abs(y + .5 - cy) / (H / 2) <= 1.0 + .5 / H}


@icon("zoom-layer")
def _(g):
    X, Y, d = _glass(g)
    W = g.by({16: 7, 20: 9, 24: 11, 28: 13, 32: 15})
    H = (W + 1) // 2
    gap = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    x0, y0 = int(X - W / 2), int(Y - (H + gap) / 2)
    g.shape(_diamond(x0, y0 + gap, W, H), LAYER_GREEN)
    g.shape(_diamond(x0, y0, W, H), YELLOW)


# ---- layouts --------------------------------------------------------------------
@icon("layout-board")
def _(g):
    """Layouts (Layout Manager): one layout page behind another, decided per size."""
    px = g.px
    o = g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 6})
    P = px - 2 - o
    mw = round((P - 4) * .6)
    mh = P - 7
    step = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})

    def page(x0, y0, front):
        g.shape(rect_set(x0, y0, x0 + P, y0 + P), WHITE)
        lx = x0 + 2 + mw + 1
        g.pixels(set().union(*[rect_set(lx, y0 + 2 + i * step, x0 + P - 2, y0 + 3 + i * step) for i in range(3)]), GREY)
        if front:
            g.shape(rect_set(x0 + 2, y0 + 2, x0 + 2 + mw, y0 + 2 + mh), MAP_GREEN)
            g.pixels(rect_set(x0 + 2, y0 + P - 3, x0 + 2 + mw, y0 + P - 2), GREY)
    page(1 + o, 1, False)
    page(1, 1 + o, True)


# ---- selection, lists -----------------------------------------------------------
@icon("deselect")
def _(g):
    g.box(1, 4, 19, 22, SEL)
    x = _x_set(g, 19, 5, 4)
    halo(g, x)
    g.pixels(x, RED)


@icon("list-check")
def _(g):
    def check(y):
        n = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
        vx = g.p(1) + n
        vy = g.span(y, 1)[1] + n // 2          # the tip: one pixel
        pix = {(vx - i, vy - i) for i in range(n + 1)} | {(vx + i, vy - i) for i in range(2 * n + 1)}
        pix |= {(vx - i, vy - i - 1) for i in range(n)} | {(vx + i, vy - i - 1) for i in range(2 * n)}
        g.pixels(pix, GREEN_V)
    _bullets(g, check)


# ---- labels -----------------------------------------------------------------------
@icon("label-props")
def _(g):
    _tag_at(g)
    n = g.by({16: 3, 20: 3, 24: 3, 28: 5, 32: 5})
    for y, kx in ((17.5, 16.5), (21.5, 8.5)):
        a, b = g.span(y, 1)
        g.rect_px(g.p(2), a, g.p(22), b, LINE)
        k0 = g.start(kx, n)
        g.rect_px(k0, a - n // 2, k0 + n, a - n // 2 + n, BLUE)


@icon("label-mask")
def _(g):
    """Mask: the label over a road (blue), the road cut away round the label."""
    _tag_at(g, 0, 4)
    w = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    x0 = g.start(11, w)
    top, bot = g.p(5.5), g.p(18.5)
    g.rect_px(x0, 0, x0 + w, top - 1, BLUE).rect_px(x0, bot + 1, x0 + w, g.px, BLUE)


@icon("label-buffer")
def _(g):
    """Buffer: "abc" with a white halo round the letters, over the map."""
    g.box(1, 3, 23, 21, SAGE)
    halo_txt = si._abc(12, 15.2, 10.5, WHITE).replace(
        'stroke="none"', 'stroke="#ffffff" stroke-width="2.6" data-min="2" stroke-linejoin="round"')
    g.units(halo_txt + si._abc(12, 15.2, 10.5, TAG_INK), letters=True)


@icon("label-callout")
def _(g):
    """Callout: a yellow label whose wedge points down to the feature's dot."""
    X0, Y0, X1, Y1 = g.p(7), g.p(2), g.p(23), g.p(15)
    a, b = g.p(9), g.p(14)
    tx, ty = g.p(5), g.p(19)
    wedge = poly_set([(a, Y1 - 1), (b, Y1 - 1), (tx, ty)])
    g.shape(rect_set(X0, Y0, X1, Y1) | wedge, TAG_FILL)
    g.units(si._abc(15, 11.4, 8, TAG_INK))
    g.dot(4, 20, RED, g.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 6}))


def _pin_px(X, top, d):
    """A map pin decided per pixel, symmetric about the column boundary X
    (d even): the round top half of a disc, then 45 degree sides down to a
    2 px point. No hole."""
    cy = top + d // 2
    pix = {(x, y) for x, y in disc_set(X, cy, d) if y < cy}
    for i in range(d // 2):
        hw = d // 2 - i
        pix |= {(x, cy + i) for x in range(X - hw, X + hw)}
    return pix


@icon("label-placement")
def _(g):
    _tag_at(g)
    d = g.by({16: 6, 20: 8, 24: 8, 28: 10, 32: 12})
    X = int(g.mid(18.5, d))
    pin = _pin_px(X, g.px - 1 - d, d)
    halo(g, pin)
    g.shape(pin, RED)


def _diag_pin(g, tx, ty):
    """The pushpin at 45 degrees, its point at the unit point (tx, ty)
    down left: needle, collar, body, cap."""
    s = math.sqrt(.5)

    def P(u, v):
        return ((tx + (u + v) * s) * g.k, (ty + (-u + v) * s) * g.k)
    outline = [(u * 1.1, v * 1.1) for u, v in ((4, -4), (5.5, -4), (5.5, -2), (9, -2), (9, -3.5), (11, -3.5),
                                               (11, 3.5), (9, 3.5), (9, 2), (5.5, 2), (5.5, 4), (4, 4))]
    body = poly_set([P(u, v) for u, v in outline])
    X, Y = int(tx * g.k), int(ty * g.k)
    n = round(5 * s * g.k)
    needle = {(X + i, Y - 1 - i) for i in range(n)}
    return body, needle


@icon("label-pinned")
def _(g):
    _tag_at(g)
    body, needle = _diag_pin(g, 10.5, 23.5)
    halo(g, body | needle)
    g.pixels(needle, SLATE)
    g.shape(body, RED)


@icon("label-unplaced")
def _(g):
    _tag_at(g, 0, 4, RED, "#ffffff")


# ---- feature tools ------------------------------------------------------------------
@icon("feat-split")
def _(g):
    """Split: two parts either side of a dashed amber cut; the cut 1 px on a
    pixel column, the parts mirrored about it (the whole half a pixel left
    of the middle on even sizes, never the cut off centre)."""
    px = g.px
    lc = px // 2 - 1
    a, gap = g.p(1), g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3})
    top, bot = g.p(3), px - g.p(3)
    g.shape(rect_set(a, top, lc - gap, bot), SAGE)
    g.shape(rect_set(lc + 1 + gap, top, 2 * lc + 1 - a, bot), SAGE)
    y0, y1 = g.p(1), px - g.p(1)
    dash, space = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4}), g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 2})
    L = y1 - y0

    def on(t):
        t = min(t, L - 1 - t)
        return t % (dash + space) < dash
    g.pixels({(lc, y) for y in range(y0, y1) if on(y - y0)}, AMBER)


@icon("feat-scale")
def _(g):
    """Scale: the polygon grown from its old size (dashed) at the lower left,
    a 45 degree arrow out of its corner (head a right triangle at the tip)."""
    px = g.px
    a = g.p(1)
    s = g.p(16) - a
    y1 = px - a
    g.shape(rect_set(a, y1 - s, a + s, y1), SAGE)
    gs = s // 2 + 1
    edge = edge_of(SAGE)
    dash = {(x, y1 - gs) for x in range(a + 1, a + gs) if (x - a) % 3 != 2}
    dash |= {(a + gs - 1, y) for y in range(y1 - gs, y1 - 1) if (y1 - 1 - y) % 3 != 2}
    g.pixels(dash, edge)
    tx, ty = px - 1 - a, a
    m = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    head = {(tx - i, ty + j) for i in range(m) for j in range(m) if i + j < m}
    cx, cy = a + s - 1, y1 - s
    shaft = {(tx - k, ty + k) for k in range(1, tx - cx + 1)}
    g.pixels(head | shaft, BLUE_L)


@icon("eraser")
def _(g):
    """An eraser at 45 degrees, centred and symmetric about its long axis
    (the line x + y = size - 1): a red body, a pale rubber end at the lower left."""
    px = g.px
    C = (px - 1) / 2
    s = math.sqrt(.5)
    span = (C - .6) / s
    wh = span * .32
    lh = span - wh

    def P(u, v):
        return (C + .5 + (u + v) * s, C + .5 + (-u + v) * s)
    split = -lh * .3
    body = poly_set([P(split, -wh), P(lh, -wh), P(lh, wh), P(split, wh)])
    tip = poly_set([P(-lh, -wh), P(split, -wh), P(split, wh), P(-lh, wh)]) - body
    g.shape(body, RED)
    g.shape(tip, "#f2bdb6")


# ---- pages and arrows redrawn exactly ------------------------------------------------
@icon("file")
def _(g):
    """A page: white, folded corner, a blue title and three grey lines."""
    _page(g, 4, 20)
    g.hl(7.5, 7, 12, BLUE_L, g.by({16: 1, 20: 1, 24: 2, 28: 2, 32: 2}))
    for y, x1 in ((12, 17), (15.5, 17), (19, 14)):
        g.hl(y, 7, x1, GREY)


@icon("arrows-up-right")
def _(g):
    """A 45 degree arrow, symmetric about its axis: a straight shaft of one
    width all the way, a head with square legs at the tip."""
    px = g.px
    a = g.by({16: 1, 20: 1, 24: 1, 28: 2, 32: 2})
    tx, ty = px - 1 - a, a
    C = tx + ty
    m = g.by({16: 9, 20: 11, 24: 13, 28: 15, 32: 17})
    s = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    head = {(tx - i, ty + j) for i in range(m) for j in range(m) if i + j < m}
    lo = a - (px - 1 - a)
    shaft = {(x, y) for x in range(px) for y in range(px) if abs(x + y - C) <= s and lo <= x - y <= tx - ty}
    # 10.12.2026 (user: pointed heads): the shaft's square end no longer pokes past the tip corner
    shaft = {(x, y) for x, y in shaft if x <= tx and y >= ty}
    g.shape(head | shaft, BLUE)


# ---- group of layers (alternative to box-multiple, not mapped yet) ------------------
@icon("group-layers")
def _(g):
    """A group: a frame holding a stack of three layers (blue, green, yellow on top)."""
    px = g.px
    g.shape(rect_set(1, 1, px - 1, px - 1), "#e6eef6")
    W = px - 6
    W -= 1 - W % 2
    H = (W + 1) // 2
    gap = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    x0 = (px - W) // 2
    y0 = (px - (H + 2 * gap)) // 2
    for i, col in ((2, "#6193c9"), (1, LAYER_GREEN), (0, YELLOW)):
        g.shape(_diamond(x0, y0 + i * gap, W, H), col)


SPEC_OWN = {"link+down": "link_down", "link+out": "link_out"}


def svg(name, px, mode="light"):
    g = G(px)
    ICONS[name](g)
    s = g.svg()
    if mode == "dark":
        s = s.replace(LETTER_INK, si.THEME_INK["dark"])
        for light, dark in DARK_SWAP.items():
            s = s.replace(light, dark)
    return aa_split(s, px)


# ==== worker 1 start ====
# Worker 1 (8.12.2026): globes, web services, maps, landscapes, house,
# computer, chip: redrawn pixel by pixel (no pale double bands).
import re as _w1_re

_W1_TEXT = _w1_re.compile(r"<text\b.*?</text>", _w1_re.S)
# Colours as written here pass studio_sharp.palette and studio_pro.soften
# (one fixed palette); each is the input that gives the shade in the comment.
_W1_OUT = {
    "#2d5c91": "#0006a8", "#3b79bf": "#0006e4", "#6698d0": "#242afc", "#94b6de": "#6066fc", "#bdd2eb": "#9ca2fc",
    "#dfeaf5": "#d2d8fc", "#204064": "#00060c",
    "#91592d": "#664e42", "#643d20": "#0c0600", "#458738": "#00a800", "#305d27": "#000600", "#509c40": "#00e400",
    "#6cbc5c": "#24fc24", "#92cd86": "#60fc60", "#b5ddad": "#9cfc9c",
    "#6739a4": "#0000e4", "#3e2262": "#000006", "#59318e": "#0000a8", "#226260": "#000606",
    "#404751": "#060606", "#596571": "#484860", "#758292": "#606084", "#96a0ad": "#7e7ea2", "#b7bec6": "#a2a2ba",
    "#d6d9df": "#c6c6d2", "#eff0f2": "#e4e4ea",
    "#8f352f": "#664242", "#a63e37": "#8a5a5a", "#c75a52": "#a87878", "#632521": "#060000",
    "#a67b19": "#606642", "#bf8f1d": "#7e8a5a", "#e0ae38": "#9ca878", "#e8c36b": "#bac09c", "#f0d69a": "#d2d8c0",
    "#725511": "#060600", "#d6a37d": "#c0a89c", "#a86735": "#8a665a",
}


def _w1(shade):
    """The input colour that the palette turns into `shade`."""
    return _W1_OUT[shade]


_W1_CRS_FILL, _W1_CRS_EDGE, _W1_CRS_LINE = _w1("#6698d0"), _w1("#2d5c91"), _w1("#bdd2eb")
_W1_GLOBE, _W1_GLOBE_EDGE, _W1_GLOBE_GRID = _w1("#94b6de"), _w1("#3b79bf"), _w1("#6698d0")
_W1_TAGS = {"orange": ("#91592d", "#643d20"), "green": ("#458738", "#305d27"), "purple": ("#6739a4", "#3e2262"),
            "teal": ("#226260", "#204064"), "blue": ("#2d5c91", "#204064")}


def _w1_letters(svg):
    """Only the <text> parts of a drawing (its letters)."""
    return "".join(_W1_TEXT.findall(svg))


def _w1_lens(cx, cy, r, rx):
    """The 1 px meridian lens (two arcs pole to pole) round the point (cx, cy),
    r from the centre to the poles, rx wide each side at the equator."""
    a = (r * r + rx * rx) / (2 * rx)
    off = a - rx
    reg = {(x, y) for x in range(int(cx - r) - 2, int(cx + r) + 3) for y in range(int(cy - r) - 2, int(cy + r) + 3)
           if (x + .5 - (cx - off)) ** 2 + (y + .5 - cy) ** 2 <= a * a + .05
           and (x + .5 - (cx + off)) ** 2 + (y + .5 - cy) ** 2 <= a * a + .05}
    return peel(reg, 1)


def _w1_globe(g, X0, Y0, D, fill, line, edge=None, parallels=(), lens=0.0, meridian=False, clip=None):
    """A globe D px wide from the px point (X0, Y0): its body, then 1 px lines
    inside it: rows `parallels` (offsets from the middle row, as shares of the
    radius), a meridian lens `lens` of the radius wide, the central meridian."""
    cx, cy = X0 + D / 2, Y0 + D / 2
    disc = disc_set(cx, cy, D)
    first = g.step + 1
    g.shape(disc, fill, edge)
    inner = disc - peel(disc, 1)
    r = (D - 1) / 2
    lines = set()
    for share in parallels:
        row = int(cy - .5 + (round(share * r) if D % 2 else math.copysign(math.floor(abs(share * r)) + .5, share)))
        lines |= {(x, y) for x, y in inner if y == row}
    oval = set()
    if lens:
        half = max(1, round(lens * D / 2))
        oval = _w1_lens(cx, cy, D / 2, half) & inner
        if clip is not None:
            oval = {p for p in oval if clip(p)}
    if meridian:
        lines |= {(x, y) for x, y in inner if x == int(cx)}
    if clip is not None:
        lines = {p for p in lines if clip(p)}
    if oval - lines:
        g.pixels(oval - lines, line)
    g.pixels(lines, line)
    if oval:
        g.curves_in(inner, first, [(oval - lines, cx, cy, half, D / 2 - .5, False)])
    return disc


@icon("world-latitude")
def _(g):
    D = g.px - 3 if g.px % 2 == 0 else g.px - 2
    _w1_globe(g, 1, 1, D, _W1_CRS_FILL, _W1_CRS_LINE, _W1_CRS_EDGE, parallels=(-.5, 0, .5), lens=.55, meridian=True)


@icon("world")
def _(g):
    D = g.px - 3 if g.px % 2 == 0 else g.px - 2
    _w1_globe(g, 1, 1, D, _W1_GLOBE, _W1_GLOBE_EDGE, _w1("#2d5c91"), parallels=(-.4, .4), lens=.33)


def _w1_tag(g, top, colour, x0=0, x1=None, bottom=None):
    """A type tag: its colour's fill and darker edge (fill, edge as shades)."""
    x1 = g.px if x1 is None else x1
    bottom = g.p(23.5) if bottom is None else bottom
    g.shape(rect_set(x0, top, x1, bottom), _w1(colour[0]), _w1(colour[1]))


def _w1_globe_tag(label, colour):
    def draw(g):
        px = g.px
        D = g.by({16: 12, 20: 14, 24: 16, 28: 20, 32: 22})
        top = g.p(9)
        _w1_globe(g, (px - D) // 2, 0, D, _W1_GLOBE, _W1_GLOBE_GRID, _W1_GLOBE_EDGE, lens=.5,
                  clip=lambda p: p[1] < top)
        _w1_tag(g, top, _W1_TAGS[colour])
        g.units(_w1_letters(si._store_tag(label, si.TYPE_COLOURS[colour], px)))
    return draw


for _w1_name, _w1_label, _w1_colour in (("web-wms", "WMS", "orange"), ("web-wfs", "WFS", "green"),
                                        ("web-wcs", "WCS", "purple"), ("web-afs", "AFS", "teal"),
                                        ("web-ams", "AMS", "blue")):
    icon(_w1_name)(_w1_globe_tag(_w1_label, _w1_colour))


@icon("html")
def _(g):
    X0, X1, Y0 = g.p(3.5), g.p(20.5), 0
    F = g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 5})
    top = g.p(9)
    page = _corner_cut(X0, Y0, X1, top + 2, F, "tr")
    g.shape(page, WHITE, _w1("#758292"))
    flap = {(x, y) for x in range(X1 - F, X1) for y in range(Y0, Y0 + F) if (x - (X1 - F)) <= (y - Y0)}
    g.shape(flap, _w1("#d6d9df"), _w1("#758292"))
    _w1_tag(g, top, _W1_TAGS["orange"])
    g.units(_w1_letters(si._store_tag("HTML", si.TYPE_COLOURS["orange"], g.px)))


@icon("browser-www", "world-www")
def _(g):
    X0, X1, Y0, Y1 = g.p(1.5), g.p(22.5), g.p(2.5), g.p(21.5)
    g.shape(rect_set(X0, Y0, X1, Y1), WHITE, _w1("#758292"))
    tb = g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 5})
    g.shape(rect_set(X0, Y0, X1, Y0 + tb), _W1_GLOBE, _W1_GLOBE_EDGE)
    # round 3 (user): a globe in the window, not the letters "WWW"
    r0, r1 = Y0 + tb, Y1 - 2                 # the white rows under the title bar
    H = r1 - r0 + 1
    D = H - 2
    if (X0 + X1 - D) % 2:
        D -= 1
    _w1_globe(g, (X0 + X1 - D) // 2, r0 + (H - D) // 2, D, _W1_GLOBE, _W1_GLOBE_EDGE, _w1("#2d5c91"),
              parallels=(-.4, .4), lens=.33)


@icon("network")
def _(g):
    px = g.px
    C = (px - 1) // 2
    D = g.by({16: 11, 20: 13, 24: 17, 28: 19, 32: 23})
    bar = px - g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    disc = _w1_globe(g, C - D // 2, 0, D, _W1_GLOBE, _W1_GLOBE_EDGE, _w1("#2d5c91"), parallels=(-.5, 0, .5), lens=.55)
    low = max(y for _, y in disc)
    g.pixels(rect_set(C, low + 1, C + 1, bar), _w1("#2d5c91"))
    g.pixels(rect_set(0, bar, 2 * C + 1, bar + 1), _w1("#404751"))
    n = g.by({16: 3, 20: 3, 24: 5, 28: 5, 32: 5})
    g.shape(rect_set(C - n // 2, bar - n // 2, C + n // 2 + 1, bar + n // 2 + 1), _w1("#509c40"), _w1("#305d27"))
def _w1_edge_in(pix, room):
    """The pixels of `pix` next to (4-neighbour) a pixel of `room` not in it."""
    return {(x, y) for x, y in pix if any((x + dx, y + dy) in room and (x + dx, y + dy) not in pix
                                          for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}


def _w1_peak(cx, top, rows, step=2):
    """A peak: apex on column cx at row `top`, `rows` rows, the sides
    stepping out one column every `step` rows (2: steep, 1: 45 degrees)."""
    return {(x, top + k) for k in range(rows) for x in range(cx - k // step, cx + k // step + 1)}


@icon("sphere")
def _(g):
    D = g.px - 3 if g.px % 2 == 0 else g.px - 2
    cx = cy = 1 + D / 2
    disc = disc_set(cx, cy, D)
    g.shape(disc, _W1_GLOBE, _w1("#2d5c91"))
    inner = disc - peel(disc, 1)
    r = D / 2 - 1
    ry = max(1, round(r * .3))
    ell = {(x, y) for x in range(g.px) for y in range(g.px)
           if ((x + .5 - cx) / r) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1.0}
    rim = peel(ell, 1) & inner
    row = int(cy)
    front = {(x, y) for x, y in rim if y >= row}
    g.pixels(front, _W1_GLOBE_EDGE)
    if g.px >= 24:
        back = {(x, y) for x, y in rim if y < row and (x - int(cx)) % 4 in (0, 1) and (int(cx) - x) % 4 in (0, 3)}
        g.pixels(back, _W1_GLOBE_EDGE)


@icon("compass")
def _(g):
    D = g.px - 1 if g.px % 2 == 0 else g.px
    C = D // 2
    disc = disc_set(C + .5, C + .5, D)
    g.shape(disc, WHITE, _w1("#758292"))
    t = g.by({16: 1, 20: 2, 24: 2, 28: 3, 32: 3})
    ticks = set()
    for k in range(1, t + 1):
        ticks |= {(C, k), (C, D - 1 - k), (k, C), (D - 1 - k, C)}
    g.pixels(ticks, _w1("#758292"))
    L = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    W = g.by({16: 1, 20: 2, 24: 2, 28: 3, 32: 3})
    needle = {(C + i, C + j) for i in range(-L - W, L + W + 1) for j in range(-L - W, L + W + 1)
              if abs(i - j) / 2 / L + abs(i + j) / 2 / W <= 1.0 + 1e-6}
    g.shape(needle, _w1("#c75a52"), _w1("#8f352f"))


def _w1_map(g, X0, Y0, X1, Y1):
    """A folded map: three panels side by side, the middle one higher and
    darker, the fold lines shared 1 px edges."""
    w = (X1 - X0 - 1) // 3
    a, b = X0 + w, X1 - 1 - w
    o = g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3})
    edge = _w1("#458738")
    parts = (rect_set(X0, Y0 + o, a + 1, Y1), rect_set(b, Y0 + o, X1, Y1), rect_set(a, Y0, b + 1, Y1 - o))
    g.shape(parts[0], _w1("#92cd86"), edge)
    g.shape(parts[1], _w1("#92cd86"), edge)
    g.shape(parts[2], _w1("#6cbc5c"), edge)
    return parts[0] | parts[1] | parts[2]


@icon("map")
def _(g):
    X0, Y0, X1, Y1 = g.p(1.5), g.p(1), g.px - g.p(1.5), g.p(23)
    sheet = _w1_map(g, X0, Y0, X1, Y1)
    # a river across it: a 45 degree zigzag
    inner = sheet - _w1_edge_in(sheet, rect_set(-1, -1, g.px + 1, g.px + 1) - sheet | sheet) - peel(sheet, 1)
    amp = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    mid = (Y0 + Y1) // 2 - amp // 2
    river = set()
    for x in range(X0, X1):
        k = (x - X0) % (2 * amp)
        river.add((x, mid + (amp - abs(k - amp))))
    g.pixels(river & inner, _W1_GLOBE_EDGE)


def _w1_pin(g, cx, top, d, under=None):
    """A map pin: a disc d px wide on column cx (its middle) with a point
    below it (45 degree sides), a white dot in it."""
    head = disc_set(cx + .5, top + d / 2, d)
    low = max(y for _, y in head)
    r = d // 2
    point = {(x, low - r // 2 + k) for k in range(r + 1) for x in range(cx - (r - k), cx + (r - k) + 1)}
    pin = head | point
    if under is not None:
        g.pixels((dilate(pin) - pin) & under, HALO)
    g.shape(pin, _w1("#c75a52"), _w1("#8f352f"))
    n = 1 if d < 9 else 2
    c0 = cx - (n - 1) // 2
    g.pixels(rect_set(c0, int(top + d / 2 - n / 2), c0 + n, int(top + d / 2 - n / 2) + n), WHITE)


@icon("map-2")
def _(g):
    px = g.px
    under = _w1_map(g, 0, g.p(1), g.p(20), g.p(19))
    d = g.by({16: 7, 20: 9, 24: 9, 28: 11, 32: 11})
    _w1_pin(g, px - 1 - d // 2, px - 1 - d - d // 2 + 1, d, under)


@icon("mountain")
def _(g):
    H = g.px - 3 if g.px % 2 == 0 else g.px - 2
    C = 1 + H // 2
    top = g.px - 2 - H
    peak = _w1_peak(C, top + 1, H)
    g.shape(peak, _w1("#92cd86"), _w1("#458738"))
    # the snow line: a zigzag (45 degree) across the upper half
    ys = top + 1 + int(H * .45)
    amp = g.by({16: 1, 20: 1, 24: 2, 28: 2, 32: 3})
    inner = peak - peel(peak, 1)
    line = set()
    for x in range(C - H, C + H + 1):
        k = abs(x - C) % (2 * amp)
        y = ys + (amp - abs(k - amp))
        if (x, y) in inner:
            line.add((x, y))
    g.pixels(line, _w1("#458738"))


@icon("hillshade")
def _(g):
    px = g.px
    H = px - 3
    C = px - 2 - H // 2
    top = px - 1 - H
    peak = _w1_peak(C, top, H)
    left = {(x, y) for x, y in peak if x < C}
    right = {(x, y) for x, y in peak if x > C}
    g.shape(left, _w1("#f0d69a"), _w1("#a67b19"))
    g.shape(right, _w1("#758292"), _w1("#404751"))
    g.pixels({(x, y) for x, y in peak if x == C}, _w1("#404751"))
    d = g.by({16: 4, 20: 6, 24: 6, 28: 8, 32: 8})
    sun = disc_set(d / 2, d / 2, d)
    g.shape(sun, _w1("#e0ae38"), _w1("#a67b19"))


@icon("pyramid")
def _(g):
    W = g.px - 3 if g.px % 2 == 0 else g.px - 2
    C = 1 + W // 2
    hw = W // 2
    up = round(hw * 1.4) + 1                     # the upper faces: steep
    low = max(2, (hw + 1) // 2)                  # the lower faces: shallow
    top = (g.px - (up + low)) // 2
    rows = {top + k: round(k * hw / (up - 1)) for k in range(up)}
    lows = [round(hw * (1 - k / low)) for k in range(1, low + 1)]
    lows[-1] = 1 if len(lows) > 1 and lows[-2] > 1 else lows[-1]   # no lone tip pixel
    for k, h in enumerate(lows, 1):
        rows[top + up - 1 + k] = h
    body = {(x, y) for y, h in rows.items() for x in range(C - h, C + h + 1) if y < g.px}
    edge = _w1("#a67b19")
    g.shape(body, _w1("#e8c36b"), edge)
    g.pixels({(x, y) for x, y in body if x == C}, edge)


@icon("navigation-north")
def _(g):
    px = g.px
    C = (px - 1) // 2
    ink = LETTER_INK   # the theme's ink (light on dark themes)
    hn = g.by({16: 6, 20: 7, 24: 9, 28: 10, 32: 12})
    wn = g.by({16: 4, 20: 5, 24: 5, 28: 6, 32: 7})
    x0, y0 = C - (wn - 1) // 2, g.p(1)
    n = set(rect_set(x0, y0, x0 + 1, y0 + hn)) | set(rect_set(x0 + wn - 1, y0, x0 + wn, y0 + hn))
    for y in range(hn):
        n.add((x0 + round(y * (wn - 1) / (hn - 1)), y0 + y))
    g.pixels(n, ink)
    # round 3 (user: "clearer, more like the first version"): a solid red
    # arrowhead, 1 px apex, sides 2 rows a column, a shallow V notch in its base
    h = g.by({16: 8, 20: 9, 24: 11, 28: 12, 32: 14})
    nt = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 3})
    bottom = px - 1 - (px >= 24)
    top = bottom - h + 1
    arrow = set()
    for k in range(h):
        half = k // 2
        cut = k - (h - nt)          # the notch: 1 px at its top row, 2 more each row down
        arrow |= {(x, top + k) for x in range(C - half, C + half + 1) if cut < 0 or abs(x - C) > cut}
    g.shape(arrow, _w1("#c75a52"), _w1("#8f352f"))


@icon("photo")
def _(g):
    px = g.px
    X0, X1 = 0 if px < 20 else 1, px - (0 if px < 20 else 1)
    Y0, Y1 = g.p(3), g.p(21)
    if px < 20:
        Y0, Y1 = Y0 - 1, Y1 + 1
    frame = rect_set(X0, Y0, X1, Y1)
    g.shape(frame, _w1("#dfeaf5"), _w1("#758292"))
    room = frame - peel(frame, 1)
    floor = Y1 - 2
    grey = _w1_peak(X0 + round((X1 - X0) * .68), Y0 + round((Y1 - Y0) * .35), px, 1) & room
    green = _w1_peak(X0 + round((X1 - X0) * .33), Y0 + round((Y1 - Y0) * .45), px, 1) & room
    grey -= green
    for part, fill, edge in ((grey, "#b7bec6", "#596571"), (green, "#6cbc5c", "#458738")):
        e = _w1_edge_in(part, room) - {(x, y) for x, y in part if y == floor and False}
        g.pixels(part - e, _w1(fill)).pixels(e, _w1(edge))
    d = g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 6})
    sx, sy = X1 - 2 - d - (1 if px >= 24 else 0), Y0 + 2 + (1 if px >= 24 else 0)
    sun = disc_set(sx + d / 2, sy + d / 2, d)
    g.pixels(sun, _w1("#e0ae38"))


@icon("home")
def _(g):
    px = g.px
    W = px - 1
    C = W // 2
    R = g.by({16: 6, 20: 7, 24: 9, 28: 10, 32: 12})
    top = g.by({16: 1, 20: 1, 24: 1, 28: 1, 32: 2})
    roof = {(x, top + k) for k in range(R) for x in range(C - int(k * C / (R - 1) + 1e-6), C + int(k * C / (R - 1) + 1e-6) + 1)}
    e = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    wall = rect_set(e, top + R - 1, W - e, px - 1)
    g.shape(wall, WHITE, _w1("#758292"))
    g.shape(roof, _w1("#c75a52"), _w1("#8f352f"))
    dw = g.by({16: 3, 20: 3, 24: 5, 28: 5, 32: 5})
    dh = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    g.shape(rect_set(C - dw // 2, px - 1 - dh, C + dw // 2 + 1, px - 1), _w1("#96a0ad"), _w1("#596571"))


@icon("system")
def _(g):
    px = g.px
    c = px // 2
    X0, X1, Y0, Y1 = 1, px - 1, g.p(2), g.p(17)
    b = g.by({16: 2, 20: 2, 24: 2, 28: 3, 32: 3})
    g.pixels(rect_set(X0, Y0, X1, Y1), _w1("#404751"))
    g.pixels(rect_set(X0 + b, Y0 + b, X1 - b, Y1 - b), _w1("#94b6de"))
    n = g.by({16: 1, 20: 1, 24: 2, 28: 2, 32: 2})      # half the neck
    base = px - 1 - (1 if px >= 24 else 0)
    neck = set()
    for k, y in enumerate(range(Y1, base)):
        h = n + (k // 2 if px >= 24 else 0)
        neck |= {(x, y) for x in range(c - h, c + h)}
    g.pixels(neck, _w1("#96a0ad"))
    bw = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    g.pixels(rect_set(c - bw, base, c + bw, base + 1), _w1("#404751"))


@icon("cpu")
def _(g):
    px = g.px
    c = px // 2
    s = g.by({16: 7, 20: 6, 24: 8, 28: 9, 32: 11})    # half the body
    if px < 20:
        s = 7
    body = rect_set(c - s, c - s, c + s, c + s)
    g.shape(body, _w1("#d6d9df"), _w1("#758292"))
    d = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    g.shape(rect_set(c - d, c - d, c + d, c + d), _w1("#6698d0"), _w1("#2d5c91"))
    if px >= 20:
        gap = g.by({20: 2, 24: 3, 28: 3, 32: 4})
        pins = set()
        for p_ in (c - gap - 1, c + gap):
            for k in range(1, c - s + 1):
                pins |= {(p_, c - s - k), (p_, c + s - 1 + k), (c - s - k, p_), (c + s - 1 + k, p_)}
        g.pixels({(x, y) for x, y in pins if 0 <= x < px and 0 <= y < px and (x, y) not in body}, _w1("#758292"))


# ==== worker 1 end ====


# ==== worker 2 start ====
# ---- worker 2 (8.12.2026): databases, files, type tags, clouds, floppies,
# clipboard, printer, books, logout redrawn pixel by pixel (they kept pale
# double bands: lighter rings inside outlines, mixed rims, 2 px outlines).
import re as _w2_re

_w2_DB, _w2_DB_LID = "#6193c9", "#a0c0e2"          # the wide database
_w2_PLAIN, _w2_PLAIN_LID = "#a3c4eb", "#dbe8f7"    # pale drum behind a type tag
_w2_FOLD = "#dfe4ea"
_w2_PAGE_LINE = "#9aa5b1"


def _w2_cut(X0, Y0, X1, Y1, c, corners=("tl", "tr", "bl", "br")):
    """The rect [X0,X1) x [Y0,Y1) with its corners cut at 45 degrees (c px legs)."""
    out = set()
    for x in range(X0, X1):
        for y in range(Y0, Y1):
            gone = False
            for k in corners:
                a = x - X0 if k[1] == "l" else X1 - 1 - x
                b = y - Y0 if k[0] == "t" else Y1 - 1 - y
                if a + b < c:
                    gone = True
            if not gone:
                out.add((x, y))
    return out


def _w2_arc(X0, X1, y, c):
    """A drum's band: the lower half of its lid's outline, its middle on row y."""
    pix = {(x, y) for x in range(X0 + c, X1 - c)}
    for i in range(1, c):
        pix |= {(X0 + i, y - (c - i)), (X1 - 1 - i, y - (c - i))}
    return pix


def _w2_drum(g, X0, X1, Y0, Y1, c, H, body, lid, bands=()):
    """A drum: body with cut corners, a lid H px high, bands (middle rows)."""
    e = edge_of(body)
    g.shape(_w2_cut(X0, Y0, X1, Y1, c), body)
    g.shape(_w2_cut(X0, Y0, X1, Y0 + H, c), lid, edge=e)
    for y in bands:
        g.pixels(_w2_arc(X0, X1, y, c), e)


def _w2_flat(g):
    """Mark the last body's fill as a flat tag (letters centred on it, no shadow)."""
    g.out[-2] = g.out[-2].replace("/>", ' data-flat="1"/>')


def _w2_letters(g, label, colour, top, bottom, pad=1):
    """Only the letters of a type tag (Inter, white) on the 24 unit grid,
    as large as fits inside the tag [2, px-2) x [top+1, bottom-1) with
    `pad` px clear round them."""
    px, u = g.px, 24 / g.px
    width = (px - 4 - 2 * pad) * u
    inner = bottom - top - 2 - 2 * pad
    font_max = min(si.STORE_FONT_MAX, inner / .727 * u)
    band = si._tag_band(label, colour, px, top * u, (bottom - top) * u, (u, (px - 1) * u), width, font_max,
                        si.STORE_LETTER_GAP)
    letters = _w2_re.sub(r"<rect\b[^>]*/>", "", band)
    # Bold below 24 px: SemiBold stems came out 1 px and faint there.
    return letters.replace('font-weight="600"', 'font-weight="700"') if px < 24 else letters


def _w2_tag(g, label, colour):
    """A type tag across the lower part of the square, its name in white."""
    px = g.px
    top = g.p(9)
    g.shape(rect_set(1, top, px - 1, px - 1), si._tag_colour(colour))   # square corners (round 3, user)
    _w2_flat(g)
    g.units(_w2_letters(g, label, colour, top, px - 1, 0 if px < 24 else 1))


def _w2_db_tag(label, colour):
    def draw(g):
        px = g.px
        X0, X1 = g.p(3.5), px - g.p(3.5)
        c = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
        H = 2 * c + 1
        _w2_drum(g, X0, X1, 1, g.p(9) + c + 1, c, H, _w2_PLAIN, _w2_PLAIN_LID)
        _w2_tag(g, label, colour)
    return draw


for _w2_name, _w2_label, _w2_col in (("db-postgres", "PG", "blue"), ("db-oracle", "ORA", "red"),
                                    ("db-mssql", "MS", "orange"), ("db-hana", "HANA", "teal"),
                                    ("db-spatialite", "LITE", "green"), ("sql", "SQL", "purple"),
                                    ("sql-raised", "SQL", "purple")):
    icon(_w2_name)(_w2_db_tag(_w2_label, si.TYPE_COLOURS[_w2_col]))


def _w2_tag_page(g, F=None):
    """A white page with its fold, its top above a type tag."""
    px = g.px
    X0, X1 = g.p(3.5), px - g.p(3.5)
    F = F or g.by({16: 3, 20: 4, 24: 5, 28: 5, 32: 6})
    Y1 = g.p(9) + 2
    g.shape(_corner_cut(X0, 1, X1, Y1, F, "tr"), WHITE)
    flap = {(x, y) for x in range(X1 - F, X1) for y in range(1, 1 + F) if (x - (X1 - F)) <= (y - 1)}
    g.shape(flap, _w2_FOLD)
    return X0, X1


def _w2_page_tag(label, colour):
    def draw(g):
        _w2_tag_page(g)
        _w2_tag(g, label, colour)
    return draw


for _w2_name, _w2_label, _w2_col in (("file-type-pdf", "PDF", "red"), ("file-type-csv", "CSV", "green"),
                                    ("file-type-svg", "SVG", "orange"), ("file-code", "&lt;/&gt;", "blue"),
                                    ("shp-raised", "SHP", "teal")):
    icon(_w2_name)(_w2_page_tag(_w2_label, si.TYPE_COLOURS[_w2_col]))


@icon("file-zip")
def _(g):
    """A page with a zipper down its middle above an amber ZIP tag."""
    _w2_tag_page(g)
    cx = g.px // 2
    for i, y in enumerate(range(2, g.p(9))):
        g.pixels({(cx - 1 + i % 2, y)}, SLATE)
    _w2_tag(g, "ZIP", "#b07a2a")


@icon("database")
def _(g):
    """A wide blue drum, a lighter lid, two bands."""
    px = g.px
    c = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    H = 2 * c + 1
    Y0, Y1 = 1, px - 1
    lid = Y0 + H - 1
    bottom = Y1 - 1
    step = (bottom - lid) / 3
    _w2_drum(g, 1, px - 1, Y0, Y1, c, H, _w2_DB, _w2_DB_LID,
             (lid + round(step), lid + round(2 * step)))


# ---- block arrows over a page, a drum, a door, a cloud ------------------------
_w2_S = {16: 3, 20: 4, 24: 5, 28: 6, 32: 6}      # shaft (px), same parity as the head
_w2_W = {16: 9, 20: 10, 24: 13, 28: 14, 32: 16}  # head width (px)


def _w2_harrow(g, tail, tip, cy, col, s=None, w=None):
    """A solid horizontal arrow from px tail to px tip (exclusive edge when
    pointing right), centred on unit row cy; haloed, filled, 1 px edge."""
    s, w = s or g.by(_w2_S), w or g.by(_w2_W)
    c = g.start(cy, w) + w / 2
    L = (w + 1) // 2
    s, a = odd_axis(s, c)
    if tip > tail:
        base = tip - L
        hd = head_set(c, base, w, "r")[0]
        pix = hd | rect_set(tail, a, base, a + s)
    else:
        base = tip + L
        hd = head_set(c, base, w, "l")[0]
        pix = hd | rect_set(base, a, tail, a + s)
    halo(g, pix)
    return g.shape(pix, col)


def _w2_varrow(g, tail, tip, col, s, w):
    """A solid vertical arrow on the square's middle column pair."""
    c = g.px / 2
    L = (w + 1) // 2
    s, a = odd_axis(s, c)
    if tip > tail:
        base = tip - L
        pix = head_set(c, base, w, "d")[0] | rect_set(a, tail, a + s, base)
    else:
        base = tip + L
        pix = head_set(c, base, w, "u")[0] | rect_set(a, base, a + s, tail)
    halo(g, pix)
    return g.shape(pix, col)


def _w2_lined_page(g):
    """studio_pixel's page: white, folded, three grey text lines."""
    X0, X1 = _page(g, 2.5, 15.5)
    for y, x1 in ((9.5, 10), (13, 9), (16.5, 10)):
        g.hl(y, 5, x1, _w2_PAGE_LINE)


def _w2_small_drum(g):
    px = g.px
    c = g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3})
    _w2_drum(g, g.p(1.5), g.p(14.5), 1, px - 1, c, 2 * c + 2, PALE_BLUE, _w2_PLAIN_LID)


@icon("file-export")
def _(g):
    _w2_lined_page(g)
    _w2_harrow(g, g.p(9.5), g.px - 1, 15.5, GREEN)


@icon("file-import")
def _(g):
    _w2_lined_page(g)
    _w2_harrow(g, g.px - 1, g.p(9.5), 15.5, BLUE)


@icon("database-export")
def _(g):
    _w2_small_drum(g)
    _w2_harrow(g, g.p(9.5), g.px - 1, 15.5, GREEN)


@icon("database-import")
def _(g):
    _w2_small_drum(g)
    _w2_harrow(g, g.px - 1, g.p(9.5), 15.5, BLUE)


_w2_DOOR, _w2_PANEL, _w2_GOLD = "#c9a27a", "#e2c4a2", "#d3a12a"


@icon("logout")
def _(g):
    """A door (a frame round a lighter panel) and a gold arrow out of it."""
    X0, X1, Y0, Y1 = g.p(1.5), g.p(13.5), 1, g.px - 1
    g.shape(rect_set(X0, Y0, X1, Y1), _w2_DOOR)
    i = g.by({16: 2, 20: 2, 24: 2, 28: 3, 32: 3})
    g.shape(rect_set(X0 + i, Y0 + i, X1 - i, Y1 - i), _w2_PANEL, edge=edge_of(_w2_DOOR))
    _w2_harrow(g, g.p(7.5), g.px - 1, 12, _w2_GOLD)


def _w2_cloud_set(g, base=None):
    """A cloud (round 3, user: the dome did not read as a cloud): a flat base,
    round lobes at both ends standing on it, a big lobe on top left of the
    middle, a shoulder down to the right lobe. `base` is the row under it
    (default: the cloud centred in the square)."""
    px = g.px
    m, b0, dl, top, dr = g.by({16: (1, 13, 6, (7, 6.5, 7), 8), 20: (1, 16, 8, (9, 8.5, 10), 10),
                               24: (1, 19, 10, (10, 9.5, 11), 12), 28: (2, 22, 11, (12, 11, 12), 13),
                               32: (2, 25, 12, (13.5, 12, 14), 15)})
    x0, x1 = m, px - m
    L = (x0 + dl / 2, b0 - dl / 2, dl)
    R = (x1 - dr / 2, b0 - dr / 2, dr)
    pix = disc_set(*L) | disc_set(*R) | disc_set(*top) | rect_set(L[0], min(L[1], R[1]), R[0], b0)
    pix = {(x, y) for x, y in pix if y < b0}
    if base is None:
        ys = [y for _, y in pix]
        dy = (px - 1 - max(ys) - min(ys)) // 2
    else:
        dy = base - b0
    return {(x, y + dy) for x, y in pix}


@icon("cloud")
def _(g):
    g.shape(_w2_cloud_set(g), "#bfd3eb")


def _w2_cloud_arrow(g, down, col):
    g.shape(_w2_cloud_set(g, g.p(17)), PALE_BLUE)
    s, w = g.by({16: 2, 20: 2, 24: 2, 28: 4, 32: 4}), g.by({16: 6, 20: 8, 24: 10, 28: 10, 32: 12})
    top, bottom = g.p(10.5), g.px - 1
    _w2_varrow(g, top, bottom, col, s, w) if down else _w2_varrow(g, bottom, top, col, s, w)


icon("cloud-download")(lambda g: _w2_cloud_arrow(g, True, BLUE))
icon("cloud-upload")(lambda g: _w2_cloud_arrow(g, False, GREEN))


@icon("file-database")
def _(g):
    """A pale blue page with a white database on it."""
    px = g.px
    X0, X1 = g.p(3.5), px - g.p(3.5)
    F = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    g.shape(_corner_cut(X0, 1, X1, px - 1, F, "tr"), PALE_BLUE)
    flap = {(x, y) for x in range(X1 - F, X1) for y in range(1, 1 + F) if (x - (X1 - F)) <= (y - 1)}
    g.shape(flap, _w2_PLAIN_LID)
    c = g.by({16: 1, 20: 1, 24: 2, 28: 2, 32: 2})
    dx = g.p(7)
    dy0, dy1 = g.p(9.5), px - g.p(3.5)
    e = edge_of(PALE_BLUE)
    g.shape(_w2_cut(dx, dy0, px - dx, dy1, c), WHITE, edge=e)
    g.pixels(_w2_arc(dx, px - dx, dy0 + 2 * c + 1, c), e)


# ---- floppies -------------------------------------------------------------------
_w2_FLOPPY, _w2_SHUTTER, _w2_SLOT, _w2_LABEL_RED = "#4a85c8", "#d2d7dd", "#3d4650", "#e05a4f"


@icon("device-floppy")
def _(g):
    """A blue floppy: a grey shutter with its slot, a white label with a red band and lines."""
    px = g.px
    F = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    X0, X1, Y0, Y1 = 1, px - 1, 1, px - 1
    g.shape(_corner_cut(X0, Y0, X1, Y1, F, "tr"), _w2_FLOPPY)
    sx0, sx1 = g.p(6), g.p(17)
    sy1 = g.p(9)
    g.shape(rect_set(sx0, Y0, sx1, sy1), _w2_SHUTTER, edge=edge_of(_w2_FLOPPY))
    slot = g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3})
    g.pixels(rect_set(sx1 - 2 - slot, Y0 + 2, sx1 - 2, sy1 - 1), _w2_SLOT)
    lx0, lx1, ly0 = g.p(4.5), px - g.p(4.5), g.p(12.5)
    g.shape(rect_set(lx0, ly0, lx1, Y1), WHITE, edge=edge_of(_w2_FLOPPY))
    red = g.by({16: 1, 20: 1, 24: 1, 28: 2, 32: 2})
    g.pixels(rect_set(lx0 + 1, ly0 + 1, lx1 - 1, ly0 + 1 + red), _w2_LABEL_RED)
    y = ly0 + 1 + red + 1
    while y < Y1 - 2:
        g.pixels(rect_set(lx0 + 2, y, lx1 - 2, y + 1), SLATE)
        y += 2 if px < 24 else 3


def _w2_floppy_px(g, x0, y0, n, back=False):
    """A small floppy n px square at (x0, y0): white shutter, pale label."""
    pix = _corner_cut(x0, y0, x0 + n, y0 + n, max(1, n // 6), "tr")
    if not back:
        halo(g, pix)
    e = edge_of(BLUE)
    g.shape(pix, BLUE)
    w = n - 2 * max(2, n // 4)
    sx = x0 + (n - w) // 2
    g.shape(rect_set(sx, y0, sx + w - 1, y0 + max(3, n * 4 // 13)), WHITE, edge=e)
    lw = n - 2 * max(1, n // 6)
    lx = x0 + (n - lw) // 2
    g.shape(rect_set(lx, y0 + n - max(3, n * 5 // 13), lx + lw, y0 + n), _w2_FOLD, edge=e)


@icon("floppies")
def _(g):
    px = g.px
    n = g.by({16: 10, 20: 12, 24: 14, 28: 16, 32: 18})
    _w2_floppy_px(g, 1, 1, n, back=True)
    _w2_floppy_px(g, px - 1 - n, px - 1 - n, n)


# ---- clipboard, printer, books ----------------------------------------------------
_w2_WOOD, _w2_CLIP = "#b0723a", "#c6cbd1"


@icon("clipboard")
def _(g):
    """A wooden board, a white sheet with lines (ticks from 24 px), a grey clip."""
    px = g.px
    X0, X1 = g.p(4), px - g.p(4)
    Y0, Y1 = g.p(2.5), px - 1
    g.shape(rect_set(X0, Y0, X1, Y1), _w2_WOOD)
    i = g.by({16: 2, 20: 2, 24: 2, 28: 3, 32: 3})
    PX0, PX1, PY0, PY1 = X0 + i, X1 - i, Y0 + i + 1, Y1 - i
    g.pixels(rect_set(PX0, PY0, PX1, PY1), WHITE)
    cw = g.by({16: 6, 20: 6, 24: 8, 28: 8, 32: 10})
    cx0 = (px - cw) // 2
    halo_pix = rect_set(cx0, 1, cx0 + cw, Y0 + i + 1)
    g.shape(halo_pix, _w2_CLIP)
    ticks = px >= 24
    y = PY0 + (3 if ticks else 2)
    step = 4 if ticks else 2
    while y < PY1 - 1:
        lx = PX0 + 1
        if ticks and y + 2 < PY1 - 2:
            g.pixels({(lx, y), (lx + 1, y + 1), (lx + 2, y), (lx + 3, y - 1)}, GREEN)
            lx += 5
        g.pixels(rect_set(lx, y, PX1 - 1, y + 1), SLATE)
        y += step


_w2_PRINTER = "#c0c6cd"


@icon("printer")
def _(g):
    """A grey printer, a sheet going in at the top, one coming out below."""
    px = g.px
    PX0, PX1 = g.p(6.5), px - g.p(6.5)
    by0, by1 = g.p(8), g.p(17)
    g.shape(rect_set(PX0, 1, PX1, by0 + 1), WHITE)
    g.shape(_w2_cut(1, by0, px - 1, by1, 1), _w2_PRINTER)
    led = g.by({16: 1, 20: 1, 24: 2, 28: 2, 32: 2})
    g.pixels(rect_set(px - 3 - led, by0 + 2, px - 3, by0 + 2 + led), GREEN)
    sy = by1 - 3
    g.pixels(rect_set(3, sy, px - 3, sy + 1), _w2_SLOT)
    g.shape(rect_set(PX0, sy + 1, PX1, px - 1), WHITE)
    for k in range(1, 3 if px >= 20 else 2):
        y = sy + 1 + 2 * k
        if y < px - 2:
            g.pixels(rect_set(PX0 + 2, y, PX1 - 2 - (k - 1) * 2, y + 1), SLATE)


_w2_COVER, _w2_SPINE = "#5c9ade", "#3f7fc4"


@icon("book")
def _(g):
    """A blue book: a darker spine, a white label, white page edges below."""
    px = g.px
    X0, X1, Y0, Y1 = g.p(4.5), px - g.p(4.5), 1, px - 1
    pg = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    sw = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    g.shape(rect_set(X0 + sw - 1, Y1 - pg - 1, X1, Y1), WHITE)
    if pg >= 4:
        g.pixels(rect_set(X0 + sw, Y1 - pg + 1, X1 - 1, Y1 - pg + 2), "#c6ccd3")
    g.shape(rect_set(X0, Y0, X1, Y1 - pg), _w2_COVER)
    g.shape(rect_set(X0, Y0, X0 + sw, Y1), _w2_SPINE)
    lw = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    lx = (X0 + sw + X1 - lw) // 2
    ly = Y0 + g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    g.pixels(rect_set(lx, ly, lx + lw, ly + g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 3})), WHITE)


@icon("book-2")
def _(g):
    """A pale blue book seen from the front: a label line, a page band at the foot."""
    px = g.px
    X0, X1, Y0, Y1 = g.p(4), px - g.p(4), 1, px - 1
    g.shape(rect_set(X0, Y0, X1, Y1), PALE_BLUE)
    e = edge_of(PALE_BLUE)
    g.pixels(rect_set(X0 + 1, Y1 - g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 5}), X1 - 1,
                      Y1 - g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 5}) + 1), e)
    lw = (X1 - X0) // 2
    lw -= (X1 - X0 - lw) % 2
    lx = X0 + (X1 - X0 - lw) // 2
    g.pixels(rect_set(lx, g.p(6), lx + lw, g.p(6) + 1), e)
# ==== worker 2 end ====


# ==== worker 4 start ====
# ---- worker 4: meshes, rasters, polygons with rings, overlays, layer stacks, boxes ----
try:
    from .studio_pxkit import edge_set as _w4_edge
except ImportError:  # imported on its own (tools/)
    from studio_pxkit import edge_set as _w4_edge  # pylint: disable=import-error
# Palette inputs (studio_sharp.palette snaps every colour to its family and
# lightness step; the comment gives the step).
_w4_GREEN, _w4_GREEN_E = "#a2e495", "#4dcc33"        # green .74 / .50
_w4_GREEN_M, _w4_GREEN_D = "#77d864", "#3a9b27"      # green .62 / .38
_w4_BLUE, _w4_BLUE_E = "#95bae4", "#337acc"          # blue .74 / .50
_w4_BLUE_M, _w4_BLUE_D, _w4_BLUE_K = "#649ad8", "#275d9b", "#1b406a"   # blue .62 / .38 / .26
_w4_BLUE_P = "#e7eff9"                               # blue .94
_w4_TEAL, _w4_TEAL_E = "#64d8d4", "#279b97"          # teal .62 / .38
_w4_SL_P, _w4_SL_L, _w4_SL_M, _w4_SL_D = "#d5d8dd", "#949da8", "#737e8c", "#57606b"  # slate .85/.62/.50/.38
_w4_RED, _w4_RED_D = "#d86c64", "#9b2f27"            # red .62 / .38
_w4_AMB_L, _w4_AMB_D = "#e4cd95", "#9b7827"          # amber .74 / .38


def _w4_sq(px, m):
    """The square [m, px - m) of pixels."""
    return rect_set(m, m, px - m, px - m)


def _w4_mesh(g, x0, y0, S):
    """A square mesh cell split by both diagonals into four triangles
    (left blue, top and right green, bottom teal), white 1 px mesh lines."""
    regions = {"t": set(), "r": set(), "b": set(), "l": set()}
    diag = set()
    for u in range(S):
        for v in range(S):
            if u == v or u == S - 1 - v:
                diag.add((x0 + u, y0 + v))
                continue
            k = ("t" if v < S - 1 - u else "r") if v < u else ("l" if v < S - 1 - u else "b")
            regions[k].add((x0 + u, y0 + v))
    cols = {"t": (_w4_GREEN, _w4_GREEN_E), "r": (_w4_GREEN, _w4_GREEN_E),
            "b": (_w4_TEAL, _w4_TEAL_E), "l": (_w4_BLUE, _w4_BLUE_E)}
    outer = _w4_edge(rect_set(x0, y0, x0 + S, y0 + S))
    for k, pix in regions.items():
        fill, edge = cols[k]
        g.pixels(pix - outer, fill).pixels(pix & outer, edge)
    corners = {(x0, y0), (x0 + S - 1, y0), (x0, y0 + S - 1), (x0 + S - 1, y0 + S - 1)}
    g.pixels(diag - corners, WHITE)
    g.pixels({(x0, y0), (x0, y0 + S - 1)}, _w4_BLUE_E).pixels({(x0 + S - 1, y0)}, _w4_GREEN_E)
    g.pixels({(x0 + S - 1, y0 + S - 1)}, _w4_TEAL_E)


@icon("mesh-tin")
def _(g):
    _w4_mesh(g, 1, 1, g.px - 2)


@icon("mesh-edit")
def _(g):
    S = g.by({16: 10, 20: 12, 24: 14, 28: 16, 32: 18})
    _w4_mesh(g, 1, 1, S)
    X, Y = g.p(9), g.p(23)
    w = g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 6})
    n = g.px - 1 - X - w + 1
    body, tip = set(), set()
    for i in range(n):
        for j in range(w):
            (tip if i + j < w else body).add((X + i + j, Y - 1 - i))
    lead = {(x, y) for x, y in tip if (x - X) + (Y - 1 - y) < max(1, w // 2)}
    halo(g, body | tip)
    g.shape(body, AMBER)
    g.pixels(tip - lead, "#f0d7a8").pixels(lead, INK)


def _w4_tri_set(x0, W, top, bottom):
    """An upright triangle, base [x0, x0+W) on row bottom-1, sides stepping
    one column every two rows (clean 2:1 staircases), apex 2 px wide."""
    out = set()
    for y in range(top, bottom):
        half = 1 + (y - top) // 2
        c = x0 + W // 2
        out |= {(x, y) for x in range(max(x0, c - half), min(x0 + W, c + half))}
    return out


@icon("triangles")
def _(g):
    px = g.px
    W = px - 2
    H = min(px - 2, W)
    top = (px - H) // 2
    tri = _w4_tri_set(1, W, top, top + H)
    c = 1 + W // 2
    left = {(x, y) for x, y in tri if x < c - 1}
    right = {(x, y) for x, y in tri if x >= c}
    e = _w4_edge(tri)
    g.pixels(left - e, _w4_GREEN).pixels(right - e, _w4_GREEN_M)
    g.pixels(e, _w4_GREEN_D)
    g.pixels({(c - 1, y) for x, y in tri if x == c - 1} - e, WHITE)


@icon("voronoi")
def _(g):
    px = g.px
    g.shape(_w4_sq(px, 1), _w4_BLUE_P, _w4_SL_L)
    B = _w4_BLUE_M
    oct_pts = [(9, 7), (15, 7), (18, 10), (18, 16), (15, 19), (9, 19), (6, 16), (6, 10), (9, 7)]
    g.seg(oct_pts, B, 1)
    lo, hi = 2, px - 3
    for (xa, ya), (xb, yb) in (((9, 7), (9, 0)), ((18, 10), (24, 10)), ((15, 19), (15, 24)), ((6, 16), (0, 16))):
        x, y = g.p(xa), g.p(ya)
        if xa == xb:
            ys = range(lo, y) if yb < ya else range(y, hi + 1)
            g.pixels({(x, v) for v in ys}, B)
        else:
            xs = range(lo, x) if xb < xa else range(x, hi + 1)
            g.pixels({(u, y) for u in xs}, B)
    n = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    for cx, cy in ((12, 13), (4.5, 5), (19.5, 4.5), (20, 19.5), (4.5, 20)):
        g.sq(cx, cy, n, INK)


@icon("raster-grid")
def _(g):
    px = g.px
    n = 3
    c = g.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 8})
    W = n * c + (n - 1) + 2
    x0 = (px - W) // 2
    g.shape(rect_set(x0, x0, x0 + W, x0 + W), WHITE, _w4_AMB_D)
    ramp = (_w4_BLUE_E, _w4_TEAL, _w4_GREEN_M, _w4_AMB_L, "#cc3d33")
    for i in range(n):
        for j in range(n):
            a, b = x0 + 1 + i * (c + 1), x0 + 1 + j * (c + 1)
            g.pixels(rect_set(a, b, a + c, b + c), ramp[i + j])


@icon("transparency")
def _(g):
    px = g.px
    x0, S = 1, px - 2
    cell = g.by({16: 3, 20: 3, 24: 4, 28: 5, 32: 5})
    chk_w, chk_g, blue, line = set(), set(), set(), set()
    edge_grey, edge_blue = set(), set()
    for u in range(S):
        for v in range(S):
            p = (x0 + u, x0 + v)
            on_edge = u in (0, S - 1) or v in (0, S - 1)
            s = u + v
            if on_edge:
                (edge_blue if s >= S - 1 else edge_grey).add(p)
            elif s == S - 1:
                line.add(p)
            elif s > S - 1:
                blue.add(p)
            else:
                ((chk_g if ((u - 1) // cell + (v - 1) // cell) % 2 else chk_w)).add(p)
    g.pixels(chk_w, WHITE).pixels(chk_g, _w4_SL_P).pixels(blue, _w4_BLUE_M)
    g.pixels(line, _w4_BLUE_K).pixels(edge_grey, _w4_SL_M).pixels(edge_blue, _w4_BLUE_D)


def _w4_frame(g, fill, edge=_w4_SL_M):
    """A full square frame body; returns (x0, x1) of its inside."""
    g.shape(_w4_sq(g.px, 1), fill, edge)
    return 2, g.px - 2


@icon("gamma")
def _(g):
    px = g.px
    a, b = _w4_frame(g, WHITE)
    R = b - a
    region = {(x, y) for x, y in rect_set(a, a, b, b) if (x + .5 - b) ** 2 + (y + .5 - b) ** 2 <= R * R}
    arc = {(x, y) for x, y in region if any((x + dx, y + dy) not in region and a <= x + dx < b and a <= y + dy < b
                                            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    g.pixels(region - arc, _w4_BLUE).pixels(arc, _w4_BLUE_E)
    step = 2 if px < 24 else 3
    dots = {(a + i, b - 1 - i) for i in range(1, R - 1, step)} & (region - arc)
    g.pixels(dots, _w4_BLUE_E)


@icon("decorations")
def _(g):
    """A map view with its decorations: a north arrow and a scale bar."""
    px = g.px
    y0, y1 = g.p(3), g.p(21)
    g.shape(rect_set(1, y0, px - 1, y1), _w4_BLUE_P, _w4_SL_L)
    w = g.by({16: 6, 20: 6, 24: 8, 28: 8, 32: 10})
    x0 = min(g.p(17) - w // 2, px - 3 - w)
    top = y0 + 2
    head = set()
    H = w
    for i in range(H):
        half = min(w // 2, i // 2 + 1)
        head |= {(x, top + i) for x in range(x0 + w // 2 - half, x0 + w // 2 + half)}
    n = max(1, w // 4)
    notch = {(x, top + H - 1 - j) for j in range(n) for x in range(x0 + w // 2 - (n - j), x0 + w // 2 + (n - j))}
    g.pixels(head - notch, INK)
    h = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    yb = y1 - 2 - h
    xa, xb = 3, g.p(12.5)
    bar = rect_set(xa, yb, xb, yb + h)
    third = (xb - xa) // 3
    mid = rect_set(xa + third, yb + 1, xb - third, yb + h - 1)
    g.pixels(bar - mid, INK).pixels(mid, WHITE)


@icon("georef-run")
def _(g):
    """Start georeferencing: a map grid with two control points, a green play mark."""
    px = g.px
    X1 = g.p(18)
    g.shape(rect_set(1, 1, X1, X1), _w4_BLUE_P, _w4_SL_L)
    a, b = 2, X1 - 1
    c = round((b - a - 2) / 3)
    lines = (a + c, b - 1 - c)
    for x in lines:
        g.pixels({(x, y) for y in range(a, b)}, _w4_BLUE_E)
        g.pixels({(y, x) for y in range(a, b)}, _w4_BLUE_E)
    d = g.by({16: 4, 20: 4, 24: 4, 28: 6, 32: 6})
    for c in lines:
        g.shape(disc_set(c + .5, c + .5, d), _w4_RED, _w4_RED_D)
    w = g.by({16: 9, 20: 11, 24: 13, 28: 15, 32: 17})
    L = (w + 1) // 2
    tri, _ = head_set(px - 1 - w / 2, px - L, w, "r")
    halo(g, tri)
    g.shape(tri, "#4dcc33", _w4_GREEN_D)


# ---- polygons with rings (square polygons, square holes) ---------------------------
_w4_PG, _w4_PG_E = "#a2e495", "#3a9b27"       # polygon green .74 / .38
_w4_HL, _w4_HL_E = "#337acc", "#1b406a"       # highlighted ring blue .50 / .26


def _w4_hole(g, h=None):
    """The centred square hole (its outer size h, even like the icon)."""
    h = h or g.by({16: 6, 20: 6, 24: 8, 28: 10, 32: 10})
    m = (g.px - h) // 2
    return rect_set(m, m, m + h, m + h)


def _w4_band(g, outer, inner, fill, edge, side):
    """A ring band: outer minus inner, its 1 px edge only on `side` ('out' or
    'in'): the other side meets the polygon's own edge."""
    band = outer - inner
    if side == "out":
        e = band & _w4_edge(outer)
    else:
        e = {(x, y) for x, y in band if any((x + dx, y + dy) in inner for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    g.pixels(band - e, fill).pixels(e, edge)


@icon("ring-polygon")
def _(g):
    g.shape(_w4_sq(g.px, 1) - _w4_hole(g), _w4_PG, _w4_PG_E)


@icon("ring-filled")
def _(g):
    hole = _w4_hole(g)
    g.shape(_w4_sq(g.px, 1) - hole, _w4_PG, _w4_PG_E)
    g.shape(hole, "#c9f0c2", _w4_PG_E)


@icon("inverted-polygon")
def _(g):
    h = g.by({16: 8, 20: 10, 24: 12, 28: 14, 32: 16})
    g.shape(_w4_sq(g.px, 1) - _w4_hole(g, h), _w4_BLUE_M, _w4_BLUE_D)


def _w4_rings(g, exterior, interior):
    """A polygon with a hole; its exterior ring and/or interior ring drawn as
    a blue band (the ring the tool works on)."""
    px = g.px
    S = px - 2
    b = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    nb = b * (exterior + interior)
    h = g.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 8})
    gw = max(2, (S - h - 2 * nb) // 2)
    h = S - 2 * (nb + gw)
    outer = _w4_sq(px, 1)
    body_out = _w4_sq(px, 1 + b) if exterior else outer
    hole = _w4_hole(g, h)
    ring_in = _w4_hole(g, h + 2 * b) if interior else hole
    g.shape(body_out - ring_in, _w4_PG, _w4_PG_E)
    if exterior:
        _w4_band(g, outer, body_out, _w4_HL, _w4_HL_E, "out")
    if interior:
        _w4_band(g, ring_in, hole, _w4_HL, _w4_HL_E, "in")


icon("ring-exterior")(lambda g: _w4_rings(g, True, False))
icon("ring-interior")(lambda g: _w4_rings(g, False, True))
icon("ring-all")(lambda g: _w4_rings(g, True, True))


# ---- overlays of two squares ---------------------------------------------------------
_w4_LY, _w4_LY_E, _w4_LY_P = "#95bae4", "#275d9b", "#e7eff9"   # blue .74 / .38 / .94


def _w4_pair(g):
    """Two overlapping squares: A back (upper right), B front (lower left)."""
    px = g.px
    L = g.by({16: 11, 20: 13, 24: 16, 28: 18, 32: 21})
    A = rect_set(px - 1 - L, 1, px - 1, 1 + L)
    B = rect_set(1, px - 1 - L, 1 + L, px - 1)
    return A, B


def _w4_outline(pix):
    return _w4_edge(pix)


@icon("layers-union")
def _(g):
    A, B = _w4_pair(g)
    g.shape(A | B, _w4_LY, _w4_LY_E)


@icon("layers-intersect")
def _(g):
    A, B = _w4_pair(g)
    both = A & B
    g.pixels((A | B) - both, _w4_LY_P).pixels(both, _w4_LY)
    g.pixels(_w4_outline(A) | _w4_outline(B), _w4_LY_E)


@icon("layers-symdiff")
def _(g):
    A, B = _w4_pair(g)
    g.shape(A ^ B, _w4_LY, _w4_LY_E)


@icon("layers-difference")
def _(g):
    A, B = _w4_pair(g)
    g.shape(A - B, _w4_LY, _w4_LY_E)
    ring = _w4_outline(B)
    dash = {(x, y) for x, y in ring if ((x + y) // 2) % 2 == 0}
    g.pixels(dash, _w4_SL_M)


# ---- polygon <-> line ---------------------------------------------------------------
def _w4_convert(g, left_line):
    px = g.px
    y0, y1 = g.p(4), g.p(20)
    w = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    lx0, rx1 = 1, px - 1
    if left_line:
        X = 1 + g.V // 2
        V = g.V
        g.pixels({(X, y) for y in range(y0 + V, y1 - V)}, _w4_BLUE_E)
        g.rect_px(X - V // 2, y0, X - V // 2 + V, y0 + V, WHITE, True)
        g.rect_px(X - V // 2, y1 - V, X - V // 2 + V, y1, WHITE, True)
        g.shape(rect_set(rx1 - w, y0, rx1, y1), _w4_PG, _w4_PG_E)
    else:
        g.shape(rect_set(lx0, y0, lx0 + w, y1), _w4_PG, _w4_PG_E)
        g.pixels(_w4_edge(rect_set(rx1 - w, y0, rx1, y1)), _w4_BLUE_E)
    g.arrow(12, 8.5, 16.5, INK, horizontal=True)


icon("polygon-to-line")(lambda g: _w4_convert(g, False))
icon("line-to-polygon")(lambda g: _w4_convert(g, True))


# ---- drums, stacks, boxes ---------------------------------------------------------------
@icon("layers-source")
def _(g):
    """A data source: a blue drum, its pale lid a flat stadium, one band."""
    px = g.px
    x0, x1 = g.p(4), px - g.p(4)
    lh = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    y0, y1 = 1, px - 1
    F = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    body = _corner_cut(x0, y0 + lh // 2, x1, y1, F, "bl") & _corner_cut(x0, y0 + lh // 2, x1, y1, F, "br")
    f = max(1, F - 1)
    lid = rect_set(x0, y0, x1, y0 + lh)
    for c in ("tl", "tr", "bl", "br"):
        lid &= _corner_cut(x0, y0, x1, y0 + lh, f, c)
    body |= lid
    g.shape(body | lid, _w4_BLUE_M, _w4_BLUE_D)
    g.shape(lid, "#c2d7f0", _w4_BLUE_D)
    yb = y0 + lh + (y1 - y0 - lh) // 2
    g.pixels({(x, yb) for x in range(x0 + 1, x1 - 1)}, _w4_BLUE_D)


def _w4_diamond(x0, y0, W):
    """A flat diamond W px wide (even), W/2 high, sides two columns per row."""
    H = W // 2
    out = set()
    for j in range(H):
        half = 2 * (j + 1) if j < H // 2 else 2 * (H - j)
        c = x0 + W // 2
        out |= {(x, y0 + j) for x in range(c - half, c + half)}
    return out


def _w4_stack(g, cols):
    px = g.px
    W = px - 2 - (px // 2) % 2 * 0
    W -= W % 4
    H = W // 2
    gap = g.by({16: 3, 20: 4, 24: 5, 28: 6, 32: 7})
    y0 = (px - (H + 2 * gap)) // 2
    x0 = (px - W) // 2
    for i, (fill, edge) in enumerate(cols):
        g.shape(_w4_diamond(x0, y0 + (2 - i) * gap, W), fill, edge)


_w4_STACK = (("#649ad8", "#275d9b"), ("#77d864", "#3a9b27"), ("#e4cd95", "#9b7827"))
icon("stack-2", "stack-2-small")(lambda g: _w4_stack(g, _w4_STACK))


def _w4_box(g, x0, y0, W, D, top, left, right, edge, inner=None):
    """An isometric box W px wide (a multiple of 4): top face a flat diamond,
    sides D px high; a 1 px edge round it and along the top face's front."""
    H = W // 2
    c = x0 + W // 2
    topf = _w4_diamond(x0, y0, W)
    sides = set()
    for x in range(x0, x0 + W):
        ys = [y for (xx, y) in topf if xx == x]
        yb = max(ys) if ys else y0 + H // 2
        for y in range(yb + 1, yb + 1 + D):
            sides.add((x, y))
    allp = topf | sides
    e = _w4_edge(allp)
    front = {(x, y) for x, y in topf if (x, y + 1) in sides}
    mid = {(c - 1, y) for x, y in sides if x == c - 1}
    g.pixels({p for p in topf - e}, top)
    g.pixels({(x, y) for x, y in sides - e if x < c}, left)
    g.pixels({(x, y) for x, y in sides - e if x >= c}, right)
    g.pixels(e | front | mid, edge)
    return allp


@icon("box")
def _(g):
    px = g.px
    W = px - 2 - (px - 2) % 4
    D = g.by({16: 6, 20: 8, 24: 10, 28: 12, 32: 14})
    H = W // 2
    x0 = (px - W) // 2
    y0 = (px - (H + D)) // 2
    _w4_box(g, x0, y0, W, D, _w4_LY, _w4_LY, "#649ad8", _w4_LY_E)


@icon("cube")
def _(g):
    px = g.px
    W = px - 2 - (px - 2) % 4
    D = g.by({16: 6, 20: 8, 24: 10, 28: 12, 32: 14})
    x0 = (px - W) // 2
    y0 = (px - (W // 2 + D)) // 2
    _w4_box(g, x0, y0, W, D, "#c2d7f0", "#649ad8", "#337acc", _w4_BLUE_K)


_w4_KRAFT = ("#dbb99f", "#b97846", "#ca9872", "#603e24")   # brown (s .45) .74 top, .50 left, .62 right, .26 edge


@icon("package")
def _(g):
    px = g.px
    W = px - 2 - (px - 2) % 4
    D = g.by({16: 6, 20: 8, 24: 10, 28: 12, 32: 14})
    x0 = (px - W) // 2
    y0 = (px - (W // 2 + D)) // 2
    _w4_box(g, x0, y0, W, D, *_w4_KRAFT)


@icon("packages")
def _(g):
    px = g.px
    W = g.by({16: 8, 20: 8, 24: 12, 28: 12, 32: 16})
    D = W // 2
    tot = W // 2 + D
    yb = px - 2 - tot
    _w4_box(g, px // 2 - W + 1, yb, W, D, *_w4_KRAFT)
    _w4_box(g, px // 2 - 1, yb, W, D, *_w4_KRAFT)
    _w4_box(g, px // 2 - W // 2, yb - tot + W // 4, W, D, *_w4_KRAFT)


@icon("box-multiple")
def _(g):
    A, B = _w4_pair(g)
    g.shape(A, _w4_LY, _w4_LY_E)
    g.shape(B, _w4_LY, _w4_LY_E)


@icon("buffer")
def _(g):
    """A line with its buffer: a band at 45 degrees round a blue line from vertex to vertex."""
    px = g.px
    r = g.by({16: 3, 20: 3, 24: 4, 28: 5, 32: 5})
    m = 1 + r
    a, b = m, px - 1 - m
    band = set()
    for x in range(px):
        for y in range(px):
            u = (x - a) - (b - y)
            s = (x - a) + (b - y)
            if abs(u) <= r and -r <= s <= 2 * (b - a) + r:
                band.add((x, y))
    g.shape(band, _w4_LY, _w4_LY_E)
    V = g.V
    p0, p1 = (a - V // 2, b - V // 2), (b - V // 2, a - V // 2)
    line = {(a + i, b - i) for i in range(b - a + 1)}
    vx = rect_set(p0[0], p0[1], p0[0] + V, p0[1] + V) | rect_set(p1[0], p1[1], p1[0] + V, p1[1] + V)
    g.pixels(line - vx, _w4_BLUE_E)
    g.rect_px(p0[0], p0[1], p0[0] + V, p0[1] + V, WHITE, True)
    g.rect_px(p1[0], p1[1], p1[0] + V, p1[1] + V, WHITE, True)


@icon("layout")
def _(g):
    """A print layout: a page with a map, legend lines and a title line."""
    px = g.px
    g.shape(_w4_sq(px, 1), WHITE, _w4_SL_M)
    mw = round((px - 6) * .6)
    mh = round((px - 6) * .55)
    g.shape(rect_set(3, 3, 3 + mw, 3 + mh), _w4_GREEN, _w4_GREEN_E)
    step = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    lx = 3 + mw + 2
    for i in range(3):
        y = 3 + i * step
        g.pixels({(x, y) for x in range(lx, px - 3)}, _w4_SL_L)
    yb = 3 + mh + g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    for i, x1 in enumerate((px - 4, 3 + mw)):
        y = yb + i * step
        if y < px - 3:
            g.pixels({(x, y) for x in range(3, x1)}, _w4_SL_L)


@icon("selection-top")
def _(g):
    """Move selection to top: a table, its selected (yellow) row right under
    the header, a blue arrow up."""
    px = g.px
    X1 = g.p(16)
    y0, y1 = g.p(4), px - 1
    g.shape(rect_set(1, y0, X1, y1), WHITE, _w4_SL_M)
    rh = g.by({16: 3, 20: 3, 24: 4, 28: 5, 32: 5})
    g.shape(rect_set(1, y0, X1, y0 + rh), _w4_BLUE_M, _w4_BLUE_D)
    g.shape(rect_set(1, y0 + rh - 1, X1, y0 + 2 * rh - 1), "#e4cd95", _w4_AMB_D)
    y = y0 + 2 * rh - 1 + rh - 1
    while y < y1 - 1:
        g.pixels({(x, y) for x in range(2, X1 - 1)}, _w4_SL_P)
        y += rh - 1
    n = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    g.arrow((px - 1.5 - n) / g.k, 23, 1.5, "#275d9b", n=n)


@icon("histogram-cut")
def _(g):
    """A histogram cut at both ends: blue bars, two red cut lines."""
    px = g.px
    n, bw = g.by({16: (5, 2), 20: (6, 2), 24: (7, 2), 28: (7, 3), 32: (7, 3)})
    if px > 32:                      # large ribbon icons: seven bars, only wider (a count never grows)
        n, bw = 7, (px - 3) // 7 - 1
    W = n * (bw + 1) + 1
    x0 = (px - W) // 2
    prof = (.35, .6, .85, 1, .8, .55, .3)[:n] if n == 7 else ((.4, .75, 1, .7, .35) if n == 5 else (.35, .65, .95, 1, .6, .3))
    bottom = px - 1
    Hm = px - 4
    sil, seps = set(), set()
    for i, f in enumerate(prof):
        xa = x0 + i * (bw + 1)
        top = bottom - max(3, round(Hm * f))
        sil |= rect_set(xa, top, xa + bw + 2, bottom)
        if i:
            seps |= {(xa, y) for y in range(top, bottom)}
    e = _w4_edge(sil)
    g.pixels(sil - e - seps, "#95bae4").pixels(e | (seps & sil), "#275d9b")
    for i in (1, n - 1):
        x = x0 + i * (bw + 1)
        g.pixels({(x, y) for y in range(1, bottom)}, "#cc3d33")


@icon("shadow")
def _(g):
    """A shaded ball: a pale grey disc, hatched on its right half."""
    px = g.px
    d = px - 2
    s = disc_set(px / 2, px / 2, d)
    e = _w4_edge(s)
    g.pixels(s - e, "#d5d8dd").pixels(e, _w4_SL_M)
    step = 2 if px < 24 else 3
    c = px // 2
    for y in range(3, px - 3, step):
        row = {(x, y) for x in range(c + 1, px) if (x, y) in s and (x, y) not in e and (x + 1, y) not in e}
        g.pixels(row, _w4_SL_L)
# ==== worker 4 end ====


# ==== worker 5 start ====
# ---- worker 5 (v1.9, 8.12.2026): arrows, chevrons, curved arrows, layout
# distribute / resize, magnifiers, pointer and hand redrawn pixel by pixel.
# Solid arrows are flat bodies (one fill, a 1 px edge in its own darker shade);
# colours are inputs to studio_sharp's palette (exact drawings are recoloured to it).
# ring arrows 2 px; guides and marks 1 px lines.
_w5_BLUE = ("#267ad9", None)     # comes out #3b79bf (studio_sharp palette, then soften)
_w5_AMBER = ("#d9a326", None)    # #bf8f1d
_w5_GREEN = ("#44d926", None)    # #509c40
_w5_BAR = ("#57606b", None)      # slate #596571
# The bar an arrow leaves or meets (arrow-bar-*): slate on light themes, a
# light slate on dark ones (round 3, user: the dark bar vanished on dark themes).
_W5_BAR_LIGHT = ("#57606c", "#3e454f")
DARK_SWAP.update({"#57606c": "#b4bcc6", "#3e454f": "#8994a1"})
_w5_BOX = ("#8ebaeb", None)      # pale blue #94b6de
_w5_GOLD = ("#e2b95a", None)     # #e0ae38
_w5_SIGN = ("#5a9ae2", None)     # #6698d0
_w5_CURSOR = (WHITE, None)
_w5_RED = "#e2635a"              # #c75a52
_w5_DASH = LETTER_INK             # light on dark themes (svg() swaps it)
_w5_FRAME = LETTER_INK


def _w5_m(g):
    """The margin solid arrows keep from the square's edge."""
    return g.by({16: 0, 20: 1, 24: 1, 28: 1, 32: 1})


def _w5_orient(pix, d, px):
    """A pixel set drawn pointing right, turned to point d (r, l, d, u)."""
    if d == "r":
        return set(pix)
    if d == "l":
        return {(px - 1 - x, y) for x, y in pix}
    if d == "d":
        return {(y, x) for x, y in pix}
    return {(y, px - 1 - x) for x, y in pix}


def _w5_arrow(c, a, b, s, w):
    """A solid arrow pointing right: shaft s px and head w px wide (same
    parity), centred on the row coordinate c, from column a to the tip column b."""
    L = (w + 1) // 2
    base = b - L + 1
    s, lo = odd_axis(s, c)   # under the 1 px pointed head (head_set)
    return head_set(c, base, w, "r")[0] | rect_set(a, lo, base, lo + s)


def _w5_double(c, a, b, s, w):
    """_w5_arrow with a head at both ends."""
    L = (w + 1) // 2
    s, lo = odd_axis(s, c)
    return (head_set(c, b - L + 1, w, "r")[0] | head_set(c, a + L, w, "l")[0]
            | rect_set(a + L, lo, b - L + 1, lo + s))


# ---- straight arrows ---------------------------------------------------------------
def _w5_straight(g, d, col):
    px, m = g.px, _w5_m(g)
    w = g.by({16: 14, 20: 16, 24: 20, 28: 22, 32: 26})
    s = g.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 8})    # round 3: shafts a little thinner (user)
    g.shape(_w5_orient(_w5_arrow(px / 2, m, px - 1 - m, s, w), d, px), *col)


icon("arrow-right")(lambda g: _w5_straight(g, "r", _w5_GREEN))
icon("arrow-up")(lambda g: _w5_straight(g, "u", _w5_GREEN))
icon("arrow-left")(lambda g: _w5_straight(g, "l", _w5_AMBER))
icon("arrow-down")(lambda g: _w5_straight(g, "d", _w5_AMBER))


@icon("arrow-narrow-right")
def _(g):
    px, m = g.px, _w5_m(g)
    w = g.by({16: 10, 20: 12, 24: 14, 28: 16, 32: 18})
    s = g.by({16: 4, 20: 4, 24: 4, 28: 4, 32: 4})
    g.shape(_w5_arrow(px / 2, m, px - 1 - m, s, w), *_w5_BLUE)


@icon("arrows-move-horizontal")
def _(g):
    px, m = g.px, _w5_m(g)
    w = g.by({16: 10, 20: 12, 24: 14, 28: 16, 32: 18})
    s = g.by({16: 4, 20: 4, 24: 4, 28: 4, 32: 4})
    g.shape(_w5_double(px / 2, m, px - 1 - m, s, w), *_w5_BLUE)


@icon("arrows-move")
def _(g):
    px = g.px
    m = g.by({16: 0, 20: 0, 24: 1, 28: 1, 32: 1})
    w = g.by({16: 8, 20: 8, 24: 10, 28: 12, 32: 14})
    s = g.by({16: 4, 20: 4, 24: 4, 28: 4, 32: 4})
    h = _w5_double(px / 2, m, px - 1 - m, s, w)
    g.shape(h | _w5_orient(h, "d", px), *_w5_BLUE)


def _w5_search(g, d):
    px, m = g.px, _w5_m(g)
    w = g.by({16: 12, 20: 14, 24: 16, 28: 18, 32: 20})
    s = g.by({16: 4, 20: 6, 24: 6, 28: 8, 32: 8})
    g.shape(_w5_orient(_w5_arrow(px / 2, m, px - 1 - m, s, w), d, px), *_w5_SIGN)


icon("search-prev")(lambda g: _w5_search(g, "u"))
icon("search-next")(lambda g: _w5_search(g, "d"))


@icon("arrows-exchange")
def _(g):
    px, m = g.px, _w5_m(g)
    c = g.by({16: 3.5, 20: 5, 24: 6, 28: 7, 32: 8})
    w = g.by({16: 7, 20: 8, 24: 10, 28: 12, 32: 14})
    s = g.by({16: 3, 20: 4, 24: 4, 28: 4, 32: 4})
    g.shape(_w5_arrow(c, m, px - 1 - m, s, w), *_w5_GREEN)
    g.shape(_w5_orient(_w5_arrow(px - c, m, px - 1 - m, s, w), "l", px), *_w5_AMBER)


# ---- arrows at a bar -----------------------------------------------------------------
def _w5_bar_arrow(g, d, to, col):
    """A slate bar across one side and an arrow pointing d, away from the bar
    or (to) at it, a pixel apart."""
    px, m = g.px, _w5_m(g)
    hb = g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 5})
    e = g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 2})
    w = g.by({16: 12, 20: 14, 24: 18, 28: 20, 32: 22})
    s = g.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 8})
    if to:
        bar = rect_set(px - m - hb, e, px - m, px - e)
        arrow = _w5_arrow(px / 2, m, px - m - hb - 2, s, w)
    else:
        bar = rect_set(m, e, m + hb, px - e)
        arrow = _w5_arrow(px / 2, m + hb + 1, px - 1 - m, s, w)
    g.shape(_w5_orient(bar, d, px), _W5_BAR_LIGHT[0], _W5_BAR_LIGHT[1])   # lighter on dark themes (svg())
    g.shape(_w5_orient(arrow, d, px), *col)


icon("arrow-bar-down")(lambda g: _w5_bar_arrow(g, "d", False, _w5_AMBER))
icon("arrow-bar-up")(lambda g: _w5_bar_arrow(g, "u", False, _w5_GREEN))
icon("arrow-bar-to-left")(lambda g: _w5_bar_arrow(g, "l", True, _w5_AMBER))
icon("arrow-bar-to-up")(lambda g: _w5_bar_arrow(g, "u", True, _w5_GREEN))
icon("arrow-bar-to-down")(lambda g: _w5_bar_arrow(g, "d", True, _w5_AMBER))
icon("arrow-bar-to-right")(lambda g: _w5_bar_arrow(g, "r", True, _w5_GREEN))


def _w5_sort(g, up, col):
    """Three slate bars, short to long, and an arrow beside them."""
    px, m = g.px, _w5_m(g)
    hb = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    gp = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    top = (px - (3 * hb + 2 * gp)) // 2
    lengths = (g.by({16: 3, 20: 4, 24: 5, 28: 6, 32: 7}), g.by({16: 5, 20: 6, 24: 8, 28: 9, 32: 11}),
               g.by({16: 7, 20: 9, 24: 11, 28: 13, 32: 15}))
    for i, L in enumerate(lengths):
        y = top + i * (hb + gp)
        g.shape(rect_set(m, y, m + L, y + hb), *_w5_BAR)
    w = g.by({16: 7, 20: 9, 24: 11, 28: 11, 32: 13})
    s = g.by({16: 3, 20: 3, 24: 5, 28: 5, 32: 5})
    cx = px - m - w / 2
    g.shape(_w5_orient(_w5_arrow(cx, m, px - 1 - m, s, w), "u" if up else "d", px), *col)


icon("sort-ascending")(lambda g: _w5_sort(g, True, _w5_GREEN))
icon("sort-descending")(lambda g: _w5_sort(g, False, _w5_AMBER))


# ---- 45 degree shapes -------------------------------------------------------------------
@icon("arrows-maximize")
def _(g):
    """Four arrows pointing out to the corners: a corner triangle and a 45 degree shaft."""
    px = g.px
    a = g.by({16: 0, 20: 0, 24: 1, 28: 1, 32: 1})
    n = g.by({16: 6, 20: 7, 24: 9, 28: 10, 32: 12})
    h = g.by({16: 1, 20: 1, 24: 1, 28: 1, 32: 1})
    E = 2 * (px // 2 - 2) - 1
    half = px // 2
    q = {(x, y) for x in range(a, half) for y in range(a, half)
         if (x - a) + (y - a) < n or (abs(x - y) <= h and x + y <= E)}
    for fx in (False, True):
        for fy in (False, True):
            g.shape({(px - 1 - x if fx else x, px - 1 - y if fy else y) for x, y in q}, *_w5_BLUE)


def _w5_chev(x0, c, h, t):
    """A chevron pointing left: its apex at column x0, rows c-h .. c+h-1 (c
    whole), each row t px, its arms at 45 degrees."""
    out = set()
    for y in range(int(c - h), int(c + h)):
        d = int(abs(y + 0.5 - c) - 0.5)
        out |= {(x0 + d + i, y) for i in range(t)}
    return out


def _w5_chevron(g, d, col):
    px = g.px
    h = g.by({16: 7, 20: 8, 24: 10, 28: 12, 32: 13})
    t = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    x0 = (px - (h - 1 + t)) // 2
    pix = _w5_chev(x0, px // 2, h, t)
    g.shape(pix if d == "l" else _w5_orient(pix, "l", px), *col)


def _w5_chevrons(g, d, col):
    px = g.px
    h = g.by({16: 6, 20: 8, 24: 9, 28: 11, 32: 12})
    t = g.by({16: 3, 20: 4, 24: 5, 28: 6, 32: 7})
    gap = g.by({16: 2, 20: 2, 24: 2, 28: 2, 32: 3})   # 1 px would touch at the corners
    x0 = (px - (h - 1 + 2 * t + gap)) // 2
    turn = {"l": "r", "r": "l", "d": "u"}[d]
    for x in (x0, x0 + t + gap):
        g.shape(_w5_orient(_w5_chev(x, px // 2, h, t), turn, px), *col)


icon("chevron-left")(lambda g: _w5_chevron(g, "l", _w5_AMBER))
icon("chevron-next")(lambda g: _w5_chevron(g, "r", _w5_GREEN))
icon("chevrons-left")(lambda g: _w5_chevrons(g, "l", _w5_AMBER))
icon("chevrons-right")(lambda g: _w5_chevrons(g, "r", _w5_GREEN))
icon("chevrons-down")(lambda g: _w5_chevrons(g, "d", _w5_BLUE))


@icon("arrow-merge", "arrows-join")
def _(g):
    """Two 45 degree streams from the left corners joining into one arrow."""
    px = g.px
    m = _w5_m(g)
    t = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    s = g.by({16: 4, 20: 4, 24: 4, 28: 4, 32: 4})
    w = g.by({16: 10, 20: 12, 24: 14, 28: 16, 32: 18})
    c = px // 2
    x0 = m
    y0 = g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 2})
    band = set()
    for y in range(y0, c):
        band |= {(x0 + (y - y0) + i, y) for i in range(t)}
    join = x0 + (c - 1 - y0)
    arrow = _w5_arrow(c, join, px - 1 - m, s, w)
    pix = band | {(x, px - 1 - y) for x, y in band} | arrow
    g.shape(pix, *_w5_GREEN)


@icon("arrows-split")
def _(g):
    """A stream from the left splitting into two arrows to the right."""
    px, m = g.px, _w5_m(g)
    s = g.by({16: 4, 20: 4, 24: 4, 28: 4, 32: 4})
    w = g.by({16: 6, 20: 8, 24: 10, 28: 12, 32: 12})
    y1 = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    J = g.by({16: 5, 20: 6, 24: 8, 28: 9, 32: 10})
    lo = px // 2 - s // 2
    pix = rect_set(m, lo, J + s, lo + s)
    pix |= rect_set(J, y1 - s // 2, J + s, px - y1 + s // 2)
    top = _w5_arrow(y1, J, px - 1 - m, s, w)
    pix |= top | {(x, px - 1 - y) for x, y in top}
    g.shape(pix, *_w5_BLUE)


@icon("player-track-next")
def _(g):
    _w5_tracks(g, False)


@icon("player-track-prev")
def _(g):
    _w5_tracks(g, True)


def _w5_tracks(g, left):
    px = g.px
    w = g.by({16: 12, 20: 14, 24: 18, 28: 22, 32: 24})
    gap = g.by({16: 1, 20: 1, 24: 2, 28: 2, 32: 2})
    L = w // 2
    x0 = (px - (2 * L + gap)) // 2
    for x in (x0, x0 + L + gap):
        tri = head_set(px / 2, x, w, "r")[0]
        g.shape(_w5_orient(tri, "l", px) if left else tri, *_w5_BOX)


@icon("pan-selected")
def _(g):
    px, m = g.px, _w5_m(g)
    q = g.by({16: 6, 20: 8, 24: 10, 28: 12, 32: 14})
    a = (px - q) // 2
    g.shape(rect_set(a, a, a + q, a + q), *_w5_GOLD)
    w = g.by({16: 6, 20: 6, 24: 8, 28: 10, 32: 10})
    tri = head_set(px / 2, m, w, "r")[0]
    for d in "rldu":
        g.shape(_w5_orient(tri, d, px), *_w5_BAR)


# ---- curved arrows -------------------------------------------------------------------
def _w5_uturn(g, heads=1):
    """A U-turn arrow: its head pointing left at the top, the band turning
    down the right side and back along the bottom (45 degree corners).
    Returns (head pixels list, band pixels)."""
    px, m = g.px, _w5_m(g)
    # round 3: the band a little thinner (user); an odd band under an odd head stays centred
    t = g.by({16: 3, 20: 3, 24: 4, 28: 5, 32: 6})
    w = g.by({16: 9, 20: 11, 24: 14, 28: 15, 32: 18})
    L = (w + 1) // 2
    cy = m + w / 2
    t, yt = odd_axis(t, cy)   # on the pointed head's axis
    xr, yb = px - m, px - m
    xl = g.by({16: 4, 20: 5, 24: 7, 28: 8, 32: 9})
    co = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    ci = g.by({16: 1, 20: 1, 24: 0, 28: 0, 32: 0})
    step = g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 6})
    tip = m
    heads_px = []
    for i in range(heads):
        heads_px.append(head_set(cy, tip + L + i * step, w, "l")[0])
    xb = tip + L + (heads - 1) * step
    pts = [(xb, yt), (xr - co, yt), (xr, yt + co), (xr, yb - co), (xr - co, yb), (xl, yb), (xl, yb - t),
           (xr - t - ci, yb - t), (xr - t, yb - t - ci), (xr - t, yt + t + ci), (xr - t - ci, yt + t), (xb, yt + t)]
    return heads_px, poly_set(pts)


def _w5_back(g, mirror, col, heads=1):
    px = g.px
    hs, band = _w5_uturn(g, heads)
    flip = (lambda p: _w5_orient(p, "l", px)) if mirror else (lambda p: p)
    if heads == 1:
        g.shape(flip(hs[0] | band), *col)
        return
    first = hs[0]
    rest = band
    for h in hs[1:]:
        rest |= h
    g.shape(flip(rest - dilate(first)), *col)
    g.shape(flip(first), *col)


icon("arrow-back-up")(lambda g: _w5_back(g, False, _w5_AMBER))
icon("arrow-forward-up")(lambda g: _w5_back(g, True, _w5_GREEN))
icon("undo-all")(lambda g: _w5_back(g, False, _w5_AMBER, 2))


@icon("repeat")
def _(g):
    """Two half ring arrows (2 px), as refresh, in green."""
    n, w = g.ring_n(), g.RING_W
    d = g.px - 2 * n
    X = Y = g.px // 2
    ring = peel(disc_set(X, Y, d), w)
    L = (w + 2 * n + 1) // 2
    hd, _ = head_set(X + d / 2 - w / 2, Y, w + 2 * n, "d")
    arc = {(x, y) for x, y in ring if y < Y and not (x < X and y >= Y - L - 2)}
    half = arc | hd
    g.pixels(half | {(2 * X - 1 - x, 2 * Y - 1 - y) for x, y in half}, GREEN)


@icon("rotate-dot")
def _(g):
    X, Y, _d, pix = _ring_centred(g, True)
    g.pixels(pix, BLUE)
    n = g.by({16: 2, 20: 2, 24: 4, 28: 4, 32: 4})
    g.pixels(disc_set(X, Y, n), _w5_AMBER[0])


# ---- layout: distribute and resize ----------------------------------------------------------
_w5_DIST = {  # boxes (x, y, w, h) on the 24 grid and where the guides run
    "left": ([(1.5, 6, 5, 8), (9, 10, 6, 8), (16.5, 4, 5, 8)], "left"),
    "center": ([(2, 6, 4, 8), (9, 10, 6, 8), (17.5, 4, 5, 8)], "center"),
    "right": ([(1.5, 6, 5, 8), (8, 10, 6, 8), (16.5, 4, 5, 8)], "right"),
    "space": ([(1.5, 6, 4, 8), (8.5, 10, 7, 8), (18.5, 4, 4, 8)], "space"),
}


def _w5_distribute(g, key, vertical):
    rects, kind = _w5_DIST[key]
    boxes, guides = [], set()
    top, bottom = g.p(1.5), g.p(22.5)
    for x, y, w, h in rects:
        X0, X1, Y0, Y1 = g.p(x), g.p(x + w), g.p(y), g.p(y + h)
        if kind == "center" and (X1 - X0) % 2 == 0:
            X1 -= 1
        boxes.append(rect_set(X0, Y0, X1, Y1))
        if kind != "space":
            gx = {"left": X0, "right": X1 - 1, "center": X0 + (X1 - X0) // 2}[kind]
            guides |= rect_set(gx, top, gx + 1, bottom)
    if kind == "space":
        r = g.span(19.5, 1)[0]
        xs = [(g.p(x), g.p(x + w)) for x, _, w, _ in rects]
        for (_, a), (b, _) in zip(xs, xs[1:]):
            guides |= rect_set(a, r, b, r + 1)
    turn = (lambda p: {(y, x) for x, y in p}) if vertical else (lambda p: p)
    for b in boxes:
        g.shape(turn(b), *_w5_BOX)
    g.pixels(turn(guides), _w5_RED)


for _w5_key in _w5_DIST:
    icon(f"distribute-h-{_w5_key}")(lambda g, k=_w5_key: _w5_distribute(g, k, False))
    icon(f"distribute-v-{_w5_key}")(lambda g, k=_w5_key: _w5_distribute(g, k, True))


def _w5_resize(g, wide, vertical):
    """Two boxes, a dashed slate limit and a red 1 px arrow to it."""
    rects = [(1.5, 3, 10, 8), (1.5, 14, 21, 8)] if wide else [(1.5, 3, 21, 8), (1.5, 14, 10, 8)]
    pix_boxes = [rect_set(g.p(x), g.p(y), g.p(x + w), g.p(y + h)) for x, y, w, h in rects]
    lx = g.p(22.5) - 1 if wide else g.span(11.5, 1)[0]
    dash = {(lx, y) for y in range(g.p(1.5), g.p(22.5)) if (y - g.p(1.5)) % 2 == 0}
    inside = set().union(*pix_boxes)
    # no dash touching a box from outside (a one-pixel bump on its edge)
    dash = {(x, y) for x, y in dash if (x, y) in inside
            or not any((x + dx, y + dy) in inside for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)))}
    r = g.span(7, 1)[0]
    n = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    if wide:
        a, b = g.p(13), lx - 2
        line = rect_set(a, r, b + 1, r + 1) | {(b - i, r + s * i) for i in range(1, n + 1) for s in (-1, 1)}
    else:
        a, b = g.p(20), lx + 2
        line = rect_set(b, r, a, r + 1) | {(b + i, r + s * i) for i in range(1, n + 1) for s in (-1, 1)}
    turn = (lambda p: {(y, x) for x, y in p}) if vertical else (lambda p: p)
    for bx in pix_boxes:
        g.shape(turn(bx), *_w5_BOX)
    g.pixels(turn(dash), _w5_DASH)
    g.pixels(turn(line), _w5_RED)


icon("resize-narrowest")(lambda g: _w5_resize(g, False, False))
icon("resize-widest")(lambda g: _w5_resize(g, True, False))
icon("resize-shortest")(lambda g: _w5_resize(g, False, True))
icon("resize-tallest")(lambda g: _w5_resize(g, True, True))


# ---- magnifiers --------------------------------------------------------------------------
def _w5_mark(g, X, Y, a, plus):
    cx, cy = int(X), int(Y)
    pix = rect_set(cx - a, cy, cx + a + 1, cy + 1)
    if plus:
        pix |= rect_set(cx, cy - a, cx + 1, cy + a + 1)
    return pix


@icon("search")
def _(g):
    _glass(g)


@icon("zoom-in")
def _(g):
    X, Y, d = _glass(g)
    g.pixels(_w5_mark(g, X, Y, d // 2 - 2, True), ZOOM_BLUE)


@icon("zoom-out")
def _(g):
    X, Y, d = _glass(g)
    g.pixels(_w5_mark(g, X, Y, d // 2 - 2, False), ZOOM_BLUE)


@icon("zoom-native")
def _(g):
    """The glass with 1:1 in pixels."""
    X, Y, _d = _glass(g)
    cx, cy = int(X), int(Y)
    hh = g.by({16: 5, 20: 5, 24: 7, 28: 7, 32: 9})
    y0 = cy - hh // 2
    pix = set()
    for sx in (cx - 2, cx + 3):
        pix |= rect_set(sx, y0, sx + 1, y0 + hh) | {(sx - 1, y0 + 1)}
    k = max(1, hh // 4)
    pix |= {(cx, cy - k), (cx, cy + k)}
    g.pixels(pix, ZOOM_BLUE)


@icon("zoom-in-area")
def _(g):
    """A dashed selection frame and a small glass with a plus over its corner."""
    px, m = g.px, _w5_m(g)
    F = g.by({16: 12, 20: 15, 24: 18, 28: 21, 32: 24})
    cl = g.by({16: 3, 20: 3, 24: 4, 28: 5, 32: 5})
    md = g.by({16: 2, 20: 3, 24: 2, 28: 3, 32: 4})
    Ls = F - m

    def on(i):
        mid = Ls / 2
        return i < cl or i >= Ls - cl or mid - md / 2 <= i + 0.5 <= mid + md / 2
    frame = set()
    for i in range(Ls):
        if on(i):
            frame |= {(m + i, m), (m + i, F - 1), (m, m + i), (F - 1, m + i)}
    g.pixels(frame, _w5_FRAME)
    d = g.by({16: 7, 20: 9, 24: 11, 28: 13, 32: 15})
    X = Y = F - 4 + 0.5 if px > 16 else F - 3 + 0.5
    disc = disc_set(X, Y, d)
    t = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    s0 = int(X + d * .36)
    e = max(m, 1)
    n2 = px - e - s0 - t + 1
    handle = {(s0 + i + j, s0 + i) for i in range(n2) for j in range(t)}
    handle = {(x, y) for x, y in handle if x < px - e and y < px - e}
    halo(g, disc | handle)
    g.shape(disc, GLASS)
    g.pixels(handle - disc, SLATE)
    g.pixels(_w5_mark(g, X, Y, d // 2 - 2, True), ZOOM_BLUE)


# ---- pointer and hand ---------------------------------------------------------------------
@icon("pointer")
def _(g):
    """A cursor symmetric about its diagonal: 1:3 sides, a 45 degree back, a tail."""
    px = g.px
    m = g.by({16: 0, 20: 1, 24: 1, 28: 1, 32: 1})
    B = g.by({16: 13, 20: 16, 24: 19, 28: 23, 32: 26})
    h = g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3})
    T = min(2 * (px - 1 - 2 * m) - h, B + g.by({16: 9, 20: 10, 24: 12, 28: 14, 32: 16}))
    pix = set()
    for X in range(px - m):
        for Y in range(px - m):
            head = X <= 3 * Y + 1 and Y <= 3 * X + 1 and X + Y <= B
            tail = abs(X - Y) <= h and X + Y <= T
            if head or tail:
                pix.add((X + m, Y + m))
    g.shape(pix, *_w5_CURSOR)


@icon("hand-stop")
def _(g):
    """An open hand: four fingers (1 px lines between them), palm, thumb."""
    px = g.px
    m = g.by({16: 0, 20: 1, 24: 1, 28: 1, 32: 1})
    fw = g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3})
    o = g.by({16: 1, 20: 1, 24: 2, 28: 2, 32: 2})
    F = g.by({16: 6, 20: 7, 24: 9, 28: 10, 32: 12})
    nt = g.by({16: 4, 20: 4, 24: 6, 28: 7, 32: 8})
    tw = g.by({16: 2, 20: 2, 24: 3, 28: 4, 32: 4})
    c = g.by({16: 2, 20: 3, 24: 4, 28: 4, 32: 5})
    W = 4 * fw + 5
    xL = max((px - W + nt) // 2, tw + nt - 1)   # the thumb's tip stays in the square
    y0 = m
    yp = y0 + F
    yb = px - m
    tops = [y0 + o, y0, y0 + o, y0 + 2 * o]
    pix = set()
    for i, ty in enumerate(tops):
        xa = xL + i * (fw + 1)
        pix |= rect_set(xa, ty, xa + fw + 2, yp + 1)
    pix |= poly_set([(xL, yp), (xL + W, yp), (xL + W, yb - c), (xL + W - c, yb), (xL + c, yb), (xL, yb - c)])
    # the thumb: a 45 degree band rising up-left out of the lower palm
    by, bx = yb - c - 1, xL + 1
    pix |= {(x, y) for y in range(by - nt, by + 1)
            for x in range(bx - tw - (by - y), bx - (by - y) + 1)}
    g.shape(pix, *_w5_CURSOR)
    seps = set()
    for i in range(3):
        sx = xL + (i + 1) * (fw + 1)
        seps |= rect_set(sx, max(tops[i], tops[i + 1]) + 1, sx + 1, yp)
    g.pixels(seps, edge_of(WHITE))
# ==== worker 5 end ====


# ==== worker 6 start ====
# Worker 6 (8.12.2026): older Colourful Pro icons redrawn pixel by pixel.
# Colours are palette sources: studio_sharp snaps them to its families and
# studio_pro softens them, which gives the current icons' fills (light and dark).
try:
    from .studio_pxkit import edge_set as _w6_edge_set
except ImportError:  # imported on its own (tools/)
    from studio_pxkit import edge_set as _w6_edge_set  # pylint: disable=import-error
try:
    from . import studio_pro as _w6_sp
except ImportError:  # imported on its own (tools/)
    import studio_pro as _w6_sp  # pylint: disable=import-error
_W6_R6, _W6_R5, _W6_R7 = "#d37069", "#c64339", "#e19d98"
_W6_A6, _W6_A5, _W6_A7, _W6_A38 = "#ecbd51", "#e6a819", "#f2d288", "#ae8013"
_W6_B6, _W6_B5, _W6_B7, _W6_B85 = "#679ad5", "#377bc8", "#97bae2", "#c3d7ef"
_W6_G5, _W6_G6, _W6_G7, _W6_G85 = "#59b946", "#81ca72", "#a9db9f", "#cdeac8"
_W6_S85, _W6_S74, _W6_S62, _W6_S5, _W6_S38 = "#d4d8de", "#b4bcc5", "#929dab", "#6f7e90", "#54606d"
_W6_TAN = "#e0c0a8"
_W6_DARK = "#3a414b"   # a dark mark that stays dark on dark themes (LETTER_INK turns light)


def _w6_asym(*names):
    """Drawings with a one-sided detail (a hand, a lever): not mirrored by studio_pro._symmetric."""
    _w6_sp.NOT_MIRRORED = frozenset(_w6_sp.NOT_MIRRORED | set(names))


def _w6_halo(g, pix, over):
    """A 1 px halo on the four sides of a mark, only where it lies over the shapes `over`."""
    ring = {(x + dx, y + dy) for x, y in pix for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - pix
    return g.pixels(ring & set(over), HALO)
_W6_WOOD = "#f0d7a8"


def _w6_almond(g, x0, x1, y0, y1):
    """An eye outline's inside: two arcs meeting in points at the left and right."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hw, hh = (x1 - x0) / 2, (y1 - y0) / 2
    return {(x, y) for x in range(x0, x1) for y in range(y0, y1)
            if abs(y + .5 - cy) <= hh * (1 - ((x + .5 - cx) / hw) ** 2) + .35}


def _w6_eye(g):
    px = g.px
    h = g.by({16: 10, 20: 12, 24: 14, 28: 16, 32: 18})
    y0 = (px - h) // 2
    eye = _w6_almond(g, 0, px, y0, y0 + h)
    g.pixels(eye - _w6_edge_set(eye), WHITE).pixels(_w6_edge_set(eye), _W6_S5)
    d = g.by({16: 6, 20: 8, 24: 8, 28: 10, 32: 12})
    c = px / 2
    # 10.12.2026 (user: a little more detail): the iris with a deeper rim
    # and a lighter ring round the pupil, and a white catchlight up left.
    iris = disc_set(c, c, d)
    g.pixels(iris, _W6_B6)
    if px >= 20:
        g.pixels(peel(iris, 1), _W6_B5)
    p = g.by({16: 2, 20: 4, 24: 4, 28: 4, 32: 6})
    if px >= 24:
        g.pixels(disc_set(c, c, p + 2) - disc_set(c, c, p), _W6_B7)
    pupil = disc_set(c, c, p)
    g.pixels(pupil, _W6_DARK)
    k = g.by({16: 1, 20: 1, 24: 1, 28: 2, 32: 2})
    x0 = min(x for x, _ in pupil)
    y0 = min(y for _, y in pupil)
    g.pixels(rect_set(x0, y0, x0 + k, y0 + k), WHITE)
    return eye


icon("eye")(_w6_eye)
_w6_asym("eye", "eye-off", "eye-check", "eye-minus", "eye-x", "label-eye")  # one-sided catchlight


@icon("eye-off")
def _(g):
    eye = _w6_eye(g)
    s = _slash_set(g, 2, 22)
    _w6_halo(g, s, eye)
    g.pixels(s, _W6_R5)


def _w6_pencil(g, x0, y1, length, h, rubber=True):
    """A pencil at 45 degrees, its point at the px corner (x0, y1), running up
    right `length` px (along x), h px half width (along x): wood tip with a
    dark lead, amber body, grey ferrule and red eraser. Returns its pixels."""
    T = (x0, y1)
    E = (x0 + length, y1 - length)
    tl = max(2, round(h * 1.6))
    B = (x0 + tl, y1 - tl)
    outline = [T, (B[0] + h, B[1] + h), (E[0] + h, E[1] + h), (E[0] - h, E[1] - h), (B[0] - h, B[1] - h)]
    pix = poly_set(outline)
    e = max(2, round(h * 1.2)) if rubber else 0
    f = max(1, round(h * .6)) if rubber else 0
    parts = {"lead": set(), "tip": set(), "body": set(), "metal": set(), "rubber": set()}
    for x, y in pix:
        s = ((x + .5 - x0) + (y1 - y - .5)) / 2
        if s < tl * .45:
            parts["lead"].add((x, y))
        elif s < tl:
            parts["tip"].add((x, y))
        elif s >= length - e:
            parts["rubber"].add((x, y))
        elif s >= length - e - f:
            parts["metal"].add((x, y))
        else:
            parts["body"].add((x, y))
    g.shape(parts["body"], _W6_A6)
    if parts["metal"]:
        g.shape(parts["metal"], _W6_S74, _W6_S5)
    if parts["rubber"]:
        g.shape(parts["rubber"], _W6_R6)
    g.shape(parts["tip"], _W6_WOOD, edge_of(_W6_A6))
    g.pixels(parts["lead"], _W6_DARK)
    return pix


@icon("pencil")
def _(g):
    h = g.by({16: 1.5, 20: 2, 24: 2.5, 28: 3, 32: 3})   # round 3: a thinner body (user)
    m = 1                                                # its point inside the square
    _w6_pencil(g, m, g.px - m, g.px - 2 * h - 2 * m, h)


@icon("stopwatch")
def _(g):
    px = g.px
    d = g.by({16: 12, 20: 16, 24: 18, 28: 22, 32: 26})
    X = px / 2
    Y = px - 1 - d / 2
    b = 1
    # crown: a stem and a cap above the case
    cw = g.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 8})
    ch = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    top = int(Y - d / 2)
    g.pixels(rect_set(X - cw / 2, top - ch, X + cw / 2, top + 2), _W6_S5)
    lv = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    ox = int(X + d * .36)
    oy = int(Y - d * .36)
    lever = {(ox + i + j, oy - i) for i in range(lv) for j in range(lv)} | {(ox + i + j, oy - i - 1) for i in range(lv) for j in range(lv - 1)}
    g.pixels({(x, y) for x, y in lever if 0 <= x < px and 0 <= y < px}, _W6_S5)
    g.pixels(disc_set(X, Y, d), _W6_S38)
    face = disc_set(X, Y, d - 2 * b)
    g.pixels(face, WHITE)
    # ticks at 12, 3, 6 and 9
    t = g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3})
    r = (d - 2 * b) / 2 - 1
    a = int(X - .5)
    ticks = set()
    for k in range(t):
        ticks |= {(a, int(Y - r) + k), (a, int(Y + r) - 1 - k), (int(X - r) + k, int(Y - .5)), (int(X + r) - 1 - k, int(Y - .5))}
    if px % 2 == 0:
        ticks |= {(x + 1, y) for x, y in ticks if x == a} | {(x, y + 1) for x, y in ticks if y == int(Y - .5)}
    g.pixels(ticks, _W6_S38)
    # hand to the upper right, centre square
    n = int(r * .62)
    cx, cy = int(X), int(Y - .5) if px % 2 else int(Y)
    hand = {(cx + i, cy - 1 - i) for i in range(n)}
    g.pixels(hand, _W6_R5)
    c = g.by({16: 2, 20: 2, 24: 2, 28: 2, 32: 4})
    g.pixels(rect_set(X - c / 2, Y - c / 2, X + c / 2, Y + c / 2), _W6_DARK)


_w6_asym("stopwatch")


@icon("close-x")
def _(g):
    d = g.p(23) - g.p(1)
    g.shape(disc_set(g.c, g.c, d), _W6_S62, _W6_S5)
    _x(g, 12, 12, 5 if g.px > 16 else 3.5, WHITE)


@icon("annotation")
def _(g):
    px = g.px
    X0, Y0, X1 = g.p(6), g.p(2), px
    Y1 = g.p(16)
    card = rect_set(X0, Y0, X1, Y1)
    t = g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 6})
    tail = {(X0 + k, Y1 + j) for j in range(t) for k in range(t - j) if k >= j - 1 and k < t - j}
    tail = {(X0 + t - 1 - j - k, Y1 + j) for j in range(t) for k in range(2)} | rect_set(X0, Y1, X0 + t, Y1 + 1)
    g.shape(card | tail, WHITE, _W6_S5)
    bar = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    g.pixels(rect_set(X0 + 1, Y0 + 1, X1 - 1, Y0 + 1 + bar), _W6_B7)
    for k, frac in ((0, 1.0), (1, .6)):
        y = Y0 + 1 + bar + g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 3}) * (k + 1) + k
        if y < Y1 - 2:
            g.pixels(rect_set(X0 + 2, y, X0 + 2 + int((X1 - X0 - 4) * frac), y + 1), GREY)
    dd = g.by({16: 5, 20: 5, 24: 6, 28: 7, 32: 8})
    dot = disc_set(dd / 2, px - dd / 2, dd)
    g.shape(dot, _W6_R5)


@icon("circle-check")
def _(g):
    d = g.p(23) - g.p(1)
    g.shape(disc_set(g.c, g.c, d), _W6_G5)
    n = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    x0 = int(g.c - 1.5 * n)
    yb = int(g.c + n / 2) + 1
    pix = {(x0 + i, yb - n + i) for i in range(n)}
    pix |= {(x0 + n + i, yb - 1 - i) for i in range(2 * n)}
    g.pixels(pix, WHITE)


@icon("brush")
def _(g):
    px = g.px
    w = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    d = g.by({16: 8, 20: 9, 24: 11, 28: 13, 32: 15})
    # handle from the top right down to the tip: a 45 degree band (x + y in
    # [px - w, px - 1]) ending square across it, a pixel inside the square
    # (round 3, user: the handle looked cut off)
    E = px - 4 + (w % 2)
    handle = {(x, y) for x in range(px) for y in range(px)
              if px - w <= x + y <= px - 1 and x - y <= E and x <= px - 2 and 1 <= y <= px - d // 2 - w // 2}
    g.shape(handle, _W6_TAN)
    tip = disc_set(d / 2, px - 2 - d / 2, d) | rect_set(0, px - 2 - d // 2, d // 2, px - 2)
    _w6_halo(g, tip, handle)
    g.shape(tip, _W6_B6)


@icon("filter")
def _(g):
    px = g.px
    x0, x1 = g.p(1.5), px - g.p(1.5)
    sw = g.by({16: 4, 20: 4, 24: 4, 28: 6, 32: 6})
    s0 = (px - sw) // 2
    y0 = g.p(2.5)
    pix = set()
    y = y0
    a, b = x0, x1
    rim = g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3})
    for k in range(rim):
        pix |= {(x, y) for x in range(a, b)}
        y += 1
    while b - a > sw:
        pix |= {(x, y) for x in range(a, b)}
        a, b, y = a + 1, b - 1, y + 1
    pix |= rect_set(s0, y, s0 + sw, px - g.p(1.5))
    g.shape(pix, _W6_S74)


@icon("trash")
def _(g):
    """The old trash can (user): a lid wider than the can, a handle on it, two slots."""
    px = g.px
    hw = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    hh = g.by({16: 2, 20: 2, 24: 2, 28: 3, 32: 3})
    lh = g.by({16: 2, 20: 2, 24: 2, 28: 3, 32: 3})
    top = g.p(1.5)
    c = px / 2
    ly = top + hh
    cy = ly + lh
    can = rect_set(g.p(3), cy - 1, px - g.p(3), px - g.p(1))
    g.shape(can, _W6_S85, _W6_S5)
    gap = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    for x in (int(c - gap / 2) - 1 + (px % 2), int(c + gap / 2)):
        g.pixels(rect_set(x, cy + g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3}), x + 1, px - g.p(1) - g.by({16: 2, 20: 3, 24: 3, 28: 3, 32: 4})), _W6_S5)
    lid = rect_set(c - hw, top, c + hw, top + 1) | rect_set(c - hw, top, c - hw + 1, ly) | rect_set(c + hw - 1, top, c + hw, ly)
    lid |= rect_set(g.p(1), ly, px - g.p(1), ly + lh)
    g.pixels(lid, _W6_S5)


def _w6_marker(g, X, top, d, hole=True):
    """The red map marker (studio_pxicons._pin_px) with a white hole."""
    pin = _pin_px(X, top, d)
    g.shape(pin, _W6_R6)
    if hole:
        n = g.by({16: 2, 20: 2, 24: 2, 28: 2, 32: 4}) if d >= 8 else 2
        cy = top + d // 2
        g.pixels(rect_set(X - n // 2, cy - n // 2 - 1, X + n // 2, cy - n // 2 - 1 + n), WHITE)
    return pin


@icon("anno-marker")
def _(g):
    _callout(g)
    d = g.by({16: 6, 20: 8, 24: 8, 28: 10, 32: 12})
    _w6_marker(g, int(g.mid(5.5, d)), g.px - d - d // 2, d)


@icon("text-point")
def _(g):
    d = g.by({16: 6, 20: 8, 24: 8, 28: 10, 32: 12})
    _w6_marker(g, int(g.mid(5.5, d)), g.px - d - d // 2, d)
    g.units(si._TEXT_A.format(font=si._FONT))


def _w6_person(g, cx, top, hd, bw, bh, body, head=_W6_S85):
    """A person: a round head over shoulders (a body whose top corners are cut)."""
    X = round(cx)
    hp = disc_set(X, top + hd / 2, hd)
    g.shape(hp, head, _W6_S5)
    y0 = top + hd + (1 if hd < 8 else 0)
    cutn = max(2, bw // 4)
    sh = _corner_cut(X - bw // 2, y0, X + bw // 2, y0 + bh, cutn, "tl") & _corner_cut(X - bw // 2, y0, X + bw // 2, y0 + bh, cutn, "tr")
    g.shape(sh, body)
    return sh | hp


@icon("user")
def _(g):
    px = g.px
    hd = g.by({16: 6, 20: 8, 24: 8, 28: 10, 32: 12})
    bh = g.by({16: 6, 20: 7, 24: 9, 28: 10, 32: 12})
    _w6_person(g, px / 2, px - bh - hd - (1 if hd < 8 else 0) - g.p(1), hd, px - 2 * g.p(2), bh, _W6_B6)


@icon("users")
def _(g):
    """Two people: one behind (paler, up right), one in front (lower left) with a halo."""
    px = g.px
    hd2 = g.by({16: 4, 20: 6, 24: 6, 28: 8, 32: 8})
    bw2, bh2 = g.by({16: 8, 20: 10, 24: 12, 28: 14, 32: 16}), g.by({16: 6, 20: 7, 24: 9, 28: 10, 32: 12})
    back = _w6_person(g, px - bw2 / 2, 0, hd2, bw2, bh2, _W6_B7)
    hd = g.by({16: 6, 20: 6, 24: 8, 28: 8, 32: 10})
    bw, bh = g.by({16: 12, 20: 14, 24: 16, 28: 18, 32: 22}), g.by({16: 5, 20: 7, 24: 8, 28: 9, 32: 10})
    top = px - bh - hd - (1 if hd < 8 else 0)
    X = round(bw / 2)
    y0 = top + hd + (1 if hd < 8 else 0)
    cutn = max(2, bw // 4)
    sh = _corner_cut(X - bw // 2, y0, X + bw // 2, y0 + bh, cutn, "tl") & _corner_cut(X - bw // 2, y0, X + bw // 2, y0 + bh, cutn, "tr")
    head = disc_set(X, top + hd / 2, hd)
    _w6_person(g, bw / 2, top, hd, bw, bh, _W6_B6)


@icon("pencils")
def _(g):
    h = g.by({16: 1.5, 20: 1.5, 24: 2, 28: 2, 32: 2.5})   # round 3: thinner, like pencil
    n = g.px - 2 * h - g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    off = g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 10})
    _w6_pencil(g, 1, g.px - off, n, h, rubber=False)
    _w6_pencil(g, off, g.px - 1, n, h, rubber=False)


@icon("folder-open")
def _(g):
    """The back of a folder with its tab, the front flap open towards the viewer (45 degree side)."""
    px = g.px
    x0, x1 = g.p(1), px - g.p(1)
    y0, y1 = g.p(3), px - g.p(3)
    tw = g.by({16: 6, 20: 7, 24: 8, 28: 10, 32: 11})
    th = g.by({16: 2, 20: 2, 24: 2, 28: 3, 32: 3})
    back = rect_set(x0, y0 + th, x1 - 2, y1) | _corner_cut(x0, y0, x0 + tw, y0 + th + 1, th, "tr")
    g.shape(back, _W6_A7, _W6_A38)
    fh = g.by({16: 6, 20: 7, 24: 8, 28: 10, 32: 11})
    fy = y1 - fh
    front = {(x, y) for y in range(fy, y1) for x in range(x0 + (y1 - 1 - y) * 0 + max(0, (y - fy) - (y1 - fy)) , x1)
             if x >= x0 + (y1 - 1 - y) // 2 and x < x1 - 0}
    front = {(x, y) for y in range(fy, y1) for x in range(x0, px) if x0 + (y1 - 1 - y) // 2 <= x < x1 + (y1 - 1 - y) // 2 - (y1 - fy) // 2}
    g.shape(front, _W6_A6, _W6_A38)


@icon("triangle")
def _(g):
    """A triangle with steep sides: each side steps 1 px out every 2 rows."""
    px = g.px
    top, bot = g.p(2), px - g.p(2)
    c = px / 2
    pix = set()
    for y in range(top, bot):
        hw = 1 + (y - top) // 2
        pix |= {(x, y) for x in range(int(c - hw), int(c + hw))}
    g.shape(pix, _W6_B7, _W6_B5)


@icon("ruler-3")
def _(g):
    """A ruler lying flat: ticks of three lengths down from its top edge."""
    px = g.px
    y0, y1 = g.p(6.5), px - g.p(6.5)
    x0, x1 = 0, px
    g.shape(rect_set(x0, y0, x1, y1), _W6_S85, _W6_S5)
    step = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    h = y1 - y0 - 2
    for i, x in enumerate(range(x0 + step, x1 - 2, step)):
        L = h // 2 if i % 4 == 3 else (h // 3 if i % 2 == 1 else max(1, h // 5))
        g.pixels(rect_set(x, y0 + 1, x + 1, y0 + 1 + max(1, L)), _W6_S5)


def _w6_ruler(g, y0, y1):
    px = g.px
    g.shape(rect_set(0, y0, px, y1), _W6_S85, _W6_S5)
    step = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    h = y1 - y0 - 2
    for i, x in enumerate(range(step, px - 2, step)):
        L = h // 2 if i % 4 == 3 else (h // 3 if i % 2 == 1 else max(1, h // 5))
        g.pixels(rect_set(x, y0 + 1, x + 1, y0 + 1 + max(1, L)), _W6_S5)


@icon("ruler-measure")
def _(g):
    px = g.px
    _w6_ruler(g, g.p(12), px - g.p(2))
    y = g.p(5)
    t = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    g.pixels(rect_set(0, y, px, y + 1) | rect_set(0, y - t, 1, y + t + 1) | rect_set(px - 1, y - t, px, y + t + 1), LETTER_INK)


@icon("barrier-block")
def _(g):
    """A road barrier: a red board with white stripes on two dark legs with feet."""
    px = g.px
    y0, y1 = g.p(4), g.p(14)
    board = rect_set(0, y0, px, y1)
    g.shape(board, _W6_R6)
    inner = rect_set(1, y0 + 1, px - 1, y1 - 1)
    hgt = y1 - y0 - 2
    gap = g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 9})
    stripes = set()
    for s in range(gap // 2 + 1, px + hgt, gap):
        stripes |= {(s - k, y0 + 1 + k) for k in range(hgt)}
    g.pixels(stripes & inner, WHITE)
    lx = g.p(5)
    feet = g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3})
    legs = set()
    for x in (lx, px - 1 - lx):
        legs |= rect_set(x, y1, x + 1, px)
        legs |= rect_set(x - feet, px - 1, x + feet + 1, px)
    g.pixels(legs, LETTER_INK)


@icon("feat-trim")
def _(g):
    """A line trimmed back to a green boundary: grey start vertex, blue line, amber point on the boundary."""
    px = g.px
    bw = g.by({16: 4, 20: 4, 24: 5, 28: 6, 32: 7})
    bx = px - bw - g.p(1.5)
    g.shape(rect_set(bx, g.p(1), bx + bw, px - g.p(1)), _W6_G7)
    y = int(g.mid(12, 1))
    V = g.V
    g.pixels(rect_set(V, y, bx, y + 1), _W6_B5)
    g.rect_px(0, y - V // 2, V, y - V // 2 + V, WHITE, True)
    d = g.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 8})
    dot = rect_set(bx - d // 2, y - d // 2, bx + d // 2, y - d // 2 + d)
    g.pixels(dot if d < 6 else disc_set(bx, y + .5, d), _W6_A5)


@icon("square-check")
def _(g):
    px = g.px
    a, b = g.p(1.5), px - g.p(1.5)
    g.shape(rect_set(a, a, b, b), WHITE, _W6_S5)
    n = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    x0 = int(g.c - 1.5 * n)
    yb = int(g.c + n / 2) + 1
    pix = {(x0 + i, yb - n + i) for i in range(n)}
    pix |= {(x0 + n + i, yb - 1 - i) for i in range(2 * n)}
    g.pixels(pix, _W6_S5)


@icon("ruler")
def _(g):
    """A carpenter's square: an L of ruler, ticks along its inner edges."""
    px = g.px
    a, b = g.p(1), px - g.p(1)
    w = g.by({16: 6, 20: 7, 24: 8, 28: 10, 32: 11})
    L = rect_set(a, a, b, a + w) | rect_set(a, a, a + w, b)
    g.shape(L, _W6_S85, _W6_S5)
    step = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    tl = [max(1, (w - 2) // 3), max(1, (w - 2) // 2)]
    ticks = set()
    for i, x in enumerate(range(a + w + step - 1, b - 1, step)):
        ticks |= rect_set(x, a + w - 1 - tl[i % 2], x + 1, a + w - 1)
    for i, y in enumerate(range(a + w + step - 1, b - 1, step)):
        ticks |= rect_set(a + w - 1 - tl[i % 2], y, a + w - 1, y + 1)
    g.pixels(ticks, _W6_S5)


@icon("toolbox")
def _(g):
    """A red toolbox (round 3, user: less flat, closer to the earlier one): a
    1 px handle on top, a lid with 45 degree cut top corners over the box, a
    1 px seam between them, a grey latch on the seam."""
    px = g.px
    x0, x1 = 1, px - 1
    y0 = g.p(6)
    yb = px - 1 - (px >= 24)
    cut = g.by({16: 1, 20: 2, 24: 2, 28: 3, 32: 3})
    hw = g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 6})
    hh = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    c = px / 2
    handle = rect_set(c - hw, y0 - hh, c + hw, y0) - rect_set(c - hw + 1, y0 - hh + 1, c + hw - 1, y0)
    g.pixels(handle, _W6_S38)
    box = {(x, y) for x in range(x0, x1) for y in range(y0, yb)
           if (y - y0) + min(x - x0, x1 - 1 - x) >= cut}
    g.shape(box, _W6_R6)
    sy = y0 + g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 9})
    g.pixels(rect_set(x0 + 1, sy, x1 - 1, sy + 1), _W6_R5)
    lw = g.by({16: 4, 20: 4, 24: 4, 28: 6, 32: 6})
    lh = g.by({16: 4, 20: 4, 24: 4, 28: 5, 32: 5})
    g.shape(rect_set(c - lw / 2, sy - lh // 2, c + lw / 2, sy - lh // 2 + lh), _W6_S85, _W6_S5)


@icon("paint")
def _(g):
    """A paint roller: an amber roller, a dark bent handle, a grey grip."""
    px = g.px
    rw = px - g.p(4)
    rh = g.by({16: 5, 20: 5, 24: 6, 28: 7, 32: 8})
    y0 = g.p(1.5)
    g.shape(rect_set(0, y0, rw, y0 + rh), _W6_A6)
    rx = px - 2
    my = y0 + rh // 2
    gy = y0 + rh + g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    cx = int(px / 2)
    gw = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    gx0 = cx - gw // 2
    handle = rect_set(rw, my, rx + 1, my + 1) | rect_set(rx, my, rx + 1, gy + 1) | rect_set(gx0 + gw // 2, gy, rx + 1, gy + 1)
    handle |= rect_set(gx0 + gw // 2, gy, gx0 + gw // 2 + 1, gy + g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 3}))
    g.pixels(handle, LETTER_INK)
    gt = gy + g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 3})
    g.pixels(rect_set(gx0, gt, gx0 + gw, px - 1), _W6_S62)


@icon("cut")
def _(g):
    """A sheet cut in two along a steep line: a blue piece and a pale one, a clear gap between."""
    px = g.px
    y0, y1 = g.p(2), px - g.p(2)
    x0, x1 = 0, px
    hgt = y1 - y0
    top = (px + hgt // 2) // 2

    def cut(y):
        return top - (y - y0) // 2
    left = {(x, y) for y in range(y0, y1) for x in range(x0, x1) if x < cut(y)}
    right = {(x, y) for y in range(y0, y1) for x in range(x0, x1) if x > cut(y) + 1}
    g.shape(left, _W6_B6)
    g.shape(right, _W6_B85, _W6_S5)


@icon("lifebuoy")
def _(g):
    """A lifebuoy: a white ring with four red bands on the diagonals, grey edges."""
    px = g.px
    d = g.p(23) - g.p(1)
    w = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    c = px / 2
    ring = disc_set(c, c, d) - disc_set(c, c, d - 2 * w)
    g.shape(ring, WHITE, _W6_S5)
    e = _w6_edge_set(ring)
    red = {(x, y) for x, y in ring - e
           if abs(math.degrees(math.atan2(abs(y + .5 - c), abs(x + .5 - c))) - 45) < 21}
    g.pixels(red, _W6_R5)


def _w6_diag(x0, y1, length, h, end_cut=True):
    """A 45 degree body from its point at the px corner (x0, y1) up right
    `length` px, h px half width: (pixels, along(x, y)) where along gives the
    distance along its axis."""
    T = (x0, y1)
    E = (x0 + length, y1 - length)
    tl = max(2, round(h * 1.6))
    B = (x0 + tl, y1 - tl)
    pts = [T, (B[0] + h, B[1] + h), (E[0] + h, E[1] + h), (E[0] - h, E[1] - h), (B[0] - h, B[1] - h)]
    return poly_set(pts), (lambda x, y: ((x + .5 - x0) + (y1 - y - .5)) / 2), tl


@icon("highlight")
def _(g):
    """A highlighter at 45 degrees with a chisel tip, and the amber stroke it made."""
    px = g.px
    h = g.by({16: 2, 20: 2.5, 24: 3, 28: 3.5, 32: 4})
    off = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    pix, along, tl = _w6_diag(0, px - off, px - off - h, h)
    tip = {p for p in pix if along(*p) < tl}
    band = {p for p in pix if tl <= along(*p) < tl + 1}
    g.shape(pix - tip - band, _W6_A6)
    g.pixels(band, _W6_A38)
    g.shape(tip, _W6_A5, edge_of(_W6_A6))
    mw = g.by({16: 6, 20: 7, 24: 8, 28: 10, 32: 11})
    mh = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    mark = {(x - (y - (px - mh)), y) for y in range(px - mh, px) for x in range(px - mw, px)}
    mark = {(x + mh - 1, y) for x, y in mark}
    mark = {(x - 1, y - 1) for x, y in mark if x < px}
    g.shape(mark, _W6_A6)


@icon("bolt")
def _(g):
    """A bold lightning bolt (user, v1.8: like a classic filled bolt): a wide
    band leaning left one column every 2 rows, a wide step J rows sticking
    `out` px to the right, then the blade: its right side at 45 degrees, its
    left side (starting `inl` px in from the band's) nearly upright, one
    column every 4 rows, to a 1 px point under the middle."""
    px = g.px
    U, J, W, out, inl = g.by({16: (6, 2, 6, 4, 3), 20: (8, 2, 7, 5, 3), 24: (9, 3, 8, 6, 4),
                              28: (11, 3, 9, 7, 4), 32: (12, 4, 11, 8, 5)})
    rows = [(-(y // 2), -(y // 2) + W) for y in range(U)]
    D = rows[-1][1] + out
    rows += [(-((U + i) // 2), D - i) for i in range(J)]
    F = rows[-1][0] + inl
    k = 0
    while True:
        lo, hi = F - k // 4, D - J - k
        rows.append((lo, hi))
        if hi - lo <= 1:
            break
        k += 1
    left, right = min(x for x, _ in rows), max(x for _, x in rows)
    dx = (px - (right - left)) // 2 - left
    dy = (px - len(rows)) // 2
    g.shape({(x + dx, y + dy) for y, (lo, hi) in enumerate(rows) for x in range(lo, hi)}, _W6_A6)


@icon("elev-above")
def _(g):
    """An elevation chart: dark axes, the sky above a 45 degree mountain profile."""
    px = g.px
    g.pixels(rect_set(0, 0, 1, px) | rect_set(0, px - 1, px, px), LETTER_INK)
    a, top = g.p(3), g.p(1.5)
    bot = px - g.p(4)
    amp = g.by({16: 3, 20: 4, 24: 5, 28: 6, 32: 7})
    period = 2 * amp

    def prof(x):
        k = (x - a) % period
        return bot - (k if k < amp else period - k)
    area = {(x, y) for x in range(a, px) for y in range(top, px) if y <= prof(x)}
    g.shape(area, _W6_B85, _W6_S5)


@icon("flame")
def _(g):
    """A flame: a round base, its tip leaning right, a pale inner flame."""
    px = g.px
    d = g.by({16: 12, 20: 14, 24: 18, 28: 20, 32: 24})
    c = px / 2
    cy = px - d / 2

    def flame(cx, cy, d, top):
        pix = set(disc_set(cx, cy, d))
        right = cx + d / 2 - 1
        for y in range(top, int(cy)):
            i = y - top
            hi = int(right - (int(cy) - y) // 3)
            lo = int(cx + d * .15 - i)
            lo = max(int(cx - d / 2), int(right - 1 - i // 1 * 1) - i // 2)
            pix |= {(x, y) for x in range(max(lo, int(cx - d / 2) + (int(cy) - y) // 2), hi + 1)}
        return pix
    pix = flame(c, cy, d, g.p(1))
    pix = {(x, y) for x, y in pix if 0 <= x < px and 0 <= y < px}
    g.shape(pix, _W6_A6)
    di = d // 2 - (d // 2) % 2
    inner = {(x, y) for x, y in flame(c, px - di / 2 - 1, di, int(px - di * 1.6)) if (x, y) in pix}
    inner -= _w6_edge_set(pix)
    g.pixels(inner, _W6_A7)


@icon("folder")
def _(g):
    """A folder: the back with its tab (amber), the front (light amber)."""
    px = g.px
    x0, x1 = 0, px
    y0, y1 = g.p(3), px - g.p(3)
    tw = g.by({16: 6, 20: 7, 24: 9, 28: 10, 32: 12})
    th = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    back = rect_set(x0, y0 + th, x1, y1) | _corner_cut(x0, y0, x0 + tw, y0 + th + 1, th, "tr")
    g.shape(back, _W6_A5, _W6_A38)
    fy = y0 + th + g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    g.shape(rect_set(x0, fy, x1, y1), _W6_A7, _W6_A38)


@icon("movie")
def _(g):
    """A film strip: perforated sides, two frames."""
    px = g.px
    a, b = g.p(1.5), px - g.p(1.5)
    g.shape(rect_set(a, a, b, b), _W6_S85, _W6_S5)
    sw = g.by({16: 3, 20: 4, 24: 5, 28: 5, 32: 6})
    lines = rect_set(a + sw, a, a + sw + 1, b) | rect_set(b - sw - 1, a, b - sw, b)
    step = g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 5})
    n = (b - a - 1) // step
    y = a + (b - a - n * step) // 2 + step - 1
    while y < b - 2:
        lines |= rect_set(a, y, a + sw, y + 1) | rect_set(b - sw, y, b, y + 1)
        y += step
    m = (a + b) // 2
    lines |= rect_set(a + sw, m, b - sw, m + 1)
    g.pixels(lines, _W6_S5)


@icon("sitemap")
def _(g):
    """A tree of three boxes: amber on top, blue and green below, dark connectors."""
    px = g.px
    bw = g.by({16: 6, 20: 7, 24: 8, 28: 10, 32: 11})
    bh = g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 9})
    c = px // 2
    tw = bw - (bw % 2) if px % 2 == 0 else bw
    g.shape(rect_set(c - tw // 2, 0, c + tw // 2, bh), _W6_A6)
    yb = px - bh
    ym = (bh + yb) // 2
    lc, rc = bw // 2, px - bw // 2
    con = rect_set(c - 1 + (0 if px % 2 else 0), bh, c + (0 if px % 2 else 0), ym + 1)
    con = rect_set(c - 1, bh, c, ym + 1) | rect_set(lc - 1, ym, rc + 1, ym + 1)
    con |= rect_set(lc - 1, ym, lc, yb) | rect_set(rc, ym, rc + 1, yb)
    g.pixels(con, LETTER_INK)
    g.shape(rect_set(0, yb, bw, px), _W6_B6)
    g.shape(rect_set(px - bw, yb, px, px), _W6_G5)


def _w6_snap_line(g):
    V = g.V
    px = g.px
    n = px - V
    g.pixels({(V // 2 + i, px - 1 - V // 2 - i) for i in range(n)}, _W6_B5)
    return V


@icon("snap-middle")
def _(g):
    px = g.px
    V = _w6_snap_line(g)
    g.rect_px(0, px - V, V, px, WHITE, True)
    g.rect_px(px - V, 0, px, V, WHITE, True)
    d = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    a = (px - d) // 2
    g.shape(rect_set(a, a, a + d, a + d), _W6_A5)


@icon("snap-end")
def _(g):
    px = g.px
    V = _w6_snap_line(g)
    g.rect_px(0, px - V, V, px, WHITE, True)
    d = g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 9})
    g.shape(rect_set(px - d, 0, px, d), _W6_A5)


@icon("anno-line")
def _(g):
    _callout(g)
    px = g.px
    V = g.V
    pts = [(0, px - 1), None]
    k = g.by({16: 3, 20: 4, 24: 5, 28: 5, 32: 6})
    x, y = V // 2, px - 1 - V // 2
    path = set()
    for dx, dy, n in ((1, -1, k), (1, 1, k // 2 + 1), (1, -1, k)):
        for _i in range(n):
            path.add((x, y))
            x, y = x + dx, y + dy
    path.add((x, y))
    g.pixels(path, _W6_B5)
    g.rect_px(0, px - V, V, px, WHITE, True)
    g.rect_px(x - V // 2, y - V // 2, x - V // 2 + V, y - V // 2 + V, WHITE, True)


@icon("color-swatch")
def _(g):
    """Colour swatches: a red one lying down, an amber one leaning (45 degrees), a blue one standing."""
    px = g.px
    bw = g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 9})
    rh = g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 9})
    g.shape(rect_set(0, px - rh, px - bw - 1, px), _W6_R6)
    cw = g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 9})
    ch = g.by({16: 7, 20: 8, 24: 10, 28: 12, 32: 13})
    y1 = px - rh + 1
    x0 = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    card = {(x0 + (y1 - 1 - y) // 2 + i, y) for y in range(y1 - ch, y1) for i in range(cw)}
    card = {(x, y) for x, y in card if x < px - bw}
    _w6_halo(g, card, rect_set(0, px - rh, px - bw, px))
    g.shape(card, _W6_A6)
    blue = rect_set(px - bw, 0, px, px)
    _w6_halo(g, blue, card)
    g.shape(blue, _W6_B6)
    if px < 28:
        return
    s = g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3})
    bx = px - bw + (bw - s) // 2
    g.pixels(rect_set(bx, px - 2 - s - (1 if s > 1 else 0), bx + s, px - 2 - (1 if s > 1 else 0)), WHITE)


@icon("tool")
def _(g):
    """A hammer: a wooden handle from the lower left, a grey head across its top end."""
    px = g.px
    L = g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 6})
    W = g.by({16: 1.5, 20: 2, 24: 2, 28: 2.5, 32: 3})
    m = L + W
    cx, cy = px - m, m
    h = g.by({16: 1.25, 20: 1.5, 24: 2, 28: 2, 32: 2.5})   # v1.9 (user): a little thicker
    handle = poly_set([(0, px - 2 * h), (2 * h, px), (cx + h, cy + h), (cx - h, cy - h)])
    g.shape(handle, _W6_WOOD)                                # and a lighter wood
    head = poly_set([(cx + L + W, cy + L - W), (cx + L - W, cy + L + W), (cx - L - W, cy - L + W), (cx - L + W, cy - L - W)])
    head = {(x, y) for x, y in head if 0 <= x < px and 0 <= y < px}
    head = {(x, y) for x, y in head if sum((x + dx, y + dy) in head for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) > 1}
    g.pixels(head, _W6_S62)


@icon("bookmark")
def _(g):
    px = g.px
    a, b = g.p(4), px - g.p(4)
    top, bot = g.p(1), px - g.p(1)
    n = (b - a) // 2
    pix = {(x, y) for x in range(a, b) for y in range(top, bot)
           if not (y >= bot - n + abs(x + .5 - (a + b) / 2) - .5 and abs(x + .5 - (a + b) / 2) < n)}
    pix = {(x, y) for x in range(a, b) for y in range(top, bot) if y < bot - (n - int(abs(x + .5 - (a + b) / 2)))}
    g.shape(pix, _W6_R6)


@icon("pin")
def _(g):
    """A pushpin at 45 degrees: red cap, collar and body, a dark needle down left."""
    px = g.px
    s = math.sqrt(.5)
    f = px / 24 * 1.3
    tx, ty = 1, px - 1

    def P(u, v):
        return (tx + (u + v) * s * f, ty + (-u + v) * s * f)
    outline = [(5.5, -5), (7.5, -5), (7.5, -2.5), (12.5, -2.5), (12.5, -4.5), (15.5, -4.5),
               (15.5, 4.5), (12.5, 4.5), (12.5, 2.5), (7.5, 2.5), (7.5, 5), (5.5, 5)]
    body = poly_set([P(u, v) for u, v in outline])
    body = {(x, y) for x, y in body if 0 <= x < px and 0 <= y < px}
    n = round(5.8 * s * f)
    needle = {(tx + i, ty - i) for i in range(n)}
    g.pixels(needle - body, _W6_S38)
    g.shape(body, _W6_R6)


def _w6_star(cx, cy, r, k):
    """A four point star about the px point (cx, cy): pixels where |dx| * |dy| stay small."""
    return {(x, y) for x in range(int(cx - r), int(cx + r) + 1) for y in range(int(cy - r), int(cy + r) + 1)
            if abs(x + .5 - cx) + abs(y + .5 - cy) <= r and (abs(x + .5 - cx) + .5) * (abs(y + .5 - cy) + .5) <= k}


@icon("sparkles")
def _(g):
    px = g.px
    r = g.by({16: 7, 20: 8, 24: 10, 28: 11, 32: 13})
    c = r + (1 if px >= 24 else 0)
    g.shape(_w6_star(c, px / 2, r, g.by({16: 5, 20: 7, 24: 9, 28: 11, 32: 14})), _W6_A6)
    a = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    for sy in (a + 1, px - a - 1):
        sx = px - a - 1
        g.pixels(rect_set(sx - a, sy, sx + a + 1, sy + 1) | rect_set(sx, sy - a, sx + 1, sy + a + 1), LETTER_INK)


@icon("tracing")
def _(g):
    """Tracing: a pale green area, its left and top edges traced in blue from a start vertex to an amber point."""
    px = g.px
    a, b = g.p(1.5), px - g.p(1.5)
    g.shape(rect_set(a, a, b, b), _W6_G85, _W6_G5)
    V = g.V
    g.pixels(rect_set(a, a, a + 1, b - V) | rect_set(a, a, b - V, a + 1), _W6_B5)
    g.rect_px(a - V // 2, b - V // 2 - 1, a - V // 2 + V, b - V // 2 - 1 + V, WHITE, True) if False else None
    g.rect_px(0, px - V, V, px, WHITE, True)
    d = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    g.shape(rect_set(px - d, 0, px, d), _W6_A5)


@icon("heart")
def _(g):
    px = g.px
    d = px // 2 + (px // 2) % 2
    c = px / 2
    r = d / 2
    top = g.p(2)
    L = disc_set(c - r + .5 * 0, top + r, d) if False else disc_set(c - r, top + r, d)
    R = disc_set(c + r, top + r, d)
    yv = int(top + r)
    V = {(x, y) for y in range(yv, px) for x in range(0, px) if abs(x + .5 - c) <= (px - y) - .5 and abs(x + .5 - c) < px / 2}
    pix = {(x, y) for x, y in (L | R | V) if 0 <= x < px and 0 <= y < px - g.p(1)}
    V2 = {(x, y) for y in range(yv, px) for x in range(px) if abs(x + .5 - c) <= (px - g.p(1.5) - y)}
    pix = {(x, y) for x, y in (L | R) if 0 <= x < px and y < px} | V2
    pix = {(x, y) for x, y in pix if 0 <= x < px}
    g.shape(pix, _W6_R6)
# ==== worker 6 end ====


# ==== worker 3 start ====
# Worker 3 (8.12.2026): tables, field types, calculators, code panels, signs,
# speech bubbles, label tags, keyboard, calendar, python: redrawn pixel by
# pixel (they kept pale double bands, mixed pixels and 2 px lines). Letters
# stay Inter text (g.units), every other mark is decided per size.
import colorsys as _w3_colorsys
_W3_FAM = {"red": 4, "brown": 26, "amber": 42, "green": 110, "teal": 178, "blue": 212, "purple": 266, "slate": 213}
_W3_STEP = (0.26, 0.38, 0.50, 0.62, 0.74, 0.85, 0.94)


def _w3_c(fam, step):
    """The palette colour (studio_sharp.palette) of a hue family at a lightness
    step 0 (darkest) .. 6 (palest), as the input that maps exactly onto it."""
    r, g, b = _w3_colorsys.hls_to_rgb(_W3_FAM[fam] / 360, _W3_STEP[step], 0.1 if fam == "slate" else 0.6)
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))


_W3_HEAD, _W3_HEAD_EDGE, _W3_HEAD_SEP = _w3_c("blue", 3), _w3_c("blue", 1), _w3_c("blue", 0)
_W3_GRID, _W3_PALE, _W3_HL = _w3_c("slate", 2), _w3_c("blue", 6), _w3_c("blue", 5)
_W3_KEY, _W3_KEY_LINE = _w3_c("blue", 5), _w3_c("blue", 1)
_W3_CALC, _W3_CALC_EDGE, _W3_SCREEN, _W3_KEYS = _w3_c("slate", 1), _w3_c("slate", 0), _w3_c("green", 4), _w3_c("slate", 6)
_W3_LINK = _w3_c("blue", 2)


def _w3_cut(pix, x0, y0, x1, y1):
    """A rectangle's set without its four corner pixels (a rounded corner)."""
    return pix - {(x0, y0), (x1 - 1, y0), (x0, y1 - 1), (x1 - 1, y1 - 1)}


def _w3_grid(g, x0, y0, colw, hf, rowh, cell=lambda c, r: WHITE, head=True, frame=_W3_GRID):
    """A table: a blue header hf rows high over a dark separator row, then rows
    of cells (rowh) and columns (colw) between 1 px grey lines.
    Returns (x0, y0, x1, y1) (x1, y1 exclusive)."""
    x1 = x0 + sum(colw) + len(colw) + 1
    y1 = y0 + (hf + 2 if head else 0) + sum(rowh) + len(rowh) + (0 if head else 1)
    yb = y0
    if head:
        g.shape(rect_set(x0, y0, x1, y0 + hf + 2), _W3_HEAD, _W3_HEAD_EDGE)
        g.rect_px(x0, y0 + hf + 1, x1, y0 + hf + 2, _W3_HEAD_SEP)
        yb = y0 + hf + 2
    else:
        g.rect_px(x0, y0, x1, y0 + 1, frame)
        yb = y0 + 1
    lines = set()
    y = yb
    for r, h in enumerate(rowh):
        x = x0 + 1
        for c, w in enumerate(colw):
            g.rect_px(x, y, x + w, y + h, cell(c, r))
            x += w + 1
        y += h
        lines |= rect_set(x0, y, x1, y + 1)
        y += 1
    x = x0
    lines |= rect_set(x, yb, x + 1, y1)
    for w in colw:
        x += w + 1
        lines |= rect_set(x, yb, x + 1, y1)
    g.pixels(lines, frame)
    return x0, y0, x1, y1


_W3_TABLE = {16: (1, (3, 4, 3), 1, 3, (2, 2, 2)), 20: (1, (4, 6, 4), 1, 4, (3, 3, 3)),
             24: (2, (5, 6, 5), 3, 4, (3, 3, 3)), 32: (2, (7, 10, 7), 4, 4, (5, 5, 5))}


def _w3_table(g, cell):
    x0, colw, y0, hf, rowh = g.by(_W3_TABLE)
    return _w3_grid(g, x0, y0, colw, hf, rowh, cell)


@icon("table")
def _(g):
    _w3_table(g, lambda c, r: _W3_PALE if c == 0 else WHITE)


@icon("table-column")
def _(g):
    _w3_table(g, lambda c, r: _W3_HL if c == 1 else WHITE)


@icon("table-row")
def _(g):
    _w3_table(g, lambda c, r: _W3_HL if r == 1 else WHITE)


@icon("table-join")
def _(g):
    """Join: two tables, their key rows (pale blue between dark lines) linked."""
    T = {16: (1, 6, 2, 1, 2, 2, 3, 2), 20: (1, 8, 2, 1, 3, 3, 3, 4), 24: (1, 10, 2, 3, 3, 3, 3, 4),
         32: (2, 13, 2, 4, 4, 4, 5, 6)}
    m, w, gap, y0, hf, r1, k, r2 = g.by(T)
    yk = y0 + hf + 2 + r1          # the line above the key row
    for x0 in (m, m + w + gap):
        x1 = x0 + w
        g.shape(rect_set(x0, y0, x1, y0 + hf + 2), _W3_HEAD, _W3_HEAD_EDGE)
        g.rect_px(x0, y0 + hf + 1, x1, y0 + hf + 2, _W3_HEAD_SEP)
        yb = yk + 1 + k + 1 + r2
        body = rect_set(x0, y0 + hf + 2, x1, yb + 1)
        g.pixels(body, WHITE)
        g.rect_px(x0 + 1, yk + 1, x1 - 1, yk + 1 + k, _W3_KEY)
        g.rect_px(x0 + 1, yk, x1 - 1, yk + 1, _W3_KEY_LINE).rect_px(x0 + 1, yk + k + 1, x1 - 1, yk + k + 2, _W3_KEY_LINE)
        g.pixels(rect_set(x0, y0 + hf + 2, x0 + 1, yb + 1) | rect_set(x1 - 1, y0 + hf + 2, x1, yb + 1)
                 | rect_set(x0, yb, x1, yb + 1), _W3_GRID)
    ym = yk + 1 + k // 2
    g.rect_px(m + w - 3, ym, m + w + gap + 3, ym + 1, _W3_LINK)


@icon("table-relations")
def _(g):
    """Relations: a parent table (pale rows) over a child table; a blue line
    from the parent to three of the child's rows."""
    T = {16: (0, 0, 8, 6, 2, 9, 6, 2, 1), 20: (0, 0, 10, 8, 2, 11, 6, 2, 2),
         24: (1, 1, 13, 10, 3, 14, 9, 2, 2), 32: (1, 1, 17, 13, 4, 18, 11, 3, 4)}
    px0, py0, px1, py1, hf, cx0, cy0, ch, rh = g.by(T)
    # parent: header and pale body
    g.shape(rect_set(px0, py0, px1, py0 + hf + 2), _W3_HEAD, _W3_HEAD_EDGE)
    g.rect_px(px0, py0 + hf + 1, px1, py0 + hf + 2, _W3_HEAD_SEP)
    g.shape(rect_set(px0, py0 + hf + 1, px1, py1), _W3_KEY, _W3_GRID)
    g.rect_px(px0, py0 + hf + 1, px1, py0 + hf + 2, _W3_HEAD_SEP)
    # child: header, a key row, white rows
    cx1 = g.px - 1
    g.shape(rect_set(cx0, cy0, cx1, cy0 + ch + 2), _W3_HEAD, _W3_HEAD_EDGE)
    g.rect_px(cx0, cy0 + ch + 1, cx1, cy0 + ch + 2, _W3_HEAD_SEP)
    y = cy0 + ch + 2
    mids = []
    frame = set()
    for i in range(3):
        g.rect_px(cx0 + 1, y, cx1 - 1, y + rh, _W3_KEY if i == 0 else WHITE)
        mids.append(y + rh // 2)
        y += rh
        frame |= rect_set(cx0, y, cx1, y + 1)
        y += 1
    frame |= rect_set(cx0, cy0 + ch + 2, cx0 + 1, y) | rect_set(cx1 - 1, cy0 + ch + 2, cx1, y)
    g.pixels(frame, _W3_GRID)
    # the relation: down from the parent, a branch to each row
    lx = (px0 + px1) // 2
    g.rect_px(lx, py1, lx + 1, mids[-1] + 1, _W3_LINK)
    for m in mids:
        g.rect_px(lx, m, cx0, m + 1, _W3_LINK)


# ---- calculator -------------------------------------------------------------
def _w3_calc(g):
    """The calculator in the lower right: a slate body, a green screen, keys;
    a halo round it over what lies below. Returns its pixels."""
    w, h, m = g.by({16: (7, 8, 1), 20: (8, 10, 2), 24: (9, 12, 2), 32: (12, 15, 2)})
    x0, y0 = g.px - m - w, g.px - m - h
    body = _w3_cut(rect_set(x0, y0, x0 + w, y0 + h), x0, y0, x0 + w, y0 + h)
    halo(g, body)
    g.shape(body, _W3_CALC, _W3_CALC_EDGE)
    sh = g.by({16: 1, 20: 2, 24: 3, 32: 3})
    g.rect_px(x0 + 2, y0 + 2, x0 + w - 2, y0 + 2 + sh, _W3_SCREEN)
    kh = 2 if g.px >= 32 else 1
    kw = (w - 5) // 2 if w % 2 else (w - 4) // 2 - 1
    kw = max(1, kw)
    keys = set()
    y = y0 + 2 + sh + 1
    while y + kh <= y0 + h - 1:
        keys |= rect_set(x0 + 2, y, x0 + 2 + kw, y + kh) | rect_set(x0 + w - 2 - kw, y, x0 + w - 2, y + kh)
        y += kh + 1
    g.pixels(keys, _W3_KEYS)
    return body


@icon("calc-field")
def _(g):
    T = {16: (1, (2, 7), 1, 2, (1, 1, 1)), 20: (1, (3, 9), 1, 2, (2, 2, 2)), 24: (2, (4, 10), 2, 2, (2, 2, 2)),
         32: (2, (6, 13), 2, 3, (3, 3, 3))}
    x0, colw, y0, hf, rowh = g.by(T)
    _w3_grid(g, x0, y0, colw, hf, rowh)
    _w3_calc(g)


_W3_RB, _W3_RG, _W3_RS, _W3_RA, _W3_RR = _w3_c("blue", 2), _w3_c("green", 3), _w3_c("amber", 5), _w3_c("amber", 4), _w3_c("red", 3)
_W3_RAMP = ((_W3_RB, _W3_RG, _W3_RS), (_W3_RG, _W3_RS, _W3_RA), (_W3_RS, _W3_RA, _W3_RR))


@icon("calc-raster")
def _(g):
    """Raster Calculator: a 3 x 3 raster (white lines between its cells) and the calculator."""
    cw, m = g.by({16: (3, 1), 20: (4, 1), 24: (4, 2), 32: (6, 2)})
    x0 = y0 = m
    n = 3 * cw + 4
    g.pixels(rect_set(x0, y0, x0 + n, y0 + n), _w3_c("amber", 1))
    for r in range(3):
        for c in range(3):
            x, y = x0 + 1 + c * (cw + 1), y0 + 1 + r * (cw + 1)
            g.rect_px(x, y, x + cw, y + cw, _W3_RAMP[r][c])
    lines = set()
    for i in (1, 2):
        v = x0 + i * (cw + 1)
        lines |= rect_set(v, y0 + 1, v + 1, y0 + n - 1) | rect_set(x0 + 1, v, x0 + n - 1, v + 1)
    g.pixels(lines, WHITE)
    _w3_calc(g)


@icon("calc-mesh")
def _(g):
    """Mesh Calculator: a mesh (a square cut by its diagonals into four
    triangles, white edges inside, a dark edge round it) and the calculator."""
    n, m = g.by({16: (11, 1), 20: (13, 1), 24: (15, 2), 32: (21, 2)})
    x0 = y0 = m
    cols = (_w3_c("blue", 3), _w3_c("green", 4), _w3_c("blue", 5), _w3_c("green", 3))
    parts = {c: set() for c in cols}     # one element per colour (per pixel made it very slow)
    for x in range(n):
        for y in range(n):
            a, b = y < x, y < n - 1 - x
            col = cols[0] if a and b else cols[1] if a else cols[3] if b else cols[2]
            parts[col].add((x0 + x, y0 + y))
    for col in cols:
        g.pixels(parts[col], col)
    g.pixels({(x0 + i, y0 + i) for i in range(n)} | {(x0 + n - 1 - i, y0 + i) for i in range(n)}, WHITE)
    g.pixels(rect_set(x0, y0, x0 + n, y0 + n) - rect_set(x0 + 1, y0 + 1, x0 + n - 1, y0 + n - 1), _w3_c("blue", 1))
    _w3_calc(g)


# ---- field types: chips -------------------------------------------------------
_W3_CHIP = {16: (1, 2, 15, 14), 20: (1, 3, 19, 17), 24: (2, 3, 22, 21), 32: (2, 4, 30, 28)}
_W3_TYPES = {"int": (_w3_c("blue", 2), _w3_c("blue", 0)), "text": (_w3_c("amber", 2), _w3_c("amber", 0)),
             "real": (_w3_c("teal", 1), _w3_c("teal", 0)), "binary": (_w3_c("slate", 1), _w3_c("slate", 0)),
             "json": (_w3_c("purple", 2), _w3_c("purple", 0))}


def _w3_chip(g, kind):
    x0, y0, x1, y1 = g.by(_W3_CHIP)
    fill, edge = _W3_TYPES[kind]
    g.shape(_w3_cut(rect_set(x0, y0, x1, y1), x0, y0, x1, y1), fill, edge)
    return x0, y0, x1, y1


def _w3_chip_text(text, size):
    def draw(g):
        _w3_chip(g, draw.kind)
        g.units(si._letters(text, size, 12 + 0.36 * size, "#ffffff"))
    return draw


for _w3_n, _w3_k, _w3_t, _w3_s in (("field-int", "int", "123", 11), ("field-text", "text", "Aa", 13),
                                    ("field-real", "real", "1.5", 12), ("field-binary", "binary", "01", 12.5)):
    _w3_f = _w3_chip_text(_w3_t, _w3_s)
    _w3_f.kind = _w3_k
    ICONS[_w3_n] = _w3_f


def _w3_bracket_rows(g):
    return g.by({16: (4, 12, 5, 1), 20: (5, 15, 6, 2), 24: (6, 18, 8, 2), 32: (8, 24, 11, 2)})


def _w3_brackets(kind):
    def draw(g):
        _w3_chip(g, kind)
        yt, yb, xl, s = _w3_bracket_rows(g)
        xr = g.px - 1 - xl
        pix = rect_set(xl, yt, xl + 1, yb) | rect_set(xl, yt, xl + 1 + s, yt + 1) | rect_set(xl, yb - 1, xl + 1 + s, yb)
        pix |= {(g.px - 1 - x, y) for x, y in pix}
        g.pixels(pix, WHITE)
    return draw


for _w3_n, _w3_k in (("field-array-int", "int"), ("field-array-text", "text"), ("field-array-real", "real")):
    ICONS[_w3_n] = _w3_brackets(_w3_k)


@icon("field-json")
def _(g):
    """JSON: white braces { } on a purple chip (a 1 px serif out at each end,
    the point one pixel out at the middle)."""
    _w3_chip(g, "json")
    yt, yb, xl, s = _w3_bracket_rows(g)
    xl += 1
    mid = (yt + yb) // 2
    pix = rect_set(xl, yt + 1, xl + 1, mid - 1) | rect_set(xl, mid + 1, xl + 1, yb - 1)
    pix |= rect_set(xl + 1, yt, xl + 2, yt + 1) | rect_set(xl + 1, yb - 1, xl + 2, yb)
    pix |= rect_set(xl - 1, mid - 1, xl, mid + 1)
    pix |= {(g.px - 1 - x, y) for x, y in pix}
    g.pixels(pix, WHITE)


# ---- calendar and clocks ---------------------------------------------------------
_W3_RED, _W3_RED_EDGE, _W3_RED_SEP = _w3_c("red", 3), _w3_c("red", 1), _w3_c("red", 0)
_W3_FRAME, _W3_PEG = _w3_c("slate", 2), _w3_c("slate", 1)


def _w3_calendar(g, x0, y0, x1, y1, hdr, pw, inset, red=True):
    """A calendar page: a header band (red, or white with a grey line under it),
    a white body with a grey edge, two pegs standing above the top edge."""
    if red:
        g.shape(rect_set(x0, y0, x1, y0 + hdr + 1), _W3_RED, _W3_RED_EDGE)
    g.shape(rect_set(x0, y0 + (hdr if red else 0), x1, y1), WHITE, _W3_FRAME)
    g.rect_px(x0, y0 + hdr, x1, y0 + hdr + 1, _W3_RED_SEP if red else _W3_FRAME)
    a = x0 + inset
    b = x1 - inset - pw
    top = y0 - 1
    bot = y0 + max(2, hdr // 2) + (0 if red else 0)
    g.pixels(rect_set(a, top, a + pw, bot) | rect_set(b, top, b + pw, bot), _W3_PEG)


@icon("field-date")
def _(g):
    x0, y0, x1, y1, hdr, pw, inset = g.by({16: (1, 2, 15, 15, 3, 1, 3), 20: (1, 2, 19, 19, 4, 2, 4),
                                           24: (2, 3, 22, 22, 5, 2, 4), 32: (2, 4, 30, 30, 7, 3, 6)})
    _w3_calendar(g, x0, y0, x1, y1, hdr, pw, inset)
    g.units(si._letters("31", 9.5, 18.6, "#3a3d42"))


def _w3_clock(g, cx, cy, d, face=None, edge=None):
    """A clock face (pale blue, grey edge), blue hands: up and to the right."""
    disc = disc_set(cx, cy, d)
    g.shape(disc, face or _w3_c("blue", 6), edge or _W3_FRAME)
    X, Y = int(cx), int(cy)
    if d % 2 == 0:
        X, Y = int(cx - .5), int(cy - .5)
    r = d // 2
    up, right = max(2, int(r * .62)), max(2, int(r * .5))
    g.pixels(rect_set(X, Y - up, X + 1, Y + 1) | rect_set(X, Y, X + right + 1, Y + 1), _w3_c("blue", 1))
    return disc


@icon("field-time")
def _(g):
    d = g.p(23) - g.p(1)
    _w3_clock(g, g.c, g.c, d)


@icon("field-datetime")
def _(g):
    x0, y0, x1, y1, hdr, pw, inset, d = g.by({16: (1, 2, 12, 14, 3, 1, 2, 9), 20: (1, 2, 15, 17, 4, 1, 3, 11),
                                              24: (1, 3, 18, 20, 5, 2, 3, 13), 32: (2, 4, 24, 27, 7, 2, 5, 17)})
    _w3_calendar(g, x0, y0, x1, y1, hdr, pw, inset)
    m = 1 if g.px < 24 else (1 if g.px == 24 else 2)
    c = g.px - m - d / 2
    disc = disc_set(c, c, d)
    halo(g, disc)
    _w3_clock(g, c, c, d)


@icon("calendar-time")
def _(g):
    x0, y0, x1, y1, hdr, pw, inset, d = g.by({16: (1, 2, 12, 14, 3, 1, 2, 9), 20: (1, 2, 15, 17, 4, 1, 3, 11),
                                              24: (1, 3, 18, 20, 5, 1, 3, 13), 32: (2, 4, 24, 27, 7, 1, 5, 17)})
    _w3_calendar(g, x0, y0, x1, y1, hdr, pw, inset, red=False)
    m = 1 if g.px <= 24 else 2
    c = g.px - m - d / 2
    disc = disc_set(c, c, d)
    halo(g, disc)
    _w3_clock(g, c, c, d, _w3_c("blue", 5))



@icon("field-bool")
def _(g):
    """Boolean: a green switch turned on, its white knob on the right."""
    x0, y0, x1, y1 = g.by({16: (1, 4, 15, 12), 20: (1, 5, 19, 15), 24: (2, 6, 22, 18), 32: (2, 8, 30, 24)})
    g.shape(capsule_set(x0, y0, x1, y1), _w3_c("green", 2), _w3_c("green", 0))
    d = (y1 - y0) - 4
    cx, cy = x1 - 2 - d / 2, (y0 + y1) / 2
    g.shape(disc_set(cx, cy, d), WHITE, _w3_c("slate", 2))

# ---- editor and console ------------------------------------------------------------
_W3_PANEL = {16: (1, 2, 15, 14, 2, 2), 20: (1, 3, 19, 17, 3, 2), 24: (2, 4, 22, 20, 3, 3), 32: (2, 5, 30, 27, 4, 4)}


def _w3_panel(g, fill, edge):
    """A window: a grey title bar over a dark body. Returns the rows and arm
    size for its glyph: (first row, last row, n)."""
    x0, y0, x1, y1, tb, n = g.by(_W3_PANEL)
    g.shape(rect_set(x0, y0, x1, y0 + tb + 1), _w3_c("slate", 3), _w3_c("slate", 1))
    g.shape(rect_set(x0, y0 + tb, x1, y1), fill, edge)
    return y0 + tb + 1, y1 - 2, n


def _w3_chevron(cx, yc, n, right=True):
    """A 45 degree chevron, tip at (cx, yc), arms n px long."""
    pix = {(cx - i if right else cx + i, yc - i) for i in range(n + 1)}
    return pix | {(x, 2 * yc - y) for x, y in pix}


@icon("code")
def _(g):
    """Code editor: a dark blue editor, </> in pale blue, pixel lines."""
    a, b, n = _w3_panel(g, _w3_c("blue", 0), _w3_c("slate", 0))
    yc = (a + b + 1) // 2
    w = 3 * (n + 1) + 2
    x = (g.px - w) // 2
    pix = _w3_chevron(x, yc, n, right=False)
    xs = x + n + 2
    pix |= {(xs + n - (i // 2), yc - n + i) for i in range(2 * n + 1)}
    pix |= _w3_chevron(x + w - 1, yc, n, right=True)
    g.pixels(pix, _w3_c("blue", 5))


@icon("terminal-2")
def _(g):
    """Console: a dark console, a white >_ prompt in pixel lines."""
    a, b, n = _w3_panel(g, _w3_c("slate", 0), _w3_c("slate", 0))
    yc = (a + b + 1) // 2
    x = g.by({16: 3, 20: 4, 24: 5, 32: 6})
    pix = _w3_chevron(x + n, yc, n, right=True)
    pix |= rect_set(x + n + 2, yc + n, x + n + 2 + 2 * n + 1, yc + n + 1)
    g.pixels(pix, WHITE)


@icon("brackets")
def _(g):
    """Regular expression: a grey chip, a white .* in pixels."""
    x0, y0, x1, y1 = _w3_chip(g, "binary")
    s = g.by({16: 1, 20: 2, 24: 2, 32: 3})
    # the star: a plus and its diagonals, 2s+1 wide, in the upper right
    n = 2 * s + 1
    cx, cy = (x0 + x1) // 2 + s, (y0 + y1) // 2 - s - 1
    star = {(cx + i, cy) for i in range(-s, s + 1)} | {(cx, cy + i) for i in range(-s, s + 1)}
    if s > 1:
        star |= {(cx + i, cy + i) for i in range(-s, s + 1)} | {(cx + i, cy - i) for i in range(-s, s + 1)}
    dot = s + (1 if g.px >= 24 else 0)
    dx, dy = (x0 + x1) // 2 - s - 2 - dot, (y0 + y1) // 2 + s + 1
    g.pixels(star | rect_set(dx, dy - dot + 1, dx + dot, dy + 1), WHITE)


@icon("api")
def _(g):
    """API: a blue tag across the square, white letters."""
    x0, y0, x1, y1 = g.by({16: (1, 3, 15, 13), 20: (1, 4, 19, 16), 24: (2, 6, 22, 19), 32: (2, 7, 30, 25)})
    g.shape(rect_set(x0, y0, x1, y1), _w3_c("blue", 2), _w3_c("blue", 0))   # square corners (round 3)
    u = 24 / g.px     # round 4: the letters centred on the tag (they sat a unit left)
    g.units(si._letters("API", 11, round((y0 + y1) / 2 * u + .36 * 11, 2), "#ffffff", x=round((x0 + x1) / 2 * u, 2)))


# ---- signs ------------------------------------------------------------------------
@icon("help-circle")
def _(g):
    d = g.p(23) - g.p(1)
    g.shape(disc_set(g.c, g.c, d), _w3_c("blue", 3), _w3_c("blue", 1))
    g.units(si._letters("?", 15, 17.4, "#ffffff"))


def _w3_triangle(px, t, b):
    """A warning triangle, rows t..b, its sides 2 rows per column, apex two
    pixels wide on the centre."""
    c = px // 2
    out = set()
    for r in range(t, b + 1):
        hw = 1 + (r - t) // 2
        out |= {(x, r) for x in range(c - hw, c + hw)}
    return out


@icon("alert-triangle")
def _(g):
    t, b = g.by({16: (1, 14), 20: (1, 18), 24: (2, 21), 32: (2, 29)})
    g.shape(_w3_triangle(g.px, t, b), _w3_c("amber", 3), _w3_c("amber", 1))
    c = g.px // 2
    h = b - t
    bar, gap, dot = max(3, h * 3 // 10), 1, 2
    # round 3 (user: the "!" sat high): its middle on the triangle's centroid, 2/3 down
    top = t + int(2 * h / 3 - (bar + gap + dot) / 2 + .5)
    g.pixels(rect_set(c - 1, top, c + 1, top + bar) | rect_set(c - 1, top + bar + gap, c + 1, top + bar + gap + dot),
             _w3_c("slate", 0))


@icon("hexagon-letter-q")
def _(g):
    x0, x1, t, b, hw0 = g.by({16: (1, 15, 1, 14, 1), 20: (1, 19, 1, 18, 1), 24: (2, 22, 3, 20, 2),
                              32: (2, 30, 2, 29, 2)})
    c, H = g.px // 2, (x1 - x0) // 2
    hexa = set()
    for r in range(t, b + 1):
        k = min(r - t, b - r)
        hw = min(H, hw0 + 2 * k)
        hexa |= {(x, r) for x in range(c - hw, c + hw)}
    g.shape(hexa, _w3_c("green", 1), _w3_c("green", 0))
    g.units(si._letters("Q", 12, 16.4, "#ffffff"))


# ---- speech bubbles -----------------------------------------------------------------
# x0, y0, x1, y1 (body, exclusive ends), tail x offset, tail rows. Round 3: the
# body is an even number of px each way, like its dots (2 px, 4 px at 32), so they centre exactly.
_W3_BUBBLE = {16: (1, 1, 15, 13, 3, 3), 20: (1, 2, 19, 16, 4, 4), 24: (2, 2, 22, 18, 4, 4), 32: (2, 3, 30, 23, 6, 5)}


def _w3_bubble(g, fill, edge):
    x0, y0, x1, y1, xa, wt = g.by(_W3_BUBBLE)
    pix = rect_set(x0, y0, x1, y1)   # square corners (round 3, user)
    for i in range(wt):
        pix |= {(x, y1 + i) for x in range(x0 + xa - 1, x0 + xa + wt - 1 - i)}
    g.shape(pix, fill, edge)
    return x0, y0, x1, y1


@icon("message-question")
def _(g):
    _w3_bubble(g, _w3_c("blue", 3), _w3_c("blue", 1))
    g.units(si._letters("?", 13, 14.7, "#ffffff"))


@icon("message")
def _(g):
    x0, y0, x1, y1 = _w3_bubble(g, _w3_c("blue", 4), _w3_c("blue", 1))
    k = 1 if g.px < 24 else 0
    rows = ((y0 + y1) // 2 - 2 + k, (y0 + y1) // 2 + 1 + k) if g.px < 32 else ((y0 + y1) // 2 - 3, (y0 + y1) // 2 + 2)
    m = g.by({16: 3, 20: 4, 24: 4, 32: 5})
    g.rect_px(x0 + m, rows[0], x1 - m, rows[0] + 1, _w3_c("blue", 1))
    g.rect_px(x0 + m, rows[1], x1 - m - (x1 - x0) // 4, rows[1] + 1, _w3_c("blue", 1))


@icon("message-dots")
def _(g):
    x0, y0, x1, y1 = _w3_bubble(g, _w3_c("blue", 4), _w3_c("blue", 1))
    s = 2 if g.px < 32 else 4
    gap = g.by({16: 1, 20: 2, 24: 2, 32: 3})
    w = 3 * s + 2 * gap
    x = x0 + (x1 - x0 - w) // 2    # centred on the body (equal margins: widths are even)
    y = y0 + (y1 - y0 - s) // 2
    pix = set()
    for i in range(3):
        pix |= rect_set(x + i * (s + gap), y, x + i * (s + gap) + s, y + s)
    g.pixels(pix, _w3_c("slate", 0))


# ---- label tags ---------------------------------------------------------------------
def _w3_tag_set(xl, xb, t, b):
    """A tag: a body from column xl to xb at its top and bottom rows, its
    right end pointed, the sides of the point 2 rows per column."""
    out = set()
    for r in range(t, b + 1):
        k = min(r - t, b - r)
        out |= {(x, r) for x in range(xl, xb + 1 + k // 2)}
    return out


@icon("abc")
def _(g):
    xl, xb, t, b = g.by({16: (0, 12, 3, 12), 20: (0, 15, 3, 16), 24: (1, 18, 4, 19), 32: (1, 24, 5, 26)})
    g.shape(_w3_tag_set(xl, xb, t, b), _w3_c("amber", 4), _w3_c("amber", 1))
    g.units(si._abc(10.6, 15.2, 9, "#26292d", gap=0.05))


@icon("label")
def _(g):
    xl, xb, t, b = g.by({16: (1, 11, 4, 11), 20: (1, 14, 5, 14), 24: (2, 17, 7, 16), 32: (2, 23, 9, 22)})
    g.shape(_w3_tag_set(xl, xb, t, b), _w3_c("slate", 5), _w3_c("slate", 2))
    m = (t + b) // 2
    hx = xb - 1
    if g.px < 24:
        g.pixels({(hx, m)}, _w3_c("slate", 1))
    else:
        g.pixels({(hx, m - 1), (hx - 1, m), (hx + 1, m), (hx, m + 1)}, _w3_c("slate", 1))


# ---- keyboard ---------------------------------------------------------------------
@icon("keyboard")
def _(g):
    x0, x1, kh, kw = g.by({16: (1, 15, 1, 1), 20: (1, 19, 2, 2), 24: (2, 22, 2, 2), 32: (2, 30, 3, 3)})
    H = 2 + 4 + 3 * kh
    y0 = (g.px - H) // 2
    g.shape(rect_set(x0, y0, x1, y0 + H), _w3_c("slate", 3), _w3_c("slate", 1))
    W = x1 - x0 - 2
    # the most keys that leave equal margins (a 2 px gap when 1 px gaps cannot)
    n, gap = next((n, gap) for gap in (1, 2) for n in range((W - 1) // (kw + gap), 1, -1)
                  if (W - (n * kw + (n - 1) * gap)) % 2 == 0)
    total = n * kw + (n - 1) * gap
    left = x0 + 1 + (W - total) // 2
    keys = set()
    for row in range(2):
        y = y0 + 2 + row * (kh + 1)
        for i in range(n):
            keys |= rect_set(left + i * (kw + gap), y, left + i * (kw + gap) + kw, y + kh)
    y = y0 + 2 + 2 * (kh + 1)
    keys |= rect_set(left + kw + gap, y, left + total - kw - gap, y + kh)
    g.pixels(keys, WHITE)


# ---- python -----------------------------------------------------------------------------
@icon("brand-python")
def _(g):
    """Python: two interlocking blocks, blue and yellow, each with an eye."""
    P = g.p
    blue = rect_set(P(7), P(2), P(17), P(8)) | rect_set(P(2), P(8), P(17), P(12)) | rect_set(P(2), P(12), P(7), P(18))
    yellow = {(g.px - 1 - x, g.px - 1 - y) for x, y in blue}
    g.shape(blue, _w3_c("blue", 3), _w3_c("blue", 1))
    g.shape(yellow, _w3_c("amber", 3), _w3_c("amber", 1))
    e = 1 if g.px < 24 else 2
    ex, ey = P(9.5), P(4.5)
    eye = rect_set(ex, ey, ex + e, ey + e)
    g.pixels(eye, _w3_c("blue", 1))
    g.pixels({(g.px - 1 - x, g.px - 1 - y) for x, y in eye}, _w3_c("amber", 1))


# ==== worker 3 end ====


# ==== round 2 start ====
# ---- round 2 (user review, 8.12.2026): curved where the object is round ------
# The user's exceptions to "squares and 45 degree cuts": drums are real
# cylinders (oval lid, round bottom), folders, maps and boxes get stepped
# round corners and folds, as the circle round the About i. Still flat, every
# line 1 px, every pixel solid. Later registrations replace the earlier ones.

def _r2_ell(x0, y0, x1, y1, fat=0.08):
    """The ellipse inscribed in the box [x0, x1) x [y0, y1) (pixel centres)."""
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    return {(x, y) for x in range(int(x0), int(x1)) for y in range(int(y0), int(y1))
            if ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1 + fat}


def _r2_round(pix, keep=()):
    """`pix` with its convex corner pixels taken off (a 1 px round corner)."""
    out = set(pix)
    for x, y in pix:
        if (x, y) in keep:
            continue
        h = ((x - 1, y) in pix) + ((x + 1, y) in pix)
        v = ((x, y - 1) in pix) + ((x, y + 1) in pix)
        if h == 1 and v == 1 and not (((x - 1, y) in pix and (x + 1, y) in pix) or ((x, y - 1) in pix and (x, y + 1) in pix)):
            diag = sum((x + dx, y + dy) in pix for dx in (-1, 1) for dy in (-1, 1))
            if diag == 1:
                out.discard((x, y))
    return out


def _r2_mirror_x(pix, px):
    return {(px - 1 - x, y) for x, y in pix}


# ---- drums: a real cylinder ----------------------------------------------------
def _w2_drum(g, X0, X1, Y0, Y1, c, H, body, lid, bands=()):  # noqa: F811 (replaces worker 2's)
    """A cylinder: an oval lid H px high, straight sides, a round bottom the
    same oval; bands follow the lid's lower curve (their lowest row y)."""
    e = edge_of(body)
    top = _r2_ell(X0, Y0, X1, Y0 + H)
    bottom = _r2_ell(X0, Y1 - H, X1, Y1)
    drum = top | bottom | rect_set(X0, Y0 + H // 2, X1, Y1 - H // 2)
    first = g.step + 1
    cx, rx, ry = (X0 + X1) / 2, (X1 - X0) / 2 - .5, H / 2 - .5
    g.shape(drum, body)
    g.shape(top, lid, edge=e)
    ovals = [({(x, y) for x, y in peel(top, 1) if y + .5 > Y0 + H / 2 and X0 < x < X1 - 1},
              cx, Y0 + H / 2, rx, ry, True)]
    for y in bands:
        oval = _r2_ell(X0, y - H + 1, X1, y + 1)
        mid = y - H / 2 + .5
        arc = {(x, yy) for x, yy in peel(oval, 1) if yy + .5 > mid and X0 < x < X1 - 1}
        g.pixels(arc, e)
        ovals.append((arc, cx, y + 1 - H / 2, rx, ry, True))
    g.curves_in(drum, first, ovals, (X0, X1, Y0, Y1, H))


@icon("database")
def _(g):
    """A wide blue cylinder: a lighter oval lid, two bands."""
    px = g.px
    H = g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 9})
    Y0, Y1 = 1, px - 1
    span = (Y1 - 1) - (Y0 + H - 1)
    _w2_drum(g, 1, px - 1, Y0, Y1, 0, H, _w2_DB, _w2_DB_LID,
             (Y0 + H - 1 + round(span / 3), Y0 + H - 1 + round(2 * span / 3)))


# ---- folded map: three panels, zigzag top and bottom -----------------------------
def _w1_map(g, X0, Y0, X1, Y1):  # noqa: F811 (replaces worker 1's)
    """A folded map from X0: three panels (the middle one darker), each a
    parallelogram whose top and bottom slope 1 row in 2 columns, so the
    sheet zigzags; the folds are 1 px lines."""
    w = max(4, (X1 - X0 - 1) // 3)
    w -= w % 2
    o = w // 2
    edge = _w1("#458738")
    sheet, panels = set(), []
    for i in range(3):
        a = X0 + i * w
        part = set()
        for x in range(a, a + w + 1):
            k = (x - a) // 2
            t = Y0 + (o - k if i != 1 else k)
            b = Y1 - 1 - (k if i != 1 else o - k)
            part |= {(x, y) for y in range(t, b + 1)}
        panels.append(part)
        sheet |= part
    e = _w4_edge(sheet)
    folds = {(X0 + i * w, y) for i in (1, 2) for y in range(Y0, Y1) if (X0 + i * w, y) in sheet}
    for i, part in enumerate(panels):
        g.pixels(part - e - folds, _w1("#6cbc5c") if i == 1 else _w1("#92cd86"))
    g.pixels(e | folds, edge)
    return sheet


@icon("map")
def _(g):
    px = g.px
    w = (px - 2) // 3
    w -= w % 2
    X0 = (px - (3 * w + 1)) // 2
    o = w // 2
    _w1_map(g, X0, g.p(2), X0 + 3 * w + 1, px - g.p(2) + (1 if o % 2 else 0))


@icon("map-2")
def _(g):
    px = g.px
    under = _w1_map(g, 0, g.p(1), g.p(20), g.p(19))
    d = g.by({16: 7, 20: 9, 24: 9, 28: 11, 32: 11})
    _w1_pin(g, px - 1 - d // 2, px - 1 - d - d // 2 + 1, d, under)


# ---- GeoPackage: a cardboard box with its tape ---------------------------------------
@icon("package")
def _(g):
    px = g.px
    W = px - 2 - (px - 2) % 4
    D = g.by({16: 6, 20: 8, 24: 10, 28: 12, 32: 14})
    x0 = (px - W) // 2
    y0 = (px - (W // 2 + D)) // 2
    box = _w4_box(g, x0, y0, W, D, *_w4_KRAFT)
    H = W // 2
    c = x0 + W // 2
    # the tape: across the top face from the middle of its back left edge to
    # the middle of its front right edge (1 row in 2 columns), then down the right side
    xa, ya = (x0 + c) // 2, y0 + H // 4
    xb = (c + x0 + W) // 2
    tape = {(x, ya + (x - xa) // 2) for x in range(xa + 1, xb)}
    yb = max(y for x, y in tape if x == xb - 1)
    side = {(xb - 1, y) for y in range(yb + 1, y0 + H + D) if (xb - 1, y + 1) in box}
    g.pixels((tape | side) - _w4_edge(box), "#8a5a35")


# ---- open folder ---------------------------------------------------------------------
@icon("folder-open")
def _(g):
    """The folder's back with its tab, the front flap open towards the viewer
    (its sides slope 2 rows a column), round corners."""
    px = g.px
    x0, x1 = 0 if px < 20 else 1, px - (0 if px < 20 else 1)
    y0, y1 = g.p(3), px - g.p(3)
    tw = g.by({16: 6, 20: 7, 24: 8, 28: 10, 32: 11})
    th = g.by({16: 2, 20: 2, 24: 2, 28: 3, 32: 3})
    fh = g.by({16: 7, 20: 8, 24: 10, 28: 12, 32: 13})
    s = (fh - 1) // 2
    tab = {(x, y) for y in range(y0, y0 + th + 1) for x in range(x0, x0 + tw + (y - y0))}
    back = _r2_round(rect_set(x0, y0 + th, x1 - s, y1) | tab)
    g.shape(back, _W6_A7, _W6_A38)
    fy = y1 - fh
    front = {(x, y) for y in range(fy, y1) for x in range(x0 + (y1 - 1 - y) // 2, x1 - s + (y1 - 1 - y) // 2)}
    g.shape(_r2_round(front), _W6_A6, _W6_A38)


# ---- Labels: abc inside its tag ---------------------------------------------------
@icon("abc")
def _(g):
    xl, xb, t, b = g.by({16: (0, 12, 3, 12), 20: (0, 15, 3, 16), 24: (1, 18, 4, 19), 32: (1, 24, 5, 26)})
    g.shape(_w3_tag_set(xl, xb, t, b), _w3_c("amber", 4), _w3_c("amber", 1))
    u = 24 / g.px
    pad = 1 if g.px < 28 else 2
    room_w = (xb - xl - 1 - 2 * pad) * u
    room_h = (b - t - 1 - 2 * pad) * u
    gap = 0.05
    size = min(room_w / (sum(si._ABC_WIDTHS) + 2 * gap), room_h / .74)
    cx = (xl + 1 + xb) / 2 * u
    cy = (t + b + 1) / 2 * u
    g.units(si._abc(round(cx, 2), round(cy + .37 * size, 2), round(size, 2), "#26292d", gap=gap))


# ---- calculators: larger raster / mesh and calculator -------------------------------
def _w3_calc(g):  # noqa: F811 (replaces worker 3's)
    w, h, m = g.by({16: (8, 9, 0), 20: (9, 11, 0), 24: (11, 13, 0), 32: (14, 17, 1)})
    x0, y0 = g.px - m - w, g.px - m - h
    body = _w3_cut(rect_set(x0, y0, x0 + w, y0 + h), x0, y0, x0 + w, y0 + h)
    halo(g, body)
    g.shape(body, _W3_CALC, _W3_CALC_EDGE)
    sh = g.by({16: 1, 20: 2, 24: 2, 32: 3})
    g.rect_px(x0 + 2, y0 + 2, x0 + w - 2, y0 + 2 + sh, _W3_SCREEN)
    kh = 2 if g.px >= 32 else 1
    inner = w - 4
    kw = 1 if inner < 5 else (inner - 1) // 2 if inner % 2 else (inner - 2) // 3
    cols = 2 if inner < 7 or inner % 2 else 3
    if cols == 2:
        kw = (inner - 1) // 2 if (inner - 1) % 2 == 0 else (inner - 3) // 2
    left = x0 + 2 + (inner - (cols * kw + cols - 1)) // 2
    keys = set()
    y = y0 + 2 + sh + 1
    while y + kh <= y0 + h - 2:
        for i in range(cols):
            keys |= rect_set(left + i * (kw + 1), y, left + i * (kw + 1) + kw, y + kh)
        y += kh + 1
    g.pixels(keys, _W3_KEYS)
    return body


@icon("calc-raster")
def _(g):
    """Raster Calculator: a 3 x 3 raster filling most of the square, the calculator over its corner."""
    cw, m = g.by({16: (4, 0), 20: (5, 0), 24: (6, 1), 32: (8, 1)})
    x0 = y0 = m
    n = 3 * cw + 4
    g.pixels(rect_set(x0, y0, x0 + n, y0 + n), _w3_c("amber", 1))
    for r in range(3):
        for c in range(3):
            x, y = x0 + 1 + c * (cw + 1), y0 + 1 + r * (cw + 1)
            g.rect_px(x, y, x + cw, y + cw, _W3_RAMP[r][c])
    lines = set()
    for i in (1, 2):
        v = x0 + i * (cw + 1)
        lines |= rect_set(v, y0 + 1, v + 1, y0 + n - 1) | rect_set(x0 + 1, v, x0 + n - 1, v + 1)
    g.pixels(lines, WHITE)
    _w3_calc(g)


@icon("calc-mesh")
def _(g):
    n, m = g.by({16: (15, 0), 20: (19, 0), 24: (21, 1), 32: (29, 1)})
    x0 = y0 = m
    cols = (_w3_c("blue", 3), _w3_c("green", 4), _w3_c("blue", 5), _w3_c("green", 3))
    parts = {c: set() for c in cols}     # one element per colour (per pixel made it very slow)
    for x in range(n):
        for y in range(n):
            a, b = y < x, y < n - 1 - x
            col = cols[0] if a and b else cols[1] if a else cols[3] if b else cols[2]
            parts[col].add((x0 + x, y0 + y))
    for col in cols:
        g.pixels(parts[col], col)
    g.pixels({(x0 + i, y0 + i) for i in range(n)} | {(x0 + n - 1 - i, y0 + i) for i in range(n)}, WHITE)
    g.pixels(rect_set(x0, y0, x0 + n, y0 + n) - rect_set(x0 + 1, y0 + 1, x0 + n - 1, y0 + n - 1), _w3_c("blue", 1))
    _w3_calc(g)


# ---- Results Viewer: narrower ticks, clear of the lines -------------------------------
@icon("list-check")
def _(g):
    n = g.by({16: 1, 20: 2, 24: 2, 28: 3, 32: 3})
    vx = g.p(1) + n
    end = vx + n + 1                      # the tick's right edge
    for y in (5, 12, 19):
        row = g.span(y, 1)[0]
        vy = row + n                      # the tip, n rows under the line's row
        tick = {(vx - i, vy - i) for i in range(n + 1)} | {(vx + (i + 1) // 2, vy - i) for i in range(2 * n + 2)}
        g.pixels(tick, GREEN_V)
        g.rect_px(end + 2, row, g.p(23), row + 1, LINE)


# ---- GPS: a pointed arrow centred in its disc, symmetric about its diagonal -----------
@icon("gps")
def _(g):
    """Round 3 (user: "sharp and pointy, as it was before, but more in the
    centre"): a 1 px tip on the NE-SW diagonal, its front sides in 2:1
    steps, its back sides at slope `sb` to the notch `back` px behind the
    tip; one half drawn and mirrored about the diagonal, the box centred."""
    px = g.px
    g.shape(disc_set(px / 2, px / 2, px - 2), BLUE)
    back = g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 10})
    sb = .34
    half = set()   # tip pixel at (0, 0); axis x + y = 0; the upper left half
    for x in range(-px, 1):
        for y in range(-1, px):
            X, Y = x + .5, y + .5
            if x + y <= 0 and Y >= .5 + (.5 - X) / 2 - .01 and Y <= .5 + back - (.5 - back - X) * sb + .01:
                half.add((x, y))
    arrow = half | {(-y, -x) for x, y in half}
    xs = [x for x, _ in arrow]
    dx = (px - 1 - (min(xs) + max(xs))) // 2
    g.pixels({(x + dx, y + px - 1 - dx) for x, y in arrow}, WHITE)


# ---- group of layers: a layer with its children on tree branches ----------------------
@icon("group-layers")
def _(g):
    """A group as the Layers panel shows it: the group (a stack of two
    layers) on top and, on 1 px tree branches under its left side, two
    layer rows (round-cornered bars)."""
    px = g.px
    Wp = px - 4
    off = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    hb = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    x0 = 2
    green = _w4_diamond(x0, off, Wp)
    g.shape(green, LAYER_GREEN)
    g.shape(_w4_diamond(x0, 0, Wp), YELLOW)
    trunk = x0 + Wp // 4
    top = max(y for x, y in green if x == trunk) + 1
    b2 = px - 1                          # the lower bar's last row
    b1 = b2 - hb - 1
    bx = trunk + 3
    for last, col in ((b1, "#6193c9"), (b2, LAYER_GREEN)):
        y0 = last - hb + 1
        g.pixels(rect_set(trunk + 1, y0 + hb // 2, bx - 1, y0 + hb // 2 + 1), LINE)
        g.shape(_r2_round(rect_set(bx, y0, px, last + 1)), col)
    g.pixels(rect_set(trunk, top, trunk + 1, b2 - hb + 1 + hb // 2 + 1), LINE)


# ---- Python: the eyes in the middle of each head ---------------------------------------
@icon("brand-python")
def _(g):
    """Python: two interlocking blocks, blue and yellow, each eye centred in its head."""
    P = g.p
    a, b, l, r = P(2), P(8), P(7), P(17)
    blue = rect_set(l, a, r, b) | rect_set(P(2), b, r, P(12)) | rect_set(P(2), P(12), l, P(18))
    yellow = {(g.px - 1 - x, g.px - 1 - y) for x, y in blue}
    g.shape(blue, _w3_c("blue", 3), _w3_c("blue", 1))
    g.shape(yellow, _w3_c("amber", 3), _w3_c("amber", 1))
    # the head: rows a+1 .. b-1 under its top edge, columns l+1 .. r-2 inside its edges
    rows, cols = (b - 1) - (a + 1), (r - 2) - (l + 1)
    eh = 1 + (rows % 2 == 0) if g.px < 24 else 2 + (rows % 2)
    ew = 1 + (cols % 2 == 0) if g.px < 24 else 2 + (cols % 2)
    ey, ex = a + 1 + (rows - eh) // 2, l + 1 + (cols - ew) // 2
    eye = rect_set(ex, ey, ex + ew, ey + eh)
    g.pixels(eye, _w3_c("blue", 1))
    g.pixels({(g.px - 1 - x, g.px - 1 - y) for x, y in eye}, _w3_c("amber", 1))


# ---- magnifiers: plus and minus clear of the rim ------------------------------------
@icon("zoom-in")
def _(g):
    X, Y, d = _glass(g)
    g.pixels(_w5_mark(g, X, Y, int(d * .25), True), ZOOM_BLUE)


@icon("zoom-out")
def _(g):
    X, Y, d = _glass(g)
    g.pixels(_w5_mark(g, X, Y, int(d * .25), False), ZOOM_BLUE)


# ---- Colors: a fan of three swatches round one pivot ---------------------------------
@icon("color-swatch")
def _(g):
    """A colour fan pinned at its lower left corner: a blue swatch standing,
    an amber one at 45 degrees, a red one lying; round outer ends, a pivot."""
    px = g.px
    cw = g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 9})
    L = px - g.by({16: 1, 20: 2, 24: 2, 28: 3, 32: 3})
    blue = _r2_round(rect_set(0, px - L, cw, px), keep={(x, px - 1) for x in range(cw)})
    red = _r2_round(rect_set(0, px - cw, L, px), keep={(0, y) for y in range(px)})
    amber = set()
    for x in range(px):
        for y in range(px):
            u, v = x + .5, px - y - .5          # from the lower left corner
            # as wide as the others across its 45 degree length, as long
            if abs(u - v) <= cw * .72 and u + v <= L * 1.38 and u + v >= cw:
                amber.add((x, y))
    amber = _r2_round(amber)
    g.shape(blue, _W6_B6)
    _w6_halo(g, amber, blue)
    g.shape(amber, _W6_A6)
    _w6_halo(g, red, blue | amber)
    g.shape(red, _W6_R6)
    p = 1 if px < 24 else 2
    c0 = (cw - p) // 2
    g.pixels(rect_set(c0, px - cw + c0, c0 + p, px - cw + c0 + p), WHITE)
# ==== round 2 end ====


# ==== round 3 start ====
# Round 3 (8.12.2026, user review of the side branch). Most fixes are made
# in place above (marked "round 3"); new drawings follow.

def _r3_tab(S, d, neck, nh):
    """A jigsaw knob in edge coordinates (u along an S px edge, v outward
    from it): a neck `neck` px wide and nh px long, then a round head d px wide."""
    c, r2 = S / 2, (d / 2) ** 2 + d * .08
    out = set()
    for u in range(S):
        for v in range(nh + d):
            if (v < nh and abs(u + .5 - c) < neck / 2) or (u + .5 - c) ** 2 + (v + .5 - nh - d / 2) ** 2 <= r2:
                out.add((u, v))
    return out


@icon("puzzle")
def _(g):
    """A puzzle piece (user: the old one looked weird): a square body with a
    round knob on a neck on its top and left sides (the lower right corner
    stays free for a badge). Odd body, odd head: the knob centred exactly."""
    px = g.px
    S, d, neck, nh = g.by({16: (9, 5, 3, 0), 20: (11, 5, 3, 1), 24: (15, 5, 3, 1), 28: (17, 7, 3, 1),
                           32: (19, 7, 3, 1)})
    depth = nh + d
    m = (px - S - depth) // 2
    X0 = Y0 = m + depth
    t = _r3_tab(S, d, neck, nh)
    pix = rect_set(X0, Y0, X0 + S, Y0 + S) | {(X0 + u, Y0 - 1 - v) for u, v in t} | {(X0 - 1 - v, Y0 + u) for u, v in t}
    g.shape(pix, _w1("#6cbc5c"), _w1("#458738"))
# ==== round 3 end ====


# ==== round 4 start ====
# Round 4 (9.12.2026, the user's review of v1.8 in QGIS). New drawings for:
# pan hand, open folder, home, deselect, history (a plain clock), clock
# ticks, list by data source, Add Group (lines), Move Feature, label
# tickets (no "abc": two soft lines), New Map View's pin, puzzle, API.
try:
    from .studio_pxkit import abc_lines as _r4_lines
except ImportError:  # imported on its own (tools/)
    from studio_pxkit import abc_lines as _r4_lines  # pylint: disable=import-error

_R4_EDGE_GREY = _w1("#758292")


# ---- 1. pan: a square with four arrowheads ------------------------------------------------
PAN_ARROW = "#7b848f"                    # a mid grey; a soft light grey on dark themes (DARK_SWAP)
DARK_SWAP[PAN_ARROW] = "#a3acb6"


@icon("hand-stop")
def _(g):
    """Pan (user, v1.8): a blue square (a 1 px border round a mid-blue fill)
    and four soft grey arrowheads, their bases 2 px narrower than the square,
    2 px clear of it, each ending in a 1 px point. Odd widths, so the icon is
    centred on a pixel column (exactly symmetric); every tip inside the square."""
    px = g.px
    d, gap = g.by({16: (5, 2), 20: (7, 2), 24: (9, 2), 28: (11, 2), 32: (13, 2)})
    C = px // 2 - 1                      # the middle column and row
    a, b = C - d // 2, C + d // 2 + 1    # the square's first and past-last pixel
    sq = rect_set(a, a, b, b)
    edge = peel(sq, 1)
    g.pixels(edge, _w3_c("blue", 1)).pixels(sq - edge, _w3_c("blue", 3))
    w, cx = d - 2, C + .5
    heads = (head_set(cx, a - gap, w, "u")[0] | head_set(cx, b + gap, w, "d")[0]
             | head_set(cx, a - gap, w, "l")[0] | head_set(cx, b + gap, w, "r")[0])
    g.pixels(heads, PAN_ARROW)


# ---- 2. open: an open folder, square corners ---------------------------------------------
@icon("folder-open")
def _(g):
    """The folder's back with its tab, the front flap open towards the viewer:
    a parallelogram whose sides slope 2 rows a column, its bottom on the
    back's bottom, its top reaching the right edge. Square corners."""
    px = g.px
    x0, x1 = 1, px - 1
    y0, y1 = g.p(3), px - g.p(3)
    tw = g.by({16: 6, 20: 7, 24: 8, 28: 10, 32: 11})
    th = g.by({16: 2, 20: 2, 24: 2, 28: 3, 32: 3})
    fh = g.by({16: 7, 20: 9, 24: 11, 28: 13, 32: 15})
    s = (fh - 1) // 2
    tab = {(x, y) for y in range(y0, y0 + th + 1) for x in range(x0, x0 + tw + (y - y0))}
    g.shape(rect_set(x0, y0 + th, x1 - s, y1) | tab, _W6_A7, _W6_A38)
    fy = y1 - fh
    front = {(x, y) for y in range(fy, y1) for x in range(x0 + (y1 - 1 - y) // 2, x1 - s + (y1 - 1 - y) // 2)}
    g.shape(front, _W6_A6, _W6_A38)


# ---- 3. home: a roof as tall as the walls ------------------------------------------------
@icon("home")
def _(g):
    """A house: a red 45 degree roof across the whole width (as tall as the
    walls below it), white walls under its eaves, a grey door."""
    px = g.px
    m = 1                         # a pixel clear of the square's sides
    c = px // 2
    top = 0 if px < 24 else 1
    K = c - m                     # roof rows: the 2 px apex widens a pixel each side a row
    roof = {(x, top + k) for k in range(K) for x in range(c - 1 - k, c + 1 + k)}
    e = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    wall = rect_set(m + e, top + K - 1, px - m - e, px - 1)
    g.shape(wall, WHITE, _R4_EDGE_GREY)
    g.shape(roof, _w1("#c75a52"), _w1("#8f352f"))
    dw = g.by({16: 2, 20: 4, 24: 4, 28: 6, 32: 6})
    dh = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    g.shape(rect_set(c - dw // 2, px - 1 - dh, c + dw // 2, px - 1), _w1("#96a0ad"), _w1("#596571"))


# ---- 4. deselect: the X inside the square --------------------------------------------------
@icon("deselect")
def _(g):
    """The selection (a yellow square, centred like Select's) crossed out by a
    red X wholly inside it, 1 px lines corner to corner with a margin."""
    px = g.px
    a = g.p(2)
    b = px - a
    g.shape(rect_set(a, a, b, b), SEL)
    mg = g.by({16: 3, 20: 4, 24: 5, 28: 6, 32: 7})
    L = b - a - 2 * mg
    x = {(a + mg + i, a + mg + i) for i in range(L)} | {(b - 1 - mg - i, a + mg + i) for i in range(L)}
    g.pixels(x, _w1("#a63e37"))   # a deep red: a 1 px X reads on yellow


# ---- 5 and 11. clocks: hour ticks; history is a plain clock ------------------------------
def _clock(g):  # noqa: F811 (replaces the earlier one: ticks at 12, 3, 6 and 9)
    d = g.p(23) - g.p(1)
    g.pixels(disc_set(g.c, g.c, d - 2 * g.T), WHITE)
    ring = ring_set(g.c, g.c, d, g.T)
    g.pixels(ring, BLUE)
    x0 = int(g.c - g.T // 2)                 # the hands' column and row
    ys = [y for x, y in ring if x == x0]
    lo, hi = min(ys) + 1, max(ys) - 1          # the face's first and last rows on that column
    n = g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3})
    ticks = (rect_set(x0, lo, x0 + 1, lo + n) | rect_set(x0, hi - n + 1, x0 + 1, hi + 1)
             | rect_set(lo, x0, lo + n, x0 + 1) | rect_set(hi - n + 1, x0, hi + 1, x0 + 1))
    g.pixels(ticks, BLUE)
    _clock_hands(g)


icon("clock")(_clock)
icon("history")(_clock)


# ---- 6. list by data source: the database drum ---------------------------------------------
ICONS["layers-source"] = ICONS["database"]


# ---- 7. groups (Layers panel and Add Group): a small tree --------------------------------
@icon("group-lines")
def _(g):
    """A layer group as the Layers panel shows it (round 5, user: a little
    more detail, still flat): the group's marker (amber) and its name as a
    line, a slate tree, under it two layers (blue, green markers) with
    their names as lines."""
    px = g.px
    n = g.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 8})
    x0 = 1
    tops = (1, (px - n) // 2, px - 1 - n)
    xi = x0 + n // 2 + 2                       # the layers' markers, indented
    tx = x0 + n // 2 - 1                       # the tree's trunk, under the group's marker
    mid = [t + n // 2 - 1 for t in tops]       # each row's middle (upper of two)
    g.rect_px(tx, tops[0] + n, tx + 1, mid[2] + 1, LINE)
    for k, (col, edge) in enumerate(((_w3_c("amber", 4), _w3_c("amber", 1)), (_w3_c("blue", 3), _w3_c("blue", 1)),
                                     (_w3_c("green", 3), _w3_c("green", 1)))):
        mx = x0 if k == 0 else xi
        if k:
            g.rect_px(tx + 1, mid[k], mx, mid[k] + 1, LINE)
        g.shape(rect_set(mx, tops[k], mx + n, tops[k] + n), col, edge)
        end = px - 1 if k < 2 else px - 1 - n
        g.rect_px(mx + n + 2, mid[k], end, mid[k] + 1, LINE)


# ---- 8. Move Feature: the square centred between its four arrowheads ------------------------
@icon("feat-move")
def _(g):
    px = g.px
    s = g.by({16: 6, 20: 8, 24: 10, 28: 12, 32: 12})
    w = g.by({16: 6, 20: 8, 24: 8, 28: 10, 32: 10})
    c = px / 2
    s, a = odd_axis(s, c)   # odd, on the pointed heads' axis
    g.shape(rect_set(a, a, a + s, a + s), SAGE)
    heads = (head_set(c, a - 1, w, "u")[0] | head_set(c, a + s + 1, w, "d")[0]
             | head_set(c, a - 1, w, "l")[0] | head_set(c, a + s + 1, w, "r")[0])
    g.pixels(heads, BLUE)


# ---- 9 and 14. label tickets: no letters, two soft lines ---------------------------------------
TICKET_FILL, TICKET_EDGE, TICKET_LINE = _w3_c("amber", 4), _w3_c("amber", 1), _w3_c("amber", 1)


def _r4_ticket(g, x0, t, x1, b, fill=TICKET_FILL, edge=TICKET_EDGE, ink=TICKET_LINE):
    """A label ticket in columns [x0, x1), rows t..b: a body with a pointed
    right end (its sides 2 rows a column; b - t made odd so the point is two
    rows, not a 1 px nub), two 1 px lines centred in it."""
    if (b - t) % 2 == 0:
        b -= 1
    xb = x1 - 1 - (b - t) // 4
    pix = _w3_tag_set(x0, xb, t, b)
    g.shape(pix, fill, edge)
    inside = g.inside - {(x, y) for x, y in g.inside if x > xb - 1}
    g.pixels(_r4_lines(inside, g.px), ink)
    return pix


def _tag_at(g, dx=0, dy=0, fill=TAG_FILL, letters=TAG_INK):  # noqa: F811 (replaces the abc tag)
    """The label ticket where the old tag stood (units 1..21.5 x 1.5..14.5),
    moved by whole units; red (Unplaced) with light lines."""
    red = fill != TAG_FILL
    _r4_ticket(g, g.p(1 + dx), g.p(1.5 + dy), g.p(22 + dx), g.p(14.5 + dy) - 1,
               fill if red else TICKET_FILL, edge_of(fill) if red else TICKET_EDGE,
               _w3_c("red", 5) if red else TICKET_LINE)


@icon("abc")
def _(g):
    """Labels: the ticket as large as the square allows."""
    px = g.px
    m = 0 if px < 24 else 1
    t, b = g.by({16: (2, 14), 20: (2, 18), 24: (3, 21), 28: (3, 25), 32: (4, 28)})
    _r4_ticket(g, m, t, px - m, b)


@icon("label-callout")
def _(g):
    """Callout: a yellow label whose wedge points down to the feature's dot; two lines in it."""
    X0, Y0, X1, Y1 = g.p(7), g.p(2), g.p(23), g.p(15)
    a, b = g.p(9), g.p(14)
    tx, ty = g.p(5), g.p(19)
    wedge = poly_set([(a, Y1 - 1), (b, Y1 - 1), (tx, ty)])
    g.shape(rect_set(X0, Y0, X1, Y1) | wedge, TICKET_FILL, TICKET_EDGE)
    g.pixels(_r4_lines(g.inside & rect_set(X0, Y0, X1, Y1 - 1), g.px), TICKET_LINE)
    g.dot(4, 20, RED, g.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 6}))


# ---- 10. New Map View: the pin up right, clear of the badge -------------------------------------
@icon("map-2")
def _(g):
    px = g.px
    under = _w1_map(g, 0, g.p(5), g.p(20), g.p(23))
    d = g.by({16: 7, 20: 9, 24: 9, 28: 11, 32: 11})
    _w1_pin(g, px - 1 - d // 2, 0, d, under)


# ---- 12. puzzle: gentle round knobs, matching holes ------------------------------------------------
def _r5_puzzle(g, hole=True):
    """A puzzle piece (round 5, user): a large square body, a round knob on
    its top and left sides standing a little out so it narrows slightly
    where it joins (a short neck), and one hole at the bottom centre: round
    at its top, narrower at its opening. Odd body with odd knob (even with
    even): each centred exactly."""
    px = g.px
    S, d, off, ko = g.by({16: (12, 4, 1, 2), 20: (14, 6, 1, 2), 24: (17, 7, 1.5, 2.5), 28: (19, 7, 1.5, 2.5),
                          32: (23, 9, 1.5, 3.5)})
    prot = math.ceil(ko + d / 2)
    m = max(0, (px - S - prot) // 2)
    X0 = Y0 = m + prot
    c = X0 + S / 2
    n = max(d - 4, 2)                         # the necks' and the hole's opening width
    pix = (rect_set(X0, Y0, X0 + S, Y0 + S)
           | disc_set(c, Y0 - ko, d) | rect_set(c - n / 2, Y0 - ko, c + n / 2, Y0)
           | disc_set(X0 - ko, c, d) | rect_set(X0 - ko, c - n / 2, X0, c + n / 2))
    if hole:
        pix -= disc_set(c, Y0 + S - off - 2, d - 2) | rect_set(c - n / 2, Y0 + S - off - 2, c + n / 2, Y0 + S)
    g.shape(pix, _w1("#6cbc5c"), _w1("#458738"))


icon("puzzle")(_r5_puzzle)
icon("puzzle~badged")(lambda g: _r5_puzzle(g, hole=False))   # under a badge: no hole beside the badge's cut


# ==== round 4 end ====


# ==== round 5 start ====
# Round 5 (9.12.2026, user): the no-symbol polygon hollow with vertex rings
# (like the line layer), a smoother "no symbols" sign.

@icon("layer-polygon")
def _(g):
    """A polygon layer (shown for "No symbols"): its outline only, 1 px in
    the line layer's slate, a cut corner, a hollow ring on each vertex."""
    px = g.px
    d = g.by({16: 5, 20: 5, 24: 5, 28: 7, 32: 7})
    a, b = d // 2, px - d // 2
    F = g.by({16: 6, 20: 6, 24: 7, 28: 8, 32: 9})
    body = _corner_cut(a, a, b, b, F, "tr")
    line = {(x, y) for x, y in body
            if any((x + dx, y + dy) not in body for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    ink = LETTER_INK            # light on dark themes, like the line layer (svg())
    rings, holes = set(), set()
    for x, y in ((a, a), (b - 1 - F, a), (b - 1, a + F), (b - 1, b - 1), (a, b - 1)):
        disc = disc_set(x + .5, y + .5, d)
        holes |= disc - peel(disc, 1)
        rings |= peel(disc, 1)
    g.pixels((line - holes) | rings, ink)


@icon("circle-off")
def _(g):
    """No symbols / none (round 5, user: smoother): a red ring and its slash,
    2 px (as ring arrows: a 1 px circle reads broken), the slash only inside."""
    px = g.px
    d = g.p(23) - g.p(1)
    disc = disc_set(g.c, g.c, d)
    ring = peel(disc, 2)
    inner = disc - ring
    x0 = min(x for x, _ in disc)
    slash = {(x0 + i + j, x0 + i) for i in range(px) for j in range(2)} & inner
    g.pixels(ring | slash, RED)
# ==== round 5 end ====


# ==== round 6 start ====
# 10.12.2026 (user): the map pin drawn per pixel, exactly symmetric, its
# white hole centred on the pin's axis (the vector drawing's hole sat off
# centre at some sizes): a round head, straight sides tangent to it down to
# a 2 px point, a 1 px edge, the hole ringed in deep red.
_R6_PIN = {16: (10, 10, 4), 20: (12, 12, 4), 24: (14, 15, 6), 28: (18, 16, 6), 32: (20, 18, 8)}  # head d, centre to point, hole
_R6_HOLE_RING = "#9b2f27"


@icon("map-pin")
def _r6_map_pin(g):
    px = g.px
    d, hs, dh = g.by(_R6_PIN)
    X = px // 2
    top = (px - (d // 2 + hs)) // 2
    cy = top + d // 2
    # the head, and the two straight sides tangent to it meeting at the point
    r = d / 2
    slope = r / math.sqrt(hs * hs - r * r)
    pin = disc_set(X, cy, d)
    for i in range(hs):
        if i + .5 < r * r / hs:   # above the tangent points: the head's own curve
            continue
        half = max(1, round((hs - i - .5) * slope + .25))  # a short 2 px point, no stem
        pin |= {(x, cy + i) for x in range(X - half, X + half)}
    g.shape(pin, RED)
    if px > 20:   # small pins: the ring filled the head
        g.pixels(disc_set(X, cy, dh + 2), _R6_HOLE_RING)
    g.pixels(disc_set(X, cy, dh), WHITE)
# ==== round 6 end ====


# ==== round 7 start ====
# User review of the v1.9 all-icons sheet (10.12.2026): real font glyphs for
# letters, numbers and signs (G.glyph: Inter's outlines, anti-aliased, the
# baseline and caps on whole pixels), squares exactly square and on the
# grid, X and V marks of one weight, curves smooth and tips pointed.
TXT_BLUE, FX_ORANGE, BIN_TEAL = "#2f6fb5", "#d9772f", "#2a8a8a"


def _r7_txt(g, text, col, frac, bold=0.0, cx=None, cy=None, face="semibold", maxw=None, base=None):
    """`text` with caps frac of the square (whole px), centred on (cx, cy)."""
    cap = max(5, int(round(g.px * frac)))
    return g.glyph(text, col, cap, cx=g.c if cx is None else cx, cy=g.c if cy is None else cy,
                   base=base, face=face, bold=bold * g.px, maxw=maxw or g.px - 2)


def _r7_aa(g, d, col):
    """An anti-aliased shape of the glyph layer (laid over the drawing)."""
    g.add(f'<path d="{d}" fill="{col}" stroke="none" data-aa="1"/>')
    g.text = True


def _r7_rect_d(x0, y0, x1, y1):
    return f"M{x0:.3f} {y0:.3f}H{x1:.3f}V{y1:.3f}H{x0:.3f}Z"


@icon("letter-case")
def _(g):
    _r7_txt(g, "Aa", LETTER_INK, .66, bold=.012, maxw=g.px - 2)


@icon("bold")
def _(g):
    _r7_txt(g, "B", LETTER_INK, .72, bold=.05)


@icon("italic")
def _(g):
    """Inter's italic I with its serifs (Inter's cv08 form): a slanted stem,
    a bar at the top and the foot, each on whole pixel rows."""
    cap = int(round(g.px * .72))
    x0, top, x1, base = g.glyph("I", LETTER_INK, cap, cx=g.c, cy=g.c, face="italic", bold=.035 * g.px)
    t = max(1, round(cap * .12))
    bar = max(4, round(cap * .5))
    stem = max(1.2, cap * .14)
    hi = x1 - stem / 2      # the stem's middle at the top and at the foot
    lo = x0 + stem / 2
    _r7_aa(g, _r7_rect_d(hi - bar / 2, top, hi + bar / 2, top + t)
           + _r7_rect_d(lo - bar / 2, base - t, lo + bar / 2, base), LETTER_INK)


@icon("underline")
def _(g):
    cap = int(round(g.px * .6))
    base = (g.px + cap) // 2 - max(1, g.px // 10)
    x0, top, x1, base = g.glyph("U", LETTER_INK, cap, cx=g.c, base=base, bold=.035 * g.px)
    y = base + max(2, g.px // 8)
    g.rect_px(math.floor(x0) - 1, y, math.ceil(x1) + 1, y + 1, BLUE)


@icon("strikethrough")
def _(g):
    _r7_txt(g, "S", LETTER_INK, .72, bold=.035)
    y = g.px // 2
    g.rect_px(g.p(2), y - 1, g.px - g.p(2), y, RED)


@icon("copyright")
def _(g):
    d = g.p(23) - g.p(1)
    g.shape(disc_set(g.c, g.c, d), SLATE)
    _r7_txt(g, "C", WHITE, .44, bold=.03)


@icon("sum")
def _(g):
    _r7_txt(g, "\u03a3", TXT_BLUE, .76, bold=.03)


@icon("percentage")
def _(g):
    _r7_txt(g, "%", TXT_BLUE, .72, bold=.02)


@icon("binary")
def _(g):
    _r7_txt(g, "01", BIN_TEAL, .66, bold=.025)


@icon("typography")
def _(g):
    _r7_txt(g, "A", TXT_BLUE, .82, bold=.03)


def _r7_side_a(g):
    """The A of text-decrease / text-increase: left, as tall as fits."""
    cap = int(round(g.px * .66))
    base = (g.px + cap) // 2
    return g.glyph("A", LETTER_INK, cap, x0=0 if g.px < 20 else 1, base=base, bold=.03 * g.px)


@icon("text-decrease")
def _(g):
    x0, top, x1, base = _r7_side_a(g)
    t = g.by({16: 2, 20: 2, 24: 2, 28: 3, 32: 3})
    a = math.ceil(x1) + 1
    y = (top + base) // 2
    g.rect_px(a, y - t // 2, g.px - (0 if g.px < 20 else 1), y - t // 2 + t, RED)


@icon("text-increase")
def _(g):
    x0, top, x1, base = _r7_side_a(g)
    t = g.by({16: 2, 20: 2, 24: 2, 28: 3, 32: 3})
    a = math.ceil(x1) + 1
    b = g.px - (0 if g.px < 20 else 1)
    w = b - a
    if (w - t) % 2:
        a += 1
        w -= 1
    cy = (top + base) // 2 + (w - t) // 4
    y0 = cy - w // 2
    x_mid = a + (w - t) // 2
    pix = rect_set(a, y0 + (w - t) // 2, b, y0 + (w - t) // 2 + t) | rect_set(x_mid, y0, x_mid + t, y0 + w)
    g.pixels(pix, GREEN)


def _r7_corner_a(g):
    """The blue A in the upper right of the text tools."""
    cap = g.by({16: 8, 20: 10, 24: 11, 28: 13, 32: 15})
    return g.glyph("A", TXT_BLUE, cap, x0=None, cx=g.px - 1 - _r7_a_width(cap, g.px) / 2,
                   base=cap + (0 if g.px < 24 else 1), bold=.03 * g.px)


def _r7_a_width(cap, px):
    return glyph_path("A", "semibold", cap / cap_ratio()).boundingRect().width() + .03 * px


@icon("text-point")
def _(g):
    d = g.by({16: 6, 20: 8, 24: 8, 28: 10, 32: 12})
    _w6_marker(g, int(g.mid(5.5, d)), g.px - d - d // 2, d)
    _r7_corner_a(g)


@icon("text-line")
def _(g):
    V = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    pts = [(3, 21), (7, 15.5), (10.5, 18), (14.5, 13)]
    g.seg(pts, BLUE_L)
    for ux, uy in (pts[0], pts[-1]):
        g.sq(ux, uy, V, WHITE, True)
    _r7_corner_a(g)


@icon("text-rect")
def _(g):
    x0, y0, x1, y1 = g.p(1), g.p(11), g.p(14), g.p(22)
    g.shape(rect_set(x0, y0, x1, y1), WHITE, _W3_FRAME)
    ly = (y0 + y1) // 2
    g.rect_px(x0 + 2, ly - 2, x1 - 2, ly - 1, MID).rect_px(x0 + 2, ly + 1, x1 - 4, ly + 2, MID)
    _r7_corner_a(g)


@icon("label-buffer")
def _(g):
    """Buffer: one bold letter with a thick white halo, over the map."""
    g.box(1, 3, 23, 21, SAGE)
    cap = int(round(g.px * .56))
    size_bold = .05 * g.px
    halo_w = max(2.0, g.px * .14)
    # the halo: the letter stroked wide in white, under the letter
    path = glyph_path("a", "semibold", cap / cap_ratio())
    r = path.boundingRect()
    w = r.width() + size_bold
    left = math.floor(g.c - w / 2 + .5)
    h = r.height()
    base = int(round(g.c + h / 2))
    d = path_d(path, left + size_bold / 2 - r.left(), base)
    g.add(f'<path d="{d}" fill="{WHITE}" stroke="{WHITE}" stroke-width="{halo_w + size_bold:.3f}" '
          f'stroke-linejoin="round" data-aa="1"/>')
    g.add(f'<path d="{d}" fill="{TAG_INK}" stroke="{TAG_INK}" stroke-width="{size_bold:.3f}" '
          f'stroke-linejoin="round" data-aa="1"/>')
    g.text = True


@icon("math-function")
def _(g):
    cap = int(round(g.px * .74))
    base = (g.px + cap) // 2
    fx0, _t, fx1, _b = g.glyph("f", TXT_BLUE, cap, x0=1, base=base, face="italic", bold=.05 * g.px)
    xcap = int(round(cap * .62))
    g.glyph("x", FX_ORANGE, xcap, x0=max(fx1 - .06 * g.px, g.px - 1 - xcap * .95), base=base, bold=.05 * g.px,
            maxw=g.px - fx1)


def _r7_brackets(g, col):
    """[ ] as pixels: stems 1 px under 24 px, 2 px from 24, serifs as long."""
    t = 1 if g.px < 24 else 2
    top, bot = g.p(3), g.px - g.p(3)
    a = g.p(1.5)
    s = g.by({16: 2, 20: 3, 24: 4, 28: 4, 32: 5})
    pix = rect_set(a, top, a + t, bot) | rect_set(a, top, a + s, top + t) | rect_set(a, bot - t, a + s, bot)
    pix |= {(g.px - 1 - x, y) for x, y in pix}
    g.pixels(pix, col)
    return a + s


@icon("variable")
def _(g):
    inner = _r7_brackets(g, TXT_BLUE)
    _r7_txt(g, "x", FX_ORANGE, .5, bold=.05, maxw=g.px - 2 * inner - 2)

# ---- text-decrease / increase: the A and a sign of one weight ------------------
def _r7_sign_a(g):
    sw = g.by({16: 6, 20: 7, 24: 9, 28: 9, 32: 11})
    t = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 3})
    cap = int(round(g.px * .62))
    base = (g.px + cap) // 2
    x0, top, x1, base = g.glyph("A", LETTER_INK, cap, x0=0 if g.px < 20 else 1, base=base,
                                bold=.03 * g.px, maxw=g.px - sw - 2)
    b = g.px - (0 if g.px < 24 else 1)
    a = b - sw
    return a, b, sw, t, top, base


@icon("text-decrease")
def _(g):
    a, b, sw, t, top, base = _r7_sign_a(g)
    y = base - (base - top) // 2 - t // 2
    g.rect_px(a, y, b, y + t, RED)


@icon("text-increase")
def _(g):
    a, b, sw, t, top, base = _r7_sign_a(g)
    if (sw - t) % 2:
        a += 1
        sw -= 1
    y0 = base - sw
    h = (sw - t) // 2
    g.pixels(rect_set(a, y0 + h, b, y0 + h + t) | rect_set(a + h, y0, a + h + t, base), GREEN)


# ---- X and V marks: one stroke weight everywhere (anti-aliased) -------------------
def _r7_w(g):
    """The stroke of every X and V mark: about a tenth of the square."""
    return max(1.7, g.px * .095)


def _r7_stroke(g, d, col, w, cap="butt", join="miter"):
    g.add(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w:.3f}" stroke-linecap="{cap}" '
          f'stroke-linejoin="{join}" stroke-miterlimit="4" data-aa="1"/>')
    g.text = True


def _r7_x(g, cx, cy, r, col, w=None):
    """An X: two strokes through (cx, cy) px, arms r px out (45 degrees)."""
    w = w or _r7_w(g)
    _r7_stroke(g, f"M{cx - r:.3f} {cy - r:.3f}L{cx + r:.3f} {cy + r:.3f}"
                  f"M{cx + r:.3f} {cy - r:.3f}L{cx - r:.3f} {cy + r:.3f}", col, w)


def _r7_v(g, cx, cy, s, col, w=None):
    """A tick (V) about (cx, cy) px, s px wide: a short arm down to a
    pointed foot, the long arm rising in a slight curve."""
    w = w or _r7_w(g)
    x0, y0 = cx - s * .5, cy + s * .02
    xf, yf = cx - s * .14, cy + s * .34
    x1, y1 = cx + s * .5, cy - s * .36
    qx, qy = cx + s * .12, cy - s * .02
    _r7_stroke(g, f"M{x0:.3f} {y0:.3f}L{xf:.3f} {yf:.3f}Q{qx:.3f} {qy:.3f} {x1:.3f} {y1:.3f}", col, w,
               cap="round", join="round")


@icon("x")
def _(g):
    d = g.p(23) - g.p(1)
    g.shape(disc_set(g.c, g.c, d), RED)
    _r7_x(g, g.c, g.c, d * .2, WHITE)


@icon("close-x")
def _(g):
    d = g.p(23) - g.p(1)
    g.shape(disc_set(g.c, g.c, d), _W6_S62, _W6_S5)
    _r7_x(g, g.c, g.c, d * .2, WHITE)


@icon("circle-check")
def _(g):
    d = g.p(23) - g.p(1)
    g.shape(disc_set(g.c, g.c, d), _W6_G5)
    _r7_v(g, g.c, g.c + d * .02, d * .5, WHITE)


# ---- adjustments: square knobs centred on 1 px lines ------------------------------
def _r7_knob(g):
    return g.by({16: 5, 20: 5, 24: 7, 28: 7, 32: 9})


def _r7_sliders(g, knobs, line, horizontal=False):
    n = _r7_knob(g)
    for u, k in knobs:
        if horizontal:
            g.hl(u, 1, 23, line)
            c = g.start(u, 1)
            x0 = g.start(k, n)
            g.shape(rect_set(x0, c - n // 2, x0 + n, c - n // 2 + n), BLUE)
        else:
            g.vl(u, 1, 23, line)
            c = g.start(u, 1)
            y0 = g.start(k, n)
            g.shape(rect_set(c - n // 2, y0, c - n // 2 + n, y0 + n), BLUE)


@icon("adjustments")
def _(g):
    _r7_sliders(g, ((5, 9), (12, 16.5), (19, 5.5)), SLATE)


@icon("adjustments-alt")
def _(g):
    _r7_sliders(g, ((5, 16), (12, 7), (19, 13)), LINE)


@icon("adjustments-horizontal")
def _(g):
    _r7_sliders(g, ((5, 15.5), (12, 6.5), (19, 16.5)), SLATE, horizontal=True)


# ---- align: the blue guide 2 px, the grey text lines 1 px ---------------------------
@icon("align-left")
def _(g):
    g.vl(2, 1, 23, BLUE, 2)
    g.hl(6, 6, 23, LINE).hl(12, 6, 16, LINE).hl(18, 6, 23, LINE)


@icon("align-right")
def _(g):
    g.vl(22, 1, 23, BLUE, 2)
    g.hl(6, 1, 18, LINE).hl(12, 8, 18, LINE).hl(18, 1, 18, LINE)


@icon("align-center")
def _(g):
    g.hl(6, 1, 23, LINE).hl(12, 6, 18, BLUE, 2).hl(18, 1, 23, LINE)


@icon("align-justified")
def _(g):
    g.vl(2, 1, 23, BLUE, 2).vl(22, 1, 23, BLUE, 2)
    g.hl(6, 6, 18, LINE).hl(12, 6, 18, LINE).hl(18, 6, 18, LINE)


# ---- angle: a pointed corner where the two arms meet ------------------------------
@icon("angle")
def _(g):
    X, Y = g.p(2), g.p(21)
    R = 15 * g.k
    wedge = {(x, y) for x in range(X + 1, g.px) for y in range(0, Y)
             if (x - X) > (Y - y) and (x + .5 - X) ** 2 + (Y - y - .5) ** 2 <= R * R}
    g.shape(wedge, "#f6dc8a")
    g.rect_px(X, Y, g.p(23), Y + 1, BLUE_L)
    n = g.p(21) - X
    g.pixels({(X + 1 + i, Y - 1 - i) for i in range(n - 1)}, BLUE_L)


# ---- U-turn arrows: the band turns in a half circle -------------------------------
def _r7_uturn(g, heads=1):
    px, m = g.px, _w5_m(g)
    t = g.by({16: 3, 20: 3, 24: 4, 28: 5, 32: 6})
    w = g.by({16: 9, 20: 11, 24: 14, 28: 15, 32: 18})
    L = (w + 1) // 2
    cy = m + w / 2
    t, yt = odd_axis(t, cy)
    xr, yb = px - m, px - m
    xl = g.by({16: 4, 20: 5, 24: 7, 28: 8, 32: 9})
    step = g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 6})
    heads_px = [head_set(cy, m + L + i * step, w, "l")[0] for i in range(heads)]
    xb = m + L + (heads - 1) * step
    R = (yb - yt) / 2
    ccy = (yt + yb) / 2
    xc = xr - R
    band = set()
    for y in range(yt, yb):
        for x in range(xb, xr):
            if x + .5 < xc:
                if yt <= y < yt + t and x >= xb or yb - t <= y < yb and x >= xl:
                    band.add((x, y))
            else:
                r = math.hypot(x + .5 - xc, y + .5 - ccy)
                if R - t - .02 <= r <= R + .02:
                    band.add((x, y))
    band |= rect_set(xl, yb - t, xb, yb)
    return heads_px, band


def _r7_back(g, mirror, col, heads=1):
    px = g.px
    hs, band = _r7_uturn(g, heads)
    flip = (lambda p: _w5_orient(p, "l", px)) if mirror else (lambda p: p)
    if heads == 1:
        g.shape(flip(hs[0] | band), *col)
        return
    rest = set(band)
    for h in hs[1:]:
        rest |= h
    g.shape(flip(rest - dilate(hs[0])), *col)
    g.shape(flip(hs[0]), *col)


icon("arrow-back-up")(lambda g: _r7_back(g, False, _w5_AMBER))
icon("arrow-forward-up")(lambda g: _r7_back(g, True, _w5_GREEN))
icon("undo-all")(lambda g: _r7_back(g, False, _w5_AMBER, 2))

# ---- barrier: fewer, thicker stripes, one angle, even spacing ------------------------
@icon("barrier-block")
def _(g):
    px = g.px
    y0, y1 = g.p(4), g.p(14)
    g.shape(rect_set(0, y0, px, y1), _W6_R6)
    inner = rect_set(1, y0 + 1, px - 1, y1 - 1)
    hgt = y1 - y0 - 2
    t = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    period = g.by({16: 6, 20: 7, 24: 9, 28: 10, 32: 12})
    stripes = set()
    for s0 in range(-period, px + hgt + period, period):
        stripes |= {(s0 - k + j, y0 + 1 + k) for k in range(hgt) for j in range(t)}
    g.pixels(stripes & inner, WHITE)
    lx = g.p(5)
    feet = g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3})
    legs = set()
    for x in (lx, px - 1 - lx):
        legs |= rect_set(x, y1, x + 1, px)
        legs |= rect_set(x - feet, px - 1, x + feet + 1, px)
    g.pixels(legs, LETTER_INK)


# ---- python: 2x2 eyes, nearer the middle ----------------------------------------------
@icon("brand-python")
def _(g):
    P = g.p
    a, b, l, r = P(2), P(8), P(7), P(17)
    blue = rect_set(l, a, r, b) | rect_set(P(2), b, r, P(12)) | rect_set(P(2), P(12), l, P(18))
    yellow = {(g.px - 1 - x, g.px - 1 - y) for x, y in blue}
    g.shape(blue, _w3_c("blue", 3), _w3_c("blue", 1))
    g.shape(yellow, _w3_c("amber", 3), _w3_c("amber", 1))
    rows = list(range(a + 1, b - 1 + 1))          # the head's fill rows
    ey = rows[len(rows) // 2] - 1 if len(rows) >= 3 else rows[0]
    ey = min(ey, b - 3)
    cols = (r - 2) - (l + 1)
    ex = l + 1 + (cols - 2) // 2 + max(1, cols // 5)
    eye = rect_set(ex, ey, ex + 2, ey + 2)
    g.pixels(eye, _w3_c("blue", 1))
    g.pixels({(g.px - 1 - x, g.px - 1 - y) for x, y in eye}, _w3_c("amber", 1))


# ---- scatter: smaller dots ------------------------------------------------------------
@icon("chart-scatter")
def _(g):
    X0, X1 = g.p(1), g.p(23)
    g.shape(_corner_cut(X0, X0, X1, X1, g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 9})), SAGE)
    d = g.by({16: 3, 20: 3, 24: 4, 28: 5, 32: 6})
    for x, y in ((6.5, 7), (13.5, 11.5), (6.5, 17.5), (17.5, 17.5)):
        g.dot(x, y, AMBER, d)


# ---- sitemap: three equal boxes, a 1 px connector into each box's middle -----------------
@icon("sitemap")
def _(g):
    px = g.px
    bw = g.by({16: 7, 20: 7, 24: 9, 28: 11, 32: 11})
    bh = g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 9})
    cc = px // 2 - 1 if px % 2 == 0 else px // 2      # the axis column
    m = 1 if px - 2 * bw >= 5 else 0
    lx = cc - (px // 2 - m) + 1 if px % 2 == 0 else m
    lx = max(0, 2 * cc + 1 - (px - 1 - m) - 0) if False else m
    rx = 2 * cc - (lx + bw - 1)                      # the right box mirrored about the axis
    top = rect_set(cc - bw // 2, 0, cc + bw // 2 + 1, bh)
    yb = px - bh
    gap = yb - bh
    ym = bh + gap // 2
    lc, rc = lx + bw // 2, rx + bw // 2
    con = rect_set(cc, bh, cc + 1, ym) | rect_set(lc, ym, rc + 1, ym + 1)
    con |= rect_set(lc, ym, lc + 1, yb) | rect_set(rc, ym, rc + 1, yb)
    g.pixels(con, INK)
    g.shape(top, _W6_A6)
    g.shape(rect_set(lx, yb, lx + bw, px), _W6_B6)
    g.shape(rect_set(rx, yb, rx + bw, px), _W6_G5)


# ---- square-check, deselect: the shared V and X ---------------------------------------------
@icon("square-check")
def _(g):
    px = g.px
    a, b = g.p(1.5), px - g.p(1.5)
    g.shape(rect_set(a, a, b, b), WHITE, _W6_S5)
    _r7_v(g, g.c, g.c + (b - a) * .02, (b - a) * .56, _W6_S5)


@icon("deselect")
def _(g):
    px = g.px
    a = g.p(2)
    b = px - a
    g.shape(rect_set(a, a, b, b), SEL)
    _r7_x(g, g.c, g.c, (b - a) * .26, _w1("#a63e37"))


# ---- toolbox: a squarer box ---------------------------------------------------------------
@icon("toolbox")
def _(g):
    px = g.px
    x0, x1 = 1, px - 1
    y0 = g.p(6)
    yb = px - 1 - (px >= 24)
    cut = 1
    hw = g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 6})
    hh = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    c = px / 2
    handle = rect_set(c - hw, y0 - hh, c + hw, y0) - rect_set(c - hw + 1, y0 - hh + 1, c + hw - 1, y0)
    g.pixels(handle, _W6_S38)
    box = {(x, y) for x in range(x0, x1) for y in range(y0, yb)
           if (y - y0) + min(x - x0, x1 - 1 - x) >= cut}
    g.shape(box, _W6_R6)
    sy = y0 + g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 9})
    g.pixels(rect_set(x0 + 1, sy, x1 - 1, sy + 1), _W6_R5)
    lw = g.by({16: 4, 20: 4, 24: 4, 28: 6, 32: 6})
    lh = g.by({16: 4, 20: 4, 24: 4, 28: 5, 32: 5})
    g.shape(rect_set(c - lw / 2, sy - lh // 2, c + lw / 2, sy - lh // 2 + lh), _W6_S85, _W6_S5)


# ---- trash: the can narrower toward the bottom ------------------------------------------------
@icon("trash")
def _(g):
    px = g.px
    hw = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    hh = g.by({16: 2, 20: 2, 24: 2, 28: 3, 32: 3})
    lh = g.by({16: 2, 20: 2, 24: 2, 28: 3, 32: 3})
    top = g.p(1.5)
    c = px / 2
    ly = top + hh
    cy = ly + lh
    xa, xb, y1 = g.p(3), px - g.p(3), px - g.p(1)
    taper = g.by({16: 1, 20: 1, 24: 1, 28: 2, 32: 2})
    h = y1 - (cy - 1)
    can = {(x, y) for y in range(cy - 1, y1) for x in range(xa, xb)
           if min(x - xa, xb - 1 - x) >= int((y - (cy - 1)) * (taper + 1) / h)}
    g.shape(can, _W6_S85, _W6_S5)
    gap = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    for x in (int(c - gap / 2) - 1 + (px % 2), int(c + gap / 2)):
        g.pixels(rect_set(x, cy + g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3}), x + 1,
                          px - g.p(1) - g.by({16: 2, 20: 3, 24: 3, 28: 3, 32: 4})), _W6_S5)
    lid = rect_set(c - hw, top, c + hw, top + 1) | rect_set(c - hw, top, c - hw + 1, ly) | rect_set(c + hw - 1, top, c + hw, ly)
    lid |= rect_set(g.p(1), ly, px - g.p(1), ly + lh)
    g.pixels(lid, _W6_S5)

# ---- smooth outlines as pixel bodies -------------------------------------------------------
def _r7_path_set(d, px):
    """The pixels whose centres lie inside the SVG path `d` (px units):
    curves keep their line, a tip on a pixel column ends in one pixel."""
    from qgis.PyQt.QtCore import QPointF  # pylint: disable=import-outside-toplevel
    path = _r7_qpath(d)
    return {(x, y) for x in range(px) for y in range(px) if path.contains(QPointF(x + .5, y + .5))}


def _r7_qpath(d):
    from qgis.PyQt.QtGui import QPainterPath  # pylint: disable=import-outside-toplevel
    import re as _re  # pylint: disable=import-outside-toplevel
    path, toks, i, cmd = QPainterPath(), _re.findall(r"[MLCQZ]|-?\d*\.?\d+(?:e-?\d+)?", d), 0, ""
    while i < len(toks):
        t = toks[i]
        if t.isalpha():
            cmd = t
            i += 1
            if cmd == "Z":
                path.closeSubpath()
            continue
        v = [float(x) for x in toks[i:i + {"M": 2, "L": 2, "C": 6, "Q": 4}[cmd]]]
        if cmd == "M":
            path.moveTo(*v)
        elif cmd == "L":
            path.lineTo(*v)
        elif cmd == "C":
            path.cubicTo(*v)
        else:
            path.quadTo(*v)
        i += len(v)
    return path


def _r7_f(*v):
    return " ".join(f"{a:.3f}" for a in v)


@icon("droplet")
def _(g):
    """A drop: a round body narrowing in smooth curves to a 1 px point."""
    px = g.px
    c = px / 2 - .5 if px % 2 == 0 else px / 2        # the point on a pixel column
    top, bot = g.p(1) + .3, px - g.p(1)
    r = (bot - top) * .36
    cy = bot - r
    k = .5523 * r
    d = (f"M{_r7_f(c, top)}C{_r7_f(c + r * .45, top + (cy - top) * .4, c + r, cy - r * .8, c + r, cy)}"
         f"C{_r7_f(c + r, cy + k, c + k, bot, c, bot)}C{_r7_f(c - k, bot, c - r, cy + k, c - r, cy)}"
         f"C{_r7_f(c - r, cy - r * .8, c - r * .45, top + (cy - top) * .4, c, top)}Z")
    g.shape(_r7_path_set(d, px), BLUE)


@icon("flame")
def _(g):
    """A flame: a round base, the tip leaning right to a point, a pale inner
    flame with a point of its own."""
    px = g.px
    s = px
    c = px / 2
    bot = px - (1 if px >= 24 else 0)
    r = s * .36
    cy = bot - r
    k = .5523 * r

    def flame(c, cy, r, tipx, tipy):
        k = .5523 * r
        h = cy - tipy
        return (f"M{_r7_f(tipx, tipy)}C{_r7_f(tipx + r * .12, tipy + h * .4, c + r, cy - r * .85, c + r, cy)}"
                f"C{_r7_f(c + r, cy + k, c + k, cy + r, c, cy + r)}C{_r7_f(c - k, cy + r, c - r, cy + k, c - r, cy)}"
                f"C{_r7_f(c - r, cy - r * .95, tipx - r * .55, tipy + h * .5, tipx, tipy)}Z")
    tipx = c + s * .12 - .5 + (px % 2) * .5
    outer = _r7_path_set(flame(c, cy, r, math.floor(tipx) + .5, g.p(1) + .2), px)
    g.pixels(outer, _W6_A6)
    ri = r * .52
    inner = _r7_path_set(flame(c, bot - 1.5 - ri, ri, math.floor(c + ri * .2) + .5, bot - 1.5 - ri * 3.1), px)
    inner &= outer - _w6_edge_set(outer)
    g.pixels(inner, "#f7e3b0")


@icon("cloud")
def _(g):
    g.shape(_r7_cloud(g), "#bfd3eb")


def _r7_cloud(g, base=None):
    """A cloud mirrored about the middle: two equal end lobes on a flat base,
    a big lobe in the middle on top."""
    px = g.px
    m, b0, de, dt = g.by({16: (1, 13, 6, 9), 20: (1, 16, 8, 11), 24: (1, 19, 9, 13), 28: (2, 22, 10, 15),
                          32: (2, 25, 12, 17)})
    c = px / 2
    x0, x1 = m, px - m
    L = (x0 + de / 2, b0 - de / 2, de)
    R = (x1 - de / 2, b0 - de / 2, de)
    T = (c, b0 - de / 2 - (dt - de) / 2 - dt * .18, dt)
    pix = disc_set(*L) | disc_set(*R) | disc_set(*T) | rect_set(L[0], L[1], R[0], b0)
    pix = {(x, y) for x, y in pix if y < b0}
    pix |= {(px - 1 - x, y) for x, y in pix}
    if base is None:
        ys = [y for _, y in pix]
        dy = (px - 1 - max(ys) - min(ys)) // 2
    else:
        dy = base - b0
    return {(x, y + dy) for x, y in pix}


def _r7_cloud_arrow(g, down, col):
    g.shape(_r7_cloud(g, g.p(17)), PALE_BLUE)
    s, w = g.by({16: 2, 20: 2, 24: 2, 28: 4, 32: 4}), g.by({16: 6, 20: 8, 24: 10, 28: 10, 32: 12})
    top, bottom = g.p(10.5), g.px - 1
    _w2_varrow(g, top, bottom, col, s, w) if down else _w2_varrow(g, bottom, top, col, s, w)


icon("cloud-download")(lambda g: _r7_cloud_arrow(g, True, BLUE))
icon("cloud-upload")(lambda g: _r7_cloud_arrow(g, False, GREEN))


# ---- eye: an eyebrow over it --------------------------------------------------------------
def _r7_eye(g):
    px = g.px
    h = g.by({16: 10, 20: 12, 24: 14, 28: 16, 32: 18})
    shift = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    y0 = min(px - h, (px - h) // 2 + shift)
    eye = _w6_almond(g, 0, px, y0, y0 + h)
    g.pixels(eye - _w6_edge_set(eye), WHITE).pixels(_w6_edge_set(eye), _W6_S5)
    d = g.by({16: 6, 20: 8, 24: 8, 28: 10, 32: 12})
    c, cy = px / 2, y0 + h / 2
    iris = disc_set(c, cy, d)
    g.pixels(iris, _W6_B6)
    if px >= 20:
        g.pixels(peel(iris, 1), _W6_B5)
    p = g.by({16: 2, 20: 4, 24: 4, 28: 4, 32: 6})
    if px >= 24:
        g.pixels(disc_set(c, cy, p + 2) - disc_set(c, cy, p), _W6_B7)
    pupil = disc_set(c, cy, p)
    g.pixels(pupil, _W6_DARK)
    k = g.by({16: 1, 20: 1, 24: 1, 28: 2, 32: 2})
    x0 = min(x for x, _ in pupil)
    yp = min(y for _, y in pupil)
    g.pixels(rect_set(x0, yp, x0 + k, yp + k), WHITE)
    # the eyebrow: a smooth arc over the eye, as wide as the iris and more
    bw = max(1.2, px * .07)
    ex0, ex1 = px * .2, px * .8
    ey = y0 - max(1.2, px * .07) - bw / 2
    _r7_stroke(g, f"M{_r7_f(ex0, ey + px * .07)}Q{_r7_f(c, ey - px * .1, ex1, ey + px * .07)}", _W6_S5, bw,
               cap="round")
    return eye


icon("eye")(_r7_eye)


@icon("eye-off")
def _(g):
    eye = _r7_eye(g)
    s = _slash_set(g, 2, 22)
    _w6_halo(g, s, eye)
    g.pixels(s, _W6_R5)


# ---- chevrons: 45 degree sides, a 1 px point ---------------------------------------------
def _r7_chevron(g, d):
    px = g.px
    w = g.by({16: 9, 20: 11, 24: 13, 28: 15, 32: 17})
    L = (w + 1) // 2
    cx = px / 2 - .5 if px % 2 == 0 else px / 2
    base = (px - L) // 2
    pix, _ = head_set(cx, base, w, "d")
    if d == "r":
        pix = {(y, x) for x, y in pix}
    g.shape(pix, SLATE)


icon("chevron-down")(lambda g: _r7_chevron(g, "d"))
icon("chevron-right")(lambda g: _r7_chevron(g, "r"))


# ---- classification methods: breaks rise from the base to the curve, never past it ---------
def _r7_bell(u):
    """The bell curve's height (24 units) over x unit u (studio_icons' path)."""
    if not 3 <= u <= 21:
        return 19.0
    m = u if u <= 12 else 24 - u
    lo, hi = 0.0, 1.0
    for _ in range(40):   # x(t) of the cubic (3,19) (7.5,19) (8.5,7) (12,7)
        t = (lo + hi) / 2
        x = (1 - t) ** 3 * 3 + 3 * (1 - t) ** 2 * t * 7.5 + 3 * (1 - t) * t * t * 8.5 + t ** 3 * 12
        lo, hi = (t, hi) if x < m else (lo, t)
    t = (lo + hi) / 2
    return (1 - t) ** 3 * 19 + 3 * (1 - t) ** 2 * t * 19 + 3 * (1 - t) * t * t * 7 + t ** 3 * 7


def _r7_class(breaks, ticks=False):
    def draw(g):
        px, k = g.px, g.k
        base = g.span(20, 1)[0]
        g.rect_px(g.p(2), base, px - g.p(2), base + 1, LETTER_INK)
        w = max(1.2, px * .06)
        for u in breaks:
            x = g.start(u, 1)
            yc = _r7_bell((x + .5) / k) * k     # the curve's middle over the line's column
            top = math.ceil(yc + w / 2 - .25)
            g.rect_px(x, top, x + 1, base, LETTER_INK)
            if ticks:
                g.rect_px(x - 1, top, x + 2, top + 1, LETTER_INK)
        pts = [(3 + i * 18 / 48, None) for i in range(49)]
        d = "M" + "L".join(_r7_f(u * k, _r7_bell(u) * k) for u, _ in pts)
        _r7_stroke(g, d, LETTER_INK, w, cap="round", join="round")
    return draw


for _r7_n, _r7_b, _r7_t in (("class-equal-interval", (8, 12, 16), False), ("class-equal-count", (9.5, 12, 14.5), False),
                            ("class-fixed-interval", (6.5, 10, 14, 17.5), False), ("class-logarithmic", (7, 9, 13.5), False),
                            ("class-natural-breaks", (7.5, 11, 16.5), False), ("class-pretty-breaks", (8, 12, 16), True),
                            ("class-std-dev", (8.5, 12, 15.5), False)):
    ICONS[_r7_n] = _r7_class(_r7_b, _r7_t)


# ---- chart-arcs: fewer, clearer arcs at small sizes -----------------------------------------
@icon("chart-arcs")
def _(g):
    px = g.px
    c = px / 2
    radii = (.2, .42) if px < 24 else (.17, .31, .45)
    w = max(1.2, px * .05)
    for i, f_ in enumerate(radii):
        r = px * f_
        a0, a1 = (math.radians(-90), math.radians(180 if i % 2 == 0 else 120))
        n = 24
        pts = [(c + r * math.cos(a0 + (a1 - a0) * j / n), c + r * math.sin(a0 + (a1 - a0) * j / n)) for j in range(n + 1)]
        _r7_stroke(g, "M" + "L".join(_r7_f(x, y) for x, y in pts), LETTER_INK, w, cap="round", join="round")
    dd = 2 if px < 24 else 4
    g.pixels(rect_set(c - dd / 2, c - dd / 2, c + dd / 2, c + dd / 2), BLUE_L)

# ---- type tags: real letters, as large as the tag allows -------------------------------------
def _w2_tag(g, label, colour):  # noqa: F811 (round 7: Inter glyphs, anti-aliased)
    import html as _html  # pylint: disable=import-outside-toplevel
    px = g.px
    top = g.p(9)
    g.shape(rect_set(1, top, px - 1, px - 1), si._tag_colour(colour))
    _w2_flat(g)
    inner = (px - 1) - top - 2
    pad = 1 if px < 24 else 2
    cap = max(4, inner - 2 * pad)
    g.glyph(_html.unescape(label), WHITE, cap, cx=px / 2, cy=(top + px - 1) / 2, bold=.03 * px,
            maxw=px - 4 - 2 * (pad - 1))


icon("db-hana")(_w2_db_tag("HNA", si.TYPE_COLOURS["teal"]))
icon("db-mssql")(_w2_db_tag("MS", _w3_c("amber", 2)))   # a step darker: the letters stand out


# ---- field chips: square corners, real letters ----------------------------------------------
def _w3_chip(g, kind):  # noqa: F811 (round 7: exact 90 degree corners)
    x0, y0, x1, y1 = g.by(_W3_CHIP)
    fill, edge = _W3_TYPES[kind]
    g.shape(rect_set(x0, y0, x1, y1), fill, edge)
    return x0, y0, x1, y1


def _r7_chip_text(text, kind):
    def draw(g):
        x0, y0, x1, y1 = _w3_chip(g, kind)
        pad = 2 if g.px < 24 else 3
        cap = (y1 - y0) - 2 - 2 * pad
        g.glyph(text, WHITE, cap, cx=(x0 + x1) / 2, cy=(y0 + y1) / 2, bold=.03 * g.px, maxw=(x1 - x0) - 4)
    return draw


for _r7_n, _r7_k, _r7_txt_ in (("field-int", "int", "123"), ("field-text", "text", "Aa"),
                               ("field-real", "real", "1.5"), ("field-binary", "binary", "01")):
    ICONS[_r7_n] = _r7_chip_text(_r7_txt_, _r7_k)


@icon("field-date")
def _(g):
    x0, y0, x1, y1, hdr, pw, inset = g.by({16: (1, 2, 15, 15, 3, 1, 3), 20: (1, 2, 19, 19, 4, 2, 4),
                                           24: (2, 3, 22, 22, 5, 2, 4), 32: (2, 4, 30, 30, 7, 3, 6)})
    _w3_calendar(g, x0, y0, x1, y1, hdr, pw, inset)
    top = y0 + hdr + 1
    cap = (y1 - top) - 2 - (2 if g.px >= 24 else 1) * 2
    g.glyph("31", "#3a3d42", cap, cx=(x0 + x1) / 2, cy=(top + y1 - 1) / 2, bold=.03 * g.px, maxw=x1 - x0 - 4)


# ---- elevation below: a clean amber profile, 45 degree slopes -----------------------------------
@icon("elev-below")
def _(g):
    px = g.px
    ax = g.start(2, 1)
    base = g.start(21.5, 1)
    x0, x1 = g.p(4), px - g.p(1)
    peaks = [(g.p(8), g.p(9)), (g.p(16.5), g.p(5))]   # 45 degree tents: the profile's two summits
    area = set()
    for x in range(x0, x1):
        top = min(py + abs(x - pk) for pk, py in peaks)
        area |= {(x, y) for y in range(top, base - 1)}      # a pixel off the axis
    g.shape(area, "#b8a888")
    g.rect_px(ax, g.p(1.5), ax + 1, base + 1, LETTER_INK)
    g.rect_px(ax, base, px - g.p(1), base + 1, LETTER_INK)


# ---- chamfer: the old corner dashed, the rounded line well inside it --------------------------
def _r7_dash_h(y, a, b, on=2, off=2):
    return {(x, y) for x in range(a, b) if (x - a) % (on + off) < on}


def _r7_vertex_at(g, x, y, n=None):
    n = n or g.by({16: 3, 20: 3, 24: 5, 28: 5, 32: 5})
    return g.rect_px(x - n // 2, y - n // 2, x - n // 2 + n, y - n // 2 + n, WHITE, True)


@icon("feat-chamfer")
def _(g):
    px = g.px
    o = g.p(2)                       # the old corner's lines
    X = g.p(7)                       # the new line's column and row
    R = g.p(13) - X
    vn = g.by({16: 3, 20: 3, 24: 5, 28: 5, 32: 5})
    end = px - 1 - vn // 2                # the end vertices wholly inside the square
    on, off = (2, 1) if px < 24 else (2, 2)
    dash = _r7_dash_h(o, o, X + R + 1, on, off)
    dash |= {(y, x) for x, y in _r7_dash_h(o, o, X + R + 1, on, off)}
    g.pixels(dash, SLATE)
    cx = cy = X + R + .5
    arc = {(x, y) for x, y in ring_set(cx, cy, 2 * R + 1, 1) if x + .5 <= cx and y + .5 <= cy}
    line = arc | rect_set(X, X + R, X + 1, end + 1) | rect_set(X + R, X, end + 1, X + 1)
    g.pixels(line, BLUE_L)
    _r7_vertex_at(g, X, end)
    _r7_vertex_at(g, end, X)


# ---- offset: the copied line and its vertices crisp ---------------------------------------------
@icon("feat-offset")
def _(g):
    px = g.px
    pts = [(2, 13), (8, 7), (14, 10), (22, 4)]
    g.seg(pts, GREY)
    blue = [(2.5, 20.5), (8.5, 14.5), (14.5, 17.5), (21.5, 10.5)]
    g.seg(blue, BLUE_L)
    for ux, uy in (blue[0], blue[-1]):
        x, y = int(ux * g.k), int(uy * g.k)
        _r7_vertex_at(g, min(max(x, 1), px - 2), min(max(y, 1), px - 2))

# ---- strokes on the 24 unit grid (anti-aliased) ------------------------------------------------
def _r7_stroke_u(g, d, col, w, cap="round", join="round", tf=""):
    """A stroke of SVG path `d` in 24 units, `w` px wide; `tf` a transform in units."""
    k = g.k
    g.add(f'<path transform="scale({k:.5f}){tf}" d="{d}" fill="none" stroke="{col}" '
          f'stroke-width="{w / k:.4f}" stroke-linecap="{cap}" stroke-linejoin="{join}" data-aa="1"/>')
    g.text = True


# ---- paperclip: the classic clip, also for every link icon ---------------------------------------
CLIP = ("M15 7l-6.5 6.5a1.5 1.5 0 0 0 3 3l6.5 -6.5a3 3 0 0 0 -6 -6l-6.5 6.5"
        "a4.5 4.5 0 0 0 9 9l6.5 -6.5")


def _r7_clip(g, col=BLUE_L, tf="", halo_=False, scale=1.0):
    w = max(1.5, g.px * .085) * (1 if scale >= 1 else max(.8, scale ** .5))
    if halo_:
        _r7_stroke_u(g, CLIP, HALO, w + 2.2, tf=tf)
    _r7_stroke_u(g, CLIP, col, w, tf=tf)


@icon("link")
def _(g):
    _r7_clip(g)


@icon("link-off")
def _(g):
    _r7_clip(g)
    sl = _slash_set(g, 3, 21)
    g.pixels(dilate(sl) - sl, HALO)
    g.pixels(sl, RED)


@icon("link_down")
def _(g):
    _r7_clip(g, tf=" translate(-1.5 -1) scale(.66)", scale=.66)
    g.arrow(18.5, 9, 23, GREEN)


@icon("link_out")
def _(g):
    _r7_clip(g, tf=" translate(-1.5 7) scale(.66)", scale=.66)
    g.arrow(18.5, 15, 1, GREEN)


@icon("paperclip")
def _(g):
    g.box(1, 5, 15, 23, WHITE)
    g.hl(11, 3.5, 11, GREY).hl(15, 3.5, 9.5, GREY)
    _r7_clip(g, tf=" translate(9.6 -.4) scale(.62)", halo_=True, scale=.7)


# ---- dots as sharp squares ------------------------------------------------------------------------
def _r7_dot_n(g):
    return g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})


@icon("grid-dots")
def _(g):
    n = _r7_dot_n(g)
    for x in (5, 12, 19):
        for y in (5, 12, 19):
            g.sq(x, y, n, BLUE)


@icon("grain")
def _(g):
    n = _r7_dot_n(g)
    for x, y in ((4.5, 5), (19, 4.5), (11.5, 11.5), (4.5, 18.5), (19.5, 16), (12, 21)):
        g.sq(x, y, n, BLUE)


# ---- info: a solid blue body, the i with one dot ------------------------------------------------
SIGN_BLUE = "#4f92dc"


def _r7_info(g, body):
    """A solid blue sign, a slim white i: a stem 2 px wide (4 px from 40 px)
    exactly on the middle, one square dot of its width above a clear gap."""
    g.shape(body, SIGN_BLUE)
    px = g.px
    t = 2 if px < 40 else 4
    h = int(round(px * .5))               # dot + gap + stem
    gap = 1 if px < 24 else 2
    top = (px - h) // 2
    x0 = px // 2 - t // 2
    # whole-pixel rects in the overlay layer (exact; the Pro pass broke a
    # white column on a fill into pieces)
    _r7_aa(g, _r7_rect_d(x0, top, x0 + t, top + t) + _r7_rect_d(x0, top + t + gap, x0 + t, top + h), WHITE)


@icon("info-circle")
def _(g):
    d = g.p(23) - g.p(1)
    _r7_info(g, disc_set(g.c, g.c, d))


@icon("info-square-rounded")
def _(g):
    a, b = g.p(1.5), g.px - g.p(1.5)
    _r7_info(g, rect_set(a, a, b, b))


# ---- layout sidebars: a quiet green panel, as the layout's map ------------------------------------
@icon("layout-sidebar")
def _(g):
    _window(g)
    a, b = g.p(3), g.p(21)
    g.shape(rect_set(g.p(1), a, g.p(6.5), b), _w4_GREEN, _w4_GREEN_E)
    g.hl(7.5, 9.5, 20, GREY).hl(12, 9.5, 20, GREY).hl(16.5, 9.5, 17, GREY)


@icon("layout-sidebar-right")
def _(g):
    _window(g)
    a, b = g.p(3), g.p(21)
    g.shape(rect_set(g.px - g.p(6.5), a, g.px - g.p(1), b), _w4_GREEN, _w4_GREEN_E)
    g.hl(7.5, 4, 14.5, GREY).hl(12, 4, 14.5, GREY).hl(16.5, 4, 11, GREY)


# ---- package: lighter edges ---------------------------------------------------------------------------
_r7_KRAFT = ("#dbb99f", "#b97846", "#ca9872", "#8a5a35")


@icon("package")
def _(g):
    px = g.px
    W = px - 2 - (px - 2) % 4
    D = g.by({16: 6, 20: 8, 24: 10, 28: 12, 32: 14})
    x0 = (px - W) // 2
    y0 = (px - (W // 2 + D)) // 2
    box = _w4_box(g, x0, y0, W, D, *_r7_KRAFT)
    H = W // 2
    c = x0 + W // 2
    xa, ya = (x0 + c) // 2, y0 + H // 4
    xb = (c + x0 + W) // 2
    tape = {(x, ya + (x - xa) // 2) for x in range(xa + 1, xb)}
    yb = max(y for x, y in tape if x == xb - 1)
    side = {(xb - 1, y) for y in range(yb + 1, y0 + H + D) if (xb - 1, y + 1) in box}
    g.pixels((tape | side) - _w4_edge(box), "#a0704a")


# ---- palette: the brush of v1.6/v1.7 (user): Tabler's outline on the pixel grid -----------------
def _r7_svg_set(body, px, least=.5):
    """The pixels a 24 unit SVG body covers at least `least` of, drawn at px."""
    im = _pxkit_sp._plain_raster(f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" '
                           f'viewBox="0 0 24 24">{body}</svg>', px)  # pylint: disable=protected-access
    ys, xs = (im[..., 3] >= least).nonzero()
    return set(zip(xs.tolist(), ys.tolist()))


@icon("brush")
def _(g):
    """A brush: a round blue head ending in a square point at the bottom
    left, a wooden handle thin at its top end and widening to the ferrule
    (a line across it), as in v1.6 and v1.7."""
    px = g.px
    m = 24 / px                                  # one pixel clear round it, in units
    k = (24 - 2 * m) / 18                         # Tabler's 3..21 box filling the square, as v1.7
    tf = f'transform="translate({m:.4f} {m:.4f}) scale({k:.5f}) translate(-3 -3)"'
    head = _r7_svg_set(f'<path {tf} d="M3 21v-4a4 4 0 1 1 4 4h-4z" fill="#000"/>', px)
    handle = _r7_svg_set(f'<path {tf} d="M21 3a16 16 0 0 0 -12.8 10.2l2.6 2.6a16 16 0 0 0 10.2 -12.8z" '
                         f'fill="#000"/>', px)
    handle -= head
    g.shape(handle, _W6_TAN)
    band = _r7_svg_set(f'<path {tf} d="M10.6 9a9 9 0 0 1 4.4 4.4" fill="none" stroke="#000" '
                       f'stroke-width="{24 / px / k:.4f}"/>', px, .45)
    g.pixels(band & (handle - edge_set_px(handle)), "#8a5a35")
    g.shape(head, _W6_B6)


def edge_set_px(pix):
    return {(x, y) for x, y in pix if any((x + dx, y + dy) not in pix for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}


# ---- puzzle: smaller knobs ----------------------------------------------------------------------
def _r7_puzzle(g, hole=True):
    px = g.px
    S, d, off, ko = g.by({16: (12, 4, 1, 1), 20: (14, 4, 1, 1.5), 24: (17, 5, 1.5, 2), 28: (19, 5, 1.5, 2),
                          32: (23, 7, 1.5, 2.5)})
    prot = math.ceil(ko + d / 2)
    m = max(0, (px - S - prot) // 2)
    X0 = Y0 = m + prot
    c = X0 + S / 2
    n = max(d - 2, 2)
    pix = (rect_set(X0, Y0, X0 + S, Y0 + S)
           | disc_set(c, Y0 - ko, d) | rect_set(c - n / 2, Y0 - ko, c + n / 2, Y0)
           | disc_set(X0 - ko, c, d) | rect_set(X0 - ko, c - n / 2, X0, c + n / 2))
    if hole:
        pix -= disc_set(c, Y0 + S - off - 2, d - 1) | rect_set(c - (n - 1) / 2, Y0 + S - off - 2, c + (n - 1) / 2, Y0 + S)
    g.shape(pix, _w1("#6cbc5c"), _w1("#458738"))


icon("puzzle")(_r7_puzzle)
icon("puzzle~badged")(lambda g: _r7_puzzle(g, hole=False))


# ---- radar: a round screen, one ring, a sweep and a blip -------------------------------------------
@icon("radar")
def _(g):
    px = g.px
    d = g.p(23) - g.p(1)
    c = px / 2
    disc = disc_set(c, c, d)
    g.shape(disc, _w3_c("green", 5), _w3_c("green", 1))
    ri = 2 * round(d * .27)
    g.pixels(ring_set(c, c, ri, 1), _w3_c("green", 2))
    X = int(c)
    n = int(d / 2 * .78)
    g.pixels({(X + i, X - 1 - i) for i in range(n)}, _w3_c("green", 0))
    b = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    bx, by_ = int(c + d * .12), int(c + d * .16)
    g.pixels(rect_set(bx, by_, bx + b, by_ + b), _w3_c("green", 0))


# ---- refresh: clear room between each head and the other arrow's tail ------------------------
R7_REFRESH_16 = {"d": 12, "hw": 7, "gap": 3.6}   # 16 px: a larger ring, so the tails clear the heads (user, 10.12.2026)
for _r7_k, _r7_v_ in (("d", "STUDIO_R16_D"), ("hw", "STUDIO_R16_HW"), ("gap", "STUDIO_R16_GAP")):
    if __import__("os").environ.get(_r7_v_):
        R7_REFRESH_16[_r7_k] = float(__import__("os").environ[_r7_v_])


@icon("refresh")
def _(g):
    n, w = g.ring_n(), g.RING_W
    if g.px < 20:
        d, hw, gap = int(R7_REFRESH_16["d"]), int(R7_REFRESH_16["hw"]), R7_REFRESH_16["gap"]
    else:
        d, hw, gap = g.px - 2 * n - 2, w + 2 * n + 3, REFRESH_GAP
    X = Y = g.px // 2
    ring = peel(disc_set(X, Y, d), w)
    hd, _ = head_set(X + d / 2 - w / 2, Y, hw, "d")
    other = {(2 * X - 1 - x, 2 * Y - 1 - y) for x, y in hd}
    arc = {(x, y) for x, y in ring if y < Y
           and (x >= X or min((x - a) ** 2 + (y - b) ** 2 for a, b in other) >= gap ** 2)}
    half = arc | hd
    g.pixels(half | {(2 * X - 1 - x, 2 * Y - 1 - y) for x, y in half}, BLUE)


# ---- select-invert: two exact squares, curved arrows between ----------------------------------------
@icon("select-invert")
def _(g):
    """Two exact squares (the selection, yellow; the rest, white and dashed)
    and two curved arrows swapping them, above and below."""
    px = g.px
    n = g.by({16: 6, 20: 7, 24: 8, 28: 10, 32: 11})
    gap = g.by({16: 2, 20: 2, 24: 2, 28: 2, 32: 3})
    x0 = (px - 2 * n - gap) // 2
    y0 = (px - n) // 2
    g.shape(rect_set(x0, y0, x0 + n, y0 + n), SEL)
    x1 = x0 + n + gap
    g.pixels(rect_set(x1 + 1, y0 + 1, x1 + n - 1, y0 + n - 1), WHITE)
    per = rect_set(x1, y0, x1 + n, y0 + n) - rect_set(x1 + 1, y0 + 1, x1 + n - 1, y0 + n - 1)
    corners = {(x1, y0), (x1 + n - 1, y0), (x1, y0 + n - 1), (x1 + n - 1, y0 + n - 1)}
    g.pixels({(x, y) for x, y in per if (x, y) in corners or ((x - x1) + (y - y0)) % 3 != 0}, SLATE)
    w = max(1.15, px * .05)
    hs = max(1.8, px * .1)           # arrowhead size
    ca, cb = x0 + n / 2, x1 + n / 2
    lift = min(y0 - hs * .2, px * .2)
    ya, yb = y0 - .8, y0 + n + .8
    _r7_stroke(g, f"M{_r7_f(ca, ya)}C{_r7_f(ca, ya - lift, cb, ya - lift, cb, ya - hs * .9)}", BLUE_L, w, cap="butt")
    _r7_stroke(g, f"M{_r7_f(cb, yb)}C{_r7_f(cb, yb + lift, ca, yb + lift, ca, yb + hs * .9)}", BLUE_L, w, cap="butt")
    g.add(f'<path d="M{_r7_f(cb - hs * .75, ya - hs)}L{_r7_f(cb + hs * .75, ya - hs)}L{_r7_f(cb, ya)}Z" '
          f'fill="{BLUE_L}" stroke="none" data-aa="1"/>')
    g.add(f'<path d="M{_r7_f(ca - hs * .75, yb + hs)}L{_r7_f(ca + hs * .75, yb + hs)}L{_r7_f(ca, yb)}Z" '
          f'fill="{BLUE_L}" stroke="none" data-aa="1"/>')


# ---- settings: eight whole teeth, a softer lighter edge, a smaller hole ----------------------------
@icon("settings")
def _(g):
    px = g.px
    c = px / 2
    R, r = px * .48, px * .355
    tooth = math.radians(15.5)      # half the tooth's angle at the root
    top_ = math.radians(10.5)       # half the tooth's angle at its top
    pts = []
    for i in range(8):
        a = math.radians(i * 45)
        for ang, rad in ((a - tooth, r), (a - top_, R), (a + top_, R), (a + tooth, r)):
            pts.append((c + rad * math.cos(ang), c + rad * math.sin(ang)))
        b = a + math.radians(22.5)
        pts.append((c + r * math.cos(b), c + r * math.sin(b)))
    gear = _r7_path_set("M" + "L".join(_r7_f(x, y) for x, y in pts) + "Z", px)
    gear |= {(px - 1 - x, y) for x, y in gear} | {(x, px - 1 - y) for x, y in gear}
    hd = 2 * round(px * .16)                     # v1.9 (user): the hole a little bigger
    hole = disc_set(c, c, hd)
    g.shape(gear - hole, "#dde1e6", "#9aa4af")
    g.pixels(peel(disc_set(c, c, hd + 2), 1), "#9aa4af")


# ---- simplify: larger, exact vertex squares on a straight line ----------------------------------------
@icon("simplify")
def _(g):
    px = g.px
    g.seg([(2, 8), (5, 5), (8, 8), (11, 5), (14, 8), (17, 5), (20, 8), (22, 6)], GREY)
    y = g.start(17, 1)
    n = g.by({16: 5, 20: 5, 24: 7, 28: 7, 32: 9})
    xa, xb = n // 2, px - 1 - n // 2
    g.rect_px(xa, y, xb + 1, y + 1, BLUE_L)
    for x in (xa, (xa + xb) // 2, xb):
        _r7_vertex_at(g, x, y, n)


# ---- sphere: a clearer dashed back of the equator -----------------------------------------------------
@icon("sphere")
def _(g):
    D = g.px - 3 if g.px % 2 == 0 else g.px - 2
    cx = cy = 1 + D / 2
    disc = disc_set(cx, cy, D)
    first = g.step + 1
    g.shape(disc, _W1_GLOBE, _w1("#2d5c91"))
    inner = disc - peel(disc, 1)
    r = D / 2 - 1
    ry = max(1.5, round(r * .34))
    ell = {(x, y) for x in range(g.px) for y in range(g.px)
           if ((x + .5 - cx) / r) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1.0}
    rim = peel(ell, 1) & inner
    row = int(cy)
    front = {(x, y) for x, y in rim if y >= row}
    g.pixels(front, _W1_GLOBE_EDGE)
    g.curves_in(inner, first, [(front, cx, cy, r - .5, ry, True)])
    on, per = (2, 4) if g.px >= 24 else (1, 3)
    back = sorted((x, y) for x, y in rim if y < row)
    g.pixels({(x, y) for x, y in back if (x - int(cx)) % per < on}, _W1_GLOBE_EDGE)


# ---- square-rounded: solid, mirrored both ways ----------------------------------------------------------
@icon("square-rounded")
def _(g):
    px = g.px
    a, b = g.p(1), px - g.p(1)
    rr = g.by({16: 3, 20: 4, 24: 5, 28: 5, 32: 6})
    pix = set()
    for x in range(a, b):
        for y in range(a, b):
            qx = min(max(x + .5, a + rr), b - rr)
            qy = min(max(y + .5, a + rr), b - rr)
            if (x + .5 - qx) ** 2 + (y + .5 - qy) ** 2 <= rr * rr + .3:
                pix.add((x, y))
    pix &= {(px - 1 - x, y) for x, y in pix} & {(x, px - 1 - y) for x, y in pix}
    g.shape(pix, _w3_c("blue", 4))


# ---- stack-3: a yellow layer on three lines, 2:1 slopes at every size --------------------------------
@icon("stack-3")
def _(g):
    px = g.px
    c = px / 2
    W = px - 2
    hh = W // 4                       # half the diamond's height (2:1 sides)
    s = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    t = 1 if px < 24 else 2
    total = 2 * hh + 3 * s + t
    y0 = (px - total) // 2
    ymid = y0 + hh

    def vrow(x, tip):
        return tip - int(abs(x + .5 - c) // 2)
    dia = {(x, y) for x in range(1, px - 1) for y in range(px)
           if ymid - hh + int(abs(x + .5 - c) // 2) <= y <= vrow(x, ymid + hh)}
    g.shape(dia, _W6_A6)
    for i, col in enumerate((_w3_c("green", 2), _w3_c("teal", 2), _w3_c("blue", 2))):
        tip = ymid + hh + s * (i + 1)
        g.pixels({(x, vrow(x, tip) - j) for x in range(1, px - 1) for j in range(t)}, col)


# ---- voronoi / vector tiles: marks in the middle of their cells ---------------------------------------
@icon("voronoi")
def _(g):
    px = g.px
    g.shape(_w4_sq(px, 1), _w4_BLUE_P, _w4_SL_L)
    B = _w4_BLUE_M
    oct_pts = [(9, 7), (15, 7), (18, 10), (18, 16), (15, 19), (9, 19), (6, 16), (6, 10), (9, 7)]
    g.seg(oct_pts, B, 1)
    lo, hi = 2, px - 3
    for (xa, ya), (xb, yb) in (((9, 7), (9, 0)), ((18, 10), (24, 10)), ((15, 19), (15, 24)), ((6, 16), (0, 16))):
        x, y = g.p(xa), g.p(ya)
        if xa == xb:
            ys = range(lo, y) if yb < ya else range(y, hi + 1)
            g.pixels({(x, v) for v in ys}, B)
        else:
            xs = range(lo, x) if xb < xa else range(x, hi + 1)
            g.pixels({(u, y) for u in xs}, B)
    n = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    lo_, hi_ = 3, px - 3 - n          # one clear pixel inside the frame
    for cx, cy in ((12, 13), (4.75, 4.5), (17, 4.25), (20.5, 18), (5.5, 20.75)):
        x0 = min(max(g.start(cx, n), lo_), hi_)
        y0 = min(max(g.start(cy, n), lo_), hi_)
        g.rect_px(x0, y0, x0 + n, y0 + n, INK)


@icon("vector-tiles")
def _(g):
    px = g.px
    a, b = g.p(1), px - g.p(1)
    g.shape(rect_set(a, a, b, b), "#e6eef6")
    m = g.start(12, 1)
    g.rect_px(m, a + 1, m + 1, b - 1, GREY).rect_px(a + 1, m, b - 1, m + 1, GREY)
    cells = [(a + 1, m), (m + 1, b - 1)]           # inner columns/rows of the two halves
    s = g.by({16: 3, 20: 5, 24: 6, 28: 7, 32: 8})
    for lo, hi in cells:
        x0 = lo + (hi - lo - s) // 2
        y0 = m + 1 + (b - 1 - (m + 1) - s) // 2
        g.shape(rect_set(x0, y0, x0 + s, y0 + s), SAGE)
    lo, hi = m + 1, b - 1
    top_lo, top_hi = a + 1, m
    w = hi - lo
    hgt = top_hi - top_lo
    x0, x1 = lo + max(1, w // 5), hi - max(1, w // 5)
    y1, y0_ = top_lo + max(1, hgt // 3), top_hi - max(1, hgt // 3) - 1
    mid = x0 + (x1 - x0) // 2
    pts = [(x0, y0_), (mid, y1), (x1, y1)]
    pix = set()
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        nsteps = max(abs(xb - xa), abs(yb - ya))
        pix |= {(round(xa + (xb - xa) * i / nsteps), round(ya + (yb - ya) * i / nsteps)) for i in range(nsteps + 1)}
    g.pixels(pix, BLUE_L)


# ---- abc: three soft lines, wider apart ---------------------------------------------------------------
@icon("abc")
def _(g):
    px = g.px
    m = 0 if px < 24 else 1
    t, b = g.by({16: (2, 14), 20: (2, 18), 24: (3, 21), 28: (3, 25), 32: (4, 28)})
    if (b - t) % 2 == 0:
        b -= 1
    xb = px - m - 1 - (b - t) // 4
    pix = _w3_tag_set(m, xb, t, b)
    g.shape(pix, TICKET_FILL, TICKET_EDGE)
    rows = sorted({y for _, y in g.inside})
    k = 2 if px < 20 else 3
    gap = g.by({16: 2, 20: 2, 24: 3, 28: 3, 32: 4})
    block = k + (k - 1) * gap
    y0 = rows[0] + (len(rows) - block) // 2
    x0 = m + (3 if px >= 24 else 2)
    x1 = xb - (2 if px >= 24 else 1)
    soft = _w3_c("amber", 2)
    for i in range(k):
        y = y0 + i * (gap + 1)
        end = x1 if i < k - 1 else x0 + (x1 - x0) * 2 // 3
        g.rect_px(x0, y, end, y + 1, soft)


# ---- older issues ---------------------------------------------------------------------------------------
_r7_hist_cut = ICONS["histogram-cut"]


@icon("histogram-cut")
def _(g):
    """28 px: six bars 3 px wide (seven of them ran past the square)."""
    if g.px != 28:
        return _r7_hist_cut(g)
    px, n, bw = g.px, 6, 3
    W = n * (bw + 1) + 1
    x0 = (px - W) // 2
    prof = (.35, .65, .95, 1, .6, .3)
    bottom = px - 1
    Hm = px - 4
    sil, seps = set(), set()
    for i, f_ in enumerate(prof):
        xa = x0 + i * (bw + 1)
        top = bottom - max(3, round(Hm * f_))
        sil |= rect_set(xa, top, xa + bw + 2, bottom)
        if i:
            seps |= {(xa, y) for y in range(top, bottom)}
    e = _w4_edge(sil)
    g.pixels(sil - e - seps, "#95bae4").pixels(e | (seps & sil), "#275d9b")
    for i in (1, n - 1):
        x = x0 + i * (bw + 1)
        g.pixels({(x, y) for y in range(1, bottom)}, "#cc3d33")

# ==== round 7 end ====


# ==== round 8 (10.12.2026, user: Label Properties tabs) ====
def _r8_t(g, x0, top, base, w, t, col):
    """A solid T, its bar `w` wide and `t` thick, its stem `t` wide centred
    under the bar (w - t even), from `top` to `base` (exclusive)."""
    g.rect_px(x0, top, x0 + w, top + t, col)
    sx = x0 + (w - t) // 2
    g.rect_px(sx, top, sx + t, base, col)


@icon("text-size")
def _(g):
    """Text size: a large and a small bold T on one baseline, built from
    whole pixels (no font: the small T bent at 16-20 px). Each bar is about
    .8 of its T's height, as in a typeface; the small T tucks under the
    large one's right arm (kerned, as "Tt" is set)."""
    px = g.px
    t = max(2, round(px * .115))
    m = max(2, round(px * .09))
    base, h1 = px - m, px - 2 * m
    h2 = round(h1 * .6)
    w1 = round(h1 * .8)
    w1 += (w1 - t) % 2
    w2 = round(h2 * .8)
    w2 += (w2 - t) % 2
    gap = max(2, round(px * .075))   # small T's bar clear of the large T's stem

    def extent():
        return max(w1, (w1 - t) // 2 + t + gap + w2)
    while extent() > px - 2 and (w2 > t + 2 or w1 > t + 4):   # keep 1 px clear each side
        if w2 > t + 2 and w2 * 5 >= w1 * 3:
            w2 -= 2
        else:
            w1 -= 2
    x0 = (px - extent()) // 2
    _r8_t(g, x0, base - h1, base, w1, t, TXT_BLUE)
    _r8_t(g, x0 + (w1 - t) // 2 + t + gap, base - h2, base, w2, t, TXT_BLUE)


@icon("label-buffer")
def _(g):
    """Buffer: one bold letter with a thick white halo, over the map (the
    halo about an eighth of the icon each side, at least 2 px)."""
    g.box(1, 3, 23, 21, SAGE)
    cap = int(round(g.px * .52))
    size_bold = .05 * g.px
    halo_w = max(4.0, g.px * .25)
    path = glyph_path("a", "semibold", cap / cap_ratio())
    r = path.boundingRect()
    w = r.width() + size_bold
    left = math.floor(g.c - w / 2 + .5)
    base = int(round(g.c + r.height() / 2))
    d = path_d(path, left + size_bold / 2 - r.left(), base)
    g.add(f'<path d="{d}" fill="{WHITE}" stroke="{WHITE}" stroke-width="{halo_w + size_bold:.3f}" '
          f'stroke-linejoin="round" data-aa="1"/>')
    g.add(f'<path d="{d}" fill="{TAG_INK}" stroke="{TAG_INK}" stroke-width="{size_bold:.3f}" '
          f'stroke-linejoin="round" data-aa="1"/>')
    g.text = True

# ==== round 8 end ====


# ==== v2.0 colours start ====
# v2.0 (user): Save's large blue disk hurt the eyes: the gentler blue of the
# help "?" disc (palette blue step 3, step 1 edge). The toolbox a little
# deeper and calmer (palette red step 3, its lid line step 2).
_V2_SAVE, _V2_SAVE_EDGE = _w3_c("blue", 3), _w3_c("blue", 1)
_V2_BOX, _V2_BOX_LID = _w3_c("red", 3), _w3_c("red", 2)


@icon("device-floppy")
def _(g):
    """A blue floppy: a grey shutter with its slot, a white label with a red band and lines."""
    px = g.px
    F = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    X0, X1, Y0, Y1 = 1, px - 1, 1, px - 1
    g.shape(_corner_cut(X0, Y0, X1, Y1, F, "tr"), _V2_SAVE, _V2_SAVE_EDGE)
    sx0, sx1 = g.p(6), g.p(17)
    sy1 = g.p(9)
    g.shape(rect_set(sx0, Y0, sx1, sy1), _w2_SHUTTER, edge=_V2_SAVE_EDGE)
    slot = g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3})
    g.pixels(rect_set(sx1 - 2 - slot, Y0 + 2, sx1 - 2, sy1 - 1), _w2_SLOT)
    lx0, lx1, ly0 = g.p(4.5), px - g.p(4.5), g.p(12.5)
    g.shape(rect_set(lx0, ly0, lx1, Y1), WHITE, edge=_V2_SAVE_EDGE)
    red = g.by({16: 1, 20: 1, 24: 1, 28: 2, 32: 2})
    g.pixels(rect_set(lx0 + 1, ly0 + 1, lx1 - 1, ly0 + 1 + red), _w2_LABEL_RED)
    y = ly0 + 1 + red + 1
    while y < Y1 - 2:
        g.pixels(rect_set(lx0 + 2, y, lx1 - 2, y + 1), SLATE)
        y += 2 if px < 24 else 3


@icon("toolbox")
def _(g):
    px = g.px
    x0, x1 = 1, px - 1
    y0 = g.p(6)
    yb = px - 1 - (px >= 24)
    cut = 1
    hw = g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 6})
    hh = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    c = px / 2
    handle = rect_set(c - hw, y0 - hh, c + hw, y0) - rect_set(c - hw + 1, y0 - hh + 1, c + hw - 1, y0)
    g.pixels(handle, _W6_S38)
    box = {(x, y) for x in range(x0, x1) for y in range(y0, yb)
           if (y - y0) + min(x - x0, x1 - 1 - x) >= cut}
    g.shape(box, _V2_BOX)
    sy = y0 + g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 9})
    g.pixels(rect_set(x0 + 1, sy, x1 - 1, sy + 1), _V2_BOX_LID)
    lw = g.by({16: 4, 20: 4, 24: 4, 28: 6, 32: 6})
    lh = g.by({16: 4, 20: 4, 24: 4, 28: 5, 32: 5})
    g.shape(rect_set(c - lw / 2, sy - lh // 2, c + lw / 2, sy - lh // 2 + lh), _W6_S85, _W6_S5)
@icon("deselect")
def _(g):
    """Deselect: the yellow selection crossed out by a brighter red X (user:
    the deep red was dull)."""
    px = g.px
    a = g.p(2)
    b = px - a
    g.shape(rect_set(a, a, b, b), SEL)
    _r7_x(g, g.c, g.c, (b - a) * .26, _w3_c("red", 3))
# ==== v2.0 colours end ====


# ==== v1.9 round 2 start (12.12.2026, user review) ====
# - One brighter yellow for selection, highlights and labels (SEL / YELLOW,
#   "#f2cf63", and the label ticket): an exact palette colour, a true yellow
#   between the amber family's steps. Folders keep their amber.
# - Label tickets: lines further apart, three where they fit.
# - Annotate's label tools: a taller ticket and the second element (arrows,
#   ring arrow, eye, pushpin, map pin) about 60 % of the square, over the
#   ticket in a halo; round parts smoothed (studio_pro.smooth_circles).
# - Deselect: a thin white halo round the red X (red on yellow did not read).
try:
    from .studio_pxkit import fit as _pxkit_fit
except ImportError:  # imported on its own (tools/)
    from studio_pxkit import fit as _pxkit_fit  # pylint: disable=import-error

V19_YELLOW = "#f2cf63"
_pxkit_sp.studio_sharp.EXACT_COLOURS[V19_YELLOW[1:]] = "#f5d04c"
TICKET_FILL = V19_YELLOW


def _v19_halo(g, pix):
    """The halo round a mark, only where it lies over shapes drawn before
    it (it separates the mark from them); never over the empty background,
    where on dark themes it read as a heavy ragged outline."""
    ring = (dilate(pix) - pix) & set(g.steps)
    g.pixels(ring, HALO)


def _v19_lines(g, x0, x1, rows, ink, clear=None):
    """A ticket's soft lines in columns x0..x1 over the body rows `rows`:
    three where they fit with the gap, else two (the last line shorter).
    `clear` (x, y): lines on rows from y - 1 down end 2 px before column x
    (a mark drawn there: no stubs of line beside its halo)."""
    px = g.px
    h = len(rows)
    gap = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    k = 3
    while k > 1 and k + (k - 1) * gap > h - 2:
        k -= 1
    if k == 1 and h >= 5:
        k, gap = 2, max(1, h - 4)
    block = k + (k - 1) * gap
    y0 = rows[0] + (h - block) // 2
    for i in range(k):
        y = y0 + i * (gap + 1)
        end = x1 if i < k - 1 or k == 1 else x0 + (x1 - x0) * 2 // 3
        if clear is not None and y >= clear[1] - 1:
            end = min(end, clear[0] - 2)
        if end - x0 >= 2:
            g.rect_px(x0, y, end, y + 1, ink)


def _r4_ticket(g, x0, t, x1, b, fill=TICKET_FILL, edge=TICKET_EDGE, ink=None, clear=None):  # noqa: F811
    """A label ticket in columns [x0, x1), rows t..b: a body with a pointed
    right end, soft lines in it (_v19_lines)."""
    if (b - t) % 2 == 0:
        b -= 1
    xb = x1 - 1 - (b - t) // 4
    pix = _w3_tag_set(x0, xb, t, b)
    g.shape(pix, fill, edge)
    rows = sorted({y for _x, y in g.inside})
    lx0 = x0 + (3 if g.px >= 24 else 2)
    lx1 = xb - (2 if g.px >= 24 else 1)
    _v19_lines(g, lx0, lx1, rows, ink or _w3_c("amber", 2), clear)
    return pix


def _tag_at(g, dx=0, dy=0, fill=TAG_FILL, letters=TAG_INK):  # noqa: F811
    """The label ticket where the old tag stood; red (Unplaced) with light lines."""
    red = fill != TAG_FILL
    _r4_ticket(g, g.p(1 + dx), g.p(1.5 + dy), g.p(22 + dx), g.p(14.5 + dy) - 1,
               fill if red else TICKET_FILL, edge_of(fill) if red else TICKET_EDGE,
               _w3_c("red", 5) if red else None)


@icon("abc")
def _(g):
    """Labels: the ticket as large as the square allows."""
    px = g.px
    m = 0 if px < 24 else 1
    t, b = g.by({16: (2, 14), 20: (2, 18), 24: (3, 21), 28: (3, 25), 32: (4, 28)})
    _r4_ticket(g, m, t, px - m, b)


def _v19_tool(g):
    """A label tool: the taller ticket (top left), and the square of its
    second element (lower right): (x0, y0, size)."""
    px = g.px
    x1 = round(px * .84)
    b = round(px * .66)
    s = round(px * .62)
    _r4_ticket(g, 0, 1, x1, b, clear=(px - s, px - s))
    return px - s, px - s, s


@icon("label-move")
def _(g):
    """Move label: a four-way arrow, shafts 1 px (16-20 px) or 3 px, heads
    two pixels wider each side than the shaft."""
    x0, y0, s = _v19_tool(g)
    px = g.px
    t = 1 if px < 28 else 3                       # shaft
    w = 3 if px < 20 else (5 if px < 28 else 7)   # head (odd: a 1 px point)
    x = x0 + (s - 1) // 2
    y = y0 + (s - 1) // 2
    R = s // 2 - (1 if px > 32 else 0)
    L = (w + 1) // 2
    X, Y = x + .5, y + .5
    h = t // 2
    pix = (head_set(X, y - R + L, w, "u")[0] | head_set(X, y + 1 + R - L, w, "d")[0]
           | head_set(Y, x - R + L, w, "l")[0] | head_set(Y, x + 1 + R - L, w, "r")[0]
           | rect_set(x - h, y - R + L, x + 1 + h, y + 1 + R - L) | rect_set(x - R + L, y - h, x + 1 + R - L, y + 1 + h))
    pix = {(a, c) for a, c in pix if 0 <= a < px and 0 <= c < px}
    _v19_halo(g, pix)
    g.pixels(pix, BLUE)


@icon("label-rotate")
def _(g):
    """Rotate label: a ring arrow, its ring 1 px (2 px from 28 px)."""
    x0, y0, s = _v19_tool(g)
    px = g.px
    d = s - (2 if px > 32 else 0)
    d -= d % 2
    w = 1 if px < 28 else 2
    X, Y = int(round(g.mid((x0 + s / 2) / g.k, d))), int(round(g.mid((y0 + s / 2) / g.k, d)))
    circles = getattr(_pxkit_sp.AA, "circles", {}).setdefault(px, [])
    before = len(circles)
    raw = g.ring_arrow_px(X, Y, d, True, w)
    del circles[before:]                         # disc_set's own records: before the fit moved it
    pix = _pxkit_fit(raw, px)
    _v19_halo(g, pix)
    g.pixels(pix, BLUE)


@icon("label-eye")
def _(g):
    """Show/hide labels: an eye (white, a blue iris, a dark pupil)."""
    x0, y0, s = _v19_tool(g)
    px = g.px
    W = s if s % 2 == 0 else s - 1
    X0 = px - W
    cx = X0 + W / 2
    H = 2 * round(W * .3)
    cy = y0 + s / 2
    R = (W * W / 4 + H * H / 4) / H
    off = R - H / 2
    eye = {(x, y) for x in range(X0, px) for y in range(int(cy - H / 2) - 1, int(cy + H / 2) + 1)
           if (x + .5 - cx) ** 2 + (abs(y + .5 - cy) + off) ** 2 <= R * R}
    _v19_halo(g, eye)
    g.shape(eye, WHITE)
    # its two arcs, for studio_pro.smooth_circles (as vector arcs: only along them)
    if not hasattr(_pxkit_sp.AA, "circles"):
        _pxkit_sp.AA.circles = {}
    arcs = _pxkit_sp.AA.circles.setdefault(px, [])
    for ccy, a, b in ((cy + off, math.atan2(-off, -W / 2), math.atan2(-off, W / 2)),
                      (cy - off, math.atan2(off, W / 2), math.atan2(off, -W / 2))):
        arcs.append((cx, ccy, R, (a, (b - a) % (2 * math.pi))))
    iris = round(W * .46)
    g.shape(disc_set(cx, cy, iris), BLUE_L)
    if px >= 20:
        g.pixels(disc_set(cx, cy, max(2, round(W * .2))), _W6_DARK)


@icon("label-pinned")
def _(g):
    """Pinned labels: a red pushpin at 45 degrees, larger."""
    x0, y0, s = _v19_tool(g)
    sc = s / (g.px * .62) * 1.45
    q = math.sqrt(.5)
    tx, ty = (x0 + .5) / g.k, (g.px - .5) / g.k

    def P(u, v):
        return ((tx + (u + v) * q) * g.k, (ty + (-u + v) * q) * g.k)
    outline = [(u * sc, v * sc) for u, v in ((3.2, -2.6), (4.6, -2.6), (4.6, -1.3), (7.2, -1.3), (7.2, -2.4),
                                               (8.8, -2.4), (8.8, 2.4), (7.2, 2.4), (7.2, 1.3), (4.6, 1.3),
                                               (4.6, 2.6), (3.2, 2.6))]
    body = poly_set([P(u, v) for u, v in outline])
    X, Y = int(tx * g.k), int(ty * g.k)
    n = round(3.4 * sc * q * g.k)
    needle = {(X + i, Y - 1 - i) for i in range(n)}
    body = {(a, c) for a, c in body if 0 <= a < g.px and 0 <= c < g.px}
    _v19_halo(g, body | needle)
    g.pixels(needle, SLATE)
    g.shape(body, RED)


@icon("label-placement")
def _(g):
    """Label placement: a red map pin (a round head with a white hole, a
    sharp point)."""
    x0, y0, s = _v19_tool(g)
    px = g.px
    w = round(s * .72)
    w -= (w - s) % 2                     # centred on the element's square
    cx = x0 + s / 2
    top = y0
    r = w / 2
    cy = top + r
    tip = px - .5
    sn = r / (tip - cy)
    c = math.sqrt(max(0.0, 1 - sn * sn))
    tri = poly_set([(cx, tip), (cx + r * c, cy + r * sn), (cx - r * c, cy + r * sn)])
    body = disc_set(cx, cy, w) | tri
    body = {(a, b) for a, b in body if 0 <= a < px and 0 <= b < px}
    _v19_halo(g, body)
    g.shape(body, RED)
    hole = round(w * .42)
    hole += (w - hole) % 2                       # the head's parity: centred, round (not a plus)
    g.pixels(disc_set(cx, cy, max(2, hole)), WHITE)


@icon("select-all")
def _(g):
    """Select All: the selection, a square in the shared selection yellow
    (Deselect's square without its X)."""
    px = g.px
    a = g.p(2)
    g.shape(rect_set(a, a, px - a, px - a), SEL)


@icon("deselect")
def _(g):
    """Deselect: the yellow selection crossed out by a red X in a thin white
    halo (red on yellow alone did not read)."""
    px = g.px
    a = g.p(2)
    b = px - a
    g.shape(rect_set(a, a, b, b), SEL)
    w = _r7_w(g)
    r = (b - a) * .26
    # the halo all round: square caps carry it a pixel past each end
    _r7_stroke(g, f"M{g.c - r:.3f} {g.c - r:.3f}L{g.c + r:.3f} {g.c + r:.3f}"
                  f"M{g.c + r:.3f} {g.c - r:.3f}L{g.c - r:.3f} {g.c + r:.3f}", WHITE, w + 2, cap="square")
    _r7_x(g, g.c, g.c, r, _w3_c("red", 3), w=w)


# ---- OGC web services: a globe with what the service serves (user: no
# letters). WMS (QGIS's one icon for WMS and WMTS): a folded map; WFS: a
# database drum (features); WCS: a raster grid (coverages). AMS and AFS
# keep their letters (the same map/feature pictures, another service).
def _v19_service(g):
    """The globe (upper left) and the element's square (lower right):
    (x0, y0, size)."""
    px = g.px
    D = round(px * .8)
    D -= D % 2 if px % 2 == 0 else 0
    _w1_globe(g, 0, 0, D, _W1_GLOBE, _W1_GLOBE_EDGE, _w1("#2d5c91"), parallels=(-.4, .4), lens=.33)
    s = round(px * .6)
    return px - s, px - s, s


def _v19_fold_map(g, X0, Y0, X1, Y1):
    """The folded map of Show in Overview (_w1_map), its panels allowed down
    to 2 px wide (small icons): three panels, the middle one darker, the
    top and bottom zigzag 1 row in 2 columns, 1 px edge and folds."""
    w = max(2, (X1 - X0 - 1) // 3)
    w -= w % 2
    o = w // 2
    edge = _w1("#458738")
    sheet, panels = set(), []
    for i in range(3):
        a = X0 + i * w
        part = set()
        for x in range(a, a + w + 1):
            k = (x - a) // 2
            t = Y0 + (o - k if i != 1 else k)
            b = Y1 - 1 - (k if i != 1 else o - k)
            part |= {(x, y) for y in range(t, b + 1)}
        panels.append(part)
        sheet |= part
    return sheet, panels, w, edge


@icon("web-wms")
def _(g):
    """WMS (and WMTS): the globe and Show in Overview's green folded map."""
    x0, y0, s = _v19_service(g)
    px = g.px
    w = 2 if px < 20 else (s + 2) // 3          # 4 px panels from 20 px, as the Overview map
    w -= w % 2
    X0 = px - (3 * w + 1)
    sheet, panels, w, edge = _v19_fold_map(g, X0, y0, px, px)
    _v19_halo(g, sheet)
    e = _w4_edge(sheet)
    folds = {(X0 + i * w, y) for i in (1, 2) for y in range(y0, px) if (X0 + i * w, y) in sheet}
    for i, part in enumerate(panels):
        g.pixels(part - e - folds, _w1("#6cbc5c") if i == 1 else _w1("#92cd86"))
    g.pixels(e | folds, edge)


@icon("web-wfs")
def _(g):
    x0, y0, s = _v19_service(g)
    px = g.px
    H = max(4, round(s * .36))
    X0, X1, Y0, Y1 = x0, px, y0, px
    drum = _r2_ell(X0, Y0, X1, Y0 + H) | _r2_ell(X0, Y1 - H, X1, Y1) | rect_set(X0, Y0 + H // 2, X1, Y1 - H // 2)
    _v19_halo(g, drum)
    span = (Y1 - 1) - (Y0 + H - 1)
    bands = (Y0 + H - 1 + round(span / 2),) if s < 14 else (Y0 + H - 1 + round(span / 3), Y0 + H - 1 + round(2 * span / 3))
    _w2_drum(g, X0, X1, Y0, Y1, 0, H, _w1("#6cbc5c"), _w1("#b5ddad"), bands)


@icon("web-wcs")
def _(g):
    """WCS: a raster, a mosaic of green tiles (2 x 2 under 20 px, else
    3 x 3) in three shades, 1 px gaps in the halo colour between them, no
    frame (a frame took each tile's tone)."""
    x0, y0, s = _v19_service(g)
    px = g.px
    n = 2 if px < 20 else 3
    cell = (s - (n - 1)) // n
    size = n * cell + n - 1
    X0, Y0 = px - size, px - size
    box = rect_set(X0, Y0, px, px)
    _v19_halo(g, box)
    tones = ((_w1("#458738"), _w1("#92cd86"), _w1("#6cbc5c")),
             (_w1("#92cd86"), _w1("#6cbc5c"), _w1("#458738")),
             (_w1("#6cbc5c"), _w1("#458738"), _w1("#92cd86")))
    g.rect_px(X0, Y0, px, px, HALO)             # the gaps: white, dark on dark themes (white glared)
    for i in range(n):
        for j in range(n):
            cx0, cy0 = X0 + i * (cell + 1), Y0 + j * (cell + 1)
            g.rect_px(cx0, cy0, cx0 + cell, cy0 + cell, tones[j][i])


icon("db-hana")(_w2_db_tag("SAP", si.TYPE_COLOURS["teal"]))
@icon("label-callout")
def _(g):
    """Callout: a yellow label whose wedge points down to the feature's dot;
    the ticket's soft lines in it (three where they fit)."""
    X0, Y0, X1, Y1 = g.p(7), g.p(2), g.p(23), g.p(15)
    a, b = g.p(9), g.p(14)
    tx, ty = g.p(5), g.p(19)
    wedge = poly_set([(a, Y1 - 1), (b, Y1 - 1), (tx, ty)])
    g.shape(rect_set(X0, Y0, X1, Y1) | wedge, TICKET_FILL, TICKET_EDGE)
    rows = sorted({y for x, y in g.inside if Y0 < y < Y1 - 1})
    _v19_lines(g, X0 + (3 if g.px >= 24 else 2), X1 - (3 if g.px >= 24 else 2), rows, _w3_c("amber", 2))
    g.dot(4, 20, RED, g.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 6}))


@icon("help-circle")
def _(g):
    """Help: the blue disc and a slim white "?" (Inter Regular, its stroke
    about the About sign's 2 px stem)."""
    d = g.p(23) - g.p(1)
    g.shape(disc_set(g.c, g.c, d), _w3_c("blue", 3), _w3_c("blue", 1))
    cap = int(round(g.px * .52))
    g.glyph("?", WHITE, cap, cx=g.c, cy=g.c, face="regular", bold=max(0.0, g.px * .03 - .3))
def _v19_plugins(g, badged=False):
    """Plugins (user's drawing, in place of the puzzle piece): three green
    squares with rounded corners and, top right, a blue square turned 45
    degrees, on whole pixels; the diamond's slants smoothed."""
    px = g.px
    gap = 1 if px < 20 else 2
    q = (px - gap) // 2                          # a cell
    a, b = 0, q + gap                            # cell starts
    m = 0 if px < 24 else 1                      # a margin in each cell

    def square(x, y):
        x0, y0, x1, y1 = x + m, y + m, x + q - m, y + q - m
        return rect_set(x0, y0, x1, y1) - {(x0, y0), (x1 - 1, y0), (x0, y1 - 1), (x1 - 1, y1 - 1)}
    green, edge = _W6_G6, _w3_c("green", 1)
    for x, y in ((a, a), (a, b)) + (() if badged else ((b, b),)):
        g.shape(square(x, y), green, edge)
    c = b + q / 2
    hw = q / 2 + (.5 if px >= 24 else 0)         # the diamond as wide as its cell
    diamond = poly_set([(c, a + q / 2 - hw), (c + hw, a + q / 2), (c, a + q / 2 + hw), (c - hw, a + q / 2)])
    diamond = {(x, y) for x, y in diamond if 0 <= x < px and 0 <= y < px}
    g.shape(diamond, _W6_B6, _w3_c("blue", 1))


icon("puzzle")(_v19_plugins)
# ==== v1.9 round 2 end ====

# ==== v1.9 round 3 (12.12.2026, user review) ====
# Web services: the element gold (the blue globe's complement, it stands
# out) with dark navy edges and inner lines (another hue than the fill: the
# calm pass keeps them as drawn, dark and crisp).
_V19_GOLD, _V19_GOLD_LIGHT, _V19_NAVY = _w3_c("amber", 3), _w3_c("amber", 5), _w3_c("blue", 0)


@icon("web-wms")
def _(g):
    """WMS (and WMTS): the globe and the folded map, gold panels (the middle
    one deeper), navy edge and folds."""
    x0, y0, s = _v19_service(g)
    px = g.px
    w = 2 if px < 20 else (s + 2) // 3
    w -= w % 2
    X0 = px - (3 * w + 1)
    sheet, panels, w, _edge = _v19_fold_map(g, X0, y0, px, px)
    _v19_halo(g, sheet)
    e = _w4_edge(sheet)
    folds = {(X0 + i * w, y) for i in (1, 2) for y in range(y0, px) if (X0 + i * w, y) in sheet}
    for i, part in enumerate(panels):
        g.pixels(part - e - folds, _V19_GOLD if i == 1 else _V19_GOLD_LIGHT)
    g.pixels(e | folds, _V19_NAVY)


@icon("web-wfs")
def _(g):
    """WFS: the globe and a gold database drum, navy edge and bands."""
    x0, y0, s = _v19_service(g)
    px = g.px
    H = max(4, round(s * .36))
    X0, X1, Y0, Y1 = x0, px, y0, px
    top = _r2_ell(X0, Y0, X1, Y0 + H)
    drum = top | _r2_ell(X0, Y1 - H, X1, Y1) | rect_set(X0, Y0 + H // 2, X1, Y1 - H // 2)
    _v19_halo(g, drum)
    g.shape(drum, _V19_GOLD, _V19_NAVY)
    g.shape(top, _V19_GOLD_LIGHT, _V19_NAVY)
    span = (Y1 - 1) - (Y0 + H - 1)
    for y in ((Y0 + H - 1 + round(span / 2),) if s < 14 else
              (Y0 + H - 1 + round(span / 3), Y0 + H - 1 + round(2 * span / 3))):
        oval = _r2_ell(X0, y - H + 1, X1, y + 1)
        mid = y - H / 2 + .5
        g.pixels({(x, yy) for x, yy in peel(oval, 1) if yy + .5 > mid and X0 < x < X1 - 1}, _V19_NAVY)


@icon("web-wcs")
def _(g):
    """WCS: the globe and a raster: a gold grid (2 x 2 cells under 20 px,
    else 3 x 3), every cell one gold, navy frame and grid lines."""
    x0, y0, s = _v19_service(g)
    px = g.px
    n = 2 if px < 20 else 3
    cell = (s - (n + 1)) // n
    size = n * cell + n + 1
    X0, Y0 = px - size, px - size
    box = rect_set(X0, Y0, px, px)
    _v19_halo(g, box)
    g.rect_px(X0, Y0, px, px, _V19_NAVY)
    for i in range(n):
        for j in range(n):
            cx0, cy0 = X0 + 1 + i * (cell + 1), Y0 + 1 + j * (cell + 1)
            g.rect_px(cx0, cy0, cx0 + cell, cy0 + cell, _V19_GOLD_LIGHT if (i + j) % 2 else _V19_GOLD)


# Plugins: under a badge the lower right square is left out, so the badge
# sits in its own clear corner (user: the badge did not show on the square).
def _v19_plugins_badged(g):
    _v19_plugins(g, badged=True)


icon("puzzle~badged")(_v19_plugins_badged)


# Browser: Home a wider house, GeoPackage's box filling the square.
@icon("home")
def _(g):
    """A house: a red 45 degree roof across the whole width, wide white
    walls under its eaves, a grey door."""
    px = g.px
    m = 1
    c = px // 2
    top = 0 if px < 24 else 1
    K = c - m
    roof = {(x, top + k) for k in range(K) for x in range(c - 1 - k, c + 1 + k)}
    e = g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3})
    wall = rect_set(m + e, top + K - 1, px - m - e, px - 1)
    g.shape(wall, WHITE, _R4_EDGE_GREY)
    g.shape(roof, _w1("#c75a52"), _w1("#8f352f"))
    dw = g.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 8})
    dh = g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 9})
    g.shape(rect_set(c - dw // 2, px - 1 - dh, c + dw // 2, px - 1), _w1("#96a0ad"), _w1("#596571"))


@icon("package")
def _(g):
    """GeoPackage: the cardboard box as large as the square allows."""
    px = g.px
    W = px - (px % 4)
    D = g.by({16: 7, 20: 9, 24: 11, 28: 13, 32: 15})
    while W // 2 + D > px:
        D -= 1
    x0 = (px - W) // 2
    y0 = (px - (W // 2 + D)) // 2
    box = _w4_box(g, x0, y0, W, D, *_r7_KRAFT)
    H = W // 2
    c = x0 + W // 2
    xa, ya = (x0 + c) // 2, y0 + H // 4
    xb = (c + x0 + W) // 2
    tape = {(x, ya + (x - xa) // 2) for x in range(xa + 1, xb)}
    yb = max(y for x, y in tape if x == xb - 1)
    side = {(xb - 1, y) for y in range(yb + 1, y0 + H + D) if (xb - 1, y + 1) in box}
    g.pixels((tape | side) - _w4_edge(box), "#a0704a")


# Label tools: Unplaced as large as Labels (in red); Rotate's ring a smooth
# stroke a little thicker; Properties' sliders in the element's square.
@icon("label-unplaced")
def _(g):
    px = g.px
    m = 0 if px < 24 else 1
    t, b = g.by({16: (2, 14), 20: (2, 18), 24: (3, 21), 28: (3, 25), 32: (4, 28)})
    _r4_ticket(g, m, t, px - m, b, RED, edge_of(RED), _w3_c("red", 5))


@icon("label-rotate")
def _(g):
    """Rotate label: a ring arrow drawn as a smooth stroke (1.5-2.5 px, a
    little thicker than a 1 px ring, lighter than 2 px), its head on whole
    pixels' grid of the same geometry; a halo where it lies on the ticket."""
    x0, y0, s = _v19_tool(g)
    px = g.px
    d = s - (2 if px > 32 else 0)
    d -= d % 2
    X, Y = int(round(g.mid((x0 + s / 2) / g.k, d))), int(round(g.mid((y0 + s / 2) / g.k, d)))
    circles = getattr(_pxkit_sp.AA, "circles", {}).setdefault(px, [])
    before = len(circles)
    raw = g.ring_arrow_px(X, Y, d, True, 2)
    del circles[before:]
    pix = _pxkit_fit(raw, px)
    dx = min(x for x, _ in pix) - min(x for x, _ in raw)
    dy = min(y for _, y in pix) - min(y for _, y in raw)
    _v19_halo(g, pix)
    t = max(1.5, min(2.5, px * .075))
    cx, cy = X + dx, Y + dy
    r = d / 2 - t / 2
    _r7_stroke(g, f"M{cx + r:.3f} {cy:.3f}A{r:.3f} {r:.3f} 0 1 1 {cx:.3f} {cy - r:.3f}", BLUE, t)
    hw = t / 2 + max(2.0, d * .2)
    hl = hw * 1.15
    _r7_aa(g, f"M{cx - .5:.3f} {cy - r - hw:.3f}L{cx - .5 + hl:.3f} {cy - r:.3f}L{cx - .5:.3f} {cy - r + hw:.3f}Z", BLUE)


@icon("label-props")
def _(g):
    """Label properties: the ticket and, lower right, a white card with two
    sliders (grey tracks, blue knobs) on it."""
    x0, y0, s = _v19_tool(g)
    px = g.px
    card = rect_set(x0, y0, px, px)
    _v19_halo(g, card)
    g.shape(card, WHITE, _R4_EDGE_GREY)
    n = 3 if s < 18 else 5                       # knob (odd: the track through its middle)
    pad = 2 if s < 14 else 3
    rows = (y0 + round(s * .32), y0 + s - 1 - round(s * .32))
    knobs = (x0 + round(s * .64), x0 + round(s * .36))
    for yc, kx in zip(rows, knobs):
        g.rect_px(x0 + pad, yc, px - pad, yc + 1, SLATE)
        g.shape(rect_set(kx - n // 2, yc - n // 2, kx - n // 2 + n, yc - n // 2 + n), _w3_c("blue", 3), _w3_c("blue", 1))


# Layer Properties (adjustments...): the knobs in the help / Save blue.
def _r7_sliders(g, knobs, line, horizontal=False):  # noqa: F811
    n = _r7_knob(g)
    for u, k in knobs:
        if horizontal:
            g.hl(u, 1, 23, line)
            c = g.start(u, 1)
            x0 = g.start(k, n)
            g.shape(rect_set(x0, c - n // 2, x0 + n, c - n // 2 + n), _w3_c("blue", 3), _w3_c("blue", 1))
        else:
            g.vl(u, 1, 23, line)
            c = g.start(u, 1)
            y0 = g.start(k, n)
            g.shape(rect_set(c - n // 2, y0, c - n // 2 + n, y0 + n), _w3_c("blue", 3), _w3_c("blue", 1))
# ==== v1.9 round 3 end ====


# ==== v1.9 round 4 (13.12.2026, user review) ====
# Web services: the gold element read as an ugly orange. Now raspberry: no
# blue or green (the globe's colours), clear of the red of Deselect / errors,
# strong on light and dark themes. Fixed colours (EXACT_COLOURS, past the
# palette families: none has this hue). Inner lines (folds, drum bands, grid)
# navy, another hue than the fill, so the calm pass keeps them crisp. The
# outer edge navy on light themes, the fill itself on dark ones (DARK_SWAP:
# a navy rim vanished into the dark page and the element looked smaller).
# The element's square is larger: 66 % of the icon (was 60 %). Its fills and
# rim are drawn as fills (line=False): over the globe, pxkit's lines-inside-
# bodies step (LINE_FROM) lightened them off the fixed colours.
_V20_BERRY, _V20_BERRY_LIGHT, _V20_BERRY_EDGE = "#ad2a5c", "#d25785", "#7a2041"
_pxkit_sp.studio_sharp.EXACT_COLOURS.update({
    _V20_BERRY[1:]: _V20_BERRY,
    _V20_BERRY_LIGHT[1:]: _V20_BERRY_LIGHT,
    _V20_BERRY_EDGE[1:]: _pxkit_sp.studio_sharp.palette(_V19_NAVY[1:], "light"),
})
DARK_SWAP[_V20_BERRY_EDGE] = _V20_BERRY
V20_SERVICE_SHARE = .66


def _v19_service(g):   # noqa: F811 (redefined: a larger element square)
    """The globe (upper left) and the element's square (lower right):
    (x0, y0, size)."""
    px = g.px
    D = round(px * .8)
    D -= D % 2 if px % 2 == 0 else 0
    _w1_globe(g, 0, 0, D, _W1_GLOBE, _W1_GLOBE_EDGE, _w1("#2d5c91"), parallels=(-.4, .4), lens=.33)
    s = round(px * V20_SERVICE_SHARE)
    return px - s, px - s, s


@icon("web-wms")
def _(g):
    """WMS (and WMTS): the globe and the folded map, raspberry panels (the
    middle one deeper), navy folds."""
    x0, y0, s = _v19_service(g)
    px = g.px
    w = 2 if px < 20 else (s + 2) // 3
    w -= w % 2
    X0 = px - (3 * w + 1)
    sheet, panels, w, _edge = _v19_fold_map(g, X0, y0, px, px)
    _v19_halo(g, sheet)
    e = _w4_edge(sheet)
    folds = {(X0 + i * w, y) for i in (1, 2) for y in range(y0, px) if (X0 + i * w, y) in sheet}
    for i, part in enumerate(panels):
        g.pixels(part - e - folds, _V20_BERRY if i == 1 else _V20_BERRY_LIGHT, line=False)
    g.pixels(e - folds, _V20_BERRY_EDGE, line=False)
    g.pixels(folds, _V19_NAVY)


@icon("web-wfs")
def _(g):
    """WFS: the globe and a raspberry database drum, navy bands."""
    x0, y0, s = _v19_service(g)
    px = g.px
    H = max(4, round(s * .36))
    X0, X1, Y0, Y1 = x0, px, y0, px
    top = _r2_ell(X0, Y0, X1, Y0 + H)
    drum = top | _r2_ell(X0, Y1 - H, X1, Y1) | rect_set(X0, Y0 + H // 2, X1, Y1 - H // 2)
    _v19_halo(g, drum)
    rim = _w4_edge(drum)
    g.pixels(drum - rim, _V20_BERRY, line=False)
    g.pixels(rim, _V20_BERRY_EDGE, line=False)
    g.pixels(top - rim, _V20_BERRY_LIGHT, line=False)
    g.pixels({p for p in _w4_edge(top) if p not in rim}, _V19_NAVY)
    span = (Y1 - 1) - (Y0 + H - 1)
    for y in ((Y0 + H - 1 + round(span / 2),) if s < 14 else
              (Y0 + H - 1 + round(span / 3), Y0 + H - 1 + round(2 * span / 3))):
        oval = _r2_ell(X0, y - H + 1, X1, y + 1)
        mid = y - H / 2 + .5
        g.pixels({(x, yy) for x, yy in peel(oval, 1) if yy + .5 > mid and X0 < x < X1 - 1}, _V19_NAVY)


@icon("web-wcs")
def _(g):
    """WCS: the globe and a raster: a raspberry grid (2 x 2 cells under
    20 px, else 3 x 3) in two tones, navy grid lines."""
    x0, y0, s = _v19_service(g)
    px = g.px
    n = 2 if px < 20 else 3
    cell = (s - (n + 1)) // n
    size = n * cell + n + 1
    X0, Y0 = px - size, px - size
    box = rect_set(X0, Y0, px, px)
    _v19_halo(g, box)
    rim = _w4_edge(box)
    g.pixels(box - rim, _V19_NAVY, line=False)
    g.pixels(rim, _V20_BERRY_EDGE, line=False)
    for i in range(n):
        for j in range(n):
            cx0, cy0 = X0 + 1 + i * (cell + 1), Y0 + 1 + j * (cell + 1)
            g.pixels(rect_set(cx0, cy0, cx0 + cell, cy0 + cell), _V20_BERRY_LIGHT if (i + j) % 2 else _V20_BERRY,
                     line=False)


# ==== v1.9 round 4 end ====


# ==== v1.9 round 5 (15.12.2026, user review) ====
# - Web services: the element larger (72 % of the icon) in the colours of
#   its own icon (user: consistency): the overview map's green map, the
#   database's blue drum, the raster's coloured grid; a 1 px halo where it
#   lies on the globe; the globe is Set CRS's (white grid on a mid blue).
# - Deselect: the red X without its white halo.
# - Unplaced labels: the yellow ticket of every label tool with a small red
#   X as its element (lower right).
# - Toolbox a clearer red; Pan's arrowheads near black (near white on dark
#   themes) and its blue stronger.
# - Database tags: a taller drum (it starts on the top row, and from 24 px
#   the tag starts 2 px lower with 1 px less padding: letters the same size).
# - Clock and cloud: drawn as smooth anti-aliased shapes (their pixel rings
#   and lobes read stepped); the hands, ticks and arrows stay on whole pixels.
V21_SERVICE_SHARE = .72


def _v21_px(g, pix, col):
    """Pixels drawn exactly in `col` (data-line: no shading, no boost; and
    not lightened as a line inside a body from 32 px)."""
    was = getattr(g, "_in_shape", False)
    g._in_shape = True
    try:
        g.pixels(pix, col)
    finally:
        g._in_shape = was


def _v19_service(g):   # noqa: F811 (redefined: Set CRS's globe, a larger element square)
    """The globe (upper left, white grid) and the element's square (lower
    right): (x0, y0, size)."""
    px = g.px
    D = round(px * .8)
    D -= D % 2 if px % 2 == 0 else 0
    _w1_globe(g, 0, 0, D, _W1_CRS_FILL, _W1_CRS_LINE, _W1_CRS_EDGE, parallels=(-.5, 0, .5), lens=.55, meridian=True)
    s = round(px * V21_SERVICE_SHARE)
    return px - s, px - s, s


@icon("web-wms")
def _(g):
    """WMS (and WMTS): the globe and the overview map's green folded map
    (the middle panel deeper), in a 1 px halo over the globe."""
    x0, y0, s = _v19_service(g)
    px = g.px
    w = 2 if px < 20 else (s + 2) // 3
    w -= w % 2
    X0 = px - (3 * w + 1)
    sheet, panels, w, edge = _v19_fold_map(g, X0, y0, px, px)
    _v19_halo(g, sheet)
    e = _w4_edge(sheet)
    folds = {(X0 + i * w, y) for i in (1, 2) for y in range(y0, px) if (X0 + i * w, y) in sheet}
    for i, part in enumerate(panels):
        g.pixels(part - e - folds, _w1("#6cbc5c") if i == 1 else _w1("#92cd86"))
    g.pixels(e | folds, edge)


@icon("web-wfs")
def _(g):
    """WFS: the globe and the database icon's blue drum (lighter lid, bands)."""
    x0, y0, s = _v19_service(g)
    px = g.px
    H = max(4, round(s * .36))
    X0, X1, Y0, Y1 = x0, px, y0, px
    drum = _r2_ell(X0, Y0, X1, Y0 + H) | _r2_ell(X0, Y1 - H, X1, Y1) | rect_set(X0, Y0 + H // 2, X1, Y1 - H // 2)
    _v19_halo(g, drum)
    span = (Y1 - 1) - (Y0 + H - 1)
    bands = ((Y0 + H - 1 + round(span / 2),) if s < 14 else
             (Y0 + H - 1 + round(span / 3), Y0 + H - 1 + round(2 * span / 3)))
    _w2_drum(g, X0, X1, Y0, Y1, 0, H, _w2_DB, _w2_DB_LID, bands)


@icon("web-wcs")
def _(g):
    """WCS: the globe and the raster icon's grid: a white sheet, its cells
    in the raster colours (blue, teal, green, amber, red along the
    diagonals), 2 x 2 cells under 20 px, else 3 x 3."""
    x0, y0, s = _v19_service(g)
    px = g.px
    n = 2 if px < 20 else 3
    cell = (s - (n + 1)) // n
    size = n * cell + n + 1
    X0, Y0 = px - size, px - size
    box = rect_set(X0, Y0, px, px)
    _v19_halo(g, box)
    g.shape(box, WHITE, _w4_AMB_D)
    ramp = (_w4_BLUE_E, _w4_TEAL, _w4_GREEN_M, _w4_AMB_L, "#cc3d33")
    for i in range(n):
        for j in range(n):
            cx0, cy0 = X0 + 1 + i * (cell + 1), Y0 + 1 + j * (cell + 1)
            g.pixels(rect_set(cx0, cy0, cx0 + cell, cy0 + cell), ramp[(i + j) * (2 if n == 2 else 1)])


@icon("deselect")
def _(g):
    """Deselect: the yellow selection crossed out by a red X (no halo)."""
    px = g.px
    a = g.p(2)
    b = px - a
    g.shape(rect_set(a, a, b, b), SEL)
    _r7_x(g, g.c, g.c, (b - a) * .26, _w3_c("red", 2), w=_r7_w(g))


@icon("label-unplaced")
def _(g):
    """Unplaced labels: the yellow ticket of the label tools and, as the
    element (lower right), a small red X in a halo over the ticket."""
    x0, y0, s = _v19_tool(g)
    px = g.px
    w = max(1.7, px * .1)
    cx = cy = px - s / 2
    r = s * .3
    # The halo: whole pixels within w/2 + 1 of either arm, over the ticket only.
    near = set()
    for x in range(x0 - 2, px):
        for y in range(y0 - 2, px):
            u, v = x + .5 - cx, y + .5 - cy
            for sx in (1, -1):
                t = max(-r, min(r, (u + sx * v * 1) / 2))
                d = math.hypot(u - t, v - sx * t)
                if d <= w / 2 + 1.0:
                    near.add((x, y))
    g.pixels(near & set(g.steps), HALO)
    _r7_x(g, cx, cy, r, _W6_R6, w=w)


_V2_BOX, _V2_BOX_LID = "#d8453b", "#a8332b"
_pxkit_sp.studio_sharp.EXACT_COLOURS.update({_V2_BOX[1:]: _V2_BOX, _V2_BOX_LID[1:]: _V2_BOX_LID})


@icon("toolbox")
def _(g):
    """The red toolbox: grey handle, a lid seam, a white latch."""
    px = g.px
    x0, x1 = 1, px - 1
    y0 = g.p(6)
    yb = px - 1 - (px >= 24)
    cut = 1
    hw = g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 6})
    hh = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    c = px / 2
    handle = rect_set(c - hw, y0 - hh, c + hw, y0) - rect_set(c - hw + 1, y0 - hh + 1, c + hw - 1, y0)
    g.pixels(handle, _W6_S38)
    box = {(x, y) for x in range(x0, x1) for y in range(y0, yb)
           if (y - y0) + min(x - x0, x1 - 1 - x) >= cut}
    g.shape(box, _V2_BOX)
    sy = y0 + g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 9})
    g.pixels(rect_set(x0 + 1, sy, x1 - 1, sy + 1), _V2_BOX_LID)
    lw = g.by({16: 4, 20: 4, 24: 4, 28: 6, 32: 6})
    lh = g.by({16: 4, 20: 4, 24: 4, 28: 5, 32: 5})
    g.shape(rect_set(c - lw / 2, sy - lh // 2, c + lw / 2, sy - lh // 2 + lh), _W6_S85, _W6_S5)


PAN_ARROW_V21, PAN_BLUE, PAN_BLUE_EDGE = "#17212e", "#2f7fd6", "#1b5ca8"
_pxkit_sp.studio_sharp.EXACT_COLOURS.update({c[1:]: c for c in (PAN_ARROW_V21, PAN_BLUE, PAN_BLUE_EDGE)})
DARK_SWAP[PAN_ARROW_V21] = "#eceef0"
_pxkit_sp.studio_sharp.EXACT_COLOURS["eceef0"] = "#eceef0"
_pxkit_sp.CALM_KEEP.update({(0x17, 0x21, 0x2e), (0xec, 0xee, 0xf0), (0x2f, 0x7f, 0xd6), (0x1b, 0x5c, 0xa8)})


@icon("hand-stop")
def _(g):
    """Pan: a strong blue square and four near-black arrowheads (near white
    on dark themes), as v1.8's: bases 2 px narrower than the square, 2 px
    clear of it, each ending in a 1 px point."""
    px = g.px
    d, gap = g.by({16: (5, 2), 20: (7, 2), 24: (9, 2), 28: (11, 2), 32: (13, 2)})
    C = px // 2 - 1
    a, b = C - d // 2, C + d // 2 + 1
    sq = rect_set(a, a, b, b)
    edge = peel(sq, 1)
    _v21_px(g, edge, PAN_BLUE_EDGE)
    _v21_px(g, sq - edge, PAN_BLUE)
    w, cx = d - 2, C + .5
    heads = (head_set(cx, a - gap, w, "u")[0] | head_set(cx, b + gap, w, "d")[0]
             | head_set(cx, a - gap, w, "l")[0] | head_set(cx, b + gap, w, "r")[0])
    g.pixels(heads, PAN_ARROW_V21)


def _v21_db_tag(label, colour):
    """A database: the drum on top (from the first row, taller), the type
    tag under it; from 24 px the tag starts 2 px lower with 1 px padding,
    so its letters keep their size."""
    import html as _html  # pylint: disable=import-outside-toplevel

    def draw(g):
        px = g.px
        low = 2 if px >= 24 else 0
        top = g.p(9) + low
        X0, X1 = g.p(3.5), px - g.p(3.5)
        c = g.by({16: 2, 20: 2, 24: 2, 28: 3, 32: 3})
        H = 2 * c + 1 + (px >= 20)
        bands = (top - 1,) if top - H >= 4 else ()
        _w2_drum(g, X0, X1, 0, top + c + 1, c, H, _w2_PLAIN, _w2_PLAIN_LID, bands)
        g.shape(rect_set(1, top, px - 1, px - 1), si._tag_colour(colour))
        _w2_flat(g)
        inner = (px - 1) - top - 2
        pad = 1 if px < 24 else 2 - (low // 2)
        cap = max(4, inner - 2 * pad)
        g.glyph(_html.unescape(label), WHITE, cap, cx=px / 2, cy=(top + px - 1) / 2, bold=.03 * px,
                maxw=px - 4 - 2 * (1 if px < 24 else 1))
    return draw


for _v21_name, _v21_label, _v21_col in (("db-postgres", "PG", si.TYPE_COLOURS["blue"]),
                                        ("db-oracle", "ORA", si.TYPE_COLOURS["red"]),
                                        ("db-mssql", "MS", _w3_c("amber", 2)),
                                        ("db-hana", "SAP", si.TYPE_COLOURS["teal"]),
                                        ("db-spatialite", "LITE", si.TYPE_COLOURS["green"])):
    icon(_v21_name)(_v21_db_tag(_v21_label, _v21_col))


# Smooth curves: anti-aliased fills and strokes (studio_pro.AA), the marks
# drawn after them (ticks, hands, arrows) on whole pixels above them.
CLOCK_FACE = "#fdfdfd"
DARK_SWAP[CLOCK_FACE] = "#d3d6d9"          # the calm pass dimmed the face so on dark themes


def _v21_circle_d(cx, cy, r):
    return (f"M{cx - r:.3f} {cy:.3f}A{r:.3f} {r:.3f} 0 1 0 {cx + r:.3f} {cy:.3f}"
            f"A{r:.3f} {r:.3f} 0 1 0 {cx - r:.3f} {cy:.3f}Z")


def _clock(g):  # noqa: F811 (round 5: a smooth ring)
    px = g.px
    d = g.p(23) - g.p(1)
    c = g.c
    w = max(1.25, min(2.2, px * .058))
    r = d / 2 - w / 2
    _r7_aa(g, _v21_circle_d(c, c, r + w * .25), CLOCK_FACE)
    _r7_stroke(g, _v21_circle_d(c, c, r), BLUE, w)
    x0 = int(c - g.T // 2)                     # the hands' column and row
    ri = d / 2 - w                             # the face's radius
    lo, hi = int(math.floor(c - ri)), int(math.ceil(c + ri)) - 1
    n = g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3})
    ticks = (rect_set(x0, lo, x0 + 1, lo + n) | rect_set(x0, hi - n + 1, x0 + 1, hi + 1)
             | rect_set(lo, x0, lo + n, x0 + 1) | rect_set(hi - n + 1, x0, hi + 1, x0 + 1))
    g.pixels(ticks, BLUE)
    _clock_hands(g)


icon("clock")(_clock)
icon("history")(_clock)

CLOUD_FILL, CLOUD_EDGE = "#c2d5ec", "#7f94ae"
DARK_SWAP[CLOUD_FILL] = "#b3c0cf"           # as dim as the calm pass made it on dark themes
DARK_SWAP[CLOUD_EDGE] = "#b3c0cf"           # no rim on dark themes (as before)
CLOUD_ARROW_FILL = "#a3c4ea"
DARK_SWAP[CLOUD_ARROW_FILL] = "#a9bdd3"
CLOUD_FILL_DARK = "#b3c0cf"
_pxkit_sp.studio_sharp.EXACT_COLOURS.update({c[1:]: c for c in (CLOUD_FILL, CLOUD_EDGE, CLOUD_ARROW_FILL,
                                                                CLOUD_FILL_DARK, "#a9bdd3", CLOCK_FACE,
                                                                DARK_SWAP[CLOCK_FACE])})


def _v21_cloud(g, fill, edge, base=None):
    """A smooth cloud mirrored about the middle: two equal end lobes on a
    flat base, a big lobe in the middle on top; an anti-aliased rim."""
    px = g.px
    m, b0, de, dt = g.by({16: (1, 13, 6, 9), 20: (1, 16, 8, 11), 24: (1, 19, 9, 13), 28: (2, 22, 10, 15),
                          32: (2, 25, 12, 17)})
    c = px / 2
    x0, x1 = m, px - m
    ry = b0 - de / 2
    ty = b0 - de / 2 - (dt - de) / 2 - dt * .18
    top = ty - dt / 2
    dy = (round((px - (b0 - top)) / 2 - top) if base is None else base - b0)
    w = max(1.0, min(1.8, px * .055))

    def body(k):
        rl, rt = de / 2 - k, dt / 2 - k
        lx, rx = x0 + de / 2, x1 - de / 2
        return (_v21_circle_d(lx, ry + dy, rl) + _v21_circle_d(rx, ry + dy, rl) + _v21_circle_d(c, ty + dy, rt)
                + f"M{lx:.3f} {ry + dy:.3f}V{b0 + dy - k:.3f}H{rx:.3f}V{ry + dy:.3f}Z")
    g.add(f'<path d="{body(0)}" fill="{edge}" fill-rule="nonzero" stroke="none" data-aa="1"/>')
    g.add(f'<path d="{body(w)}" fill="{fill}" fill-rule="nonzero" stroke="none" data-aa="1"/>')
    g.text = True


@icon("cloud")
def _(g):
    _v21_cloud(g, CLOUD_FILL, CLOUD_EDGE)


def _r7_cloud_arrow(g, down, col):  # noqa: F811 (round 5: the smooth cloud)
    _v21_cloud(g, CLOUD_ARROW_FILL, CLOUD_EDGE, g.p(17))
    s, w = g.by({16: 2, 20: 2, 24: 2, 28: 4, 32: 4}), g.by({16: 6, 20: 8, 24: 10, 28: 10, 32: 12})
    top, bottom = g.p(10.5), g.px - 1
    _w2_varrow(g, top, bottom, col, s, w) if down else _w2_varrow(g, bottom, top, col, s, w)


icon("cloud-download")(lambda g: _r7_cloud_arrow(g, True, BLUE))
icon("cloud-upload")(lambda g: _r7_cloud_arrow(g, False, GREEN))
# ==== v1.9 round 5 end ====


# ==== v2.0 (26.12.2026, user review) ====
# - Toolbox: the bookmark's red (its own exact red read too saturated).
# - Hammer: a brown wooden handle (the pale wood read yellow, and at small
#   sizes on dark themes its edge a glowing amber).
# - Magnifiers: brighter glass on dark themes and marks (+, -, 1:1, arrows)
#   in one strong blue, + and - two pixels thick, so they read at 16 px too.
# - XYZ: the globe and a pyramid of map tiles (a tile service's zoom
#   levels); it shared the overview map's drawing.
# - REST: the globe and a server (was the letters API); ArcGIS map and
#   feature servers: that server with the folded map or the drum, as WMS
#   and WFS are the globe with them.
try:
    from . import studio_pxkit
except ImportError:  # imported on its own (tools/)
    import studio_pxkit  # pylint: disable=import-error
_sharp20 = _pxkit_sp.studio_sharp


def _v20_exact(*colours):
    """Colours shown exactly as written: past the palette, the calm pass
    and the lightening of lines inside bodies."""
    for col in colours:
        v = col[1:].lower()
        _sharp20.EXACT_COLOURS[v] = "#" + v
        _pxkit_sp.CALM_KEEP.add(tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)))
        studio_pxkit.KEEP_LINES.add(col)


# ---- toolbox ----------------------------------------------------------------
_V2_BOX, _V2_BOX_LID = _W6_R6, _w3_c("red", 2)      # read by the toolbox drawing above


# ---- hammer -------------------------------------------------------------------
WOOD_BROWN, WOOD_BROWN_EDGE = "#a9713f", "#87552b"
WOOD_BROWN_DARK, WOOD_BROWN_EDGE_DARK = "#bf834c", "#a56c38"
_v20_exact(WOOD_BROWN, WOOD_BROWN_EDGE, WOOD_BROWN_DARK, WOOD_BROWN_EDGE_DARK)
DARK_SWAP.update({WOOD_BROWN: WOOD_BROWN_DARK, WOOD_BROWN_EDGE: WOOD_BROWN_EDGE_DARK})


@icon("tool")
def _(g):
    """A hammer: a brown wooden handle from the lower left, a grey head
    across its top end."""
    px = g.px
    L = g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 6})
    W = g.by({16: 1.5, 20: 2, 24: 2, 28: 2.5, 32: 3})
    m = L + W
    cx, cy = px - m, m
    h = g.by({16: 1.25, 20: 1.5, 24: 2, 28: 2, 32: 2.5})
    handle = poly_set([(0, px - 2 * h), (2 * h, px), (cx + h, cy + h), (cx - h, cy - h)])
    handle = {(x, y) for x, y in handle if 0 <= x < px and 0 <= y < px}
    _v21_px(g, handle, WOOD_BROWN)
    # Its shaded side (lower right), not an outline: the handle stays wood.
    shade = {(x, y) for x, y in handle if (x + 1, y) not in handle or (x, y + 1) not in handle}
    _v21_px(g, shade, WOOD_BROWN_EDGE)
    head = poly_set([(cx + L + W, cy + L - W), (cx + L - W, cy + L + W), (cx - L - W, cy - L + W), (cx - L + W, cy - L - W)])
    head = {(x, y) for x, y in head if 0 <= x < px and 0 <= y < px}
    head = {(x, y) for x, y in head if sum((x + dx, y + dy) in head for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) > 1}
    g.pixels(head, _W6_S62)


# ---- magnifiers -----------------------------------------------------------------
GLASS_DARK = "#e3edf8"
DARK_SWAP[GLASS] = GLASS_DARK
ZOOM_BLUE = "#1a5cad"
_v20_exact(GLASS_DARK, ZOOM_BLUE)


# ---- databases ------------------------------------------------------------------
# On dark themes a pale blue lid (dimmed like paper, it was grey); and bands
# only as many as leave three rows between them (with two, the fill between
# them turned into a muddy line).
DRUM_LID_DARK = "#c9def5"
DARK_SWAP[_w2_PLAIN_LID] = DRUM_LID_DARK
_v20_exact(DRUM_LID_DARK)


def _v20_bands(first, last):
    """Rows of a drum's bands between its lid's edge and its bottom."""
    span = last - first
    n = 2 if span / 3 >= 4 else 1
    return tuple(first + round(span * i / (n + 1)) for i in range(1, n + 1))


@icon("database")
def _(g):
    """A wide blue cylinder: a lighter oval lid, its bands."""
    px = g.px
    H = g.by({16: 5, 20: 6, 24: 7, 28: 8, 32: 9})
    _w2_drum(g, 1, px - 1, 1, px - 1, 0, H, _w2_DB, _w2_DB_LID, _v20_bands(H, px - 2))


ICONS["layers-source"] = ICONS["database"]


@icon("web-wfs")
def _(g):
    """WFS: the globe and the database icon's blue drum."""
    x0, y0, s = _v19_service(g)
    px = g.px
    H = max(4, round(s * .36))
    drum = (_r2_ell(x0, y0, px, y0 + H) | _r2_ell(x0, px - H, px, px)
            | rect_set(x0, y0 + H // 2, px, px - H // 2))
    _v19_halo(g, drum)
    _w2_drum(g, x0, px, y0, px, 0, H, _w2_DB, _w2_DB_LID, _v20_bands(y0 + H - 1, px - 1))


def _glass(g):   # noqa: F811 (an even diameter: two-pixel marks sit on its middle)
    """The zoom glass and its handle; (centre x, centre y, diameter)."""
    d = g.by({16: 12, 20: 14, 24: 16, 28: 20, 32: 22})
    X = Y = g.p(1) + d / 2
    g.shape(disc_set(X, Y, d), GLASS)
    t = g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5})
    s0 = int(X + d * .36)
    n2 = g.p(23) - s0 - t + 1
    g.pixels({(s0 + i + j, s0 + i) for i in range(n2) for j in range(t)} - disc_set(X, Y, d), SLATE)
    return X, Y, d


def _v20_mark(X, Y, a, w, plus):
    """A + or - reaching `a` px each way from (X, Y), `w` (even) px thick."""
    cx, cy, h = int(X), int(Y), w // 2
    pix = rect_set(cx - a, cy - h, cx + a, cy + h)
    return pix | rect_set(cx - h, cy - a, cx + h, cy + a) if plus else pix


def _v20_zoom(plus):
    def draw(g):
        X, Y, d = _glass(g)
        a, w = g.by({16: (3, 2), 20: (4, 2), 24: (5, 2), 28: (6, 2), 32: (7, 2)})
        g.pixels(_v20_mark(X, Y, a, w, plus), ZOOM_BLUE)
    return draw


icon("zoom-in")(_v20_zoom(True))
icon("zoom-out")(_v20_zoom(False))


@icon("zoom-native")
def _(g):
    """The glass with 1:1, its figures two pixels thick from 20 px."""
    X, Y, _d = _glass(g)
    cx, cy = int(X), int(Y)
    # figure's stem width, half height, gap to the colon
    w, h, gap = g.by({16: (1, 3, 1), 20: (2, 3, 1), 24: (2, 4, 1), 28: (2, 5, 2), 32: (2, 5, 2)})
    colon = rect_set(cx - 1, cy - h + 1, cx + 1, cy - h + 3) | rect_set(cx - 1, cy + h - 3, cx + 1, cy + h - 1)
    if g.px < 24:
        colon = rect_set(cx - 1, cy - 2, cx + 1, cy - 1) | rect_set(cx - 1, cy + 1, cx + 1, cy + 2)
    pix = colon
    for x0 in (cx - 1 - gap - w, cx + 1 + gap + 1):
        pix |= rect_set(x0, cy - h, x0 + w, cy + h) | rect_set(x0 - 1, cy - h + 1, x0, cy - h + 2)
    g.pixels(pix, ZOOM_BLUE)


def _glass_arrow(g, left):  # noqa: F811 (the even glass: a two-pixel shaft)
    X, Y, _d = _glass(g)
    cx, cy = int(X), int(Y)
    a, n = g.by({16: (4, 3), 20: (5, 4), 24: (6, 4), 28: (7, 5), 32: (8, 6)})
    # The head: columns one row taller each way per step, a two-pixel tip
    # on the shaft's two rows.
    pix = rect_set(cx - a, cy - 1, cx + a, cy + 1)
    for i in range(n):
        pix |= rect_set(cx - a + i, cy - 1 - i, cx - a + i + 1, cy + 1 + i)
    if not left:
        pix = {(2 * cx - 1 - x, y) for x, y in pix}
    g.pixels(pix, ZOOM_BLUE)


icon("zoom-last")(lambda g: _glass_arrow(g, True))
icon("zoom-next")(lambda g: _glass_arrow(g, False))


def _v20_small_glass(g, X, Y, d, end):
    """A small glass round (X, Y) with its handle down to pixel `end`."""
    disc = disc_set(X, Y, d)
    t = g.by({16: 2, 20: 2, 24: 2, 28: 3, 32: 3})
    s0 = int(X + d * .36)
    handle = {(s0 + i + j, s0 + i) for i in range(max(0, end - s0 - t + 1)) for j in range(t)} - disc
    g.shape(disc, GLASS)
    g.pixels(handle, SLATE)


@icon("zoom-scan")
def _(g):
    """Zoom to everything: the glass inside the four corners of the map."""
    px = g.px
    n = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    a, b = g.p(1), px - g.p(1)
    corners = set()
    for x0, x1 in ((a, a + n), (b - n, b)):
        corners |= rect_set(x0, a, x1, a + 1) | rect_set(x0, b - 1, x1, b)
        corners |= rect_set(a, x0, a + 1, x1) | rect_set(b - 1, x0, b, x1)
    g.pixels(corners, _w5_FRAME)
    d = g.by({16: 7, 20: 9, 24: 11, 28: 13, 32: 15})
    X = Y = g.by({16: 7.5, 20: 9.5, 24: 10.5, 28: 12.5, 32: 14.5})
    _v20_small_glass(g, X, Y, d, b - 2)


# ---- services -------------------------------------------------------------------
def _v20_tiles(g, x0, y0, s):
    """A pyramid of map tiles (one, two, three across: zoom levels) in the
    square from (x0, y0), `s` px: the tiles, by row."""
    rows = 3
    gap = 1
    t = (s - gap * (rows - 1)) // rows
    h = t
    wide = rows * t + (rows - 1) * gap
    X0, Y0 = x0 + s - wide, y0 + s - (rows * h + (rows - 1) * gap)
    tiles = []
    for r in range(rows):
        n = r + 1
        w = n * t + (n - 1) * gap
        off = (wide - w) // 2
        tiles.append([rect_set(X0 + off + i * (t + gap), Y0 + r * (h + gap),
                               X0 + off + i * (t + gap) + t, Y0 + r * (h + gap) + h) for i in range(n)])
    return tiles


@icon("web-xyz")
def _(g):
    """XYZ tiles: the globe and a pyramid of map tiles, one a zoom level
    up, two and three below it."""
    x0, y0, s = _v19_service(g)
    tiles = _v20_tiles(g, x0, y0, s)
    _v19_halo(g, set().union(*(t for row in tiles for t in row)))
    # No sliver of the globe on the pyramid's far side.
    right, first = max(x for x, _y in tiles[0][0]), min(y for _x, y in tiles[0][0])
    g.pixels({(x, y) for x, y in g.steps if x > right and y >= first}, HALO)
    for row, colour in zip(tiles, V20_TILE_ROWS):
        for tile in row:
            g.pixels(tile, colour)


V20_TILE_ROWS = (_w3_c("purple", 2), _w3_c("purple", 3), _w3_c("purple", 4))


def _v20_server(g, X0, Y0, X1, Y1, units, halo=False):
    """A server: `units` slate boxes one over the other, each with a green
    light and a vent line."""
    H = Y1 - Y0
    h = (H - (units - 1)) // units
    Y0 = Y1 - (units * h + units - 1)
    boxes = [rect_set(X0, Y0 + i * (h + 1), X1, Y0 + i * (h + 1) + h) for i in range(units)]
    if halo:
        _v19_halo(g, set().union(*boxes))
    lamp = 1 if h < 5 else 2
    for i, box in enumerate(boxes):
        g.pixels(box, V20_SERVER)
        y = Y0 + i * (h + 1) + (h - lamp) // 2
        g.pixels(rect_set(X1 - 1 - lamp - (h >= 5), y, X1 - 1 - (h >= 5), y + lamp), V20_LAMP)
        g.pixels(rect_set(X0 + 1 + (h >= 5), y, X0 + 1 + (h >= 5) + max(2, (X1 - X0) // 2 - 2), y + lamp), V20_VENT)
    return set().union(*boxes)


V20_SERVER, V20_VENT, V20_LAMP = "#5d6c7e", "#c3ccd6", "#7bd66b"
V20_SERVER_DARK = "#8896a8"
V20_VENT_DARK = "#e8edf2"
V20_LAMP_DARK = "#8bf07a"
_v20_exact(V20_SERVER, V20_VENT, V20_LAMP, V20_SERVER_DARK, V20_VENT_DARK, V20_LAMP_DARK)
DARK_SWAP.update({V20_SERVER: V20_SERVER_DARK, V20_VENT: V20_VENT_DARK, V20_LAMP: V20_LAMP_DARK})


@icon("web-rest")
def _(g):
    """REST services: the globe and the server that answers."""
    x0, y0, s = _v19_service(g)
    px = g.px
    _v20_server(g, x0, y0, px, px, 3, halo=True)


def _v20_host(g):
    """The server (upper left) an ArcGIS service runs on, and the square of
    the service's element (lower right)."""
    px = g.px
    D = round(px * .8)
    _v20_server(g, 0, 0, D, D, 3)
    s = round(px * V21_SERVICE_SHARE)
    return px - s, px - s, s


def _v20_on_host(name):
    """A web-* drawing with the server in the globe's place."""
    draw = ICONS[name]

    def drawn(g):
        global _v19_service  # pylint: disable=global-statement
        own, _v19_service = _v19_service, _v20_host
        try:
            draw(g)
        finally:
            _v19_service = own
    return drawn


@icon("zoom-pan")
def _(g):
    """Zoom to a bookmark: the small glass between four arrowheads."""
    px = g.px
    c = px // 2
    n = g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    a = g.p(1)
    heads = set()
    for i in range(n):
        row = rect_set(c - 1 - i, a + i, c + 1 + i, a + i + 1)
        heads |= row | {(x, px - 1 - y) for x, y in row} | {(y, x) for x, y in row} | {(px - 1 - y, x) for x, y in row}
    g.pixels(heads, _w5_FRAME)
    d = g.by({16: 6, 20: 8, 24: 10, 28: 12, 32: 14})
    X = Y = c - (1 if px >= 20 else 0)
    _v20_small_glass(g, X, Y, d, X + d // 2 + g.by({16: 3, 20: 3, 24: 4, 28: 4, 32: 5}))


icon("web-ams")(_v20_on_host("web-wms"))
icon("web-afs")(_v20_on_host("web-wfs"))
# ==== v2.0 end ====


# ==== v2.0 round 2 (27.12.2026, user review) ====
# - Elements laid over a globe, server or drum all stand the same way: flat
#   shapes without an outline, in a clear 1 px gap (before: the raster's
#   amber frame, the map's dark edge, the type tags' dark seam).
# - Magnet, locks and the list with symbols drawn on whole pixels: tips
#   flush with the arms, no frame inside the outline on scaled screens.
def _v20b_map(g, X0, y0):
    """The folded map as three flat panels, the middle one deeper."""
    px = g.px
    sheet, panels, _w, _edge = _v19_fold_map(g, X0, y0, px, px)
    _v19_halo(g, sheet)
    for i in (0, 2, 1):
        g.pixels(panels[i] & sheet, _w1("#6cbc5c") if i == 1 else _w1("#92cd86"))


@icon("web-wms")
def _(g):
    """WMS (and WMTS): the globe and the overview map's green folded map."""
    _x0, y0, s = _v19_service(g)
    w = 4 if g.px < 20 else (s + 2) // 3
    w -= w % 2
    _v20b_map(g, g.px - (3 * w + 1), y0)


@icon("web-wcs")
def _(g):
    """WCS: the globe and the raster icon's coloured cells (2 x 2 under
    20 px, else 3 x 3)."""
    _x0, _y0, s = _v19_service(g)
    px = g.px
    n = 2 if px < 20 else 3
    cell = (s - (n - 1)) // n
    size = n * cell + n - 1
    X0 = px - size
    box = rect_set(X0, X0, px, px)
    cells = {(i, j): rect_set(X0 + i * (cell + 1), X0 + j * (cell + 1),
                              X0 + i * (cell + 1) + cell, X0 + j * (cell + 1) + cell)
             for i in range(n) for j in range(n)}
    _v19_halo(g, box)
    g.pixels((box - set().union(*cells.values())) & set(g.steps), HALO)
    ramp = (_w4_BLUE_E, _w4_TEAL, _w4_GREEN_M, _w4_AMB_L, "#cc3d33")
    for (i, j), pix in cells.items():
        g.pixels(pix, ramp[(i + j) * (2 if n == 2 else 1)])


def _v20b_db_tag(label, colour):
    """A database: the database icon's drum and, in a gap below it, the
    type's tag with its letters."""
    import html as _html  # pylint: disable=import-outside-toplevel

    def draw(g):
        px = g.px
        low = 2 if px >= 24 else 0
        top = g.p(9) + low                      # the tag's first row
        X0, X1 = g.p(3.5), px - g.p(3.5)
        c = g.by({16: 2, 20: 2, 24: 2, 28: 3, 32: 3})
        H = g.by({16: 3, 20: 4, 24: 5, 28: 6, 32: 8})
        _w2_drum(g, X0, X1, 0, top + c + 1, c, H, _w2_DB, _w2_DB_LID)
        tag = rect_set(1, top, px - 1, px - 1)
        # Nothing of the drum below the gap, beside the tag's row either.
        g.pixels({(x, y) for x, y in g.steps if y >= top - 1} - tag, HALO)
        g.shape(tag, si._tag_colour(colour))
        _w2_flat(g)
        inner = (px - 1) - top - 2
        pad = 1 if px < 24 else 2 - (low // 2)
        cap = max(4, inner - 2 * pad)
        g.glyph(_html.unescape(label), WHITE, cap, cx=px / 2, cy=(top + px - 1) / 2, bold=.03 * px, maxw=px - 6)
    return draw


for _v21_name, _v21_label, _v21_col in (("db-postgres", "PG", si.TYPE_COLOURS["blue"]),
                                        ("db-oracle", "ORA", si.TYPE_COLOURS["red"]),
                                        ("db-mssql", "MS", _w3_c("amber", 2)),
                                        ("db-hana", "SAP", si.TYPE_COLOURS["teal"]),
                                        ("db-spatialite", "LITE", si.TYPE_COLOURS["green"])):
    icon(_v21_name)(_v20b_db_tag(_v21_label, _v21_col))

icon("sql")(_v20b_db_tag("SQL", si.TYPE_COLOURS["purple"]))
icon("sql-raised")(_v20b_db_tag("SQL", si.TYPE_COLOURS["purple"]))
icon("web-ams")(_v20_on_host("web-wms"))
icon("web-afs")(_v20_on_host("web-wfs"))


def _w2_small_drum(g):  # noqa: F811 (read by database-export and -import: the database icon's colours)
    px = g.px
    c = g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3})
    _w2_drum(g, g.p(1.5), g.p(14.5), 1, px - 1, c, 2 * c + 2, _w2_DB, _w2_DB_LID)


def _w2_tag_page(g, F=None):  # noqa: F811 (read by the file type icons: a clear row above the tag)
    """A white page with its fold, ending a clear pixel above a type tag."""
    px = g.px
    X0, X1 = g.p(3.5), px - g.p(3.5)
    F = F or g.by({16: 3, 20: 4, 24: 4, 28: 5, 32: 6})
    g.shape(_corner_cut(X0, 0, X1, g.p(9) - 1, F, "tr"), WHITE)
    flap = {(x, y) for x in range(X1 - F, X1) for y in range(F) if x - (X1 - F) <= y}
    g.shape(flap, _w2_FOLD)
    return X0, X1


@icon("file-zip")
def _(g):
    """A page with a zipper down its middle above a ZIP tag."""
    _w2_tag_page(g)
    cx = g.px // 2
    for i, y in enumerate(range(1, g.p(9) - 2)):
        g.pixels({(cx - 1 + i % 2, y)}, SLATE)
    _w2_tag(g, "ZIP", "#b07a2a")


@icon("html")
def _(g):
    """A page above an orange HTML tag."""
    px = g.px
    _w2_tag_page(g)
    top = g.p(9)
    g.shape(rect_set(1, top, px - 1, px - 1), _w1(_W1_TAGS["orange"][0]))
    _w2_flat(g)
    pad = 1 if px < 24 else 2
    cap = px - 3 - top - 2 * pad if px >= 20 else 4
    g.glyph("HTML" if px >= 20 else "HTM", WHITE, cap, cx=px / 2, cy=(top + px - 1) / 2, bold=.03 * px, maxw=px - 4)


@icon("plus")
def _(g):
    """A flat green plus."""
    px = g.px
    m, w = g.p(1.5), g.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 8})
    a = (px - w) // 2
    g.pixels(rect_set(m, a, px - m, a + w) | rect_set(a, m, a + w, px - m), _W6_G5)


@icon("list-tree")
def _(g):
    """A tree of rules: a blue square, a green and a gold one branching off
    it a clear pixel or two apart, a line of text beside each."""
    px = g.px
    m = g.p(1)
    s = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    big = s + (2 if px >= 20 else 1)
    x = m + big + 1 + (px >= 24)
    y2 = px - m - s
    y1 = y2 - s - g.by({16: 1, 20: 2, 24: 2, 28: 2, 32: 3})
    stem = m + big // 2
    g.pixels(rect_set(stem, m + big, stem + 1, y2 + s // 2 + 1), LINE)
    for y in (y1, y2):
        g.pixels(rect_set(stem, y + s // 2, x, y + s // 2 + 1), LINE)
        g.pixels(rect_set(x + s + 2, y + s // 2, px - m, y + s // 2 + 1), LINE)
    g.pixels(rect_set(m + big + 2, m + big // 2, px - m, m + big // 2 + 1), LINE)
    g.pixels(rect_set(m, m, m + big, m + big), _W6_B6)
    g.pixels(rect_set(x, y1, x + s, y1 + s), _W6_G6)
    g.pixels(rect_set(x, y2, x + s, y2 + s), _W6_A6)


@icon("layout-grid")
def _(g):
    """Four equal blue squares."""
    px = g.px
    m, gap = g.p(2), g.by({16: 2, 20: 2, 24: 2, 28: 2, 32: 4})
    s = (px - 2 * m - gap) // 2
    for x in (m, px - m - s):
        for y in (m, px - m - s):
            g.pixels(rect_set(x, y, x + s, y + s), _W6_B7)


@icon("raster-grid")
def _(g):
    """A raster: 3 x 3 coloured cells, the web coverage service's."""
    px = g.px
    c = g.by({16: 4, 20: 5, 24: 6, 28: 8, 32: 9})
    x0 = (px - 3 * c - 2) // 2
    ramp = (_w4_BLUE_E, _w4_TEAL, _w4_GREEN_M, _w4_AMB_L, "#cc3d33")
    for i in range(3):
        for j in range(3):
            a, b = x0 + i * (c + 1), x0 + j * (c + 1)
            g.pixels(rect_set(a, b, a + c, b + c), ramp[i + j])


def _v20b_arc(g, cx, cy, r, start=math.pi, length=math.pi):
    """An arc of the drawing for studio_pro.smooth_circles (default: the
    upper half)."""
    _pxkit_sp.AA.circles.setdefault(g.px, []).append((cx, cy, r, (start, length)))


STEEL, STEEL_DARK = "#8799b1", "#c1cddd"
# With the shades the drawing passes make of them (and of the server's).
_v20_exact(STEEL, STEEL_DARK, "#8b9cb1", "#627082", "#9ea8b6")
DARK_SWAP[STEEL] = STEEL_DARK


@icon("magnet")
def _(g):
    """Snapping: a red horseshoe magnet, its steel tips exactly as wide as
    the arms and level with each other."""
    px = g.px
    c = px / 2
    arm = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    half = c - g.p(2.5)                         # half the width
    top, bottom = g.p(2), px - g.p(2)
    cy = bottom - half
    x0, x1 = int(c - half), int(c + half)
    ri = half - arm
    tip = g.by({16: 3, 20: 4, 24: 5, 28: 6, 32: 7})
    body = set()
    for x in range(x0, x1):
        for y in range(top + tip, bottom):
            u, v = abs(x + .5 - c), y + .5 - cy
            if (ri < u < half) if v <= 0 else (ri * ri < u * u + v * v <= half * half):
                body.add((x, y))
    g.pixels(body, _W6_R6)
    g.pixels(rect_set(x0, top, x0 + arm, top + tip) | rect_set(x1 - arm, top, x1, top + tip), STEEL)
    _v20b_arc(g, c, cy, half, 0.0)
    _v20b_arc(g, c, cy, ri, 0.0)


def _v20b_lock(opened):
    def draw(g):
        px = g.px
        c = px / 2
        hw = g.by({16: 6, 20: 7, 24: 9, 28: 10, 32: 12})      # the body's half width
        t = g.by({16: 2, 20: 2, 24: 2, 28: 3, 32: 3})         # the shackle's thickness
        r = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})         # and outer radius
        y0, yb = g.p(11), px - g.p(1.5)
        top = g.p(1.5)
        cy = top + r
        shackle = set()
        for x in range(int(c - r), int(c + r)):
            for y in range(top, y0):
                u, v = abs(x + .5 - c), y + .5 - cy
                if (r - t < u < r) if v >= 0 else ((r - t) ** 2 < u * u + v * v <= r * r):
                    if not (opened and x + .5 > c and y >= cy + 1):
                        shackle.add((x, y))
        g.pixels(shackle, STEEL)
        if px != 20:                     # its small odd radius is cleaner as drawn
            _v20b_arc(g, c, cy, r)
            _v20b_arc(g, c, cy, r - t)
        g.pixels(rect_set(int(c - hw), y0, int(c + hw), yb), _W6_A6)
        # The keyhole: two columns, a wider head from 24 px.
        k = g.by({16: 4, 20: 4, 24: 6, 28: 6, 32: 8})
        ky = y0 + (yb - y0 - k) // 2
        hole = rect_set(int(c) - 1, ky, int(c) + 1, ky + k)
        if px >= 24:
            hole |= rect_set(int(c) - 2, ky, int(c) + 2, ky + k // 2)
        g.pixels(hole, LOCK_HOLE)
    return draw


LOCK_HOLE = "#6b4e14"
_v20_exact(LOCK_HOLE)
icon("lock")(_v20b_lock(False))
icon("lock-open")(_v20b_lock(True))


@icon("list-details")
def _(g):
    """A legend: a blue and a green symbol, two lines of text beside each."""
    px = g.px
    s = g.by({16: 6, 20: 8, 24: 9, 28: 11, 32: 13})
    m = g.p(1)
    a = g.by({16: 1, 20: 2, 24: 2, 28: 3, 32: 3})
    b = g.by({16: 4, 20: 5, 24: 6, 28: 7, 32: 8})
    x = m + s + g.by({16: 2, 20: 3, 24: 3, 28: 4, 32: 4})
    long, short = px - m, x + (px - m - x) * 2 // 3
    for y0, colour in ((m, _W6_B6), (px - m - s, _W6_G6)):
        g.pixels(rect_set(m, y0, m + s, y0 + s), colour)
        g.pixels(rect_set(x, y0 + a, long, y0 + a + 1) | rect_set(x, y0 + b, short, y0 + b + 1), LETTER_INK)


@icon("frame")
def _(g):
    """An extent: the map area inside its four crop marks."""
    px = g.px
    m = g.p(1)
    a = g.by({16: 4, 20: 4, 24: 5, 28: 6, 32: 7})       # the marks' lines, from the edge
    n = a - m - 1                                       # how long each tick is
    lo, hi = a - 1, px - a
    b = a + (1 if px < 20 else 2)                       # the area, off the marks
    g.pixels(rect_set(b, b, px - b, px - b), PALE_BLUE)
    ticks = set()
    for line in (lo, hi):
        for start in (m, px - m - n):
            ticks |= rect_set(start, line, start + n, line + 1) | rect_set(line, start, line + 1, start + n)
    ticks |= {(x, y) for x in (lo, hi) for y in (lo, hi)}       # their corners closed
    g.pixels(ticks, LETTER_INK)


@icon("interpolate")
def _(g):
    """A surface worked out from points: the raster's cells, three of them
    with the measured point."""
    px = g.px
    c = g.by({16: 4, 20: 5, 24: 6, 28: 8, 32: 9})
    x0 = (px - 3 * c - 2) // 2
    ramp = (_w4_BLUE_E, _w4_TEAL, _w4_GREEN_M, _w4_AMB_L, "#cc3d33")
    d = c - 2 * max(1, round(c / 3.5))
    known = {(0, 0), (0, 2), (2, 2)}
    for i in range(3):
        for j in range(3):
            a, b = x0 + i * (c + 1), x0 + j * (c + 1)
            g.pixels(rect_set(a, b, a + c, b + c), ramp[i + j])
            if (i, j) in known:
                e = (c - d) // 2
                g.pixels(rect_set(a + e, b + e, a + e + d, b + e + d), WHITE)


@icon("hillshade")
def _(g):
    """A mountain lit from the left: a light and a dark side, the sun."""
    px = g.px
    H = px - 3
    C = px - 2 - H // 2
    peak = _w1_peak(C, px - 1 - H, H)
    g.pixels({(x, y) for x, y in peak if x < C}, _w1("#f0d69a"))
    g.pixels({(x, y) for x, y in peak if x >= C}, _w1("#758292"))
    d = g.by({16: 4, 20: 6, 24: 6, 28: 8, 32: 8})
    g.pixels(disc_set(d / 2, d / 2, d), _w1("#e0ae38"))


_photo = ICONS["photo"]


@icon("photo-down")
def _(g):
    """Save the map as an image: the picture, a blue arrow down on it."""
    px = g.px
    _photo(g)
    w = g.by({16: 7, 20: 7, 24: 9, 28: 11, 32: 11})
    stem = g.by({16: 3, 20: 3, 24: 3, 28: 5, 32: 5})
    head = w // 2 + 1
    tall = head + g.by({16: 2, 20: 3, 24: 4, 28: 4, 32: 5})
    x0, y0 = px - w, px - tall
    arrow = rect_set(x0 + (w - stem) // 2, y0, x0 + (w + stem) // 2, y0 + tall - head)
    for row in range(head):
        arrow |= rect_set(x0 + row, px - head + row, x0 + w - row, px - head + row + 1)
    g.pixels((dilate(arrow) - arrow) & set(g.steps), HALO)
    g.pixels(arrow, _w4_BLUE_E)
# ==== v2.0 round 2 end ====
