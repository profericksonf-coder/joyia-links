#!/usr/bin/env python3
"""Generates product pages (p/*.html), shopping feeds and sitemap from src/shop.html.

Source of truth: the JSON-LD graph and the "Product details" blocks in src/shop.html.
Usage: python3 tools/gen_feed.py [src_dir]     (default: src)
Writes (atomically, only if everything succeeds):
  p/<slug>.html          one landing page per product (price + buy buttons + JSON-LD)
  products.xml           Google Merchant Center RSS 2.0 feed (also fine for Microsoft Merchant Center)
  products.tsv           same attributes, tab-separated (Google / Microsoft Merchant Center)
  products-openai.csv    OpenAI / ChatGPT product feed schema (CSV)
  products-openai.jsonl  same, JSONL
  sitemap.xml            static pages + product pages
"""
import html, json, os, re, sys, csv, io

SRC = sys.argv[1] if len(sys.argv) > 1 else "src"
BASE = "https://joyiabox3d.com"
BRAND = "Joyia Box 3D"
DOLLAR = "\u0024"

CAT = {  # slug -> (Google product category id, path)
 "stocking-holder": (5990, "Home & Garden > Decor > Seasonal & Holiday Decorations > Holiday Stocking Hangers"),
 "elf-props-kit": (596, "Home & Garden > Decor > Seasonal & Holiday Decorations"),
 "christmas-gift-box-decor-set": (596, "Home & Garden > Decor > Seasonal & Holiday Decorations"),
 "merry-christmas-script-sign": (708, "Home & Garden > Decor > Decorative Plaques"),
 "japandi-ribbed-oval-tray": (6456, "Home & Garden > Decor > Decorative Trays"),
 "holy-family-nativity": (6531, "Home & Garden > Decor > Seasonal & Holiday Decorations > Nativity Sets"),
 "nativity-faith-set": (6531, "Home & Garden > Decor > Seasonal & Holiday Decorations > Nativity Sets"),
 "nativity-stable-lamp": (6531, "Home & Garden > Decor > Seasonal & Holiday Decorations > Nativity Sets"),
 "open-book-nativity-lamp": (6531, "Home & Garden > Decor > Seasonal & Holiday Decorations > Nativity Sets"),
 "christmas-angel-tea-light-holder": (2784, "Home & Garden > Decor > Home Fragrance Accessories > Candle Holders"),
 "christmas-house-tea-light-holder": (2784, "Home & Garden > Decor > Home Fragrance Accessories > Candle Holders"),
 "he-lives-plaque": (97, "Religious & Ceremonial > Religious Items"),
 "he-lives-set": (97, "Religious & Ceremonial > Religious Items"),
 "mini-jesus": (97, "Religious & Ceremonial > Religious Items"),
 "mini-jesus-rocking-chair-set": (97, "Religious & Ceremonial > Religious Items"),
}
DEFAULT_CAT = (5609, "Home & Garden > Decor > Figurines")

# product -> primary image override (the default first image of the product is used otherwise)
FEED_EXCLUDE_IMG = {BASE + "/img/kit_elfo_1_v2.webp", BASE + "/img/g-38da70fd73.webp"}  # AI illustration: kept on the page, not sent in feeds
PRIMARY_IMG = {"elf-props-kit": "kit_elfo_2.webp"}  # first image is an AI illustration; this one is a real photo

# descriptive alt text for product-page thumbnails (default: "<product name> – photo N")
PAGE_ALT = {
    BASE + "/img/mini-jesus-rocking-chair-heart-group.webp": "Mini Jesus figurines in rocking chairs making heart hands",
    BASE + "/img/mini-jesus-rocking-chair-heart-hand.webp": "Mini Jesus in rocking chair held in hand to show size",
}
# products whose landing page shows every gallery photo as a thumbnail (default caps at photos 2-9)
PAGE_ALL_THUMBS = {"mini-jesus-rocking-chair-set"}

