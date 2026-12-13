"""Verify the generated website against the original archive and test contact delivery."""
import csv
import io
import json
import os
import re
import socketserver
import threading
from collections import Counter
from functools import lru_cache
from email import message_from_bytes
from pathlib import Path
from urllib.parse import urlsplit, urlencode
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup
import build
import server

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"dist"
CHECKS=Counter()
FAILURES=[]
def check(condition, key, detail=""):
    CHECKS[key]+=1
    if not condition: FAILURES.append((key,detail))
def request(path, method="GET", body=b"", origin=None, extra=None):
    environ={"PATH_INFO":path,"REQUEST_METHOD":method,"REMOTE_ADDR":"127.0.0.1","wsgi.input":io.BytesIO(body),"wsgi.url_scheme":"http","HTTP_HOST":"localhost","QUERY_STRING":"","CONTENT_TYPE":"application/x-www-form-urlencoded","CONTENT_LENGTH":str(len(body))}
    if origin: environ["HTTP_ORIGIN"]=origin
    if extra: environ.update(extra)
    result={}
    def start(status,headers):
        result["status"]=int(status.split()[0]);result["headers"]=dict(headers)
    result["body"]=b"".join(server.application(environ,start))
    return result
def soup(data):
    return BeautifulSoup(data,"html.parser")
@lru_cache(maxsize=None)
def page_ids(path):
    return {tag["id"] for tag in soup(request(path)["body"]).select("[id]")}
def metadata(s):
    return {n.get("name",n.get("property","")).lower():n.get("content","") for n in s.select("head meta") if n.get("name",n.get("property","")).lower() in ("description","keywords","robots","author","google-site-verification") or n.get("name",n.get("property","")).lower().startswith(("og:","twitter:","article:"))}
def schemas(s):
    return [json.loads(n.string) for n in s.select('head script[type="application/ld+json"]:not(.ti-site-data)')]
def normalized(s):
    return " ".join(s.get_text(" ",strip=True).split())
