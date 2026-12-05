#!/usr/bin/env python3
"""GrafVonZepp site builder.

Builds the whole website from the post files in build/posts/.
A Style Edit post is published only once its date has arrived
(America/Chicago time), so posts can be written months in advance.

Run from the repository root:   python3 build/build.py
Preview every post (even future ones) into a separate folder:
                                python3 build/build.py --preview-all /tmp/preview
Uses only the Python standard library.
"""
import datetime as dt
import html
import json
import os
import re
import shutil
import sys
from zoneinfo import ZoneInfo

# ------------------------------------------------------------------ settings
SITE_URL = "https://grafvonzepp.com"
SITE_NAME = "GrafVonZepp"
TAGLINE = "Look like a million bucks without spending it!"
SHOP_URL = "https://poshmark.com/closet/elise_boutique?query=18k%20gold%20plated&availability=available"
TALLY_URL = "https://tally.so/r/o9MqBb"  # Tally form share link
SOCIAL = [
    ("Pinterest", "https://www.pinterest.com/thebeautifulnerd/"),
    ("TikTok", "https://www.tiktok.com/@elise_boutique?lang=en"),
    ("Instagram", "https://www.instagram.com/elise_boutique_/"),
    ("YouTube", "https://www.youtube.com/@shopeliseboutique"),
]
CATEGORIES = [  # name, photo (all link to SHOP_URL)
    ("Rings", "rings-signet-stack.jpg"),
    ("Necklaces", "necklaces-layered-cross.jpg"),
    ("Bracelets", "bracelets-chains-pearls.jpg"),
    ("Earrings", "earrings-sunburst.jpg"),
    ("Anklets", "anklets-charms.jpg"),
]
# "The GrafVonZepp Difference" (wording from the original website).
# All five claims confirmed by the owner (Dec 4 2026). Do not change without her approval.
ICONS = {
    "shield": '<path d="M24 5 39 11v11c0 10-6.5 17-15 21C15.5 39 9 32 9 22V11z"/>',
    "layers": '<path d="M24 8 41 16 24 24 7 16z"/><path d="M7 23l17 8 17-8"/><path d="M7 30l17 8 17-8"/>',
    "drop": '<path d="M24 6C24 6 12 20 12 29a12 12 0 0 0 24 0C36 20 24 6 24 6z"/><path d="M18 30a6 6 0 0 0 6 6"/>',
    "leaf": '<path d="M10 38C10 20 22 9 40 8c0 19-11 30-28 30z"/><path d="M10 38 28 20"/>',
    "sparkle": '<path d="M24 6c1 10 4 13 14 14-10 1-13 4-14 14-1-10-4-13-14-14 10-1 13-4 14-14z"/><path d="M37 32c.4 3 1.3 4 4 4.3-2.7.3-3.6 1.3-4 4-.4-2.7-1.3-3.7-4-4 2.7-.3 3.6-1.3 4-4.3z"/>',
}
DIFFERENCE = [  # icon, title, description, pending confirmation
    ("shield", "Durable Craftsmanship", "Titanium steel for long-lasting wear", False),
    ("layers", "Triple-Layer 18K Gold Plating", "Radiant, rich finish", False),
    ("drop", "Waterproof & Non-Tarnishing", "Resists fading or rust", False),  # confirmed by owner Dec 4 2026
    ("leaf", "Hypoallergenic", "Gentle on sensitive skin", False),
    ("sparkle", "Designed for Everyday Elegance", "Without the price tag", False),
]
SHOW_PENDING = False  # set True only after the owner confirms the pending claims
BRAND_STORY = ("At GrafVonZepp, we believe timeless style should be accessible to all. "
               "Our gold-plated jewelry pieces are designed to elevate your everyday look, "
               "combining beautiful details with effortless elegance. Discover jewelry that "
               "brings style, confidence, and a touch of luxury to every day.")
