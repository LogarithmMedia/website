"""Build the archived production routes using the pinned LogarithmMedia design."""
import csv
from datetime import datetime
import html
import json
import posixpath
import re
import shutil
from datetime import date
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup, Comment

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "src/design"
ARCHIVE = ROOT / "old-site-archive"
OUT = ROOT / "dist"
BASE = "https://logarithmmedia.com"
FACEBOOK_PIXEL_ID = "1895993994621480"
COOKIE_BANNER = '''<section class="lm-cookie-banner" id="lm-cookie-banner" aria-labelledby="lm-cookie-title" hidden>
  <div class="lm-cookie-copy"><p class="mono accent">YOUR PRIVACY</p><h2 id="lm-cookie-title">Choose your cookie settings</h2>
    <p>We use optional analytics and marketing technologies, including Meta Pixel, to understand visits and improve advertising. You can change this choice at any time. Read our <a href="/privacy-cookie-policy/">Privacy &amp; Cookie Policy</a>.</p></div>
  <div class="lm-cookie-actions"><button class="lm-cookie-reject" type="button">Reject optional</button><button class="lm-cookie-accept" type="button">Accept optional</button></div>
</section>'''
# Prefetch same-origin pages on hover/pointerdown (Speculation Rules API). Allowed by the CSP keyword
# 'inline-speculation-rules'; browsers without support ignore the script type.
SPECULATION_RULES = '<script type="speculationrules">{"prefetch":[{"where":{"and":[{"href_matches":"/*"},{"not":{"href_matches":"/api/*"}},{"not":{"selector_matches":"[rel~=nofollow]"}}]},"eagerness":"moderate"}]}</script>'
ASSETS = "/assets/design/"
CONTACT = "/contact-us/#contact-form"
ROWS = list(csv.DictReader((ROOT / "docs/seo-url-mapping.csv").open(encoding="utf-8-sig")))
PAGES = {r["old_path"]: r for r in ROWS if r["expected_status"] == "200"}
REDIRECTS = {r["old_path"]: r["final_production_path"] for r in ROWS if r["expected_status"] == "301"}
REDIRECTS.update({"/home/": "/", "/index.php": "/", "/services/": "/services-2/", "/contact/": "/contact-us/", "/sitemap_index.xml": "/sitemap.xml", "/page-sitemap.xml": "/sitemap.xml", "/post-sitemap.xml": "/sitemap.xml", "/category-sitemap.xml": "/sitemap.xml", "/author-sitemap.xml": "/sitemap.xml", "/service-sitemap.xml": "/sitemap.xml", "/portfolio-sitemap.xml": "/sitemap.xml", "/case-category-sitemap.xml": "/sitemap.xml", "/pxl-template-sitemap.xml": "/sitemap.xml"})
DESIGN_ROUTES = {
    "homepage": "/", "homepage-v1": "/", "homepage-variant-hl": "/",
    "ecommerce": "/service/e-commerce/", "ecommerce-variant-hl": "/service/e-commerce/",
    "web": "/service/web-design-development/", "web-design-development": "/service/web-design-development/",
    "web-development": "/web-development/",
    "web-development-variant-hl": "/web-development/",
    "seo": "/service/search-engine-optimization-seo/", "seo-variant-b": "/service/search-engine-optimization-seo/",
    "ppc": "/service/pay-per-click-ppc-advertising/", "google-ads-ppc": "/service/pay-per-click-ppc-advertising/",
    "sem": "/service/search-engine-marketing/", "search-engine-marketing": "/service/search-engine-marketing/",
    "social": "/service/social-media-marketing/",
    "social-media-marketing": "/service/social-media-marketing/",
    "content": "/service/content-marketing/", "content-marketing": "/service/content-marketing/",
    "email": "/service/email-marketing/", "email-marketing": "/service/email-marketing/",
    "research": "/service/market-research/", "market-research": "/service/market-research/",
    "services": "/services-2/", "about": "/about-us/", "work": "/case-studies/",
    "contact": "/contact-us/", "packages": "/digital-marketing/",
    "it-search": "/portfolio/ppc-advertising/", "retail-social": "/portfolio/social-media-marketing/",
}
CANDIDATES = json.loads((DESIGN / "media/catalog.json").read_text(encoding="utf-8"))["assets"]
MEDIA = {a["path"]: a for a in CANDIDATES}
EDITORIAL = [a for a in CANDIDATES if a["collection"] == "LM-MEDIA-007"]
REPORT = []
def parse(text):
    return BeautifulSoup(text, "html.parser")
def source_file(path):
    return ARCHIVE / "_raw/html" / (path.strip("/") + ".html" if path.endswith(".html") else path.strip("/") + "/index.html" if path != "/" else "index.html")
def archived(path):
    if path in PORTFOLIO_NEW:
        return parse(portfolio_head(PORTFOLIO_NEW[path]))
    raw = source_file(path).read_bytes()
    for old, new in ARCHIVE_FIXES.get(path, ()):
        raw = raw.replace(old, new)
    return parse(raw)
# Owner-approved corrections to archived wording (GSK campaign ran for 4 weeks).
ARCHIVE_FIXES = {"/portfolio/ppc-advertising/": ((b"Solving Time 3 Weeks", b"Solving Time 4 Weeks"), (b"<span>3 Weeks</span>", b"<span>4 Weeks</span>"), (b"Over three focused weeks", b"Over four focused weeks"))}
def design_page(path):
    return parse((DESIGN / path / "index.html").read_bytes())
def escape(value):
    return html.escape(str(value), quote=True)
def text(node):
    return node.get_text(" ", strip=True) if node else ""
def old_h1(old):
    return next((text(h) for h in old.select("h1") if text(h) != "Want to talk about your website?"), "")
def media_url(asset):
    return ASSETS + "media/" + asset["path"]
def artwork(path):
    if any(k in path for k in ("seo", "organic-traffic", "search-engine", "zero-click")):
        return next((a for a in CANDIDATES if a["collection"] == "LM-MEDIA-017" and "discovery-hero-human" in a["path"]), EDITORIAL[2])
    if "website" in path or "web-development" in path or "webdesign" in path:
        return next((a for a in CANDIDATES if "founder-site-review" in a["path"]), EDITORIAL[5])
    if "ppc" in path or "ads" in path or "advertising" in path:
        return next((a for a in CANDIDATES if "paid-media" in a["path"]), EDITORIAL[2])
    return EDITORIAL[sum(path.encode()) % len(EDITORIAL)]
def art_html(asset):
    return f'<img class="production-art" src="{media_url(asset)}" alt="{escape(asset["alt"])}" width="{asset["width"]}" height="{asset["height"]}" loading="eager" fetchpriority="high" decoding="async">'
def remap(href, source, route):
    u = urlsplit(href)
    if u.scheme in ("mailto", "tel", "data", "javascript") or (u.netloc and u.netloc not in ("logarithmmedia.com", "www.logarithmmedia.com", "logarithmmedia.github.io")):
        return href
    if href.startswith("#"):
        return CONTACT if u.fragment in ("lead-form", "contact-form", "plan", "contact", "audit", "enquiry") else href
    if not u.path:
        return href
    path = u.path
    if u.netloc in ("logarithmmedia.com", "www.logarithmmedia.com"):
        if path in ("/contact", "/contact/", "/contact-us/"):
            return CONTACT
        path = path if path.endswith("/") or "." in path.rsplit("/",1)[-1] else path + "/"
        return urlunsplit(("", "", REDIRECTS.get(path, path), u.query, u.fragment))
    if source:
        path = posixpath.normpath(posixpath.join(source, path)) if not path.startswith("/") else path.lstrip("/")
        parts = path.split("/")
        if parts[0] in ("landingpages", "pages"):
            key = parts[1] if len(parts) > 1 else ""
            dest = DESIGN_ROUTES.get(key)
            if dest:
                if dest == "/contact-us/": return CONTACT
                return dest + (("#" + u.fragment) if u.fragment and dest == route else "")
        if parts[0] == "demos":
            return "https://logarithmmedia.github.io/" + path + "/"
        if parts[0] == "media":
            return ""
    else:
        path = u.path
        if path.startswith("/"):
            path = REDIRECTS.get(path,path)
        return urlunsplit(("", "", path, u.query, u.fragment))
    return href
def rewrite_assets(soup, source):
    for node in soup.select("[src], link[rel=stylesheet][href]"):
        attr = "src" if node.has_attr("src") else "href"
        ref = node[attr]
        if ref.startswith(("http:", "https:", "//", "data:", "/")): continue
        p = posixpath.normpath(posixpath.join(source, ref))
        if (DESIGN / p).is_file(): node[attr] = ASSETS + p
        else: REPORT.append(("missing_design_asset",source,ref))
    for img in soup.select("img[src]"):
        asset = MEDIA.get(img["src"].removeprefix(ASSETS+"media/"))
        if asset and not img.get("alt"):
            img["alt"] = asset["alt"]
    for node in soup.select("script[type='application/json']"):
        if node.string:
            node.string.replace_with(re.sub(r'(?:\.\./)+media/', ASSETS + "media/", str(node.string)))
def rewrite_links(soup, source, route):
    for a in soup.select("a[href]"):
        href = a["href"]
        if href.lower().startswith("javascript:"):
            a.unwrap()
            continue
        new = remap(href,source,route)
        label = text(a).lower()
        if source and ("lm-btn" in a.get("class", []) or "store-link" in a.get("class", [])) and re.search(r"\b(contact|consultation|free audit|discuss|start your|start a project|talk|request|ask us|plan your|plan a|work with|find the right|get advice|improve your|connect your)\b",label) and (href.startswith("#") or "contact" in href):
            new = CONTACT
        if source and (href.startswith("mailto:") or "wa.me/" in href):
            # Direct channels stay available as ordinary links, while enquiry buttons lead to the shared form.
            a.attrs.pop("class",None)
        if not new: a.decompose()
        else: a["href"] = new
def shared_header(route):
    source = "pages/homepage"
    header = design_page(source).select_one(".lm-site-header")
    rewrite_assets(header, source)
    rewrite_links(header, source, route)
    if route != "/":
        del header.select_one(".lm-site-brand")["aria-current"]
    return str(header)
def shared_footer():
    source = "pages/homepage"
    footer = design_page(source).select_one(".lm-site-footer")
    rewrite_assets(footer, source)
    footer.select_one("[data-copyright-year]").string = str(date.today().year)
    footer.select_one(".lm-site-footer-bottom").append(parse('<button class="lm-cookie-settings" type="button" aria-controls="lm-cookie-banner">Cookie settings</button>').button)
    return str(footer)
def metadata(old,route,design=None, *, has_faq=False):
    # Archive tags have precedence. Design head styles and scripts are retained separately.
    head = ['<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">', '<meta name="color-scheme" content="light dark">', '<script src="/assets/theme.js"></script>', SPECULATION_RULES]
    head.append(f'<link rel="stylesheet" href="{ASSETS}components/cookie-consent.css">')
    head.append(f'<script defer src="{ASSETS}components/cookie-consent.js"></script>')
    head.append(f'<script defer src="{ASSETS}components/facebook-pixel.js"></script>')
    head.append(f'<title>{escape(text(old.title) or "LogarithmMedia Sitemap")}</title>')
    head.append(f'<link rel="canonical" href="{BASE}{route}">')
    head.append(f'<link rel="icon" type="image/png" href="{ASSETS}media/assets/brand/favicon-48.png">')
    for n in old.select("head meta"):
        key = n.get("name",n.get("property","")).lower()
        if key in ("description","keywords","robots","author","google-site-verification") or key.startswith(("og:","twitter:","article:")):
            head.append(str(n))
    if not old.select_one('meta[name="google-site-verification"]'):
        tag = archived("/").select_one('meta[name="google-site-verification"]')
        if tag: head.append(str(tag))
    for n in old.select('head script[type="application/ld+json"]'):
        if "ti-site-data" not in n.get("class",[]): head.append(str(n))
    if not old.select('head script[type="application/ld+json"]:not(.ti-site-data)'):
        schema = {"@context":"https://schema.org","@type":"WebPage","name":text(old.title) or "LogarithmMedia Sitemap","url":BASE+route}
        head.append('<script type="application/ld+json">'+json.dumps(schema)+'</script>')
    resources = set()
    def resource(tag, url):
        if url not in resources:
            resources.add(url)
            head.append(tag)
    resource('<link rel="preconnect" href="https://fonts.googleapis.com">', "https://fonts.googleapis.com")
    resource('<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>', "https://fonts.gstatic.com")
    fonts = "https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500&family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&display=swap"
    resource(f'<link rel="stylesheet" href="{escape(fonts)}">', fonts)
    if design:
        for n in design.head.select("link[rel=stylesheet],link[rel=preconnect],script[src]"):
            url = n.get("src") or n.get("href")
            if n.name == "script" and url.endswith(("/theme.js", "/components/header.js")):
                continue
            if url.startswith("https://fonts.googleapis.com/css2?"):
                continue
            resource(str(n), url)
    for asset in ("tokens/tokens.css","blocks/buttons.css","lab/shell.css","lab/specimen.css","components/header.css","components/navigation-groups.css","templates/templates.css","blocks/fields.css","blocks/selection.css","components/growth-audit.css"):
        href = ASSETS + asset
        resource(f'<link rel="stylesheet" href="{href}">', href)
    resource(f'<script defer src="{ASSETS}components/header.js"></script>', ASSETS+"components/header.js")
    resource(f'<link rel="stylesheet" href="{ASSETS}components/contact-fab.css"><script defer src="{ASSETS}components/contact-fab.js"></script>', ASSETS+"components/contact-fab.js")
    head.append('<link rel="stylesheet" href="/assets/production.css"><script defer src="/assets/contact.js"></script>')
    if has_faq:
        href = ASSETS + "components/faq.css"
        resource(f'<link rel="stylesheet" href="{href}">', href)
    if route in PORTFOLIO_ROUTES:
        head.append(f'<link rel="stylesheet" href="{ASSETS}components/portfolio.css"><script defer src="{ASSETS}components/portfolio.js"></script>')
    if route in PAGES and PAGES[route]["content_type"] in BLOG_CONTENT_TYPES:
        head.append(f'<link rel="stylesheet" href="{ASSETS}pages/blog/blog.css">')
        if PAGES[route]["content_type"] == "blog_post":
            head.append(f'<script defer src="{ASSETS}pages/blog/blog.js"></script>')
    if route == "/sitemap.html":
        head.append('<script defer src="/assets/sitemap.js"></script>')
    return "\n".join(head)
def document(route,old,main,design=None,classes="lm-template production-page"):
    if PAGES[route]["content_type"] in ("home", "service_detail", "service_landing_page"):
        content = parse(main)
        section = parse(consultation_section(route))
        if content.select_one("#contact"):
            section.section["id"] = "contact-consultation"
        content.main.append(section)
        main = str(content)
    return '<!doctype html>\n<html lang="en-IN" data-theme="light"><head>'+metadata(old,route,design)+'</head><body class="'+escape(classes)+'">'+COOKIE_BANNER+'<a class="skip" href="#main">Skip to content</a>'+shared_header(route)+main+shared_footer()+contact_fab()+contact_dialog()+'</body></html>'