def verify_pages():
    for row in build.ROWS:
        route=row["old_path"]
        result=request(route)
        expected=int(row["expected_status"])
        check(result["status"]==expected,"legacy_route_status",(route,result["status"],expected))
        if expected==301:
            check(result["headers"].get("Location")==row["final_production_path"],"legacy_redirect_target",route)
            continue
        s=soup(result["body"])
        old=build.archived(route)
        seo_expected=build._pricing_seo_source(old) if route=="/digital-marketing/" else old
        titles = s.select("title")
        check(len(titles)==1 and titles[0].get_text(strip=True)==seo_expected.title.get_text(strip=True),"title",route)
        canonicals = s.select('link[rel="canonical"]')
        check(len(canonicals)==1 and canonicals[0].get("href")==build.BASE+route,"canonical",route)
        for key,value in metadata(seo_expected).items():
            check(metadata(s).get(key)==value,"preserved_meta",(route,key))
        check(len(s.select("h1"))==1,"one_h1",route)
        check(bool(s.select_one('meta[name="google-site-verification"]')),"search_console",route)
        old_schemas=schemas(seo_expected)
        new_schemas=schemas(s)
        check(bool(new_schemas),"schema_present",route)
        if old_schemas: check(new_schemas==old_schemas,"preserved_schema",route)
        check(len(s.select('header.lm-site-header'))==1,"shared_navigation",route)
        check(not s.select('.review-bar,.lm-template-review'),'no_preview_ui',route)
        if route!="/sitemap.html":
            check('noindex' not in metadata(s).get('robots',''),"indexable",route)
        for node in s.select('a[href],img[src],script[src],link[rel="stylesheet"][href]'):
            attr="href" if node.has_attr("href") else "src"
            u=urlsplit(node[attr])
            if u.netloc in ("logarithmmedia.com","www.logarithmmedia.com") and u.path.startswith("/"):
                pass
            elif u.netloc or u.scheme or not u.path: continue
            if node.name=="a":
                check(u.path in build.PAGES or u.path in server.REDIRECTS or (OUT/u.path.lstrip("/")).is_file(),"internal_link",(route,node[attr]))
                if u.fragment and u.path in build.PAGES:
                    check(u.fragment in page_ids(u.path),"cross_page_anchor",(route,node[attr]))
            else:
                check((OUT/u.path.lstrip("/")).is_file(),"asset",(route,node[attr]))
            if node.name=="img":
                check(bool(node.get("alt")),"image_alt",(route,node[attr]))
                check(u.path.startswith("/assets/design/media/"),"current_media",(route,node[attr]))
        for node in s.select("a[href^='#']"):
            fragment=urlsplit(node["href"]).fragment
            if fragment: check(s.find(id=fragment) is not None,"local_anchor",(route,node["href"]))
        for tag in s.select('head meta,head script[type="application/ld+json"]'):
            for url in re.findall(r'https?://(?:www\.)?logarithmmedia\.com/wp-content/[^"\s<]+',str(tag)):
                target=request(urlsplit(url).path)
                check(target["status"]==301 and request(target["headers"]["Location"])["status"]==200,"legacy_metadata_image",url)
        if row["content_type"]=="blog_post":
            article=old.select_one("article.pxl-item-single-post")
            if article:
                body=article.select_one(".pxl-item--content")
                heading=article.select_one(".pxl-item--title")
                prefix=str(heading) if heading and normalized(heading)!=build.old_h1(old) else ""
                expected=soup(prefix+build.clean_archive(body,route).decode_contents())
            else:
                expected=soup(build.clean_archive(old.select_one("#pxl-main"),route).decode_contents())
            actual=s.select_one(".production-post")
            check(normalized(expected)==normalized(actual),"article_body",route)
            check([(h.name,normalized(h)) for h in expected.select("h2,h3,h4,h5,h6")]==[(h.name,normalized(h)) for h in actual.select("h2,h3,h4,h5,h6")],"article_headings",route)
            def expected_href(a):
                href=a.get("href","")
                return build.CONTACT if href.startswith("https://docs.google.com/forms/") else href
            check([(expected_href(a),normalized(a)) for a in expected.select("a[href]")]==[(a.get("href"),normalized(a)) for a in actual.select("a[href]")],"article_links",route)
            check(normalized(s.h1)==build.old_h1(old),"article_h1",route)
            category=[a for a in old.select('a[href*="/category/"]')]
            if category:
                check(any(a.get("href")==urlsplit(category[0]["href"]).path for a in s.select('a[href]')),"article_category",route)
    for route,target in server.REDIRECTS.items():
        r=request(route)
        check(r["status"]==301 and r["headers"]["Location"]==target and request(target)["status"]==200,"all_redirects",route)
    for route in build.PAGES:
        if route!="/" and route.endswith("/"):
            r=request(route.rstrip("/"))
            check(r["status"]==301 and r["headers"]["Location"]==route,"trailing_slash",route)
    ns={"s":"http://www.sitemaps.org/schemas/sitemap/0.9"}
    locations=[n.text for n in ET.parse(OUT/"sitemap.xml").findall("s:url/s:loc",ns)]
    check(len(locations)==len(set(locations)),"sitemap_no_duplicates")
    check(set(locations)=={build.BASE+p for p in build.PAGES},"sitemap_coverage")
    check(not any(OUT.glob("landingpages/**/index.html")),"no_preview_pages")
    check(request("/old-site-archive/routes.csv")["status"]==404,"archive_private")
    check(request("/missing-route/")["status"]==404,"unknown_route")
    check(request("/healthz")["status"]==200,"health")

class TestRelay(socketserver.StreamRequestHandler):
    messages=[]
    def reply(self,data): self.wfile.write(data+b"\r\n"); self.wfile.flush()
    def handle(self):
        self.reply(b"220 local.test SMTP")
        recipient=None
        while line:=self.rfile.readline():
            command=line.strip()
            upper=command.upper()
            if upper.startswith((b"EHLO",b"HELO")): self.reply(b"250 local.test")
            elif upper.startswith(b"MAIL FROM"): self.reply(b"250 OK")
            elif upper.startswith(b"RCPT TO"): recipient=command; self.reply(b"250 OK")
            elif upper==b"DATA":
                self.reply(b"354 End with dot")
                data=[]
                while True:
                    line=self.rfile.readline()
                    if line==b".\r\n" or not line: break
                    data.append(line)
                self.messages.append((recipient,b"".join(data)))
                self.reply(b"250 Accepted")
            elif upper==b"QUIT": self.reply(b"221 Bye"); return
            else: self.reply(b"250 OK")

