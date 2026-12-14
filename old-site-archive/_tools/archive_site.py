#!/usr/bin/env python3
"""
SEO-preservation archiver for https://logarithmmedia.com/

Usage:  python archive_site.py            (writes into the parent folder: old-site-archive/)

Requires: requests, beautifulsoup4, markdownify
"""
import csv
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from collections import defaultdict, OrderedDict
from urllib.parse import urljoin, urlparse, urlunparse, unquote, quote

import requests
from bs4 import BeautifulSoup, Comment, NavigableString
from markdownify import MarkdownConverter

# --------------------------------------------------------------------------- config
START = "https://logarithmmedia.com/"
DOMAIN = "logarithmmedia.com"
SITE_HOSTS = {DOMAIN, "www." + DOMAIN}
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
DELAY = 0.7
PAGE_CAP = 500
TIMEOUT = 40
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()

MEDIA_EXT = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".avif", ".ico", ".bmp", ".tif", ".tiff",
             ".mp4", ".webm", ".mov", ".m4v", ".ogg", ".ogv", ".mp3", ".wav", ".m4a",
             ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".zip", ".json", ".lottie"}
IMG_EXT = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".avif", ".ico", ".bmp", ".tif", ".tiff"}
ASSET_EXT = {".css", ".js", ".woff", ".woff2", ".ttf", ".eot", ".otf", ".xml", ".xsl", ".txt", ".php"}
SKIP_PATH_RE = re.compile(r"^/(wp-admin|wp-json|wp-login\.php|xmlrpc\.php|wp-includes|wp-content|cdn-cgi|"
                          r"feed|comments/feed)(/|$)|/feed/?$|/trackback/?$|/embed/?$|/amp/?$", re.I)

D = lambda *p: os.path.join(ROOT, *p)
for sub in ["_raw/sitemaps", "_raw/html", "_raw/css", "media", "pages", "_site-wide", "_tools"]:
    os.makedirs(D(sub), exist_ok=True)

S = requests.Session()
S.headers.update({
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
})

LOG = open(D("_tools", "crawl.log"), "a", encoding="utf-8")


def log(*a):
    msg = " ".join(str(x) for x in a)
    print(msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


_last = [0.0]


def polite():
    wait = DELAY - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()


def fetch(url, redirects=True, stream=False, retry=True, method="GET"):
    """GET with one retry on network errors / 5xx / 429. Returns response or exception."""
    for attempt in (1, 2):
        polite()
        try:
            r = S.request(method, url, allow_redirects=redirects, timeout=TIMEOUT, stream=stream)
            if r.status_code in (429, 500, 502, 503, 504) and attempt == 1 and retry:
                log(f"  retry ({r.status_code}) {url}")
                time.sleep(3)
                continue
            return r
        except requests.RequestException as e:
            if attempt == 1 and retry:
                log(f"  retry (error {e.__class__.__name__}) {url}")
                time.sleep(3)
                continue
            return e
    return None


# --------------------------------------------------------------------------- url helpers
def is_site(url):
    try:
        return urlparse(url).hostname in SITE_HOSTS
    except ValueError:
        return False


def clean_url(url, base=None):
    if not url:
        return None
    url = url.strip()
    if base:
        url = urljoin(base, url)
    p = urlparse(url)
    if p.scheme not in ("http", "https"):
        return None
    return urlunparse((p.scheme, p.netloc.lower(), p.path or "/", p.params, p.query, ""))


def norm_key(url):
    """Key for comparing pages: https, bare host, no trailing slash, no query/fragment."""
    p = urlparse(url)
    host = (p.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    path = p.path or "/"
    if len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/")
    return f"{host}{path}"


def ext_of(path):
    return os.path.splitext(unquote(path).lower())[1]


SAFE_RE = re.compile(r'[<>:"|?*\x00-\x1f]')


def safe_part(s):
    s = SAFE_RE.sub("_", unquote(s))
    s = s.rstrip(" .") or "_"
    return s[:150]


def page_rel_path(url, kind="md"):
    """pages/index.md, pages/about-us/index.md, pages/sitemap.html.md"""
    path = urlparse(url).path or "/"
    parts = [safe_part(x) for x in path.split("/") if x]
    if path.endswith("/") or not parts:
        parts.append("index")
    elif ext_of(path):
        pass  # keep filename incl. extension, add .md
    else:
        parts.append("index")
    q = urlparse(url).query
    if q:
        parts[-1] += "__" + hashlib.md5(q.encode()).hexdigest()[:8]
    if kind == "md":
        return "/".join(["pages"] + parts) + ".md"
    return "/".join(["_raw", "html"] + parts) + ".html"


def media_rel_path(url):
    p = urlparse(url)
    parts = [safe_part(x) for x in p.path.split("/") if x] or ["index"]
    if p.hostname not in SITE_HOSTS:
        parts = ["_external", safe_part(p.hostname or "unknown")] + parts
    if p.query and not re.fullmatch(r"(ver|v|version)=[\w.\-]+", p.query):
        stem, e = os.path.splitext(parts[-1])
        parts[-1] = f"{stem}__{hashlib.md5(p.query.encode()).hexdigest()[:8]}{e}"
    return "/".join(["media"] + parts)


def rel_link(from_file, to_file):
    r = os.path.relpath(D(to_file), os.path.dirname(D(from_file))).replace("\\", "/")
    return "/".join(quote(seg) for seg in r.split("/"))


def write(relpath, text):
    full = D(relpath)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def write_bytes(relpath, data):
    full = D(relpath)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "wb") as f:
        f.write(data)


# --------------------------------------------------------------------------- 1. sitemaps
sitemap_urls = OrderedDict()   # page url -> {lastmod, changefreq, priority, sitemaps:[], images:[]}
sitemap_files = []             # (url, status, local file, kind, count)


def sitemap_local_name(url):
    p = urlparse(url)
    name = safe_part(p.path.strip("/").replace("/", "__") or "root")
    return f"_raw/sitemaps/{name}"


def crawl_sitemaps():
    log("== sitemaps")
    r = fetch(START + "robots.txt")
    robots_sitemaps = []
    if isinstance(r, requests.Response):
        write_bytes("_raw/sitemaps/robots.txt", r.content)
        write_bytes("_site-wide/robots.txt", r.content)
        for line in r.text.splitlines():
            if line.lower().startswith("sitemap:"):
                robots_sitemaps.append(line.split(":", 1)[1].strip())
    queue = [START + "sitemap.xml"] + robots_sitemaps
    seen = set()
    while queue:
        sm = queue.pop(0)
        if sm in seen:
            continue
        seen.add(sm)
        r = fetch(sm)
        if not isinstance(r, requests.Response):
            sitemap_files.append((sm, f"ERROR {r}", "", "error", 0))
            continue
        local = sitemap_local_name(sm)
        write_bytes(local, r.content)
        ctype = r.headers.get("Content-Type", "")
        if r.status_code != 200:
            sitemap_files.append((sm, r.status_code, local, "error", 0))
            continue
        if "html" in ctype or sm.endswith(".html"):
            # HTML sitemap: archive as page later, take links as discovered candidates
            soup = BeautifulSoup(r.text, "html.parser")
            n = 0
            for a in soup.find_all("a", href=True):
                u = clean_url(a["href"], sm)
                if u and is_site(u):
                    html_sitemap_links.add(u)
                    n += 1
            sitemap_files.append((sm, r.status_code, local, "html-sitemap", n))
            extra_seeds.add(sm)
            continue
        try:
            root = ET.fromstring(r.content)
        except ET.ParseError as e:
            sitemap_files.append((sm, r.status_code, local, f"parse-error {e}", 0))
            continue
        tag = root.tag.split("}")[-1]
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9",
              "image": "http://www.google.com/schemas/sitemap-image/1.1"}
        if tag == "sitemapindex":
            locs = [e.text.strip() for e in root.findall(".//s:sitemap/s:loc", ns) if e.text]
            sitemap_files.append((sm, r.status_code, local, "index", len(locs)))
            queue.extend(locs)
        else:
            n = 0
            for u in root.findall("s:url", ns):
                loc = u.findtext("s:loc", default="", namespaces=ns).strip()
                if not loc:
                    continue
                n += 1
                e = sitemap_urls.setdefault(loc, {"lastmod": "", "changefreq": "", "priority": "",
                                                  "sitemaps": [], "images": []})
                for k in ("lastmod", "changefreq", "priority"):
                    v = (u.findtext(f"s:{k}", default="", namespaces=ns) or "").strip()
                    if v and not e[k]:
                        e[k] = v
                e["sitemaps"].append(sm)
                for im in u.findall("image:image/image:loc", ns):
                    if im.text and im.text.strip() not in e["images"]:
                        e["images"].append(im.text.strip())
            sitemap_files.append((sm, r.status_code, local, "urlset", n))
        log(f"  {sm} -> {sitemap_files[-1][3]} ({sitemap_files[-1][4]})")


