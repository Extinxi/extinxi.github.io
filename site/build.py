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

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DIST = HERE / "dist"
REPO_URL = "https://github.com/Extinxi/extinxi.github.io"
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


def main():
    cv = load_yaml(ROOT / "cv.yaml")["cv"]
    site = load_yaml(ROOT / "site.yaml") or {}
    secs = cv.get("sections") or {}

    name = cv["name"] if ok(cv.get("name")) else "Curriculum vitae"
    headline = cv.get("headline") if ok(cv.get("headline")) else ""
    location = cv.get("location") if ok(cv.get("location")) else ""
    email = cv.get("email") if ok(cv.get("email")) else ""
    today = date.today()
    updated = "%d %s %d" % (today.day, MONTHS[today.month - 1], today.year)

    pdfs = sorted(glob.glob(str(ROOT / "rendercv_output" / "*_CV.pdf")))
    DIST.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "style.css", DIST / "style.css")
    has_pdf = bool(pdfs)
    if has_pdf:
        shutil.copyfile(pdfs[0], DIST / "cv.pdf")

    # links
    gh_user = None
    links = []
    for sn in cv.get("social_networks") or []:
        if str(sn.get("network", "")).lower() == "github" and ok(sn.get("username")):
            gh_user = sn["username"]
            links.append(("GitHub", "https://github.com/%s" % gh_user))
    if email:
        links.append(("Email", "mailto:%s" % email))
    link_html = "".join('<a href="%s">%s</a>' % (esc(u), esc(t)) for t, u in links)
    pdf_btn = '<a class="btn" href="cv.pdf" download>Download CV (PDF)</a>' if has_pdf else ""

    desc_src = plain(headline) if headline else name
    description = "%s: %s" % (name, desc_src) if headline else name
    title = "%s | %s" % (name, plain(headline).split(".")[0][:70]) if headline else name

    head = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:type" content="profile">
<meta name="color-scheme" content="dark light">
<link rel="stylesheet" href="style.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top">
<p class="kicker">cv / in progress</p>
<h1>{esc(name)}</h1>
{('<p class="headline">%s</p>' % md(headline)) if headline else ''}
{('<p class="loc">%s</p>' % esc(location)) if location else ''}
<nav class="links" aria-label="Links">{link_html}{pdf_btn}</nav>
<p class="wip"><span class="dot" aria-hidden="true"></span><span>Work in progress. Last updated <time datetime="{today.isoformat()}">{updated}</time></span></p>
</header>
<main id="main">
"""

    parts = []

    # About
    about = paragraphs(find(secs, "profile", "about", "summary"))
    if about:
        parts.append(section("about", "About", about))

    # Now building
    now_items = [n for n in site.get("now") or [] if ok(n.get("title"))]
    if now_items:
        cards = []
        for n in now_items:
            cards.append('<li><div class="row"><h3>%s</h3>%s</div>%s</li>' % (
                md(n["title"]), pill(n.get("status", "in progress")) if ok(n.get("status")) else "",
                ("<p>%s</p>" % md(n["text"])) if ok(n.get("text")) else ""))
        parts.append(section("now", "Now building", '<ul class="now">%s</ul>' % "".join(cards)))

    # Projects
    projs = [p for p in find(secs, "projects") if isinstance(p, dict) and ok(p.get("name"))]
    if projs:
        cards = []
        for p in projs:
            dr = date_range(p)
            cards.append('<article class="card"><div class="row"><h3>%s</h3>%s</div>%s%s</article>' % (
                md(p["name"]), ('<span class="when">%s</span>' % esc(dr)) if dr else "",
                ("<p>%s</p>" % md(p["summary"])) if ok(p.get("summary")) else "",
                ul(p.get("highlights") or [])))
        parts.append(section("projects", "Projects", "\n".join(cards)))

    # Skills
    skills = [s for s in find(secs, "skills") if isinstance(s, dict) and ok(s.get("label")) and ok(s.get("details"))]
    if skills:
        dl = "".join("<div><dt>%s</dt><dd>%s</dd></div>" % (esc(s["label"]), md(s["details"])) for s in skills)
        parts.append(section("skills", "Skills", '<dl class="skills">%s</dl>' % dl))

    # Education
    edu = [e for e in find(secs, "education") if isinstance(e, dict)]
    if edu:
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
                md(main_t), ('<span class="when">%s</span>' % esc(dr)) if dr else "",
                ('<p class="sub">%s</p>' % md(sub)) if sub else "", ul(e.get("highlights") or [])))
        if out:
            parts.append(section("education", "Education", "\n".join(out)))

    # Experience
    exp = find(secs, "experience")
    exp_html = ""
    for e in exp:
        if isinstance(e, str):
            if ok(e):
                exp_html += "<p>%s</p>" % md(e)
        elif isinstance(e, dict) and ok(e.get("company")):
            dr = date_range(e)
            exp_html += '<article class="card"><div class="row"><h3>%s</h3>%s</div>%s%s</article>' % (
                md(e["company"]), ('<span class="when">%s</span>' % esc(dr)) if dr else "",
                ('<p class="sub">%s</p>' % md(e["position"])) if ok(e.get("position")) else "",
                ul(e.get("highlights") or []))
    if exp_html:
        parts.append(section("experience", "Experience", exp_html))

    # Courses
    courses = find(secs, "courses and certificates", "courses", "certificates")
    c_html = ul([c for c in courses if isinstance(c, str)], "plain")
    if c_html:
        parts.append(section("courses", "Courses and certificates", c_html))

    # Roadmap
    road = [r for r in site.get("roadmap") or [] if ok(r.get("step"))]
    if road:
        items = []
        for r in road:
            st = r.get("status", "planned")
            cls = re.sub(r"[^a-z]+", "-", str(st).lower()).strip("-")
            items.append('<li class="step step-%s"><div class="row">%s%s</div><p>%s</p></li>' % (
                esc(cls), ('<span class="when">%s</span>' % esc(r["when"])) if ok(r.get("when")) else "",
                pill(st), md(r["step"])))
        parts.append(section("roadmap", "Roadmap", '<ol class="timeline">%s</ol>' % "".join(items)))

    foot = f"""</main>
<footer>
<p>Built from one YAML file &middot; <a href="{REPO_URL}">source on GitHub</a></p>
</footer>
</body>
</html>
"""
    (DIST / "index.html").write_text(head + "\n".join(parts) + "\n" + foot, encoding="utf-8")
    print("Built %s (%d sections, pdf: %s)" % (DIST / "index.html", len(parts), "yes" if has_pdf else "no"))


if __name__ == "__main__":
    sys.exit(main())
