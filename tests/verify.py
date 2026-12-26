#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TubeLedger — YouTube Revenue Calculator · 로컬 Playwright 전수 검증

실행 (프로젝트 루트 기준):
    python3 tests/verify.py
"""
import json
import math
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PREVIEWS = os.path.join(ROOT, "previews")
REPORT_PATH = os.path.join(HERE, "report.json")
TODAY = "2026-12-22"
DEPLOY_URL = "https://koreansumilim.github.io/youtube-revenue-calc/"
PROMO_URL = "https://standby76.gumroad.com/l/shop-widgets-pack"
VIDIQ_URL = "https://vidiq.com/tubeledger"
VIDIQ_DISCLOSURE = "Affiliate link — we may earn a commission at no extra cost to you."

BUNDLED_LIBS = "/workspace/.local/chromium-deps/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(BUNDLED_LIBS):
    cur = os.environ.get("LD_LIBRARY_PATH", "")
    if BUNDLED_LIBS not in cur:
        os.environ["LD_LIBRARY_PATH"] = BUNDLED_LIBS + (":" + cur if cur else "")

from playwright.sync_api import sync_playwright  # noqa: E402

KST = timezone(timedelta(hours=9))
results = []
metrics = {}


def check(cid, name, cond, detail=""):
    ok = bool(cond)
    results.append({"id": cid, "name": name, "ok": ok, "detail": str(detail)[:500]})
    print(f"[{'PASS' if ok else 'FAIL'}] {cid} — {name}" + (f" :: {detail}" if detail else ""))
    return ok


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close(); return port


def start_server():
    port = free_port()
    proc = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 10
    while time.time() < end:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return proc, f"http://127.0.0.1:{port}"
        time.sleep(0.1)
    raise RuntimeError("server did not start")


class ConsoleTracker:
    def __init__(self, base_origin):
        self.base_origin = base_origin
        self.console_errors = []; self.page_errors = []; self.external_requests = []; self.failed_requests = []

    def attach(self, page, label=""):
        def on_console(msg):
            if msg.type == "error":
                self.console_errors.append(f"{label}: {msg.text}")

        def on_pageerror(err):
            self.page_errors.append(f"{label}: {err}")

        def on_request(req):
            url = req.url
            if url.startswith("data:") or url.startswith("blob:"):
                return
            if not url.startswith(self.base_origin):
                (self.external_requests.append(f"{label}: {url}") if ("goatcounter" not in url and "gc.zgo.at" not in url) else None)

        def on_failed(req):
            if req.url.startswith("data:"):
                return
            self.failed_requests.append(f"{label}: {req.url}")

        page.on("console", on_console); page.on("pageerror", on_pageerror)
        page.on("request", on_request); page.on("requestfailed", on_failed)


def overflow_info(page):
    return page.evaluate("""() => {
        const de = document.documentElement; const win = window.innerWidth; const offenders = [];
        document.querySelectorAll('body *').forEach(el => {
            const cs = getComputedStyle(el);
            if (cs.display === 'none' || cs.visibility === 'hidden') return;
            const r = el.getBoundingClientRect();
            if (r.width > 0 && (r.right > win + 1 || r.left < -1)) {
                offenders.push({tag: el.tagName, cls: el.className && String(el.className).slice(0, 60), left: Math.round(r.left), right: Math.round(r.right)});
            }
        });
        return {docScrollWidth: de.scrollWidth, innerWidth: win, offenders: offenders.slice(0, 8)};
    }""")


def hide_toast(page):
    page.evaluate("() => { const t = document.querySelector('#toast'); if (t) t.hidden = true; }")


def static_header(page, on):
    page.evaluate("(on) => { const h = document.querySelector('.site-header'); if (h) h.style.position = on ? 'static' : ''; }", on)


def make_og_image(browser, path):
    html = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>
      * { box-sizing: border-box; margin: 0; padding: 0; }
      body { width: 1200px; height: 630px; overflow: hidden; font-family: "Segoe UI", "Liberation Sans", Arial, sans-serif; background: #EEF4FC; }
      .wrap { position: relative; width: 100%; height: 100%; padding: 50px 70px; display: flex; flex-direction: column; justify-content: space-between;
        background: radial-gradient(620px 430px at 100% 0%, #EAE8FB, transparent 66%), radial-gradient(600px 400px at 0% 100%, #D8F0EA, transparent 66%), #EEF4FC; }
      .topline { display:flex; justify-content:space-between; font-size:16px; font-weight:800; letter-spacing:1px; color:#6B7B90; border-top:3px solid #1D2A3A; border-bottom:1px solid #BFD2E6; padding:10px 0; }
      .brand { display:flex; align-items:center; gap:14px; font-weight:900; font-size:29px; color:#1D2A3A; margin-top:18px; }
      .mark { width:56px; height:56px; border-radius:16px; background:#14685D; display:flex; align-items:center; justify-content:center; }
      .eyebrow { display:inline-block; margin-top:12px; padding:9px 18px; border-radius:999px; background:#FFFFFF; border:1px solid #D8E4F1; color:#14685D; font-weight:800; font-size:19px; }
      h1 { font-weight:900; font-size:64px; line-height:1.12; letter-spacing:-3px; color:#1D2A3A; margin-top:12px; }
      h1 em { font-style:normal; color:#1F8A7C; }
      p.sub { margin-top:10px; font-size:22px; color:#3C4C61; font-weight:600; }
      .chips { display:flex; gap:11px; margin-top:16px; flex-wrap:wrap; }
      .chips span { font-size:18px; font-weight:800; padding:8px 16px; border-radius:999px; border:1px solid #D8E4F1; background:#FFFFFF; color:#3C4C61; }
      .chips span:nth-child(1){ background:#D8F0EA; border-color:#B9E2D8; color:#14685D; }
      .chips span:nth-child(2){ background:#FBE3DE; border-color:#F4C5BD; color:#B94A3E; }
      .chips span:nth-child(3){ background:#FCF0D2; border-color:#EFD9A2; color:#AC7B17; }
      .chips span:nth-child(4){ background:#EAE8FB; border-color:#D2CEF5; color:#5B56B8; }
      .stack { position:absolute; right:62px; top:150px; width:320px; background:#FFFFFF; border:1.5px solid #BFD2E6; border-radius:18px; padding:20px 22px; box-shadow:0 22px 40px -26px rgba(28,54,90,.5); }
      .stack small { display:block; font-size:12px; font-weight:800; color:#6B7B90; letter-spacing:1px; text-transform:uppercase; }
      .stack b { display:block; font-size:34px; font-weight:900; color:#14685D; margin-top:2px; letter-spacing:-1px; }
      .srow { margin-top:10px; font-size:13px; font-weight:800; color:#3C4C61; }
      .strack { height:7px; border-radius:999px; background:#D8E4F1; overflow:hidden; margin-top:3px; }
      .sfill { height:100%; border-radius:999px; }
      .st { font-size:11px; color:#6B7B90; font-weight:700; float:right; margin-top:-18px; }
    </style></head><body><div class="wrap">
      <div>
        <div class="topline"><span>YouTube Revenue Calculator</span><span>AdSense · Shorts · Sponsors</span><span>FREE TOOL</span></div>
        <div class="brand"><span class="mark"><svg width="34" height="34" viewBox="0 0 40 40" fill="none"><path d="M14 11l15 9-15 9z" fill="#FFF3D6"/><circle cx="30" cy="30" r="6.5" fill="#F0B44C"/><path d="M30 27v6M27 30h6" stroke="#1F6F66" stroke-width="2" stroke-linecap="round"/></svg></span>TubeLedger</div>
        <div class="eyebrow">Long-form ads 55% · Shorts 45% · Members &amp; Super Chat 70%</div>
        <h1 style="max-width:700px">What does your YouTube channel <em>really earn</em>?</h1>
        <p class="sub">Monthly revenue stack · blended RPM · views needed for $1,000/mo</p>
      </div>
      <div class="chips"><span>Long-form ads 55%</span><span>Shorts 45%</span><span>Members &amp; Super Chat 70%</span><span>Feb 1, 2027 Shorts rule</span></div>
      <div class="stack"><small>Estimated revenue / month</small><b>$1,762.65</b>
        <div class="srow">Long-form <span class="st">13%</span><div class="strack"><div class="sfill" style="width:13%;background:#1F8A7C"></div></div></div>
        <div class="srow">Sponsorships <span class="st">68.1%</span><div class="strack"><div class="sfill" style="width:68.1%;background:#E0A93A"></div></div></div>
        <div class="srow">Memberships <span class="st">9.9%</span><div class="strack"><div class="sfill" style="width:9.9%;background:#7B76D9"></div></div></div>
      </div>
    </div></body></html>"""
    page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
    page.set_content(html, wait_until="load")
    page.wait_for_timeout(200)
    page.screenshot(path=path)
    page.close()