TITLE_OVERRIDE = {
 ("stocking-holder", "Single holder"): "Christmas Stocking Holder – Single (Santa, Snowman, Gingerbread or Tree)",
 ("stocking-holder", "Set of 4"): "Christmas Stocking Holder – Set of 4",
 ("nativity-faith-set", "Pick 2"): "Nativity and Faith Decor Set – Pick 2",
 ("nativity-faith-set", "Pick 3"): "Nativity and Faith Decor Set – Pick 3",
 ("mini-jesus", "Mini Jesus"): "Mini Jesus Figurine – 5 Models",
 ("mini-jesus", "Mini Jesus + rocking chair"): "Mini Jesus Figurine – 5 Models, with Rocking Chair",
}

# options kept on the product page but left out of feeds (already sold as a standalone product)
FEED_SKIP = {("mini-jesus", "Mini Jesus + rocking chair")}  # = standalone mini-jesus-rocking-chair-set

# SEO (11/12/2026): product page titles and meta descriptions mention 3D printed + Forney, TX
SEO_TITLE_SUFFIX = " | 3D Printed, Forney TX | Joyia Box 3D"
def seo_desc(name, short, lowp):
    d = f"{name}: 3D printed in Forney, TX. {short}. From {DOLLAR}{lowp:.2f}, free US shipping or local pickup in Forney."
    if len(d) > 160: d = f"{name}: 3D printed in Forney, TX. From {DOLLAR}{lowp:.2f}, free US shipping or local pickup in Forney."
    return d

