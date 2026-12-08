"""Colourful Pro icons redrawn in device pixels (v1.9, 8.12.2026), every mark
decided pixel by pixel at each size (helpers: studio_pxkit). Bodies get a 1 px edge in their own darker shade; lines, arrows,
rings and dots are flat colour (data-line), every line 1 px."""
import math

try:
    from . import studio_icons as si
    from .studio_pxkit import G, peel, edge_of, rect_set, disc_set, ring_set, poly_set, capsule_set, dilate, head_set
except ImportError:  # imported on its own (tools/)
    import studio_icons as si  # pylint: disable=import-error
    from studio_pxkit import (G, peel, edge_of, rect_set, disc_set, ring_set, poly_set, capsule_set,  # pylint: disable=import-error
                              dilate, head_set)

INK, SLATE, MID, LINE = "#2b3036", "#5d6874", "#8b96a3", "#6b7682"
LETTER_INK = "#2b3037"
BLUE, BLUE_L, PALE_BLUE, BOX = "#4f86c6", "#2f6fb5", "#a3c4eb", "#b9d3f0"
GREEN, ORANGE, RED, AMBER, YELLOW = "#5fae5a", "#ec7a2e", "#d9534a", "#e3922f", "#f2cf63"
SAGE, PALE_GREEN, WHITE, GREY = "#a7c19a", "#d6e3cd", "#ffffff", "#9aa5b1"
SEL = "#f2cf63"
ICONS = {}
HALO = "#fefefe"   # white; dark themes swap it for HALO_DARK in svg()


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
    g.units(si._abc(12, 15, 8.5, INK))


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
    g.units(TAG)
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
    g.units(TAG)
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
    g.units(TAG)
    _ring_badge(g, 17, 17)


@icon("label-props")
def _(g):
    g.units(TAG)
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
HALO_DARK = "#202327"   # the halo on dark themes: white glared (user)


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
    d = g.px - 2 - n
    d -= d % 2
    top = (g.px - d + n) // 2
    X = g.px // 2
    return X, top + d // 2, d, g.ring_arrow_px(X, top + d // 2, d, cw, w, n)


@icon("history")
def _(g):
    X, Y, d, pix = _ring_centred(g, False)
    g.pixels(pix, BLUE)
    a = d // 2 - g.RING_W - g.by({16: 2, 20: 2, 24: 2, 28: 3, 32: 3})
    g.pixels(rect_set(X - 1, Y - 1 - a, X, Y) | rect_set(X - 1, Y - 1, X - 1 + a - 1, Y), LETTER_INK)


@icon("refresh")
def _(g):
    n, w = g.ring_n(), g.RING_W
    d = g.px - 2 * n
    X = Y = g.px // 2
    ring = peel(disc_set(X, Y, d), w)
    L = (w + 2 * n + 1) // 2
    hd, _ = head_set(X + d / 2 - w / 2, Y, w + 2 * n, "d")
    arc = {(x, y) for x, y in ring if y < Y and not (x < X and y >= Y - L - 2)}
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
    g.units(TAG)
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
    g.units(halo_txt + si._abc(12, 15.2, 10.5, TAG_INK))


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
        s = s.replace(LETTER_INK, si.THEME_INK["dark"]).replace(HALO, HALO_DARK)
    return s
