#!/usr/bin/env python3
"""Render commons/claims/ and commons/playbooks/ as a static browsable HTML site.

Usage:
    python3 -I _tools/build_site.py [--root DIR] [--out _site] [--repo SaiStyles/Seraph]

Standard library only. Escapes all text with html.escape.
"""
import argparse
import datetime as dt
import html
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check  # noqa: E402
import quotes  # noqa: E402

CSS = """
:root { --bg:#0d1117; --card:#161b22; --border:#30363d; --text:#e6edf3; --muted:#8b949e; --accent:#58a6ff; --ok:#3fb950; --warn:#d29922; }
@media (prefers-color-scheme: light) {
  :root { --bg:#f6f8fa; --card:#ffffff; --border:#d0d7de; --text:#1f2328; --muted:#57606a; --accent:#0969da; --ok:#1a7f37; --warn:#9a6700; }
}
* { box-sizing:border-box; }
body { margin:0; font:15px/1.6 system-ui,-apple-system,Segoe UI,Roboto,sans-serif; background:var(--bg); color:var(--text); }
.wrap { max-width:960px; margin:0 auto; padding:28px 18px 64px; }
a { color:var(--accent); text-decoration:none; }
a:hover { text-decoration:underline; }
header { border-bottom:1px solid var(--border); padding-bottom:18px; margin-bottom:24px; }
h1 { margin:0 0 8px; font-size:28px; letter-spacing:-0.02em; }
h2 { margin:28px 0 12px; font-size:19px; }
.sub { color:var(--muted); margin:0 0 14px; }
.controls { display:flex; flex-wrap:wrap; gap:10px; align-items:center; margin:18px 0 22px; }
input[type=search] { flex:1 1 240px; padding:9px 12px; border-radius:8px; border:1px solid var(--border); background:var(--card); color:var(--text); font-size:14px; }
.pill { padding:6px 12px; border-radius:999px; border:1px solid var(--border); background:var(--card); color:var(--text); cursor:pointer; font-size:13px; }
.pill.active { background:var(--accent); color:#fff; border-color:var(--accent); }
.grid { display:grid; gap:12px; }
.card { background:var(--card); border:1px solid var(--border); border-radius:10px; padding:14px 16px; }
.card-title { font-weight:600; font-size:16px; margin:0 0 6px; }
.meta { font-size:12px; color:var(--muted); display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
.badge { display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; font-weight:600; border:1px solid var(--border); }
.badge.ok { color:var(--ok); border-color:var(--ok); }
.badge.warn { color:var(--warn); border-color:var(--warn); }
blockquote { margin:10px 0; padding:10px 14px; border-left:3px solid var(--accent); background:var(--card); border-radius:0 8px 8px 0; }
.notice { margin-top:28px; padding:12px 14px; border:1px solid var(--border); border-radius:8px; font-size:13px; color:var(--muted); background:var(--card); }
.btn { display:inline-block; margin-top:12px; padding:8px 14px; border-radius:8px; border:1px solid var(--border); background:var(--card); font-size:13px; font-weight:600; }
ul { padding-left:20px; }
li { margin:6px 0; }
code { font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:13px; }
"""


def load_source_meta(root):
    meta = {}
    raw_dir = root / "commons" / "sources" / "raw"
    if not raw_dir.is_dir():
        return meta
    for f in sorted(raw_dir.glob("*.md")):
        raw = f.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")
        _, headers = quotes.strip_raw_headers(raw)
        meta[f.stem] = headers
    return meta


def render_md_body(body):
    out = []
    in_ul = False
    for line in body.splitlines():
        s = line.strip()
        if not s:
            if in_ul:
                out.append("</ul>")
                in_ul = False
            continue
        if s.startswith("# "):
            continue  # rendered as H1
        if s.startswith("## "):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            out.append(f"<h2>{html.escape(s[3:].strip())}</h2>")
        elif s.startswith("### "):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            out.append(f"<h3>{html.escape(s[4:].strip())}</h3>")
        elif re.match(r"^[-*]\s+", s):
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            item = re.sub(r"^[-*]\s+", "", s)
            out.append(f"<li>{html.escape(item)}</li>")
        else:
            if in_ul:
                out.append("</ul>")
                in_ul = False
            out.append(f"<p>{html.escape(s)}</p>")
    if in_ul:
        out.append("</ul>")
    return "\n".join(out)