def esc(s): return html.escape(s, quote=True)
def slugify(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

shop = open(os.path.join(SRC, "shop.html"), encoding="utf8").read()
ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', shop, re.S).group(1)
graph = json.loads(ld)["@graph"]
products = [n for n in graph if n.get("@type") == "Product"]
if len(products) < 5: raise SystemExit("too few products found")

def details_block(slug):
    m = re.search(r'id="p-' + re.escape(slug) + r'"><summary>[^<]*</summary>(.*?)</details>', shop, re.S)
    return m.group(1) if m else ""

items = []   # feed rows
pages = {}   # slug -> html
for p in products:
    slug = p["sku"]
    offers = p["offers"] if isinstance(p["offers"], list) else [p["offers"]]
    imgs = p.get("image", [])
    imgs = [imgs] if isinstance(imgs, str) else list(imgs)
    prim = PRIMARY_IMG.get(slug)
    if prim:
        full = BASE + "/img/" + prim
        imgs = [full] + [i for i in imgs if i != full]
    props = {a["name"]: a["value"] for a in p.get("additionalProperty", [])}
    cat_id, cat_path = CAT.get(slug, DEFAULT_CAT)
    page_url = f"{BASE}/p/{slug}.html"
    multi = len(offers) > 1
    for o in offers:
        oslug = slugify(o["name"])
        if (slug, o["name"]) in FEED_SKIP: continue
        link = page_url + (f"?option={oslug}" if multi else "")
        title = TITLE_OVERRIDE.get((slug, o["name"]))
        if not title:
            title = p["name"] + (f" – {o['name']}" if multi else "")
        desc = p["description"].rstrip(". ") + "."
        extra = []
        if props.get("What is included"): extra.append("Includes: " + props["What is included"] + ".")
        if props.get("Size"): extra.append("Size: " + props["Size"] + ".")
        if multi: extra.append("Option: " + o["name"] + ".")
        desc = re.sub(r"\s+", " ", " ".join([desc] + extra)).strip()
        if len(desc) > 4900: desc = desc[:4890].rsplit(" ", 1)[0] + "…"
        detail = []
        if props.get("Size"): detail.append(("Size", props["Size"][:900]))
        if props.get("What is included"): detail.append(("What is included", props["What is included"][:900]))
        items.append(dict(
            id=f"{slug}-{oslug}" if multi else slug, group=slug if multi else "",
            title=title[:150], description=desc, link=link, image=imgs[0], extra_images=[i for i in imgs[1:] if i not in FEED_EXCLUDE_IMG][:10],
            price=f"{float(o['price']):.2f}", availability="out_of_stock", cat_id=cat_id, cat_path=cat_path,
            material=p.get("material", "").split(",")[0].strip(), option=o["name"], multi=multi,
            detail=detail, stripe=o["url"], slug=slug))
    # ---------- landing page ----------
    det = details_block(slug)
    det = re.sub(r"\s(?:class|id)=\"[^\"]*\"", "", det)
    thumbs = "".join(f'<a href="{esc(i)}" target="_blank" rel="noopener"><img src="{esc(i)}" alt="{esc(PAGE_ALT.get(i, p["name"] + " – photo " + str(n)))}" loading="lazy" width="120" height="120"></a>' for n, i in enumerate(imgs[1:] if slug in PAGE_ALL_THUMBS else imgs[1:9], 2))
    buys = "".join(
        f'<div class="row" id="{slugify(o["name"])}"><span class="price">{DOLLAR}{float(o["price"]):.2f} <small>{esc(o["name"])}</small></span>'
        f'<span class="buy soldout" aria-disabled="true" style="background:#9a9a9a;cursor:not-allowed;pointer-events:none">Sold out</span></div>' for o in offers)
    node = json.loads(json.dumps(p))
    node["@id"] = page_url + "#product"; node["url"] = page_url
    node["image"] = imgs
    noffers = []
    for o in (node["offers"] if isinstance(node["offers"], list) else [node["offers"]]):
        o = dict(o); o["url"] = page_url + (f"?option={slugify(o['name'])}" if multi else ""); noffers.append(o)
    node["offers"] = noffers if multi else noffers[0]
    lowp = min(float(o["price"]) for o in offers)
    crumbs = {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Joyia Box 3D", "item": BASE + "/"},
        {"@type": "ListItem", "position": 2, "name": "Shop", "item": BASE + "/shop.html"},
        {"@type": "ListItem", "position": 3, "name": p["name"], "item": page_url}]}
    ldp = json.dumps({"@context": "https://schema.org", "@graph": [node, crumbs]}, ensure_ascii=False).replace("</", "<\\/")
    short = re.sub(r"\s+", " ", p["description"])[:155].rsplit(" ", 1)[0].rstrip(".")
    pages[slug] = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<script>if(location.hostname==="joyia.onrender.com")location.replace("https://joyiabox3d.com"+location.pathname+location.search+location.hash);</script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(p["name"])}{SEO_TITLE_SUFFIX}</title>