def clean_archive(fragment, route):
    for node in fragment.select("script,style,link,iframe,form,button,object,embed,noscript,.comments-area,.pxl--author-info,.pxl--post-footer"):
        node.decompose()
    for node in fragment.select("img,picture,video,svg"):
        node.decompose()
    for node in fragment.find_all(True):
        for attr in list(node.attrs):
            if attr.startswith(("on","data-")) or attr in ("style","srcset","sizes"): node.attrs.pop(attr,None)
        if node.name == "a" and node.get("href","").startswith(("#elementor-action","javascript:")): node["href"] = CONTACT
    rewrite_links(fragment,None,route)
    if PAGES[route]["content_type"] != "blog_post":
        for item in fragment.select("ul.pxl-feature > div"):
            item.name = "li"
        for a in fragment.select("a.whatsapp-float-img"):
            a["aria-label"] = "Chat Now on WhatsApp"
        for a in fragment.select("a[href]"):
            if text(a) or a.get("aria-label") or a.select_one("img[alt],svg title"):
                continue
            href = a["href"]
            if href == "#":
                a.unwrap()
                continue
            path = urlsplit(href).path
            classes = a.get("class", [])
            if "next" in classes:
                label = "Next page"
            elif "prev" in classes:
                label = "Previous page"
            elif href.startswith("tel:"):
                label = "Call " + href.removeprefix("tel:")
            elif path in PAGES:
                label = old_h1(archived(path)) or text(archived(path).title)
            else:
                continue
            a.append(label)
    return fragment
def old_body(old,route):
    main = old.select_one("#pxl-content-main") or old.select_one("#pxl-main")
    if not main: return ""
    return clean_archive(main,route).decode_contents()
def wrap_content(title, body, route, art=None, extra="", eyebrow=None, subtitle=None, layout_class=""):
    if eyebrow or subtitle:
        crumb = f'<p class="mono production-crumb"><a href="/">Home</a> / {escape(title)}</p>'
        eye = f'<p class="mono accent">{escape(eyebrow)}</p>' if eyebrow else ""
        sub = f'<p class="production-hero-sub">{escape(subtitle)}</p>' if subtitle else ""
        head = f'<section class="production-hero wrap">{crumb}<div class="production-page-head"><div>{eye}<h1>{escape(title)}</h1>{extra}</div>{sub}</div></section>'
    else:
        head = f'<section class="production-hero wrap"><p class="mono accent"><a href="/">Home</a> / {escape(title)}</p><h1>{escape(title)}</h1>{extra}</section>'
    cls = ("wrap production-layout " + layout_class).strip()
    return f'<main id="main" class="production-main" tabindex="-1">{head}<div class="{cls}">{art_html(art) if art else ""}<div class="production-prose">{body}</div></div></main>'
BLOG_CONTENT_TYPES = {"blog_post", "author_archive", "author_archive_paged", "category_archive", "category_archive_paged"}
BLOG_ARCHIVE_TYPES = {"author_archive", "author_archive_paged", "category_archive", "category_archive_paged"}
BLOG_CATEGORY_META = {
    "/category/digital-marketing/": ("Digital Marketing", "Strategy, lead generation, and channel guidance for growing businesses."),
    "/category/seo/": ("SEO", "Organic search fundamentals, local visibility, and long-term ranking strategy."),
    "/category/website-design/": ("Website Design", "Conversion-focused design, clear structure, and fast user experience."),
    "/category/uncategorized/": ("Growth Guides", "In-depth playbooks covering SEO, paid advertising, organic traffic, and high-converting websites."),
}
BLOG_ART = {
    "/how-an-seo-agency-unlocks-business-growth-in-2026/": "LM-MEDIA-SEO-001-B",
    "/digital-marketing-predictions-for-businesses-in-2026-what-to-prepare-for/": "LM-MEDIA-EDT-005-A",
    "/beginners-guide-to-growing-organic-traffic-with-seo-in-2026/": "LM-MEDIA-SEO-003-B",
    "/12-effective-ways-to-drive-more-organic-traffic-to-your-website/": "LM-MEDIA-EDT-003-A",
    "/how-to-increase-organic-traffic-to-your-website-in-2026-proven-strategies/": "LM-MEDIA-SEO-002-B",
    "/zero-click-searches-challenges-and-new-seo-opportunities/": "LM-MEDIA-SEO-003-A",
    "/zero-click-seo-strategy-how-to-win-search-visibility-even-without-clicks/": "LM-MEDIA-SEO-001-A",
    "/what-is-zero-click-seo-and-why-it-matters-for-your-business-in-2026/": "LM-MEDIA-SEO-002-A",
    "/complete-guide-to-types-of-online-ads-for-businesses-in-2026/": "LM-MEDIA-PPC-001-B",
    "/how-to-choose-the-best-type-of-online-ad-for-your-business-goals/": "LM-MEDIA-PPC-002-B",
    "/how-to-launch-a-successful-ppc-campaign-for-your-business-in-2026/": "LM-MEDIA-PPC-003-B",
    "/top-ppc-trends-businesses-should-know-in-2026/": "LM-MEDIA-HOME-014-A",
    "/ppc-mistakes-to-avoid-and-best-practices-for-high-roi/": "LM-MEDIA-PPC-004-B",
    "/online-ads-trends-every-business-should-watch-in-2026/": "LM-MEDIA-PPC-001-A",
    "/10-key-features-every-professional-business-website-must-have/": "LM-MEDIA-HOME-013-A",
    "/the-future-of-digital-marketing-in-2026-what-businesses-should-expect/": "LM-MEDIA-EDT-002-A",
    "/10-reasons-why-your-business-needs-an-seo-agency-in-2026/": "LM-MEDIA-HOME-010-A",
    "/seo-agency-vs-in-house-seo-which-is-better-for-your-business/": "LM-MEDIA-HOME-012-A",
    "/why-every-business-needs-a-professionally-built-website-in-2026/": "LM-MEDIA-WEB-HL-001-A",
    "/how-a-professionally-designed-website-improves-your-digital-marketing-results/": "LM-MEDIA-WEB-HL-002-A",
    "/how-digital-marketing-strategies-are-changing-in-2026/": "LM-MEDIA-EDT-001-A",
    "/why-a-professional-website-is-important-for-business-growth/": "LM-MEDIA-HOME-002-A",
    "/local-seo-how-small-businesses-can-rank-on-google-maps/": "LM-MEDIA-HOME-006-A",
    "/common-digital-marketing-mistakes-small-businesses-make/": "LM-MEDIA-HOME-008-A",
    "/what-is-seo-and-how-it-helps-businesses-grow-organically/": "LM-MEDIA-HOME-011-A",
    "/website-design-mistakes-that-reduce-conversions/": "LM-MEDIA-WEB-HL-011-A",
    "/seo-vs-google-ads-which-one-is-better-for-your-business/": "LM-MEDIA-EDT-004-A",
    "/how-digital-marketing-generates-quality-leads-for-businesses/": "LM-MEDIA-HOME-004-A",
    "/why-every-small-business-needs-digital-marketing-in-2026/": "LM-MEDIA-EDT-006-A",
}
BLOG_STOP_WORDS = {"a", "an", "and", "are", "best", "business", "businesses", "every", "for", "guide", "how", "in", "is", "it", "need", "needs", "of", "on", "one", "should", "that", "the", "to", "what", "which", "why", "with", "your", "2026"}
_BLOG_INDEX = None

def blog_artwork(route):
    asset_id = BLOG_ART.get(route)
    if asset_id:
        asset = next((a for a in CANDIDATES if a["id"] == asset_id), None)
        if asset:
            return asset
    return artwork(route)

def blog_category_label(cat_path, fallback=""):
    if cat_path in BLOG_CATEGORY_META:
        return BLOG_CATEGORY_META[cat_path][0]
    return fallback or "Insights"

def format_blog_date(iso_str, short=False):
    if not iso_str:
        return ("", "")
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        label = f"{dt.strftime('%b' if short else '%B')} {dt.day}, {dt.year}"
        return (dt.strftime("%Y-%m-%d"), label)
    except ValueError:
        return (iso_str[:10], iso_str[:10])

def slugify_heading(label, used):
    slug = re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-") or "section"
    base = f"sec-{slug[:60].rstrip('-')}"
    candidate = base
    n = 2
    while candidate in used:
        candidate = f"{base}-{n}"
        n += 1
    used.add(candidate)
    return candidate

def clean_blog_body(body_node, route):
    cleaned = clean_archive(body_node, route)
    for node in list(cleaned.find_all(string=lambda s: isinstance(s, Comment))):
        node.extract()
    for p in list(cleaned.select("p")):
        if not text(p):
            p.decompose()
    for container in cleaned.select("li, p"):
        while container.contents and getattr(container.contents[-1], "name", None) == "br":
            container.contents[-1].decompose()
        while container.contents and getattr(container.contents[0], "name", None) == "br":
            container.contents[0].decompose()
    for el in cleaned.find_all(True):
        el.attrs.pop("class", None)
    for a in cleaned.select("a[href]"):
        if a["href"].startswith("https://docs.google.com/forms/"):
            a["href"] = CONTACT
            a.attrs.pop("target", None)
            a.attrs.pop("rel", None)
    used_ids = set()
    toc = []
    for h2 in cleaned.select("h2"):
        label = text(h2)
        if not label:
            continue
        hid = slugify_heading(label, used_ids)
        h2["id"] = hid
        toc.append((hid, label))
    return cleaned.decode_contents(), toc

def extract_post_excerpt(old, body_soup):
    for p in body_soup.select("p"):
        t = text(p)
        if len(t) < 40:
            continue
        if len(p.contents) == 1 and getattr(p.contents[0], "name", None) == "strong":
            continue
        return t
    meta = old.select_one('meta[name="description"]')
    return meta["content"].strip() if meta and meta.get("content") else ""

def blog_post_summary(route):
    old = archived(route)
    title = old_h1(old) or text(old.title)
    pub = old.select_one('meta[property="article:published_time"]')
    pub_iso = pub["content"] if pub and pub.get("content") else ""
    date_iso, date_long = format_blog_date(pub_iso, short=False)
    _, date_short = format_blog_date(pub_iso, short=True)
    bc = old.select_one(".pxl-breadcrumb")
    cats = []
    if bc:
        cats = [(remap(a["href"], None, route), text(a)) for a in bc.select("a[href]") if "/category/" in a["href"]]
    if not cats:
        cats = [(remap(a["href"], None, route), text(a)) for a in old.select('a[href*="/category/"]')]
    cat_path, raw_cat = cats[0] if cats else ("/category/uncategorized/", "Growth Guides")
    cat_name = blog_category_label(cat_path, raw_cat)
    article = old.select_one("article.pxl-item-single-post")
    body = article.select_one(".pxl-item--content") if article else old.select_one("#pxl-main")
    cleaned_body = clean_archive(body, route) if body else parse("")
    words = len(text(cleaned_body).split())
    read_min = max(1, round(words / 200))
    excerpt = extract_post_excerpt(old, cleaned_body)
    tokens = {w for w in re.findall(r"[a-z0-9]+", (route + " " + title).lower()) if len(w) > 2 and w not in BLOG_STOP_WORDS}
    return {
        "route": route,
        "title": title,
        "pub_iso": pub_iso,
        "date_iso": date_iso,
        "date_long": date_long,
        "date_short": date_short,
        "cat_path": cat_path,
        "cat_name": cat_name,
        "read_min": read_min,
        "excerpt": excerpt,
        "asset": blog_artwork(route),
        "tokens": tokens,
    }

def blog_index():
    global _BLOG_INDEX
    if _BLOG_INDEX is None:
        _BLOG_INDEX = {r: blog_post_summary(r) for r, row in PAGES.items() if row["content_type"] == "blog_post"}
    return _BLOG_INDEX

def blog_card_html(post, eager=False, heading_tag="h2"):
    asset = post["asset"]
    media_cls = "is-illustration" if asset.get("alpha") else "is-photo"
    load_attr = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    date_html = f'<time datetime="{escape(post["date_iso"])}">{escape(post["date_short"])}</time>' if post["date_short"] else ""
    return (
        f'<article class="blog-card">'
        f'<div class="blog-card-media {media_cls}">'
        f'<img src="{media_url(asset)}" alt="{escape(asset["alt"])}" width="{asset["width"]}" height="{asset["height"]}" {load_attr} decoding="async">'
        f'</div>'
        f'<div class="blog-card-body">'
        f'<div class="blog-card-top"><span class="blog-pill">{escape(post["cat_name"])}</span><span class="blog-card-read">{post["read_min"]} min read</span></div>'
        f'<{heading_tag} class="blog-card-title"><a class="blog-card-link" href="{escape(post["route"])}">{escape(post["title"])}</a></{heading_tag}>'
        f'<p class="blog-card-excerpt">{escape(post["excerpt"])}</p>'
        f'<div class="blog-card-foot">{date_html}<span class="blog-card-cta" aria-hidden="true">Read article &rarr;</span></div>'
        f'</div>'
        f'</article>'
    )

def blog_related_posts(route, count=3):
    idx = blog_index()
    current = idx[route]
    scored = []
    for other_route, post in idx.items():
        if other_route == route:
            continue
        same_cat = 1 if post["cat_path"] == current["cat_path"] else 0
        overlap = len(post["tokens"] & current["tokens"])
        scored.append((same_cat, overlap, post["pub_iso"], other_route, post))
    scored.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
    return [item[4] for item in scored[:count]]

def blog_cta_html(heading="Ready to put this strategy into practice?", body="Talk to our team about SEO, paid search, or a faster website built to convert.", container_cls="blog-post-container"):
    wrap_cls = f"wrap {container_cls} blog-cta-wrap" if container_cls else "wrap blog-cta-wrap"
    return (
        f'<section class="{wrap_cls}" aria-labelledby="blog-cta-title">'
        f'<div class="blog-cta">'
        f'<div class="blog-cta-copy">'
        f'<p class="mono">Work with LogarithmMedia</p>'
        f'<h2 id="blog-cta-title">{escape(heading)}</h2>'
        f'<p>{escape(body)}</p>'
        f'</div>'
        f'<div class="blog-cta-actions">'
        f'<a class="lm-btn primary" href="{CONTACT}">Request a free consultation &rarr;</a>'
        f'<a class="lm-btn secondary" href="/services-2/">Explore our services</a>'
        f'</div>'
        f'</div>'
        f'</section>'
    )

def blog_filter_bar(active_path):
    idx = blog_index()
    total = len(idx)
    counts = {}
    for post in idx.values():
        counts[post["cat_path"]] = counts.get(post["cat_path"], 0) + 1
    items = [("/author/admin/", "All insights", total)]
    for cat_path, (cat_name, _) in BLOG_CATEGORY_META.items():
        if cat_path in PAGES and counts.get(cat_path, 0):
            items.append((cat_path, cat_name, counts[cat_path]))
    pills = []
    for href, label, count in items:
        current = ' aria-current="page"' if href == active_path else ""
        pills.append(f'<li><a class="blog-filter-link" href="{escape(href)}"{current}><span>{escape(label)}</span><span class="blog-filter-count">{count}</span></a></li>')
    return f'<nav class="blog-filter-nav" aria-label="Filter insights by topic"><ul class="blog-filter-list">{"".join(pills)}</ul></nav>'