TZ = ZoneInfo("America/Chicago")
CAT_LABEL = {"bracelets": "Bracelets", "rings": "Rings", "necklaces": "Necklaces",
             "earrings": "Earrings", "anklets": "Anklets", "collection": "Collection"}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS_DIR = os.path.join(ROOT, "build", "posts")
e = lambda s: html.escape(str(s), quote=True)


# ------------------------------------------------------------------ posts
def load_posts():
    posts = []
    for name in sorted(os.listdir(POSTS_DIR)):
        if not name.endswith(".txt"):
            continue
        raw = open(os.path.join(POSTS_DIR, name), encoding="utf-8").read()
        head, _, body = raw.partition("\n---\n")
        meta = {}
        for line in head.strip().splitlines():
            k, _, v = line.partition(":")
            meta[k.strip()] = v.strip()
        for req in ("title", "date", "slug", "category", "image", "alt", "dek"):
            if not meta.get(req):
                sys.exit(f"{name}: missing '{req}'")
        if not re.fullmatch(r"[a-z0-9-]+", meta["slug"]):
            sys.exit(f"{name}: slug may only use lowercase letters, numbers and hyphens")
        meta["date"] = dt.date.fromisoformat(meta["date"])
        meta["paras"] = [p.strip() for p in body.strip().split("\n\n") if p.strip()]
        meta["url"] = f"/style-edit/{meta['slug']}/"
        pin = os.path.join(ROOT, "assets", "pins", meta["slug"] + ".jpg")
        meta["share_img"] = f"/assets/pins/{meta['slug']}.jpg" if os.path.exists(pin) else f"/assets/img/{meta['image']}"
        posts.append(meta)
    slugs = [p["slug"] for p in posts]
    if len(slugs) != len(set(slugs)):
        sys.exit("Two posts share the same slug")
    return sorted(posts, key=lambda p: p["date"], reverse=True)


def nice_date(d):
    return d.strftime("%B ") + str(d.day) + d.strftime(", %Y")


# ------------------------------------------------------------------ layout
def head(title, desc, path, image="/assets/img/bracelets-cuff-stack.jpg", og_type="website", extra=""):
    full = title if title.startswith(SITE_NAME) else f"{title} | {SITE_NAME}"
    url = SITE_URL + path
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{e(full)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE_URL}{image}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0D0C0B">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="{SITE_NAME} | The Style Edit" href="/style-edit/feed.xml">
<link rel="preload" href="/assets/fonts/cg-500.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/css/site.css">
{extra}</head>
<body>
<a class="skip" href="#main">Skip to content</a>
"""


def header(current=""):
    def a(href, label, key=""):
        cur = ' aria-current="page"' if key and key == current else ""
        return f'<a href="{href}"{cur}>{label}</a>'
    ext = ' target="_blank" rel="noopener"'
    return f"""<header class="hdr">
  <nav aria-label="Main">{a('/#collection','The Collection')}{a('/style-edit/','The Style Edit','edit')}{a('/#story','Our Story')}</nav>
  <div class="crest"><a href="/" aria-label="{SITE_NAME} home"><img src="/assets/img/lion-gold.png" alt="{SITE_NAME}" width="64" height="55"></a></div>
  <nav class="r" aria-label="Secondary">{a('/contact/','Contact','contact')}<a href="{SOCIAL[0][1]}"{ext}>Pinterest</a><a href="{e(SHOP_URL)}"{ext}>Shop Now</a></nav>
  <button class="menu-btn" type="button" aria-label="Open menu" aria-expanded="false" aria-controls="menu-panel"><span></span><span></span></button>
</header>
<div class="menu-panel" id="menu-panel">
  <a href="/#collection">The Collection</a>
  <a href="/style-edit/">The Style Edit</a>
  <a href="/#story">Our Story</a>
  <a href="/contact/">Contact</a>
  <a href="{SOCIAL[0][1]}"{ext}>Pinterest</a>
  <a class="btn" href="{e(SHOP_URL)}"{ext}>Shop the Collection</a>
