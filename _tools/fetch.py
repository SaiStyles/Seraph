#!/usr/bin/env python3
"""Fetch an official web page or born-digital PDF and save its unedited text to rules/sources/raw/<key>.md
in the private data folder.

    python3 -I _tools/fetch.py URL KEY ["PUBLISHER"] [--main] [--data-dir DIR]

Agents' own web tools often return a summary, not the page, and a quote checked against a summary
proves nothing. This saves what the page says, recording requested URL, final URL after redirects,
fetch date, publisher, and SHA256 of the raw bytes.

- Respects robots.txt (stdlib urllib.robotparser) and never bypasses refusals or bot challenges.
- Saves full visible HTML text by default (high recall for verbatim quotes); --main narrows to
  <main>/<article>/role="main" when present and substantial.
- Extracts born-digital PDFs with optional pypdf, writing "Page N" markers that _tools/quotes.py
  checks against page citations (e.g. "(key page 3)"). Reports scanned/image-only PDFs honestly.
"""
import argparse
import datetime
import hashlib
import html.parser
import io
import ipaddress
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import resolve_roots  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

USER_AGENT = "Mozilla/5.0 (compatible; seraph-fetch/1.0)"
ROBOTS_AGENT = "seraph-fetch"
SKIP = {"script", "style", "noscript", "svg", "head", "nav", "footer", "template"}
BLOCK = {"p", "div", "li", "br", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "section", "article",
         "td", "th", "dt", "dd", "table", "ul", "ol", "main", "header", "blockquote"}
CHALLENGE_RE = re.compile(
    r"(?:just a moment\.\.\.|checking your browser before accessing|"
    r"enable javascript and cookies to continue|attention required!\s*\|\s*cloudflare|"
    r"verify you are human|ddos protection by|performing security verification)",
    re.I,
)
COOKIE_SHELL_RE = re.compile(
    r"\b(?:cookies?|cookie\s+settings|cookie\s+policy|accept\s+all|manage\s+preferences|"
    r"consent|enable\s+javascript|javascript\s+is\s+required)\b",
    re.I,
)


def validate_public_url(url):
    """Reject non-HTTP(S) schemes and any hostname resolving to non-global IPs (anti-SSRF)."""
    parsed = urllib.parse.urlparse(str(url or ""))
    if parsed.scheme not in ("http", "https"):
        return f"disallowed URL scheme `{parsed.scheme or '(none)'}` (only http and https are allowed)"
    host = (parsed.hostname or "").strip().lower()
    if not host or host in ("localhost",) or host.endswith((".localhost", ".local", ".internal")):
        return f"disallowed internal host `{host or '(empty)'}`"
    try:
        ip_literal = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        ip_literal = None
    if ip_literal is not None:
        if not ip_literal.is_global:
            return f"disallowed non-public IP address `{ip_literal}`"
        return None
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as e:
        return f"could not resolve host `{host}`: {e}"
    if not infos:
        return f"host `{host}` returned no addresses"
    for _, _, _, _, sockaddr in infos:
        try:
            ip = ipaddress.ip_address(sockaddr[0])
        except ValueError:
            return f"invalid resolved address for `{host}`"
        if not ip.is_global:
            return f"host `{host}` resolves to non-public IP `{ip}`"
    return None


class SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        err = validate_public_url(newurl)
        if err:
            raise urllib.error.URLError(f"blocked redirect: {err}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def build_safe_opener():
    return urllib.request.build_opener(SafeRedirectHandler())


class Text(html.parser.HTMLParser):
    def __init__(self, main_only=False):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], 0
        self.main_only = main_only
        self.main_depth = 0
        self.main_stack = []

    def handle_starttag(self, tag, attrs):
        if self.main_only:
            attr_map = dict(attrs)
            is_main = tag in ("main", "article") or str(attr_map.get("role", "")).lower() == "main"
            self.main_stack.append(is_main)
            if is_main:
                self.main_depth += 1
        if tag in SKIP:
            self.skip += 1
        elif tag in BLOCK and (not self.main_only or self.main_depth > 0):
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in SKIP and self.skip:
            self.skip -= 1
        elif tag in BLOCK and (not self.main_only or self.main_depth > 0):
            self.out.append("\n")
        if self.main_only and self.main_stack:
            if self.main_stack.pop() and self.main_depth > 0:
                self.main_depth -= 1

    def handle_data(self, data):
        if not self.skip and (not self.main_only or self.main_depth > 0):
            self.out.append(data)


def check_robots(url):
    """Return True if fetching is allowed by robots.txt (fail-open if robots.txt is absent/unreachable)."""
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return True
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    req = urllib.request.Request(robots_url, headers={"User-Agent": USER_AGENT})
    try:
        with build_safe_opener().open(req, timeout=8) as resp:
            if resp.status >= 400:
                return True
            raw = resp.read(262144).decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError, OSError):
        return True
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(raw.splitlines())
    return rp.can_fetch(ROBOTS_AGENT, url) and rp.can_fetch("*", url)


def html_to_text(html_str, main_only=False):
    parser = Text(main_only=main_only)
    parser.feed(html_str)
    lines = (" ".join(line.split()) for line in "".join(parser.out).splitlines())
    return "\n".join(line for line in lines if line)


def is_challenge_page(text):
    words = len(text.split())
    if words < 180 and bool(CHALLENGE_RE.search(text)):
        return True
    if words < 110 and len(COOKIE_SHELL_RE.findall(text)) >= 3:
        return True
    return False