def blog_archive(old, route):
    idx = blog_index()
    kind = PAGES[route]["content_type"]
    is_author = kind in ("author_archive", "author_archive_paged")
    page_match = re.search(r"/page/(\d+)/$", route)
    page_num = int(page_match.group(1)) if page_match else 1
    base_route = re.sub(r"page/\d+/$", "", route)
    pages_list = [base_route]
    n = 2
    while f"{base_route}page/{n}/" in PAGES:
        pages_list.append(f"{base_route}page/{n}/")
        n += 1
    total_pages = len(pages_list)

    main = old.select_one("#pxl-content-main") or old.select_one("#pxl-main")
    post_routes = []
    if main:
        for art in main.select("article"):
            link = art.select_one("h2 a[href], h3 a[href], .pxl-item--title a[href], a[href]")
            if not link:
                continue
            target = remap(link["href"], None, route)
            if target in idx and target not in post_routes:
                post_routes.append(target)

    if is_author:
        heading = "Insights"
        intro = "Practical guides on SEO, paid search, website design, and digital growth — written by the LogarithmMedia team."
        crumbs = [('Home', '/'), ('Insights', '/author/admin/' if page_num > 1 else None)]
        if page_num > 1:
            crumbs.append((f'Page {page_num}', None))
        active_filter = "/author/admin/"
        total_in_scope = len(idx)
    else:
        heading, intro = BLOG_CATEGORY_META.get(base_route, (old_h1(old) or "Insights", "Articles and guides from the LogarithmMedia team."))
        crumbs = [('Home', '/'), ('Insights', '/author/admin/'), (heading, base_route if page_num > 1 else None)]
        if page_num > 1:
            crumbs.append((f'Page {page_num}', None))
        active_filter = base_route
        total_in_scope = sum(1 for p in idx.values() if p["cat_path"] == base_route)

    crumb_items = []
    for label, href in crumbs:
        if href:
            crumb_items.append(f'<li><a href="{escape(href)}">{escape(label)}</a></li>')
        else:
            crumb_items.append(f'<li aria-current="page">{escape(label)}</li>')
    breadcrumb_html = f'<nav class="blog-breadcrumb" aria-label="Breadcrumb"><ol>{"".join(crumb_items)}</ol></nav>'

    page_badge = f'<span class="blog-pill">Page {page_num} of {total_pages}</span>' if total_pages > 1 and page_num > 1 else ""
    eyebrow_label = "LogarithmMedia Insights" if is_author else f"Topic · {heading}"
    cards_html = "".join(blog_card_html(idx[r], eager=(i < 3)) for i, r in enumerate(post_routes))

    pagination_html = ""
    if total_pages > 1:
        nav_items = []
        if page_num > 1:
            nav_items.append(f'<li><a class="blog-page-link" href="{escape(pages_list[page_num - 2])}" rel="prev">&larr; Previous</a></li>')
        for i, target in enumerate(pages_list, start=1):
            cur = ' aria-current="page"' if i == page_num else ""
            nav_items.append(f'<li><a class="blog-page-link" href="{escape(target)}"{cur}>{i}</a></li>')
        if page_num < total_pages:
            nav_items.append(f'<li><a class="blog-page-link" href="{escape(pages_list[page_num])}" rel="next">Next &rarr;</a></li>')
        pagination_html = f'<nav class="blog-pagination" aria-label="Pagination"><ul class="blog-pagination-list">{"".join(nav_items)}</ul></nav>'

    showing_text = f"Showing {len(post_routes)} of {total_in_scope} articles" if total_pages > 1 else f"{len(post_routes)} articles"
    page_status = f"Page {page_num} of {total_pages}" if total_pages > 1 else "All articles shown"

    return (
        f'<main id="main" class="production-main blog-main" tabindex="-1">'
        f'<section class="blog-archive-hero">'
        f'<div class="wrap">'
        f'{breadcrumb_html}'
        f'<div class="blog-archive-head">'
        f'<div class="blog-archive-eyebrow"><span class="mono accent">{escape(eyebrow_label)}</span>{page_badge}</div>'
        f'<h1>{escape(heading)}</h1>'
        f'<p class="blog-archive-lead">{escape(intro)}</p>'
        f'</div>'
        f'{blog_filter_bar(active_filter)}'
        f'</div>'
        f'</section>'
        f'<section class="wrap blog-archive-section" aria-label="Articles">'
        f'<div class="blog-archive-meta-bar"><span>{escape(showing_text)}</span><span>{escape(page_status)}</span></div>'
        f'<div class="blog-grid">{cards_html}</div>'
        f'{pagination_html}'
        f'</section>'
        f'{blog_cta_html("Looking to grow search traffic, leads, or conversions?", "Start with a free growth consultation tailored to your website and marketing goals.", container_cls="")}'
        f'</main>'
    )

def blog(old, route):
    post = blog_index()[route]
    article = old.select_one("article.pxl-item-single-post")
    title = old_h1(old)
    if article:
        body = article.select_one(".pxl-item--content")
        if body is None:
            raise ValueError(f"No article content: {route}")
        body_html, toc_items = clean_blog_body(body, route)
    else:
        main = old.select_one("#pxl-main")
        if not main:
            raise ValueError(route)
        body_html, toc_items = clean_blog_body(main, route)

    breadcrumb_html = (
        f'<nav class="blog-breadcrumb" aria-label="Breadcrumb"><ol>'
        f'<li><a href="/">Home</a></li>'
        f'<li><a href="/author/admin/">Insights</a></li>'
        f'<li><a href="{escape(post["cat_path"])}">{escape(post["cat_name"])}</a></li>'
        f'</ol></nav>'
    )

    meta_parts = [f'<a class="blog-pill" href="{escape(post["cat_path"])}">{escape(post["cat_name"])}</a>']
    if post["date_long"]:
        meta_parts.append(f'<span class="blog-meta-item"><time datetime="{escape(post["date_iso"])}">{escape(post["date_long"])}</time></span>')
    meta_parts.append(f'<span class="blog-meta-sep" aria-hidden="true">&middot;</span><span class="blog-meta-item">{post["read_min"]} min read</span>')
    meta_html = f'<div class="blog-post-meta">{"".join(meta_parts)}</div>'

    asset = post["asset"]
    cover_cls = "is-illustration" if asset.get("alpha") else "is-photo"
    cover_html = (
        f'<figure class="blog-post-cover {cover_cls}">'
        f'<img src="{media_url(asset)}" alt="{escape(asset["alt"])}" width="{asset["width"]}" height="{asset["height"]}" loading="eager" fetchpriority="high" decoding="async">'
        f'</figure>'
    )

    toc_html = ""
    layout_cls = "blog-post-layout no-toc"
    if len(toc_items) >= 2:
        layout_cls = "blog-post-layout"
        toc_links = "".join(f'<li><a href="#{escape(hid)}">{escape(label)}</a></li>' for hid, label in toc_items)
        toc_html = (
            f'<aside class="blog-toc" data-blog-toc aria-label="Table of contents">'
            f'<details class="blog-toc-details" open>'
            f'<summary>On this page</summary>'
            f'<nav aria-label="Article sections"><ol class="blog-toc-list">{toc_links}</ol></nav>'
            f'</details>'
            f'</aside>'
        )

    related_cards = "".join(blog_card_html(p, eager=False, heading_tag="h3") for p in blog_related_posts(route, 3))
    related_html = (
        f'<section class="wrap blog-post-container blog-related" aria-labelledby="blog-related-title">'
        f'<div class="blog-related-head">'
        f'<div><p class="mono accent">Continue exploring</p><h2 id="blog-related-title">Keep reading</h2></div>'
        f'<a class="blog-related-all" href="/author/admin/">View all articles &rarr;</a>'
        f'</div>'
        f'<div class="blog-grid">{related_cards}</div>'
        f'</section>'
    )

    return (
        f'<main id="main" class="production-main blog-main" tabindex="-1">'
        f'<section class="blog-post-hero">'
        f'<div class="wrap blog-post-container">'
        f'<div class="blog-post-header">'
        f'{breadcrumb_html}'
        f'<h1>{escape(title)}</h1>'
        f'{meta_html}'
        f'</div>'
        f'{cover_html}'
        f'</div>'
        f'</section>'
        f'<div class="wrap blog-post-container {layout_cls}">'
        f'<article class="production-post blog-prose">{body_html}</article>'
        f'{toc_html}'
        f'</div>'
        f'{related_html}'
        f'{blog_cta_html()}'
        f'</main>'
    )
def form_html(form_id="contact-form"):
    # Adapt the approved Human Led homepage consultation form to native production submission.
    form = design_page("landingpages/homepage-variant-hl").select_one("form.lm-audit-form")
    form.attrs = {"id":form_id,"class":"lm-audit-form production-consultation","method":"post","action":"/api/contact","accept-charset":"UTF-8","aria-label":"Growth consultation form"}
    controls = form.select_one("[data-audit-controls]")
    controls.attrs.clear()
    for node in form.select(".lm-field-error,.lm-audit-status,.lm-hero-demo"):
        node.decompose()
    settings = {"name":("name",200),"email":("email",254),"phone":("tel",40),"website":("url",500)}
    for node in form.select("[data-audit-field]"):
        name = node["name"]
        autocomplete, limit = settings[name]
        field_id = form_id+"-"+name
        node.find_parent(class_="lm-field").label["for"] = field_id
        node["id"] = field_id
        node["autocomplete"] = autocomplete
        node["maxlength"] = str(limit)
        if name == "website":
            node["placeholder"] = "https://yourwebsite.com"
        node.attrs.pop("data-audit-field",None)
    for option in form.select("input[name=service]"):
        option["value"] = text(option.parent)
    controls.insert(-1,parse('<div class="production-trap" aria-hidden="true"><label>Company website<input name="company_url" tabindex="-1" autocomplete="off"></label></div>'))
    form.select_one(".actions").append(parse('<p class="lm-audit-note production-privacy">By submitting, you agree to our <a href="/privacy-cookie-policy/">Privacy &amp; Cookie Policy</a>.</p>'))
    return str(form)

CONTACT_PHONE = "+919667819241"
WHATSAPP_URL = "https://wa.me/919667819241?text=" + quote("Hi LogarithmMedia, I'd like to discuss a project.")
def contact_fab():
    # Sitewide quick contact (LM-COMP-009): call in the same tab, WhatsApp in a new one.
    phone = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.8 19.8 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.12 4.18 2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z"/></svg>'
    whatsapp = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M17.47 14.38c-.3-.15-1.76-.87-2.03-.97-.27-.1-.47-.15-.67.15-.2.3-.77.97-.94 1.16-.17.2-.35.22-.64.07-.3-.15-1.26-.46-2.39-1.47-.88-.79-1.48-1.76-1.65-2.06-.17-.3-.02-.46.13-.61.13-.13.3-.35.45-.52.15-.17.2-.3.3-.5.1-.2.05-.37-.03-.52-.07-.15-.67-1.61-.92-2.2-.24-.58-.49-.5-.67-.51h-.57c-.2 0-.52.07-.79.37-.27.3-1.04 1.02-1.04 2.48 0 1.46 1.07 2.88 1.21 3.07.15.2 2.1 3.2 5.08 4.49.71.31 1.26.49 1.7.63.71.22 1.36.19 1.87.12.57-.09 1.76-.72 2-1.41.25-.7.25-1.29.18-1.41-.08-.13-.27-.2-.57-.35m-5.42 7.4h-.01a9.87 9.87 0 0 1-5.03-1.38l-.36-.21-3.74.98 1-3.65-.24-.37a9.86 9.86 0 0 1-1.51-5.26c0-5.45 4.44-9.88 9.89-9.88 2.64 0 5.12 1.03 6.99 2.9a9.82 9.82 0 0 1 2.89 6.99c0 5.45-4.44 9.88-9.89 9.88m8.41-18.3A11.82 11.82 0 0 0 12.05 0C5.5 0 .16 5.34.16 11.89c0 2.1.55 4.14 1.59 5.95L.06 24l6.3-1.65a11.88 11.88 0 0 0 5.68 1.45h.01c6.55 0 11.89-5.34 11.89-11.89a11.82 11.82 0 0 0-3.48-8.41z"/></svg>'
    return ('<aside class="lm-contact-fab" aria-label="Quick contact" data-contact-fab>'
        f'<a class="lm-contact-fab-btn lm-contact-fab-call" href="tel:{CONTACT_PHONE}">{phone}<span class="lm-contact-fab-label">Call us</span></a>'
        f'<a class="lm-contact-fab-btn lm-contact-fab-wa" href="{escape(WHATSAPP_URL)}" target="_blank" rel="noopener noreferrer">{whatsapp}'
        '<span class="lm-contact-fab-label"><span class="lm-contact-fab-long">Chat on </span>WhatsApp</span><span class="lm-contact-fab-new"> (opens in a new tab)</span></a>'
        '</aside>')
def contact_dialog():
    return '<dialog class="production-contact-dialog" id="contact-dialog" aria-labelledby="contact-dialog-title"><div class="production-dialog-head"><div><h2 id="contact-dialog-title">Let’s talk <strong>business.</strong></h2><p>Tell us what you want to achieve.</p></div><button type="button" class="lm-btn secondary icon production-dialog-close" data-contact-close commandfor="contact-dialog" command="close" aria-label="Close consultation form" autofocus><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg></button></div>'+form_html("contact-dialog-form")+'</dialog>'

CONSULTATION_ART = {
    "/": "LM-MEDIA-HOME-003-A",
    "/digital-marketing/": "LM-MEDIA-HOME-010-A",
    "/services-2/": "LM-MEDIA-HOME-012-A",
    "/ecommerce-webdesign/": "LM-MEDIA-ECOM-HUM-003-A",
    "/web-development-landing-uae/": "LM-MEDIA-WEB-HL-002-A",
    "/web-development/": "LM-MEDIA-WEB-HL-030-A",
    "/service/web-design-development/": "LM-MEDIA-WEB-HL-027-A",
    "/service/e-commerce/": "LM-MEDIA-ECOM-HUM-008-A",
    "/service/content-marketing/": "LM-MEDIA-CNT-001-B",
    "/service/email-marketing/": "LM-MEDIA-EML-001-C",
    "/service/market-research/": "LM-MEDIA-MR-004-B",
    "/service/pay-per-click-ppc-advertising/": "LM-MEDIA-PPC-003-B",
    "/service/search-engine-marketing/": "LM-MEDIA-SEM-001-B",
    "/service/search-engine-optimization-seo/": "LM-MEDIA-SEO-002-B",
    "/service/social-media-marketing/": "LM-MEDIA-SMM-003-B",
}


def consultation_section(route):
    grid = consultation_grid()
    asset = next(a for a in CANDIDATES if Path(a["path"]).name.startswith(CONSULTATION_ART[route] + "-"))
    img = grid.select_one(".production-contact-intro img")
    img.attrs.update(src=media_url(asset), alt=asset["alt"], width=asset["width"], height=asset["height"], loading="lazy")
    img.attrs.pop("fetchpriority", None)
    return '<section class="wrap production-contact-section production-landing-consultation" id="contact" aria-label="Free growth consultation">'+str(grid)+'</section>'


def consultation_grid():
    source = "landingpages/homepage-variant-hl"
    section = design_page(source).select_one(".hl-contact-grid")
    rewrite_assets(section, source)
    intro = section.find(recursive=False)
    intro.attrs = {"class": "production-contact-intro"}
    panel = section.select_one(".lm-home-hero-audit")
    panel.attrs = {"class": "panel production-contact-panel", "aria-labelledby": "lead-form"}
    eyebrow = panel.select_one(".lm-home-hero-audit-copy .mono")
    if eyebrow:
        eyebrow.string = "FREE GROWTH CONSULTATION"
    panel.select_one("form").replace_with(parse(form_html()).form)
    panel.select_one("[data-audit-unavailable]").decompose()
    section["class"] = ["production-contact-grid"]
    return section