<meta name="description" content="{esc(seo_desc(p["name"], short, lowp))}">
<link rel="canonical" href="{page_url}">
<meta property="og:type" content="product"><meta property="og:url" content="{page_url}">
<meta property="og:title" content="{esc(p["name"])}{SEO_TITLE_SUFFIX}">
<meta property="og:description" content="{esc(short)}.">
<meta property="og:image" content="{esc(imgs[0])}">
<meta property="product:price:amount" content="{lowp:.2f}"><meta property="product:price:currency" content="USD">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/media/marca/logo-128.png" type="image/png">
<style>
@font-face{{font-family:"Fraunces";src:url("/media/fonts/Fraunces.ttf") format("truetype");font-weight:100 900;font-display:swap}}
@font-face{{font-family:"Nunito";src:url("/media/fonts/Nunito.ttf") format("truetype");font-weight:200 1000;font-display:swap}}
:root{{--rosa:#C8325F;--rosa-esc:#A02048;--ouro:#F59E0B;--creme:#FFF6EC;--creme-2:#F7E9DC;--tinta:#341E24}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:var(--creme);color:var(--tinta);font-family:"Nunito",system-ui,sans-serif;font-size:1.0625rem;line-height:1.55}}
a{{color:var(--rosa-esc)}} img{{display:block;max-width:100%;height:auto}}
header.top{{display:flex;align-items:center;justify-content:space-between;padding:10px clamp(16px,5vw,72px);border-bottom:1px solid rgba(52,30,36,.08)}}
header.top img{{height:42px;width:auto}} header.top a{{font-weight:800;text-decoration:none}}
main{{max-width:1000px;margin:0 auto;padding:24px clamp(16px,5vw,40px) 56px}}
.crumbs{{font-size:.9rem;margin-bottom:14px}} .crumbs a{{text-decoration:none}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:32px;align-items:start}}
@media(max-width:760px){{.grid{{grid-template-columns:1fr}}}}
.hero{{width:100%;border-radius:16px;background:var(--creme-2)}}
.thumbs{{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}} .thumbs img{{width:72px;height:72px;object-fit:cover;border-radius:8px}}
h1{{font-family:"Fraunces",Georgia,serif;font-size:clamp(1.6rem,4vw,2.2rem);line-height:1.15;margin-bottom:10px}}
.lead{{margin-bottom:16px}}
.row{{display:flex;align-items:center;justify-content:space-between;gap:12px;background:#fff;border:1.5px solid var(--creme-2);border-radius:14px;padding:12px 16px;margin:10px 0}}
.row:target,.row.sel{{border-color:var(--rosa);box-shadow:0 0 0 3px rgba(200,50,95,.15)}}
.price{{font-weight:900;font-size:1.3rem}} .price small{{font-weight:600;font-size:.9rem;opacity:.75}}
a.buy{{background:var(--rosa);color:#fff;text-decoration:none;font-weight:800;padding:11px 20px;border-radius:99px;white-space:nowrap}}
a.buy:hover{{background:var(--rosa-esc)}}
.ship{{margin:14px 0;font-size:.97rem}} .ship li{{margin-left:1.1em}}
.details{{margin-top:28px;background:#fff;border-radius:16px;padding:20px 22px}}
.details h2,.more h2{{font-family:"Fraunces",Georgia,serif;font-size:1.25rem;margin-bottom:8px}}
.details ul{{margin:10px 0 0 1.2em}} .details li{{margin:6px 0}}
.more{{margin-top:32px}} .more ul{{columns:2;column-gap:28px;margin-left:1.1em}} .more li{{margin:4px 0;break-inside:avoid}}
@media(max-width:600px){{.more ul{{columns:1}}}}
footer{{text-align:center;padding:24px;font-size:.9rem;opacity:.8}}
</style>
<script type="application/ld+json">{ldp}</script>
<script src="/track.js" defer></script>
</head>
<body>
<header class="top"><a href="/"><img src="/media/marca/logo-128.png" alt="Joyia Box 3D" width="42" height="42"></a><a href="/shop.html">All products</a></header>
<div class="holiday-banner" role="status" style="flex:0 0 100%;width:100%;box-sizing:border-box;background:#1f6b3a;color:#fff;text-align:center;font-weight:700;font-size:.95rem;padding:9px 14px;line-height:1.35">Holiday break: our shop reopens January 4, 2027.</div>
<main>
<nav class="crumbs"><a href="/">Joyia Box 3D</a> › <a href="/shop.html">Shop</a> › {esc(p["name"])}</nav>
<div class="grid">
<div><img class="hero" src="{esc(imgs[0])}" alt="{esc(p["name"])}" width="800" height="800"><div class="thumbs">{thumbs}</div></div>
<div>
<h1>{esc(p["name"])}</h1>
<p class="lead">{esc(p["description"])}</p>
{buys}
<ul class="ship"><li>Free shipping anywhere in the US, including Alaska and Hawaii (already included in the price)</li><li>Made to order: ships in 3–5 business days</li><li>Local pickup in Forney, TX, Monday to Saturday, 9am–12pm and 4pm–7pm</li><li>Secure checkout with Stripe · <a href="/policies.html">Shipping, returns &amp; care</a> · <a href="/faq.html">FAQ</a></li></ul>
</div>
</div>
<section class="details"><h2>Product details</h2>{det}</section>
<section class="more"><h2>More from Joyia Box 3D</h2><ul>__MORE__</ul></section>
</main>
<footer>© Joyia Box 3D · Forney, Texas · <a href="https://www.instagram.com/joyiabox3d">Instagram</a> · <a href="/privacy.html">Privacy</a></footer>
<script>
(function(){{var o=new URLSearchParams(location.search).get("option");if(o){{var e=document.getElementById(o);if(e)e.classList.add("sel");}}}})();
</script>
</body>
</html>
'''
more = "".join(f'<li><a href="/p/{q["sku"]}.html">{esc(q["name"])}</a></li>' for q in products)
for k in pages: pages[k] = pages[k].replace("__MORE__", more)

# ---------- Google RSS 2.0 ----------
def x(s): return html.escape(str(s), quote=False)
rss = ['<?xml version="1.0" encoding="UTF-8"?>',
 '<rss xmlns:g="http://base.google.com/ns/1.0" version="2.0">', "<channel>",
 f"<title>{BRAND}</title>", f"<link>{BASE}/</link>",
 "<description>3D printed Christmas and faith decor and gifts, made to order in Forney, Texas. Free US shipping.</description>"]
for it in items:
    r = ["<item>", f"<g:id>{x(it['id'])}</g:id>", f"<title>{x(it['title'])}</title>", f"<description>{x(it['description'])}</description>",
         f"<link>{x(it['link'])}</link>", f"<g:image_link>{x(it['image'])}</g:image_link>"]
    for im in it["extra_images"]: r.append(f"<g:additional_image_link>{x(im)}</g:additional_image_link>")
    r += [f"<g:availability>{it['availability']}</g:availability>", f"<g:price>{it['price']} USD</g:price>",
          f"<g:brand>{BRAND}</g:brand>", "<g:condition>new</g:condition>",
          f"<g:google_product_category>{it['cat_id']}</g:google_product_category>", "<g:identifier_exists>no</g:identifier_exists>"]
    if it["group"]: r.append(f"<g:item_group_id>{x(it['group'])}</g:item_group_id>")
    if it["material"]: r.append(f"<g:material>{x(it['material'])}</g:material>")
    r += ["<g:shipping><g:country>US</g:country><g:service>Standard</g:service><g:price>0.00 USD</g:price></g:shipping>",
          "<g:min_handling_time>3</g:min_handling_time><g:max_handling_time>5</g:max_handling_time>", "<g:adult>no</g:adult>"]
    for n, v in it["detail"]:
        r.append(f"<g:product_detail><g:attribute_name>{x(n)}</g:attribute_name><g:attribute_value>{x(v)}</g:attribute_value></g:product_detail>")
    r.append("</item>"); rss.append("\n".join(r))
rss += ["</channel>", "</rss>", ""]
rss_s = "\n".join(rss)

# ---------- TSV (Google / Microsoft) ----------
cols = ["id","title","description","link","image_link","additional_image_link","availability","price","brand","condition",
        "google_product_category","identifier_exists","item_group_id","material","shipping","min_handling_time","max_handling_time","adult"]
def clean(s): return re.sub(r"[\t\r\n]+", " ", str(s))
tsv = ["\t".join(cols)]
for it in items:
    row = dict(id=it["id"], title=it["title"], description=it["description"], link=it["link"], image_link=it["image"],
      additional_image_link=",".join(it["extra_images"]), availability="out of stock", price=it["price"]+" USD", brand=BRAND, condition="new",
      google_product_category=it["cat_id"], identifier_exists="no", item_group_id=it["group"], material=it["material"],
      shipping="US::Standard:0.00 USD", min_handling_time=3, max_handling_time=5, adult="no")
    tsv.append("\t".join(clean(row[c]) for c in cols))
tsv_s = "\n".join(tsv) + "\n"

# ---------- OpenAI feed ----------
oai = []
for it in items:
    r = dict(item_id=it["id"], title=it["title"], description=it["description"], url=it["link"], brand=BRAND, seller_name=BRAND,
      image_url=it["image"], price=it["price"] + " USD", availability="out_of_stock", target_countries=["US"], store_country="US",
      condition="new", product_category=it["cat_path"], shipping_price="0.00 USD", accepts_returns=True, return_deadline_in_days=14,
      return_policy=BASE + "/policies.html", seller_url=BASE + "/", is_eligible_search=True)
    if it["material"]: r["material"] = it["material"]
    if it["extra_images"]: r["additional_image_urls"] = it["extra_images"]
    if it["multi"]:
        r.update(group_id=it["group"], listing_has_variations=True, variant_dict={"option": it["option"]}, offer_id="joyia-" + it["id"])
    oai.append(r)
jsonl_s = "\n".join(json.dumps(r, ensure_ascii=False) for r in oai) + "\n"
ocols = ["item_id","title","description","url","brand","seller_name","image_url","price","availability","target_countries","store_country",
         "group_id","listing_has_variations","variant_dict","offer_id","condition","product_category","material","additional_image_urls",
         "shipping_price","accepts_returns","return_deadline_in_days","return_policy","seller_url","is_eligible_search"]
buf = io.StringIO(); cw = csv.writer(buf, lineterminator="\n"); cw.writerow(ocols)
for r in oai:
    out = []
    for c in ocols:
        v = r.get(c, "")
        if c == "target_countries": v = ",".join(v)
        elif c == "additional_image_urls" and v: v = ",".join(v)
        elif c == "variant_dict" and v: v = json.dumps(v)
        elif isinstance(v, bool): v = "true" if v else "false"
        out.append(v)
    cw.writerow(out)
csv_s = buf.getvalue()

# ---------- sitemap ----------
import datetime
SITEMAP_LASTMOD = datetime.date.today().isoformat()  # build date (Render rebuilds on every push)
urls = [("/", "weekly", "1.0"), ("/shop.html", "weekly", "0.9"), ("/faq.html", "monthly", "0.5"), ("/policies.html", "monthly", "0.5"), ("/privacy.html", "monthly", "0.3")]
urls += [(f"/p/{p['sku']}.html", "weekly", "0.8") for p in products]
sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for u, cf, pr in urls: sm.append(f"  <url>\n    <loc>{BASE}{u}</loc>\n    <lastmod>{SITEMAP_LASTMOD}</lastmod>\n    <changefreq>{cf}</changefreq>\n    <priority>{pr}</priority>\n  </url>")
sm += ["</urlset>", ""]

# ---------- sanity checks ----------
blob = (rss_s + tsv_s + csv_s + "".join(pages.values())).lower()
for bad in ("handmade", "advent", "calendar", "calendário"):
    if bad in blob: raise SystemExit(f"banned word found: {bad}")
for it in items:
    assert it["link"].startswith(BASE) and it["image"].startswith(BASE), it["id"]
    assert float(it["price"]) > 0
assert len({it["id"] for it in items}) == len(items)

# ---------- write (all or nothing) ----------
outs = {"products.xml": rss_s, "products.tsv": tsv_s, "products-openai.csv": csv_s, "products-openai.jsonl": jsonl_s, "sitemap.xml": "\n".join(sm)}
for slug, h in pages.items(): outs[f"p/{slug}.html"] = h
os.makedirs(os.path.join(SRC, "p"), exist_ok=True)
for rel, content in outs.items():
    path = os.path.join(SRC, rel); tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf8", newline="\n") as f: f.write(content)
    os.replace(tmp, path)
for f in os.listdir(os.path.join(SRC, "p")):  # drop pages of products that no longer exist
    if f.endswith(".html") and f[:-5] not in pages: os.remove(os.path.join(SRC, "p", f))
print(f"{len(products)} products, {len(items)} feed items, {len(pages)} pages")