html_sitemap_links = set()
extra_seeds = set()

# --------------------------------------------------------------------------- 2-4. page crawl
pages = OrderedDict()           # url -> record
media = OrderedDict()           # media url -> {"pages": set(), "kind": str}
external_embeds = defaultdict(set)
stylesheets = OrderedDict()     # css url -> set(pages)
link_edges = []                 # (source, target, anchor, rel, target_attr, zone)
nav_snapshot = {}


PLACEHOLDER_RE = re.compile(r"your-background-image", re.I)


def add_media(url, page, kind):
    if not url or url.startswith("data:") or PLACEHOLDER_RE.search(url):
        return None
    u = clean_url(url, page)
    if not u:
        return None
    m = media.setdefault(u, {"pages": set(), "kind": kind})
    m["pages"].add(page)
    return u


def largest_srcset(srcset, base):
    best, best_w = None, -1
    for cand in (srcset or "").split(","):
        bits = cand.strip().split()
        if not bits:
            continue
        w = 0
        if len(bits) > 1:
            d = re.match(r"([\d.]+)([wx])", bits[1])
            if d:
                w = float(d.group(1)) * (1 if d.group(2) == "w" else 1000)
        if w >= best_w:
            best, best_w = bits[0], w
    return clean_url(best, base) if best else None


def zone_of(tag):
    for p in tag.parents:
        if p.name == "header" or (p.get("id") or "") == "pxl-header-elementor":
            return "header"
        if p.name == "footer" or (p.get("id") or "") == "pxl-footer-elementor":
            return "footer"
        if p.name == "nav":
            return "nav"
        cls = " ".join(p.get("class") or [])
        if "elementor-location-popup" in cls or p.get("data-elementor-type") == "popup":
            return "popup"
    return "body"


URL_IN_TEXT_RE = re.compile(
    r"https?:(?://|\\/\\/)(?:www\.)?logarithmmedia\.com(?:/|\\/)wp-content(?:/|\\/)uploads(?:/|\\/)"
    r"[^\"'\s)<>]+?\.(?:jpe?g|png|gif|webp|svg|avif|ico|mp4|webm|mov|mp3|pdf|json)", re.I)
BG_RE = re.compile(r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)", re.I)