def contact(old,route):
    section = consultation_grid()
    intro = section.select_one(".production-contact-intro")
    heading = old_h1(old)
    intro.select_one(".mono").replace_with(parse(f'<h1 class="mono accent">{escape(heading)}</h1>').h1)
    intro.img.attrs.pop("loading",None)
    intro.img["fetchpriority"] = "high"
    details = (
        '<section class="wrap production-contact-channels" aria-labelledby="contact-channels">'
        '<div class="section-head"><div><p class="mono accent">DIRECT CHANNELS</p>'
        '<h2 id="contact-channels">Other ways to <strong>reach us.</strong></h2></div>'
        '<p>Prefer email, phone, or an in-person conversation in New Delhi? Reach our team directly.</p></div>'
        '<div class="production-contact-channels-grid">'
        '<div class="panel"><p class="mono accent">EMAIL</p><h3>Email us</h3><p><a href="mailto:contact@logarithmmedia.com">contact@logarithmmedia.com</a></p></div>'
        '<div class="panel"><p class="mono accent">PHONE</p><h3>Call us</h3><p><a href="tel:+919667819241">+91 9667819241</a><br><a href="tel:+911142147364">+91 11 42147364</a></p></div>'
        '<div class="panel"><p class="mono accent">OFFICE</p><h3>Visit our office</h3><address>133 Westend Marg,<br>New Delhi 110030</address></div>'
        '</div></section>'
    )
    return '<main id="main" class="production-main production-contact-page" tabindex="-1"><section class="wrap production-contact-section">'+str(section)+'</section>'+details+'</main>'
def landing(old,route,source):
    d = design_page(source)
    rewrite_assets(d,source)
    # Any landing hero built with the shared slider markup gets its component, even if the design head omits it.
    if d.select_one("[data-hero-slider]") and d.head:
        linked = {n.get("href") or n.get("src") for n in d.head.select("link[href],script[src]")}
        for tag in (f'<link rel="stylesheet" href="{ASSETS}components/hero-slider.css">', f'<script defer src="{ASSETS}components/hero-slider.js"></script>'):
            node = parse(tag).find(True)
            if (node.get("href") or node.get("src")) not in linked: d.head.append(node)
    main = d.main
    if not main: raise ValueError(source)
    for existing in main.select(".hl-contact"):
        existing.decompose()
    for f in main.select("form"):
        f.replace_with(parse(f'<a class="lm-btn primary large" href="{CONTACT}">Open contact form →</a>').a)
    for node in main.select("fieldset[disabled]"): node.decompose()
    for node in main.select("[data-audit-status],.lm-audit-status"): node.decompose()
    for node in main.select("noscript"): node.decompose()
    for link in main.select(".lm-faq-action > a"):
        button = _dialog_button(link.decode_contents(), cls=" ".join(link["class"]))
        link.replace_with(parse(button).button)
    rewrite_links(main,source,route)
    # A design can ask for the featured portfolio cards (e.g. the About page) so they always match the project data.
    for slot in main.select("[data-portfolio-featured]"):
        del slot["data-portfolio-featured"]
        slot.clear()
        for project in (p for p in PORTFOLIO if p.get("featured")):
            slot.append(parse(portfolio_card(project)))
    # JSON visual selection scripts can live after main in the source.
    for node in d.body.select("script[type='application/json']"):
        if not node.find_parent("main"): main.append(node.extract())
    h = text(main.h1)
    if old_h1(old) and h != old_h1(old): REPORT.append(("approved_design_heading",route,old_h1(old)+" -> "+h))
    return document(route,old,str(main),d," ".join(d.body.get("class",[]))+" production-page")
# Release cleanup for the two archive-rendered service landing pages: remove unverifiable outcome
# promises, align cancellation wording with /refund-cancellation-policy/ and drop hollow widgets.
ARCHIVE_LANDING_TEXT = {
    "10X ROI Marketing Plans Built Just for You": "Marketing Plans Built Just for You",
    "Real leads, real growth, guaranteed strategies": "Lead-focused, transparent growth strategies",
    "Faster websites = better UX and SEO. We fine-tune performance to ensure your site loads in under 3 seconds - and Google rewards you with better visibility.": "Faster websites support a better user experience and SEO. We fine-tune performance so pages load quickly on every device.",
    "1 Year Hosting + Domain Inluded": "1 Year Hosting + Domain included",
}
def archive_landing(body, route):
    soup = parse(body)
    for comment in soup.find_all(string=lambda node: isinstance(node, Comment)):
        comment.extract()
    for node in soup.find_all(string=True):
        value = node.strip()
        if value in ARCHIVE_LANDING_TEXT:
            node.replace_with(ARCHIVE_LANDING_TEXT[value])
        elif value == "Cancel Anytime" and node.find_parent("li"):
            node.find_parent("li").decompose()
        elif value.startswith("No. Our services are flexible and billed monthly."):
            answer = node.parent
            answer.clear()
            answer.append(parse('No. Our services are billed monthly with no long-term contract. You can upgrade or pause your plan, and cancellations need written notice at least 15 days in advance, as set out in our <a href="/refund-cancellation-policy/">Refund &amp; Cancellation Policy</a>.'))
    for widget in soup.select(".calendly-inline-widget"):
        widget.replace_with(parse(f'<p class="production-archive-cta"><a class="lm-btn primary" href="{CONTACT}">Book a free consultation <span aria-hidden="true">→</span></a></p>').p)
    for price in soup.select(".pxl-price"):
        if not text(price): price.decompose()
    for link in soup.select('a[href^="tel:"]'):
        number = link["href"][4:]
        if re.fullmatch(r"\d{10}", number): link["href"] = "tel:+91" + number
    for link in soup.select('a[target="_blank"]'):
        rel = set(link.get("rel", [])) | {"noopener"}
        link["rel"] = sorted(rel)
    for node in soup.select("h1,h2,h3,h4,h5,h6,p,li"):
        if not text(node) and not node.select("img,svg,iframe,input,a,button"): node.decompose()
    for section in soup.select("section"):
        if not text(section) and not section.select("img,svg,iframe,a,button,form"): section.decompose()
    return str(soup)
def destination(route):
    return OUT / (route.strip("/") if route.endswith(".html") else route.strip("/") + "/index.html" if route != "/" else "index.html")
def legacy_media():
    patterns = [
        ("untitled-design3", "LM-MEDIA-BRD-003-A"),
        ("cropped-untitled-design5", "LM-MEDIA-BRD-004-A"),
        ("logarithm-media4", "LM-MEDIA-BRD-001-A"),
        ("logarithm-media5", "LM-MEDIA-BRD-002-A"),
        ("logarithm-media7", "LM-MEDIA-BRD-001-A"),
        ("case-study-ppc", "LM-MEDIA-PRT-001-A"),
        ("case-study-smm", "LM-MEDIA-PRT-002-A"),
        ("logarithmmedia-s-seo-services", "LM-MEDIA-SEO-001-B"),
        ("web-design-and-dev", "LM-MEDIA-WEB-HL-001-A"),
        ("e-commerce", "LM-MEDIA-ECOM-HUM-001-A"),
        ("market-research", "LM-MEDIA-MR-001-B"),
        ("contact0", "LM-MEDIA-HOME-003-A"),
        ("ellipse-about", "LM-MEDIA-EDT-001-A"),
    ]
    exact = {
        "/wp-content/uploads/2025/06/1.png":"LM-MEDIA-HOME-001-A",
        "/wp-content/uploads/2025/06/2.png":"LM-MEDIA-WEB-HL-001-A",
        "/wp-content/uploads/2023/07/1-800x500.png":"LM-MEDIA-WRK-003-A",
        "/wp-content/uploads/2023/07/1.png":"LM-MEDIA-WRK-003-A",
        "/wp-content/uploads/2023/06/19.png":"LM-MEDIA-HOME-001-A",
    }
    for item in csv.DictReader((ARCHIVE/"media-manifest.csv").open(encoding="utf-8-sig")):
        url = urlsplit(item["original_url"])
        if url.netloc not in ("logarithmmedia.com","www.logarithmmedia.com"): continue
        name = posixpath.basename(url.path).lower()
        key = exact.get(url.path) or next((code for term,code in patterns if term in name),None)
        if not key:
            match = re.match(r"^(seo|ppc|smm|sem|email|cm)(?:[-.]|$)",name)
            if match: key = {"seo":"LM-MEDIA-SEO-001-A","ppc":"LM-MEDIA-PPC-001-A","smm":"LM-MEDIA-SMM-001-B","sem":"LM-MEDIA-SEM-001-B","email":"LM-MEDIA-EML-001-A","cm":"LM-MEDIA-CNT-001-B"}[match[1]]
        if key:
            asset = next(a for a in CANDIDATES if a["id"]==key)
            REDIRECTS[url.path] = media_url(asset)
        else: REPORT.append(("unmatched_legacy_media",url.path,item["kind"]))
    # Keep every original metadata URL reachable via its approved modern equivalent.
    for route in PAGES:
        old = archived(route)
        for tag in old.select('head meta, head script[type="application/ld+json"]'):
            for url in re.findall(r'https?://(?:www\.)?logarithmmedia\.com/wp-content/[^"\s<]+',str(tag)):
                path = urlsplit(url).path
                if path not in REDIRECTS:
                    REDIRECTS[path] = media_url(artwork(route))
                    REPORT.append(("legacy_metadata_image_redirect",path,REDIRECTS[path]))

LEGAL_SUBTITLES = {
    "/privacy-cookie-policy/": "How LogarithmMedia collects, uses, shares, and protects your personal information.",
    "/terms-of-service/": "Terms governing access to and use of LogarithmMedia’s website and digital marketing services.",
    "/refund-cancellation-policy/": "Terms governing service cancellations, pre-paid engagements, and refund eligibility reviews.",
}


def _linkify_email(raw):
    escaped = escape(raw)
    return escaped.replace("contact@logarithmmedia.com", '<a href="mailto:contact@logarithmmedia.com">contact@logarithmmedia.com</a>')


def legal_page(old, route):
    title = old_h1(old)
    frag = parse(old_body(old, route))
    editor = frag.select_one(".elementor-widget-text-editor") or frag
    updated = "23 June 2025"
    sections = []
    current = {"heading": None, "blocks": []}
    for child in editor.children:
        if getattr(child, "name", None) is None:
            continue
        txt = text(child)
        if not txt or child.name == "hr" or (child.name == "div" and child.find("hr")):
            continue
        if child.name == "p" and txt.lower().startswith("last updated:"):
            cleaned_date = re.sub(r"(?i)^last updated:\s*", "", txt).strip("[] ")
            if cleaned_date:
                updated = cleaned_date.replace("/", " ")
            continue
        if child.name == "p" and txt in (title, "Terms of Service", "Refund & Cancellation Policy"):
            continue
        if child.name == "p" and "Contact Information" in txt and "133 Westend Marg" in txt.replace("westend", "Westend"):
            continue
        if child.name == "h2":
            if current["heading"] or current["blocks"]:
                sections.append(current)
            current = {"heading": txt, "blocks": []}
            continue
        current["blocks"].append(child)
    if current["heading"] or current["blocks"]:
        sections.append(current)

    def render_blocks(blocks):
        out = []
        list_items = []
        list_nums = []

        def flush_list():
            nonlocal list_items, list_nums
            if not list_items:
                return
            ordered = list_nums and list_nums[0] == 1 and list_nums == list(range(1, len(list_nums) + 1))
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{_linkify_email(item)}</li>" for item in list_items) + f"</{tag}>")
            list_items = []
            list_nums = []

        for node in blocks:
            txt = text(node)
            if not txt:
                continue
            if node.name == "p":
                if re.match(r"^\d+\.\d+\.\s+", txt):
                    flush_list()
                    out.append(f"<h3>{escape(txt.rstrip(':'))}</h3>")
                    continue
                if txt == "Types we use:":
                    flush_list()
                    out.append("<h3>Types we use</h3>")
                    continue
                if txt.startswith("When you contact us, fill out a form"):
                    flush_list()
                    out.append("<p>When you contact us, fill out a form, or use our services, we may collect:</p>")
                    continue
                if txt.startswith("We may collect:"):
                    flush_list()
                    spans = [text(sp) for sp in node.select("span") if text(sp)]
                    list_items.extend(spans)
                    continue
                if node.find_all("span") and all(c.name == "span" or not str(c).strip() for c in node.children) and len(node.select("span")) >= 2 and not re.match(r"^\d+\.", txt):
                    list_items.extend(text(sp) for sp in node.select("span") if text(sp))
                    continue
                m = re.match(r"^(\d+)\.\s*(.+)$", txt)
                if m:
                    num, body_txt = int(m.group(1)), m.group(2).strip()
                    body_txt = body_txt.replace("Contac@logarithmmedia.com", "contact@logarithmmedia.com")
                    is_para = body_txt.endswith(":") or ". " in body_txt or body_txt.startswith(("We ", "Approval ", "Contact us ", "Cancellations "))
                    if is_para:
                        flush_list()
                        out.append(f"<p>{_linkify_email(body_txt)}</p>")
                    else:
                        list_items.append(body_txt)
                        list_nums.append(num)
                    continue
                flush_list()
                # Preserve inline links (e.g., Your Online Choices) and bold lead-ins.
                clean_p = parse(str(node))
                for bad in clean_p.select("[style],[class]"):
                    bad.attrs.pop("style", None)
                    bad.attrs.pop("class", None)
                for link in clean_p.select("a[href='http://www.youronlinechoices.com']"):
                    link["href"] = "https://www.youronlinechoices.com/"
                out.append(str(clean_p.p))
            else:
                flush_list()
                out.append(str(node))
        flush_list()
        return "".join(out)

    toc_links = []
    body_parts = []
    sec_num = 0
    for sec in sections:
        html_blocks = render_blocks(sec["blocks"])
        if sec["heading"]:
            sec_num += 1
            sec_id = f"section-{sec_num}"
            toc_links.append(f'<li><a href="#{sec_id}">{escape(sec["heading"])}</a></li>')
            body_parts.append(f'<section class="production-legal-section" id="{sec_id}"><h2>{escape(sec["heading"])}</h2>{html_blocks}</section>')
        elif html_blocks:
            body_parts.append(f'<div class="production-legal-intro">{html_blocks}</div>')

    contact_card = (
        '<section class="panel production-legal-contact" id="contact-information">'
        '<p class="mono accent">CONTACT INFORMATION</p>'
        '<h2>Questions about this policy?</h2>'
        '<p>LogarithmMedia · 133 Westend Marg, New Delhi 110030</p>'
        '<p class="production-legal-links">'
        '<a href="mailto:contact@logarithmmedia.com">contact@logarithmmedia.com</a>'
        ' · <a href="tel:+919667819241">+91 9667819241</a>'
        '</p></section>'
    )
    toc_links.append('<li><a href="#contact-information">Contact Information</a></li>')
    toc_html = '<nav class="panel production-legal-toc" aria-label="On this page"><p class="mono accent">CONTENTS</p><ul>' + "".join(toc_links) + '</ul></nav>'
    main_html = f'<div class="production-legal-grid"><div class="production-legal">{"".join(body_parts)}{contact_card}</div>{toc_html}</div>'
    return document(route, old, wrap_content(title, main_html, route, eyebrow=f"LEGAL · UPDATED {updated.upper()}", subtitle=LEGAL_SUBTITLES[route], layout_class="production-legal-layout"))


