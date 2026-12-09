#!/usr/bin/env bash
set -euo pipefail
rm -rf public && mkdir -p public/img
cp src/index.html src/shop.html public/
cp src/robots.txt public/
for f in faq.html policies.html thank-you.html track.js llms.txt; do [ -f src/$f ] && cp src/$f public/; done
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

