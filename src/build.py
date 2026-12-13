"""Build the archived production routes using the pinned LogarithmMedia design."""
import csv
import html
import json
import posixpath
import re
import shutil
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "src/design"
ARCHIVE = ROOT / "old-site-archive"
OUT = ROOT / "dist"
BASE = "https://logarithmmedia.com"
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
    "web": "/service/web-design-development/", "web-development": "/web-development/",
    "web-development-variant-hl": "/web-development/",
    "seo": "/service/search-engine-optimization-seo/", "seo-variant-b": "/service/search-engine-optimization-seo/",
    "ppc": "/service/pay-per-click-ppc-advertising/", "google-ads-ppc": "/service/pay-per-click-ppc-advertising/",
    "sem": "/service/search-engine-marketing/", "social": "/service/social-media-marketing/",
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
    return parse(source_file(path).read_bytes())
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
    s = design_page("pages/homepage")
    h = s.select_one("header.lm-site-header")
    rewrite_links(h, "pages/homepage", route)
    brand = h.select_one(".lm-site-brand")
    brand["href"] = "/"
    brand.svg.replace_with(parse(f'<img class="production-brand-icon" src="{ASSETS}media/assets/brand/icon-bolt-96.webp" width="96" height="96" alt="LogarithmMedia lightning bolt" aria-hidden="true">').img)
    h.select_one(".lm-site-top .wrap").append(parse('<button class="production-theme-switch" type="button" role="switch" aria-checked="false" hidden data-theme-switch><span>Dark mode</span><span class="production-switch-track" aria-hidden="true"></span></button>').button)
    brand.attrs.pop("aria-label", None)
    if route != "/": brand.attrs.pop("aria-current",None)
    nav = h.select_one(".lm-site-list")
    nav.append(parse('<li><a href="/author/admin/">Insights</a></li>').li)
    return str(h)
def shared_footer(route):
    s = design_page("pages/homepage")
    f = s.select_one("footer")
    rewrite_links(f,"pages/homepage",route)
    for a in f.select("a"):
        if a.get("href") in ("/#faq-title", "/") and text(a) == "Frequently asked questions": a["href"] = "/#faq"
        if a.get("href") == "/about-us/" and text(a) == "Our process": a.string = "About us"
    word = f.select_one(".lm-footer-word")
    word.clear()
    word.append(parse('LOGARITHM<span>MEDIA.</span>'))
    f.select_one(".lm-footer-bottom").clear()
    f.select_one(".lm-footer-bottom").append(parse('<p>LogarithmMedia · New Delhi</p><nav aria-label="Legal"><a href="/privacy-cookie-policy/">Privacy &amp; Cookie Policy</a> · <a href="/terms-of-service/">Terms of Service</a> · <a href="/refund-cancellation-policy/">Refund &amp; Cancellation Policy</a> · <a href="/sitemap.html">Sitemap</a></nav>'))
    return str(f)
def metadata(old,route,design=None):
    # Archive tags have precedence. Design head styles and scripts are retained separately.
    head = ['<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">', '<meta name="color-scheme" content="light dark">', '<script src="/assets/theme.js"></script>', SPECULATION_RULES]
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
    head.append('<link rel="stylesheet" href="/assets/production.css"><script defer src="/assets/contact.js"></script>')
    return "\n".join(head)