# ----------------------------------------------------------------------------
# Independent Python reference model
# ----------------------------------------------------------------------------
def r2(x):
    return math.floor(x * 100 + 0.5 + 1e-9) / 100


def fmt_usd(n):
    v = r2(n)
    return "$" + f"{v:,.2f}"


def ref_yt(c):
    lf_views = max(0, c.get("lfViews", 0)); lf_rpm = max(0, c.get("lfRpm", 0))
    sv = max(0, c.get("shortsViews", 0)); sr = max(0, c.get("shortsRpm", 0))
    deals = max(0, c.get("deals", 0)); dr = max(0, c.get("dealRate", 0))
    members = max(0, c.get("members", 0)); mp = max(0, c.get("memberPrice", 0))
    sc = max(0, c.get("superchat", 0)); other = max(0, c.get("other", 0))
    longform = lf_views / 1000 * lf_rpm
    shorts = sv / 1000 * sr
    sponsors = deals * dr
    members_gross = members * mp
    members_net = members_gross * 0.70
    fan = sc * 0.70
    total = longform + shorts + sponsors + members_net + fan + other
    tv = lf_views + sv
    rpm = total / tv * 1000 if tv > 0 else 0
    views1000 = 1000 / rpm * 1000 if rpm > 0 else 0
    return {"longform": longform, "grossLongform": longform / 0.55, "shorts": shorts, "sponsors": sponsors,
            "membersGross": members_gross, "membersNet": members_net, "fanfunding": fan, "other": other,
            "total": total, "yearly": total * 12, "blendedRpm": rpm, "viewsFor1000": views1000,
            "shares": {"longform": (longform / total * 100 if total > 0 else 0), "shorts": (shorts / total * 100 if total > 0 else 0),
                       "sponsors": (sponsors / total * 100 if total > 0 else 0), "members": (members_net / total * 100 if total > 0 else 0),
                       "fanfunding": (fan / total * 100 if total > 0 else 0), "other": (other / total * 100 if total > 0 else 0)}}


