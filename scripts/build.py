#!/usr/bin/env python3
"""Rebuild the AI Clearinghouse hub (index, guides) from data/sites.json, data/guides.json and the tips sites' data/tips.json.

Usage: python3 scripts/build.py
Stats are read from each tips site's local working copy (dir in data/sites.json), falling back to the live
{url}data/tips.json. A site with neither shows "coming soon". Rerun after any daily tips update, then commit + push.
"""
import json, html, re, datetime, pathlib, hashlib, urllib.request
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://cfmayer.github.io/ai-clearinghouse/"
TITLE = "AI Clearinghouse"
MT = ZoneInfo("America/Denver")
e = lambda s: html.escape(str(s if s is not None else ""), quote=True)
def dlabel(d): return datetime.date.fromisoformat(d).strftime("%b %-d, %Y")

SITES = json.loads((ROOT / "data/sites.json").read_text())
G = json.loads((ROOT / "data/guides.json").read_text())
TOPICS = {t["id"]: t for t in G["topics"]}

def load_tips(site):
    p = pathlib.Path(site["dir"]) / "data/tips.json"
    if p.exists():
        return json.loads(p.read_text())
    try:
        with urllib.request.urlopen(site["url"] + "data/tips.json", timeout=20) as r:
            if r.status == 200:
                return json.loads(r.read().decode())
    except Exception:
        pass
    return None

def accents(site):
    p = pathlib.Path(site["dir"]) / "assets/site.css"
    if not p.exists(): return None, None
    css = p.read_text()
    m = re.search(r":root\{[^}]*--accent:(#[0-9a-fA-F]{3,8})", css)
    n = re.search(r"\[data-theme=dark\]\{[^}]*--accent:(#[0-9a-fA-F]{3,8})", css)
    return (m.group(1) if m else None), (n.group(1) if n else None)

def stats(site):
    d = load_tips(site)
    if not d or not d.get("tips"): return None
    eds = [t.get("edition") for t in d["tips"] if t.get("edition")]
    return {"tips": len(d["tips"]), "sources": len(d.get("sources", [])), "latest": max(eds) if eds else None,
            "title": d.get("site", {}).get("title"), "scope": d.get("site", {}).get("scope_short")}

for s in SITES:
    s["stats"] = stats(s)
    s["ca"], s["cad"] = accents(s)
    if s["stats"] and s["stats"]["scope"]: s["scope"] = s["stats"]["scope"].rstrip(".") + "."

css_v = hashlib.md5((ROOT / "assets/site.css").read_bytes() + (ROOT / "assets/hub.css").read_bytes()).hexdigest()[:8]
built = datetime.datetime.now(MT).strftime("%b %-d, %Y, %-I:%M %p") + " MT"

