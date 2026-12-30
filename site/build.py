#!/usr/bin/env python3
"""Build the Your No.1 static site from site/data/projects.json.

Stdlib only. Usage: python3 site/build.py [--out dist] [--base /gfy0]
The original Next.js frontend source was never committed to this repo;
this generator is the maintainable source of truth going forward.
"""
import argparse
import html
import json
import pathlib
import re
import shutil

ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "data" / "projects.json"

CSS = """
body{font-family:system-ui,-apple-system,'Segoe UI',sans-serif;margin:0;color:#17202a;background:#f5f6f8}
header,main,footer{max-width:960px;margin:0 auto;padding:24px 20px}
.brand{font-weight:700;color:inherit;text-decoration:none}
.eyebrow{color:#5b6b7a;text-transform:uppercase;letter-spacing:.08em;font-size:13px}
.grid{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:16px}
.card{background:#fff;border:1px solid #dfe5ea;border-radius:12px;padding:16px}
.card h3{margin:0 0 8px}.card p{margin:0;color:#435364}
a{color:#0b5cad} table{border-collapse:collapse;background:#fff}th,td{border:1px solid #dfe5ea;padding:8px;text-align:left} nav a{margin-right:16px}
""".strip()


def page(title, description, body, base, canonical):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{base}{canonical}">
<style>{CSS}</style></head><body>
<header><a class="brand" href="{base}/en/discover/">Your No.1</a> <nav><a href="{base}/en/alternatives/">Open-source alternatives</a> <a href="https://github.com/gfy0/gfy0/issues/new/choose">Suggest a project</a></nav></header>
<main>{body}</main>
<footer><p>Free project directory. Listing does not imply affiliation or endorsement.</p></footer>
</body></html>
"""

def md_inline(text, base):
    text = html.escape(text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2" rel="noopener">\1</a>', text)
    text = re.sub(r"\[([^\]]+)\]\((/[^)]+)\)", lambda m: f'<a href="{base}{m.group(2)}">{m.group(1)}</a>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r'(?<!href=")(?<!>)(https?://[^\s<]+)', r'<a href="\1" rel="noopener">\1</a>', text)
    return text


def md_to_html(md, base):
    lines, out_html, in_list, in_table = md.splitlines(), [], False, False
    def close_list():
        nonlocal in_list
        if in_list:
            out_html.append("</ul>"); in_list = False
    for line in lines:
        line = line.rstrip()
        if line.startswith("|") and line.endswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in cells):
                continue
            if not in_table:
                out_html.append("<table>"); in_table = True
                tag = "th"
            else:
                tag = "td"
            out_html.append("<tr>" + "".join(f"<{tag}>{md_inline(c, base)}</{tag}>" for c in cells) + "</tr>")
            continue
        if in_table:
            out_html.append("</table>"); in_table = False
        if not line.strip():
            close_list(); continue
        m = re.match(r"(#{1,3})\s+(.*)", line)
        if m:
            close_list()
            lvl = len(m.group(1))
            out_html.append(f"<h{lvl}>{md_inline(m.group(2), base)}</h{lvl}>")
        elif line.startswith("- "):
            if not in_list:
                out_html.append("<ul>"); in_list = True
            out_html.append(f"<li>{md_inline(line[2:], base)}</li>")
        else:
            close_list()
            out_html.append(f"<p>{md_inline(line, base)}</p>")
    close_list()
    if in_table:
        out_html.append("</table>")
    return "\n".join(out_html)


def build_alternatives(out, base):
    """English-only SEO line: the only content kept for monetization."""
    content = ROOT / "content" / "alternatives"
    pages = []
    for f in sorted(content.glob("[0-9]*.md")):
        text = f.read_text()
        meta = {}
        if text.startswith("---"):
            head, text = text[3:].split("---", 1)
            for row in head.splitlines():
                if ":" in row:
                    k, v = row.split(":", 1)
                    meta[k.strip()] = v.strip().strip('"')
        slug = meta["slug"].strip("/").split("/")[-1]
        dest = out / "en" / "alternatives" / slug / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(page(meta["title"], meta.get("meta_description", ""),
                             md_to_html(text.strip(), base), base, meta["slug"]))
        pages.append((slug, meta["title"].replace(" | Your No.1", "")))
    items = "\n".join(
        f'<li class="card"><h3><a href="{base}/en/alternatives/{slug}/">{html.escape(title)}</a></h3></li>'
        for slug, title in pages)
    index = out / "en" / "alternatives" / "index.html"
    index.parent.mkdir(parents=True, exist_ok=True)
    index.write_text(page(
        "Open-source alternatives — Your No.1",
        "Free, open-source alternatives to popular proprietary software, compared honestly.",
        f"<h1>Open-source alternatives</h1><ol class=\"grid\">{items}</ol>",
        base, "/en/alternatives/"))
    return ["/en/alternatives/"] + [f"/en/alternatives/{slug}/" for slug, _ in pages]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dist")
    ap.add_argument("--base", default="/gfy0")
    args = ap.parse_args()
    base = args.base.rstrip("/")
    out = pathlib.Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    projects = json.loads(DATA.read_text())["projects"]
    assert projects, "no projects"
    slugs = [p["slug"] for p in projects]
    assert len(set(slugs)) == len(slugs), "duplicate slug"
    for p in projects:
        assert p["name"] and p["description"] and p["source"].startswith("https://"), p

    # Discover page: count is derived from data, never hardcoded.
    cards = "\n".join(
        f'<li class="card"><h3><a href="{base}/en/projects/{p["slug"]}/">'
        f'{html.escape(p["name"])}</a></h3><p>{html.escape(p["description"])}</p></li>'
        for p in projects
    )
    body = f"""<p class="eyebrow">A little curiosity goes a long way</p>
