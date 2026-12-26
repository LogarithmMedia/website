"""Production application: static website, canonical redirects and contact delivery."""
import html
import json
import mimetypes
import os
import re
import smtplib
import ssl
import threading
import time
from collections import deque
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import parse_qs, quote
from wsgiref.simple_server import make_server

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "dist"
RECIPIENT = "contact@logarithmmedia.com"
REDIRECTS = json.loads((PUBLIC / "redirects.json").read_text(encoding="utf-8"))
RATE_LIMIT = {}
RATE_LOCK = threading.Lock()
MAX_BODY = 32768
FIELDS = {"first_name":100,"last_name":100,"email":254,"phone":40,"website":500,"message":5000}
CONSULTATION_FIELDS = {"name":200,"email":254,"phone":40,"website":500}
SERVICES = ("Web development","E-commerce","Google Ads","SEO","Social media","Content","Email","Market research","SEM")
EMAIL = re.compile(r"^[^\s@<>\r\n]+@[^\s@<>\r\n]+\.[^\s@<>\r\n]+$")
ALLOWED_ORIGINS = {"https://logarithmmedia.com", "https://www.logarithmmedia.com"}
ALLOWED_ORIGINS.update(x.strip() for x in os.getenv("SITE_ALLOWED_ORIGINS","").split(",") if x.strip())
# Sent on every response. The site runs only same-origin scripts (plus inline speculation rules) and
# Google Fonts; inline style attributes are still used by generated pages, so style-src keeps 'unsafe-inline'.
CSP = "; ".join((
    "default-src 'self'",
    "script-src 'self' 'inline-speculation-rules' https://connect.facebook.net https://www.googletagmanager.com",
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
    "font-src 'self' https://fonts.gstatic.com",
    "img-src 'self' data: https://www.facebook.com https://www.google-analytics.com https://region1.google-analytics.com",
    "connect-src 'self' https://connect.facebook.net https://www.facebook.com https://www.googletagmanager.com https://www.google-analytics.com https://region1.google-analytics.com https://analytics.google.com",
    "form-action 'self'",
    "frame-ancestors 'none'",
    "base-uri 'self'",
    "object-src 'none'",
    "upgrade-insecure-requests",
))
SECURITY_HEADERS = (
    ("Content-Security-Policy", CSP),
    ("Strict-Transport-Security", "max-age=31536000"),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "strict-origin-when-cross-origin"),
    ("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=(), usb=(), browsing-topics=()"),
    ("Cross-Origin-Opener-Policy", "same-origin"),
    ("X-Frame-Options", "DENY"),
)
def response(start, status, body=b"", content_type="text/html; charset=utf-8", headers=()):
    if isinstance(body,str): body = body.encode("utf-8")
    start(status,[("Content-Type",content_type),("Content-Length",str(len(body))),*SECURITY_HEADERS,*headers])
    return [body]
def notice(start,status,title,message):
    body=f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>{html.escape(title)}</title><link rel="stylesheet" href="/assets/design/tokens/tokens.css"><link rel="stylesheet" href="/assets/design/lab/shell.css"><link rel="stylesheet" href="/assets/design/lab/specimen.css"><main class="wrap section"><h1>{html.escape(title)}</h1><p>{html.escape(message)}</p><p><a href="/contact-us/#contact-form">Return to the contact form</a></p></main></html>'
    return response(start,status,body,headers=[("Cache-Control","no-store")])