def head(title, desc, path, depth):
    pre = "../" * depth
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{BASE}{path}">
<meta name="color-scheme" content="light dark">
<script>(function(){{var d=document.documentElement,t=null;try{{t=localStorage.getItem('theme')}}catch(e){{}}if(t!=='light'&&t!=='dark'){{t=window.matchMedia&&matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'}}d.setAttribute('data-theme',t)}})();</script>
<link rel="icon" href="{pre}favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{pre}assets/site.css?v={css_v}">
<link rel="stylesheet" href="{pre}assets/hub.css?v={css_v}">
<meta property="og:site_name" content="{TITLE}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{BASE}{path}">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top">
  <div class="wrap top-in">
    <a class="brand" href="{pre or './'}"><span class="logo" aria-hidden="true">◆</span> {TITLE}</a>
    <nav>
      <a class="hide-s" href="{pre or './'}#sites">Tips sites</a>
      <a href="{pre}guides/">Guides</a>
      <button class="theme" type="button" aria-label="Toggle dark mode" onclick="(function(d){{var t=d.getAttribute('data-theme')==='dark'?'light':'dark';d.setAttribute('data-theme',t);try{{localStorage.setItem('theme',t)}}catch(e){{}}}})(document.documentElement)">◐</button>
    </nav>
  </div>
</header>
"""

def foot():
    return f"""<footer class="foot"><div class="wrap">
<p>{TITLE} links the daily tips sites and long-form guides in one place. Tips sites are compiled from public posts and videos on X and YouTube; every tip links to its source. Hub rebuilt {e(built)}.</p>
<p class="creditline">Credit: every tip belongs to the person who posted it. Tips are paraphrased, and every tip links to its author's original post, article or video.</p>
</div></footer>
</body></html>
"""

def credit_html(g, cls="creditbox"):
    """Original authors first, then the compiling bot."""
    if g.get("credit"):
        orig = "Original content by " + ", ".join(ext(c["url"], e(c["label"])) if c.get("url") else e(c["label"]) for c in g["credit"]) + "."
    else:
        orig = "Original sources linked inline."
    comp = f"Compiled by Chris Mayer's Grok Bot ({e(g['bot'])}), {e(dlabel(g['date']))}."
    return f'<div class="{cls}"><p class="orig">{orig}</p><p class="comp">{comp}</p></div>'

def ext(url, label): return f'<a href="{e(url)}" target="_blank" rel="noopener">{label} ↗</a>'

def site_card(s):
    st = s["stats"]
    style = "".join([f"--ca:{s['ca']};" if s["ca"] else "", f"--cad:{s['cad']};" if s["cad"] else ""])
    if not st:
        return f"""<article class="scard soon" style="{style}"><h2>{e(s['name'])}</h2><p class="scope">{e(s['scope'])}</p><p><span class="soonb">Coming soon</span></p></article>"""
    stats_li = (f"<li><b>{st['tips']:,}</b> <span>tips</span></li><li><b>{st['sources']:,}</b> <span>sources</span></li>"
                + (f"<li><span>Latest edition</span> <b>{e(dlabel(st['latest']))}</b></li>" if st["latest"] else ""))
    return f"""<article class="scard" style="{style}"><h2>{ext(s['url'], e(s['name']))}</h2><p class="scope">{e(s['scope'])}</p><ul class="sstats">{stats_li}</ul><p class="go">{ext(s['url'], 'Open ' + e(s['name']))}</p></article>"""

live = [s for s in SITES if s["stats"]]
tot_tips = sum(s["stats"]["tips"] for s in live); tot_src = sum(s["stats"]["sources"] for s in live)
n_pub = len(G["guides"])
index = head(f"{TITLE}: AI tips sites and guides", "One place for daily AI-tool tips sites (Grok Bot, Claude, ChatGPT, Gemini) and long-form guides.", "", 0) + f"""<main id="main" class="wrap">
<section class="hero hub">
<h1>{TITLE}</h1>
<p class="lede">One place for everything on using AI tools well: daily-updated tips sites for each assistant, and long-form guides.</p>
<p class="stats">{len(live)} tips sites · {tot_tips:,} tips from {tot_src:,} posts, videos and articles · {n_pub} guides</p>
</section>
<a class="gcta" href="guides/"><b>Guides →</b><span>{n_pub} long-form guides: agent architecture, coding agent workflows, MCP design and more.</span></a>
<h2 id="sites">Tips sites</h2>
<p class="hint">Each site is rebuilt every morning from public X posts and videos, grouped by topic and edition, with a source link on every tip.</p>
<div class="sgrid">
{chr(10).join(site_card(s) for s in SITES)}
</div>
</main>
""" + foot()

GUIDE_BADGE = {"published": ('<span class="badge pub">Published copy</span>', "Published copy"),
               "public": ('<span class="badge ext">Public site</span>', "Public site"),
               "private": ('<span class="badge priv">Opens in Grok Bot</span>', "Opens in Grok Bot")}

def guide_link(g):
    if g["kind"] == "published": return f"{g['slug']}/", False
    if g["kind"] == "public": return g["url"], True
    return g["canvas"], True

def guide_card(g):
    href, is_ext = guide_link(g)
    a = (f'<a href="{e(href)}" target="_blank" rel="noopener">{e(g["title"])} ↗</a>' if is_ext else f'<a href="{e(href)}">{e(g["title"])}</a>')
    note = (f' <span class="note">Private Grok Bot page: opens for Chris only. {e(g.get("note", ""))}</span>') if g["kind"] == "private" else ""
    return f"""<article class="card guide"><h3>{a} {GUIDE_BADGE[g['kind']][0]}</h3><p>{e(g['desc'])}</p>{credit_html(g, "creditbox small")}{note}</article>"""

groups = ""
for t in G["topics"]:
    gs = [g for g in G["guides"] if g["topic"] == t["id"]]
    if gs:
        groups += f'<section class="gtopic" id="{e(t["id"])}"><h2>{e(t["name"])} <span class="count">{len(gs)}</span></h2><p>{e(t["blurb"])}</p>' + "".join(guide_card(g) for g in gs) + "</section>\n"
toc = " · ".join(f'<a href="#{e(t["id"])}">{e(t["name"])}</a>' for t in G["topics"] if any(g["topic"] == t["id"] for g in G["guides"]))
guides_page = head(f"Guides · {TITLE}", "Long-form guides on AI agents, coding workflows, MCP and more.", "guides/", 1) + f"""<main id="main" class="wrap">
<p class="crumbs"><a href="../">{TITLE}</a> / Guides</p>
<section class="hero"><h1>Guides</h1>
<p class="lede">Long-form write-ups from Chris's assistants, grouped by topic. Each shows which assistant wrote it and when.</p>
<p class="stats">{toc}</p></section>
{groups}</main>
""" + foot()

def write(rel, s):
    p = ROOT / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(s)

write("index.html", index)
write("guides/index.html", guides_page)

urls = [BASE, BASE + "guides/"]
for g in G["guides"]:
    if g["kind"] != "published": continue
    body = (ROOT / "guides_src" / f"{g['slug']}.html").read_text()
    for a, b in g.get("redact", []): body = body.replace(a, b)
    links = []
    if g.get("origin"): links.append(ext(g["origin"]["url"], e(g["origin"]["label"])))
    note = credit_html(g) + ("" if g.get("generated") else f"""<p class="gnote">This is a static copy of the original Grok Bot page: interactive controls are shown expanded.{' Private repo names and LAN addresses are redacted in this copy.' if g.get('redact') else ''}{(' ' + ' · '.join(links)) if links else ''}</p>""")
    page = head(f"{g['title']} · {TITLE}", g["desc"], f"guides/{g['slug']}/", 2) + f"""<main id="main" class="wrap gwide">
<p class="crumbs"><a href="../../">{TITLE}</a> / <a href="../">Guides</a></p>
<h1 class="gtitle">{e(g['title'])}</h1>
{note}
{body}
</main>
""" + foot()
    write(f"guides/{g['slug']}/index.html", page)
    urls.append(f"{BASE}guides/{g['slug']}/")

write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>{e(u)}</loc></url>\n" for u in urls) + "</urlset>\n")
write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n")
write("404.html", head(f"Not found · {TITLE}", "Page not found", "404.html", 0).replace('href="./"', f'href="{BASE}"').replace('href="guides/"', f'href="{BASE}guides/"').replace('href="assets/', f'href="{BASE}assets/').replace('href="favicon', f'href="{BASE}favicon') + f"""<main id="main" class="wrap"><section class="hero"><h1>Page not found</h1><p class="lede"><a href="{BASE}">Back to the {TITLE}</a></p></section></main>
""" + foot())
print("built hub:", ", ".join(f"{s['key']}={'%d tips/%d src/%s' % (s['stats']['tips'], s['stats']['sources'], s['stats']['latest']) if s['stats'] else 'coming soon'}" for s in SITES), "| guides:", len(G["guides"]))
