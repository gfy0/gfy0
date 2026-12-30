# Your No.1 site source

The original frontend source was never committed to this repository: `main`
held review scripts only, and `codex/your-no1-pages` holds built output.
This directory is the maintainable source of truth from 2026-12-30 on.

- Data: `data/projects.json` (one entry per listed project; order = discover order)
- Build: `python3 site/build.py --out dist` (Python 3 stdlib only)
- Output: discover page with data-derived count, readable detail pages at
  `/en/projects/<slug>/`, legacy `/en/candidates/candidate-<uuid>/` redirects,
  `published-directory.json`, `robots.txt`, `sitemap.xml`

Do not edit built output by hand. Change the data or `build.py`, rebuild,
and verify the project count matches across the discover page,
`published-directory.json`, and `data/projects.json` before publishing.
Publishing to GitHub Pages is a separate step from building locally.

Scope cut (2026-12-30, owner instruction to accelerate and remove useless work):
English only. No five-language parity, no cloud-review investment, no separate
rules/privacy/terms pages. Kept: discover, project pages, legacy redirects,
and the 10 open-source-alternatives SEO pages that can earn search traffic.
