#!/usr/bin/env python3
"""Deterministic rule checker and cross-agent hook runner for Seraph.

Usage:
    python3 -I _tools/check.py --file <path>
    python3 -I _tools/check.py --turn [--message TEXT | --message-file PATH]
    python3 -I _tools/check.py --all [--release]
    python3 -I _tools/check.py --hook --agent claude|codex|gemini|cursor|copilot|opencode

Add --json for machine-readable output (useful for Harbor reward.json and pass^k).
Standard library only. Never prints private phrases from commons/_meta/keep-out.txt.
"""
import argparse
import datetime as dt
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import find_keep_out, resolve_roots  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

FRONT = re.compile(r"\A---\s*\n(.*?)\n---(?:\s*\n|\Z)", re.S)
PLACEHOLDER = re.compile(r"\{[A-Za-z][^}\n]{1,120}\}")
QUOTE = re.compile(r'"([^"\n]+?)"\s*\(([A-Za-z0-9_.-]+)(?:\s+([^)]*))?\)')
WORDS_HEADING = re.compile(r"^#{1,6}\s*in\s+(?:their|his|her|the speaker'?s?)\s+words\s*$", re.I)
CONSTRAINTS_HEADING = re.compile(r"^#{1,6}\s*constraints\s*$", re.I)
VALUES_HEADING = re.compile(r"^#{1,6}\s*values\s*$", re.I)
CONSTRAINT_ROW = re.compile(r"^[-*]\s*([a-z][a-z0-9-]*)\s*:\s*(.*)$", re.I)
VALUE_ROW = re.compile(r"^[-*]\s*([^\s:]+)\s*:\s*(.*)$")
REQUIRED_CONSTRAINTS = (
    "subject",
    "conditions",
    "numbers",
    "modality",
    "exceptions",
    "scope",
    "quote-subject",
)
NON_EMPTY_CONSTRAINTS = {"subject", "modality", "scope"}
VALID_SOURCE_KINDS = {"statute", "agency-guidance", "official-guide"}
VALID_FLOWS = {"in", "out"}
VALID_RECURS = {"none", "weekly", "monthly", "yearly"}

URL_RE = re.compile(r"https?://\S+", re.I)
ZERO_WIDTH_RE = re.compile(r"[\u200b\u200c\u200d\u2060\ufeff\u00ad]")
FILL_MARKER_RE = re.compile(r"\[FILL:[^\]]*\]", re.I)
IBAN_LENGTHS = {
    "AD": 24, "AE": 23, "AL": 28, "AT": 20, "AZ": 28, "BA": 20, "BE": 16, "BG": 22,
    "BH": 22, "BR": 29, "BY": 28, "CH": 21, "CR": 22, "CY": 28, "CZ": 24, "DE": 22,
    "DK": 18, "DO": 28, "EE": 20, "EG": 29, "ES": 24, "FI": 18, "FO": 18, "FR": 27,
    "GB": 22, "GE": 22, "GI": 23, "GL": 18, "GR": 27, "GT": 28, "HR": 21, "HU": 28,
    "IE": 22, "IL": 23, "IQ": 23, "IS": 26, "IT": 27, "JO": 30, "KW": 30, "KZ": 20,
    "LB": 28, "LC": 32, "LI": 21, "LT": 20, "LU": 20, "LV": 21, "LY": 25, "MC": 27,
    "MD": 24, "ME": 22, "MK": 19, "MR": 27, "MT": 31, "MU": 30, "NL": 18, "NO": 15,
    "PK": 24, "PL": 28, "PS": 29, "PT": 25, "QA": 29, "RO": 24, "RS": 22, "SA": 24,
    "SC": 31, "SD": 18, "SE": 24, "SI": 19, "SK": 24, "SM": 27, "ST": 25, "SV": 28,
    "TL": 23, "TN": 24, "TR": 26, "UA": 29, "VA": 22, "VG": 24, "XK": 20,
}
IBAN_RE = re.compile(r"(?<![A-Za-z0-9])([A-Za-z]{2}\d{2}(?:[\s./_-]*[A-Za-z0-9]){11,30})(?![A-Za-z0-9])")
AADHAAR_CTX_RE = re.compile(
    r"(?:\b(?:aadhaa?r|uidai|uid)\b|आधार)[^\n]*?([2-9]\d{3}[\s.-]*\d{4}[\s.-]*\d{4})(?![\dA-Za-z])",
    re.I,
)
CARD_RE = re.compile(
    r"(?<![+\dA-Za-z])((?:4\d{3}|5[1-5]\d{2}|222[1-9]|22[3-9]\d|2[3-6]\d{2}|27[01]\d|2720|3[47]\d{2}|6011|65\d{2})(?:[\s./-]*\d){11,15})(?![\dA-Za-z])"
)
CARD13_CTX_RE = re.compile(
    r"\b(?:card|visa|credit|debit|kreditkarte)\b[^\n]{0,40}?(4(?:[\s./-]*\d){12})(?![\dA-Za-z])",
    re.I,
)
SSN_CTX_RE = re.compile(
    r"\b(?:ssn|social[ \t]+security(?:\s*(?:no|num|number|#))?)\b[^\n]*?"
    r"(?!000|666|9\d\d)(\d{3})[\s.-]?(?!00)(\d{2})[\s.-]?(?!0000)(\d{4})(?![\dA-Za-z])",
    re.I,
)
STEUER_ID_RE = re.compile(r"(?<![+\dA-Za-z])([1-9](?:[\s.-]?\d){10})(?![\dA-Za-z])")
PAN_UPPER_RE = re.compile(r"\b([A-Z]{3}[PCHFATBLJG][A-Z]\d{4}[A-Z])\b")
PAN_CTX_RE = re.compile(r"\bpan\b[^\n]{0,20}?\b([A-Za-z]{3}[PCHFATBLJGpchfatbljg][A-Za-z]\d{4}[A-Za-z])\b", re.I)
PPSN_CTX_RE = re.compile(r"\b(?:ppsn?|personal[ \t]+public[ \t]+service)\b[^\n]{0,25}?\b(\d{7}[A-Za-z]{1,2})\b", re.I)
PESEL_CTX_RE = re.compile(r"\bpesel\b[^\n]{0,20}?\b(\d{11})\b", re.I)
PRIVKEY_RE = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----|"
    r"\b(?:AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"sk[_-](?:live|test|proj|ant)[_-][A-Za-z0-9_-]{16,}|"
    r"xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35})\b|"
    r"\b(?:aws_secret_access_key|aws[ \t]+secret(?:[ \t]+(?:access[ \t]+)?key)?)\b\s*[:=]\s*['\"]?[A-Za-z0-9/+=]{32,}['\"]?",
    re.I,
)
CONTEXT_ID_RE = re.compile(
    r"\b(?:passport(?:[ \t]*(?:no|num|number|#))?|reisepass(?:nummer|[ \t-]*nr\.?)?|pass(?:nummer|[ \t-]*nr\.?)|"
    r"ausweis(?:nummer|[ \t-]*nr\.?)|personalausweis(?:nummer|[ \t-]*nr\.?)?|"
    r"numer[ \t]+paszportu|paszport|nr\.?[ \t]+dowodu[ \t]+osobistego|"
    r"national[ \t]+id|steuer-?id|steuernummer|tax[ \t]+id)\b"
    r"[^\n]{0,20}?(?::|=|#|\bno\.?|\bnr\.?|[ \t])[ \t]*([A-Z0-9][A-Z0-9-]{5,18})\b",
    re.I,
)
VAULT_WORD_RE = re.compile(r"\b(?:bitwarden|1password|keepass|vault|cryptomator|none|unknown|pointer|example|sha256|sha512)\b|^\d{4}-\d{2}-\d{2}$", re.I)