def extract(url, html, resp_headers):
    soup = BeautifulSoup(html, "html.parser")
    rec = {}
    head = soup.head or soup
    t = soup.find("title")
    rec["title"] = t.get_text(strip=True) if t else ""

    metas = []
    for m in soup.find_all("meta"):
        key = m.get("name") or m.get("property") or m.get("http-equiv") or m.get("itemprop")
        if key and m.get("content") is not None:
            metas.append((key.strip(), m.get("content")))
    md = defaultdict(list)
    for k, v in metas:
        md[k.lower()].append(v)
    first = lambda k: (md.get(k) or [""])[0]
    rec["meta_description"] = first("description")
    rec["meta_keywords"] = first("keywords")
    rec["robots"] = ", ".join(md.get("robots", []) + [f"googlebot: {x}" for x in md.get("googlebot", [])])
    rec["x_robots_tag"] = resp_headers.get("X-Robots-Tag", "")
    rec["og"] = OrderedDict((k, v) for k, v in metas if k.lower().startswith("og:") or k.lower().startswith("article:")
                            or k.lower().startswith("fb:"))
    rec["twitter"] = OrderedDict((k, v) for k, v in metas if k.lower().startswith("twitter:"))
    rec["other_meta"] = [(k, v) for k, v in metas if not re.match(r"(og|article|fb|twitter):", k.lower())]
    can = soup.find("link", rel=lambda r: r and "canonical" in r)
    rec["canonical"] = can.get("href", "") if can else ""
    rec["hreflang"] = [{"hreflang": l.get("hreflang"), "href": l.get("href")}
                       for l in soup.find_all("link", hreflang=True)]
    rec["link_tags"] = [{"rel": " ".join(l.get("rel") or []), "href": l.get("href"), "type": l.get("type", "")}
                        for l in soup.find_all("link") if l.get("rel") and
                        any(x in ("prev", "next", "shortlink", "alternate", "icon", "apple-touch-icon",
                                  "mask-icon", "manifest", "preload") for x in l.get("rel"))]
    rec["lang"] = (soup.html.get("lang") if soup.html else "") or ""

    # JSON-LD
    rec["jsonld"] = []
    for s in soup.find_all("script", type="application/ld+json"):
        raw = s.string or s.get_text() or ""
        try:
            rec["jsonld"].append(json.dumps(json.loads(raw), indent=2, ensure_ascii=False))
        except Exception:
            rec["jsonld"].append(raw.strip())

    # headings
    rec["headings"] = [(h.name, re.sub(r"\s+", " ", h.get_text(" ", strip=True)), zone_of(h))
                       for h in soup.find_all(re.compile(r"^h[1-6]$"))]

    # favicons / touch icons / og images / twitter images
    for l in soup.find_all("link", href=True):
        rel = " ".join(l.get("rel") or []).lower()
        if "icon" in rel or "apple-touch" in rel or "mask-icon" in rel:
            add_media(l["href"], url, "icon")
        if "stylesheet" in rel or (l.get("as") == "style"):
            cu = clean_url(l["href"], url)
            if cu and is_site(cu):
                stylesheets.setdefault(cu, set()).add(url)
    for k, v in metas:
        if k.lower() in ("og:image", "og:image:url", "og:image:secure_url", "twitter:image",
                         "msapplication-tileimage", "og:video", "og:audio"):
            add_media(v, url, "meta-image")

    # links
    links = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith(("#", "javascript:")):
            continue
        absu = clean_url(href, url) if not href.startswith(("mailto:", "tel:", "sms:", "whatsapp:")) else href
        if not absu:
            absu = href
        anchor = re.sub(r"\s+", " ", a.get_text(" ", strip=True))
        if not anchor:
            img = a.find("img")
            if img is not None:
                anchor = f"[image: {img.get('alt', '')}]"
            elif a.get("aria-label"):
                anchor = f"[aria-label: {a.get('aria-label')}]"
            elif a.get("title"):
                anchor = f"[title: {a.get('title')}]"
        links.append({"href": absu, "anchor": anchor, "rel": " ".join(a.get("rel") or []),
                      "target": a.get("target", ""), "zone": zone_of(a),
                      "internal": absu.startswith("http") and is_site(absu)})
    rec["links"] = links
    if is_site(url) and not nav_snapshot:
        nav_snapshot["url"] = url
        nav_snapshot["links"] = [l for l in links if l["zone"] in ("header", "nav", "footer")]
    for l in links:
        if l["internal"]:
            link_edges.append((url, l["href"], l["anchor"], l["rel"], l["target"], l["zone"]))
            if ext_of(urlparse(l["href"]).path) in MEDIA_EXT:
                add_media(l["href"], url, "linked-file")

    # images
    images = []
    for img in soup.find_all("img"):
        src = None
        for attr in ("data-src", "data-lazy-src", "data-original", "src"):
            v = img.get(attr)
            if v and not v.startswith("data:"):
                src = v
                break
        srcset = img.get("data-srcset") or img.get("data-lazy-srcset") or img.get("srcset")
        src_abs = clean_url(src, url) if src else None
        big = largest_srcset(srcset, url) if srcset else None
        if src_abs:
            add_media(src_abs, url, "img")
        if big:
            add_media(big, url, "img-srcset")
        images.append({"src": src_abs or "", "largest": big or "", "alt": img.get("alt"),
                       "title": img.get("title", ""), "width": img.get("width", ""),
                       "height": img.get("height", ""), "zone": zone_of(img), "_tag": img})
    for src in soup.find_all("source"):
        if src.get("srcset"):
            b = largest_srcset(src["srcset"], url)
            add_media(b, url, "picture-source")
        if src.get("src"):
            add_media(src["src"], url, "media-source")
    rec["images"] = images

    # background images in inline style attributes / <style> blocks / data-settings
    bgs = set()
    for tag in soup.find_all(style=True):
        for m in BG_RE.findall(tag["style"]):
            bgs.add(m)
    for st in soup.find_all("style"):
        for m in BG_RE.findall(st.get_text()):
            bgs.add(m)
    for m in BG_RE.findall(html):
        if not m.startswith("data:"):
            bgs.add(m)
    rec["background_images"] = []
    for b in sorted(bgs):
        if b.startswith("data:") or "{" in b or PLACEHOLDER_RE.search(b):
            continue
        u = clean_url(b.replace("\\/", "/"), url)
        if u and ext_of(urlparse(u).path) in IMG_EXT:
            add_media(u, url, "css-background")
            rec["background_images"].append(u)
    # any upload URL anywhere in the raw HTML (Elementor JSON settings, lightboxes, sliders...)
    for m in URL_IN_TEXT_RE.findall(html):
        add_media(m.replace("\\/", "/"), url, "raw-reference")

    # iframes / videos / embeds
    emb = []
    for tag in soup.find_all(["iframe", "video", "audio", "embed", "object"]):
        src = tag.get("src") or tag.get("data-src") or tag.get("data") or ""
        if tag.name in ("video", "audio") and not src:
            s2 = tag.find("source")
            src = s2.get("src", "") if s2 else ""
        if tag.get("poster"):
            add_media(tag["poster"], url, "video-poster")
        su = clean_url(src, url) if src else ""
        emb.append({"tag": tag.name, "src": su or src, "title": tag.get("title", ""),
                    "width": tag.get("width", ""), "height": tag.get("height", "")})
        if su:
            if is_site(su):
                add_media(su, url, tag.name)
            else:
                external_embeds[su].add(url)
    # Elementor video widgets keep YouTube URLs in data-settings
    for m in re.findall(r'"youtube_url":"([^"]+)"|"vimeo_url":"([^"]+)"', html):
        v = (m[0] or m[1]).replace("\\/", "/")
        emb.append({"tag": "elementor-video", "src": v, "title": "", "width": "", "height": ""})
        external_embeds[v].add(url)
    rec["embeds"] = emb

    rec["_soup"] = soup
    return rec


# --------------------------------------------------------------------------- body -> markdown
class MD(MarkdownConverter):
    def convert_img(self, el, text, *args, **kwargs):
        src = el.get("data-md-src") or el.get("src") or ""
        alt = (el.get("alt") or "").replace("]", "\\]").replace("\n", " ")
        title = el.get("title")
        if not src or src.startswith("data:"):
            return ""
        t = f' "{title}"' if title else ""
        return f"![{alt}]({src}{t})"


