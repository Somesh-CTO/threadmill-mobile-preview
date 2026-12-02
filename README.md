# Threadmill — new phone design preview

A static, working copy of threadmillhomelinen.com with the new phone CSS
(`threadmill-mobile.css`) applied. Nothing on the live Shopify store is changed.

- **Preview:** https://somesh-cto.github.io/threadmill-mobile-preview/
- `docs/` is the published site (GitHub Pages, branch `main`, folder `/docs`).
- `docs/index.html` shows the pages in a phone frame with Before / After / Side by side.
- The CSS only applies at 749px wide or less, so on a laptop use the viewer.

## Rebuild

```
python build.py --import "C:\path\to\saved-pages"   # pages saved with Ctrl+S, "Webpage, HTML only"
python build.py --offline                           # rebuild after editing threadmill-mobile.css
```

Analytics and marketing scripts are removed from the copies so the preview
doesn't show up in the store's reports; search engines are blocked (`robots.txt`, `noindex`).