</div>
"""


def footer():
    ext = ' target="_blank" rel="noopener"'
    soc = "".join(f'<li><a href="{u}"{ext}>{n}</a></li>' for n, u in SOCIAL)
    year = dt.datetime.now(TZ).year
    return f"""<footer class="ftr">
  <div><a href="/"><img src="/assets/img/lion-gold.png" alt="{SITE_NAME}" style="width:70px;margin-bottom:18px"></a><p>{e(TAGLINE)}</p></div>
  <div><h4>Shop</h4><ul><li><a href="{e(SHOP_URL)}"{ext}>Shop the Collection</a></li><li><a href="/#collection">Shop by Category</a></li><li><a href="/style-edit/">The Style Edit</a></li></ul></div>
  <div><h4>Follow</h4><ul>{soc}</ul></div>
  <div><h4>Information</h4><ul><li><a href="/#story">Our Story</a></li><li><a href="/contact/">Contact</a></li><li>We Only Ship in the USA</li><li>Purchases are completed on Poshmark</li></ul></div>
  <div class="small"><span>&copy; <span class="yr">{year}</span> {SITE_NAME}</span><span>GRAFVONZEPP.COM</span></div>
</footer>
<script>
document.querySelectorAll('.yr').forEach(function(el){{el.textContent=new Date().getFullYear();}});
(function(){{var b=document.querySelector('.menu-btn'),p=document.getElementById('menu-panel');if(!b)return;
function set(o){{document.body.classList.toggle('menu-open',o);b.setAttribute('aria-expanded',o);b.setAttribute('aria-label',o?'Close menu':'Open menu');}}
b.addEventListener('click',function(){{set(!document.body.classList.contains('menu-open'));}});
p.addEventListener('click',function(ev){{if(ev.target.tagName==='A')set(false);}});
document.addEventListener('keydown',function(ev){{if(ev.key==='Escape')set(false);}});}})();
</script>
</body>
</html>
"""


def shop_btn(label="Shop the Collection", cls="btn"):
    return f'<a class="{cls}" href="{e(SHOP_URL)}" target="_blank" rel="noopener">{label}</a>'


def grid_class(posts):
    """Layout for Style Edit grids: one feature, two side by side, or three columns."""
    return {0: "edits-1", 1: "edits-1", 2: "edits-2"}.get(len(posts), "edits-3")


def edit_cards(posts):
    out = []
    for p in posts:
        out.append(f"""<a class="edit-card" href="{p['url']}">
  <div class="frame"><img src="/assets/img/{p['image']}" alt="{e(p['alt'])}" loading="lazy"></div>
  <div class="txt"><div class="meta">{CAT_LABEL.get(p['category'], 'Style')} &middot; {nice_date(p['date'])}</div>
  <h3>{e(p['title'])}</h3><p>{e(p['dek'])}</p><span class="read">Read the edit &rarr;</span></div></a>""")
    return "\n".join(out)


# ------------------------------------------------------------------ pages
def page_home(published):
    cats = "".join(
        f'<a class="cat" href="{e(SHOP_URL)}" target="_blank" rel="noopener"><div class="frame"><img src="/assets/img/{img}" alt="{n}" loading="lazy"></div><h3>{n}</h3><span>Shop now</span></a>'
        for n, img in CATEGORIES)
    shown = [d for d in DIFFERENCE if SHOW_PENDING or not d[3]]
    diff = "".join(
        f'<div class="diff-item"><svg viewBox="0 0 48 48" aria-hidden="true">{ICONS[i]}</svg><h3>{e(t)}</h3><p>{e(d)}</p></div>'
        for i, t, d, _ in shown)
    latest = published[:3]
    edit_sec = "" if not latest else f"""
<section class="sec alt">
  <div class="sec-head"><div><span class="eyebrow">Inspiration</span><h2>The Style Edit</h2></div><a href="/style-edit/">View all</a></div>
  <div class="edits {grid_class(latest)}">{edit_cards(latest)}</div>