<h1>Find your next favorite.</h1>
<p>Explore projects for creating, working, and everyday life.</p>
<h2>Explore the collection</h2>
<p><span aria-hidden="true">{len(projects)}</span>
<span class="visually-hidden">{len(projects)} candidates</span></p>
<ol class="grid">{cards}</ol>"""
    discover = out / "en" / "discover" / "index.html"
    discover.parent.mkdir(parents=True)
    discover.write_text(page(
        "Find your next favorite — Your No.1",
        "A curated, free-to-browse project directory.",
        body, base, "/en/discover/"))

    # Detail pages at readable URLs + legacy UUID redirects.
    for p in projects:
        detail_body = f"""<p><a href="{base}/en/discover/">← Explore all projects</a></p>
<h1>{html.escape(p['name'])}</h1>
<p>{html.escape(p['description'])}</p>
<p><a href="{html.escape(p['source'])}" rel="noopener">Visit project source</a></p>"""
        detail = out / "en" / "projects" / p["slug"] / "index.html"
        detail.parent.mkdir(parents=True)
        detail.write_text(page(
            f"{p['name']} — Your No.1", p["description"],
            detail_body, base, f"/en/projects/{p['slug']}/"))
        if not p.get("legacy_path"):
            continue
        legacy = out / "en" / "candidates" / p["legacy_path"] / "index.html"
        legacy.parent.mkdir(parents=True)
        target = f"{base}/en/projects/{p['slug']}/"
        legacy.write_text(
            f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
            f'<link rel="canonical" href="{target}">'
            f'<meta http-equiv="refresh" content="0; url={target}">'
            f'<title>{html.escape(p["name"])} — Your No.1</title></head>'
            f'<body><p><a href="{target}">{html.escape(p["name"])}</a></p></body></html>\n')

    alt_urls = build_alternatives(out, base)

    # Root redirect, robots, sitemap, machine-readable directory.
    (out / "index.html").write_text(
        f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
        f'<meta http-equiv="refresh" content="0; url={base}/en/discover/">'
        f'<title>Your No.1</title></head><body>'
        f'<p><a href="{base}/en/discover/">Explore projects</a></p></body></html>\n')
    (out / "robots.txt").write_text("User-agent: *\nAllow: /\n")
    urls = ["/en/discover/"] + alt_urls + [f"/en/projects/{p['slug']}/" for p in projects]
    sitemap = "\n".join(
        f"<url><loc>https://gfy0.github.io{base}{u}</loc></url>" for u in urls)
    (out / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap}\n</urlset>\n')
    directory = {
        "sourceRepository": "gfy0/gfy0",
        "scope": "Exact source URL hints only; not candidate approval or ranking authority",
        "projects": [
            {"name": p["name"], "source": p["source"], "path": p["legacy_path"]}
            for p in projects
        ],
    }
    (out / "published-directory.json").write_text(
        json.dumps(directory, ensure_ascii=False, indent=2) + "\n")
    print(f"built {len(projects)} projects + {len(alt_urls)-1} alternatives pages -> {out}")


if __name__ == "__main__":
    main()
