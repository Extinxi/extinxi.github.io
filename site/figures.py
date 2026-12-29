"""The drawings on the website, made from site.yaml: the exploded view on a project card and the bubbles in the header.

Smooth shapes with round corners. No dots and no screenshots (Extinxi, 2026-12-26)."""
import html


def esc(s):
    return html.escape(str(s), quote=True)


# --- Exploded view -----------------------------------------------------------
# Each plate is a square with round corners seen from above at an angle. Its symbol is
# drawn on a square from -85 to 85 and tilted with the same matrix.
ISO = "matrix(.866 .3 -.866 .3 0 0)"
SIZE, ROUND, THICK = 84, 30, 10


def _dot(x, y, r=5, cls="ink"):
    return '<circle class="%s" cx="%s" cy="%s" r="%s"/>' % (cls, x, y, r)


def _line(*pts):
    return '<polyline class="stroke" points="%s"/>' % " ".join("%s,%s" % p for p in pts)


def _path(d, cls="stroke"):
    return '<path class="%s" d="%s"/>' % (cls, d)


def _box(x, y, w, h, r=9, cls="stroke"):
    return '<rect class="%s" x="%s" y="%s" width="%s" height="%s" rx="%s"/>' % (cls, x, y, w, h, r)


def _glyph(name):
    if name == "galaxy":  # notes as stars, tied together in a V
        pts = [(-52, -42), (-27, 2), (0, 46), (27, 2), (52, -42)]
        return _line(*pts) + "".join(_dot(x, y, r) for (x, y), r in zip(pts, (13, 10, 15, 10, 13)))
    if name == "rules":
        out = ""
        for y in (-40, 0, 40):
            out += _box(-58, y - 12, 24, 24, 8) + _line((-18, y), (58, y))
            if y != 40:
                out += _line((-52, y), (-47, y + 5), (-40, y - 5))
        return out
    if name == "agents":
        return "".join(_box(x, y, 34, 34, 13, "ink" if (x, y) == (-17, -40) else "ink-soft") for y in (-40, 8) for x in (-65, -17, 31))
    if name == "routing":
        return "".join(_path("M-40 0C0 0 0 %d 44 %d" % (y, y)) for y in (-44, 0, 44)) + _dot(-46, 0, 19) + "".join(_dot(48, y, 11, "ink-soft") for y in (-44, 0, 44))
    if name == "tools":
        return _line((-50, -34), (-16, 0), (-50, 34)) + _line((2, 36), (54, 36))
    if name == "vaults":
        hubs = [(0, -42), (-44, 34), (44, 34)]
        return _line(*hubs, hubs[0]) + "".join('<circle class="hub" cx="%d" cy="%d" r="21"/>' % p + _dot(*p, 8) for p in hubs)
    if name == "eye":  # Corvigilium's own logo
        return '<g transform="translate(-57 -58) scale(.225)">%s</g>' % EYE
    if name == "steps":  # three ways to answer, one after the other
        return _path("M-34 0H-14M22 0H40") + _dot(-50, 0, 15) + _dot(4, 0, 17, "ink-soft") + '<circle class="hub" cx="58" cy="0" r="16"/>'
    if name == "shield":
        return _path("M0 -56L46 -38V0C46 30 26 48 0 58C-26 48 -46 30 -46 0V-38Z") + _line((-20, 2), (-5, 17), (22, -14))
    if name == "voice":
        return "".join(_box(x - 7, -h, 14, h * 2, 7, "ink" if h > 30 else "ink-soft") for x, h in ((-54, 14), (-27, 34), (0, 54), (27, 34), (54, 14)))
    if name == "calendar":
        return _box(-52, -44, 104, 96, 20) + _path("M-52 -14H52M-24 -58V-34M24 -58V-34") + _box(10, 10, 24, 24, 8, "ink")
    if name == "planet":
        return _dot(0, 0, 32) + _path("M-26 -14C-66 6 -74 30 -56 34C-30 40 44 4 62 -18C72 -32 56 -36 28 -28")
    if name == "search":
        return _box(-62, -20, 124, 40, 20) + _dot(-40, 0, 7) + _path("M-22 0H26")
    if name == "menu":
        return _box(-52, -54, 104, 32, 13, "ink") + _box(-52, -14, 104, 28, 13, "ink-soft") + _box(-52, 22, 104, 28, 13, "ink-soft")
    if name == "pane":  # a glass menu with places for items
        return _box(-56, -56, 112, 112, 26) + _path("M-56 8H56") + "".join(_box(x, 24, 18, 18, 6, "ink-soft") for x in (-38, -9, 20)) + _box(-38, -38, 32, 32, 10, "ink") + _path("M10 -22H36")
    if name == "heart":
        return _path("M0 50C-34 24 -56 4 -56 -20C-56 -40 -42 -50 -28 -50C-14 -50 -4 -42 0 -32C4 -42 14 -50 28 -50C42 -50 56 -40 56 -20C56 4 34 24 0 50Z", "ink")
    if name == "tested":
        return '<circle class="stroke" cx="0" cy="0" r="50"/>' + _line((-24, 2), (-6, 20), (26, -18))
    if name == "install":
        return _path("M0 -52V18M-26 -8L0 18L26 -8M-50 28V38C-50 48 -44 52 -36 52H36C44 52 50 48 50 38V28")
    return ""