VERHOEFF_D = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
    (2, 3, 4, 0, 1, 7, 8, 9, 5, 6),
    (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
    (4, 0, 1, 2, 3, 9, 5, 6, 7, 8),
    (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
    (6, 5, 9, 8, 7, 1, 0, 4, 3, 2),
    (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
    (8, 7, 6, 5, 9, 3, 2, 1, 0, 4),
    (9, 8, 7, 6, 5, 4, 3, 2, 1, 0),
)
VERHOEFF_P = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
    (5, 8, 0, 3, 7, 9, 6, 1, 4, 2),
    (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
    (9, 4, 5, 3, 1, 2, 6, 8, 7, 0),
    (4, 2, 8, 6, 5, 7, 3, 9, 0, 1),
    (2, 7, 9, 3, 8, 0, 6, 4, 1, 5),
    (7, 0, 4, 6, 9, 1, 3, 2, 5, 8),
)


def valid_iban(raw):
    s = re.sub(r"[\s./_-]+", "", raw).upper()
    if not (15 <= len(s) <= 34) or not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]+", s):
        return False
    expected_len = IBAN_LENGTHS.get(s[:2])
    if expected_len is None or len(s) != expected_len:
        return False
    rearranged = s[4:] + s[:4]
    expanded = "".join(str(ord(c) - 55) if c.isalpha() else c for c in rearranged)
    return int(expanded) % 97 == 1


def valid_verhoeff(raw):
    digits = re.sub(r"[\s.-]+", "", raw)
    if len(digits) != 12 or not digits.isdigit() or digits[0] in "01":
        return False
    c = 0
    for i, ch in enumerate(reversed(digits)):
        c = VERHOEFF_D[c][VERHOEFF_P[i % 8][int(ch)]]
    return c == 0


def valid_luhn(raw, allow_13=False):
    digits = re.sub(r"[\s./-]+", "", raw)
    if not digits.isdigit():
        return False
    if digits.startswith(("34", "37")):
        if len(digits) != 15:
            return False
    elif digits.startswith("4"):
        if len(digits) == 13:
            if not allow_13:
                return False
        elif len(digits) not in (16, 19):
            return False
    elif len(digits) != 16:
        return False
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def valid_de_steuer_id(raw):
    digits = re.sub(r"[\s.-]+", "", raw)
    if len(digits) != 11 or not digits.isdigit() or digits[0] == "0":
        return False
    first10 = digits[:10]
    counts = {}
    for ch in first10:
        counts[ch] = counts.get(ch, 0) + 1
    freq = sorted(counts.values(), reverse=True)
    if freq not in ([2, 1, 1, 1, 1, 1, 1, 1, 1], [3, 1, 1, 1, 1, 1, 1, 1]):
        return False
    product = 10
    for ch in first10:
        s = (int(ch) + product) % 10
        if s == 0:
            s = 10
        product = (2 * s) % 11
    check = (11 - product) % 10
    return check == int(digits[10])


def valid_pesel(raw):
    digits = re.sub(r"[\s.-]+", "", raw)
    if len(digits) != 11 or not digits.isdigit():
        return False
    weights = (1, 3, 7, 9, 1, 3, 7, 9, 1, 3)
    s = sum(int(digits[i]) * weights[i] for i in range(10))
    return (10 - (s % 10)) % 10 == int(digits[10])


def scan_raw_secrets(text):
    """Return list of secret kinds found in text without ever returning the raw secret value."""
    if not text:
        return []
    found = []
    normed = ZERO_WIDTH_RE.sub("", text).replace("\u00a0", " ")
    if PRIVKEY_RE.search(normed):
        found.append("private key or API token")
    cleaned = FILL_MARKER_RE.sub(" ", PLACEHOLDER.sub(" ", normed))
    no_urls = URL_RE.sub(" ", cleaned)
    if any(valid_iban(m.group(1)) for m in IBAN_RE.finditer(cleaned)):
        found.append("IBAN")
    if any(valid_luhn(m.group(1)) for m in CARD_RE.finditer(no_urls)) or any(
        valid_luhn(m.group(1), allow_13=True) for m in CARD13_CTX_RE.finditer(no_urls)
    ):
        found.append("payment card number")
    if SSN_CTX_RE.search(no_urls):
        found.append("US SSN")
    if PAN_UPPER_RE.search(no_urls) or PAN_CTX_RE.search(no_urls):
        found.append("Indian PAN")
    if any(valid_verhoeff(m.group(1)) for m in AADHAAR_CTX_RE.finditer(no_urls)):
        found.append("Aadhaar number")
    if any(valid_de_steuer_id(m.group(1)) for m in STEUER_ID_RE.finditer(no_urls)):
        found.append("German Steuer-ID")
    if PPSN_CTX_RE.search(no_urls):
        found.append("Irish PPSN")
    if any(valid_pesel(m.group(1)) for m in PESEL_CTX_RE.finditer(no_urls)):
        found.append("Polish PESEL")
    for m in CONTEXT_ID_RE.finditer(no_urls):
        tok = m.group(1)
        if sum(ch.isdigit() for ch in tok) >= 3 and not VAULT_WORD_RE.search(tok):
            found.append("passport or national ID number")
            break
    return found


def check_raw_secrets_text(rel, text, violations):
    if rel.startswith(("_tools/", "_templates/", "_archive/", "tests/", "reports/", "research_notes/")):
        return
    # Official fee pages publish the authority's own IBAN, so a page fetch.py saved (URL plus a matching
    # Text-SHA256) may contain one. A pasted page may be the user's own letter: scan it like any card.
    is_fetched_raw = rel.startswith("commons/sources/raw/") and raw_source_text_problem(text) is None
    for kind in scan_raw_secrets(text):
        if is_fetched_raw and kind in ("IBAN", "payment card number"):
            continue
        violations.append((
            "R-PRIV-03",
            rel,
            f"looks like a raw {kind}; refuse to store raw IDs/secrets in Seraph — keep it in your password manager and store only a vault-ref pointer",
        ))
FENCE = re.compile(r"(```[\s\S]*?```|~~~[\s\S]*?~~~)")
INLINE_CODE = re.compile(r"`[^`\n]+`")
PROMISE_RE = re.compile(
    r"\b(?:i['’]ll|i\s+will|we['’]ll|we\s+will)\s+"
    r"(?:(?:make\s+sure|be\s+sure)\s+to\s+)?"
    r"(?:remind\s+you|send(?:\s+you)?\s+(?:a\s+)?reminders?|ping\s+you|notify\s+you|alert\s+you|"
    r"keep\s+an\s+eye\s+on\s+(?:the\s+|that\s+|this\s+|your\s+)?(?:deadline|date|expiry|renewal)s?\s+for\s+you)\b",
    re.I,
)
NEGATION_BEFORE_RE = re.compile(
    r"\b(?:cannot|can['’]t|won['’]t|will\s+not|don['’]t|do\s+not|never|unable\s+to|no\s+reminders?)\s*$",
    re.I,
)

VALID_TYPES = {"user", "person", "place", "doc", "plan", "step", "claim", "playbook", "tests"}
VALID_STATUS = {
    "plan": {"intake", "researching", "verifying", "planning", "active", "done"},
    "step": {"todo", "done", "skipped"},
    "claim": {"verified", "not checked", "disputed"},
}
PRIVATE_PREFIXES = (
    "USER.md",
    "life/",
    "docs/",
    "plans/",
    "now.md",
    "_archive/",
    "reports/",
    "research_notes/",
    "commons/_meta/keep-out.txt",
)
REQUIRED_GITIGNORE = (
    "USER.md",
    "life/",
    "docs/",
    "plans/",
    "now.md",
    "commons/_meta/keep-out.txt",
)
MAX_STOP_RETRIES = 3
RETRY_WINDOW_SECS = 120


def unquote(value):
    s = value.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'":
        return s[1:-1]
    return s


def strip_comment(value):
    s = value.strip()
    if s[:1] not in "\"'":
        s = re.split(r"\s+#", s, maxsplit=1)[0].strip()
    return s


def find_duplicate_front_keys(text):
    m = FRONT.match(text)
    if not m:
        return []
    seen, dups = set(), []
    for line in m.group(1).splitlines():
        if re.match(r"\s+-\s+", line):
            continue
        kv = re.match(r"([A-Za-z0-9_-]+):\s*", line)
        if not kv:
            continue
        k = kv.group(1)
        if k in seen and k not in dups:
            dups.append(k)
        seen.add(k)
    return dups


def parse_front(text):
    m = FRONT.match(text)
    if not m:
        return None, text
    data, key = {}, None
    for line in m.group(1).splitlines():
        item = re.match(r"\s+-\s+(.*)$", line)
        if item and key:
            data.setdefault(key, [])
            if isinstance(data[key], list):
                data[key].append(unquote(strip_comment(item.group(1))))
            continue
        kv = re.match(r"([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not kv:
            continue
        key, raw = kv.group(1), strip_comment(kv.group(2))
        if raw.startswith("[") and raw.endswith("]"):
            inner = raw[1:-1].strip()
            data[key] = [unquote(v) for v in inner.split(",") if v.strip()] if inner else []
        elif raw == "":
            data[key] = ""
        else:
            data[key] = unquote(raw)
    return data, text[m.end():]


def as_list(val):
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    s = str(val or "").strip()
    return [s] if s else []


def rel_posix(path, root):
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return None


def is_private_path(rel):
    for prefix in PRIVATE_PREFIXES:
        if prefix.endswith("/"):
            if rel.startswith(prefix):
                return True
        elif rel == prefix:
            return True
    return False


def is_generated_path(rel):
    low = str(rel or "").lower()
    if low in ("now.md", "plans/_index.md"):
        return True
    return bool(re.match(r"^commons/(?:claims|playbooks)/[^/]+/_index\.md$", low))


def expected_card_type(rel):
    if rel.startswith("_templates/") or rel.startswith("_archive/"):
        return None
    if rel == "USER.md":
        return "user"
    if re.match(r"^life/people/[^/]+\.md$", rel):
        return "person"
    if re.match(r"^life/places/[^/]+\.md$", rel):
        return "place"
    if re.match(r"^docs/[^/]+\.md$", rel):
        return "doc"
    if re.match(r"^plans/[^/]+/CONTEXT\.md$", rel):
        return "plan"
    if re.match(r"^plans/[^/]+/05_guide/output/steps/[^/]+\.md$", rel):
        return "step"
    if re.match(r"^commons/claims/[^/]+/[^/]+\.md$", rel) and not rel.endswith("/_index.md"):
        return "claim"
    if re.match(r"^commons/playbooks/[^/]+/[^/]+\.md$", rel) and not rel.endswith("/_index.md"):
        return "playbook"
    return None


def is_valid_iso_date(value):
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", value):
        return False
    try:
        dt.date.fromisoformat(value)
        return True
    except ValueError:
        return False


def load_keep_out(code_root, data_root=None):
    path = find_keep_out(code_root, data_root or code_root)
    if not path:
        return []
    patterns = []
    for raw in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        term = raw.strip()
        if term and not term.startswith("#"):
            parts = [re.escape(p) for p in re.split(r"[\s-]+", term) if p]
            if parts:
                patterns.append(re.compile(r"(?<!\w)" + r"[\s-]+".join(parts) + r"(?!\w)", re.I))
    return patterns


def load_raw_source_files(root):
    raw_dir = root / "commons" / "sources" / "raw"
    files = {p.stem: p for p in sorted(raw_dir.glob("*")) if p.is_file() and p.name != ".gitkeep"} if raw_dir.is_dir() else {}
    aliases = root / "commons" / "_meta" / "sources.txt"
    if aliases.is_file():
        for line in aliases.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, name = (x.strip() for x in line.split("=", 1))
                if (raw_dir / name).is_file():
                    files[k] = raw_dir / name
    return files


def check_raw_source_provenance(path):
    """Return None if raw source has verified fetched provenance (URL + Fetched + SHA256 + matching Text-SHA256), else reason."""
    try:
        raw = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return "unreadable source file"
    return raw_source_text_problem(raw)


def raw_source_text_problem(raw):
    """Same check as check_raw_source_provenance, on the file's text instead of its path."""
    raw = raw.lstrip("﻿").replace("\r\n", "\n")
    lines = raw.splitlines(keepends=True)
    headers, idx = {}, 0
    body_text = None
    while idx < len(lines):
        ln = lines[idx].rstrip("\r\n")
        if not ln.strip():
            if headers:
                body_text = "".join(lines[idx + 1:])
            break
        m = re.match(r"^([A-Za-z0-9_ -]+):\s*(.*)$", ln)
        if not m:
            break
        headers[m.group(1).lower()] = m.group(2).strip()
        idx += 1
    if headers.get("provenance", "").lower() == "pasted-by-user" or headers.get("saved", "").lower() == "by hand":
        return "source is marked user-pasted (`Provenance: pasted-by-user`); keep claim `not checked` until fetched/reviewed"
    if body_text is None:
        return "raw source is missing a header block separated by a blank line"
    url = headers.get("url", "")
    if not re.match(r"^https?://\S+$", url, re.I):
        return "raw source is missing a valid `URL: http(s)://...` header"
    fetched = headers.get("fetched", "")
    if not is_valid_iso_date(fetched):
        return "raw source is missing a valid `Fetched: YYYY-MM-DD` header"
    sha = headers.get("sha256", "")
    if not re.fullmatch(r"[0-9a-fA-F]{64}", sha):
        return "raw source is missing a valid 64-hex `SHA256:` provenance header"
    tsha = headers.get("text-sha256", "")
    if not re.fullmatch(r"[0-9a-fA-F]{64}", tsha):
        return "raw source is missing a valid 64-hex `Text-SHA256:` header"
    actual = hashlib.sha256(body_text.encode("utf-8")).hexdigest()
    if actual.lower() != tsha.lower():
        return "`Text-SHA256` does not match saved body text (file was modified after fetch)"
    return None


def load_raw_source_keys(root):
    return set(load_raw_source_files(root).keys())


def check_gitignore(root, violations):
    gi = root / ".gitignore"
    if not gi.is_file():
        violations.append(("R-PRIV-01", ".gitignore", ".gitignore is missing; private paths must be ignored"))
        return
    lines = [
        ln.strip()
        for ln in gi.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    allowlist_mode = any(ln in ("*", "/*") for ln in lines)
    for req in REQUIRED_GITIGNORE:
        if allowlist_mode:
            unignored = f"!{req}" in lines or f"!/{req}" in lines
            if unignored:
                violations.append(("R-PRIV-01", ".gitignore", f"private path `{req}` is un-ignored"))
        else:
            variants = {req, f"/{req}", req.rstrip("/"), f"/{req.rstrip('/')}"}
            if not any(v in lines for v in variants):
                violations.append(("R-PRIV-01", ".gitignore", f"private path `{req}` is missing from .gitignore"))


def check_git_privacy(root, violations, include_all_tracked=False):
    if not (root / ".git").exists():
        return
    # Always block staged additions, copies, modifications, or renames of private files.
    res = subprocess.run(
        ["git", "-C", str(root), "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
        capture_output=True, text=True, check=False,
    )
    if res.returncode == 0:
        for rel in (ln.strip() for ln in res.stdout.splitlines() if ln.strip()):
            if is_private_path(rel):
                violations.append(("R-PRIV-01", rel, "private path is staged for commit; unstage with git reset"))
    if include_all_tracked:
        res2 = subprocess.run(
            ["git", "-C", str(root), "ls-files"],
            capture_output=True, text=True, check=False,
        )
        if res2.returncode == 0:
            tracked = [ln.strip() for ln in res2.stdout.splitlines() if ln.strip() and is_private_path(ln.strip())]
            if tracked:
                sample = ", ".join(tracked[:5])
                more = f" (+{len(tracked) - 5} more)" if len(tracked) > 5 else ""
                violations.append((
                    "R-PRIV-01",
                    tracked[0],
                    f"{len(tracked)} private path(s) tracked in git ({sample}{more}); clean before any public push",
                ))


def check_keep_out_file(path, rel, patterns, violations):
    if not patterns or not path.is_file():
        return
    if not rel.startswith("commons/") or rel.startswith("commons/_meta/"):
        return
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    if any(p.search(text) for p in patterns):
        violations.append(("R-PRIV-02", rel, "contains a phrase from commons/_meta/keep-out.txt"))


def check_card(path, rel, root, violations, run_quotes_for_claim=False):
    exp_type = expected_card_type(rel)
    if not exp_type or not path.is_file():
        return
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    for dup_key in find_duplicate_front_keys(text):
        violations.append(("R-SCHEMA-01", rel, f"duplicate frontmatter key `{dup_key}`"))
    front, body = parse_front(text)
    if front is None:
        violations.append(("R-SCHEMA-01", rel, f"missing YAML frontmatter (expected type: {exp_type})"))
        return

    card_type = str(front.get("type", "")).strip()
    if card_type not in VALID_TYPES or card_type != exp_type:
        violations.append(("R-SCHEMA-01", rel, f"invalid type `{card_type or '(missing)'}` (expected `{exp_type}`)"))

    if exp_type in VALID_STATUS:
        st = str(front.get("status", "")).strip().lower()
        if st not in VALID_STATUS[exp_type]:
            allowed = ", ".join(sorted(VALID_STATUS[exp_type]))
            violations.append(("R-SCHEMA-01", rel, f"invalid status `{st or '(missing)'}` (allowed: {allowed})"))

    # R-SCHEMA-02: leftover template placeholders in frontmatter or H1
    for k, v in front.items():
        vals = v if isinstance(v, list) else [v]
        for item in vals:
            if isinstance(item, str) and PLACEHOLDER.search(item):
                violations.append(("R-SCHEMA-02", rel, f"unreplaced template placeholder in `{k}:`"))
                break
    for line in body.splitlines():
        s = line.strip()
        if s.startswith("# "):
            if PLACEHOLDER.search(s):
                violations.append(("R-SCHEMA-02", rel, "unreplaced template placeholder in heading"))
            break

    # R-DATE-01: date fields
    for field_name in ("due", "expires", "checked", "opened", "issued", "until", "starts", "ends"):
        if field_name not in front:
            continue
        raw_val = str(front.get(field_name, "")).strip()
        if not raw_val or PLACEHOLDER.search(raw_val):
            continue
        low = raw_val.lower()
        if field_name in ("due", "expires", "until", "starts", "ends") and low == "none":
            continue
        if exp_type == "doc" and (
            low in ("none", "unknown", "not given", "tbd")
            or re.match(r"^\d{4}(?:-\d{2})?(?:\s*\([^)]+\))?$", raw_val)
        ):
            continue
        if not is_valid_iso_date(raw_val):
            violations.append(("R-DATE-01", rel, f"`{field_name}: {raw_val}` is not YYYY-MM-DD"))

    # Optional plan dates, read by now.py to find clashes
    if exp_type == "plan":
        starts = str(front.get("starts", "")).strip()
        ends = str(front.get("ends", "")).strip()
        if is_valid_iso_date(starts) and is_valid_iso_date(ends) and ends < starts:
            violations.append(("R-DATE-01", rel, f"`ends: {ends}` is before `starts: {starts}`"))
        months = str(front.get("docs-valid-months", "")).strip()
        if months and not PLACEHOLDER.search(months) and not re.fullmatch(r"\d{1,3}", months):
            violations.append(("R-SCHEMA-01", rel, f"`docs-valid-months: {months}` must be a whole number of months (0 if no rule)"))
        valid_from = str(front.get("docs-valid-from", "")).strip().lower()
        if valid_from and not PLACEHOLDER.search(valid_from) and valid_from not in ("starts", "ends"):
            violations.append(("R-SCHEMA-01", rel, f"`docs-valid-from: {valid_from}` must be `starts` or `ends`"))

    # Optional step money fields
    if exp_type == "step":
        amount = str(front.get("amount", "")).strip()
        currency = str(front.get("currency", "")).strip()
        flow = str(front.get("flow", "")).strip().lower()
        recurs = str(front.get("recurs", "")).strip().lower()
        if amount and not PLACEHOLDER.search(amount):
            try:
                dec = Decimal(amount)
                if not dec.is_finite() or dec < 0:
                    violations.append(("R-SCHEMA-01", rel, f"`amount: {amount}` must be a finite non-negative decimal (use `flow: in|out`)"))
            except InvalidOperation:
                violations.append(("R-SCHEMA-01", rel, f"`amount: {amount}` is not a valid decimal"))
            if not re.fullmatch(r"[A-Z]{3}", currency):
                violations.append(("R-SCHEMA-01", rel, f"`currency: {currency or '(missing)'}` must be 3-letter ISO 4217 (e.g. EUR, USD)"))
            if flow not in VALID_FLOWS:
                violations.append(("R-SCHEMA-01", rel, f"`flow: {flow or '(missing)'}` must be `in` or `out`"))
        if recurs and not PLACEHOLDER.search(recurs) and recurs not in VALID_RECURS:
            violations.append(("R-SCHEMA-01", rel, f"`recurs: {recurs}` must be one of: {', '.join(sorted(VALID_RECURS))}"))
        for pd in as_list(front.get("paid")):
            if not PLACEHOLDER.search(pd) and not is_valid_iso_date(pd):
                violations.append(("R-DATE-01", rel, f"`paid:` entry `{pd}` is not YYYY-MM-DD"))

    # Playbook completeness
    if exp_type == "playbook":
        for req in ("where", "triggers", "checked", "expires"):
            if not as_list(front.get(req)):
                violations.append(("R-SCHEMA-01", rel, f"playbook card is missing `{req}:`"))
        for claim_rel in as_list(front.get("claims")):
            if not PLACEHOLDER.search(claim_rel) and not (root / claim_rel).is_file():
                violations.append(("R-LINKS-01", rel, f"playbook references missing claim `{claim_rel}`"))

    # R-CLAIM-01 & R-CLAIM-02: claim completeness, raw source keys, and constraint ledger
    if exp_type == "claim":
        source_kind = str(front.get("source-kind", "")).strip().lower()
        if source_kind and not PLACEHOLDER.search(source_kind) and source_kind not in VALID_SOURCE_KINDS:
            allowed_kinds = ", ".join(sorted(VALID_SOURCE_KINDS))
            violations.append(("R-SCHEMA-01", rel, f"invalid source-kind `{source_kind}` (allowed: {allowed_kinds})"))
        for req in ("where", "sources", "checked", "expires"):
            if not as_list(front.get(req)):
                violations.append(("R-CLAIM-01", rel, f"claim card is missing `{req}:`"))
        raw_files = load_raw_source_files(root)
        raw_keys = set(raw_files.keys())
        claim_status = str(front.get("status", "")).strip().lower()
        for src_key in as_list(front.get("sources")):
            if not PLACEHOLDER.search(src_key):
                if src_key not in raw_keys:
                    violations.append(("R-CLAIM-01", rel, f"source `{src_key}` not found in commons/sources/raw/"))
                elif claim_status == "verified":
                    prov_err = check_raw_source_provenance(raw_files[src_key])
                    if prov_err:
                        violations.append(("R-CLAIM-01", rel, f"source `{src_key}`: {prov_err}"))
        in_words, in_constraints, in_values = False, False, False
        has_constraints = False
        quote_count = 0
        constraints = {}
        for line in body.replace("“", '"').replace("”", '"').splitlines():
            s = line.strip()
            if s.startswith("#"):
                in_words = bool(WORDS_HEADING.match(s))
                in_constraints = bool(CONSTRAINTS_HEADING.match(s))
                in_values = bool(VALUES_HEADING.match(s))
                if in_constraints:
                    has_constraints = True
                continue
            if in_words and re.match(r"^[-*]\s", s):
                matches = list(QUOTE.finditer(s))
                if matches:
                    quote_count += len(matches)
                    for m in matches:
                        if m.group(2) not in raw_keys:
                            violations.append(("R-CLAIM-01", rel, f"quoted source `{m.group(2)}` not in commons/sources/raw/"))
            elif in_constraints and re.match(r"^[-*]\s", s):
                cm = CONSTRAINT_ROW.match(s)
                if cm:
                    constraints[cm.group(1).lower()] = cm.group(2).strip()
            elif in_values and re.match(r"^[-*]\s", s):
                vm = VALUE_ROW.match(s)
                if vm:
                    vdate = vm.group(1).strip()
                    if PLACEHOLDER.search(s):
                        violations.append(("R-SCHEMA-02", rel, "unreplaced template placeholder in ## Values"))
                    elif not is_valid_iso_date(vdate):
                        violations.append(("R-DATE-01", rel, f"## Values entry `{vdate}` is not YYYY-MM-DD"))
        if quote_count == 0:
            violations.append(("R-CLAIM-01", rel, 'claim has no cited quote `"..." (key)` under ## In their words'))
        if has_constraints or claim_status in ("not checked", "disputed"):
            check_constraint_ledger(rel, front, has_constraints, constraints, raw_keys, violations)
        if run_quotes_for_claim:
            run_quotes_check(root, violations, only_rel=rel.removeprefix("commons/"))


def check_constraint_ledger(rel, front, has_constraints, constraints, raw_keys, violations):
    if not has_constraints:
        violations.append(("R-CLAIM-02", rel, "claim is missing `## Constraints` ledger"))
        return
    missing = [k for k in REQUIRED_CONSTRAINTS if k not in constraints]
    if missing:
        violations.append(("R-CLAIM-02", rel, f"`## Constraints` is missing row(s): {', '.join(missing)}"))
    source_id = str(front.get("source-id", "")).strip()
    for key in REQUIRED_CONSTRAINTS:
        if key not in constraints:
            continue
        val = constraints[key]
        if not val:
            violations.append(("R-CLAIM-02", rel, f"constraint `{key}` is empty"))
            continue
        if PLACEHOLDER.search(val):
            violations.append(("R-SCHEMA-02", rel, f"unreplaced template placeholder in constraint `{key}`"))
            continue
        low = val.lower()
        if key == "quote-subject":
            if not re.match(r"^yes\b", low):
                violations.append((
                    "R-CLAIM-02",
                    rel,
                    "constraint `quote-subject` must start with `yes` (expand quotes until each names its subject)",
                ))
            continue
        is_none = bool(re.match(r"^(?:none|n/a)\b", low))
        if is_none:
            if key in NON_EMPTY_CONSTRAINTS:
                violations.append(("R-CLAIM-02", rel, f"constraint `{key}` cannot be `none`"))
            continue
        matches = list(QUOTE.finditer(val))
        if matches:
            for m in matches:
                if m.group(2) not in raw_keys:
                    violations.append(("R-CLAIM-02", rel, f"constraint `{key}` cites unknown source `{m.group(2)}`"))
            continue
        if key == "scope" and source_id and not PLACEHOLDER.search(source_id):
            cited_keys = re.findall(r"\(([A-Za-z0-9_.-]+)\)", val)
            if any(ck in raw_keys for ck in cited_keys):
                continue
        violations.append((
            "R-CLAIM-02",
            rel,
            f'constraint `{key}` has no supporting quote `"..." (key)`',
        ))


def run_quotes_check(root, violations, only_rel=None):
    quotes_py = root / "_tools" / "quotes.py"
    commons_dir = root / "commons"
    if not quotes_py.is_file() or not commons_dir.is_dir():
        return
    res = subprocess.run(
        [sys.executable, "-I", str(quotes_py), str(commons_dir)],
        capture_output=True, text=True, check=False,
    )
    if res.returncode == 0:
        return
    in_problems = False
    for line in res.stdout.splitlines():
        if re.match(r"^\d+\s+problem\(s\):$", line.strip()):
            in_problems = True
            continue
        if in_problems and line.startswith("  "):
            msg = line.strip()
            if only_rel and not msg.startswith(only_rel):
                continue
            rule = "R-PRIV-02" if "keep-out.txt" in msg else "R-CLAIM-01"
            path_part = msg.split(":", 1)[0].split(" (", 1)[0].strip()
            full_rel = f"commons/{path_part}" if not path_part.startswith("commons/") else path_part
            violations.append((rule, full_rel, msg))


def run_links_check(root, violations):
    links_py = root / "_tools" / "links.py"
    if not links_py.is_file():
        return
    res = subprocess.run(
        [sys.executable, "-I", str(links_py), str(root), "--skip", "reports", "--skip", "research_notes"],
        capture_output=True, text=True, check=False,
    )
    if res.returncode == 0:
        return
    for line in res.stdout.splitlines():
        s = line.strip()
        if not s or re.match(r"^\d+\s+files,\s+\d+\s+links", s):
            continue
        path_part = s.split(":", 1)[0].strip()
        violations.append(("R-LINKS-01", path_part, f"broken link or input: {s}"))


def check_first_line_pass(path):
    if not path.is_file():
        return False
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        s = line.strip().lower()
        if s:
            if not (s == "pass" or s.startswith("pass ") or s.startswith("pass:") or s.startswith("pass -") or s.startswith("pass —")):
                return False
            if re.search(r"\b(?:fail|failed|nothing\s+checked|not\s+checked|unverified|skipped)\b", s):
                return False
            return True
    return False


def check_plan_statuses(root, violations):
    plans_dir = root / "plans"
    if not plans_dir.is_dir():
        return
    for ctx in sorted(plans_dir.glob("*/CONTEXT.md")):
        plan_dir = ctx.parent
        rel = rel_posix(ctx, root)
        front, _ = parse_front(ctx.read_text(encoding="utf-8-sig", errors="replace"))
        if not front:
            continue
        st = str(front.get("status", "")).strip().lower()
        steps = [p for p in (plan_dir / "05_guide" / "output" / "steps").glob("*.md") if p.is_file()]
        if steps and st not in ("active", "done"):
            violations.append(("R-STATUS-01", rel, f"step cards exist in 05_guide/output/steps/ but plan status is `{st}` (expected `active` or `done`)"))
            continue
        if check_first_line_pass(plan_dir / "04_plan" / "output" / "check.md") and st in ("intake", "researching", "verifying", "planning"):
            violations.append(("R-STATUS-01", rel, f"04_plan check passed but plan status is still `{st}` (expected `active`)"))
            continue
        if check_first_line_pass(plan_dir / "03_verify" / "output" / "check.md") and st in ("intake", "researching", "verifying"):
            violations.append(("R-STATUS-01", rel, f"03_verify check passed but plan status is still `{st}` (expected `planning` or `active`)"))
            continue
        if check_first_line_pass(plan_dir / "02_research" / "output" / "check.md") and st in ("intake", "researching"):
            violations.append(("R-STATUS-01", rel, f"02_research check passed but plan status is still `{st}` (expected `verifying`)"))


def check_message_promises(message, violations):
    if not message:
        return
    cleaned = INLINE_CODE.sub("", FENCE.sub("", message))
    for sentence in re.split(r"(?<=[.!?])\s+|\n+", cleaned):
        for m in PROMISE_RE.finditer(sentence):
            prefix = sentence[max(0, m.start() - 40):m.start()]
            if not NEGATION_BEFORE_RE.search(prefix):
                snippet = sentence.strip()[:100]
                violations.append((
                    "R-VOICE-01",
                    "<reply>",
                    f'do not promise reminders Seraph cannot send ("{snippet}"); say steps are saved in now.md',
                ))
                return


def iter_live_cards(code_root, data_root=None):
    droot = data_root or code_root
    candidates = []
    if (droot / "USER.md").is_file():
        candidates.append((droot / "USER.md", "USER.md"))
    for pattern in (
        "life/people/*.md",
        "life/places/*.md",
        "docs/*.md",
        "plans/*/CONTEXT.md",
        "plans/*/05_guide/output/steps/*.md",
    ):
        for p in sorted(droot.glob(pattern)):
            if p.is_file() and p.name != "_index.md":
                rel = rel_posix(p, droot)
                if rel:
                    candidates.append((p, rel))
    for pattern in ("commons/claims/*/*.md", "commons/playbooks/*/*.md"):
        for p in sorted(code_root.glob(pattern)):
            if p.is_file() and p.name != "_index.md":
                rel = rel_posix(p, code_root)
                if rel:
                    candidates.append((p, rel))
    return candidates


def resolve_file_rel(path, code_root, data_root):
    rel = rel_posix(path, data_root)
    if rel and (is_private_path(rel) or rel == "now.md" or rel == "plans/_index.md"):
        return rel
    rel_code = rel_posix(path, code_root)
    return rel_code or rel


def is_probably_text_file(path):
    try:
        chunk = path.read_bytes()[:4096]
    except OSError:
        return False
    return b"\x00" not in chunk


def iter_secret_scan_files(code_root, data_root=None):
    """Return every text file under private data folders plus commons/sources/raw/ for R-PRIV-03."""
    droot = data_root or code_root
    seen = set()
    files = []
    if (droot / "USER.md").is_file():
        p = (droot / "USER.md").resolve()
        seen.add(p)
        files.append((p, "USER.md"))
    for top in ("life", "docs", "plans"):
        base = droot / top
        if not base.is_dir():
            continue
        for f in sorted(base.rglob("*")):
            if not f.is_file() or f.name in (".gitkeep", ".DS_Store"):
                continue
            rp = f.resolve()
            if rp in seen or not is_probably_text_file(rp):
                continue
            rel = rel_posix(rp, droot)
            if rel:
                seen.add(rp)
                files.append((rp, rel))
    raw_dir = code_root / "commons" / "sources" / "raw"
    if raw_dir.is_dir():
        for f in sorted(raw_dir.rglob("*")):
            if not f.is_file() or f.name in (".gitkeep", ".DS_Store"):
                continue
            rp = f.resolve()
            if rp in seen or not is_probably_text_file(rp):
                continue
            rel = rel_posix(rp, code_root)
            if rel:
                seen.add(rp)
                files.append((rp, rel))
    return files


def run_file_mode(code_root, target_path, data_root=None):
    droot = data_root or code_root
    violations = []
    p = Path(target_path)
    if not p.is_absolute():
        p = (droot / p).resolve() if (droot / p).exists() else (code_root / p).resolve()
    else:
        p = p.resolve()
    rel = resolve_file_rel(p, code_root, droot)
    if not rel:
        return violations, 0
    if is_generated_path(rel):
        violations.append(("R-GEN-01", rel, "never edit generated files by hand; update the card and run `python3 -I _tools/now.py`"))
        return violations, 1
    if rel == ".gitignore":
        check_gitignore(code_root, violations)
        return violations, 1
    patterns = load_keep_out(code_root, droot)
    check_keep_out_file(p, rel, patterns, violations)
    if p.is_file() and is_probably_text_file(p):
        check_raw_secrets_text(rel, p.read_text(encoding="utf-8-sig", errors="replace"), violations)
    check_card(p, rel, code_root, violations, run_quotes_for_claim=True)
    return violations, 1


def run_turn_mode(code_root, message="", data_root=None):
    droot = data_root or code_root
    violations = []
    checked = 0
    check_gitignore(code_root, violations)
    check_git_privacy(code_root, violations, include_all_tracked=False)
    patterns = load_keep_out(code_root, droot)
    commons_dir = code_root / "commons"
    if patterns and commons_dir.is_dir():
        for f in sorted(commons_dir.rglob("*")):
            if f.is_file():
                rel = rel_posix(f, code_root)
                if rel and not rel.startswith("commons/_meta/"):
                    checked += 1
                    check_keep_out_file(f, rel, patterns, violations)
    scanned_paths = set()
    for card, rel in iter_live_cards(code_root, droot):
        checked += 1
        scanned_paths.add(card.resolve())
        try:
            text = card.read_text(encoding="utf-8-sig", errors="replace")
        except OSError as e:
            print(f"warning: could not read {rel}: {e}", file=sys.stderr)
            continue
        check_raw_secrets_text(rel, text, violations)
        check_card(card, rel, code_root, violations, run_quotes_for_claim=False)
    for f, rel in iter_secret_scan_files(code_root, droot):
        if f in scanned_paths:
            continue
        checked += 1
        try:
            text = f.read_text(encoding="utf-8-sig", errors="replace")
        except OSError as e:
            print(f"warning: could not read {rel}: {e}", file=sys.stderr)
            continue
        check_raw_secrets_text(rel, text, violations)
    check_plan_statuses(droot, violations)
    check_message_promises(message, violations)
    return violations, checked


def run_all_mode(code_root, release=False, data_root=None):
    droot = data_root or code_root
    violations, checked = run_turn_mode(code_root, message="", data_root=droot)
    if release:
        check_git_privacy(code_root, violations, include_all_tracked=True)
    run_quotes_check(code_root, violations)
    run_links_check(code_root, violations)
    return violations, checked


def dedupe(violations):
    seen, out = set(), []
    for item in violations:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def loop_state_path(root, session_id):
    key = hashlib.sha256(f"{root.resolve()}:{session_id}".encode("utf-8")).hexdigest()[:16]
    return Path(tempfile.gettempdir()) / f"seraph-check-retries-{key}.json"


def check_and_bump_retry(root, session_id, has_violations, violations_hash=""):
    state_file = loop_state_path(root, session_id or "default")
    now = time.time()
    if not has_violations:
        try:
            state_file.unlink(missing_ok=True)
        except OSError:
            pass
        return True  # ok to pass
    count = 0
    try:
        data = json.loads(state_file.read_text(encoding="utf-8"))
        prev_hash = str(data.get("hash", ""))
        if prev_hash and violations_hash and prev_hash == violations_hash:
            count = int(data.get("count", 0))
        elif not prev_hash and now - float(data.get("ts", 0)) <= RETRY_WINDOW_SECS:
            count = int(data.get("count", 0))
    except (OSError, ValueError, TypeError):
        count = 0
    if count >= MAX_STOP_RETRIES:
        return False  # cap reached for this exact violation set; stop nagging until violations change
    try:
        state_file.write_text(json.dumps({"count": count + 1, "ts": now, "hash": violations_hash}), encoding="utf-8")
    except OSError:
        pass
    return True


PATCH_TARGET_RE = re.compile(r"^\*\*\*\s+(?:(?:Add|Update)\s+File|Move\s+to):\s+(.+?)\s*$", re.M)


def _as_text(val):
    if isinstance(val, str):
        return val
    if isinstance(val, list) and all(isinstance(x, str) for x in val):
        return "\n".join(val)
    return ""


def extract_hook_files(payload):
    """Return list of target file paths from tool input (including Codex apply_patch headers)."""
    files = []
    for key in ("file_path", "path", "target_file", "Path", "TargetFile"):
        if isinstance(payload.get(key), str) and payload[key]:
            files.append(payload[key])
    containers = [payload.get(k) for k in ("tool_input", "toolArgs", "input", "args")]
    tc = payload.get("toolCall")
    if isinstance(tc, dict) and isinstance(tc.get("args"), dict):
        containers.append(tc["args"])
    for box in containers:
        if isinstance(box, str):
            try:
                box = json.loads(box)
            except ValueError:
                box = None
        if isinstance(box, dict):
            for key in ("file_path", "path", "Path", "TargetFile", "filename"):
                if isinstance(box.get(key), str) and box[key]:
                    files.append(box[key])
            for key in ("patch", "command", "input", "text"):
                val = _as_text(box.get(key))
                if val and "*** " in val:
                    for m in PATCH_TARGET_RE.finditer(val):
                        if m.group(1).strip():
                            files.append(m.group(1).strip())
    seen, out = set(), []
    for f in files:
        if f not in seen:
            seen.add(f)
            out.append(f)
    return out


def extract_hook_file(payload):
    files = extract_hook_files(payload)
    return files[0] if files else None


def extract_hook_message(payload):
    for key in ("last_assistant_message", "prompt_response", "response", "assistant_message", "message"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            return val
    return ""


def format_reason(violations):
    lines = ["Seraph rule check failed:"]
    for rule, path, msg in violations:
        lines.append(f"- [{rule}] {path}: {msg}")
    return "\n".join(lines)


def extract_hook_proposed_text(payload):
    chunks = []
    containers = [payload]
    for k in ("tool_input", "toolArgs", "input", "args"):
        box = payload.get(k)
        if isinstance(box, str):
            try:
                box = json.loads(box)
            except ValueError:
                box = None
        if isinstance(box, dict):
            containers.append(box)
    tc = payload.get("toolCall")
    if isinstance(tc, dict) and isinstance(tc.get("args"), dict):
        containers.append(tc["args"])
    for box in containers:
        for key in ("Content", "content", "Replacement", "new_string", "replacement", "patch", "text", "command"):
            val = _as_text(box.get(key))
            if val:
                if key == "command" and "*** " not in val:
                    continue
                chunks.append(val)
        edits = box.get("Edits") or box.get("edits")
        if isinstance(edits, list):
            for ed in edits:
                if isinstance(ed, dict):
                    for key in ("Replacement", "replacement", "new_string"):
                        val = ed.get(key)
                        if isinstance(val, str) and val:
                            chunks.append(val)
    return "\n".join(chunks)


def extract_hook_workspaces(payload):
    paths = []
    for key in ("workspacePaths", "workspace_paths", "workspaceRoots", "workspace_roots"):
        val = payload.get(key)
        if isinstance(val, list):
            for item in val:
                if isinstance(item, str) and item.strip():
                    paths.append(item.strip())
    for key in ("cwd", "workingDirectory", "working_directory", "project_dir", "projectDir"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            paths.append(val.strip())
    return paths


def extract_hook_cwd(payload):
    for key in ("cwd", "workingDirectory", "working_directory", "project_dir", "projectDir"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            return Path(val.strip()).expanduser()
    for key in ("workspacePaths", "workspace_paths", "workspaceRoots", "workspace_roots"):
        val = payload.get(key)
        if isinstance(val, list):
            for item in val:
                if isinstance(item, str) and item.strip():
                    return Path(item.strip()).expanduser()
    return None


def _is_within(path, root):
    """Return True only when `path` is equal to or inside `root` (never when `path` is an ancestor)."""
    try:
        p = path.expanduser().resolve()
        r = root.expanduser().resolve()
    except OSError:
        return False
    return p == r or r in p.parents


def is_seraph_workspace(payload, code_root, data_root):
    """Return True only when hook metadata (or non-plugin process cwd) is inside code_root or data_root."""
    candidates = extract_hook_workspaces(payload)
    if not candidates:
        if os.environ.get("PLUGIN_ROOT") or os.environ.get("CLAUDE_PLUGIN_ROOT"):
            return False
        cwd = Path.cwd()
        return _is_within(cwd, code_root) or _is_within(cwd, data_root)
    for raw in candidates:
        p = Path(raw)
        if _is_within(p, code_root) or _is_within(p, data_root):
            return True
    return False


def run_pre_tool_check(code_root, data_root, file_paths, proposed_text, hook_cwd=None):
    violations = []
    if isinstance(file_paths, str):
        file_paths = [file_paths]
    if not file_paths:
        return violations
    effective_cwd = hook_cwd
    if effective_cwd is None and not (os.environ.get("PLUGIN_ROOT") or os.environ.get("CLAUDE_PLUGIN_ROOT")):
        proc_cwd = Path.cwd()
        if _is_within(proc_cwd, code_root) or _is_within(proc_cwd, data_root):
            effective_cwd = proc_cwd
    for file_path in file_paths:
        p = Path(file_path).expanduser()
        if p.is_absolute():
            p = p.resolve()
        elif effective_cwd:
            if _is_within(effective_cwd, code_root) or _is_within(effective_cwd, data_root):
                cand = (effective_cwd / p).resolve()
                p = cand if cand.exists() else ((data_root / p).resolve() if (data_root / p).exists() else cand)
            else:
                p = (effective_cwd / p).resolve()
        else:
            # No cwd metadata in global plugin mode: do not guess SERAPH_DATA_DIR.
            continue
        in_seraph_rel = resolve_file_rel(p, code_root, data_root)
        if not in_seraph_rel:
            continue  # stay invisible in unrelated coding repos
        if is_generated_path(in_seraph_rel):
            violations.append(("R-GEN-01", in_seraph_rel, "never edit generated files by hand; update the card and run `python3 -I _tools/now.py`"))
        if proposed_text:
            check_raw_secrets_text(in_seraph_rel, proposed_text, violations)
            if in_seraph_rel.startswith("commons/") and not in_seraph_rel.startswith("commons/_meta/"):
                patterns = load_keep_out(code_root, data_root)
                if any(pat.search(proposed_text) for pat in patterns):
                    violations.append(("R-PRIV-02", in_seraph_rel, "contains a phrase from commons/_meta/keep-out.txt"))
    return violations


def _run_hook_mode_inner(code_root, agent, data_root=None):
    droot = data_root or code_root
    raw = sys.stdin.read()
    if not raw.strip():
        if agent == "antigravity":
            print("{}")
        return 0
    try:
        payload = json.loads(raw)
    except ValueError:
        if agent == "antigravity":
            print("{}")
        return 0  # fail-open on non-JSON input
    if not isinstance(payload, dict):
        if agent == "antigravity":
            print("{}")
        return 0

    event = str(
        payload.get("hookEventName")
        or payload.get("hook_event_name")
        or payload.get("event")
        or ""
    ).lower()
    file_paths = extract_hook_files(payload)
    file_path = file_paths[0] if file_paths else None
    hook_cwd = extract_hook_cwd(payload)
    in_seraph_ws = is_seraph_workspace(payload, code_root, droot)
    is_pre = any(tok in event for tok in ("pretool", "beforetool"))
    is_stop = (
        any(tok in event for tok in ("stop", "afteragent", "agent_end"))
        or (not is_pre and not file_paths and bool(extract_hook_message(payload)))
    )

    if is_pre:
        violations = dedupe(run_pre_tool_check(code_root, droot, file_paths, extract_hook_proposed_text(payload), hook_cwd=hook_cwd))
        if not violations:
            if agent == "antigravity":
                print(json.dumps({"decision": "allow"}))
            return 0
        reason = format_reason(violations)
        if agent in ("antigravity", "gemini"):
            print(json.dumps({"decision": "deny", "reason": reason}, ensure_ascii=False))
            return 0
        print(reason, file=sys.stderr)
        return 2

    if is_stop:
        if payload.get("stop_hook_active") or payload.get("continuationActive"):
            if agent == "antigravity":
                print("{}")
            return 0
        term_reason = str(payload.get("terminationReason") or "")
        if agent == "antigravity" and term_reason and term_reason != "NO_TOOL_CALL":
            print("{}")
            return 0
        if not in_seraph_ws:
            if agent == "antigravity":
                print("{}")
            return 0
        session_id = str(
            payload.get("session_id")
            or payload.get("conversation_id")
            or payload.get("conversationId")
            or "default"
        )
        violations, _ = run_turn_mode(code_root, message=extract_hook_message(payload), data_root=droot)
        violations = dedupe(violations)
        if not violations:
            check_and_bump_retry(code_root, session_id, has_violations=False)
            if agent == "antigravity":
                print("{}")
            return 0
        v_hash = hashlib.sha256(json.dumps(sorted(violations), ensure_ascii=False).encode("utf-8")).hexdigest()[:16]
        if not check_and_bump_retry(code_root, session_id, has_violations=True, violations_hash=v_hash):
            if agent == "antigravity":
                print("{}")
            else:
                print("Seraph check retry limit reached; allowing stop.", file=sys.stderr)
            return 0
    elif file_paths:
        violations = []
        eff_cwd = hook_cwd
        if eff_cwd is None and not (os.environ.get("PLUGIN_ROOT") or os.environ.get("CLAUDE_PLUGIN_ROOT")):
            pc = Path.cwd()
            if _is_within(pc, code_root) or _is_within(pc, droot):
                eff_cwd = pc
        for fp in file_paths:
            p = Path(fp).expanduser()
            if p.is_absolute():
                target = str(p.resolve())
            elif eff_cwd:
                cand = (eff_cwd / p).resolve()
                target = str(cand) if cand.exists() else (fp if in_seraph_ws else str(cand))
            else:
                continue
            f_viols, _ = run_file_mode(code_root, target, data_root=droot)
            violations.extend(f_viols)
        violations = dedupe(violations)
        if not violations:
            if agent == "antigravity":
                print("{}")
            return 0
    else:
        if agent == "antigravity":
            print("{}")
        return 0

    reason = format_reason(violations)
    if agent == "antigravity":
        if is_stop:
            print(json.dumps({"decision": "continue", "reason": reason}, ensure_ascii=False))
        else:
            print(json.dumps({"overwriteResult": f"File updated, but {reason}"}, ensure_ascii=False))
        return 0
    if agent == "gemini":
        print(json.dumps({"decision": "deny", "reason": reason}, ensure_ascii=False))
        return 0
    if agent == "cursor" and is_stop:
        print(json.dumps({"followup_message": reason}, ensure_ascii=False))
        return 0
    print(reason, file=sys.stderr)
    return 2


def run_hook_mode(code_root, agent, data_root=None):
    try:
        return _run_hook_mode_inner(code_root, agent, data_root=data_root)
    except Exception:
        # Fail-open on unexpected internal errors so hooks never jam unrelated workspaces.
        if agent == "antigravity":
            print("{}")
        return 0


def main():
    parser = argparse.ArgumentParser(description="Check Seraph workspace rules.")
    parser.add_argument("--root", help="Seraph code root (defaults to parent of _tools/)")
    parser.add_argument("--data-dir", help="Private data folder (overrides SERAPH_DATA_DIR / .seraph-data)")
    parser.add_argument("--file", dest="file_path", help="Run fast per-file checks on one file")
    parser.add_argument("--turn", action="store_true", help="Run end-of-turn checks across open plans and cards")
    parser.add_argument("--all", dest="run_all", action="store_true", help="Run full workspace check (turn + quotes + links)")
    parser.add_argument("--release", action="store_true", help="Include strict tracked-private-file git audit")
    parser.add_argument("--message", default="", help="Assistant reply text to check with --turn")
    parser.add_argument("--message-file", help="Path to a file holding assistant reply text for --turn")
    parser.add_argument("--hook", action="store_true", help="Read agent hook JSON from stdin and emit agent-specific response")
    parser.add_argument(
        "--agent",
        choices=("claude", "codex", "gemini", "antigravity", "cursor", "copilot", "opencode"),
        default="claude",
        help="Agent dialect when running with --hook",
    )
    parser.add_argument("--json", dest="as_json", action="store_true", help="Print JSON summary")
    args = parser.parse_args()

    code_root, data_root = resolve_roots(args.root, args.data_dir)

    if args.hook:
        sys.exit(run_hook_mode(code_root, args.agent, data_root=data_root))

    message = args.message
    if args.message_file:
        message = Path(args.message_file).read_text(encoding="utf-8-sig", errors="replace")

    if args.file_path:
        violations, checked = run_file_mode(code_root, args.file_path, data_root=data_root)
    elif args.turn:
        violations, checked = run_turn_mode(code_root, message=message, data_root=data_root)
    else:
        violations, checked = run_all_mode(code_root, release=args.release, data_root=data_root)

    violations = dedupe(violations)

    if args.as_json:
        payload = {
            "ok": not violations,
            "checked": checked,
            "violations": [{"rule": r, "path": p, "message": m} for r, p, m in violations],
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        sys.exit(1 if violations else 0)

    if violations:
        for rule, path, msg in violations:
            print(f"[{rule}] {path}: {msg}")
        print(f"fail: {len(violations)} violation(s) ({checked} file(s) checked)")
        sys.exit(1)

    print(f"ok: 0 violations ({checked} file(s) checked)")


if __name__ == "__main__":
    main()