# Portfolio: one JSON file per project in src/content/portfolio renders the Work hub cards, the
# case-category views and every project detail page from the templates below.
PORTFOLIO_DIR = ROOT / "src/content/portfolio"
PORTFOLIO_SERVICES = {
    "seo": "SEO",
    "ppc": "Google Ads & PPC",
    "social": "Social media",
    "youtube": "YouTube",
    "web": "Web development",
    "ecommerce": "E-commerce",
    "proposals": "Proposals & presentations",
}
PORTFOLIO_SERVICE_ROUTES = {
    "seo": "/service/search-engine-optimization-seo/",
    "ppc": "/service/pay-per-click-ppc-advertising/",
    "social": "/service/social-media-marketing/",
    "web": "/service/web-design-development/",
    "ecommerce": "/service/e-commerce/",
}
# Values of the shared consultation form's service checkboxes (see server.SERVICES).
PORTFOLIO_CONTACT_SERVICES = {"seo": "SEO", "ppc": "Google Ads", "social": "Social media", "youtube": "Social media", "web": "Web development", "ecommerce": "E-commerce"}
PORTFOLIO_SECTORS = {"technology": "Technology services", "retail": "Retail", "manufacturing": "Manufacturing", "media": "Media & entertainment"}
PORTFOLIO_CATEGORIES = {
    "/case-category/advertisement/": ("ppc", "Paid search and Google Ads projects. This is the Work page, filtered to Google Ads & PPC."),
    "/case-category/smm/": ("social", "Social media marketing projects. This is the Work page, filtered to social media."),
}
PORTFOLIO = sorted((json.loads(p.read_text(encoding="utf-8")) for p in PORTFOLIO_DIR.glob("*.json")), key=lambda p: p["order"])
PORTFOLIO_BY_ROUTE = {p["route"]: p for p in PORTFOLIO}
PORTFOLIO_NEW = {p["route"]: p for p in PORTFOLIO if not p.get("archive_route")}
PORTFOLIO_ROUTES = {"/case-studies/", *PORTFOLIO_CATEGORIES, *PORTFOLIO_BY_ROUTE}
# Card summaries reused by other landing pages: (eyebrow, one-line outcome, timeline · service).
CASE_SUMMARIES = {p["route"]: (f'{p["client"]} · {p["location"]}', p["outcome"], " · ".join(filter(None, (p.get("timeline"), PORTFOLIO_SERVICES[p["services"][0]])))) for p in PORTFOLIO}


def portfolio_asset(image):
    return next(a for a in CANDIDATES if a["id"] == image["id"])


def portfolio_head(project):
    """Archive-equivalent <head> for project pages that never existed on the old site."""
    seo = project["seo"]
    url = BASE + project["route"]
    asset = portfolio_asset(project["images"][0])
    image = BASE + media_url(asset)
    schema = {
        "@context": "https://schema.org",
        "@type": "CreativeWork",
        "@id": url + "#project",
        "name": project["title"],
        "headline": project["title"],
        "description": seo["description"],
        "url": url,
        "image": image,
        "inLanguage": "en-IN",
        "genre": [PORTFOLIO_SERVICES[s] for s in project["services"]],
        "creator": {"@type": "Organization", "name": "LogarithmMedia", "url": BASE + "/"},
        "about": {"@type": "Organization", "name": project["client"], **({"url": project["link"]["href"]} if project.get("link") else {})},
        "isPartOf": {"@type": "CollectionPage", "name": "Case Studies", "url": BASE + "/case-studies/"},
    }
    metas = [
        ("name", "description", seo["description"]),
        ("name", "robots", "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1"),
        ("property", "og:locale", "en_US"),
        ("property", "og:type", "article"),
        ("property", "og:title", seo["title"]),
        ("property", "og:description", seo["description"]),
        ("property", "og:url", url),
        ("property", "og:site_name", "LogarithmMedia"),
        ("property", "og:image", image),
        ("property", "og:image:width", str(asset["width"])),
        ("property", "og:image:height", str(asset["height"])),
        ("property", "og:image:type", "image/webp"),
        ("name", "twitter:card", "summary_large_image"),
        ("name", "twitter:site", "@Logarithmmedia"),
    ]
    tags = "".join(f'<meta {kind}="{escape(key)}" content="{escape(value)}">' for kind, key, value in metas)
    return (f'<html><head><title>{escape(seo["title"])}</title>{tags}'
            f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script></head>'
            f'<body><h1>{escape(project["title"])}</h1></body></html>')


def portfolio_dialog_button(label, project=None, cls="lm-btn primary"):
    services = ",".join(dict.fromkeys(PORTFOLIO_CONTACT_SERVICES[s] for s in (project or {}).get("services", []) if s in PORTFOLIO_CONTACT_SERVICES))
    return _dialog_button(label, cls=cls, services=services)


def portfolio_external(project, cls="lm-btn secondary"):
    link = project.get("link")
    if not link:
        return ""
    return (f'<a class="{cls}" href="{escape(link["href"])}" target="_blank" rel="nofollow noopener noreferrer">'
            f'{escape(link["label"])}<span class="pf-sr"> (opens in a new tab)</span> <span aria-hidden="true">&#8599;</span></a>')


def portfolio_card(project, heading="h3", hidden=False, eager=False):
    asset = portfolio_asset(project["images"][0])
    loading = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    tags = "".join(f"<li>{escape(PORTFOLIO_SERVICES[s])}</li>" for s in project["services"])
    attrs = (f' data-pf-item data-service="{escape(" ".join(project["services"]))}" data-sector="{escape(project["sector"])}"'
             f' data-order="{project["order"]}" data-name="{escape(project["client"].lower())}"')
    return (
        f'<li class="pf-item"{attrs}{" hidden" if hidden else ""}><article class="pf-card">'
        f'<div class="pf-card-media"><img src="{media_url(asset)}" alt="{escape(asset["alt"])}" width="{asset["width"]}" height="{asset["height"]}" {loading} decoding="async"></div>'
        f'<div class="pf-card-body">'
        f'<p class="pf-card-meta"><span class="pf-pill">{escape(project["type"])}</span><span>{escape(project["industry"])}</span></p>'
        f'<{heading} class="pf-card-title"><a class="pf-card-link" href="{escape(project["route"])}">{escape(project["client"])}</a></{heading}>'
        f'<p class="pf-card-outcome">{escape(project["outcome"])}</p>'
        f'<ul class="pf-tags" aria-label="Services">{tags}</ul>'
        f'<span class="pf-card-cta" aria-hidden="true">View project &rarr;</span>'
        f'</div></article></li>'
    )


def portfolio_count_text(shown, total, label=""):
    noun = "project" if total == 1 else "projects"
    return f'Showing <strong>{shown}</strong> of {total} {noun}' + (f' in {escape(label)}' if label else "")


def portfolio_listing(preset=""):
    """Filterable, sortable card grid. Without JavaScript every card (or the preset view) stays visible."""
    total = len(PORTFOLIO)

    def chips(kind, options, counts, label, active):
        buttons = [f'<button type="button" class="pf-chip" data-pf-filter="{kind}" data-pf-value="" aria-pressed="{"false" if active else "true"}">All<span class="pf-chip-count" aria-hidden="true">{total}</span></button>']
        for key, name in options.items():
            if counts.get(key):
                buttons.append(f'<button type="button" class="pf-chip" data-pf-filter="{kind}" data-pf-value="{key}" aria-pressed="{"true" if active == key else "false"}">{escape(name)}<span class="pf-chip-count" aria-hidden="true">{counts[key]}</span></button>')
        return (f'<div class="pf-filter" role="group" aria-labelledby="pf-filter-{kind}"><p class="mono pf-filter-label" id="pf-filter-{kind}">{label}</p>'
                f'<div class="pf-chips">{"".join(buttons)}</div></div>')

    service_counts = {k: sum(k in p["services"] for p in PORTFOLIO) for k in PORTFOLIO_SERVICES}
    sector_counts = {k: sum(p["sector"] == k for p in PORTFOLIO) for k in PORTFOLIO_SECTORS}
    shown = [p for p in PORTFOLIO if not preset or preset in p["services"]]
    toolbar = (
        '<div class="pf-toolbar" data-pf-toolbar hidden>'
        + chips("service", PORTFOLIO_SERVICES, service_counts, "Service", preset)
        + chips("sector", PORTFOLIO_SECTORS, sector_counts, "Industry", "")
        + '<div class="pf-sort"><label class="mono pf-filter-label" for="pf-sort">Sort by</label>'
          '<select class="lm-select" id="pf-sort" data-pf-sort><option value="featured">Featured</option><option value="az">Client A–Z</option></select></div>'
        + '</div>'
    )
    status_label = PORTFOLIO_SERVICES[preset] if preset else ""
    status = (f'<div class="pf-status"><p class="pf-count" data-pf-count role="status">{portfolio_count_text(len(shown), total, status_label)}</p>'
              f'<button type="button" class="lm-btn link pf-reset" data-pf-reset hidden>Show all projects</button>'
              + ('' if not preset else '<noscript><a class="lm-btn link" href="/case-studies/">Show all projects</a></noscript>') + '</div>')
    cards = "".join(portfolio_card(p, hidden=bool(preset) and p not in shown, eager=i == 0) for i, p in enumerate(PORTFOLIO))
    empty = '<p class="pf-empty" data-pf-empty hidden>No projects match these filters yet. <button type="button" class="lm-btn link" data-pf-reset>Show all projects</button></p>'
    return (f'<div class="pf-listing" data-pf-listing data-pf-preset="{preset}" data-pf-total="{total}">'
            f'{toolbar}{status}<ul class="pf-grid" data-pf-grid aria-label="Client projects">{cards}</ul>{empty}</div>')


def portfolio_cta(project=None):
    heading = "Have a similar project in mind?" if project else "Plan your next project."
    body = ("Tell us what you want to achieve and we will recommend the right mix of services."
            if project else "Discuss your goals and the channels that can help you reach them.")
    second = '<a class="lm-btn secondary" href="/case-studies/">All work</a>' if project else ""
    return (f'<section class="section pf-cta" aria-labelledby="pf-cta-title"><div class="wrap lm-template-cta">'
            f'<div><h2 id="pf-cta-title">{heading}</h2><p>{body}</p></div>'
            f'<div class="actions">{second}{portfolio_dialog_button("Discuss your project &rarr;", project)}</div></div></section>')


def portfolio_hub(old, route):
    REPORT.append(("approved_design_heading", route, old_h1(old) + " -> Explore our work."))
    main = (
        '<main id="main" class="production-main pf-page" tabindex="-1">'
        '<section class="hero lm-template-intro pf-intro"><div class="wrap">'
        '<p class="mono accent">WORK</p><h1>Explore our <strong>work.</strong></h1>'
        '<p class="lead">Client projects across paid search, social media, YouTube, websites, e-commerce and sales collateral. Filter by service or industry to find work like yours.</p>'
        '</div></section>'
        '<section class="section pf-hub" aria-labelledby="pf-work-title"><div class="wrap">'
        '<h2 class="pf-sr" id="pf-work-title">Client projects</h2>'
        f'{portfolio_listing()}</div></section>'
        f'{portfolio_cta()}</main>'
    )
    return document(route, old, main)


def portfolio_category(old, route):
    preset, lead = PORTFOLIO_CATEGORIES[route]
    title = old_h1(old)
    main = (
        '<main id="main" class="production-main pf-page" tabindex="-1">'
        '<section class="hero lm-template-intro pf-intro"><div class="wrap">'
        f'<p class="mono production-crumb"><a href="/">Home</a> / <a href="/case-studies/">Work</a> / {escape(title)}</p>'
        f'<p class="mono accent">CASE CATEGORY</p><h1>{escape(title)}</h1><p class="lead">{escape(lead)}</p>'
        '</div></section>'
        '<section class="section pf-hub" aria-labelledby="pf-work-title"><div class="wrap">'
        f'<h2 class="pf-sr" id="pf-work-title">{escape(title)} projects</h2>'
        f'{portfolio_listing(preset)}</div></section>'
        f'{portfolio_cta()}</main>'
    )
    return document(route, old, main)


def portfolio_blocks(blocks):
    out = []
    for block in blocks:
        if isinstance(block, str):
            out.append(f"<p>{escape(block)}</p>")
        elif "lead" in block:
            out.append(f'<p class="pf-lead">{escape(block["lead"])}</p>')
        elif "heading" in block:
            out.append(f'<h3>{escape(block["heading"])}</h3>')
        elif "list" in block:
            tag = "ol" if block.get("ordered") else "ul"
            out.append(f'<{tag} class="pf-list">' + "".join(f"<li>{escape(item)}</li>" for item in block["list"]) + f"</{tag}>")
    return "".join(out)


def portfolio_related(project, count=3):
    def score(other):
        return (-len(set(other["services"]) & set(project["services"])), other["sector"] != project["sector"], other["order"])
    return sorted((p for p in PORTFOLIO if p is not project), key=score)[:count]


