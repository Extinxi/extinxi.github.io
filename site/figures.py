"""The two drawn figures on the project cards: exploded view and before/after slider."""
import html


def esc(s):
    return html.escape(str(s), quote=True)


# --- Exploded view -----------------------------------------------------------
# Each plate is a flat square seen from above at an angle. Its symbol is drawn on
# a square from -85 to 85 and tilted with the same matrix.
ISO = "matrix(.866 .3 -.866 .3 0 0)"
HALF_W, HALF_H, THICK = 147, 51, 8


def _dot(x, y, r=5):
    return '<circle class="ink" cx="%s" cy="%s" r="%s"/>' % (x, y, r)


def _line(*pts):
    return '<polyline class="stroke" points="%s"/>' % " ".join("%s,%s" % p for p in pts)


def _glyph(name):
    if name == "galaxy":
        left = [(-52, -48), (-40, -24), (-28, 0), (-15, 25), (0, 50)]
        right = [(52, -48), (40, -24), (28, 0), (15, 25)]
        dust = [(-62, -30), (-26, -34), (-8, 6), (12, -4), (30, -36), (62, -28), (-36, 28), (36, 28)]
        return "".join(_dot(x, y, 6) for x, y in left + right) + "".join(_dot(x, y, 2) for x, y in dust)
    if name == "rules":
        out = ""
        for y in (-40, 0, 40):
            out += '<rect class="stroke" x="-58" y="%d" width="22" height="22" rx="4"/>' % (y - 11)
            out += _line((-20, y), (58, y))
            if y != 40:
                out += _line((-53, y), (-48, y + 5), (-41, y - 5))
        return out
    if name == "agents":
        return "".join(_dot(x, y, 9) for y in (-40, 0, 40) for x in (-54, -18, 18, 54))
    if name == "routing":
        out = "".join(_line((-44, 0), (44, y)) for y in (-44, 0, 44))
        return out + _dot(-46, 0, 17) + "".join(_dot(48, y, 9) for y in (-44, 0, 44))
    if name == "tools":
        return _line((-50, -34), (-16, 0), (-50, 34)) + _line((2, 36), (54, 36))
    if name == "vaults":
        hubs = [(0, -42), (-44, 34), (44, 34)]
        out = _line(*hubs, hubs[0])
        for x, y in hubs:
            out += '<circle class="hub" cx="%d" cy="%d" r="19"/>' % (x, y) + _dot(x, y, 5)
        return out
    return ""


def exploded(spec):
    """spec: {title, parts: [{label, symbol, tile}]}, listed from top to bottom."""
    parts = [p for p in spec.get("parts") or [] if p.get("label")]
    if not parts:
        return ""
    mid = (len(parts) - 1) / 2
    w, h, t = HALF_W, HALF_H, THICK
    plates, labels = [], []
    for i, p in enumerate(parts):
        k = "%g" % (i - mid)
        plates.append(
            '<g class="plate" style="--k:%s">'
            '<path class="side" d="M-%d 0L0 %dL%d 0V%dL0 %dL-%d %dZ"/>'
            '<path class="top-face" d="M0 -%dL%d 0L0 %dL-%d 0Z"/>'
            '<g transform="%s%s">%s</g></g>' % (k, w, h, w, t, h + t, w, t, h, w, h, w, ISO,
                " translate(14 14)" if i else "", _glyph(p.get("symbol"))))
        num = '<span class="idx" aria-hidden="true">%02d</span>' % int(p["tile"]) if p.get("tile") else ""
        labels.append('<li style="--k:%s">%s<span>%s</span></li>' % (k, num, esc(p["label"])))
    svg = '<svg viewBox="-160 -235 320 470" aria-hidden="true">%s</svg>' % "".join(reversed(plates))
    return ('<figure class="exploded"><div class="ex-stage">%s<ol>%s</ol></div><figcaption>%s</figcaption></figure>'
            % (svg, "".join(labels), esc(spec.get("caption") or "")))


# --- Before/after slider -----------------------------------------------------
def _page(side, spec):
    page = spec["page"]
    rows = "".join("<tr%s><td>%s</td><td>%s</td></tr>" % (
        ' class="asked"' if r.get("asked") else "", esc(r["day"]), esc(r["hours"])) for r in page["hours"])
    extra = ""
    if side == "before":
        extra = '<div class="mock-extra"><b>%s</b><span>%s</span><i>%s</i></div>' % tuple(esc(x) for x in page["extra"])
    return ('<div class="mock mock-%s" aria-hidden="true"><span class="mock-tag">%s</span>'
            '<div class="mock-body"><div><p class="mock-title">%s</p><table>%s</table></div>%s</div></div>'
            % (side, esc(spec[side]), esc(page["title"]), rows, extra))


def compare(spec):
    return ('<figure class="compare"><p class="ask"><span class="label">Request</span><span>%s</span></p>'
            '<div class="cmp-stage">%s%s<span class="cmp-line" aria-hidden="true"><i></i></span>'
            '<input type="range" min="0" max="100" value="50" aria-label="%s"></div>'
            '<figcaption>%s</figcaption></figure>' % (
                esc(spec["request"]), _page("before", spec), _page("after", spec),
                esc("Compare: %s, %s" % (spec["before"], spec["after"])), esc(spec["caption"])))
