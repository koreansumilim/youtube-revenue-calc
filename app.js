/* ==========================================================================
   TubeLedger — YouTube Revenue Calculator
   Calculation logic + UI
   --------------------------------------------------------------------------
   Checked: 2026-12-22
   - Watch Page ads (long-form): creator keeps 55% of net revenue
     (YouTube Help · YouTube partner earnings overview)
   - Shorts: creator keeps 45% of the Creator Pool revenue allocated to them;
     from 2027-02-01 a channel needs ≥ 10,000,000 qualified Shorts views in
     the last 90 days to earn Shorts ad + Premium revenue for that month
   - Commerce Product Module (memberships, Super Chat, Super Stickers,
     Super Thanks): creator keeps 70% of net revenue
   - YouTube Premium: distributed by member watch time; included in RPM
   - YPP thresholds: 500 subs + 3,000 watch hrs or 3M Shorts views (fan funding)
     / 1,000 subs + 4,000 watch hrs or 10M Shorts views (ad revenue)
   - RPM benchmarks: AIR Media-Tech, 300 channels, May 2025–May 2026
   All amounts in USD.
   ========================================================================== */
(function () {
  'use strict';

  var CFG = window.YOUTUBE_REVENUE_CONFIG || {};

  var POLICY = {
    standardDate: '2026-12-22',
    adShareLong: 0.55,
    adShareShorts: 0.45,
    fanFundingShare: 0.70,
    shortsRule: { effective: '2027-02-01', qualifiedViews90d: 10000000 },
    ypp: {
      fanFunding: { subs: 500, watchHours: 3000, shortsViews: 3000000 },
      ads: { subs: 1000, watchHours: 4000, shortsViews: 10000000 }
    },
    niches: [
      { key: 'median', name: 'All-niche median', rpm: 2.30, cpm: null, viewsFor1000: 435000 },
      { key: 'education', name: 'Education & Science', rpm: 10.22, cpm: 5.91, viewsFor1000: 98000 },
      { key: 'transport', name: 'Transport', rpm: 5.69, cpm: 5.88, viewsFor1000: 176000 },
      { key: 'lifestyle', name: 'Lifestyle', rpm: 2.98, cpm: 5.32, viewsFor1000: 336000 },
      { key: 'news', name: 'News & Politics', rpm: 2.60, cpm: 4.51, viewsFor1000: 385000 },
      { key: 'entertainment', name: 'Entertainment', rpm: 2.43, cpm: 3.98, viewsFor1000: 412000 },
      { key: 'crafting', name: 'Crafting & Handmade', rpm: 2.39, cpm: 3.42, viewsFor1000: 418000 },
      { key: 'gadgets', name: 'Gadgets & Tech', rpm: 2.33, cpm: 5.73, viewsFor1000: 430000 },
      { key: 'music', name: 'Music', rpm: 2.28, cpm: 4.05, viewsFor1000: 439000 },
      { key: 'food', name: 'Food & Cooking', rpm: 2.25, cpm: 4.04, viewsFor1000: 445000 },
      { key: 'gaming', name: 'Gaming', rpm: 2.05, cpm: 4.05, viewsFor1000: 487000 },
      { key: 'business', name: 'Business & Finance', rpm: 2.01, cpm: 4.84, viewsFor1000: 498000 }
    ]
  };

  /* ------------------------------------------------------------------ *
   *  Utilities
   * ------------------------------------------------------------------ */
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function numOf(v) {
    var n = Number(String(v == null ? '' : v).replace(/[^0-9.\-]/g, ''));
    return isFinite(n) ? n : 0;
  }
  function clamp(v, min, max) { v = Number(v); if (!isFinite(v)) return min; return Math.max(min, Math.min(max, v)); }
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function fmtUsd(n) {
    var v = Math.round((Number(n) || 0) * 100) / 100;
    return '$' + v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }
  function fmtInt(n) { return Math.round(Number(n) || 0).toLocaleString('en-US'); }
  function fmtPct(x) {
    if (!(x > 0)) return '0%';
    return (Math.round(x * 10) / 10).toLocaleString('en-US', { maximumFractionDigits: 1 }) + '%';
  }
  function nicheByKey(key) {
    for (var i = 0; i < POLICY.niches.length; i++) if (POLICY.niches[i].key === key) return POLICY.niches[i];
    return null;
  }

  /* ------------------------------------------------------------------ *
   *  Pure calculation
   * ------------------------------------------------------------------ */
  function calcYouTube(raw) {
    raw = raw || {};
    var lfViews = Math.max(0, numOf(raw.lfViews));
    var lfRpm = Math.max(0, numOf(raw.lfRpm));
    var shortsViews = Math.max(0, numOf(raw.shortsViews));
    var shortsRpm = Math.max(0, numOf(raw.shortsRpm));
    var deals = Math.max(0, numOf(raw.deals));
    var dealRate = Math.max(0, numOf(raw.dealRate));
    var members = Math.max(0, numOf(raw.members));
    var memberPrice = Math.max(0, numOf(raw.memberPrice));
    var superchat = Math.max(0, numOf(raw.superchat));
    var other = Math.max(0, numOf(raw.other));

    var longform = lfViews / 1000 * lfRpm;
    var shorts = shortsViews / 1000 * shortsRpm;
    var sponsors = deals * dealRate;
    var membersGross = members * memberPrice;
    var membersNet = membersGross * POLICY.fanFundingShare;
    var fanfunding = superchat * POLICY.fanFundingShare;
    var total = longform + shorts + sponsors + membersNet + fanfunding + other;
    var totalViews = lfViews + shortsViews;
    var blendedRpm = totalViews > 0 ? total / totalViews * 1000 : 0;
    var viewsFor1000 = blendedRpm > 0 ? 1000 / blendedRpm * 1000 : 0;

    function share(v) { return total > 0 ? v / total * 100 : 0; }

    return {
      input: {
        lfViews: lfViews, lfRpm: lfRpm, shortsViews: shortsViews, shortsRpm: shortsRpm,
        deals: deals, dealRate: dealRate, members: members, memberPrice: memberPrice,
        superchat: superchat, other: other
      },
      longform: longform,
      grossLongform: longform / POLICY.adShareLong,
      shorts: shorts,
      sponsors: sponsors,
      membersGross: membersGross,
      membersNet: membersNet,
      fanfunding: fanfunding,
      other: other,
      total: total,
      monthly: total,
      yearly: total * 12,
      totalViews: totalViews,
      blendedRpm: blendedRpm,
      viewsFor1000: viewsFor1000,
      shares: {
        longform: share(longform), shorts: share(shorts), sponsors: share(sponsors),
        members: share(membersNet), fanfunding: share(fanfunding), other: share(other)
      }
    };
  }

  /* ------------------------------------------------------------------ *
   *  DOM
   * ------------------------------------------------------------------ */
  var PAIRS = [
    ['lf-views-range', 'lf-views'], ['lf-rpm-range', 'lf-rpm'],
    ['shorts-views-range', 'shorts-views'], ['shorts-rpm-range', 'shorts-rpm'],
    ['deals-count-range', 'deals-count'], ['deal-rate-range', 'deal-rate'],
    ['members-range', 'members'], ['member-price-range', 'member-price'],
    ['superchat-range', 'superchat'], ['other-range', 'other']
  ];

  function readForm() {
    function v(id) { var el = document.getElementById(id); return el ? el.value : 0; }
    return {
      lfViews: v('lf-views'), lfRpm: v('lf-rpm'),
      shortsViews: v('shorts-views'), shortsRpm: v('shorts-rpm'),
      deals: v('deals-count'), dealRate: v('deal-rate'),
      members: v('members'), memberPrice: v('member-price'),
      superchat: v('superchat'), other: v('other')
    };
  }

  function setText(id, text) { var el = document.getElementById(id); if (el) el.textContent = text; }
  function setBar(id, pct) { var el = document.getElementById(id); if (el) el.style.width = Math.max(0, Math.min(100, pct)).toFixed(1) + '%'; }

  function render() {
    var res = calcYouTube(readForm());

    setText('total-monthly', fmtUsd(res.monthly));
    var totEl = document.getElementById('total-monthly');
    if (totEl) totEl.innerHTML = esc(fmtUsd(res.monthly)) + '<span>/month</span>';
    setText('total-yearly', fmtUsd(res.yearly));
    setText('blended-rpm', fmtUsd(res.blendedRpm));

    setText('amt-longform', fmtUsd(res.longform));
    setText('amt-shorts', fmtUsd(res.shorts));
    setText('amt-sponsors', fmtUsd(res.sponsors));
    setText('amt-members', fmtUsd(res.membersNet));
    setText('amt-fanfunding', fmtUsd(res.fanfunding));
    setText('amt-other', fmtUsd(res.other));

    setBar('bar-longform', res.shares.longform);
    setBar('bar-shorts', res.shares.shorts);
    setBar('bar-sponsors', res.shares.sponsors);
    setBar('bar-members', res.shares.members);
    setBar('bar-fanfunding', res.shares.fanfunding);
    setBar('bar-other', res.shares.other);

    setText('share-longform', fmtPct(res.shares.longform));
    setText('share-shorts', fmtPct(res.shares.shorts));
    setText('share-sponsors', fmtPct(res.shares.sponsors));
    setText('share-members', fmtPct(res.shares.members));
    setText('share-fanfunding', fmtPct(res.shares.fanfunding));
    setText('share-other', fmtPct(res.shares.other));

    setText('gross-longform', fmtUsd(res.grossLongform));
    setText('gross-members', fmtUsd(res.membersGross));

    if (res.viewsFor1000 > 0) {
      setText('views-for-1000', '≈ ' + fmtInt(res.viewsFor1000) + ' total views / month');
      setText('milestone-sub', 'total views per month (long-form + Shorts) at your blended RPM of ' + fmtUsd(res.blendedRpm) + '. Mix the formats however you like.');
    } else {
      setText('views-for-1000', '—');
      setText('milestone-sub', 'Add views and RPM (or other income) to see how many views $1,000 a month takes at this mix.');
    }

    var note = document.getElementById('result-note');
    if (note) {
      note.textContent = 'Estimates only — taxes are not deducted. Long-form ads assume YouTube\'s 55% share is already inside your RPM; memberships and Super Chat apply YouTube\'s 70% share to the gross amounts you enter.';
    }
  }

  /* Range ↔ number sync */
  function syncFromRange(rangeEl) {
    var id = rangeEl.id;
    for (var i = 0; i < PAIRS.length; i++) {
      if (PAIRS[i][0] === id) {
        var numEl = document.getElementById(PAIRS[i][1]);
        if (numEl) numEl.value = rangeEl.value;
        if (PAIRS[i][1] === 'lf-rpm') markCustomNiche();
        return;
      }
    }
  }
  function syncFromNumber(numEl) {
    var id = numEl.id;
    for (var i = 0; i < PAIRS.length; i++) {
      if (PAIRS[i][1] === id) {
        var rangeEl = document.getElementById(PAIRS[i][0]);
        if (rangeEl) {
          var min = numOf(rangeEl.getAttribute('min')), max = numOf(rangeEl.getAttribute('max'));
          rangeEl.value = String(clamp(numOf(numEl.value), min, max));
        }
        if (id === 'lf-rpm') markCustomNiche();
        return;
      }
    }
  }
  function markCustomNiche() {
    var sel = document.getElementById('niche');
    if (sel && sel.value !== 'custom') sel.value = 'custom';
  }

  /* Share link */
  function setVal(id, v) { var el = document.getElementById(id); if (el && v != null) el.value = v; }
  function setPair(rangeId, numId, v) {
    setVal(numId, v);
    var r = document.getElementById(rangeId);
    if (r) r.value = String(clamp(numOf(v), numOf(r.getAttribute('min')), numOf(r.getAttribute('max'))));
  }
  function setUrlQuery() {
    if (!history.replaceState) return;
    var f = readForm();
    var q = [
      'lv=' + Math.round(numOf(f.lfViews)), 'lr=' + numOf(f.lfRpm),
      'sv=' + Math.round(numOf(f.shortsViews)), 'sr=' + numOf(f.shortsRpm),
      'dc=' + numOf(f.deals), 'dr=' + numOf(f.dealRate),
      'mm=' + numOf(f.members), 'mp=' + numOf(f.memberPrice),
      'sc=' + numOf(f.superchat), 'ot=' + numOf(f.other)
    ].join('&');
    try { history.replaceState(null, '', '?' + q + location.hash); } catch (e) { /* ignore */ }
  }
  function applyQuery() {
    var p = new URLSearchParams(location.search);
    if (!p.toString()) return;
    if (p.has('lv')) setPair('lf-views-range', 'lf-views', p.get('lv'));
    if (p.has('lr')) setPair('lf-rpm-range', 'lf-rpm', p.get('lr'));
    if (p.has('sv')) setPair('shorts-views-range', 'shorts-views', p.get('sv'));
    if (p.has('sr')) setPair('shorts-rpm-range', 'shorts-rpm', p.get('sr'));
    if (p.has('dc')) setPair('deals-count-range', 'deals-count', p.get('dc'));
    if (p.has('dr')) setPair('deal-rate-range', 'deal-rate', p.get('dr'));
    if (p.has('mm')) setPair('members-range', 'members', p.get('mm'));
    if (p.has('mp')) setPair('member-price-range', 'member-price', p.get('mp'));
    if (p.has('sc')) setPair('superchat-range', 'superchat', p.get('sc'));
    if (p.has('ot')) setPair('other-range', 'other', p.get('ot'));
    var sel = document.getElementById('niche');
    if (sel) sel.value = 'custom';
  }

  function resetForm() {
    setPair('lf-views-range', 'lf-views', 100000);
    setPair('lf-rpm-range', 'lf-rpm', 2.30);
    setPair('shorts-views-range', 'shorts-views', 300000);
    setPair('shorts-rpm-range', 'shorts-rpm', 0.10);
    setPair('deals-count-range', 'deals-count', 1);
    setPair('deal-rate-range', 'deal-rate', 1200);
    setPair('members-range', 'members', 50);
    setPair('member-price-range', 'member-price', 4.99);
    setPair('superchat-range', 'superchat', 40);
    setPair('other-range', 'other', 100);
    var sel = document.getElementById('niche');
    if (sel) sel.value = 'median';
    render(); setUrlQuery();
  }

  function toast(msg) {
    var el = document.getElementById('toast'); if (!el) return;
    el.textContent = msg; el.hidden = false;
    clearTimeout(toast._t);
    toast._t = setTimeout(function () { el.hidden = true; }, 2200);
  }
  function copyText(text, done) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { toast(done); }, function () { fallbackCopy(text, done); });
    } else { fallbackCopy(text, done); }
  }
  function fallbackCopy(text, done) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text; ta.setAttribute('readonly', '');
      ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select();
      document.execCommand('copy'); document.body.removeChild(ta);
      toast(done);
    } catch (e) { toast('Copy failed — select the text manually.'); }
  }

  function summaryText() {
    var res = calcYouTube(readForm());
    return [
      'TubeLedger — YouTube Revenue Calculator',
      'Monthly: ' + fmtUsd(res.monthly) + ' · Yearly: ' + fmtUsd(res.yearly) + ' · Blended RPM: ' + fmtUsd(res.blendedRpm),
      'Long-form: ' + fmtUsd(res.longform) + ' · Shorts: ' + fmtUsd(res.shorts) + ' · Sponsors: ' + fmtUsd(res.sponsors),
      'Memberships: ' + fmtUsd(res.membersNet) + ' · Super Chat/Thanks: ' + fmtUsd(res.fanfunding) + ' · Other: ' + fmtUsd(res.other),
      'Views for $1,000/month at this mix: ' + fmtInt(res.viewsFor1000)
    ].join('\n');
  }

  /* Recommended product card (English tool — own product only) */
  function renderPromo() {
    var slot = document.getElementById('promo-slot');
    if (!slot) return;
    var p = CFG.promoCard || {};
    if (p.enabled && p.url) {
      slot.hidden = false;
      slot.setAttribute('data-slot-state', 'active');
      var bullets = Array.isArray(p.bullets) && p.bullets.length
        ? '<ul class="promo-bullets">' + p.bullets.map(function (b) { return '<li>' + esc(b) + '</li>'; }).join('') + '</ul>' : '';
      slot.innerHTML =
        '<aside class="promo-card" id="promo-card" aria-label="' + esc(p.title || 'Recommended product') + '">' +
          (p.kicker ? '<span class="promo-kicker">' + esc(p.kicker) + '</span>' : '') +
          '<h3 class="promo-title">' + esc(p.title || '') + '</h3>' +
          '<p class="promo-desc">' + esc(p.description || '') + '</p>' + bullets +
          (p.note ? '<p class="promo-note">' + esc(p.note) + '</p>' : '') +
          '<a class="btn btn-primary promo-cta" id="promo-cta" href="' + esc(p.url) + '" target="_blank" rel="' + esc(p.rel || 'noopener sponsored') + '">' + esc(p.ctaLabel || 'See details') + '</a>' +
        '</aside>';
    } else {
      slot.hidden = true; slot.setAttribute('data-slot-state', 'off'); slot.innerHTML = '';
    }
  }

  /* Editor's tip inset (vidIQ affiliate — tied to the RPM benchmark table) */
  function renderAffiliate() {
    var slot = document.getElementById('affiliate-slot');
    if (!slot) return;
    var a = CFG.affiliateCard || {};
    if (a.enabled && a.url) {
      slot.hidden = false;
      slot.setAttribute('data-slot-state', 'active');
      slot.innerHTML =
        '<aside class="editor-tip" id="affiliate-tip" aria-label="Editor&#39;s tip">' +
          '<p class="editor-tip-line">' +
            (a.tag ? '<span class="editor-tip-tag">' + esc(a.tag) + '</span> ' : '') +
            '<span class="editor-tip-text">' + esc(a.question || '') + ' ' + esc(a.text || '') + '</span> ' +
            '<a class="editor-tip-link" id="affiliate-cta" href="' + esc(a.url) + '" target="_blank" rel="' + esc(a.rel || 'noopener sponsored') + '">' + esc(a.ctaLabel || 'Try vidIQ free →') + '</a>' +
          '</p>' +
          (a.note ? '<p class="editor-tip-note">' + esc(a.note) + '</p>' : '') +
        '</aside>';
    } else {
      slot.hidden = true; slot.setAttribute('data-slot-state', 'off'); slot.innerHTML = '';
    }
  }

  function init() {
    if (!$('#calc-form')) return;
    applyQuery();

    var form = $('#calc-form');
    form.addEventListener('submit', function (e) { e.preventDefault(); render(); setUrlQuery(); });
    form.addEventListener('input', function (e) {
      var t = e.target;
      if (!t) return;
      if (t.type === 'range') syncFromRange(t);
      else if (t.type === 'number') syncFromNumber(t);
      render(); setUrlQuery();
    });
    form.addEventListener('change', function (e) {
      if (e.target && e.target.id === 'niche') {
        var n = nicheByKey(e.target.value);
        if (n) { setPair('lf-rpm-range', 'lf-rpm', n.rpm); render(); setUrlQuery(); }
      }
    });

    var reset = $('#calc-reset'); if (reset) reset.addEventListener('click', resetForm);
    var copyBtn = $('#copy-result'); if (copyBtn) copyBtn.addEventListener('click', function () { copyText(summaryText(), 'Result copied.'); });
    var linkBtn = $('#copy-link'); if (linkBtn) linkBtn.addEventListener('click', function () { copyText(location.href.split('#')[0] + location.search, 'Link copied.'); });

    renderPromo();
    renderAffiliate();
    render();
  }

  window.YouTubeRevenueCalc = {
    POLICY: POLICY,
    calcYouTube: calcYouTube,
    fmtUsd: fmtUsd
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
