# TubeLedger — YouTube Revenue Calculator

- Live: https://koreansumilim.github.io/youtube-revenue-calc/
- Slug: `youtube-revenue-calc`
- Launched 2026-12-22 · English web tool

## What it does

- Two-panel "studio console": monthly long-form views & RPM, Shorts views & RPM, sponsored videos & average fee,
  channel members & price, Super Chat/Thanks, other income → estimated **monthly / yearly revenue**, per-source
  breakdown with share bars, **blended RPM**, and the total views needed for $1,000/month at the same mix.
- Revenue-share rules used (checked 2026-12-22):
  - Watch Page long-form ads: creator keeps **55%** of net revenue
  - Shorts: **45%** of the Creator Pool allocation; from **Feb 1, 2027** a channel needs ≥ **10M qualified Shorts views
    in the last 90 days** to earn Shorts ad + Premium revenue for that month
  - Commerce Product Module (memberships, Super Chat, Super Stickers, Super Thanks): **70%** of net revenue
  - YouTube Premium: distributed by watch time (included in RPM)
  - YPP thresholds: 500 subs + 3,000 watch hrs or 3M Shorts views (fan funding) / 1,000 + 4,000 hrs or 10M Shorts views (ads)
- Benchmarks: AIR Media-Tech 300-channel study (May 2025 – May 2026) — median RPM by niche; all-niche median **$2.30**,
  Education & Science $10.22, Gaming $2.05, Business & Finance $2.01; median monetized playback rate 53%.
  The niche selector loads the benchmark RPM into the calculator.

## Design & monetization

- Layout: **two-panel slider console + stacked revenue bars** (distinct from the Korean receipt / pill-tab tools)
- Palette: frost-blue paper · teal · coral · sunflower · lavender
- Recommended product card below the result: **ShopWidget Pack $12** — `https://standby76.gumroad.com/l/shop-widgets-pack`
  (`rel="noopener sponsored"`, `promoCard.enabled` toggle). No Coupang banners anywhere (English tool rule).
- Editor's tip inset right below the "Median RPM by niche" benchmark table: **vidIQ affiliate** —
  `https://vidiq.com/tubeledger` (`rel="noopener sponsored"`, `target="_blank"`, `affiliateCard.enabled` toggle),
  one-line natural tip + small gray disclosure "Affiliate link — we may earn a commission at no extra cost to you."
  (vidIQ Affiliate Center custom URL `vidiq.com/tubeledger`, Associate 15% lifetime, PayPal `standb2me@naver.com`).
- SEO: title/description/keywords, canonical, OG/Twitter (en_US), JSON-LD FAQPage (10) + WebApplication,
  `google-site-verification`, `robots.txt`, `sitemap.xml`

## Files

```
index.html   · static page (console, revenue share, RPM benchmarks + vidIQ editor tip inset, guide, FAQ, sources)
styles.css   · frost-blue console styling
app.js       · POLICY (shares, niches, YPP) · calcYouTube · range/number sync · promo + affiliate render
config.js    · siteUrl + promoCard + affiliateCard settings (no build step)
tests/verify.py · local Playwright verification (72/72)
previews/    · og.png, result.png, promo.png, benchmarks.png, mobile captures
```

## Verify

```bash
python3 tests/verify.py   # 72/72 passed (2026-12-22)
```

## Sources

- YouTube Help — YouTube partner earnings overview: https://support.google.com/youtube/answer/72902?hl=en
- YouTube Help — YouTube Shorts monetization policies: https://support.google.com/youtube/answer/12504220
- YouTube Help — Understand ad revenue insights (CPM vs RPM): https://support.google.com/youtube/answer/9314357?hl=en
- YouTube for Creators — Earn revenue with ads & YouTube Premium: https://www.youtube.com/creators/earn/ads-and-premium/
- YouTube Blog — YouTube Partner Program, explained: https://blog.youtube/creator-and-artist-stories/youtube-partner-program-explained/
- AIR Media-Tech — YouTube RPM calculator 2026: real data from 300 channels:
  https://air.io/en/air-data-findings/how-much-does-youtube-really-pay-in-2026-real-rpm-data-from-300-channels