def portfolio_detail(old, route):
    project = PORTFOLIO_BY_ROUTE[route]
    hero_asset = portfolio_asset(project["images"][0])
    services_html = "".join(
        f'<li><a href="{PORTFOLIO_SERVICE_ROUTES[s]}">{escape(PORTFOLIO_SERVICES[s])}</a></li>' if s in PORTFOLIO_SERVICE_ROUTES else f"<li>{escape(PORTFOLIO_SERVICES[s])}</li>"
        for s in project["services"])
    facts = [("Client", escape(project["client"])), ("Industry", escape(project["industry"])), ("Location", escape(project["location"]))]
    if project.get("year"):
        facts.append(("Year", escape(str(project["year"]))))
    if project.get("timeline"):
        facts.append(("Timeline", escape(project["timeline"])))
    facts.append(("Services", f'<ul class="pf-tags">{services_html}</ul>'))
    if project.get("category"):
        facts.append(("Category", f'<a href="{project["category"]["route"]}">{escape(project["category"]["label"])}</a>'))
    if project.get("link"):
        href = project["link"]["href"]
        shown = project["link"].get("display") or re.sub(r"^https?://(www\.)?", "", href).rstrip("/")
        facts.append(("Online", f'<a href="{escape(href)}" target="_blank" rel="nofollow noopener noreferrer">{escape(shown)}<span class="pf-sr"> (opens in a new tab)</span></a>'))
    facts_html = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in facts)
    hero = (
        '<section class="pf-hero"><div class="wrap">'
        f'<p class="mono production-crumb"><a href="/">Home</a> / <a href="/case-studies/">Work</a> / {escape(project["client"])}</p>'
        '<div class="pf-hero-grid"><div class="pf-hero-copy">'
        f'<p class="mono accent">{escape(project["type"].upper())} · {escape(project["client"].upper())}</p>'
        f'<h1>{escape(project["title"])}</h1><p class="pf-hero-lead">{escape(project["headline"])}</p>'
        f'<div class="actions">{portfolio_dialog_button("Discuss a similar project &rarr;", project)}{portfolio_external(project)}</div></div>'
        f'<aside class="panel pf-facts" aria-labelledby="pf-facts-title"><p class="mono accent" id="pf-facts-title">PROJECT OVERVIEW</p><dl>{facts_html}</dl></aside>'
        '</div>'
        f'<figure class="pf-hero-media"><img src="{media_url(hero_asset)}" alt="{escape(hero_asset["alt"])}" width="{hero_asset["width"]}" height="{hero_asset["height"]}" loading="eager" fetchpriority="high" decoding="async">'
        + (f'<figcaption>{escape(project["images"][0]["caption"])}</figcaption>' if project.get("link") else "")
        + '</figure></div></section>'
    )
    sections = []

    def section(key, eyebrow, title, content):
        sections.append((key, eyebrow, title, content))

    section("overview", "OVERVIEW", "About the <strong>client.</strong>", portfolio_blocks(project["summary"]))
    section("challenge", "THE CHALLENGE", "What they <strong>needed.</strong>", portfolio_blocks(project["challenge"]))
    section("approach", "WHAT WE DID", "Our <strong>approach.</strong>", portfolio_blocks(project["approach"]))
    deliver = '<ul class="pf-deliverables">' + "".join(f"<li>{escape(d)}</li>" for d in project["deliverables"]) + "</ul>"
    if project.get("tools"):
        tools = project["tools"]
        deliver += f'<h3>Tools used</h3><p>{escape(tools["intro"])}</p><ul class="pf-tags pf-tools">' + "".join(f"<li>{escape(t)}</li>" for t in tools["items"]) + "</ul>"
    section("deliverables", "DELIVERABLES", "What we <strong>delivered.</strong>", deliver)
    if project.get("results"):
        results = project["results"]
        section("results", "RESULTS", "What <strong>changed.</strong>",
                '<ul class="pf-results">' + "".join(f"<li>{escape(r)}</li>" for r in results["items"]) + "</ul>"
                f'<p class="pf-source">{escape(results["source"])}</p>')
    body = "".join(
        f'<section class="pf-section" aria-labelledby="pf-{key}"><div class="pf-section-head">'
        f'<p class="mono accent">{i:02d} / {eyebrow}</p><h2 id="pf-{key}">{title}</h2></div>'
        f'<div class="pf-section-body">{content}</div></section>'
        for i, (key, eyebrow, title, content) in enumerate(sections, 1))
    if project.get("testimonial"):
        t = project["testimonial"]
        body += (
            '<section class="pf-quote-section" aria-label="Client feedback"><figure class="pf-quote">'
            '<p class="mono accent">CLIENT FEEDBACK</p>'
            f'<blockquote><p>“{escape(t["quote"])}”</p></blockquote>'
            f'<figcaption><strong>{escape(t["name"])}</strong> · {escape(t["role"])}</figcaption></figure></section>'
        )
    gallery = project["images"][1:]
    if gallery:
        figures = []
        for image in gallery:
            asset = portfolio_asset(image)
            figures.append(f'<figure><img src="{media_url(asset)}" alt="{escape(asset["alt"])}" width="{asset["width"]}" height="{asset["height"]}" loading="lazy" decoding="async"><figcaption>{escape(image["caption"])}</figcaption></figure>')
        body += (
            '<section class="pf-gallery-section" aria-labelledby="pf-gallery"><div class="section-head"><div>'
            '<p class="mono accent">GALLERY</p><h2 id="pf-gallery">Project <strong>gallery.</strong></h2></div>'
            '<p>Screens captured from the live site or channel.</p></div>'
            f'<div class="pf-gallery">{"".join(figures)}</div></section>'
        )
    related = "".join(portfolio_card(p) for p in portfolio_related(project))
    body += (
        '<section class="pf-related" aria-labelledby="pf-more-work"><div class="section-head"><div>'
        '<p class="mono accent">MORE WORK</p><h2 id="pf-more-work">More client <strong>projects.</strong></h2></div>'
        '<p><a class="lm-btn link" href="/case-studies/">View all work &rarr;</a></p></div>'
        f'<ul class="pf-grid" aria-label="More client projects">{related}</ul></section>'
    )
    main = (f'<main id="main" class="production-main pf-page pf-detail" tabindex="-1">{hero}'
            f'<div class="wrap pf-body">{body}</div>{portfolio_cta(project)}</main>')
    return document(route, old, main)


SITEMAP_PORTFOLIO_DESCRIPTORS = {
    "/portfolio/ppc-advertising/": "PPC advertising",
    "/portfolio/social-media-marketing/": "Social media marketing",
    "/portfolio/sabpuja/": "E-commerce website",
    "/portfolio/nanimonia/": "YouTube & social media",
    "/portfolio/vedant-innotech/": "Proposals & presentations",
}

SITEMAP_CASE_CATEGORIES = [
    ("/case-category/advertisement/", "Google Ads & PPC projects"),
    ("/case-category/smm/", "Social media projects"),
]


def sitemap_page(old, route):
    company_items = [
        ("/", "Home"),
        ("/about-us/", "About us"),
        ("/case-studies/", "Work & case studies"),
        ("/digital-marketing/", "Packages & pricing"),
        ("/author/admin/", "Insights"),
        ("/contact-us/", "Contact"),
    ]
    core_services = [
        ("/services-2/", "All services"),
        ("/service/search-engine-optimization-seo/", "Search engine optimisation"),
        ("/service/pay-per-click-ppc-advertising/", "Google Ads & PPC"),
        ("/service/search-engine-marketing/", "Search engine marketing"),
        ("/service/social-media-marketing/", "Social media marketing"),
        ("/service/content-marketing/", "Content marketing"),
        ("/service/email-marketing/", "Email marketing"),
        ("/service/market-research/", "Market research"),
        ("/service/web-design-development/", "Web design & development"),
        ("/service/e-commerce/", "E-commerce"),
    ]
    landing_services = [
        ("/web-development/", "Web development"),
        ("/web-development-landing-uae/", "Website development (UAE)"),
        ("/ecommerce-webdesign/", "E-commerce web design"),
    ]
    legal_items = [
        ("/privacy-cookie-policy/", "Privacy & Cookie Policy"),
        ("/terms-of-service/", "Terms of Service"),
        ("/refund-cancellation-policy/", "Refund & Cancellation Policy"),
    ]

    company_items = [(r, lbl) for r, lbl in company_items if r in PAGES]
    core_services = [(r, lbl) for r, lbl in core_services if r in PAGES]
    landing_services = [(r, lbl) for r, lbl in landing_services if r in PAGES]
    legal_items = [(r, lbl) for r, lbl in legal_items if r in PAGES]

    work_projects = [
        (p["route"], p["client"], SITEMAP_PORTFOLIO_DESCRIPTORS.get(p["route"], p["type"]))
        for p in PORTFOLIO
        if p["route"] in PAGES
    ]
    work_categories = [(r, lbl) for r, lbl in SITEMAP_CASE_CATEGORIES if r in PAGES]

    idx = blog_index()
    posts_by_cat = {cat_path: [] for cat_path in BLOG_CATEGORY_META if cat_path in PAGES}
    for post in sorted(idx.values(), key=lambda p: (p["pub_iso"], p["route"]), reverse=True):
        posts_by_cat.setdefault(post["cat_path"], []).append(post)

    # Catch any future non-paginated 200 route in PAGES so nothing can be silently omitted.
    placed = {
        route,
        *(r for r, _ in company_items),
        *(r for r, _ in core_services),
        *(r for r, _ in landing_services),
        *(r for r, _, _ in work_projects),
        *(r for r, _ in work_categories),
        *(r for r, _ in legal_items),
        *posts_by_cat.keys(),
        *idx.keys(),
    }
    for r, row in PAGES.items():
        if r in placed or row["content_type"] in ("author_archive_paged", "category_archive_paged"):
            continue
        fallback_lbl = old_h1(archived(r)) or re.sub(r"\s*[-–|]\s*Logarithm\s*Media.*$", "", text(archived(r).title) or r)
        ct = row["content_type"]
        if ct in ("service_detail", "service_landing_page"):
            landing_services.append((r, fallback_lbl))
        elif ct in ("case_study", "case_category_archive"):
            work_categories.append((r, fallback_lbl))
        else:
            company_items.append((r, fallback_lbl))

    def dir_link(href, label, group_key):
        search = f"{label} {group_key} {href}".lower()
        return (
            f'<li data-sitemap-item data-search="{escape(search)}">'
            f'<a class="sitemap-link" href="{escape(href)}">'
            f'<span class="sitemap-link-label">{escape(label)}</span>'
            f'<span class="sitemap-link-arrow" aria-hidden="true">&rarr;</span>'
            f'</a></li>'
        )

    def work_link(href, client, role):
        search = f"{client} {role} work case study portfolio {href}".lower()
        return (
            f'<li data-sitemap-item data-search="{escape(search)}">'
            f'<a class="sitemap-link sitemap-link--work" href="{escape(href)}">'
            f'<span class="sitemap-link-label"><span class="sitemap-work-client">{escape(client)}</span>'
            f' <span class="sitemap-work-role">&mdash; {escape(role)}</span></span>'
            f'<span class="sitemap-link-arrow" aria-hidden="true">&rarr;</span>'
            f'</a></li>'
        )

    def card_head(num, eyebrow, heading_id, heading, count):
        return (
            f'<div class="sitemap-card-head">'
            f'<div><p class="mono accent">{num} / {escape(eyebrow)}</p>'
            f'<h2 id="{heading_id}">{escape(heading)}</h2></div>'
            f'<span class="sitemap-count" data-sitemap-count>{count}</span>'
            f'</div>'
        )

    company_card = (
        f'<section class="panel sitemap-card sitemap-card--company" id="sitemap-company" aria-labelledby="sitemap-company-title" data-sitemap-section>'
        f'{card_head("01", "COMPANY", "sitemap-company-title", "Company", len(company_items))}'
        f'<ul class="sitemap-list" role="list">{"".join(dir_link(r, lbl, "company") for r, lbl in company_items)}</ul>'
        f'</section>'
    )

    services_total = len(core_services) + len(landing_services)
    services_sub = ""
    if landing_services:
        services_sub = (
            f'<div class="sitemap-subgroup" data-sitemap-subgroup>'
            f'<h3 class="mono sitemap-subhead">Dedicated landing pages</h3>'
            f'<ul class="sitemap-list" role="list">{"".join(dir_link(r, lbl, "services landing") for r, lbl in landing_services)}</ul>'
            f'</div>'
        )
    services_card = (
        f'<section class="panel sitemap-card sitemap-card--services" id="sitemap-services" aria-labelledby="sitemap-services-title" data-sitemap-section>'
        f'{card_head("02", "SERVICES", "sitemap-services-title", "Services", services_total)}'
        f'<div class="sitemap-subgroup" data-sitemap-subgroup>'
        f'<ul class="sitemap-list" role="list">{"".join(dir_link(r, lbl, "services") for r, lbl in core_services)}</ul>'
        f'</div>'
        f'{services_sub}'
        f'</section>'
    )

    work_total = len(work_projects) + len(work_categories)
    work_cat_html = ""
    if work_categories:
        work_cat_html = (
            f'<div class="sitemap-subgroup" data-sitemap-subgroup>'
            f'<h3 class="mono sitemap-subhead">Project categories</h3>'
            f'<ul class="sitemap-list" role="list">{"".join(dir_link(r, lbl, "work case category") for r, lbl in work_categories)}</ul>'
            f'</div>'
        )
    work_card = (
        f'<section class="panel sitemap-card sitemap-card--work" id="sitemap-work" aria-labelledby="sitemap-work-title" data-sitemap-section>'
        f'{card_head("03", "WORK", "sitemap-work-title", "Work & case studies", work_total)}'
        f'<div class="sitemap-subgroup" data-sitemap-subgroup>'
        f'<ul class="sitemap-list" role="list">{"".join(work_link(r, client, role) for r, client, role in work_projects)}</ul>'
        f'</div>'
        f'{work_cat_html}'
        f'<p class="sitemap-card-foot mono">Filter by service or industry: <a href="/case-studies/">Browse all work &rarr;</a></p>'
        f'</section>'
    )

    legal_card = (
        f'<section class="panel sitemap-card sitemap-card--legal" id="sitemap-legal" aria-labelledby="sitemap-legal-title" data-sitemap-section>'
        f'{card_head("04", "LEGAL", "sitemap-legal-title", "Legal", len(legal_items))}'
        f'<ul class="sitemap-list" role="list">{"".join(dir_link(r, lbl, "legal policy") for r, lbl in legal_items)}</ul>'
        f'<p class="sitemap-card-foot mono">For crawlers: <a href="/sitemap.xml">XML sitemap</a></p>'
        f'</section>'
    )

    def article_li(post, cat_name):
        search = f'{post["title"]} {cat_name} {post["cat_path"]} {post["route"]} insights blog'.lower()
        meta_parts = []
        if post["date_short"]:
            meta_parts.append(f'<time datetime="{escape(post["date_iso"])}">{escape(post["date_short"])}</time>')
        meta_parts.append(f'<span>{post["read_min"]} min read</span>')
        meta_html = '<span aria-hidden="true"> &middot; </span>'.join(meta_parts)
        return (
            f'<li class="sitemap-article-item" data-sitemap-item data-search="{escape(search)}">'
            f'<a class="sitemap-article-link" href="{escape(post["route"])}">'
            f'<span class="sitemap-article-title">{escape(post["title"])}</span>'
            f'<span class="sitemap-article-meta">{meta_html}</span>'
            f'</a></li>'
        )

    compact_cats = []
    wide_cats = []
    for cat_path, posts in posts_by_cat.items():
        cat_name, cat_desc = BLOG_CATEGORY_META.get(cat_path, (blog_category_label(cat_path), ""))
        entry = (cat_path, cat_name, cat_desc, posts)
        if len(posts) >= 8:
            wide_cats.append(entry)
        else:
            compact_cats.append(entry)

    def render_topic(cat_path, cat_name, cat_desc, posts, wide=False):
        list_cls = "sitemap-article-grid" if wide else "sitemap-article-list"
        desc_html = f'<p class="sitemap-cat-desc">{escape(cat_desc)}</p>' if wide and cat_desc else ""
        items_html = "".join(article_li(p, cat_name) for p in posts)
        block_cls = "sitemap-topic sitemap-topic--wide" if wide else "sitemap-topic"
        return (
            f'<div class="{block_cls}" data-sitemap-cat>'
            f'<div class="sitemap-cat-head">'
            f'<h3><a class="sitemap-cat-link" href="{escape(cat_path)}">'
            f'<span>{escape(cat_name)}</span><span class="sitemap-cat-arrow" aria-hidden="true">&rarr;</span>'
            f'</a></h3>'
            f'<span class="sitemap-count" data-sitemap-count>{len(posts)}</span>'
            f'</div>'
            f'{desc_html}'
            f'<ul class="{list_cls}" role="list">{items_html}</ul>'
            f'</div>'
        )

    trio_html = "".join(render_topic(*entry, wide=False) for entry in compact_cats)
    wide_html = "".join(render_topic(*entry, wide=True) for entry in wide_cats)
    total_articles = len(idx)
    total_topics = len(posts_by_cat)

    insights_section = (
        f'<section class="panel sitemap-insights" id="sitemap-insights" aria-labelledby="sitemap-insights-title" data-sitemap-section>'
        f'<div class="sitemap-insights-head">'
        f'<div><p class="mono accent">05 / INSIGHTS</p>'
        f'<h2 id="sitemap-insights-title">Insights &amp; guides</h2></div>'
        f'<div class="sitemap-insights-actions">'
        f'<span class="sitemap-count" data-sitemap-count data-count-unit="articles" data-count-singular="article">{total_articles} articles &middot; {total_topics} topics</span>'
        f'<a class="sitemap-all-link" href="/author/admin/">View all insights <span aria-hidden="true">&rarr;</span></a>'
        f'</div>'
        f'</div>'
        f'<div class="sitemap-topic-trio" data-sitemap-trio>{trio_html}</div>'
        f'{wide_html}'
        f'</section>'
    )

    search_svg = '<svg class="sitemap-search-icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
    clear_svg = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m7 7 10 10M17 7 7 17"/></svg>'

    main = (
        '<main id="main" class="production-main sitemap-main" tabindex="-1" data-sitemap-root>'
        '<section class="production-hero sitemap-hero">'
        '<div class="wrap">'
        '<nav class="production-crumb" aria-label="Breadcrumb"><a href="/">Home</a> / <span aria-current="page">Sitemap</span></nav>'
        '<div class="production-page-head">'
        '<div><p class="mono accent">SITE DIRECTORY</p><h1>Sitemap</h1></div>'
        '<p class="production-hero-sub">Every published page, service, client project, and insight on LogarithmMedia &mdash; organised so you can find what you need quickly.</p>'
        '</div>'
        '<div class="sitemap-bar">'
        '<nav class="sitemap-jumps" aria-label="Jump to section">'
        '<a class="sitemap-jump" href="#sitemap-company">Company</a>'
        '<a class="sitemap-jump" href="#sitemap-services">Services</a>'
        '<a class="sitemap-jump" href="#sitemap-work">Work</a>'
        '<a class="sitemap-jump" href="#sitemap-legal">Legal</a>'
        '<a class="sitemap-jump" href="#sitemap-insights">Insights</a>'
        '</nav>'
        '<div class="sitemap-search" data-sitemap-filter hidden>'
        '<label class="sitemap-sr" for="sitemap-query">Find a page</label>'
        f'<div class="sitemap-search-field">{search_svg}'
        '<input id="sitemap-query" class="sitemap-input" type="search" placeholder="Find a page&hellip;" autocomplete="off" spellcheck="false" data-sitemap-input>'
        f'<button type="button" class="sitemap-clear" data-sitemap-clear hidden aria-label="Clear search">{clear_svg}</button>'
        '</div>'
        '</div>'
        '</div>'
        '<div class="sitemap-status-bar" data-sitemap-status-bar hidden>'
        '<p class="sitemap-status mono" data-sitemap-status role="status"></p>'
        '<button type="button" class="lm-btn link sitemap-reset" data-sitemap-reset>Show all pages</button>'
        '</div>'
        '</div>'
        '</section>'
        '<div class="wrap sitemap-body">'
        f'<div class="sitemap-core-grid" data-sitemap-core>{company_card}{services_card}{work_card}{legal_card}</div>'
        f'{insights_section}'
        '<div class="panel sitemap-empty" data-sitemap-empty hidden>'
        '<p>No pages match &ldquo;<strong data-sitemap-empty-query></strong>&rdquo;.</p>'
        '<button type="button" class="lm-btn secondary small" data-sitemap-reset>Show all pages</button>'
        '</div>'
        '</div>'
        '</main>'
    )
    return document(route, old, main)


