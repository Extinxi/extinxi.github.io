#!/usr/bin/env python3
"""Build the static CV site from cv.yaml and site.yaml (stdlib + PyYAML)."""
import glob
import html
import re
import shutil
import sys
from datetime import date
from pathlib import Path

try:
    import yaml

    def load_yaml(p):
        return yaml.safe_load(p.read_text(encoding="utf-8"))
except ImportError:  # fallback for environments that only have ruamel.yaml
    from ruamel.yaml import YAML

    def load_yaml(p):
        return YAML(typ="safe").load(p.read_text(encoding="utf-8"))

import figures  # site/figures.py

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DIST = HERE / "dist"
REPO_URL = "https://github.com/Extinxi/extinxi.github.io"
ICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
        "%3Crect width='32' height='32' rx='7' fill='%23111112'/%3E"
        "%3Cpath d='M10 8h12M10 16h9M10 24h12M10 8v16' stroke='%23fff' stroke-width='3.5'/%3E%3C/svg%3E")
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def esc(s):
    return html.escape(str(s), quote=True)


def has_todo(v):
    return isinstance(v, str) and "TODO" in v


def ok(v):
    """True if a value is present and not a TODO placeholder."""
    return v is not None and str(v).strip() != "" and not has_todo(v)


def safe_url(u):
    u = u.strip()
    return u if re.match(r"^(https?://|mailto:|/|#)", u) else "#"


def md(text):
    """Tiny markdown: **bold**, *italic*, [text](url). Everything else escaped."""
    s = esc(text)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)",
               lambda m: '<a href="%s">%s</a>' % (safe_url(html.unescape(m.group(2))), m.group(1)), s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
    return s


def plain(text):
    return re.sub(r"[*_]|\[([^\]]+)\]\([^)]*\)", lambda m: m.group(1) or "", str(text))


def fmt_date(d):
    if d is None:
        return ""
    s = str(d).strip()
    if s.lower() == "present":
        return "present"
    m = re.match(r"^(\d{4})-(\d{2})", s)
    if m and 1 <= int(m.group(2)) <= 12:
        return "%s %s" % (MONTHS[int(m.group(2)) - 1], m.group(1))
    return s


def date_range(item):
    a, b = fmt_date(item.get("start_date")), fmt_date(item.get("end_date"))
    if a and b:
        return "%s to %s" % (a, b)
    return a or b or fmt_date(item.get("date"))


def section(sid, title, body):
    return '<section id="%s" aria-labelledby="h-%s">\n<h2 id="h-%s">%s</h2>\n%s\n</section>' % (
        sid, sid, sid, esc(title), body)


def ul(items, cls=""):
    items = [i for i in items if ok(i)]
    if not items:
        return ""
    c = ' class="%s"' % cls if cls else ""
    return "<ul%s>%s</ul>" % (c, "".join("<li>%s</li>" % md(i) for i in items))


def paragraphs(entries):
    return "\n".join("<p>%s</p>" % md(e) for e in entries if isinstance(e, str) and ok(e))


def find(sections, *names):
    for k, v in (sections or {}).items():
        if k.strip().lower() in names:
            return v or []
    return []


def pill(status):
    cls = re.sub(r"[^a-z]+", "-", str(status).lower()).strip("-")
    return '<span class="pill pill-%s">%s</span>' % (esc(cls), esc(status))


TAG_RE = re.compile(r"\s*\*\(([^)]+)\)\*")


def tagged(text):
    """Split a trailing *(tag)* marker off a string. Returns (clean_text, tag or None)."""
    t = str(text)
    m = TAG_RE.search(t)
    if not m:
        return t, None
    clean = TAG_RE.sub("", t).strip()
    return clean, m.group(1).strip()


def tag_html(tag):
    return '<span class="tag">%s</span>' % esc(tag) if tag else ""


def mdt(text):
    """Markdown with a trailing *(tag)* rendered as a small pill after the text."""
    t = str(text)
    m = TAG_RE.search(t)
    if not m:
        return md(t)
    tag = m.group(1).strip()
    before = t[:m.start()]
    after = t[m.end():]
    trail = after.strip()
    if trail in (".", ""):
        trail = ""
    return md(before.rstrip()) + " " + tag_html(tag) + (md(trail) if trail else "")