def exploded(spec):
    """spec: {caption, parts: [{label, symbol, tile}]}, listed from top to bottom."""
    parts = [p for p in spec.get("parts") or [] if p.get("label")]
    if not parts:
        return ""
    n, mid = len(parts), (len(parts) - 1) / 2
    square = '<rect x="-%d" y="-%d" width="%d" height="%d" rx="%d" transform="%s"' % (SIZE, SIZE, SIZE * 2, SIZE * 2, ROUND, ISO)
    plates, labels = [], []
    for i, p in enumerate(parts):
        k = "%g" % (i - mid)
        side = "".join('<g transform="translate(0 %d)">%s class="side%s"/></g>' % (y, square, " low" if y == THICK else "") for y in range(THICK, 0, -2))
        # what lies on a lower plate is moved a little to the front, where the plate above doesn't cover it
        plates.append('<g class="plate" style="--k:%s">%s%s class="top-face"/><g transform="%s%s">%s</g></g>' % (
            k, side, square, ISO, " translate(17 17) scale(.8)" if i else "", _glyph(p.get("symbol"))))
        num = '<span class="idx" aria-hidden="true">%02d</span>' % int(p["tile"]) if p.get("tile") else ""
        labels.append('<li style="--k:%s">%s<span>%s</span></li>' % (k, num, esc(p["label"])))
    # the stage is as tall as the number of plates needs, and the drawing always has the same size
    tall = 96 + n * 69.6
    svg = '<svg viewBox="-160 %.1f 320 %.1f" aria-hidden="true">%s</svg>' % (-tall / 2 * .918, tall * .918, "".join(reversed(plates)))
    return ('<figure class="exploded" style="--n:%d;--step:%.3f%%;--rest:%.3f%%"><div class="ex-stage">%s<ol>%s</ol></div><figcaption>%s</figcaption></figure>'
            % (n, 55.9 / (tall * .918) * 100, 12.2 / (tall * .918) * 100, svg, "".join(labels), esc(spec.get("caption") or "")))


# --- Bubbles in the header ---------------------------------------------------
EYE = ('<path class="ink" d="M232 56 C 372 56 472 142 492 296 C 450 230 394 196 329.1 185.5 A120 120 0 1 0 329.1 326.5 L393.8 373.6 A200 200 0 1 1 232 56 Z"/>'
       '<circle class="ink" cx="232" cy="256" r="50"/>')
SIGNS = {
    "vaults": '<g fill="none" stroke="#8d8d95" stroke-width="5" stroke-linecap="round"><path d="M-38 -34L-19 4L0 40L19 4L38 -34"/></g><g fill="url(#ball)"><circle cx="-38" cy="-34" r="14"/><circle cx="38" cy="-34" r="14"/><circle cx="-19" cy="4" r="10"/><circle cx="19" cy="4" r="10"/><circle cx="0" cy="40" r="16"/></g>',
    "eye": '<g transform="translate(-57 -57) scale(.225)" fill="url(#ball2)">%s</g>' % EYE.replace('class="ink" ', ""),
    "planet": '<g transform="rotate(-22)"><path d="M-62 0A62 17 0 0 1 62 0" fill="none" stroke="#77777f" stroke-width="7"/><circle r="36" fill="url(#ball)"/><path d="M-62 0A62 17 0 0 0 62 0" fill="none" stroke="#d9d9de" stroke-width="7" stroke-linecap="round"/></g>',
    "pane": '<rect x="-42" y="-42" width="84" height="84" rx="22" fill="url(#ball2)" fill-opacity=".22" stroke="#d9d9de" stroke-width="5"/><path d="M-42 14H42" stroke="#8d8d95" stroke-width="4"/><path d="M-24 -4L4 -28" stroke="#fff" stroke-width="6" stroke-linecap="round"/><path d="M-4 0L20 -20" stroke="#c9c9cf" stroke-width="5" stroke-linecap="round"/>',
}
DEFS = ('<svg class="defs" width="0" height="0" aria-hidden="true"><defs>'
        '<radialGradient id="ball" cx=".32" cy=".26" r=".85"><stop offset="0" stop-color="#fff"/><stop offset=".5" stop-color="#c9c9cf"/><stop offset="1" stop-color="#5a5a62"/></radialGradient>'
        '<linearGradient id="ball2" x1="0" y1="0" x2=".7" y2="1"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#9a9aa2"/></linearGradient>'
        '<linearGradient id="plate" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3a3a40"/><stop offset="1" stop-color="#212125"/></linearGradient>'
        '</defs></svg>')


def bubbles(items):
    """items: [(link, name, sign)]"""
    return '<nav class="bubbles" aria-label="Projects">%s</nav>' % "".join(
        '<a class="bubble" href="#%s"><svg viewBox="-64 -60 128 120" aria-hidden="true">%s</svg><span>%s</span></a>' % (esc(link), SIGNS.get(sign, ""), esc(name))
        for link, name, sign in items)