def body_markdown(rec, url, md_file):
    soup = BeautifulSoup(str(rec["_soup"]), "html.parser")
    main = (soup.find("main") or soup.find(id="pxl-content-main") or soup.find("article")
            or soup.find(id="content") or soup.body or soup)
    for bad in main.find_all(["script", "style", "noscript", "template", "svg", "link", "meta", "form"]):
        if bad.name == "form":
            # keep a visible note instead of form markup
            fields = [i.get("name") or i.get("placeholder") or "" for i in bad.find_all(["input", "textarea", "select"])]
            bad.replace_with(soup.new_string(f"\n[FORM: fields = {', '.join(f for f in fields if f)}]\n"))
        else:
            bad.decompose()
    for c in main.find_all(string=lambda s: isinstance(s, Comment)):
        c.extract()
    for sel in ["header", "footer", "nav", "#pxl-header-elementor", "#pxl-footer-elementor",
                "[data-elementor-type=popup]", ".elementor-location-popup", ".screen-reader-text",
                "#pxl-page-title-elementor"]:
        for el in main.select(sel):
            el.decompose()
    for img in main.find_all("img"):
        src = None
        for attr in ("data-src", "data-lazy-src", "data-original", "src"):
            v = img.get(attr)
            if v and not v.startswith("data:"):
                src = v
                break
        big = largest_srcset(img.get("data-srcset") or img.get("srcset"), url)
        target = clean_url(src, url) if src else big
        if target:
            img["data-md-src"] = rel_link(md_file, media_rel_path(target))
    for a in main.find_all("a", href=True):
        h = a["href"].strip()
        if not h.startswith(("#", "mailto:", "tel:", "javascript:")):
            a["href"] = clean_url(h, url) or h
    text = MD(heading_style="ATX", bullets="-", strip=["span"],
              escape_underscores=False, escape_asterisks=False).convert_soup(main)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    words = len(re.findall(r"\b\w+\b", main.get_text(" ")))
    return text, words


# --------------------------------------------------------------------------- crawl loop
def crawl_page(url, in_sitemap):
    rec = OrderedDict(url=url, path=urlparse(url).path or "/", in_sitemap=in_sitemap)
    r0 = fetch(url, redirects=False)
    if not isinstance(r0, requests.Response):
        rec.update(status="ERROR", error=str(r0))
        return rec
    rec["status"] = r0.status_code
    rec["location"] = r0.headers.get("Location", "")
    final = r0
    if 300 <= r0.status_code < 400:
        final = fetch(url, redirects=True)
        if not isinstance(final, requests.Response):
            rec["error"] = str(final)
            return rec
        rec["final_url"] = final.url
        rec["final_status"] = final.status_code
        rec["redirect_chain"] = [(h.status_code, h.url, h.headers.get("Location", "")) for h in final.history]
    rec["content_type"] = final.headers.get("Content-Type", "")
    rec["headers"] = {k: v for k, v in final.headers.items()
                      if k.lower() in ("x-robots-tag", "link", "content-type", "last-modified", "server",
                                       "cache-control", "content-language")}
    rec["raw_html_file"] = page_rel_path(url, "html")
    write_bytes(rec["raw_html_file"], final.content)
    rec["md_file"] = page_rel_path(url, "md")
    if "html" in rec["content_type"] and final.status_code < 400 or final.status_code == 404:
        html = final.text
        x = extract(url, html, final.headers)
        rec.update({k: v for k, v in x.items()})
    return rec


def discover_links(rec):
    out = []
    for l in rec.get("links", []):
        if not l["internal"]:
            continue
        u = l["href"]
        p = urlparse(u)
        if p.query or SKIP_PATH_RE.search(p.path) or ext_of(p.path) in MEDIA_EXT | ASSET_EXT - {".html", ".htm"}:
            continue
        out.append(urlunparse(("https", DOMAIN, p.path, "", "", "")))
    return out


def run_crawl():
    log("== pages")
    sitemap_keys = {norm_key(u): u for u in sitemap_urls}
    queue = list(sitemap_urls.keys())
    for u in list(extra_seeds) + sorted(html_sitemap_links):
        queue.append(u)
    queued_keys = set()
    order = []
    for u in queue:
        k = norm_key(u)
        if k not in queued_keys:
            queued_keys.add(k)
            order.append(u)
    i = 0
    while i < len(order) and len(pages) < PAGE_CAP:
        u = order[i]
        i += 1
        p = urlparse(u)
        if not is_site(u) or SKIP_PATH_RE.search(p.path) or ext_of(p.path) in MEDIA_EXT:
            continue
        in_sm = u in sitemap_urls
        log(f"[{len(pages) + 1}] {u}{'' if in_sm else '  (not in sitemap)'}")
        rec = crawl_page(u, in_sm)
        if in_sm:
            rec["sitemap"] = sitemap_urls[u]
        pages[u] = rec
        for nu in discover_links(rec):
            k = norm_key(nu)
            if k not in queued_keys:
                queued_keys.add(k)
                # keep the exact form that was linked (with trailing slash as linked)
                order.append(nu)
    if len(pages) >= PAGE_CAP:
        log(f"!! page cap {PAGE_CAP} reached; {len(order) - i} queued URLs not archived")


# --------------------------------------------------------------------------- 5. media
def fetch_css_assets():
    log("== stylesheets (scan for background images)")
    for cu, used_by in stylesheets.items():
        p = urlparse(cu)
        if "/wp-content/uploads/" not in p.path and "/wp-content/themes/" not in p.path:
            continue  # plugin CSS is not site content
        r = fetch(cu)
        if not isinstance(r, requests.Response) or r.status_code != 200:
            continue
        local = "_raw/css/" + "/".join(safe_part(x) for x in p.path.split("/") if x)
        write_bytes(local, r.content)
        for m in BG_RE.findall(r.text):
            if m.startswith("data:"):
                continue
            u = clean_url(m, cu)
            if u and ext_of(urlparse(u).path) in IMG_EXT and "/wp-content/uploads/" in u:
                mm = media.setdefault(u, {"pages": set(), "kind": "css-file-background"})
                mm["pages"].update(used_by)


def download_media():
    log(f"== media ({len(media)} references)")
    for u, m in media.items():
        p = urlparse(u)
        e = ext_of(p.path)
        if not is_site(u):
            if e not in IMG_EXT and not (m["kind"].startswith("img") and e == ""):
                m["status"] = "skipped (third-party, not an image)"
                continue
        local = media_rel_path(u)
        m["local"] = local
        if os.path.exists(D(local)) and os.path.getsize(D(local)) > 0:
            m["status"] = 200
            m["bytes"] = os.path.getsize(D(local))
            continue
        r = fetch(u)
        if not isinstance(r, requests.Response):
            m["status"] = f"ERROR {r}"
            continue
        m["status"] = r.status_code
        ct = r.headers.get("Content-Type", "")
        if r.status_code == 200 and not is_site(u) and e not in IMG_EXT and not ct.startswith("image/"):
            m["status"], m["bytes"] = f"skipped (third-party, {ct})", 0
            continue
        if r.status_code == 200 and "text/html" not in ct:
            write_bytes(local, r.content)
            m["bytes"] = len(r.content)
            m["content_type"] = ct
        else:
            m["bytes"] = 0
            log(f"  media failed {r.status_code} {u}")


