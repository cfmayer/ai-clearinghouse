# AI Clearinghouse

Single point of access for Chris's AI-tool references: https://cfmayer.github.io/ai-clearinghouse/

- **Tips sites** (daily): [Grok Bot](https://cfmayer.github.io/ai-tips-watch/), [Claude](https://cfmayer.github.io/claude-tips-watch/), [ChatGPT](https://cfmayer.github.io/chatgpt-tips-watch/), [Gemini](https://cfmayer.github.io/gemini-tips-watch/)
- **Guides**: https://cfmayer.github.io/ai-clearinghouse/guides/

## Rebuild

`python3 scripts/build.py` regenerates `index.html`, `guides/`, sitemap and 404 from:

- `data/sites.json`: the tips sites (name, URL, local working copy). Stats (tips, sources, latest edition) are read from each site's `data/tips.json`; a site with no data shows "coming soon".
- `data/guides.json`: the guide list. `kind` is `published` (copy rendered from `guides_src/<slug>.html` to `guides/<slug>/`), `public` (link to a public URL) or `private` (link opens in Grok Bot for Chris only).

After any tips-site daily update, rerun the build, then commit and push so the stats stay fresh.
