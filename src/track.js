/* Joyia Box 3D measurement (Google Analytics 4 + Meta Pixel + Microsoft Clarity).
   GA4 + Meta Pixel live since 11 Dec 2026. If an ID is emptied, that tag stops loading.
   GA4 Measurement ID: looks like G-XXXXXXXXXX  (GA4 > Admin > Data streams > Web)
   Meta Pixel ID: 15-16 digits (Meta Events Manager > Data sources > Pixel)
   Clarity Project ID: ~10 lowercase letters/digits (clarity.microsoft.com > Settings > Overview). Empty = Clarity off. */
(function () {
  var GA_ID = 'G-38T98X9K11';
  var PIXEL_ID = '1020755041107624';
  var CLARITY_ID = ''; // paste the Microsoft Clarity project ID here (free); empty = not loaded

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

  // Thank-you page = the order was paid (Stripe redirects here after payment).
  if (/\/thank-you(\.html)?$/.test(w.location.pathname)) {
    var q = new URLSearchParams(w.location.search);
    var sid = q.get('session_id') || '';
    var val = parseFloat(q.get('value') || q.get('amount') || '');
    var key = 'jb3d_purchase_' + (sid || 'nosession');
    var seen = false;
    try { seen = !!w.sessionStorage.getItem(key); w.sessionStorage.setItem(key, '1'); } catch (e) {}
    if (!seen) {
      var gp = { currency: 'USD' };
      if (sid) gp.transaction_id = sid;
      if (!isNaN(val)) gp.value = val;
      ga('event', 'purchase', gp);
      var fp = { currency: 'USD', value: isNaN(val) ? 0 : val };
      fb('track', 'Purchase', fp, sid ? { eventID: sid } : undefined);
    }
  }

  // Product name for an element: the card it sits in, else the page heading.
  function productOf(el) {
    var card = el.closest ? el.closest('article.card') : null;
    var h = card ? card.querySelector('h3') : d.querySelector('h1');
    var name = h && h.textContent ? h.textContent.replace(/\s+/g, ' ').trim() : (d.title || '');
    return name.slice(0, 100);
  }

  // Which products were opened (card photo, gallery or details): once per product per page view.
  var opened = {};
  d.addEventListener('click', function (ev) {
    var t = ev.target;
    if (!t || !t.closest) return;
    var card = t.closest('article.card');
    if (!card || t.closest('a[href]')) return;
    var name = productOf(card);
    if (!name || opened[name]) return;
    opened[name] = 1;
    ga('event', 'select_item', { item_list_name: 'shop', items: [{ item_name: name }] });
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
      var name = productOf(a);
      ga('event', 'begin_checkout', { currency: 'USD', items: [{ item_name: name }] });
      ga('event', 'click_buy', { item_name: name });
      fb('track', 'InitiateCheckout', { content_name: name, currency: 'USD' });
      cl('set', 'product', name);
      cl('event', 'click_buy');
    } else if (href.indexOf('etsy.com') > -1) {
      var en = productOf(a);
      ga('event', 'click_etsy', { item_name: en, link_text: (a.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40) });
      fb('trackCustom', 'ClickEtsy', { content_name: en });
      cl('event', 'click_etsy');
    }
  }, true);
})();
