#!/usr/bin/env python3
"""Build routes.csv / routes.json (the machine-readable router) from _raw/crawl-data.json.
Run after archive_site.py:  python build_routes.py
"""
import csv
import json
import os
import re
from urllib.parse import urlparse

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
D = lambda *p: os.path.join(ROOT, *p)
data = json.load(open(D("_raw", "crawl-data.json"), encoding="utf-8"))
P = data["pages"]

POSTS = {u for u, r in P.items() if "post-sitemap.xml" in json.dumps((r.get("sitemap") or {}).get("sitemaps", []))}
STATIC = {"/privacy-cookie-policy/", "/terms-of-service/", "/refund-cancellation-policy/", "/contact-us/",
          "/about-us/", "/google-form-contact/"}
LANDING = {"/services-2/", "/web-development/", "/web-development-landing-uae/", "/digital-marketing/",
           "/ecommerce-webdesign/"}

# post -> category slug, read from the category archive listings
post_cat = {}
for u, r in P.items():
    m = re.search(r"/category/([^/]+)/", u)
    if m:
        for l in r.get("links", []):
            if l["zone"] == "body" and l["href"] in POSTS:
                post_cat.setdefault(l["href"], m.group(1))


def classify(u, r):
    path = urlparse(u).path
    status = r.get("status")
    if path.startswith("/pxl-template/"):
        return "theme_template", "no", "Elementor theme template; 301s to home. Do not rebuild; keep the 301 or let it 404/410 (ask user)."
    if path in ("/portfolio/", "/service/") and status == 301:
        return "post_type_archive_redirect", "no", "No page: keep the 301 to the target shown."
    if path == "/":
        return "home", "yes", ""
    if u in POSTS:
        return "blog_post", "yes", ""
    if path in STATIC:
        return "static_page", "yes", ""
    if path == "/case-studies/":
        return "case_study_index", "yes", "Grid of the case studies (/portfolio/*)."
    if path in LANDING:
        note = "Page is empty on the live site (title/H1 only)." if path == "/ecommerce-webdesign/" else ""
        return "service_landing_page", "yes", note
    if path.startswith("/service/"):
        return "service_detail", "yes", ""
    if path.startswith("/portfolio/"):
        return "case_study", "yes", ""
    if path.startswith("/case-category/"):
        return "case_category_archive", "yes", "CMS-generated listing."
    if path.startswith("/category/"):
        return ("category_archive_paged" if "/page/" in path else "category_archive"), "yes", "CMS-generated listing."
    if path.startswith("/author/"):
        return ("author_archive_paged" if "/page/" in path else "author_archive"), "yes", "CMS-generated listing."
    if path.endswith(".html"):
        return "html_sitemap", "yes", "Sitemap-plugin output; regenerate with a sitemap plugin, do not hand-build."
    return "other", "review", ""


rows = []
for u, r in P.items():
    ctype, rebuild, note = classify(u, r)
    jl = [json.loads(j) for j in r.get("jsonld", []) if j.strip().startswith("{")]
    graph = [n for j in jl for n in (j.get("@graph") or [])]
    art = next((n for n in graph if n.get("@type") == "Article"), {})
    web = next((n for n in graph if n.get("@type") in ("WebPage", "CollectionPage", "ProfilePage")), {})
    h1 = [t for l, t, z in r.get("headings", []) if l == "h1" and z != "popup"]
    redirect_target = r.get("final_url", "") if isinstance(r.get("status"), int) and 300 <= r["status"] < 400 else ""
    sm = r.get("sitemap") or {}
    rows.append({
        "url": u,
        "path": urlparse(u).path,
        "content_type": ctype,
        "md_file": r.get("md_file", ""),
        "raw_html_file": r.get("raw_html_file", ""),
        "title": r.get("title", ""),
        "h1": " || ".join(h1),
        "meta_description": r.get("meta_description", ""),
        "canonical": r.get("canonical", ""),
        "in_sitemap": "yes" if r.get("in_sitemap") else "no",
        "status": r.get("status"),
        "rebuild": rebuild,
        "redirect_target": redirect_target,
        "post_category": post_cat.get(u, "") if ctype == "blog_post" else "",
        "date_published": art.get("datePublished") or web.get("datePublished", ""),
        "date_modified": art.get("dateModified") or web.get("dateModified", "") or sm.get("lastmod", ""),
        "schema_types": ",".join(sorted({n.get("@type") for n in graph if isinstance(n.get("@type"), str)})),
        "word_count": r.get("word_count", ""),
        "notes": note,
    })

order = ["home", "blog_post", "static_page", "service_landing_page", "case_study_index", "service_detail",
         "case_study", "category_archive", "category_archive_paged", "case_category_archive", "author_archive",
         "author_archive_paged", "html_sitemap", "post_type_archive_redirect", "theme_template", "other"]
rows.sort(key=lambda x: (order.index(x["content_type"]), x["date_published"] if x["content_type"] == "blog_post" else "", x["path"]))

with open(D("routes.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
json.dump(rows, open(D("routes.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)

from collections import Counter
c = Counter(r["content_type"] for r in rows)
for k in order:
    if c.get(k):
        print(f"{k}: {c[k]}")
print("total", len(rows), "| blog posts routed:", sum(1 for r in rows if r["content_type"] == "blog_post"),
      "| posts with category:", sum(1 for r in rows if r["post_category"]))