def verify_contact():
    for path in ("/contact-us/",):
        s=soup(request(path)["body"])
        f=s.select_one("form#contact-form")
        check(f and f["action"]=="/api/contact" and f["method"]=="post","shared_contact_form",path)
    with socketserver.TCPServer(("127.0.0.1",0),TestRelay) as relay:
        threading.Thread(target=relay.serve_forever,daemon=True).start()
        os.environ.update({"SMTP_HOST":"127.0.0.1","SMTP_PORT":str(relay.server_address[1]),"SMTP_SECURITY":"none","SMTP_FROM":"test@example.com","SMTP_USER":""})
        fields={"first_name":"Test","last_name":"Customer","email":"reply@example.com","phone":"1234","website":"https://example.com","message":"A test enquiry","company_url":""}
        body=urlencode(fields).encode()
        r=request("/api/contact","POST",body,"https://logarithmmedia.com")
        check(r["status"]==303 and r["headers"]["Location"]=="/contact-us/thank-you/","contact_delivery")
        check(len(TestRelay.messages)==1,"contact_single_delivery")
        if TestRelay.messages:
            recipient,data=TestRelay.messages[0]
            msg=message_from_bytes(data)
            check(recipient.lower()==b"rcpt to:<contact@logarithmmedia.com>","contact_fixed_recipient")
            check(msg["Reply-To"]==fields["email"],"contact_reply_to")
            payload=msg.get_payload(decode=True).decode()
            check(all(v in payload for k,v in fields.items() if v),"contact_fields")
        consultation=[("name","Example Customer"),("email","reply@example.com"),("phone","1234"),("website","https://example.com"),("service","SEO"),("service","Google Ads")]
        check(request("/api/contact","POST",urlencode(consultation).encode())["status"]==303,"consultation_delivery")
        check(len(TestRelay.messages)==2,"consultation_single_delivery")
        if len(TestRelay.messages)==2:
            recipient,data=TestRelay.messages[-1]
            msg=message_from_bytes(data)
            payload=msg.get_payload(decode=True).decode()
            check(recipient.lower()==b"rcpt to:<contact@logarithmmedia.com>" and msg["Reply-To"]=="reply@example.com" and all(value in payload for _,value in consultation),"consultation_fields")
        check(request("/api/contact","POST",urlencode(consultation+[("service","invalid")]).encode())["status"]==400,"invalid_service")
        check(request("/api/contact","POST",urlencode(consultation+[("service","SEO")]).encode())["status"]==400,"duplicate_service")
        server.RATE_LIMIT.clear()
        check(request("/api/contact","POST",body,"https://untrusted.example")["status"]==403,"cross_site_blocked")
        check(request("/api/contact","GET")["status"]==405,"contact_method")
        check(request("/api/contact","POST",urlencode(dict(fields,email="invalid")).encode())["status"]==400,"invalid_email")
        check(request("/api/contact","POST",urlencode(dict(fields,company_url="bot")).encode())["status"]==400,"honeypot")
        check(request("/api/contact","POST",b"x"*40000)["status"]==400,"contact_size")
        for _ in range(5): request("/api/contact","POST",body)
        check(request("/api/contact","POST",body)["status"]==429,"contact_rate_limit")
        relay.shutdown()
    server.RATE_LIMIT.clear()
    os.environ.pop("SMTP_HOST",None)
    check(request("/api/contact","POST",body)["status"]==503,"contact_failure_honest")
    check(request("/contact-us/thank-you/")["status"]==200,"contact_thank_you")

if __name__=="__main__":
    verify_pages()
    verify_contact()
    result={"checks":dict(CHECKS),"total":sum(CHECKS.values()),"failures":FAILURES}
    (ROOT/"docs/verification.json").write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=True,indent=2))
    raise SystemExit(bool(FAILURES))
