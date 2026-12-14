/* Joyia Box 3D measurement (Google Analytics 4 + Meta Pixel + Microsoft Clarity).
   GA4 + Meta Pixel live since 11 Dec 2026. If an ID is emptied, that tag stops loading.
   GA4 Measurement ID: looks like G-XXXXXXXXXX  (GA4 > Admin > Data streams > Web)
   Meta Pixel ID: 15-16 digits (Meta Events Manager > Data sources > Pixel)
   Clarity Project ID: ~10 lowercase letters/digits (clarity.microsoft.com > Settings > Overview). Empty = Clarity off. */
(function () {
  var GA_ID = 'G-38T98X9K11';
  var PIXEL_ID = '1020755041107624';
  var CLARITY_ID = 'zrm3pw5wtf'; // Microsoft Clarity project ID; empty = not loaded

  var gaOk = /^G-[A-Z0-9]{6,14}$/.test(GA_ID);
  var pxOk = /^[0-9]{10,20}$/.test(PIXEL_ID);
  var clOk = /^[a-z0-9]{8,12}$/.test(CLARITY_ID);
  if (!gaOk && !pxOk && !clOk) return;

  var w = window, d = document;

  if (gaOk) {
    w.dataLayer = w.dataLayer || [];
    w.gtag = function () { w.dataLayer.push(arguments); };
    w.gtag('js', new Date());
    w.gtag('config', GA_ID);
    var s = d.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(GA_ID);
    d.head.appendChild(s);
  }

  if (pxOk) {
    (function (f, b, e, v, n, t, s2) {
      if (f.fbq) return;
      n = f.fbq = function () { n.callMethod ? n.callMethod.apply(n, arguments) : n.queue.push(arguments); };
      if (!f._fbq) f._fbq = n;
      n.push = n; n.loaded = true; n.version = '2.0'; n.queue = [];
      t = b.createElement(e); t.async = true; t.src = v;
      s2 = b.getElementsByTagName(e)[0]; s2.parentNode.insertBefore(t, s2);
    })(w, d, 'script', 'https://connect.facebook.net/en_US/fbevents.js');
    w.fbq('init', PIXEL_ID);
    w.fbq('track', 'PageView');
  }

  if (clOk) {
    (function (c, l, a, r, i, t, y) {
      c[a] = c[a] || function () { (c[a].q = c[a].q || []).push(arguments); };
      t = l.createElement(r); t.async = 1; t.src = 'https://www.clarity.ms/tag/' + i;
      y = l.getElementsByTagName(r)[0]; y.parentNode.insertBefore(t, y);
    })(w, d, 'clarity', 'script', CLARITY_ID);
  }

  function cl() { if (clOk && w.clarity) w.clarity.apply(null, arguments); }
  function ga() { if (gaOk && w.gtag) w.gtag.apply(null, arguments); }
  function fb() { if (pxOk && w.fbq) w.fbq.apply(null, arguments); }

  // ---- Attribution: where did this visitor come from? (UTM first, else the referrer) ----
  var AK = 'jb3d_attr';
  function clean(v, n) { return String(v || '').toLowerCase().replace(/[^a-z0-9_.-]+/g, '-').replace(/^-+|-+$/g, '').slice(0, n || 40); }
  function readAttr() {
    var qs = new URLSearchParams(w.location.search);
    var a = { s: qs.get('utm_source'), m: qs.get('utm_medium'), c: qs.get('utm_campaign'), t: qs.get('utm_content') };
    if (!a.s) {
      var host = '';
      try { host = d.referrer ? new URL(d.referrer).hostname.replace(/^www\./, '') : ''; } catch (e) {}
      if (host && host.indexOf('joyiabox3d.com') === -1) {
        a.s = host; a.m = 'referral';
        if (/instagram\./.test(host)) { a.s = 'instagram'; a.m = 'social'; }
        else if (/facebook\.|fb\.com|messenger\./.test(host)) { a.s = 'facebook'; a.m = 'social'; }
        else if (/etsy\./.test(host)) { a.s = 'etsy'; a.m = 'referral'; }
        else if (/google\./.test(host)) { a.s = 'google'; a.m = 'organic'; }
        else if (/bing\./.test(host)) { a.s = 'bing'; a.m = 'organic'; }
      } else if (qs.get('fbclid')) { a.s = 'facebook'; a.m = 'social'; }
      else if (qs.get('gclid')) { a.s = 'google'; a.m = 'cpc'; }
    }
    return { s: clean(a.s), m: clean(a.m), c: clean(a.c, 60), t: clean(a.t, 60) };
  }
  var attr = null;
  try {
    var saved = w.sessionStorage.getItem(AK);
    var fresh = readAttr();
    // A new landing with real source info replaces the saved one; an internal page view keeps it.
    if (saved && !fresh.s) attr = JSON.parse(saved); else attr = fresh;
    if (!attr.s) attr.s = '(direct)';
    if (!attr.m) attr.m = attr.s === '(direct)' ? '(none)' : 'unknown';
    if (!saved || fresh.s) { attr.l = w.location.pathname; w.sessionStorage.setItem(AK, JSON.stringify(attr)); }
  } catch (e) { attr = attr || { s: '(direct)', m: '(none)', c: '', t: '' }; }
  function attrParams() {
    var p = { jb_source: attr.s, jb_medium: attr.m };
    if (attr.c) p.jb_campaign = attr.c;
    if (attr.t) p.jb_content = attr.t;
    if (attr.l) p.jb_landing = attr.l;
    return p;
  }
  function merge(a, b) { for (var k in b) if (Object.prototype.hasOwnProperty.call(b, k)) a[k] = b[k]; return a; }

  // GA4 client id, so a Stripe checkout can be matched to a GA visitor.
  var gaCid = '';
  if (gaOk) { try { w.gtag('get', GA_ID, 'client_id', function (id) { gaCid = String(id || ''); }); } catch (e) {} }

  // ---- Item helpers ----
  function money(txt) { var m = /\$\s?([0-9]+(?:\.[0-9]{1,2})?)/.exec(txt || ''); return m ? parseFloat(m[1]) : NaN; }
  function skuOf(el) {
    var card = el.closest ? el.closest('article[data-gallery]') : null;
    if (card) return card.getAttribute('data-gallery');
    var m = /\/p\/([a-z0-9-]+)\.html/.exec(w.location.pathname);
    return m ? m[1] : '';
  }
  // Product name for an element: the card it sits in, else the page heading.
  function productOf(el) {
    var card = el.closest ? el.closest('article.card, article.featured') : null;
    var h = card ? card.querySelector('h3') : d.querySelector('h1');
    var name = h && h.textContent ? h.textContent.replace(/\s+/g, ' ').trim() : (d.title || '');
    return name.slice(0, 100);
  }
  // Item for a buy link: name, sku, variant (each / set of 4 / ...), price.
  function itemOf(a) {
    var row = a.closest ? a.closest('.row') : null;
    var pe = row ? row.querySelector('.price') : null;
    var price = money(a.textContent);
    if (isNaN(price)) price = money(pe ? pe.textContent : '');
    var small = pe ? pe.querySelector('small') : null;
    var it = { item_id: skuOf(a) || undefined, item_name: productOf(a), quantity: 1 };
    if (small && small.textContent) it.item_variant = small.textContent.replace(/\s+/g, ' ').trim().slice(0, 40);
    else if (/\+\s*Chair/i.test(a.textContent || '')) it.item_variant = 'with chair';
    if (!isNaN(price)) it.price = price;
    return it;
  }

  // Thank-you page = the order was paid (Stripe redirects here after payment).
  var CK = 'jb3d_last_checkout';
  if (/\/thank-you(\.html)?$/.test(w.location.pathname)) {
    var q = new URLSearchParams(w.location.search);
    var sid = q.get('session_id') || '';
    var val = parseFloat(q.get('value') || q.get('amount') || '');
    var last = null;
    try { last = JSON.parse(w.localStorage.getItem(CK) || 'null'); } catch (e) {}
    // The last buy click (within 24h) tells us what was bought; the value is an estimate if the quantity was changed at checkout.
    if (last && (Date.now() - (last.ts || 0)) > 86400000) last = null;
    if (isNaN(val) && last && typeof last.value === 'number') val = last.value;
    var key = 'jb3d_purchase_' + (sid || 'nosession');
    var seen = false;
    try { seen = !!w.localStorage.getItem(key); w.localStorage.setItem(key, '1'); } catch (e) {}
    if (!seen) {
      var gp = { currency: 'USD' };
      if (sid) gp.transaction_id = sid;
      if (!isNaN(val)) gp.value = val;
      if (last && last.items) gp.items = last.items;
      if (last && last.attr) { gp.jb_source = last.attr.s; gp.jb_medium = last.attr.m; if (last.attr.c) gp.jb_campaign = last.attr.c; }
      ga('event', 'purchase', gp);
      var fp = { currency: 'USD', value: isNaN(val) ? 0 : val };
      if (last && last.items && last.items[0]) { fp.content_name = last.items[0].item_name; fp.content_type = 'product'; }
      fb('track', 'Purchase', fp, sid ? { eventID: sid } : undefined);
    }
  }

  // ---- view_item_list: the shop/home grids were shown (once per page view) ----
  function onReady(fn) { if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', fn); else fn(); }
  onReady(function () {
    var cards = d.querySelectorAll('article[data-gallery]');
    if (cards.length) {
      var items = [];
      for (var i = 0; i < cards.length && i < 30; i++) {
        var c = cards[i], h = c.querySelector('h3');
        var pe = c.querySelector('.row .price');
        var it = { item_id: c.getAttribute('data-gallery'), item_name: h ? h.textContent.replace(/\s+/g, ' ').trim().slice(0, 100) : '', index: i + 1 };
        var pr = money(pe ? pe.textContent : '');
        if (!isNaN(pr)) it.price = pr;
        items.push(it);
      }
      ga('event', 'view_item_list', merge({ item_list_name: /shop\.html/.test(w.location.pathname) ? 'shop' : 'home', items: items }, attrParams()));
    }
    // view_item: a product page (/p/<sku>.html) was opened.
    var pm = /\/p\/([a-z0-9-]+)\.html/.exec(w.location.pathname);
    if (pm) {
      var buy = d.querySelector('a.buy[href*="buy.stripe.com"]');
      var vi = buy ? itemOf(buy) : { item_id: pm[1], item_name: productOf(d.body), quantity: 1 };
      vi.item_id = pm[1];
      var vp = { currency: 'USD', items: [vi] };
      if (typeof vi.price === 'number') vp.value = vi.price;
      ga('event', 'view_item', merge(vp, attrParams()));
      fb('track', 'ViewContent', { content_name: vi.item_name, content_ids: [pm[1]], content_type: 'product', currency: 'USD', value: typeof vi.price === 'number' ? vi.price : undefined });
    }
  });

  // Which products were opened on the shop/home grid (card photo, gallery or details): once per product per page view.
  var opened = {};
  d.addEventListener('click', function (ev) {
    var t = ev.target;
    if (!t || !t.closest) return;
    var card = t.closest('article.card, article.featured');
    if (!card || t.closest('a[href]')) return;
    var name = productOf(card);
    if (!name || opened[name]) return;
    opened[name] = 1;
    var sku = card.getAttribute('data-gallery') || undefined;
    var pe = card.querySelector('.row .price');
    var price = money(pe ? pe.textContent : '');
    var item = { item_id: sku, item_name: name };
    if (!isNaN(price)) item.price = price;
    ga('event', 'select_item', merge({ item_list_name: 'shop', items: [item] }, attrParams()));
    var vp2 = { currency: 'USD', items: [item] };
    if (!isNaN(price)) vp2.value = price;
    ga('event', 'view_item', merge(vp2, attrParams()));
    fb('track', 'ViewContent', { content_name: name, content_type: 'product' });
    cl('event', 'view_product');
    cl('set', 'product', name);
  }, true);

  // Clicks to Stripe checkout and to Etsy.
  d.addEventListener('click', function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest('a[href]') : null;
    if (!a) return;
    var href = a.getAttribute('href') || '';
    if (href.indexOf('buy.stripe.com') > -1) {
      var item = itemOf(a);
      var name = item.item_name;
      var bp = { currency: 'USD', items: [item] };
      if (typeof item.price === 'number') bp.value = item.price;
      merge(bp, attrParams());
      ga('event', 'begin_checkout', bp);
      ga('event', 'click_buy', merge({ item_name: name, item_id: item.item_id, jb_page: w.location.pathname }, attrParams()));
      fb('track', 'InitiateCheckout', { content_name: name, currency: 'USD', value: typeof item.price === 'number' ? item.price : undefined });
      cl('set', 'product', name);
      cl('event', 'click_buy');
      try { w.localStorage.setItem(CK, JSON.stringify({ ts: Date.now(), value: item.price, items: [item], attr: attr })); } catch (e) {}
      // Tag the Stripe checkout session with source + product + GA visitor, so Stripe's open/abandoned checkouts can be traced back.
      try {
        if (href.indexOf('client_reference_id=') === -1) {
          var ref = ('jb3d_' + clean(attr.s, 20) + '_' + clean(attr.m, 15) + '_' + clean(item.item_id || 'x', 40) + (gaCid ? '_ga' + gaCid.replace(/[^0-9]/g, '-') : '')).replace(/[^A-Za-z0-9_-]/g, '-').slice(0, 190);
          a.setAttribute('href', href + (href.indexOf('?') > -1 ? '&' : '?') + 'client_reference_id=' + ref);
        }
      } catch (e) {}
    } else if (href.indexOf('etsy.com') > -1) {
      var en = productOf(a);
      ga('event', 'click_etsy', merge({ item_name: en, link_text: (a.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40) }, attrParams()));
      fb('trackCustom', 'ClickEtsy', { content_name: en });
      cl('event', 'click_etsy');
    }
  }, true);
})();