</section>"""
    org = f'<script type="application/ld+json">{{"@context":"https://schema.org","@type":"Organization","name":"{SITE_NAME}","url":"{SITE_URL}","logo":"{SITE_URL}/assets/img/icon-512.png","sameAs":[{",".join(chr(34)+u+chr(34) for _, u in SOCIAL)}]}}</script>\n'
    return head(f"{SITE_NAME} | 18K Gold-Plated Statement Jewelry",
                "Look like a million bucks without spending it! Statement 18K gold-plated rings, bracelets, necklaces, earrings and anklets for everyday glamour.",
                "/", extra=org) + header() + f"""<main id="main">
<section class="heroA">
  <div class="txt">
    <span class="eyebrow">18K Gold-Plated Jewelry</span>
    <h1>Look like a<br> million bucks <em>without spending it!</em></h1>
    <p>Statement jewelry for everyday glamour.</p>
    <div class="ctas">{shop_btn('Discover the Collection')}</div>
  </div>
  <div class="pic"><img src="/assets/img/bracelets-cuff-stack.jpg" alt="Stacked gold cuff and bangle bracelets" width="1080" height="1080"></div>
</section>
<section class="difference" aria-labelledby="diff-title">
  <span class="eyebrow">Why Choose Us</span>
  <h2 id="diff-title">The <em>GrafVonZepp</em> Difference</h2>
  <div class="diff-grid diff-{len(shown)}">{diff}</div>
</section>
<section class="sec alt" id="collection">
  <div class="sec-head"><div><span class="eyebrow">The Collection</span><h2>Shop by Category</h2></div>{shop_btn('View all', 'view-all')}</div>
  <div class="cats">{cats}</div>
</section>
<section class="sec">
  <div class="edit">
    <div class="stack"><img src="/assets/img/necklaces-padlock.jpg" alt="Layered gold necklaces with a padlock pendant" loading="lazy"><img src="/assets/img/necklaces-dainty-bar.jpg" alt="Dainty layered gold necklaces" loading="lazy"></div>
    <div><span class="eyebrow">Style Notes</span><h2>Elegant <em>Everyday</em> Style</h2>
    <p>Layer delicate chains, stack bold rings and finish with a statement cuff. Gold that goes from morning coffee to evening out.</p>
    {shop_btn('Shop the Look', 'btn ghost')}</div>
  </div>
</section>{edit_sec}
<section class="sec{'' if latest else ' alt'}" id="story">
  <div class="story">
    <img src="/assets/img/lion-gold.png" alt="{SITE_NAME} lion crest" loading="lazy">
    <div><span class="eyebrow">Our Story</span>
    <p>{e(BRAND_STORY)}</p>
    {shop_btn('Shop Now')}</div>
  </div>
</section>
</main>
""" + footer()


def page_edit_index(published):
    body = edit_cards(published) if published else '<p class="empty-note">The first edit arrives soon. In the meantime, explore the collection.</p>'
    return head("The Style Edit", "Jewelry styling ideas from GrafVonZepp: bracelet stacks, statement rings, necklace layering and seasonal inspiration.",
                "/style-edit/") + header("edit") + f"""<main id="main">
<section class="page-head"><span class="eyebrow">Inspiration</span><h1>The <em>Style</em> Edit</h1>
<p>Bracelet stacks, statement rings, layering ideas and seasonal inspiration, all featuring our gold-plated jewelry.</p></section>
<section class="sec"><div class="edits {grid_class(published)}">{body}</div></section>
</main>
""" + footer()


def page_post(p, published):
    others = [x for x in published if x["slug"] != p["slug"] and x["image"] != p["image"]]
    others.sort(key=lambda x: (x["category"] != p["category"]))
    more = others[:3]
    paras = "".join(f"<p>{e(t)}</p>" for t in p["paras"])
    more_sec = "" if not more else f"""<section class="sec alt"><div class="sec-head"><div><span class="eyebrow">Keep Exploring</span><h2>More from The Style Edit</h2></div><a href="/style-edit/">View all</a></div><div class="edits {grid_class(more)}">{edit_cards(more)}</div></section>"""
    ld = '<script type="application/ld+json">' + json.dumps({
        "@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"],
        "datePublished": p["date"].isoformat(), "image": SITE_URL + "/assets/img/" + p["image"],
        "url": SITE_URL + p["url"], "publisher": {"@type": "Organization", "name": SITE_NAME}}) + "</script>\n"
    return head(p["title"], p["dek"], p["url"], image=p["share_img"], og_type="article", extra=ld) + header("edit") + f"""<main id="main">
