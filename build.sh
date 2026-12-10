#!/usr/bin/env bash
set -euo pipefail
# Regenerate product pages, feeds and sitemap from src/shop.html (keeps price/feed in sync with the shop page).
# If python3 is missing or the generator fails, the committed copies in src/ are used.
if command -v python3 >/dev/null 2>&1; then
  python3 tools/gen_feed.py src || echo "WARNING: feed generation failed, using committed copies"
else
  echo "WARNING: python3 not found, using committed feed copies"
fi
rm -rf public && mkdir -p public/img
cp src/index.html src/shop.html public/
cp src/robots.txt public/
for f in faq.html policies.html thank-you.html privacy.html track.js llms.txt products.xml products.tsv products-openai.csv products-openai.jsonl; do [ -f src/$f ] && cp src/$f public/; done
[ -d src/p ] && cp -R src/p public/p
cp src/sitemap.xml public/
for b in assets/bundle*.txt; do
  while read -r name data || [ -n "${name:-}" ]; do
    [ -z "$name" ] && continue
    case "$name" in favicon.png|apple-touch-icon.png) out="public/$name";; *) out="public/img/$name";; esac
    printf '%s' "$data" | base64 -d > "$out"
  done < "$b"
done
cp -R media public/media
cp extra-img/* public/img/
ls -la public public/img
# Verification files (Google Search Console / Merchant Center, Bing Webmaster Tools), if present.
# They can be placed in the repo root or in src/.
for pat in "google*.html" "BingSiteAuth.xml"; do
  for f in $pat src/$pat; do
    [ -f "$f" ] && cp "$f" "public/$(basename "$f")"
  done
done
ls public | grep -E '^(google.*.html|BingSiteAuth.xml|privacy.html)$' || true
