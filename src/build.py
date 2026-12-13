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
from bs4 import BeautifulSoup, Comment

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
def wrap_content(title, body, route, art=None, extra=""):
    return f'<main id="main" class="production-main" tabindex="-1"><section class="production-hero wrap"><p class="mono accent"><a href="/">Home</a> / {escape(title)}</p><h1>{escape(title)}</h1>{extra}</section><div class="wrap production-layout">{art_html(art) if art else ""}<div class="production-prose">{body}</div></div></main>'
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
    panel.select_one("form").replace_with(parse(form_html()).form)
    panel.select_one("[data-audit-unavailable]").decompose()
    section["class"] = ["production-contact-grid"]
    return section


def contact(old,route):
    section = consultation_grid()
    intro = section.select_one(".production-contact-intro")
    intro.select_one(".mono").replace_with(parse(f'<h1 class="mono accent">{escape(old_h1(old))}</h1>').h1)
    intro.img.attrs.pop("loading",None)
    intro.img["fetchpriority"] = "high"
    details = '<section class="wrap production-contact-channels" aria-labelledby="contact-channels"><h2 id="contact-channels">Other ways to <strong>reach us.</strong></h2><div class="production-contact-channels-grid"><div><h3>Email us</h3><p><a href="mailto:contact@logarithmmedia.com">contact@logarithmmedia.com</a></p></div><div><h3>Call us</h3><p><a href="tel:+919667819241">+91 9667819241</a><br><a href="tel:+911142147364">+91 11 42147364</a></p></div><div><h3>Visit our office</h3><address>133 Westend Marg,<br>New Delhi 110030</address></div></div></section>'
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
    # JSON visual selection scripts can live after main in the source.
    for node in d.body.select("script[type='application/json']"):
        if not node.find_parent("main"): main.append(node.extract())
    if route in ("/about-us/","/services-2/","/case-studies/"):
        archive_content = old_body(old,route)
        if archive_content.strip():
            archive_section = parse('<section class="wrap production-related"><h2>More about '+escape(old_h1(old))+'</h2><div class="production-prose">'+archive_content+'</div></section>')
            for heading in archive_section.select("h1"): heading.name = "h2"
            main.append(archive_section)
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
            body = '<ul>'+''.join(f'<li><a href="{r}">{escape(text(archived(r).title) or r)}</a></li>' for r in PAGES if r!=route)+'</ul>'
            page = document(route,old,wrap_content("Sitemap",body,route))
        elif (source.startswith(("pages/","landingpages/")) and source.endswith("/index.html") and (DESIGN/source).is_file()):
            page = landing(old,route,source.rsplit("/",1)[0])
        elif route == "/ecommerce-webdesign/":
            page = landing(old,route,"landingpages/ecommerce-variant-hl")
            REPORT.append(("legacy_empty_page",route,"Used approved e-commerce landing design"))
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