def extract_pdf_text(body):
    try:
        import pypdf  # optional dependency (BSD-3-Clause)
    except ImportError:
        sys.exit(
            "PDF source: install pypdf (`pip install pypdf`, or run without -I if in user site-packages) "
            "to extract text automatically, or save the pasted text with `Provenance: pasted-by-user`"
        )
    try:
        reader = pypdf.PdfReader(io.BytesIO(body))
    except Exception as e:
        sys.exit(f"could not read PDF ({e}): save the pasted text with `Provenance: pasted-by-user`")
    chunks = []
    for idx, page in enumerate(reader.pages, start=1):
        raw_page = page.extract_text() or ""
        lines = (" ".join(line.split()) for line in raw_page.splitlines())
        cleaned = "\n".join(line for line in lines if line)
        chunks.append(f"Page {idx}\n{cleaned}" if cleaned else f"Page {idx}")
    text = "\n\n".join(chunks)
    word_count = sum(len(c.split()) - 2 for c in chunks)  # exclude "Page N"
    if word_count < 20:
        sys.exit(
            f"PDF appears scanned or image-only ({max(word_count, 0)} words across {len(reader.pages)} page(s)): "
            "needs OCR or an HTML official page; save the pasted text with `Provenance: pasted-by-user`"
        )
    return text, len(reader.pages)


def is_pdf(ctype, body, final_url):
    low_ct = ctype.lower()
    if "application/pdf" in low_ct or body[:5] == b"%PDF-":
        return True
    return urllib.parse.urlparse(final_url).path.lower().endswith(".pdf") and "html" not in low_ct


def main():
    ap = argparse.ArgumentParser(description="Fetch an official web page or PDF into rules/sources/raw/<key>.md in the data folder.")
    ap.add_argument("url", help="URL to fetch")
    ap.add_argument("key", help="kebab-case citation key (saved as rules/sources/raw/<key>.md)")
    ap.add_argument("publisher", nargs="?", default="", help="Publisher or authority name")
    ap.add_argument("--main", action="store_true", help="Prefer <main>/<article>/role=main when substantial")
    ap.add_argument("--force", action="store_true", help="Overwrite an existing raw source file")
    ap.add_argument("--data-dir", help="Private data folder (default: the one now.py --where prints)")
    args = ap.parse_args()

    url, key, publisher = args.url, args.key, args.publisher
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", key):
        sys.exit(f"key must be kebab-case: {key}")

    url_err = validate_public_url(url)
    if url_err:
        sys.exit(f"refused URL: {url_err}")

    root = resolve_roots(explicit_data=args.data_dir)[1]
    dest = root / "rules" / "sources" / "raw" / f"{key}.md"
    if dest.exists() and not args.force:
        sys.exit(f"source already exists: {dest.relative_to(root)} (pass --force to overwrite)")

    if not check_robots(url):
        sys.exit(
            "disallowed by robots.txt. Do not work around it: try another official page, "
            "then ask the user to paste the page text, or list the question as open"
        )

    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with build_safe_opener().open(req, timeout=30) as resp:
            body = resp.read()
            final = resp.geturl()
            ctype = resp.headers.get("Content-Type", "")
            charset = (
                resp.headers.get_content_charset()
                or (re.findall(rb'charset=["\']?([\w-]+)', body[:4096]) or [b"utf-8"])[0].decode()
            )
    except urllib.error.HTTPError as e:
        if e.code in (404, 410):
            sys.exit(f"no such page: HTTP {e.code}. The URL is wrong or the page moved; search for it again")
        sys.exit(
            f"the site refused: HTTP {e.code} {e.reason}. Do not work around it: try another official page, "
            "then ask the user to paste the page text, or list the question as open"
        )
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        sys.exit(
            f"could not reach the site: {getattr(e, 'reason', e)}. Check the URL, "
            "ask the user to paste the page text, or list the question as open"
        )

    extra_headers = []
    if is_pdf(ctype, body, final):
        text, page_count = extract_pdf_text(body)
        extra_headers.append(f"Pages: {page_count}")
        extra_headers.append("Extractor: pypdf")
    elif "html" in ctype.lower():
        html_str = body.decode(charset, "replace")
        full_text = html_to_text(html_str, main_only=False)
        if is_challenge_page(full_text):
            sys.exit(
                "the site returned a challenge/bot-check page (HTTP 200). Do not work around it: "
                "try another official page, then ask the user to paste the page text, or list the question as open"
            )
        text = full_text
        if args.main:
            main_text = html_to_text(html_str, main_only=True)
            if len(main_text.split()) >= 50 and len(main_text.split()) >= 0.35 * len(full_text.split()):
                text = main_text
                extra_headers.append("Extractor: html-main")
        if len(text.split()) < 50:
            sys.exit(f"only {len(text.split())} words of text: the page probably needs JavaScript; save the pasted text with `Provenance: pasted-by-user`")
    else:
        sys.exit(f"not HTML or PDF ({ctype or 'unknown type'}): save the pasted text with `Provenance: pasted-by-user`")

    dest.parent.mkdir(parents=True, exist_ok=True)
    body_text = f"{text}\n"
    header_lines = [
        f"URL: {url}",
        f"Final URL: {final}",
        f"Fetched: {datetime.date.today()}",
        f"Publisher: {publisher}",
        f"SHA256: {hashlib.sha256(body).hexdigest()}",
        f"Text-SHA256: {hashlib.sha256(body_text.encode('utf-8')).hexdigest()}",
        *extra_headers,
    ]
    dest.write_text("\n".join(header_lines) + "\n\n" + body_text, encoding="utf-8")
    note = "" if final == url else f" (redirected to {final}: check it is the page you meant)"
    print(f"wrote {dest.relative_to(root)}: {len(text.split())} words{note}")


if __name__ == "__main__":
    main()