BASE = {"lfViews": 100000, "lfRpm": 2.30, "shortsViews": 300000, "shortsRpm": 0.10, "deals": 1, "dealRate": 1200,
        "members": 50, "memberPrice": 4.99, "superchat": 40, "other": 100}


def case(**kw):
    c = dict(BASE); c.update(kw); return c


CASES = [
    case(),
    case(lfViews=0, shortsViews=0, deals=0, members=0, superchat=0, other=0),
    case(lfViews=1000000, lfRpm=10.22),
    case(lfRpm=0),
    case(lfViews=50000, lfRpm=5.69, shortsViews=2000000, shortsRpm=0.05),
    case(deals=4, dealRate=3500, members=500, memberPrice=9.99, superchat=250, other=800),
    case(members=0, superchat=0, deals=0, other=0),
    case(lfViews=2500000, lfRpm=20, shortsViews=5000000, shortsRpm=1, deals=10, dealRate=10000, members=2000, memberPrice=49.99, superchat=2000, other=5000),
    case(lfViews=1, lfRpm=0.01, shortsViews=7, shortsRpm=0.03),
    case(deals=3, dealRate=0, other=0, lfRpm=2.05, lfViews=487000),
    case(members=1, memberPrice=4.99, superchat=4, other=0, deals=0, lfViews=0, shortsViews=0),
    case(lfViews=12345, lfRpm=3.33, shortsViews=67890, shortsRpm=0.12, deals=2, dealRate=777, members=17, memberPrice=7.5, superchat=33, other=45),
]

MOCK_PROMO_OFF = """window.YOUTUBE_REVENUE_CONFIG = { siteName: 'TubeLedger', publisherName: 'TubeLedger', siteUrl: 'https://koreansumilim.github.io/youtube-revenue-calc/', promoCard: { enabled: false, title: '', description: '', bullets: [], ctaLabel: '', url: '' }, affiliateCard: { enabled: false, url: '' } };"""