def split_chips(segment):
    """'a, b, c and d' -> [a, b, c, d]; 'and' is split only in the last comma part."""
    parts = [p.strip() for p in segment.split(",") if p.strip()]
    if len(parts) > 1:
        last = parts[-1]
        bits = [b.strip() for b in re.split(r"\s+and\s+", last) if b.strip()]
        parts = parts[:-1] + bits
    return parts


def skill_groups(details):
    groups = []
    for seg in str(details).split(";"):
        clean, tag = tagged(seg)
        chips = split_chips(clean)
        if len(chips) == 1 and " and " in chips[0] and tag:
            chips = chips[0].split(" and ")
        if chips:
            groups.append((chips, tag))
    return groups


def chip_list(groups):
    out = []
    for chips, tag in groups:
        cls = "chip wip" if tag else "chip"
        out.append("".join('<li class="%s">%s</li>' % (cls, md(c)) for c in chips))
        if tag:
            out.append('<li class="chip-tag">%s</li>' % tag_html(tag))
    return '<ul class="chips">%s</ul>' % "".join(out)


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")


def all_for_project(items, name):
    """The entries in a site.yaml list whose "project" matches the start of the project's name."""
    return [m for m in items or []
            if isinstance(m, dict) and ok(m.get("project")) and name.lower().startswith(str(m["project"]).strip().lower())]


def for_project(items, name):
    return next(iter(all_for_project(items, name)), None)


def badge_wall(badges, learning):
    """Completed courses as badges that link to their verification page, then the courses still in progress."""
    out = []
    for b in badges:
        body = ('<div class="pic" data-dots="badge"><img src="assets/%s" width="1056" height="720" alt="Completion badge: %s"></div>'
                '<h3>%s</h3>%s<p class="badge-foot">%s<span class="verify">%s</span></p>' % (
                    esc(b["file"]), esc(b["title"]), md(b["title"]),
                    '<p class="about">%s</p>' % md(b["details"]) if ok(b.get("details")) else "",
                    when_html(b["issued"]) if ok(b.get("issued")) else "",
                    "Verify" if ok(b.get("verify")) else ""))
        if ok(b.get("verify")):
            body = '<a href="%s">%s</a>' % (esc(safe_url(b["verify"])), body)
        out.append('<li class="badge">%s</li>' % body)
    page = '<ul class="badges">%s</ul>' % "".join(out)
    nxt = [c for c in learning or [] if isinstance(c, dict) and ok(c.get("title"))]
    if nxt:
        page += '<ul class="courses">%s</ul>' % "".join(
            '<li class="course">%s<h3>%s</h3>%s</li>' % (tag_html("in progress"), md(c["title"]),
                '<p>%s</p>' % md(c["details"]) if ok(c.get("details")) else "") for c in nxt)
    return page


def when_html(dr):
    return '<span class="when">%s</span>' % esc(dr) if dr else ""