<article class="article">
  <div class="pic"><img src="/assets/img/{p['image']}" alt="{e(p['alt'])}"></div>
  <div>
    <span class="eyebrow">The Style Edit &middot; {CAT_LABEL.get(p['category'], 'Style')}</span>
    <h1>{e(p['title'])}</h1>
    <p class="dek">{e(p['dek'])}</p>
    <div class="body">{paras}</div>
    <div class="shop">{shop_btn()}
      <p class="note">Pieces shown may sell out. Browse what is available now on Poshmark.</p>
      <a class="back" href="/style-edit/">&larr; All Style Edits</a></div>
  </div>
</article>
{more_sec}
</main>
""" + footer()


def page_contact():
    if TALLY_URL:
        embed = TALLY_URL.replace("/r/", "/embed/") + "?alignLeft=1&hideTitle=1&transparentBackground=1&dynamicHeight=1"
        loader = ('<script>var d=document,w="https://tally.so/widgets/embed.js",v=function(){"undefined"!=typeof Tally?Tally.loadEmbeds():'
                  'd.querySelectorAll("iframe[data-tally-src]:not([src])").forEach(function(e){e.src=e.dataset.tallySrc})};'
                  'if("undefined"!=typeof Tally)v();else if(d.querySelector(\'script[src="\'+w+\'"]\')==null){var s=d.createElement("script");'
                  's.src=w;s.onload=v;s.onerror=v;d.body.appendChild(s);}</script>')
        form = (f'<div class="tally-wrap"><iframe data-tally-src="{e(embed)}" loading="lazy" width="100%" height="520" '
                f'frameborder="0" marginheight="0" marginwidth="0" title="GrafVonZepp contact form"></iframe></div>'
                f'<p class="form-alt">Form not loading? <a href="{e(TALLY_URL)}" target="_blank" rel="noopener">Open the contact form</a>.</p>'
                + loader)
    else:
        form = "<p>Our contact form is coming soon.</p>"
    return head("Contact", "Contact GrafVonZepp with questions about our gold-plated jewelry.", "/contact/") + header("contact") + f"""<main id="main">
<section class="page-head"><span class="eyebrow">Get in Touch</span><h1><em>Contact</em> Us</h1>
<p>Questions about a piece? We would love to hear from you.</p></section>
<div class="prose">
  <div class="card"><h2>Send a Message</h2>{form}</div>
  <div class="card"><h2>Questions About a Listing</h2>
  <p>All purchases are completed on Poshmark. You can also ask about a specific piece in the comments on its Poshmark listing.</p>
  {shop_btn('Shop the Collection', 'btn ghost')}</div>
  <div class="card"><h2>Shipping</h2><p>We only ship within the United States.</p></div>
</div>
</main>
""" + footer()


def page_404():
    return head("Page Not Found", "This page could not be found.", "/404.html") + header() + f"""<main id="main">