def document(route,old,main,design=None,classes="lm-template production-page"):
    if PAGES[route]["content_type"] in ("home", "service_detail", "service_landing_page"):
        content = parse(main)
        section = parse(consultation_section(route))
        if content.select_one("#contact"):
            section.section["id"] = "contact-consultation"
        content.main.append(section)
        main = str(content)
    return '<!doctype html>\n<html lang="en-IN" data-theme="light"><head>'+metadata(old,route,design)+'</head><body class="'+escape(classes)+'"><a class="skip" href="#main">Skip to content</a>'+shared_header(route)+main+shared_footer(route)+contact_dialog()+'</body></html>'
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
def blog(old,route):
    article = old.select_one("article.pxl-item-single-post")
    title = old_h1(old)
    if article:
        meta = article.select_one(".pxl-item--meta")
        heading = article.select_one(".pxl-item--title")
        body = article.select_one(".pxl-item--content")
        if body is None: raise ValueError(f"No article content: {route}")
        body_html = str(heading or "")+clean_archive(body,route).decode_contents()
        meta_html = str(clean_archive(meta,route)) if meta else ""
    else:
        main = old.select_one("#pxl-main")
        if not main: raise ValueError(route)
        body_html = clean_archive(main,route).decode_contents()
        pub = old.select_one('meta[property="article:published_time"]')
        meta_html = f'<p class="production-meta"><time datetime="{escape(pub["content"])}">{escape(pub["content"][:10])}</time> · <a href="/author/admin/">admin</a></p>' if pub else ""
    breadcrumb = old.select_one(".pxl-breadcrumb")
    if breadcrumb:
        categories = [a for a in breadcrumb.select("a[href]") if "/category/" in a["href"]]
        meta_html += "".join(f'<p><a href="{escape(remap(a["href"],None,route))}">{escape(text(a))}</a></p>' for a in categories)
    return wrap_content(title, '<article class="production-post">'+body_html+'</article><p class="production-meta"><a href="/author/admin/">More articles</a></p>',route,artwork(route),meta_html)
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
    heading = "Consultation Request" if route == "/google-form-contact/" else old_h1(old)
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
    main = d.main
    if not main: raise ValueError(source)
    for existing in main.select(".hl-contact"):
        existing.decompose()
    for f in main.select("form"):
        f.replace_with(parse(f'<a class="lm-btn primary large" href="{CONTACT}">Open contact form →</a>').a)
    for node in main.select("fieldset[disabled]"): node.decompose()
    for node in main.select("[data-audit-status],.lm-audit-status"): node.decompose()
    for node in main.select("noscript"): node.decompose()
    rewrite_links(main,source,route)
    # Preserve important archived internal links that the selected design omits.
    oldmain = old.select_one("#pxl-content-main") or old.select_one("#pxl-main")
    current = {a.get("href") for a in main.select("a[href]")}
    links = {}
    if oldmain:
        for a in oldmain.select("a[href]"):
            href = remap(a["href"],None,route)
            if urlsplit(href).path in PAGES and href not in current and text(a) and not href.startswith("#"):
                links[(href,text(a))] = True
    if links:
        extra = '<section class="wrap production-related"><h2>Related pages</h2><ul>'+''.join(f'<li><a href="{escape(href)}">{escape(label)}</a></li>' for href,label in links)+'</ul></section>'
        main.append(parse(extra))
    # JSON visual selection scripts can live after main in the source.
    for node in d.body.select("script[type='application/json']"):
        if not node.find_parent("main"): main.append(node.extract())
    h = text(main.h1)
    if old_h1(old) and h != old_h1(old): REPORT.append(("approved_design_heading",route,old_h1(old)+" -> "+h))
    return document(route,old,str(main),d," ".join(d.body.get("class",[]))+" production-page")
def destination(route):
    return OUT / (route.strip("/") if route.endswith(".html") else route.strip("/") + "/index.html" if route != "/" else "index.html")