PRICING_SEO = {
    "title": "Digital Marketing Packages & Pricing | LogarithmMedia",
    "description": "Transparent monthly digital marketing packages from LogarithmMedia. Compare Starter, Booster, and Pro plans covering SEO, social media, email, PPC, and web development.",
}


def render_custom_doc(route, old, main, classes="lm-template production-page", *, has_faq=False):
    return (
        '<!doctype html>\n<html lang="en-IN" data-theme="light"><head>'
        + metadata(old, route, has_faq=has_faq)
        + '</head><body class="' + escape(classes) + '">'
        + COOKIE_BANNER
        + '<a class="skip" href="#main">Skip to content</a>'
        + shared_header(route) + main + shared_footer() + contact_fab() + contact_dialog()
        + '</body></html>'
    )


def _pricing_seo_source(old):
    cloned = parse(str(old))
    if cloned.title:
        cloned.title.string = PRICING_SEO["title"]
    for meta in cloned.select("head meta"):
        key = meta.get("name", meta.get("property", "")).lower()
        if key in ("description", "og:description"):
            meta["content"] = PRICING_SEO["description"]
        elif key == "og:title":
            meta["content"] = PRICING_SEO["title"]
    for script in cloned.select('head script[type="application/ld+json"]'):
        if "ti-site-data" in script.get("class", []) or not script.string:
            continue
        data = json.loads(script.string)
        for node in data.get("@graph", []):
            if node.get("@type") == "WebPage":
                node["name"] = PRICING_SEO["title"]
                node["description"] = PRICING_SEO["description"]
        script.string = json.dumps(data, ensure_ascii=False)
    return cloned


def _dialog_button(label, cls="lm-btn primary", package="", services=""):
    attrs = [
        'type="button"',
        f'class="{escape(cls)}"',
        'commandfor="contact-dialog"',
        'command="show-modal"',
        'aria-haspopup="dialog"',
    ]
    if package:
        attrs.append(f'data-contact-package="{escape(package)}"')
    if services:
        attrs.append(f'data-contact-services="{escape(services)}"')
    return f'<button {" ".join(attrs)}>{label}</button>'


def _faq_section(heading_id, eyebrow, heading_html, subtitle, items, cta, *, initially_open):
    rows = "".join(
        f'<details{" open" if index == initially_open else ""}>'
        f'<summary>{escape(question)}<span class="lm-faq-icon" aria-hidden="true"></span></summary>'
        f'<p>{answer_html}</p></details>'
        for index, (question, answer_html) in enumerate(items)
    )
    action = f'<div class="lm-faq-action">{cta}</div>'
    return (
        f'<section class="section lm-faq" id="faq" aria-labelledby="{heading_id}">'
        '<div class="wrap lm-faq-layout">'
        '<div class="lm-faq-intro">'
        f'<p class="mono accent">{escape(eyebrow)}</p>'
        f'<h2 id="{heading_id}">{heading_html}</h2>'
        f'<p>{escape(subtitle)}</p>'
        f'{action}</div>'
        f'<div class="lm-faq-list">{rows}</div>'
        f'{action}</div></section>'
    )


def pricing_page(old, route):
    seo_old = _pricing_seo_source(old)
    tiers = [
        {
            "tier": "BASIC",
            "name": "Starter",
            "price": "14,999",
            "desc": "Core organic search, social media, and email marketing to build steady online visibility.",
            "features": [
                "Search Engine Optimization",
                "Social Media Management",
                "Email Marketing",
                "Monthly Reporting",
                "1 Year Hosting + Domain included",
            ],
            "package": "Starter (₹14,999/month)",
            "services": "SEO,Social media,Email",
            "recommended": False,
        },
        {
            "tier": "ADVANCED",
            "name": "Booster",
            "price": "28,999",
            "desc": "Adds targeted PPC advertising alongside SEO, social media, and email to capture active demand.",
            "features": [
                "Search Engine Optimization",
                "Social Media Management",
                "Email Marketing",
                "Monthly Reporting",
                "PPC Advertising",
                "1 Year Hosting + Domain included",
            ],
            "package": "Booster (₹28,999/month)",
            "services": "SEO,Social media,Email,Google Ads",
            "recommended": True,
        },
        {
            "tier": "PREMIUM",
            "name": "Pro",
            "price": "44,999",
            "desc": "Full-service digital marketing and website support combining SEO, PPC, content, and web development.",
            "features": [
                "Search Engine Optimization",
                "Social Media Management",
                "Email Marketing",
                "Monthly Reporting",
                "PPC Advertising",
                "Content Marketing",
                "Web Design & Development",
                "1 Year Hosting + Domain included",
            ],
            "package": "Pro (₹44,999/month)",
            "services": "SEO,Social media,Email,Google Ads,Content,Web development",
            "recommended": False,
        },
    ]

    tier_cards = []
    for t in tiers:
        rec_cls = " is-recommended" if t["recommended"] else ""
        badge = '<span class="production-tier-badge">Recommended</span>' if t["recommended"] else ""
        btn_cls = "lm-btn primary full" if t["recommended"] else "lm-btn secondary full"
        items_html = "".join(
            f'<li><span class="production-check" aria-hidden="true">✓</span><span>{escape(f)}</span></li>'
            for f in t["features"]
        )
        cta_btn = _dialog_button(
            'Choose this package <span aria-hidden="true">&rarr;</span>',
            cls=btn_cls,
            package=t["package"],
            services=t["services"],
        )
        tier_cards.append(
            f'<article class="panel production-tier-card{rec_cls}">'
            f'<div class="production-tier-top"><p class="mono accent">{escape(t["tier"])}</p>{badge}</div>'
            f'<h3>{escape(t["name"])}</h3>'
            f'<p class="production-tier-desc">{escape(t["desc"])}</p>'
            f'<p class="production-tier-price">'
            f'<span class="production-tier-currency">₹</span>'
            f'<span class="production-tier-amount">{escape(t["price"])}</span>'
            f'<span class="production-tier-period">/month</span>'
            f'</p>'
            f'<ul class="production-tier-features">{items_html}</ul>'
            f'<div class="production-tier-action">{cta_btn}</div>'
            f'</article>'
        )

    includes = [
        "Zero tech headaches",
        "Transparent reporting",
        "Free consultation",
        "Quick on-boarding",
        "Simple pricing",
    ]
    includes_html = "".join(
        f'<li><span class="production-strip-check" aria-hidden="true">✓</span><span>{escape(item)}</span></li>'
        for item in includes
    )

    platforms = [
        "Meta",
        "Google Ads",
        "Google Analytics",
        "Ahrefs",
        "SEMrush",
        "HubSpot",
        "Mailchimp",
        "WordPress",
    ]
    platforms_html = "".join(
        f'<li class="production-platform-item"><span>{escape(name)}</span></li>'
        for name in platforms
    )

    faqs = [
        (
            "How soon can I expect results?",
            "Paid ads typically show impact in 1–2 weeks, while SEO generally takes 2–4 months. We set clear expectations based on your goals before launch.",
            False,
        ),
        (
            "Do I need to sign a long-term contract?",
            'No. Our services are billed monthly with no long-term contract. You can upgrade or pause your plan, and cancellations require at least 15 days’ written notice, as set out in our <a href="/refund-cancellation-policy/">Refund &amp; Cancellation Policy</a>.',
            True,
        ),
        (
            "Will I receive performance reports?",
            "Yes. We provide weekly reports and monthly strategy reviews to keep performance transparent and measurable.",
            False,
        ),
        (
            "What platforms do you run ads on?",
            "We manage campaigns across Google, Facebook, Instagram, YouTube, and LinkedIn — chosen around your target audience and goals.",
            False,
        ),
        (
            "Can I request custom packages?",
            "Yes. We tailor our plans to your industry, goals, and budget. Talk to our team and we will put together a scope that fits.",
            False,
        ),
    ]
    hero_cta = _dialog_button(
        'Talk to our experts <span aria-hidden="true">&rarr;</span>',
        cls="lm-btn primary large",
        package="Digital Marketing Consultation",
    )
    faq_cta = _dialog_button(
        'Talk to our experts <span aria-hidden="true">&rarr;</span>',
        cls="lm-btn secondary",
        package="Digital Marketing Enquiry",
    )
    final_cta = _dialog_button(
        'Talk to our experts <span aria-hidden="true">&rarr;</span>',
        cls="lm-btn primary large",
        package="Digital Marketing Consultation",
    )

    main = (
        '<main id="main" class="production-main production-pricing-page" tabindex="-1">'
        '<section class="hero lm-template-intro production-pricing-hero">'
        '<div class="wrap">'
        '<nav class="production-crumb" aria-label="Breadcrumb"><a href="/">Home</a> / <span>Packages</span></nav>'
        '<p class="mono accent">PACKAGES &amp; PRICING</p>'
        '<h1>Digital marketing <strong>packages.</strong></h1>'
        '<p class="lead">Transparent monthly plans built around tailored SEO, paid advertising, social media, and clear reporting — with no long-term contracts.</p>'
        '<div class="actions production-pricing-hero-actions">'
        f'{hero_cta}'
        '<a class="lm-btn secondary large" href="#pricing-plans">Compare packages</a>'
        '</div>'
        '<ul class="production-hero-points">'
        '<li><span aria-hidden="true">✓</span> Tailored SEO &amp; search visibility</li>'
        '<li><span aria-hidden="true">✓</span> Paid ads built to scale enquiries</li>'
        '<li><span aria-hidden="true">✓</span> Weekly reports &amp; monthly reviews</li>'
        '</ul>'
        '</div>'
        '</section>'
        '<section class="section production-pricing-section" id="pricing-plans" aria-labelledby="pricing-heading">'
        '<div class="wrap">'
        '<div class="section-head">'
        '<div><p class="mono accent">TRANSPARENT PRICING</p>'
        '<h2 id="pricing-heading">Monthly plans built <strong>for growth.</strong></h2></div>'
        '<p>Straightforward monthly billing with no lock-in. Pick a tier or ask us for a custom scope.</p>'
        '</div>'
        f'<div class="production-pricing-grid">{"".join(tier_cards)}</div>'
        '<p class="production-pricing-note">All plans are billed monthly with no long-term lock-in. Need a tailored mix of channels? Ask us for a custom package.</p>'
        '</div>'
        '</section>'
        '<section class="production-includes-strip" aria-labelledby="includes-heading">'
        '<div class="wrap production-includes-inner">'
        '<p class="mono" id="includes-heading">WHAT EVERY PLAN INCLUDES</p>'
        f'<ul class="production-includes-list">{includes_html}</ul>'
        '</div>'
        '</section>'
        '<section class="section production-platforms-section" aria-labelledby="platforms-heading">'
        '<div class="wrap">'
        '<div class="section-head">'
        '<div><p class="mono accent">PLATFORMS WE USE</p>'
        '<h2 id="platforms-heading">Managed across <strong>proven tools.</strong></h2></div>'
        '<p>Search, paid media, analytics, CRM, email, and CMS platforms used across our client campaigns.</p>'
        '</div>'
        f'<ul class="production-platforms-grid" role="list">{platforms_html}</ul>'
        '</div>'
        '</section>'
        + _faq_section(
            "faq-heading", "GOT QUESTIONS?", "Answers before <strong>you start.</strong>",
            "Clear monthly billing, regular reporting, and custom options for growing businesses.",
            ((q, a if is_html else escape(a)) for q, a, is_html in faqs), faq_cta, initially_open=1,
        )
        + '<section class="section production-final-cta-section" id="contact" aria-labelledby="final-cta-heading">'
        '<div class="wrap">'
        '<div class="panel production-final-cta">'
        '<div>'
        '<p class="mono accent">CUSTOM PACKAGES &amp; CONSULTATION</p>'
        '<h2 id="final-cta-heading">Not sure which package <strong>fits best?</strong></h2>'
        '<p>Share your website, channels, and goals. We’ll recommend the right tier or put together a custom monthly plan during a free consultation.</p>'
        '</div>'
        f'<div class="actions">{final_cta}</div>'
        '</div>'
        '</div>'
        '</section>'
        '</main>'
    )
    return render_custom_doc(route, seo_old, main, classes="lm-template production-page production-pricing-doc", has_faq=True)