<section class="page-head"><span class="eyebrow">404</span><h1>Page <em>Not Found</em></h1>
<p>The page you are looking for has moved or no longer exists.</p></section>
<div class="prose" style="text-align:center"><a class="btn" href="/">Return Home</a> &nbsp; {shop_btn('Shop the Collection','btn ghost')}</div>
</main>
""" + footer()


# ------------------------------------------------------------------ feed, sitemap
def rfc822(d):
    return dt.datetime(d.year, d.month, d.day, 8, 0, tzinfo=TZ).strftime("%a, %d %b %Y %H:%M:%S %z")


def feed(published):
    items = []
    for p in published[:50]:
        img = SITE_URL + p["share_img"]
        path = os.path.join(ROOT, p["share_img"].lstrip("/"))
        size = os.path.getsize(path) if os.path.exists(path) else 0
        desc = f'<p><img src="{img}" alt="{e(p["alt"])}"></p><p>{e(p["dek"])}</p>'
        items.append(f"""  <item>
    <title>{e(p['title'])}</title>
    <link>{SITE_URL}{p['url']}</link>
    <guid isPermaLink="true">{SITE_URL}{p['url']}</guid>
    <pubDate>{rfc822(p['date'])}</pubDate>
    <category>{CAT_LABEL.get(p['category'], 'Style')}</category>
    <description><![CDATA[{desc}]]></description>
    <enclosure url="{img}" length="{size}" type="image/jpeg"/>
    <media:content url="{img}" medium="image" type="image/jpeg"/>
  </item>""")
    built = rfc822(published[0]["date"]) if published else rfc822(dt.date(2026, 12, 1))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:media="http://search.yahoo.com/mrss/">
<channel>
  <title>{SITE_NAME} | The Style Edit</title>
  <link>{SITE_URL}/style-edit/</link>
  <atom:link href="{SITE_URL}/style-edit/feed.xml" rel="self" type="application/rss+xml"/>
  <description>Gold jewelry styling ideas from {SITE_NAME}.</description>
  <language>en-us</language>
  <lastBuildDate>{built}</lastBuildDate>
{chr(10).join(items)}
</channel>
</rss>
"""


def sitemap(published):
    urls = [("/", None), ("/style-edit/", published[0]["date"] if published else None), ("/contact/", None)]
    urls += [(p["url"], p["date"]) for p in published]
    rows = "".join(f"  <url><loc>{SITE_URL}{u}</loc>{f'<lastmod>{d.isoformat()}</lastmod>' if d else ''}</url>\n" for u, d in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}</urlset>\n'


# ------------------------------------------------------------------ write
def write(out, rel, text):
    path = os.path.join(out, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    if old != text:
        open(path, "w", encoding="utf-8").write(text)


def main():
    out, preview_all = ROOT, False
    if len(sys.argv) >= 3 and sys.argv[1] == "--preview-all":
        out, preview_all = os.path.abspath(sys.argv[2]), True
        if os.path.exists(out):
            shutil.rmtree(out)
        shutil.copytree(ROOT, out, ignore=shutil.ignore_patterns(".git", "build"))
    today = dt.date.fromisoformat(os.environ["BUILD_DATE"]) if os.environ.get("BUILD_DATE") else dt.datetime.now(TZ).date()  # BUILD_DATE: testing only
    posts = load_posts()
    published = posts if preview_all else [p for p in posts if p["date"] <= today]

    edit_dir = os.path.join(out, "style-edit")
    keep = {p["slug"] for p in published}
    if os.path.isdir(edit_dir):  # remove pages for posts that were deleted
        for name in os.listdir(edit_dir):
            full = os.path.join(edit_dir, name)
            if os.path.isdir(full) and name not in keep:
                shutil.rmtree(full)

    write(out, "index.html", page_home(published))
    write(out, "style-edit/index.html", page_edit_index(published))
    for p in published:
        write(out, f"style-edit/{p['slug']}/index.html", page_post(p, published))
    write(out, "style-edit/feed.xml", feed(published))
    write(out, "contact/index.html", page_contact())
    write(out, "404.html", page_404())
    write(out, "sitemap.xml", sitemap(published))
    write(out, "robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n")
    write(out, ".nojekyll", "")
    upcoming = [p for p in posts if p["date"] > today]
    print(f"Built {len(published)} published posts; {len(upcoming)} scheduled."
          + (f" Next: {upcoming[-1]['date']} {upcoming[-1]['title']}" if upcoming else ""))


if __name__ == "__main__":
    main()