def extract_h1(body, fallback):
    for line in body.splitlines():
        s = line.strip()
        if s.startswith("# "):
            return s[2:].strip()
    return fallback


def page_shell(title, body_html, rel_root="."):
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>{html.escape(title)} — Seraph Commons</title>"
        f"<style>{CSS}</style></head><body><div class='wrap'>"
        f"{body_html}"
        "</div></body></html>\n"
    )


def build_site(root, out_dir, repo):
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    src_meta = load_source_meta(root)
    today = dt.date.today().isoformat()

    entries = []
    countries = set()

    for kind in ("claims", "playbooks"):
        base = root / "commons" / kind
        if not base.is_dir():
            continue
        for md in sorted(base.glob("*/*.md")):
            if md.name == "_index.md":
                continue
            cc = md.parent.name.lower()
            countries.add(cc)
            text = md.read_text(encoding="utf-8-sig", errors="replace")
            front, body = check.parse_front(text)
            front = front or {}
            title = extract_h1(body, md.stem.replace("-", " ").title())
            desc = str(front.get("description") or "").strip()
            status = str(front.get("status") or ("playbook" if kind == "playbooks" else "")).strip()
            checked = str(front.get("checked") or "").strip()
            expires = str(front.get("expires") or "").strip()
            sources = check.as_list(front.get("sources"))
            rel_repo = md.relative_to(root).as_posix()
            rel_html = f"{kind}/{cc}/{md.stem}.html"
            entries.append({
                "kind": kind,
                "cc": cc,
                "title": title,
                "desc": desc,
                "status": status,
                "checked": checked,
                "expires": expires,
                "rel_html": rel_html,
                "rel_repo": rel_repo,
            })

            src_blocks = []
            for sk in sources:
                sm = src_meta.get(sk, {})
                url = sm.get("url", "")
                pub = sm.get("publisher", sk)
                tsha = sm.get("text-sha256", "")
                sha_tag = f" · <code>Text-SHA256 {html.escape(tsha[:12])}…</code>" if tsha else ""
                # Only real web links become links: a pasted source could carry `javascript:` or `data:`.
                if re.match(r"^https?://[^\s'\"<>]+$", url, re.I):
                    src_blocks.append(f"<li><a href='{html.escape(url)}' rel='noopener noreferrer'>{html.escape(pub or sk)}</a> (<code>{html.escape(sk)}</code>){sha_tag}</li>")
                else:
                    src_blocks.append(f"<li><code>{html.escape(sk)}</code></li>")

            badge_cls = "ok" if status in ("verified", "playbook") else "warn"
            src_section = ("<h2>Official sources</h2><ul>" + "".join(src_blocks) + "</ul>") if src_blocks else ""
            edit_url = f"https://github.com/{repo}/edit/main/{rel_repo}"
            page_html = (
                f"<header><div class='meta'><a href='../../index.html'>← All Seraph Commons</a>"
                f"<span class='badge'>{html.escape(cc.upper())}</span>"
                f"<span class='badge {badge_cls}'>{html.escape(status or kind[:-1])}</span>"
                f"<span>Checked: {html.escape(checked or '—')}</span>"
                f"<span>Expires: {html.escape(expires or '—')}</span></div>"
                f"<h1 style='margin-top:10px'>{html.escape(title)}</h1>"
                f"<p class='sub'>{html.escape(desc)}</p></header>"
                f"{render_md_body(body)}"
                f"{src_section}"
                f"<div class='notice'><strong>Not legal, tax, or medical advice.</strong> "
                f"This rule was checked on {html.escape(checked or 'the date shown above')} against the official source linked above. "
                f"Always confirm critical deadlines directly with the authority."
                f"<br><a class='btn' href='{html.escape(edit_url)}'>Contribute or update this rule on GitHub →</a></div>"
            )
            dst = out_dir / rel_html
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(page_shell(title, page_html, "../.."), encoding="utf-8")

    # Build index.html
    pills = ["<button class='pill active' data-cc='all'>All</button>"] + [
        f"<button class='pill' data-cc='{html.escape(cc)}'>{html.escape(cc.upper())}</button>"
        for cc in sorted(countries)
    ]
    cards = []
    for e in entries:
        badge_cls = "ok" if e["status"] in ("verified", "playbook") else "warn"
        search_blob = f"{e['title']} {e['desc']} {e['cc']} {e['kind']}".lower()
        cards.append(
            f"<div class='card' data-cc='{html.escape(e['cc'])}' data-q='{html.escape(search_blob)}'>"
            f"<div class='card-title'><a href='{html.escape(e['rel_html'])}'>{html.escape(e['title'])}</a></div>"
            f"<p class='sub' style='margin:0 0 8px'>{html.escape(e['desc'])}</p>"
            f"<div class='meta'><span class='badge'>{html.escape(e['cc'].upper())}</span>"
            f"<span class='badge {badge_cls}'>{html.escape(e['status'] or e['kind'][:-1])}</span>"
            f"<span>Checked {html.escape(e['checked'] or '—')}</span>"
            f"<span>Expires {html.escape(e['expires'] or '—')}</span></div></div>"
        )

    claim_count = sum(1 for e in entries if e["kind"] == "claims")
    pb_count = sum(1 for e in entries if e["kind"] == "playbooks")
    script = """
<script>
const q = document.getElementById('q');
const pills = [...document.querySelectorAll('.pill')];
const cards = [...document.querySelectorAll('.card')];
let activeCc = 'all';
function filter() {
  const term = q.value.trim().toLowerCase();
  for (const c of cards) {
    const okCc = activeCc === 'all' || c.dataset.cc === activeCc;
    const okQ = !term || c.dataset.q.includes(term);
    c.style.display = (okCc && okQ) ? '' : 'none';
  }
}
pills.forEach(p => p.addEventListener('click', () => {
  pills.forEach(x => x.classList.remove('active'));
  p.classList.add('active');
  activeCc = p.dataset.cc;
  filter();
}));
q.addEventListener('input', filter);
</script>
"""
    index_body = (
        f"<header><h1>Seraph Commons</h1>"
        f"<p class='sub'>The verified-rules layer for personal AI agents — {claim_count} quote-verified rules and "
        f"{pb_count} life-moment playbooks, each tied to an official source and checked date. "
        f"<a href='https://github.com/{html.escape(repo)}'>GitHub →</a></p>"
        f"<div class='meta'><span>Built {html.escape(today)}</span>"
        f"<a href='https://github.com/{html.escape(repo)}/blob/main/CONTRIBUTING.md'>Contribute a rule</a>"
        f"<a href='https://github.com/{html.escape(repo)}/blob/main/commons/SOURCES-NOTICE.md'>Sources &amp; Copyright</a></div></header>"
        f"<div class='controls'><input id='q' type='search' placeholder='Search rules, countries, topics (e.g. rent, passport, Kindergeld, Bali)…'>"
        f"{''.join(pills)}</div>"
        f"<div class='grid'>{''.join(cards)}</div>"
        f"<div class='notice'><strong>Not legal, tax, or medical advice.</strong> Every rule is checked against its linked official source on the date shown.</div>"
        f"{script}"
    )
    (out_dir / "index.html").write_text(page_shell("Verified Official Rules & Playbooks", index_body), encoding="utf-8")
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")
    return len(entries)


def main():
    ap = argparse.ArgumentParser(description="Build static browsable HTML site from commons/.")
    ap.add_argument("--root", help="Seraph repo root (defaults to parent of _tools/)")
    ap.add_argument("--out", default="_site", help="Output folder (default: _site)")
    ap.add_argument("--repo", default="SaiStyles/Seraph", help="GitHub owner/repo for edit links")
    args = ap.parse_args()
    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parent.parent
    out = Path(args.out).expanduser()
    if not out.is_absolute():
        out = (root / out).resolve()
    count = build_site(root, out, args.repo)
    print(f"ok: built Seraph Commons site ({count} pages + index.html) in {out}")


if __name__ == "__main__":
    main()