# --------------------------------------------------------------------------- 6. per-page markdown
def yq(v):
    return json.dumps(v if v is not None else "", ensure_ascii=False)


def md_table(headers, rows):
    esc = lambda s: str(s if s is not None else "").replace("|", "\\|").replace("\n", " ")
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def write_page_md(rec):
    url = rec["url"]
    mdf = rec["md_file"]
    sm = rec.get("sitemap") or {}
    fm = ["---",
          f"url: {yq(url)}", f"path: {yq(rec['path'])}", f"status: {yq(rec.get('status'))}"]
    if rec.get("location"):
        fm.append(f"redirect_location: {yq(rec['location'])}")
    if rec.get("final_url"):
        fm.append(f"final_url: {yq(rec['final_url'])}")
    fm += [f"title: {yq(rec.get('title', ''))}",
           f"meta_description: {yq(rec.get('meta_description', ''))}",
           f"meta_keywords: {yq(rec.get('meta_keywords', ''))}",
           f"canonical: {yq(rec.get('canonical', ''))}",
           f"robots: {yq(rec.get('robots', ''))}",
           f"x_robots_tag: {yq(rec.get('x_robots_tag', ''))}",
           f"lang: {yq(rec.get('lang', ''))}",
           "hreflang:" + ("" if rec.get("hreflang") else " []")]
    for h in rec.get("hreflang", []):
        fm.append(f"  - {{hreflang: {yq(h['hreflang'])}, href: {yq(h['href'])}}}")
    fm.append("og:" + ("" if rec.get("og") else " {}"))
    seen = defaultdict(int)
    for k, v in (rec.get("og") or {}).items():
        fm.append(f"  {yq(k)}: {yq(v)}")
    fm.append("twitter:" + ("" if rec.get("twitter") else " {}"))
    for k, v in (rec.get("twitter") or {}).items():
        fm.append(f"  {yq(k)}: {yq(v)}")
    fm += [f"sitemap_lastmod: {yq(sm.get('lastmod', ''))}",
           f"sitemap_changefreq: {yq(sm.get('changefreq', ''))}",
           f"sitemap_priority: {yq(sm.get('priority', ''))}",
           f"sitemap_files: {json.dumps(sm.get('sitemaps', []))}",
           f"in_sitemap: {'true' if rec['in_sitemap'] else 'false'}",
           f"word_count: {rec.get('word_count', 0)}",
           f"archived_at: {yq(NOW)}", "---", ""]
    out = fm
    out.append(f"# {rec.get('title') or url}\n")
    out.append(f"Original URL: <{url}>  \nRaw HTML: [{os.path.basename(rec.get('raw_html_file', ''))}]"
               f"({rel_link(mdf, rec['raw_html_file']) if rec.get('raw_html_file') else ''})\n")
    if rec.get("status") != 200:
        out.append(f"> **Status {rec.get('status')}** {rec.get('location', '')} {rec.get('error', '')}\n")

    out.append("## Headings outline\n")
    if rec.get("headings"):
        for lvl, txt, zone in rec["headings"]:
            n = int(lvl[1])
            z = "" if zone == "body" else f"  _(in {zone})_"
            out.append(f"- {'· ' * (n - 1)}**{lvl.upper()}** {txt}{z}")
    else:
        out.append("_none_")
    out.append("")

    if rec.get("other_meta"):
        out.append("## Other meta tags\n")
        out.append(md_table(["name/property", "content"], rec["other_meta"]))
        out.append("")
    if rec.get("link_tags"):
        out.append("## Head link tags\n")
        out.append(md_table(["rel", "href", "type"], [(l["rel"], l["href"], l["type"]) for l in rec["link_tags"]]))
        out.append("")

    out.append("## Body content\n")
    out.append(rec.get("body_md") or "_no body content extracted_")
    out.append("")

    ints = [l for l in rec.get("links", []) if l["internal"]]
    exts = [l for l in rec.get("links", []) if not l["internal"]]
    out.append(f"## Internal links ({len(ints)})\n")
    out.append(md_table(["anchor text", "href", "rel", "target", "location"],
                        [(l["anchor"], l["href"], l["rel"], l["target"], l["zone"]) for l in ints]))
    out.append("")
    out.append(f"## External links ({len(exts)})\n")
    out.append(md_table(["anchor text", "href", "rel", "target", "location"],
                        [(l["anchor"], l["href"], l["rel"], l["target"], l["zone"]) for l in exts]))
    out.append("")

    imgs = rec.get("images", [])
    out.append(f"## Images ({len(imgs)})\n")
    rows = []
    for im in imgs:
        best = im["largest"] or im["src"]
        local = media_rel_path(best) if best else ""
        lk = f"[{os.path.basename(local)}]({rel_link(mdf, local)})" if local and os.path.exists(D(local)) else "(not downloaded)"
        size = f"{im['width']}x{im['height']}" if im["width"] or im["height"] else ""
        rows.append((im["src"], im["largest"], lk, im["alt"] if im["alt"] is not None else "(no alt attribute)",
                     im["title"], size, im["zone"]))
    out.append(md_table(["original src", "largest srcset", "local file", "alt", "title", "size (w x h)", "location"], rows))
    out.append("")
    if rec.get("background_images"):
        out.append("### CSS background images\n")
        out.append(md_table(["original URL", "local file"],
                            [(b, f"[{os.path.basename(media_rel_path(b))}]({rel_link(mdf, media_rel_path(b))})")
                             for b in rec["background_images"]]))
        out.append("")
    if rec.get("embeds"):
        out.append("## Embedded media (iframes / video / audio)\n")
        out.append(md_table(["tag", "src", "title", "width", "height"],
                            [(e["tag"], e["src"], e["title"], e["width"], e["height"]) for e in rec["embeds"]]))
        out.append("")

    out.append(f"## Schema JSON-LD ({len(rec.get('jsonld', []))} blocks)\n")
    for j in rec.get("jsonld", []):
        out.append("```json\n" + j + "\n```\n")
    if rec.get("headers"):
        out.append("## HTTP response headers (SEO-relevant)\n")
        out.append(md_table(["header", "value"], list(rec["headers"].items())))
        out.append("")
    if rec.get("redirect_chain"):
        out.append("## Redirect chain\n")
        out.append(md_table(["status", "from", "location"], rec["redirect_chain"]))
        out.append("")
    write(mdf, "\n".join(out) + "\n")