def uae_web_landing_page(old, route):
    hero_asset = next(a for a in CANDIDATES if a["id"] == "LM-MEDIA-HOME-016-A")
    hero_img = (
        f'<img class="production-uae-hero-img" src="{media_url(hero_asset)}" '
        f'alt="{escape(hero_asset["alt"])}" width="{hero_asset["width"]}" '
        f'height="{hero_asset["height"]}" loading="eager" fetchpriority="high" decoding="async">'
    )

    highlights = [
        "Free Post-Launch Support",
        "Clear Pricing",
        "Free Domain & Hosting",
    ]
    highlights_html = "".join(
        f'<li><span class="production-strip-check" aria-hidden="true">✓</span><span>{escape(item)}</span></li>'
        for item in highlights
    )

    services = [
        (
            "01",
            "Custom Website Design",
            "Unique, brand-aligned designs that engage visitors and guide them to take action — tailor-made experiences rather than generic templates.",
        ),
        (
            "02",
            "Mobile-Friendly Builds",
            "Every site we build is fully responsive and mobile-optimised, designed to work reliably across every device and screen size.",
        ),
        (
            "03",
            "Speed Optimisation",
            "Faster websites support a better user experience and SEO. We fine-tune performance so pages load quickly on every device.",
        ),
        (
            "04",
            "Maintenance & Support",
            "Stay worry-free post-launch. We handle updates, security, backups, and ongoing tweaks so your site keeps running smoothly.",
        ),
        (
            "05",
            "E-Commerce Development",
            "Scalable online stores that make selling seamless — built on Shopify, WooCommerce, or custom frameworks to fit your goals.",
        ),
        (
            "06",
            "WordPress Development",
            "From custom themes to advanced plugins, we build secure, flexible WordPress sites that are easy to manage and beginner-friendly.",
        ),
    ]
    services_html = "".join(
        f'<article class="panel production-uae-service-card">'
        f'<p class="mono accent">{num}</p>'
        f'<h3>{escape(title)}</h3>'
        f'<p>{escape(desc)}</p>'
        f'</article>'
        for num, title, desc in services
    )

    process_steps = [
        (
            "01",
            "Fast Turnaround Time",
            "We combine agile processes and clear timelines to deliver websites efficiently without cutting corners.",
            "3–6 weeks typical custom build",
        ),
        (
            "02",
            "Easy & Simple Client Onboarding",
            "No endless forms or confusing handoffs. From kickoff to delivery, you know what is happening and what comes next — fast communication, clear steps, zero hassle.",
            "Structured milestones",
        ),
        (
            "03",
            "Reliable Post-Launch Support",
            "Our work does not stop at launch. We stay available for updates, tweaks, and questions so your website stays secure, current, and optimised.",
            "Ongoing care & handover",
        ),
    ]
    process_html = "".join(
        f'<li class="panel production-uae-step">'
        f'<div class="production-uae-step-num" aria-hidden="true">{num}</div>'
        f'<h3>{escape(title)}</h3>'
        f'<p>{escape(desc)}</p>'
        f'<p class="mono production-uae-step-meta">{escape(meta)}</p>'
        f'</li>'
        for num, title, desc, meta in process_steps
    )

    platforms = [
        "WordPress",
        "Figma",
        "Google Analytics",
        "Google Ads",
        "Meta",
        "Ahrefs",
        "SEMrush",
        "HubSpot",
        "Mailchimp",
    ]
    platforms_html = "".join(
        f'<li class="production-platform-item"><span>{escape(name)}</span></li>'
        for name in platforms
    )

    case_cards = []
    for href, card_title in (
        ("/portfolio/social-media-marketing/", "Social Media Marketing"),
        ("/portfolio/ppc-advertising/", "PPC Advertising"),
    ):
        eyebrow, summary, timeline = CASE_SUMMARIES[href]
        case_asset = artwork(href)
        case_img = (
            f'<img src="{media_url(case_asset)}" alt="{escape(case_asset["alt"])}" '
            f'width="{case_asset["width"]}" height="{case_asset["height"]}" loading="lazy" decoding="async">'
        )
        case_cards.append(
            f'<article class="web-project">'
            f'<div class="web-project-media">{case_img}</div>'
            f'<div class="web-project-text">'
            f'<p class="mono accent">{escape(eyebrow)}</p>'
            f'<h3>{escape(card_title)}</h3>'
            f'<p>{escape(summary)}</p>'
            f'<p class="mono">{escape(timeline)}</p>'
            f'<a class="store-link" href="{escape(href)}">Read case study <span aria-hidden="true">&rarr;</span></a>'
            f'</div>'
            f'</article>'
        )

    faqs = [
        (
            "How long does it take to build a custom website?",
            "Timelines vary based on scope, and most custom websites take 3–6 weeks from initial briefing to launch. We provide a clear timeline after the discovery call.",
        ),
        (
            "Do you offer post-launch support and maintenance?",
            "Yes. Every project includes free post-launch support, and we offer monthly maintenance plans to keep your site secure and updated.",
        ),
        (
            "What’s the cost of a typical web development project?",
            "Pricing depends on features and complexity. Basic websites start around ₹10,000–₹25,000, while advanced platforms such as e-commerce or custom development are quoted after consultation.",
        ),
        (
            "Can I make updates to the website myself?",
            "Yes. We build on user-friendly platforms like WordPress and Elementor and provide handover tutorials so you stay in control of your content.",
        ),
        (
            "What if I need something not listed in your services?",
            "Just reach out. We regularly handle custom requests, from API integrations to tailored user flows.",
        ),
    ]
    hero_cta = _dialog_button(
        'Talk to our experts <span aria-hidden="true">&rarr;</span>',
        cls="lm-btn primary large",
        package="Website Development Quote",
        services="Web development",
    )
    process_cta = _dialog_button(
        'Get started <span aria-hidden="true">&rarr;</span>',
        cls="lm-btn primary",
        package="Website Development Quote",
        services="Web development",
    )
    faq_cta = _dialog_button(
        'Ask about your website <span aria-hidden="true">&rarr;</span>',
        cls="lm-btn secondary",
        package="Website Development Enquiry",
        services="Web development",
    )
    final_cta = _dialog_button(
        'Request a free quote <span aria-hidden="true">&rarr;</span>',
        cls="lm-btn primary large",
        package="Website Development Quote",
        services="Web development",
    )

    main = (
        '<main id="main" class="production-main production-uae-page" tabindex="-1">'
        '<section class="hero production-uae-hero" id="hero" aria-labelledby="uae-hero-title">'
        '<div class="wrap production-uae-hero-grid">'
        '<div class="production-uae-hero-copy">'
        '<nav class="production-crumb" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/services-2/">Services</a> / <span>Website Development</span></nav>'
        '<p class="mono accent">WEBSITE DEVELOPMENT MADE SIMPLE</p>'
        '<h1 id="uae-hero-title">Websites built to <strong>convert visitors into customers.</strong></h1>'
        '<p class="lead">We build modern, scalable, high-performance websites that support real growth for your business — from focused landing pages to full-scale platforms.</p>'
        '<div class="actions production-uae-hero-actions">'
        f'{hero_cta}'
        '<a class="lm-btn secondary large" href="#services">Explore services</a>'
        '</div>'
        '<ul class="production-hero-points">'
        '<li><span aria-hidden="true">✓</span> Custom design tailored to your brand</li>'
        '<li><span aria-hidden="true">✓</span> SEO-ready and fast-loading</li>'
        '<li><span aria-hidden="true">✓</span> Built for conversions, not just clicks</li>'
        '<li><span aria-hidden="true">✓</span> Delivered on time, fully supported</li>'
        '</ul>'
        '</div>'
        '<div class="production-uae-stage">'
        '<div class="production-uae-visual">'
        '<div class="production-uae-chrome" aria-hidden="true">'
        '<span class="production-uae-dots"><i></i><i></i><i></i></span>'
        '<span class="mono">CUSTOM · RESPONSIVE · SEO-READY</span>'
        '</div>'
        f'<div class="production-uae-media">{hero_img}</div>'
        '</div>'
        '</div>'
        '</div>'
        '</section>'
        '<section class="production-includes-strip" aria-labelledby="uae-highlights-heading">'
        '<div class="wrap production-includes-inner">'
        '<p class="mono" id="uae-highlights-heading">INCLUDED WITH YOUR BUILD</p>'
        f'<ul class="production-includes-list">{highlights_html}</ul>'
        '</div>'
        '</section>'
        '<section class="section" id="services" aria-labelledby="uae-services-heading">'
        '<div class="wrap">'
        '<div class="section-head">'
        '<div><p class="mono accent">SERVICES WE OFFER</p>'
        '<h2 id="uae-services-heading">Everything your business <strong>website needs.</strong></h2></div>'
        '<p>From brand-aligned custom design and responsive builds to e-commerce stores and post-launch maintenance.</p>'
        '</div>'
        f'<div class="production-uae-services-grid">{services_html}</div>'
        '</div>'
        '</section>'
        '<section class="section production-uae-process-section" id="process" aria-labelledby="uae-process-heading">'
        '<div class="wrap">'
        '<div class="section-head">'
        '<div><p class="mono accent">WHY CHOOSE LOGARITHMMEDIA</p>'
        '<h2 id="uae-process-heading">Clear timelines, <strong>dependable delivery.</strong></h2></div>'
        '<p>From kickoff to launch and post-launch care, you always know what is happening and what comes next.</p>'
        '</div>'
        f'<ol class="production-uae-process-grid">{process_html}</ol>'
        '<div class="production-uae-process-foot">'
        '<p>Need custom integrations, WordPress, Shopify, or WooCommerce? We scope every build around your goals.</p>'
        f'{process_cta}'
        '</div>'
        '</div>'
        '</section>'
        '<section class="section production-platforms-section" aria-labelledby="uae-platforms-heading">'
        '<div class="wrap">'
        '<div class="section-head">'
        '<div><p class="mono accent">PLATFORMS WE USE</p>'
        '<h2 id="uae-platforms-heading">Built with trusted <strong>design &amp; web tools.</strong></h2></div>'
        '<p>Design, CMS, analytics, and marketing platforms ready to connect from day one.</p>'
        '</div>'
        f'<ul class="production-platforms-grid is-nine" role="list">{platforms_html}</ul>'
        '</div>'
        '</section>'
        '<section class="section" id="work" aria-labelledby="uae-work-heading">'
        '<div class="wrap">'
        '<div class="section-head">'
        '<div><p class="mono accent">CASE STUDIES</p>'
        '<h2 id="uae-work-heading">Published <strong>client work.</strong></h2></div>'
        '<p>Explore how LogarithmMedia plans and delivers campaigns across digital channels.</p>'
        '</div>'
        f'<div class="web-projects production-case-grid production-uae-case-grid">{"".join(case_cards)}</div>'
        '</div>'
        '</section>'
        + _faq_section(
            "uae-faq-heading", "GOT QUESTIONS?", "Questions about <strong>your website?</strong>",
            "Timelines, pricing ranges, CMS handover, and post-launch support — answered clearly upfront.",
            ((q, escape(a)) for q, a in faqs), faq_cta, initially_open=0,
        )
        + '<section class="section production-final-cta-section" id="contact" aria-labelledby="uae-cta-heading">'
        '<div class="wrap">'
        '<div class="panel production-final-cta">'
        '<div>'
        '<p class="mono accent">READY FOR YOUR BUSINESS WEBSITE?</p>'
        '<h2 id="uae-cta-heading">Request your <strong>free website quote.</strong></h2>'
        '<p>Share your business goals, pages, and required features. We’ll follow up with a clear scope, timeline, and estimate.</p>'
        '</div>'
        f'<div class="actions">{final_cta}</div>'
        '</div>'
        '</div>'
        '</section>'
        '</main>'
    )
    return render_custom_doc(route, old, main, classes="lm-template production-page production-uae-doc", has_faq=True)


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    # Public output contains only runtime assets and generated pages, never the archive or preview HTML.
    for p in DESIGN.rglob("*"):
        if p.is_file() and p.suffix not in (".html",".json",".txt"):
            dest = OUT / "assets/design" / p.relative_to(DESIGN)
            dest.parent.mkdir(parents=True,exist_ok=True)
            if p.suffix == ".js":
                dest.write_text(re.sub(r'(?:\.\./)+media/',ASSETS+"media/",p.read_text(encoding="utf-8")),encoding="utf-8")
            else: shutil.copyfile(p,dest)
    shutil.copyfile(ROOT/"src/production.css",OUT/"assets/production.css")
    shutil.copyfile(ROOT/"src/contact.js",OUT/"assets/contact.js")
    shutil.copyfile(ROOT/"src/sitemap.js",OUT/"assets/sitemap.js")
    shutil.copyfile(ROOT/"src/theme.js",OUT/"assets/theme.js")
    (OUT/"assets/vendor").mkdir(parents=True,exist_ok=True)
    shutil.copyfile(ROOT/"src/vendor/invokers-polyfill.js",OUT/"assets/vendor/invokers-polyfill.js")
    for route,row in PAGES.items():
        old = archived(route)
        kind = row["content_type"]
        source = row["source_page"].split(":")[-1].split(" + ")[0]
        if kind == "blog_post":
            page = document(route,old,blog(old,route))
        elif kind in BLOG_ARCHIVE_TYPES:
            page = document(route,old,blog_archive(old,route))
        elif route == "/contact-us/":
            page = document(route,old,contact(old,route))
        elif route == "/digital-marketing/":
            page = pricing_page(old, route)
        elif route == "/web-development-landing-uae/":
            page = uae_web_landing_page(old, route)
        elif route == "/sitemap.html":
            page = sitemap_page(old, route)
        elif route == "/case-studies/":
            page = portfolio_hub(old, route)
        elif (source.startswith(("pages/","landingpages/")) and source.endswith("/index.html") and (DESIGN/source).is_file()):
            page = landing(old,route,source.rsplit("/",1)[0])
        elif route == "/ecommerce-webdesign/":
            page = landing(old,route,"landingpages/ecommerce-variant-hl")
            REPORT.append(("legacy_empty_page",route,"Used approved e-commerce landing design"))
        elif route in LEGAL_SUBTITLES:
            page = legal_page(old, route)
        elif kind == "case_study":
            page = portfolio_detail(old, route)
        elif kind == "case_category_archive":
            page = portfolio_category(old, route)
        else:
            title = old_h1(old) or ("Digital Marketing" if route=="/digital-marketing/" else "Web Development")
            body = old_body(old,route)
            if route in ("/digital-marketing/","/web-development-landing-uae/"): body = archive_landing(body,route)
            page = document(route,old,wrap_content(title,body,route,artwork(route) if kind in ("case_study","service_landing_page") else None))
        path = destination(route)
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(page,encoding="utf-8")
    sitemap = ET.Element("urlset",xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for route in PAGES:
        old = archived(route)
        robots = old.select_one('meta[name="robots"]')
        if robots and "noindex" in robots.get("content",""): continue
        entry = ET.SubElement(sitemap,"url")
        ET.SubElement(entry,"loc").text = BASE+route
    ET.ElementTree(sitemap).write(OUT/"sitemap.xml",encoding="utf-8",xml_declaration=True)
    (OUT/"robots.txt").write_text("User-agent: *\nDisallow:\nSitemap: "+BASE+"/sitemap.xml\n",encoding="utf-8")
    legacy_media()
    (OUT/"redirects.json").write_text(json.dumps(REDIRECTS,indent=2),encoding="utf-8")
    (ROOT/"docs/build-decisions.json").write_text(json.dumps(REPORT,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Built {len(PAGES)} pages ({sum(r['content_type']=='blog_post' for r in PAGES.values())} articles), {len(REDIRECTS)} redirect rules")
if __name__ == "__main__":
    build()