def main():
    started = datetime.now(KST)
    os.makedirs(PREVIEWS, exist_ok=True)
    server, base = start_server()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--no-sandbox"])

            def fetch(path):
                with urllib.request.urlopen(base + "/" + path, timeout=20) as r:
                    return r.status, r.headers.get("Content-Type", ""), r.read()

            st, ct, html_bytes = fetch("")
            html = html_bytes.decode("utf-8")
            check("static.root", "index.html HTTP 200 text/html", st == 200 and "text/html" in ct and len(html_bytes) > 20000, f"{st} {ct} {len(html_bytes)}b")
            for path, want in [("styles.css", "css"), ("app.js", "javascript"), ("config.js", "javascript"), ("robots.txt", "text/plain"), ("sitemap.xml", "xml")]:
                st, ct, body = fetch(path)
                check("static." + path, f"{path} HTTP 200 ({want})", st == 200 and want in ct, f"{st} {ct} {len(body)}b")
            check("static.nojekyll", ".nojekyll empty file", os.path.exists(os.path.join(ROOT, ".nojekyll")) and os.path.getsize(os.path.join(ROOT, ".nojekyll")) == 0)

            _, _, robots = fetch("robots.txt"); robots = robots.decode()
            check("seo.robots", "robots.txt Allow + Sitemap", "User-agent: *" in robots and "Allow: /" in robots and DEPLOY_URL + "sitemap.xml" in robots)
            _, _, sm = fetch("sitemap.xml"); smx = sm.decode()
            check("seo.sitemap", "sitemap.xml loc = deploy URL · lastmod 2026-12-22", f"<loc>{DEPLOY_URL}</loc>" in smx and "<lastmod>2026-12-22</lastmod>" in smx)

            title = re.search(r"<title>(.*?)</title>", html, re.S).group(1).replace("&amp;", "&")
            check("seo.title", "title: YouTube Revenue Calculator (2027) — AdSense, Shorts, Sponsors & Membership Income", all(k in title for k in ["YouTube Revenue Calculator (2027)", "AdSense", "Shorts", "Sponsors", "Membership"]), title)
            desc = re.search(r'<meta name="description" content="(.*?)"', html, re.S).group(1)
            check("seo.description", "description: 55%·45%·70%·Feb 1, 2027·10M qualified views·median RPM", all(k in desc for k in ["55%", "45%", "70%", "Feb 1, 2027", "10M qualified views", "RPM benchmarks"]), f"{len(desc)}자")
            check("seo.canonical", "canonical = deploy URL", f'<link rel="canonical" href="{DEPLOY_URL}">' in html)
            check("seo.og", "OG title/description/url/image/type/locale en_US", all(x in html for x in ['property="og:title"', 'property="og:description"', f'property="og:url" content="{DEPLOY_URL}"', f'property="og:image" content="{DEPLOY_URL}previews/og.png"', 'property="og:type" content="website"', 'property="og:locale" content="en_US"']))
            check("seo.twitter", "twitter summary_large_image card", 'name="twitter:card" content="summary_large_image"' in html and 'name="twitter:image"' in html)
            check("seo.verify_meta", "google-site-verification meta tag", '<meta name="google-site-verification" content="mgAqCzNkf-Hafx-MFRhesnmiX5JUXHTx2pTtI01GIb0" />' in html)
            check("seo.lang", "html lang=en + robots index,follow", '<html lang="en">' in html and 'name="robots" content="index, follow"' in html)

            blocks = re.findall(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', html, re.S)
            lds = [json.loads(b) for b in blocks]
            faq_ld = next((x for x in lds if x.get("@type") == "FAQPage"), None)
            app_ld = next((x for x in lds if x.get("@type") == "WebApplication"), None)
            check("seo.jsonld.faq", "JSON-LD FAQPage 10 questions", faq_ld is not None and len(faq_ld["mainEntity"]) == 10, f"{len(faq_ld['mainEntity']) if faq_ld else 0}")
            check("seo.jsonld.app", "JSON-LD WebApplication + free offer + inLanguage en", app_ld is not None and app_ld.get("url") == DEPLOY_URL and app_ld.get("inLanguage") == "en" and app_ld.get("offers", {}).get("price") == "0")
            faq_html = html.split('id="faq"')[1].split("</section>")[0]
            vis_q = re.findall(r"<summary>(.*?)</summary>", faq_html)
            ld_q = [q["name"] for q in faq_ld["mainEntity"]] if faq_ld else []
            check("seo.faq_match", "Visible FAQ 10 questions ↔ JSON-LD questions exact match", len(vis_q) == 10 and [v.replace("&amp;", "&") for v in vis_q] == ld_q, f"{len(vis_q)} vs {len(ld_q)}")
            site_src = html + open(os.path.join(ROOT, "config.js"), encoding="utf-8").read() + open(os.path.join(ROOT, "app.js"), encoding="utf-8").read() + open(os.path.join(ROOT, "styles.css"), encoding="utf-8").read()
            check("content.no_coupang", "English tool: no Coupang string anywhere in HTML/CSS/JS/config", "coupang" not in site_src.lower())

            # ---------------- desktop ----------------
            ctx = browser.new_context(viewport={"width": 1280, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
            tracker = ConsoleTracker(base)
            page = ctx.new_page(); tracker.attach(page, "desktop")
            page.goto(base, wait_until="load"); page.wait_for_timeout(300)

            pol = page.evaluate("() => window.YouTubeRevenueCalc.POLICY")
            check("policy.constants", "POLICY: 55% long-form · 45% Shorts · 70% fan funding · Shorts 10M/90d rule from 2027-02-01",
                  pol["adShareLong"] == 0.55 and pol["adShareShorts"] == 0.45 and pol["fanFundingShare"] == 0.70
                  and pol["shortsRule"]["effective"] == "2027-02-01" and pol["shortsRule"]["qualifiedViews90d"] == 10000000
                  and pol["standardDate"] == "2026-12-22", f"{pol['adShareLong']}/{pol['adShareShorts']}/{pol['fanFundingShare']}")
            niches = pol["niches"]
            check("policy.niches", "니치 벤치마크 12행(전체 중위 $2.30 · Education $10.22 · Gaming $2.05 · Business $2.01)",
                  len(niches) == 12 and niches[0]["rpm"] == 2.30 and next(n for n in niches if n["key"] == "education")["rpm"] == 10.22
                  and next(n for n in niches if n["key"] == "gaming")["rpm"] == 2.05 and next(n for n in niches if n["key"] == "business")["rpm"] == 2.01,
                  f"{len(niches)}")
            ypp = pol["ypp"]
            check("policy.ypp", "YPP: fan funding 500 subs/3,000h/3M Shorts · ads 1,000 subs/4,000h/10M Shorts",
                  ypp["fanFunding"] == {"subs": 500, "watchHours": 3000, "shortsViews": 3000000} and ypp["ads"] == {"subs": 1000, "watchHours": 4000, "shortsViews": 10000000})

            ok_cnt = 0; bad = ""
            for i, c in enumerate(CASES):
                ref = ref_yt(c)
                js = page.evaluate("(c) => window.YouTubeRevenueCalc.calcYouTube(c)", c)
                keys = ["longform", "grossLongform", "shorts", "sponsors", "membersGross", "membersNet", "fanfunding", "other", "total", "yearly", "blendedRpm", "viewsFor1000"]
                same = all(abs(js[k] - ref[k]) < 1e-6 for k in keys) and all(abs(js["shares"][k] - ref["shares"][k]) < 1e-6 for k in ref["shares"])
                ok_cnt += 1 if same else 0
                if not same:
                    bad = f"case {i}: js={ {k: js[k] for k in keys} } ref={ref} case={c}"
                    check(f"engine.case.{i}", f"calcYouTube case {i}", False, bad)
            check("engine.cases", f"calcYouTube 독립 Python 대조 {len(CASES)}케이스", ok_cnt == len(CASES), f"{ok_cnt}/{len(CASES)} {bad}")

            # default DOM
            check("dom.default_total", "기본값 → $1,762.65/month · $21,151.80/year · blended RPM $4.41",
                  "$1,762.65" in page.inner_text("#total-monthly") and page.inner_text("#total-yearly") == "$21,151.80" and page.inner_text("#blended-rpm") == "$4.41",
                  f"{page.inner_text('#total-monthly')} / {page.inner_text('#total-yearly')} / {page.inner_text('#blended-rpm')}")
            check("dom.default_parts", "구성: long-form $230.00 · Shorts $30.00 · sponsors $1,200.00 · members $174.65 · fan funding $28.00 · other $100.00",
                  page.inner_text("#amt-longform") == "$230.00" and page.inner_text("#amt-shorts") == "$30.00" and page.inner_text("#amt-sponsors") == "$1,200.00"
                  and page.inner_text("#amt-members") == "$174.65" and page.inner_text("#amt-fanfunding") == "$28.00" and page.inner_text("#amt-other") == "$100.00",
                  f"{page.inner_text('#amt-longform')} {page.inner_text('#amt-shorts')} {page.inner_text('#amt-members')}")
            check("dom.default_shares", "비중: long-form 13% · sponsors 68.1% · members 9.9% · shorts 1.7% · fan 1.6% · other 5.7%",
                  page.inner_text("#share-longform") == "13%" and page.inner_text("#share-sponsors") == "68.1%" and page.inner_text("#share-members") == "9.9%"
                  and page.inner_text("#share-shorts") == "1.7%" and page.inner_text("#share-fanfunding") == "1.6%" and page.inner_text("#share-other") == "5.7%",
                  f"{page.inner_text('#share-longform')} {page.inner_text('#share-sponsors')} {page.inner_text('#share-members')}")
            check("dom.default_gross", "gross ad spend before 55% share ≈ $418.18 · members pay $249.50", page.inner_text("#gross-longform") == "$418.18" and page.inner_text("#gross-members") == "$249.50", f"{page.inner_text('#gross-longform')} / {page.inner_text('#gross-members')}")
            check("dom.default_milestone", "views for $1,000/mo at this mix ≈ 226,931 views/month", "226,931" in page.inner_text("#views-for-1000"), page.inner_text("#views-for-1000"))
            check("dom.default_bars", "수익 구성 바 6개 렌더(각 width > 0)", all(page.evaluate("(id) => parseFloat(document.getElementById(id).style.width)", "bar-" + k) > 0 for k in ["longform", "shorts", "sponsors", "members", "fanfunding", "other"]))
            check("dom.default_note", "세금 미반영·70% 적용 안내 문구", "taxes are not deducted" in page.inner_text("#result-note") and "70%" in page.inner_text("#result-note"), page.inner_text("#result-note"))

            # interactions: number input, niche select, range slider, reset
            page.fill("#lf-views", "500000"); page.wait_for_timeout(120)
            ref = ref_yt(case(lfViews=500000))
            check("dom.views_500k", "long-form 50만 뷰 → $1,150.00 · 합계 $2,682.65 · blended RPM $6.71",
                  page.inner_text("#amt-longform") == "$1,150.00" and "$2,682.65" in page.inner_text("#total-monthly") and page.inner_text("#blended-rpm") == fmt_usd(ref["blendedRpm"]),
                  f"{page.inner_text('#amt-longform')} / {page.inner_text('#total-monthly')} / {page.inner_text('#blended-rpm')}")
            check("dom.range_follows_number", "숫자 입력 → 슬라이더 동기화(500000)", page.input_value("#lf-views-range") == "500000", page.input_value("#lf-views-range"))
            page.select_option("#niche", "education"); page.wait_for_timeout(120)
            check("dom.niche_education", "니치 Education 선택 → RPM 10.22 · long-form $5,110.00 · 합계 $6,642.65",
                  page.input_value("#lf-rpm") == "10.22" and page.inner_text("#amt-longform") == "$5,110.00" and "$6,642.65" in page.inner_text("#total-monthly"),
                  f"{page.input_value('#lf-rpm')} / {page.inner_text('#amt-longform')} / {page.inner_text('#total-monthly')}")
            page.fill("#lf-rpm", "3.5"); page.wait_for_timeout(120)
            check("dom.custom_rpm", "RPM 직접 입력 → 니치 select 'custom' 전환 · long-form $1,750.00", page.input_value("#niche") == "custom" and page.inner_text("#amt-longform") == "$1,750.00", f"{page.input_value('#niche')} / {page.inner_text('#amt-longform')}")
            page.evaluate("() => { const r = document.getElementById('shorts-views-range'); r.value = '1000000'; r.dispatchEvent(new Event('input', { bubbles: true })); }")
            page.wait_for_timeout(120)
            check("dom.slider_input", "Shorts 슬라이더 1,000,000 이동 → 숫자 1000000 · Shorts $100.00", page.input_value("#shorts-views") == "1000000" and page.inner_text("#amt-shorts") == "$100.00", f"{page.input_value('#shorts-views')} / {page.inner_text('#amt-shorts')}")
            page.fill("#superchat", "100"); page.wait_for_timeout(120)
            check("dom.superchat_70", "Super Chat $100 → 70% 적용 $70.00", page.inner_text("#amt-fanfunding") == "$70.00", page.inner_text("#amt-fanfunding"))
            page.fill("#members", "100"); page.fill("#member-price", "9.99"); page.wait_for_timeout(120)
            check("dom.members_70", "멤버 100명 × $9.99 → gross $999.00 · 70% $699.30", page.inner_text("#gross-members") == "$999.00" and page.inner_text("#amt-members") == "$699.30", f"{page.inner_text('#gross-members')} / {page.inner_text('#amt-members')}")
            page.fill("#deals-count", "2"); page.fill("#deal-rate", "1500"); page.wait_for_timeout(120)
            check("dom.sponsors", "브랜드 딜 2건 × $1,500 → $3,000.00", page.inner_text("#amt-sponsors") == "$3,000.00")
            page.click("#calc-reset"); page.wait_for_timeout(120)
            check("dom.reset", "Reset → 기본 $1,762.65 · RPM 2.3 · niche median", "$1,762.65" in page.inner_text("#total-monthly") and abs(float(page.input_value("#lf-rpm")) - 2.3) < 1e-9 and page.input_value("#niche") == "median", f"{page.inner_text('#total-monthly')} / {page.input_value('#lf-rpm')} / {page.input_value('#niche')}")

            # zero-income edge
            page.fill("#lf-views", "0"); page.fill("#shorts-views", "0"); page.fill("#deals-count", "0"); page.fill("#members", "0"); page.fill("#superchat", "0"); page.fill("#other", "0"); page.wait_for_timeout(120)
            check("dom.zero", "모든 수입 0 → $0.00 · milestone '—' · 오류 없음", "$0.00" in page.inner_text("#total-monthly") and page.inner_text("#views-for-1000") == "—" and page.inner_text("#blended-rpm") == "$0.00", f"{page.inner_text('#total-monthly')} / {page.inner_text('#views-for-1000')}")
            page.click("#calc-reset"); page.wait_for_timeout(100)

            # copy result / link
            page.click("#copy-result"); page.wait_for_timeout(200)
            clip = page.evaluate("() => navigator.clipboard.readText()")
            check("dom.copy_result", "Copy result → TubeLedger·Monthly $1,762.65·Yearly $21,151.80·Blended RPM", all(t in clip for t in ["TubeLedger", "$1,762.65", "$21,151.80", "$4.41", "Long-form", "Sponsors", "Views for $1,000/month"]), clip[:160].replace("\n", " | "))
            hide_toast(page)
            page.fill("#lf-views", "250000"); page.wait_for_timeout(100)
            page.click("#copy-link"); page.wait_for_timeout(200)
            link_clip = page.evaluate("() => navigator.clipboard.readText()")
            check("dom.copy_link", "Copy link → lv=250000·lr=2.3 포함", "lv=250000" in link_clip and "lr=2.3" in link_clip, link_clip[-140:])
            hide_toast(page)

            # query restore
            q = "?lv=500000&lr=5&sv=1000000&sr=0.2&dc=2&dr=1500&mm=100&mp=9.99&sc=100&ot=250"
            page.goto(base + "/" + q, wait_until="load"); page.wait_for_timeout(250)
            ref = ref_yt({"lfViews": 500000, "lfRpm": 5, "shortsViews": 1000000, "shortsRpm": 0.2, "deals": 2, "dealRate": 1500, "members": 100, "memberPrice": 9.99, "superchat": 100, "other": 250})
            check("dom.query_restore", "쿼리 복원 → 합계·연간·blended RPM 독립 모델 일치",
                  fmt_usd(ref["total"]) in page.inner_text("#total-monthly") and page.inner_text("#total-yearly") == fmt_usd(ref["yearly"]) and page.inner_text("#blended-rpm") == fmt_usd(ref["blendedRpm"]) and page.input_value("#niche") == "custom",
                  f"{page.inner_text('#total-monthly')} vs {fmt_usd(ref['total'])} · {page.inner_text('#blended-rpm')} vs {fmt_usd(ref['blendedRpm'])}")
            page.goto(base, wait_until="load"); page.wait_for_timeout(250)

            # content facts
            shares_txt = page.inner_text("#shares")
            check("content.shares", "수익 배분 섹션: 55%/45%/70% · February 1, 2027 · 10 million qualified Shorts views · 90 days", all(t in shares_txt for t in ["55%", "45%", "70%", "February 1, 2027", "10 million qualified Shorts views", "90 days"]))
            bench_txt = page.inner_text("#benchmarks")
            check("content.benchmarks", "RPM 벤치마크 표: Education $10.22 · Gaming $2.05 · all-niche $2.30 · 300 channels",
                  page.locator("#benchmarks .rpm-table tbody tr").count() == 12 and all(t in bench_txt for t in ["$10.22", "$2.05", "$2.01", "$2.30", "300 channels", "53%"]), page.locator("#benchmarks .rpm-table tbody tr").count())

            # promo card
            check("promo.default", "기본: 추천 카드 노출(ShopWidget Pack $12) · CTA gumroad/shop-widgets-pack · rel noopener sponsored · _blank",
                  page.locator("#promo-card").is_visible() and page.get_attribute("#promo-cta", "href") == PROMO_URL and page.get_attribute("#promo-cta", "target") == "_blank" and page.get_attribute("#promo-cta", "rel") == "noopener sponsored",
                  page.get_attribute("#promo-cta", "href"))
            promo_txt = page.inner_text("#promo-card")
            check("promo.copy", "추천 카드: Creator side toolkit · ShopWidget Pack · $12 · 5 widgets · Shopify", all(t in promo_txt for t in ["Creator side toolkit", "ShopWidget Pack", "$12", "5 copy-paste widgets", "Shopify"]), promo_txt.replace("\n", " | ")[:160])
            res_box = page.locator("#result-card").bounding_box(); promo_box = page.locator("#promo-card").bounding_box()
            check("promo.position", "추천 카드가 결과 카드 하단에 배치(겹침 없음)", promo_box["y"] >= res_box["y"] + res_box["height"] - 1, f"result bottom={res_box['y'] + res_box['height']:.0f} promo y={promo_box['y']:.0f}")
            cfg_src = open(os.path.join(ROOT, "config.js"), encoding="utf-8").read()
            check("promo.config", "config.js promoCard enabled:true · url shop-widgets-pack · 쿠팡 문자열 없음", "enabled: true" in cfg_src and PROMO_URL in cfg_src and "coupang" not in cfg_src.lower())

            # vidIQ editor-tip inset (below the RPM benchmark table)
            check("affiliate.default", "벤치마크 표 아래 vidIQ 에디터 팁 노출 · CTA href https://vidiq.com/tubeledger · target _blank · rel noopener sponsored",
                  page.locator("#affiliate-tip").is_visible() and page.get_attribute("#affiliate-cta", "href") == VIDIQ_URL
                  and page.get_attribute("#affiliate-cta", "target") == "_blank" and page.get_attribute("#affiliate-cta", "rel") == "noopener sponsored",
                  page.get_attribute("#affiliate-cta", "href"))
            aff_txt = page.inner_text("#affiliate-tip")
            check("affiliate.copy", "에디터 팁 문구: Editor's tip · real RPM against these benchmarks · vidIQ · live RPM, CTR, and impressions · Try vidIQ free",
                  all(t in aff_txt for t in ["Editor's tip", "real RPM against these benchmarks", "vidIQ", "live RPM, CTR, and impressions", "Try vidIQ free"]), aff_txt.replace("\n", " | ")[:200])
            check("affiliate.disclosure", "작은 회색 제휴 고지 문구", VIDIQ_DISCLOSURE in aff_txt)
            aff_inside = page.evaluate("() => document.querySelector('#benchmarks .table-card').contains(document.querySelector('#affiliate-tip'))")
            table_box = page.locator("#benchmarks .rpm-table").bounding_box()
            aff_box = page.locator("#affiliate-tip").bounding_box()
            check("affiliate.position", "에디터 팁이 RPM 벤치마크 표 바로 아래(같은 카드 내부) · 표 하단보다 아래 · 겹침 없음",
                  aff_inside and aff_box["y"] >= table_box["y"] + table_box["height"] - 1, f"table bottom={table_box['y'] + table_box['height']:.0f} tip y={aff_box['y']:.0f} inside={aff_inside}")
            check("affiliate.config", "config.js affiliateCard enabled:true · url vidiq.com/tubeledger · rel noopener sponsored · promoCard 유지",
                  "affiliateCard" in cfg_src and VIDIQ_URL in cfg_src and "noopener sponsored" in cfg_src and PROMO_URL in cfg_src and "enabled: true" in cfg_src)
            check("affiliate.slot", "index.html #benchmarks 안에 affiliate-slot · 초기 hidden 마크업", 'id="affiliate-slot"' in html and html.count('id="affiliate-slot"') == 1)

            # ---------------- layout desktop ----------------
            def layout_checks(pg, label, expected_w):
                ov = overflow_info(pg)
                metrics[label + "_landing"] = ov
                check(f"layout.{label}.landing", f"{label} initial view horizontal scroll 0 ({expected_w}px)", ov["docScrollWidth"] <= expected_w and ov["innerWidth"] == expected_w and not ov["offenders"], f"scrollWidth={ov['docScrollWidth']} / inner={ov['innerWidth']} / offenders={len(ov['offenders'])}")
                pg.evaluate("() => document.querySelectorAll('details').forEach(d => d.open = true)")
                pg.wait_for_timeout(100)
                ov2 = overflow_info(pg)
                check(f"layout.{label}.faq_open", f"{label} all FAQ open horizontal scroll 0", ov2["docScrollWidth"] <= expected_w and not ov2["offenders"], f"scrollWidth={ov2['docScrollWidth']} / offenders={len(ov2['offenders'])}")
                pg.evaluate("() => document.querySelectorAll('details').forEach(d => d.open = false)")

            page.evaluate("() => window.scrollTo(0, 0)"); page.wait_for_timeout(100)
            layout_checks(page, "desktop", 1280)
            page.screenshot(path=os.path.join(PREVIEWS, "landing.png"))
            page.locator("#result-card").screenshot(path=os.path.join(PREVIEWS, "result.png"))
            page.locator("#promo-card").screenshot(path=os.path.join(PREVIEWS, "promo.png"))
            page.locator("#benchmarks .table-card").scroll_into_view_if_needed(); page.wait_for_timeout(100)
            page.locator("#benchmarks .table-card").screenshot(path=os.path.join(PREVIEWS, "benchmarks.png"))
            page.evaluate("() => window.scrollTo(0, 0)"); page.wait_for_timeout(100)

            # ---------------- mobile ----------------
            mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            mtracker = ConsoleTracker(base)
            mp = mctx.new_page(); mtracker.attach(mp, "mobile")
            mp.goto(base, wait_until="load"); mp.wait_for_timeout(250)
            static_header(mp, True)
            layout_checks(mp, "mobile", 390)
            check("layout.mobile.best", "모바일 기본 결과 $1,762.65", "$1,762.65" in mp.inner_text("#total-monthly"))
            check("affiliate.mobile", "모바일: vidIQ 에디터 팁 노출 · CTA href 유지", mp.locator("#affiliate-tip").is_visible() and mp.get_attribute("#affiliate-cta", "href") == VIDIQ_URL)
            mp.locator("#affiliate-tip").scroll_into_view_if_needed(); mp.wait_for_timeout(100)
            ov_tip = overflow_info(mp)
            check("layout.mobile.affiliate_overflow", "모바일 벤치마크·vidIQ 팁 위치에서 가로 스크롤 0", ov_tip["docScrollWidth"] <= 390 and not ov_tip["offenders"], f"scrollWidth={ov_tip['docScrollWidth']} / offenders={len(ov_tip['offenders'])}")
            mp.evaluate("() => window.scrollTo(0, 0)"); mp.wait_for_timeout(100)
            mp.screenshot(path=os.path.join(PREVIEWS, "mobile_landing.png"))
            mp.locator("#result-card").scroll_into_view_if_needed(); mp.wait_for_timeout(120)
            mp.screenshot(path=os.path.join(PREVIEWS, "mobile_result.png"))
            ov_after = overflow_info(mp)
            check("layout.mobile.result_overflow", "모바일 결과·추천 카드 후 가로 스크롤 0", ov_after["docScrollWidth"] <= 390 and not ov_after["offenders"], f"scrollWidth={ov_after['docScrollWidth']} / offenders={len(ov_after['offenders'])}")
            btn_h = mp.locator("#calc-submit").bounding_box()["height"]
            check("layout.mobile.tap_target", "모바일 Calculate 버튼 높이 44px 이상", btn_h >= 44, f"{btn_h:.0f}px")

            # ---------------- promo off (config toggle) ----------------
            cctx = browser.new_context(viewport={"width": 1280, "height": 900})
            ctracker = ConsoleTracker(base)
            cp = cctx.new_page(); ctracker.attach(cp, "promo_off")
            cp.route("**/config.js", lambda route: route.fulfill(status=200, content_type="application/javascript", body=MOCK_PROMO_OFF))
            cp.goto(base, wait_until="load"); cp.wait_for_timeout(250)
            check("promo.toggle_off", "config.js promoCard.enabled=false → 추천 카드 hidden · data-slot-state off", cp.locator("#promo-slot").is_hidden() and cp.get_attribute("#promo-slot", "data-slot-state") == "off")
            check("affiliate.toggle_off", "config.js affiliateCard.enabled=false → 에디터 팁 hidden · data-slot-state off", cp.locator("#affiliate-slot").is_hidden() and cp.get_attribute("#affiliate-slot", "data-slot-state") == "off" and cp.locator("#affiliate-tip").count() == 0)
            cctx.close()

            # ---------------- runtime ----------------
            all_console = tracker.console_errors + mtracker.console_errors + ctracker.console_errors
            all_pageerr = tracker.page_errors + mtracker.page_errors + ctracker.page_errors
            all_ext = tracker.external_requests + mtracker.external_requests + ctracker.external_requests
            all_fail = tracker.failed_requests + mtracker.failed_requests + ctracker.failed_requests
            metrics.update({"console_errors": all_console, "page_errors": all_pageerr, "external_requests": all_ext, "failed_requests": all_fail})
            check("runtime.console", "Console errors 0", len(all_console) == 0, str(all_console[:5]))
            check("runtime.pageerror", "Page errors 0", len(all_pageerr) == 0, str(all_pageerr[:5]))
            check("runtime.external", "External network requests 0", len(all_ext) == 0, str(all_ext[:5]))
            check("runtime.failed", "Failed resource loads 0", len(all_fail) == 0, str(all_fail[:5]))

            og_path = os.path.join(PREVIEWS, "og.png")
            make_og_image(browser, og_path)
            check("preview.og", "OG image previews/og.png generated (1200×630)", os.path.exists(og_path) and os.path.getsize(og_path) > 8000, f"{os.path.getsize(og_path)}b")

            mctx.close(); ctx.close(); browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()

    passed = sum(1 for r in results if r["ok"])
    failed = len(results) - passed
    finished = datetime.now(KST)
    report = {"generated_at": finished.isoformat(), "today": TODAY, "deploy_url": DEPLOY_URL, "passed": passed, "failed": failed, "total": len(results), "metrics": metrics, "results": results}
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("\n" + "=" * 70)
    print(f"결과: {passed} / {len(results)} 통과 · 실패 {failed} · 소요 {(finished - started).total_seconds():.1f}s")
    if failed:
        print("실패 목록:")
        for r in results:
            if not r["ok"]:
                print(f" - {r['id']}: {r['name']} :: {r['detail']}")
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