# --------------------------------------------------------------------------- 7. reports
def redirect_tests():
    log("== redirect tests")
    tests = []
    keys = ["/", "/about-us/", "/contact-us/", "/web-development/", "/digital-marketing/", "/case-studies/",
            "/services-2/"]
    variants = []
    for k in keys:
        variants += [f"http://{DOMAIN}{k}", f"http://www.{DOMAIN}{k}", f"https://www.{DOMAIN}{k}"]
        if k != "/":
            variants.append(f"https://{DOMAIN}{k.rstrip('/')}")
            variants.append(f"https://{DOMAIN}{k.upper()}")
    variants += [f"https://{DOMAIN}", f"https://{DOMAIN}/index.php", f"https://{DOMAIN}/home/",
                 f"https://{DOMAIN}/?p=1", f"https://{DOMAIN}/blog/", f"https://{DOMAIN}/services/"]
    for v in variants:
        chain, cur = [], v
        for _ in range(10):
            r = fetch(cur, redirects=False)
            if not isinstance(r, requests.Response):
                chain.append(("ERROR", cur, str(r)))
                break
            loc = r.headers.get("Location", "")
            chain.append((r.status_code, cur, loc))
            if 300 <= r.status_code < 400 and loc:
                cur = urljoin(cur, loc)
            else:
                break
        tests.append((v, chain))
    return tests


def check_targets():
    """Status for every internal link target not already crawled (for broken-link detection)."""
    log("== checking uncrawled internal link targets")
    known = {}
    for u, r in pages.items():
        known[u] = r.get("final_status") or r.get("status")
    for u, m in media.items():
        if "status" in m:
            known[u] = m["status"]
    targets = sorted({e[1] for e in link_edges})
    for t in targets:
        if t in known:
            continue
        if t.split("#")[0] in known:
            known[t] = known[t.split("#")[0]]
            continue
        r = fetch(t, redirects=True)
        known[t] = r.status_code if isinstance(r, requests.Response) else f"ERROR {r}"
    return known


