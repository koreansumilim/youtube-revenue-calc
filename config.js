/* ==========================================================================
   TubeLedger — YouTube Revenue Calculator (AdSense · Shorts · Sponsors)
   --------------------------------------------------------------------------
   Edit this file to change the site URL or the recommended-product card.
   No build step: GitHub Pages serves these files as-is.

   1) siteUrl   — canonical · og:url · og:image · share links
   2) promoCard — recommended product card below the result (English tool: own product only)
   3) affiliateCard — one-line Editor's tip inset right below the RPM benchmark table (vidIQ affiliate)
   4) crossLink — optional secondary cross-link (off by default)
   5) Revenue-share rates, Creator Pool rules and benchmarks live in app.js POLICY
   ========================================================================== */
window.YOUTUBE_REVENUE_CONFIG = {
  siteName: 'TubeLedger — YouTube Revenue Calculator',
  publisherName: 'TubeLedger',
  siteUrl: 'https://koreansumilim.github.io/youtube-revenue-calc/',
  updated: '2026-12-22',

  /* Recommended-product card (natural, palette-matched tip card below the result).
     English tool — own product card only. */
  promoCard: {
    enabled: true,
    kicker: '💡 Creator side toolkit',
    title: 'Turn your audience into customers — put a storefront next to your channel',
    description: 'ShopWidget Pack — 5 plug-and-play storefront widgets (flash-sale countdown bar, free-shipping progress bar, social-proof toast, sticky mobile CTA, 5-star review carousel) for Shopify, Imweb and Cafe24. Sell merch, presets or digital products to the viewers you already have.',
    bullets: ['5 copy-paste widgets', 'Shopify · Imweb · Cafe24', 'One-time $12'],
    ctaLabel: 'See ShopWidget Pack ($12)',
    url: 'https://standby76.gumroad.com/l/shop-widgets-pack',
    note: 'One-time payment · Instant download · Made by Seoul Local Lab',
    rel: 'noopener sponsored'
  },

  /* Editor's tip inset — sits right below the "Median RPM by niche" benchmark table.
     One-line natural tip + small gray affiliate disclosure. */
  affiliateCard: {
    enabled: true,
    tag: "Editor's tip",
    question: 'Want to see your real RPM against these benchmarks?',
    text: "vidIQ's free extension shows live RPM, CTR, and impressions inside YouTube Studio.",
    ctaLabel: 'Try vidIQ free →',
    url: 'https://vidiq.com/tubeledger',
    note: 'Affiliate link — we may earn a commission at no extra cost to you.',
    rel: 'noopener sponsored'
  },

  /* Optional secondary cross-link card (kept disabled by default). */
  crossLink: {
    enabled: false,
    label: 'SellerStack Lab — compare seller AI & SaaS tools (free)',
    url: 'https://koreansumilim.github.io/seller-tool-hub/'
  }
};