def thank_you(start):
    banner=(PUBLIC/"assets/design/components/cookie-consent-banner.html").read_text(encoding="utf-8")
    title="Thank you"
    message="Your enquiry has been sent to our team."
    body=(f'<!doctype html><html lang="en-IN" data-theme="light"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
          f'<meta name="robots" content="noindex"><title>{title} - LogarithmMedia</title>'
          '<script defer src="/assets/theme.js"></script>'
          '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
          '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500&family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&display=swap">'
          '<link rel="stylesheet" href="/assets/design/tokens/tokens.css">'
          '<link rel="stylesheet" href="/assets/production.css">'
          '<link rel="stylesheet" href="/assets/design/components/cookie-consent.css">'
          '<script defer src="/assets/design/components/cookie-consent.js"></script>'
          '<script defer src="/assets/design/components/facebook-pixel.js"></script>'
          '<script defer src="/assets/design/components/google-tag-manager.js"></script></head><body class="lm-cookie-thank-you">'
          + banner + f'<main><h1>{title}</h1><p>{message}</p><p><a href="/contact-us/">Return to the contact page</a></p><button class="lm-cookie-settings" type="button" aria-controls="lm-cookie-banner">Cookie settings</button></main>'
          + '</body></html>')
    return response(start,"200 OK",body,headers=[("Cache-Control","no-store")])
def limited(key):
    now=time.monotonic()
    with RATE_LOCK:
        for address,events in list(RATE_LIMIT.items()):
            while events and now-events[0]>600: events.popleft()
            if not events: RATE_LIMIT.pop(address,None)
        events=RATE_LIMIT.setdefault(key,deque())
        if len(events)>=5: return True
        events.append(now)
        return False
def send_email(fields):
    host=os.environ["SMTP_HOST"]
    sender=os.environ["SMTP_FROM"]
    if not EMAIL.fullmatch(sender): raise ValueError("Invalid SMTP_FROM")
    mode=os.getenv("SMTP_SECURITY","starttls").lower()
    if mode not in ("starttls","ssl","none"): raise ValueError("Invalid SMTP_SECURITY")
    # Plain SMTP is permitted only for the explicitly configured local test relay.
    if mode=="none" and host not in ("localhost","127.0.0.1","::1"): raise ValueError("SMTP encryption required")
    port=int(os.getenv("SMTP_PORT","465" if mode=="ssl" else "587"))
    msg=EmailMessage()
    msg["From"]=sender
    msg["To"]=RECIPIENT
    msg["Reply-To"]=fields["email"]
    msg["Subject"]="New LogarithmMedia website enquiry"
    msg.set_content("\n".join(f"{key.replace('_',' ').title()}: {value}" for key,value in fields.items()))
    context=ssl.create_default_context()
    conn=smtplib.SMTP_SSL(host,port,timeout=15,context=context) if mode=="ssl" else smtplib.SMTP(host,port,timeout=15)
    with conn as smtp:
        if mode=="starttls": smtp.starttls(context=context)
        user=os.getenv("SMTP_USER")
        if user: smtp.login(user,os.environ["SMTP_PASSWORD"])
        smtp.send_message(msg,from_addr=sender,to_addrs=[RECIPIENT])
def contact(environ,start):
    if environ["REQUEST_METHOD"]!="POST": return response(start,"405 Method Not Allowed","Method not allowed",headers=[("Allow","POST")])
    origin=environ.get("HTTP_ORIGIN")
    if origin and origin not in ALLOWED_ORIGINS: return notice(start,"403 Forbidden","Unable to submit","Open the contact form on our website and try again.")
    if environ.get("HTTP_SEC_FETCH_SITE")=="cross-site": return notice(start,"403 Forbidden","Unable to submit","Open the contact form on our website and try again.")
    if environ.get("CONTENT_TYPE","").split(";")[0]!="application/x-www-form-urlencoded": return notice(start,"415 Unsupported Media Type","Unable to submit","Please use the contact form.")
    try:
        size=int(environ.get("CONTENT_LENGTH","0"))
        if size<1 or size>MAX_BODY: raise ValueError()
        data=parse_qs(environ["wsgi.input"].read(size).decode("utf-8"),keep_blank_values=True,max_num_fields=20)
        consultation = "name" in data
        limits = CONSULTATION_FIELDS if consultation else FIELDS
        allowed = (*limits,"company_url","service") if consultation else (*limits,"company_url")
        if any(k not in allowed or (k != "service" and len(v)!=1) for k,v in data.items()): raise ValueError()
        fields={k:data.get(k,[""])[0].strip() for k in limits}
        if any(len(fields[k])>limit for k,limit in limits.items()): raise ValueError()
        required = ("name","email") if consultation else ("first_name","last_name","email","message")
        if not all(fields[k] for k in required) or not EMAIL.fullmatch(fields["email"]): raise ValueError()
        if any("\x00" in value for value in fields.values()): raise ValueError()
        if any("\r" in fields[k] or "\n" in fields[k] for k in limits if k!="message"): raise ValueError()
        if consultation:
            services = data.get("service",[])
            if len(set(services))!=len(services) or any(service not in SERVICES for service in services): raise ValueError()
            fields["services"] = ", ".join(services)
        if data.get("company_url",[""])[0]: raise ValueError()
    except (ValueError,UnicodeError):
        return notice(start,"400 Bad Request","Please check your details","Complete the required fields with a valid email address.")
    # Coolify's reverse proxy terminates TLS. Trust only the configured proxy header if enabled.
    key=environ.get("REMOTE_ADDR","unknown")
    if os.getenv("TRUST_PROXY")=="1":
        key=environ.get("HTTP_X_FORWARDED_FOR",key).split(",")[-1].strip()
    if limited(key): return notice(start,"429 Too Many Requests","Please try again later","Too many submissions were received. Try again in a few minutes.")
    try:
        send_email(fields)
    except (OSError,ValueError,KeyError,smtplib.SMTPException):
        return notice(start,"503 Service Unavailable","Your enquiry could not be sent","Please try again or email contact@logarithmmedia.com directly.")
    return response(start,"303 See Other",headers=[("Location","/contact-us/thank-you/?lead=1"),("Cache-Control","no-store")])