def write_reports(known, tests):
    log("== reports")
    # url inventory
    with open(D("url-inventory.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["url", "status", "final_url", "in_sitemap", "title", "meta_description", "canonical",
                    "robots", "x_robots_tag", "h1", "h1_count", "word_count", "sitemap_lastmod",
                    "sitemap_priority", "md_file", "raw_html_file"])
        for u, r in pages.items():
            h1s = [t for l, t, z in r.get("headings", []) if l == "h1"]
            w.writerow([u, r.get("status"), r.get("final_url", ""), r["in_sitemap"], r.get("title", ""),
                        r.get("meta_description", ""), r.get("canonical", ""), r.get("robots", ""),
                        r.get("x_robots_tag", ""), " || ".join(h1s), len(h1s), r.get("word_count", 0),
                        (r.get("sitemap") or {}).get("lastmod", ""), (r.get("sitemap") or {}).get("priority", ""),
                        r.get("md_file", ""), r.get("raw_html_file", "")])

    # media manifest
    total_bytes = 0
    with open(D("media-manifest.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["original_url", "local_path", "bytes", "status", "kind", "pages_using_it"])
        for u, m in media.items():
            total_bytes += m.get("bytes", 0) or 0
            w.writerow([u, m.get("local", ""), m.get("bytes", 0), m.get("status", ""), m["kind"],
                        " ".join(sorted(m["pages"]))])
    with open(D("external-embeds.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["embed_url", "pages"])
        for u, ps in external_embeds.items():
            w.writerow([u, " ".join(sorted(ps))])

    # internal links
    with open(D("internal-links.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source_url", "target_url", "anchor_text", "rel", "target_attr", "location", "target_status"])
        for e in link_edges:
            w.writerow(list(e) + [known.get(e[1], "")])
    inbound = defaultdict(set)
    for s, t, *_ in link_edges:
        if norm_key(s) != norm_key(t):
            inbound[norm_key(t)].add(s)
    broken = [e for e in link_edges if isinstance(known.get(e[1]), int) and known.get(e[1]) >= 400
              or str(known.get(e[1], "")).startswith("ERROR")]
    orphans = [u for u in sitemap_urls if not inbound.get(norm_key(u))]
    body_inbound = defaultdict(set)
    for s, t, a, rel, tg, zone in link_edges:
        if zone == "body" and norm_key(s) != norm_key(t):
            body_inbound[norm_key(t)].add(s)
    lines = ["# Internal links", "", f"Archived {NOW}. Full edge list: [internal-links.csv](internal-links.csv) "
             f"({len(link_edges)} edges, including header/footer menu links on every page).", "",
             "## Inbound internal link counts per page", "",
             md_table(["page", "in sitemap", "unique linking pages (any)", "unique linking pages (body content only)"],
                      [(u, r["in_sitemap"], len(inbound.get(norm_key(u), ())), len(body_inbound.get(norm_key(u), ())))
                       for u, r in pages.items()]), "",
             f"## Broken internal links ({len(broken)})", "",
             md_table(["source", "target", "anchor", "target status"],
                      [(e[0], e[1], e[2], known.get(e[1])) for e in broken]) if broken else "_none found_", "",
             f"## Orphan pages ({len(orphans)}) — in sitemap, no inbound internal links from any crawled page", "",
             "\n".join(f"- {u}" for u in orphans) or "_none_", "",
             "## Body-content (contextual) link edges", "",
             "Excludes header, nav, footer and popup menu links, which repeat on every page.", "",
             md_table(["source", "target", "anchor", "rel"],
                      [(s, t, a, rel) for s, t, a, rel, tg, z in link_edges if z == "body"]), ""]
    write("internal-links.md", "\n".join(lines))

    # redirects
    reds = [(u, r) for u, r in pages.items() if isinstance(r.get("status"), int) and 300 <= r["status"] < 400]
    with open(D("redirects.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source_url", "status", "location", "final_url", "final_status", "origin"])
        for u, r in reds:
            w.writerow([u, r["status"], r.get("location", ""), r.get("final_url", ""), r.get("final_status", ""),
                        "crawl (in sitemap)" if r["in_sitemap"] else "crawl (linked)"])
        for v, chain in tests:
            last = chain[-1]
            w.writerow([v, chain[0][0], chain[0][2], last[1], last[0], "variant test (" + str(len(chain) - 1) + " hops)"])
    rl = ["# Redirects", "", f"Archived {NOW}.", "",
          f"## Redirects found while crawling ({len(reds)})", "",
          md_table(["source", "code", "location", "final", "final status"],
                   [(u, r["status"], r.get("location", ""), r.get("final_url", ""), r.get("final_status", ""))
                    for u, r in reds]) if reds else "_none — every sitemap URL answered directly_", "",
          "## Variant tests (http/https, www/non-www, trailing slash, case)", "",
          "Each chain is followed hop by hop without auto-redirect.", ""]
    for v, chain in tests:
        rl.append(f"### {v}\n")
        rl.append(md_table(["hop", "status", "url", "location"],
                           [(i + 1, c[0], c[1], c[2]) for i, c in enumerate(chain)]))
        rl.append("")
    write("redirects.md", "\n".join(rl))

    # navigation
    nl = ["# Site-wide navigation (header, nav, footer)", "",
          f"Recorded from {nav_snapshot.get('url', '')} on {NOW}. These links repeat on every page and are "
          "stripped from each page's body content.", ""]
    for zone in ("header", "nav", "footer"):
        ls = [l for l in nav_snapshot.get("links", []) if l["zone"] == zone]
        nl.append(f"## {zone.title()} ({len(ls)} links)\n")
        nl.append(md_table(["anchor text", "href", "rel", "target"],
                           [(l["anchor"], l["href"], l["rel"], l["target"]) for l in ls]) if ls else "_none_")
        nl.append("")
    # variations across pages
    sigs = defaultdict(list)
    for u, r in pages.items():
        sig = tuple((l["zone"], l["href"]) for l in r.get("links", []) if l["zone"] in ("header", "nav", "footer"))
        if sig:
            sigs[sig].append(u)
    if len(sigs) > 1:
        nl.append(f"## Variations\n\n{len(sigs)} distinct header/footer link sets were seen across pages "
                  "(different templates). Pages per variant:\n")
        for i, (sig, us) in enumerate(sorted(sigs.items(), key=lambda x: -len(x[1]))):
            nl.append(f"- Variant {i + 1}: {len(sig)} links, {len(us)} pages, e.g. {us[0]}")
        nl.append("")
    write("_site-wide/navigation.md", "\n".join(nl))

    # sitemap index
    sl = ["# Sitemaps", "", md_table(["sitemap", "status", "type", "entries", "raw file"],
                                     [(a, b, d, e, f"[{os.path.basename(c)}](../{c})") for a, b, c, d, e in sitemap_files]),
          "", "## Sitemap URLs", "",
          md_table(["url", "lastmod", "changefreq", "priority", "image entries", "found in"],
                   [(u, e["lastmod"], e["changefreq"], e["priority"], len(e["images"]),
                     ", ".join(os.path.basename(s) for s in e["sitemaps"])) for u, e in sitemap_urls.items()]), ""]
    write("_site-wide/sitemaps.md", "\n".join(sl))

    json.dump({"archived_at": NOW, "sitemap_files": sitemap_files, "sitemap_urls": sitemap_urls,
               "pages": {u: {k: v for k, v in r.items() if not k.startswith("_") and k != "body_md"}
                         for u, r in pages.items()},
               "media": {u: {**m, "pages": sorted(m["pages"])} for u, m in media.items()},
               "redirect_tests": tests},
              open(D("_raw", "crawl-data.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=str)
    return total_bytes, reds, broken, orphans


def seo_findings():
    f = []
    titles = defaultdict(list)
    descs = defaultdict(list)
    for u, r in pages.items():
        if r.get("status") != 200:
            continue
        titles[r.get("title", "")].append(u)
        if r.get("meta_description"):
            descs[r["meta_description"]].append(u)
    noindex = [u for u, r in pages.items() if "noindex" in (r.get("robots", "") + r.get("x_robots_tag", "")).lower()]
    nodesc = [u for u, r in pages.items() if r.get("status") == 200 and not r.get("meta_description")]
    dupt = {t: us for t, us in titles.items() if len(us) > 1}
    dupd = {t: us for t, us in descs.items() if len(us) > 1}
    # the site-wide popup carries its own H1 on every page; judge H1s without it
    noh1 = [u for u, r in pages.items() if r.get("status") == 200 and "html" in r.get("content_type", "")
            and not any(l == "h1" and z != "popup" for l, _, z in r.get("headings", []))]
    multih1 = [u for u, r in pages.items() if sum(1 for l, _, z in r.get("headings", []) if l == "h1" and z != "popup") > 1]
    canon_other = [(u, r.get("canonical")) for u, r in pages.items() if r.get("canonical") and norm_key(r["canonical"]) != norm_key(u)]
    nocanon = [u for u, r in pages.items() if r.get("status") == 200 and not r.get("canonical")]
    noalt = sum(1 for r in pages.values() for im in r.get("images", []) if not im["alt"])
    return dict(noindex=noindex, nodesc=nodesc, dupt=dupt, dupd=dupd, noh1=noh1, multih1=multih1,
                canon_other=canon_other, nocanon=nocanon, noalt=noalt)


def write_readme(total_bytes, reds, broken, orphans, tests, verify, fnd):
    n_sm = len(sitemap_urls)
    n_in = sum(1 for r in pages.values() if r["in_sitemap"])
    n_extra = len(pages) - n_in
    dl = [m for m in media.values() if m.get("bytes")]
    L = ["# logarithmmedia.com — SEO preservation archive", "",
         "> **AI agents / rebuilding a page: read [AGENTS.md](AGENTS.md) first.** It is the router and rebuild guide; "
         "[routes.csv](routes.csv) maps every URL to its content type and archive files.", "",
         f"Offline snapshot of the live site **https://logarithmmedia.com/** taken **{NOW}** (UTC), before the "
         "redesign replaced it. It holds every URL, its metadata, content, headings, links, schema and media, so "
         "the site can be rebuilt with identical URLs and SEO signals.", "",
         "## How it was made", "",
         "`_tools/archive_site.py` (Python, requests + BeautifulSoup + markdownify):", "",
         "1. Read `robots.txt` and every sitemap it and `/sitemap.xml` point to (recursively through sitemap indexes). "
         "Raw files in `_raw/sitemaps/`.",
         "2. Requested each URL once without following redirects (status + Location), then fetched the final page. "
         "Raw HTML in `_raw/html/` mirroring the URL path. Browser User-Agent, ~0.7 s between requests, one retry on failure.",
         "3. Followed internal links to find pages missing from the sitemaps (excluding wp-admin, feeds, query strings, "
         f"files); cap {PAGE_CAP} pages.",
         "4. Extracted titles, meta, canonical, robots, hreflang, Open Graph, Twitter, JSON-LD, headings, body content "
         "(as Markdown, header/nav/footer stripped), links and images.",
         "5. Downloaded every image and file referenced (img/srcset, CSS backgrounds, og:image, icons, uploads referenced "
         "in Elementor data) to `media/`, mirroring the original path (e.g. `media/wp-content/uploads/2025/09/x.webp`).", "",
         "## Counts", "",
         md_table(["item", "count"], [
             ("Sitemap files read", len(sitemap_files)),
             ("Unique sitemap URLs", n_sm),
             ("Pages archived (total)", len(pages)),
             ("— from sitemaps", n_in),
             ("— discovered via links, not in sitemap", n_extra),
             ("Media files downloaded", len(dl)),
             ("Media total size", f"{total_bytes / 1048576:.1f} MB"),
             ("Media references that failed / skipped", len(media) - len(dl)),
             ("Third-party embeds recorded (not downloaded)", len(external_embeds)),
             ("Redirects met while crawling", len(reds)),
             ("Redirect variant tests", len(tests)),
             ("Broken internal link edges", len(broken)),
             ("Orphan sitemap pages", len(orphans)),
         ]), "",
         "## Folder map", "",
         "- `pages/` — one Markdown file per URL (front matter = all SEO fields; then headings, body, links, images, schema)",
         "- `media/` — downloaded images/files at their original paths; `media/_external/` for third-party images",
         "- `_site-wide/` — `navigation.md` (header/footer menus), `sitemaps.md`, `robots.txt`",
         "- `_raw/` — raw sitemaps, raw HTML, theme/upload CSS, `crawl-data.json` (everything as JSON)",
         "- [url-inventory.csv](url-inventory.csv), [internal-links.md](internal-links.md) / [.csv](internal-links.csv), "
         "[redirects.md](redirects.md) / [.csv](redirects.csv), [media-manifest.csv](media-manifest.csv), "
         "[external-embeds.csv](external-embeds.csv)", "",
         "## SEO findings at time of archive", "",
         f"- noindex pages: {len(fnd['noindex'])}" + "".join(f"\n  - {u}" for u in fnd["noindex"]),
         f"- Missing meta description: {len(fnd['nodesc'])}" + "".join(f"\n  - {u}" for u in fnd["nodesc"]),
         f"- Duplicate titles: {len(fnd['dupt'])}" + "".join(f"\n  - \"{t}\": " + ", ".join(us) for t, us in fnd["dupt"].items()),
         f"- Duplicate meta descriptions: {len(fnd['dupd'])}" + "".join(f"\n  - " + ", ".join(us) for t, us in fnd["dupd"].items()),
         f"- Pages with no H1: {len(fnd['noh1'])}" + "".join(f"\n  - {u}" for u in fnd["noh1"]),
         "- Every page also carries a second H1, \"Want to talk about your website?\", inside the site-wide popup (not counted below).",
         f"- Pages with more than one H1 (outside the popup): {len(fnd['multih1'])}" + "".join(f"\n  - {u}" for u in fnd["multih1"]),
         f"- Canonical points elsewhere: {len(fnd['canon_other'])}" + "".join(f"\n  - {u} → {c}" for u, c in fnd["canon_other"]),
         f"- Missing canonical: {len(fnd['nocanon'])}" + "".join(f"\n  - {u}" for u in fnd["nocanon"]),
         f"- Images without alt text (all pages, incl. repeats): {fnd['noalt']}", "",
         "## Verification", "",
         f"- Sitemap URLs with an .md file: {verify['sm_ok']} / {len(sitemap_urls)}" +
         "".join(f"\n  - MISSING: {u}" for u in verify["sm_missing"]),
         f"- Relative image links in pages/: {verify['img_total']} checked, {len(verify['img_missing'])} unresolved" +
         "".join(f"\n  - {a} → {b}" for a, b in verify["img_missing"][:50]), "",
         "## Every URL", "",
         md_table(["url", "status", "title", "archive file", "in sitemap"],
                  [(u, r.get("status"), r.get("title", ""),
                    f"[{r['md_file']}]({quote(r['md_file'])})" if r.get("md_file") else "",
                    "yes" if r["in_sitemap"] else "**no**") for u, r in pages.items()]), ""]
    write("README.md", "\n".join(L))


def verify():
    sm_missing = [u for u in sitemap_urls if u not in pages or not os.path.exists(D(pages[u].get("md_file", "_none_")))]
    img_total, img_missing = 0, []
    for dp, _, fs in os.walk(D("pages")):
        for fn in fs:
            if not fn.endswith(".md"):
                continue
            fp = os.path.join(dp, fn)
            txt = open(fp, encoding="utf-8").read()
            for m in re.findall(r"!\[[^\]]*\]\(([^)\s]+)", txt) + re.findall(r"\]\((\.\./[^)\s]*media/[^)\s]+)\)", txt):
                if m.startswith("http"):
                    continue
                img_total += 1
                if not os.path.exists(os.path.normpath(os.path.join(dp, unquote(m)))):
                    img_missing.append((os.path.relpath(fp, ROOT).replace("\\", "/"), m))
    return dict(sm_ok=len(sitemap_urls) - len(sm_missing), sm_missing=sm_missing,
                img_total=img_total, img_missing=img_missing)


def main():
    log(f"### archive run {NOW}")
    crawl_sitemaps()
    run_crawl()
    fetch_css_assets()
    download_media()
    # retry failed media once more
    for u, m in media.items():
        if m.get("local") and not m.get("bytes") and not str(m.get("status", "")).startswith("skipped"):
            r = fetch(u, retry=False)
            if isinstance(r, requests.Response) and r.status_code == 200 and "text/html" not in r.headers.get("Content-Type", ""):
                write_bytes(m["local"], r.content)
                m["bytes"], m["status"] = len(r.content), 200
    for u, rec in pages.items():
        if rec.get("_soup") is not None:
            rec["body_md"], rec["word_count"] = body_markdown(rec, u, rec["md_file"])
        if rec.get("md_file"):
            write_page_md(rec)
        else:
            rec["md_file"] = page_rel_path(u, "md")
            write_page_md(rec)
    known = check_targets()
    tests = redirect_tests()
    total_bytes, reds, broken, orphans = write_reports(known, tests)
    v = verify()
    fnd = seo_findings()
    write_readme(total_bytes, reds, broken, orphans, tests, v, fnd)
    summary = dict(sitemap_files=len(sitemap_files), sitemap_urls=len(sitemap_urls), pages=len(pages),
                   in_sitemap=sum(1 for r in pages.values() if r["in_sitemap"]),
                   media_downloaded=sum(1 for m in media.values() if m.get("bytes")),
                   media_refs=len(media), media_mb=round(total_bytes / 1048576, 1), redirects=len(reds),
                   broken_edges=len(broken), broken_targets=sorted({e[1] for e in broken}), orphans=orphans,
                   failed_pages=[u for u, r in pages.items() if not isinstance(r.get("status"), int) or r["status"] >= 400],
                   failed_media=[u for u, m in media.items() if m.get("local") and not m.get("bytes")],
                   verify={k: (v[k] if not isinstance(v[k], list) else len(v[k])) for k in v},
                   findings={k: (len(x) if hasattr(x, "__len__") else x) for k, x in fnd.items()})
    json.dump(summary, open(D("_tools", "summary.json"), "w", encoding="utf-8"), indent=1, default=str)
    log(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    main()