def main():
    cv = load_yaml(ROOT / "cv.yaml")["cv"]
    site = load_yaml(ROOT / "site.yaml") or {}
    secs = cv.get("sections") or {}

    theme = str(site.get("theme") or "mono").strip().lower()
    if theme not in ("mono", "riolu"):
        theme = "mono"

    name = cv["name"] if ok(cv.get("name")) else "Curriculum vitae"
    headline = cv.get("headline") if ok(cv.get("headline")) else ""
    email = cv.get("email") if ok(cv.get("email")) else ""

    pdfs = sorted(glob.glob(str(ROOT / "rendercv_output" / "*_CV.pdf")))
    DIST.mkdir(parents=True, exist_ok=True)
    for f in ("style.css", "alive.js"):
        shutil.copyfile(HERE / f, DIST / f)
    if (HERE / "assets").is_dir():
        shutil.copytree(HERE / "assets", DIST / "assets", dirs_exist_ok=True)
    images = [m for m in site.get("images") or []
              if isinstance(m, dict) and ok(m.get("project")) and ok(m.get("file"))
              and (HERE / "assets" / str(m["file"])).is_file()]
    has_pdf = bool(pdfs)
    if has_pdf:
        shutil.copyfile(pdfs[0], DIST / "cv.pdf")

    links = []
    for sn in cv.get("social_networks") or []:
        if str(sn.get("network", "")).lower() == "github" and ok(sn.get("username")):
            links.append(("GitHub", "https://github.com/%s" % sn["username"], "ghost"))
    if email:
        links.append((email, "mailto:%s" % email, "ghost"))
    link_html = "".join('<a class="%s" href="%s">%s</a>' % (c, esc(u), esc(t)) for t, u, c in links)
    pdf_btn = '<a href="cv.pdf" download>Download CV (PDF)</a>' if has_pdf else ""

    desc_src = plain(headline) if headline else name
    description = "%s: %s" % (name, desc_src) if headline else name
    title = "%s | %s" % (name, plain(headline).split(" · ")[0]) if headline else name

    url = cv.get("website") if ok(cv.get("website")) else ""
    url_meta = ('<link rel="canonical" href="%s">\n<meta property="og:url" content="%s">\n' % (esc(url), esc(url))) if url else ""
    if url and images:
        url_meta += '<meta property="og:image" content="%s/assets/%s">\n<meta name="twitter:card" content="summary_large_image">\n' % (
            esc(url.rstrip("/")), esc(images[0]["file"]))

    # Dotted figure in the header, with one link per project
    hero = [h for h in site.get("hero") or [] if isinstance(h, dict) and ok(h.get("project")) and ok(h.get("shape"))]
    hero_html = ""
    if hero:
        hero_html = (
            '<div class="figure"><div class="figure-space" aria-hidden="true"></div><nav class="picker" aria-label="Projects">%s'
            '<button type="button" class="motion" aria-label="Pause motion"><i aria-hidden="true"></i></button></nav></div>'
            % "".join('<a href="#%s" data-shape="%s">%s</a>' % (slug(h["project"]), esc(h["shape"]), esc(h["project"])) for h in hero))

    head = f"""<!DOCTYPE html>
<html lang="en" data-theme="{esc(theme)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:type" content="profile">
{url_meta}<meta name="color-scheme" content="dark">
<link rel="icon" href="{ICON}">
<link rel="stylesheet" href="style.css">
<script>document.documentElement.classList.add("js")</script>
<script src="alive.js" defer></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<div class="wrap">
<header class="top">
<div class="intro">
<h1>{esc(name)}</h1>
{('<p class="headline">%s</p>' % md(headline)) if headline else ''}
<div class="contact">
<nav class="links" aria-label="Contact">{link_html}{pdf_btn}</nav>
</div>
</div>
{hero_html}
</header>
<main id="main">
"""

    parts = []

    about = paragraphs(find(secs, "profile", "about", "summary"))
    if about:
        parts.append(section("about", "About", '<div class="prose">%s</div>' % about))

    # Projects (first one is featured)
    projs = [p for p in find(secs, "projects") if isinstance(p, dict) and ok(p.get("name"))]
    now_items = [n for n in site.get("now") or [] if isinstance(n, dict) and ok(n.get("title")) and ok(n.get("text"))]
    if projs:
        cards = []
        for i, p in enumerate(projs):
            full = str(p["name"])
            if ", " in full:
                main_n, sub_n = full.split(", ", 1)
            else:
                main_n, sub_n = full, ""
            dr = date_range(p)
            hl = [h for h in (p.get("highlights") or []) if ok(h)]
            tiles = ""
            if hl:
                tiles = '<ul class="tiles">%s</ul>' % "".join(
                    '<li class="tile"><span class="idx" aria-hidden="true">%02d</span><p>%s</p></li>' % (k + 1, mdt(h))
                    for k, h in enumerate(hl))
            shot = ""
            for m in all_for_project(images, main_n):  # a project can have several pictures
                cap = '<figcaption>%s</figcaption>' % esc(m["caption"]) if ok(m.get("caption")) else ""
                shot += '<figure class="shot"><div class="pic" data-dots="scene"><img src="assets/%s" alt="%s"></div>%s</figure>' % (
                    esc(m["file"]), esc(m.get("alt") or ""), cap)
            m = for_project(site.get("exploded"), main_n)
            if m:
                shot += figures.exploded(m)
            cur = ""
            for n in now_items:
                if str(n["title"]).strip().lower() in main_n.lower():
                    cur = '<p class="current"><span class="label">Currently</span><span>%s</span></p>' % md(n["text"])
                    break
            cls = "project featured" if i == 0 else "project"
            cards.append(
                '<article id="%s" class="%s"><header><div class="row"><h3>%s</h3>%s</div>%s</header>%s%s%s%s</article>' % (
                    slug(main_n), cls, md(main_n), when_html(dr),
                    ('<p class="sub">%s</p>' % md(sub_n)) if sub_n else "",
                    ("<p class=\"lead\">%s</p>" % mdt(p["summary"])) if ok(p.get("summary")) else "",
                    shot, tiles, cur))
        parts.append(section("projects", "Projects", "\n".join(cards)))

    # Courses and certificates
    courses_title = next((k for k in secs if k.strip().lower() in ("courses and certificates", "courses", "certificates")), "Courses")
    courses = find(secs, courses_title.strip().lower())
    cc = []
    badges = [b for b in site.get("badges") or [] if isinstance(b, dict) and ok(b.get("title")) and ok(b.get("file"))
              and (HERE / "assets" / str(b["file"])).is_file()]
    if badges:
        parts.append(section("courses", courses_title, badge_wall(badges, site.get("learning"))))
        courses = []
    for c in courses:
        if isinstance(c, dict) and ok(c.get("name") or c.get("label")):
            nm = str(c.get("name") or c["label"])
            info = c.get("summary") or c.get("details")
            kicker = ""
            if ":" in nm:
                kicker, nm = [x.strip() for x in nm.split(":", 1)]
            cc.append('<li class="course">%s<h3>%s</h3>%s</li>' % (
                ('<span class="kicker">%s</span>' % esc(kicker)) if kicker else "",
                md(nm), ("<p>%s</p>" % mdt(info)) if ok(info) else ""))
        elif isinstance(c, str) and ok(c):
            cc.append('<li class="course"><h3>%s</h3></li>' % mdt(c))
    if cc:
        parts.append(section("courses", courses_title, '<ul class="courses">%s</ul>' % "".join(cc)))

    # Skills
    skills = [s for s in find(secs, "skills") if isinstance(s, dict) and ok(s.get("label")) and ok(s.get("details"))]
    if skills:
        cards = []
        for s in skills:
            g = skill_groups(s["details"])
            if g:
                cards.append('<div class="skill"><h3>%s</h3>%s</div>' % (esc(s["label"]), chip_list(g)))
        if cards:
            parts.append(section("skills", "Skills", '<div class="skills">%s</div>' % "".join(cards)))

    # Education (the roadmap covers it when there is one)
    road = [r for r in site.get("roadmap") or [] if isinstance(r, dict) and ok(r.get("step"))]
    edu = [] if road else [e for e in find(secs, "education") if isinstance(e, dict)]
    out = []
    for e in edu:
        inst = e.get("institution") if ok(e.get("institution")) else ""
        area = e.get("area") if ok(e.get("area")) else ""
        main_t = inst or area
        if not main_t:
            continue
        sub = " · ".join(x for x in [area if inst else "", e.get("location") if ok(e.get("location")) else ""] if x)
        dr = date_range(e)
        out.append('<article class="card"><div class="row"><h3>%s</h3>%s</div>%s%s</article>' % (
            md(main_t), when_html(dr),
            ('<p class="sub">%s</p>' % md(sub)) if sub else "", ul(e.get("highlights") or [])))
    if out:
        parts.append(section("education", "Education", "\n".join(out)))

    # Roadmap
    if road:
        items = []
        for r in road:
            st = r.get("status", "planned")
            cls = re.sub(r"[^a-z]+", "-", str(st).lower()).strip("-")
            items.append('<li class="step step-%s"><div class="row">%s%s</div><p>%s</p>%s</li>' % (
                esc(cls), when_html(r["when"]) if ok(r.get("when")) else "",
                pill(st) if ok(st) else "", md(r["step"]),
                ('<p class="details">%s</p>' % md(r["details"])) if ok(r.get("details")) else ""))
        parts.append(section("roadmap", site.get("roadmap_title") or "Roadmap", '<ol class="timeline">%s</ol>' % "".join(items)))

    foot = f"""</main>
<footer>
<p>Updated {MONTHS[date.today().month - 1]} {date.today().year} &middot; built from one YAML file &middot; <a href="{REPO_URL}">source on GitHub</a></p>
</footer>
</div>
</body>
</html>
"""
    (DIST / "index.html").write_text(head + "\n".join(parts) + "\n" + foot, encoding="utf-8")
    print("Built %s (%d sections, theme: %s, pdf: %s)" % (DIST / "index.html", len(parts), theme, "yes" if has_pdf else "no"))


if __name__ == "__main__":
    sys.exit(main())