def legacy_media():
    patterns = [
        ("untitled-design3", "LM-MEDIA-BRD-003-A"),
        ("cropped-untitled-design5", "LM-MEDIA-BRD-004-A"),
        ("logarithm-media4", "LM-MEDIA-BRD-001-A"),
        ("logarithm-media5", "LM-MEDIA-BRD-002-A"),
        ("logarithm-media7", "LM-MEDIA-BRD-001-A"),
        ("case-study-ppc", "LM-MEDIA-WRK-003-A"),
        ("case-study-smm", "LM-MEDIA-SMM-001-B"),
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


CASE_META = {
    "/portfolio/ppc-advertising/": {
        "eyebrow": "CASE STUDY · PAID SEARCH",
        "subtitle": "How a geo-targeted Google Ads campaign drove local visibility and qualified enquiries for GSK Technologies.",
        "category": ("Advertisement", "/case-category/advertisement/"),
    },
    "/portfolio/social-media-marketing/": {
        "eyebrow": "CASE STUDY · SOCIAL MEDIA",
        "subtitle": "How a 30-day social strategy helped Eye Spot Optician turn local engagement into store visits.",
        "category": ("SMM", "/case-category/smm/"),
    },
}


def _clean_accordion_text(node):
    raw_html = node.decode_contents()
    parts = [text(parse(chunk)) for chunk in re.split(r"<br\s*/?>", raw_html, flags=re.I)]
    lines = [p for p in parts if p]
    if not lines:
        return ""
    if lines[0].endswith(":") and len(lines) > 1:
        intro = f"<p>{escape(lines[0])}</p>"
        tail = ""
        bullets = lines[1:]
        if len(bullets) > 1 and bullets[-1].endswith(".") and len(bullets[-1]) > 75:
            tail = f"<p>{escape(bullets[-1])}</p>"
            bullets = bullets[:-1]
        return intro + "<ul>" + "".join(f"<li>{escape(b)}</li>" for b in bullets) + "</ul>" + tail
    return "".join(f"<p>{escape(line)}</p>" for line in lines)


def case_study_page(old, route):
    title = old_h1(old)
    meta = CASE_META[route]
    frag = parse(old_body(old, route))
    details = []
    for item in frag.select(".pxl-case-detail1 .pxl--item"):
        lbl = text(item.select_one("label"))
        if not lbl or lbl == "Client Rating":
            continue
        val = text(item.select_one("span"))
        label_map = {"Client Name": "Client", "Problem": "Challenge", "Solving Time": "Timeline"}
        lbl = label_map.get(lbl, lbl)
        if lbl == "Challenge" and val == "online visibility":
            val = "Low online visibility"
        details.append((lbl, val))
    details.append(("Category", f'<a href="{meta["category"][1]}">{escape(meta["category"][0])}</a>'))
    dl_html = "<dl class=\"production-case-meta\">" + "".join(
        f"<dt>{escape(k)}</dt><dd>{v if k == 'Category' else escape(v)}</dd>" for k, v in details
    ) + "</dl>"

    overview_card = (
        '<aside class="panel production-case-overview">'
        '<p class="mono accent">PROJECT OVERVIEW</p>'
        '<h2>Engagement summary</h2>'
        f'{dl_html}'
        f'<div class="actions"><a class="lm-btn primary" href="{CONTACT}">Discuss a similar project &rarr;</a></div>'
        '</aside>'
    )
    hero_split = f'<div class="production-case-hero"><div class="production-case-media">{art_html(artwork(route))}</div>{overview_card}</div>'

    narrative = []
    for widget in frag.select(".elementor-widget"):
        if "pxl_heading" in widget.get("class", []):
            h = text(widget.select_one("h3,h2"))
            if not h or h in (title, "Logarithm Media Values", "Service Steps", "Clients Feedback"):
                continue
            narrative.append(f'<p class="production-case-lead">{escape(h)}</p>')
        elif "pxl_text_editor" in widget.get("class", []):
            inner = widget.select_one(".pxl-item--inner") or widget
            for child in inner.children:
                if getattr(child, "name", None) is None:
                    continue
                if child.name == "hr" or (child.name == "h2" and not text(child)):
                    continue
                if child.name in ("ol", "ul"):
                    items = [text(li) for li in child.select("li") if text(li)]
                    if items:
                        narrative.append(f"<{child.name}>" + "".join(f"<li>{escape(i)}</li>" for i in items) + f"</{child.name}>")
                elif text(child):
                    narrative.append(str(child))

    values = [text(li) for li in frag.select(".pxl-link li") if text(li)]
    values_html = ""
    if values:
        values_html = (
            '<section class="production-case-section">'
            '<p class="mono accent">GUIDING PRINCIPLES</p>'
            '<h2>How we approached the work</h2>'
            '<ul class="production-case-values">' + "".join(f"<li>{escape(v)}</li>" for v in values) + "</ul>"
            '</section>'
        )

    steps_cards = []
    for item in frag.select(".pxl-accordion .pxl--item"):
        h = text(item.select_one(".pxl-item-accordion"))
        c = item.select_one(".pxl-item--content")
        if h and c:
            heading = "Strategy &amp; Rationale" if "Thoughts" in h else escape(h)
            steps_cards.append(f'<article class="panel"><p class="mono accent">{heading.upper()}</p>{_clean_accordion_text(c)}</article>')
    steps_html = ""
    if steps_cards:
        steps_html = (
            '<section class="production-case-section">'
            '<div class="section-head"><div><p class="mono accent">EXECUTION</p>'
            '<h2>Campaign blueprint <strong>and toolkit.</strong></h2></div>'
            '<p>Structure, channels, and tools used during the engagement.</p></div>'
            '<div class="demo-grid">' + "".join(steps_cards) + '</div></section>'
        )

    quote_html = ""
    fb = frag.select_one(".pxl-clients-feedback1")
    if fb:
        q = text(fb.select_one(".pxl-item-content")).strip('“”"')
        who = text(fb.select_one(".pxl-item--title")).replace("Technolgies", "Technologies")
        pos = text(fb.select_one(".pxl-item--position"))
        if q:
            quote_html = (
                '<section class="production-case-section">'
                '<figure class="panel production-case-quote">'
                '<p class="mono accent">CLIENT FEEDBACK</p>'
                f'<blockquote>“{escape(q)}”</blockquote>'
                f'<figcaption><strong>{escape(who)}</strong>{(" · " + escape(pos)) if pos else ""}</figcaption>'
                '</figure></section>'
            )

    cta_html = (
        '<section class="production-case-section"><div class="lm-template-cta">'
        '<div><h2>Plan your next project.</h2><p>Explore how paid search, social media, and conversion-focused pages can work together.</p></div>'
        f'<div class="actions"><a class="lm-btn secondary" href="/case-studies/">All case studies</a><a class="lm-btn primary" href="{CONTACT}">Request a free consultation &rarr;</a></div>'
        '</div></section>'
    )
    body = f'{hero_split}<div class="production-case-body"><div class="production-case-narrative">{"".join(narrative)}</div>{steps_html}{values_html}{quote_html}{cta_html}</div>'
    return document(route, old, wrap_content(title, body, route, eyebrow=meta["eyebrow"], subtitle=meta["subtitle"], layout_class="production-case-layout"))


CASE_SUMMARIES = {
    "/portfolio/ppc-advertising/": ("GSK Technologies · Folsom, PA", "A 3-week location-focused Google Ads campaign targeting high-intent managed IT keywords to drive local awareness and qualified enquiries.", "3 weeks · Paid search"),
    "/portfolio/social-media-marketing/": ("Eye Spot Optician · New Delhi", "A 30-day social media rebuild combining product highlights, styling reels, interactive posts, and geo-targeted local ads.", "30 days · Social media"),
}


def case_category_page(old, route):
    title = old_h1(old)
    frag = parse(old_body(old, route))
    cards = []
    for art_node in frag.select("article.pxl-item--archive"):
        link = art_node.select_one(".pxl-item--title a[href]")
        if not link:
            continue
        href = link["href"]
        card_title = text(link)
        eyebrow, summary, timeline = CASE_SUMMARIES.get(href, ("CASE STUDY", text(art_node.select_one(".pxl-item--excerpt")), ""))
        img = art_html(artwork(href))
        cards.append(
            f'<article class="web-project"><div class="web-project-media">{img}</div>'
            f'<div class="web-project-text"><p class="mono accent">{escape(eyebrow)}</p>'
            f'<h3>{escape(card_title)}</h3><p>{escape(summary)}</p>'
            f'<p class="mono">{escape(timeline)}</p>'
            f'<a class="store-link" href="{escape(href)}">Read case study <span aria-hidden="true">&rarr;</span></a></div></article>'
        )
    grid = (
        '<div class="web-projects production-case-grid">' + "".join(cards) + '</div>'
        '<div class="actions" style="margin-top:32px"><a class="lm-btn secondary" href="/case-studies/">View all work &rarr;</a>'
        f'<a class="lm-btn primary" href="{CONTACT}">Request a free consultation &rarr;</a></div>'
    )
    return document(route, old, wrap_content(title, grid, route, eyebrow="CASE CATEGORY", subtitle=f"Published client engagements filed under {title}.", layout_class="production-case-layout"))


def sitemap_page(old, route):
    groups = [
        ("Main pages", []),
        ("Services", []),
        ("Case studies", []),
        ("Insights & categories", []),
        ("Legal", []),
    ]
    legal_routes = {"/privacy-cookie-policy/", "/terms-of-service/", "/refund-cancellation-policy/"}
    for r, row in PAGES.items():
        if r == route:
            continue
        ct = row["content_type"]
        raw_label = text(archived(r).title) or r
        label = "Consultation Request" if r == "/google-form-contact/" else re.sub(r"\s*[-|]\s*Logarithm\s*Media.*$", "", raw_label)
        if r in legal_routes:
            groups[4][1].append((r, label))
        elif ct in ("service_detail",) or r in ("/services-2/", "/digital-marketing/", "/web-development/", "/web-development-landing-uae/", "/ecommerce-webdesign/"):
            groups[1][1].append((r, label))
        elif ct in ("case_study", "case_study_index", "case_category_archive"):
            groups[2][1].append((r, label))
        elif ct in ("blog_post", "category_archive", "category_archive_paged", "author_archive", "author_archive_paged"):
            groups[3][1].append((r, label))
        else:
            groups[0][1].append((r, label))
    cards = []
    for idx, (name, items) in enumerate(groups, 1):
        lis = "".join(f'<li><a href="{escape(r)}">{escape(lbl)}</a></li>' for r, lbl in items)
        cards.append(
            f'<section class="panel production-sitemap-card"><div class="production-sitemap-head">'
            f'<p class="mono accent">0{idx} / {escape(name.upper())}</p>'
            f'<span class="production-sitemap-count">{len(items)}</span></div>'
            f'<h2>{escape(name)}</h2><ul>{lis}</ul></section>'
        )
    grid = '<div class="production-sitemap-grid">' + "".join(cards) + '</div>'
    return document(route, old, wrap_content("Sitemap", grid, route, eyebrow="SITE DIRECTORY", subtitle="Browse every published page, service, case study, and insight on LogarithmMedia.", layout_class="production-sitemap-layout"))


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
    shutil.copyfile(ROOT/"src/theme.js",OUT/"assets/theme.js")
    (OUT/"assets/vendor").mkdir(parents=True,exist_ok=True)
    shutil.copyfile(ROOT/"src/vendor/invokers-polyfill.js",OUT/"assets/vendor/invokers-polyfill.js")
    for route,row in PAGES.items():
        old = archived(route)
        kind = row["content_type"]
        source = row["source_page"].split(":")[-1].split(" + ")[0]
        if kind == "blog_post":
            page = document(route,old,blog(old,route))
        elif route in ("/contact-us/","/google-form-contact/"):
            page = document(route,old,contact(old,route))
        elif route == "/sitemap.html":
            page = sitemap_page(old, route)
        elif (source.startswith(("pages/","landingpages/")) and source.endswith("/index.html") and (DESIGN/source).is_file()):
            page = landing(old,route,source.rsplit("/",1)[0])
        elif route == "/ecommerce-webdesign/":
            page = landing(old,route,"landingpages/ecommerce-variant-hl")
            REPORT.append(("legacy_empty_page",route,"Used approved e-commerce landing design"))
        elif route in LEGAL_SUBTITLES:
            page = legal_page(old, route)
        elif kind == "case_study":
            page = case_study_page(old, route)
        elif kind == "case_category_archive":
            page = case_category_page(old, route)
        else:
            title = old_h1(old) or ("Digital Marketing" if route=="/digital-marketing/" else "Web Development")
            body = old_body(old,route)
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