def application(environ,start):
    path=environ.get("PATH_INFO","/")
    method=environ.get("REQUEST_METHOD","GET")
    if path=="/healthz": return response(start,"200 OK","ok\n","text/plain; charset=utf-8")
    if os.getenv("CANONICAL_HOST_ENFORCE")=="1":
        host=environ.get("HTTP_HOST","").lower()
        scheme=environ.get("HTTP_X_FORWARDED_PROTO",environ.get("wsgi.url_scheme","http")) if os.getenv("TRUST_PROXY")=="1" else environ.get("wsgi.url_scheme","http")
        if host!="logarithmmedia.com" or scheme!="https":
            return response(start,"301 Moved Permanently",headers=[("Location","https://logarithmmedia.com"+quote(path,safe="/") + (("?"+environ["QUERY_STRING"]) if environ.get("QUERY_STRING") else ""))])
    if path=="/api/contact": return contact(environ,start)
    if method not in ("GET","HEAD"): return response(start,"405 Method Not Allowed","Method not allowed",headers=[("Allow","GET, HEAD")])
    if path=="/contact-us/thank-you/": return thank_you(start)
    redirect=REDIRECTS.get(path)
    if path.startswith("/pxl-template/"): redirect="/"
    if not redirect and not path.endswith("/"):
        redirect=REDIRECTS.get(path+"/")
        if (PUBLIC/path.lstrip("/")/"index.html").is_file(): redirect=path+"/"
    if redirect: return response(start,"301 Moved Permanently",headers=[("Location",redirect)])
    if path.startswith(("/assets/","/wp-content/")) or path.endswith((".xml",".txt",".html")) or path.endswith("/"):
        target=(PUBLIC / path.lstrip("/")).resolve()
        if not target.is_relative_to(PUBLIC.resolve()) or target.name=="redirects.json": return response(start,"404 Not Found","Page not found")
        if path.endswith("/"): target=target/"index.html"
        if target.is_file():
            content_type=mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            if content_type.startswith("text/"): content_type+="; charset=utf-8"
            payload=target.read_bytes()
            if method=="HEAD":
                start("200 OK",[("Content-Type",content_type),("Content-Length",str(len(payload))),*SECURITY_HEADERS])
                return [b""]
            return response(start,"200 OK",payload,content_type)
    return response(start,"404 Not Found","<!doctype html><title>Page not found</title><h1>Page not found</h1><p><a href='/'>Return home</a></p>")
if __name__=="__main__":
    with make_server("127.0.0.1",int(os.getenv("PORT","8080")),application) as server:
        server.serve_forever()
