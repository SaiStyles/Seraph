#!/usr/bin/env python3
"""Write now.md: what clashes, is overdue, due soon, open at intake, money ahead, waiting, expiring or stale.

    python3 -I _tools/now.py [ROOT] [--days N] [--today YYYY-MM-DD]
    python3 -I _tools/now.py --changed life/places/home.md
    python3 -I _tools/now.py --where
    python3 -I _tools/now.py --ics seraph.ics
    python3 -I _tools/now.py --notify https://ntfy.sh/your-topic [--notify-detail] [--dry-run]

ROOT defaults to the folder that holds _tools/. The cards are read from the private data folder
(~/.seraph unless SERAPH_DATA_DIR or --data-dir says otherwise; --where prints it). N (default 30)
is how far ahead "due soon" and "money ahead" look; documents are flagged 90 days before they
expire. Reads only frontmatter, never calls a model. Never edit now.md by hand: rerun this.
Standard library only.

It reads:
  plans/*/CONTEXT.md                       status, title, opened, depends-on, uses, starts, ends, docs-valid-*
  plans/*/03_steps/output/*.md             status, due, blocked-by, claims, amount, currency, flow, recurs, until, paid
  docs/*.md                                expires, description, used-by
  commons/claims/**/*.md                   expires (only claims an open step cites)
A plan archived in _archive/plans/ counts as done. It also rebuilds plans/_index.md (via index.py).
Clashes are dates that collide across cards: a document that runs out before, during or too soon
after a plan (docs-valid-months, from a verified rule), a deadline that falls during another plan,
two plans whose dates overlap, and a plan that starts before the plan it depends on is finished.
--changed CARD lists the open plans whose uses: names CARD, so they can be revisited.
"""
import argparse
import calendar
import datetime as dt
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import resolve_roots  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

FRONT = re.compile(r"\A---\s*\n(.*?)\n---(?:\s*\n|\Z)", re.S)


def front(path):
    """Parse the simple YAML this workspace uses: key: value, key: [a, b], or key: then - items."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError:
        return {}
    m = FRONT.match(text)
    if not m:
        return {}
    data, key = {}, None
    for line in m.group(1).splitlines():
        item = re.match(r"\s+-\s+(.*)$", line)
        if item and key:
            data.setdefault(key, [])
            if isinstance(data[key], list):
                data[key].append(unquote(item.group(1)))
            continue
        kv = re.match(r"([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not kv:
            continue
        key, value = kv.group(1), kv.group(2).strip()
        if value[:1] not in "\"'":
            value = re.split(r"\s+#", value, maxsplit=1)[0].strip()
        if value.startswith("[") and value.endswith("]"):
            data[key] = [unquote(v) for v in value[1:-1].split(",") if v.strip()]
        elif value == "":
            data[key] = []
        else:
            data[key] = unquote(value)
    return data


def unquote(s):
    s = s.strip()
    return s[1:-1] if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'" else s


def parse_date(value):
    s = str(value or "").strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return None
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        return None


def parse_decimal(value):
    s = str(value or "").strip()
    if not s:
        return None
    try:
        d = Decimal(s)
        return d if d.is_finite() and d >= 0 else None
    except InvalidOperation:
        return None


def as_list(value):
    return value if isinstance(value, list) else ([value] if value else [])


def status(f):
    return str(f.get("status", "")).split("#")[0].strip().lower()


def add_months(d, months):
    total = (d.year * 12 + (d.month - 1)) + months
    year, month = divmod(total, 12)
    month += 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return dt.date(year, month, day)


def add_years(d, years):
    year = d.year + years
    day = min(d.day, calendar.monthrange(year, d.month)[1])
    return dt.date(year, d.month, day)


def expand_recurring_dates(start, recurs, until, today, soon, paid_dates=None):
    """Expand unpaid recurring occurrences (lookback 365d for unpaid obligations, up to soon)."""
    rec = str(recurs or "").strip().lower()
    paid = set(paid_dates or ())
    if not rec or rec == "none":
        if start is None or start <= soon:
            return [start] if (start is None or start not in paid) else []
        return []
    if start is None:
        return []
    end = min(soon, until) if until else soon
    if start > end:
        return []
    floor = today - dt.timedelta(days=365)
    if rec == "weekly":
        k = max(0, ((floor - start).days // 7) - 1) if floor > start else 0
    elif rec == "monthly":
        k = max(0, (floor.year - start.year) * 12 + (floor.month - start.month) - 1) if floor > start else 0
    elif rec == "yearly":
        k = max(0, (floor.year - start.year) - 1) if floor > start else 0
    else:
        return []
    dates = []
    while True:
        if rec == "weekly":
            occ = start + dt.timedelta(days=7 * k)
        elif rec == "monthly":
            occ = add_months(start, k)
        else:
            occ = add_years(start, k)
        if occ > end:
            break
        if occ >= floor and occ not in paid:
            dates.append(occ)
        k += 1
    return dates


def expand_money_dates(start, recurs, until, today, soon, paid_dates=None):
    return expand_recurring_dates(start, recurs, until, today, soon, paid_dates=paid_dates)


def plan_window(f):
    """Return (starts, ends) when a plan has real-world dates, else None. One date alone is a one-day window."""
    s, e = parse_date(f.get("starts")), parse_date(f.get("ends"))
    if not s and not e:
        return None
    s, e = s or e, e or s
    return (s, e) if e >= s else None


def parse_months(value):
    s = str(value or "").strip()
    return int(s) if re.fullmatch(r"\d{1,3}", s) else 0


def norm_rel(path):
    return str(path).replace("\\", "/").lstrip("./").strip("/")


def find_clashes(plans, docs, today, plan_soon_days=60):
    """Find dates that collide across the user's cards, using only dates already written down.

    plans: slug -> {"title", "window": (starts, ends) or None, "valid_months", "valid_from": "starts"|"ends", "docs": [doc rel],
                    "depends_on": [slug], "status", "steps": [(due, desc, rel, recurring)]}
    docs:  rel  -> {"name", "expires": date or None}
    Returns [(sort_date, key, text)], soonest first. Only clashes that still lie ahead are kept.
    """
    def plan_link(slug):
        return f"[{plans[slug]['title']}](plans/{slug}/CONTEXT.md)"

    def span(w):
        return f"{w[0]}" if w[0] == w[1] else f"{w[0]} to {w[1]}"

    clashes = []
    dated = {slug: p for slug, p in plans.items() if p["window"] and p["window"][1] >= today}

    # 1. A document the plan uses runs out before, during, or too soon after it.
    for slug, p in dated.items():
        s, e = p["window"]
        months = p["valid_months"]
        # Entry rules count from different days: some from arrival (starts), some from departure (ends).
        anchor_word, anchor = ("starts", s) if p.get("valid_from") == "starts" else ("ends", e)
        need = max(e, add_months(anchor, months))  # a document must at least last until the plan ends
        for doc_rel in p["docs"]:
            doc = docs.get(doc_rel)
            if not doc or not doc["expires"] or doc["expires"] >= need:
                continue
            exp = doc["expires"]
            word = "expired" if exp < today else "expires"
            name = f"[{doc['name']}]({doc_rel})"
            if exp < s:
                text = f"{name} {word} {exp}, before {plan_link(slug)} starts on {s}."
            elif exp <= e:
                text = f"{name} {word} {exp}, during {plan_link(slug)} ({span(p['window'])})."
            else:
                text = (f"{name} {word} {exp}, but {plan_link(slug)} needs it valid until {need} "
                        f"({months} months after it {anchor_word} on {anchor}).")
            clashes.append((min(exp, s), f"doc|{slug}|{doc_rel}|{exp}|{need}", text))

    # 2. A one-off deadline from one plan falls while another plan is happening.
    for slug, p in plans.items():
        for due, desc, rel, recurring in p["steps"]:
            if recurring or not due or due < today:
                continue
            for other, q in dated.items():
                if other != slug and q["window"][0] <= due <= q["window"][1]:
                    clashes.append((due, f"during|{rel}|{other}|{due}",
                                    f"[{desc}]({rel}) ({plans[slug]['title']}) is due {due}, "
                                    f"during {plan_link(other)} ({span(q['window'])})."))

    # 3. Two plans with dates overlap.
    slugs = sorted(dated)
    for i, a in enumerate(slugs):
        for b in slugs[i + 1:]:
            (sa, ea), (sb, eb) = dated[a]["window"], dated[b]["window"]
            if sa <= eb and sb <= ea:
                clashes.append((max(sa, sb), f"overlap|{a}|{b}|{sa}|{sb}",
                                f"{plan_link(a)} ({span((sa, ea))}) overlaps {plan_link(b)} ({span((sb, eb))}): "
                                f"check they fit together."))

    # 4. A plan starts before the plan it waits on is finished.
    for slug, p in dated.items():
        s = p["window"][0]
        if s < today:
            continue
        for dep in p["depends_on"]:
            q = plans.get(dep)
            if not q or q["status"] == "done":
                continue
            late = [(due, desc, rel) for due, desc, rel, _ in q["steps"] if due and due >= s]
            for due, desc, rel in late:
                clashes.append((s, f"dep|{slug}|{rel}|{due}",
                                f"{plan_link(slug)} starts {s}, but it waits on {plan_link(dep)}, "
                                f"where [{desc}]({rel}) is not due until {due}."))
            if not q["steps"] and q["status"] in ("intake", "researching", "planning") \
                    and (s - today).days <= plan_soon_days:
                clashes.append((s, f"dep|{slug}|{dep}|unplanned|{s}",
                                f"{plan_link(slug)} starts {s}, but {plan_link(dep)}, which it waits on, "
                                f"has no steps yet."))
    return sorted(clashes, key=lambda c: (c[0], c[1]))


def ics_escape(text):
    return (
        str(text)
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def ics_fold(line):
    encoded = line.encode("utf-8")
    if len(encoded) <= 75:
        return line
    parts, cur = [], bytearray()
    limit = 75
    for ch in line:
        b = ch.encode("utf-8")
        if len(cur) + len(b) > limit:
            parts.append(cur.decode("utf-8"))
            cur = bytearray(b" " + b)
            limit = 75
        else:
            cur.extend(b)
    if cur:
        parts.append(cur.decode("utf-8"))
    return "\r\n".join(parts)


def write_ics(path, events, today):
    dtstamp = f"{today.strftime('%Y%m%d')}T000000Z"
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Seraph//now.py//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
    ]
    for ev in sorted(events, key=lambda x: (x[0], x[1])):
        d, uid_seed, summary, desc = ev[:4]
        rrule = ev[4] if len(ev) > 4 else ""
        exdates = ev[5] if len(ev) > 5 else ()
        uid = hashlib.sha256(uid_seed.encode("utf-8")).hexdigest()[:24] + "@seraph.local"
        end_d = d + dt.timedelta(days=1)
        lines += [
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTAMP:{dtstamp}",
            f"DTSTART;VALUE=DATE:{d.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{end_d.strftime('%Y%m%d')}",
        ]
        if rrule:
            lines.append(f"RRULE:{rrule}")
        if exdates:
            ex_str = ",".join(ed.strftime("%Y%m%d") for ed in sorted(exdates))
            lines.append(f"EXDATE;VALUE=DATE:{ex_str}")
        lines += [
            f"SUMMARY:{ics_escape(summary)}",
            f"DESCRIPTION:{ics_escape(desc)}",
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            "TRIGGER:-P1D",
            "DESCRIPTION:Seraph due item",
            "END:VALARM",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    content = "\r\n".join(ics_fold(ln) for ln in lines) + "\r\n"
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(content.encode("utf-8"))
    return len(events)


def send_notifications(url, items, state_path, today, token="", detail=False, dry_run=False):
    sent = {}
    if state_path.is_file():
        try:
            loaded = json.loads(state_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("sent"), dict):
                sent = dict(loaded["sent"])
        except (OSError, ValueError):
            sent = {}

    active_keys = {k for k, _, _ in items}
    new_items = [(k, d, label) for k, d, label in items if k not in sent]
    if not new_items:
        print("notify: 0 new items due")
        return 0

    if detail:
        lines = [f"{len(new_items)} item(s) due or overdue ({today}):"]
        for _, d, label in sorted(new_items, key=lambda x: (x[1], x[2])):
            lines.append(f"- {d}: {label}")
        body = "\n".join(lines)
    else:
        body = f"{len(new_items)} item(s) due or overdue in Seraph ({today}). Open now.md."

    if dry_run:
        print(f"notify dry-run -> {url}\n{body}")
        return len(new_items)

    headers = {"Title": "Seraph", "Tags": "calendar", "Content-Type": "text/plain; charset=utf-8"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=body.encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            if not (200 <= resp.status < 300):
                sys.exit(f"notify failed: HTTP {resp.status}")
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        sys.exit(f"notify failed: {getattr(e, 'reason', e)}")

    pruned = {k: v for k, v in sent.items() if k in active_keys}
    for k, _, _ in new_items:
        pruned[k] = today.isoformat()
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps({"sent": pruned}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"notify: sent {len(new_items)} new item(s) to {url}")
    return len(new_items)


def main():
    ap = argparse.ArgumentParser(description="Generate now.md (and optional .ics / ntfy notifications).")
    ap.add_argument("root", nargs="?", help="Seraph code root (defaults to parent of _tools/)")
    ap.add_argument("--data-dir", help="Private data folder (overrides SERAPH_DATA_DIR / .seraph-data)")
    ap.add_argument("--days", type=int, default=30, help="Lookahead window in days (default: 30)")
    ap.add_argument("--today", help="Override today's date (YYYY-MM-DD, useful for tests/replays)")
    ap.add_argument("--changed", help="List open plans whose uses: names this card path")
    ap.add_argument("--where", action="store_true", help="Print the private data folder and exit")
    ap.add_argument("--ics", help="Write an all-day .ics calendar export to this path")
    ap.add_argument("--notify", help="POST newly due/overdue items to an ntfy topic URL")
    ap.add_argument("--notify-token", default="", help="Bearer token for ntfy (or SERAPH_NTFY_TOKEN env)")
    ap.add_argument("--notify-state", help="Path to sent-state JSON (default: <root>/.seraph-notify-state.json)")
    ap.add_argument("--notify-detail", action="store_true", help="Include step labels in notification body (self-hosted servers only)")
    ap.add_argument("--lead-days", type=int, default=3, help="Notify this many days before a deadline in addition to due/overdue (default: 3)")
    ap.add_argument("--dry-run", action="store_true", help="Print notification payload without sending")
    args = ap.parse_args()

    code_root, data_root = resolve_roots(args.root, args.data_dir)
    root = data_root
    if args.where:
        print(data_root)
        return
    days = args.days
    if args.today:
        today = parse_date(args.today)
        if not today:
            sys.exit(f"invalid --today date (expected YYYY-MM-DD): {args.today}")
    else:
        today = dt.date.today()
    soon = today + dt.timedelta(days=days)
    lead_soon = today + dt.timedelta(days=max(0, args.lead_days))
    doc_soon = today + dt.timedelta(days=90)
    doc_urgent = today + dt.timedelta(days=14)

    overdue, due, intake_open, waiting, blocked, expiring, stale = [], [], [], [], [], [], []
    money_items = []
    money_totals = {}  # currency -> {"in": Decimal, "out": Decimal}
    ics_events = []
    notify_items = []

    plans = {}
    plans_dir = root / "plans"
    if plans_dir.is_dir():
        for ctx in sorted(plans_dir.glob("*/CONTEXT.md")):
            plans[ctx.parent.name] = (ctx.parent, front(ctx))
    done = {slug for slug, (_, f) in plans.items() if status(f) == "done"}
    archive_dir = root / "_archive" / "plans"
    if archive_dir.is_dir():
        done |= {p.name for p in archive_dir.glob("*") if p.is_dir()}

    if args.changed:
        raw_arg = args.changed.strip()
        p_arg = Path(raw_arg).expanduser()
        target = None
        if p_arg.is_absolute():
            p_res = p_arg.resolve()
            for base in (root.resolve(), code_root.resolve()):
                try:
                    target = p_res.relative_to(base).as_posix()
                    break
                except ValueError:
                    pass
        if not target:
            target = raw_arg.replace("\\", "/").lstrip("./").strip("/")
        hits = [
            slug for slug, (_, f) in plans.items()
            if slug not in done and target in [u.replace("\\", "/").lstrip("./").strip("/") for u in as_list(f.get("uses"))]
        ]
        print("\n".join(f"{slug} uses {target}: revisit it" for slug in hits) or f"no open plan uses {target}")
        return

    cited_claims = {}
    plan_info = {}
    for slug, (folder, f) in plans.items():
        if slug in done:
            continue
        plan_st = status(f)
        plan_info[slug] = {
            "title": str(f.get("title") or slug).strip(),
            "window": plan_window(f),
            "valid_months": parse_months(f.get("docs-valid-months")),
            "valid_from": str(f.get("docs-valid-from") or "ends").strip().lower(),
            "docs": [norm_rel(u) for u in as_list(f.get("uses")) if norm_rel(u).startswith("docs/")],
            "depends_on": [str(d).strip() for d in as_list(f.get("depends-on"))],
            "status": plan_st,
            "steps": [],
        }
        if plan_st in ("intake", "researching", "planning"):
            title = str(f.get("title") or slug).strip()
            opened = str(f.get("opened") or "").strip()
            parts_meta = [plan_st] + ([f"opened {opened}"] if opened else [])
            intake_open.append(f"- [{title}](plans/{slug}/CONTEXT.md) ({', '.join(parts_meta)})")
        for c in as_list(f.get("claims")) + [u for u in as_list(f.get("uses")) if str(u).startswith("commons/claims/")]:
            claim_p = (code_root / c).resolve() if (code_root / c).exists() else (root / c).resolve()
            cited_claims.setdefault(claim_p, set()).add(slug)
        for dep in as_list(f.get("depends-on")):
            if dep not in done:
                waiting.append(f"- {slug} waits on plan {dep}")
        steps_dir = folder / "03_steps" / "output"
        if not steps_dir.is_dir():
            continue
        for step in sorted(steps_dir.glob("*.md")):
            if step.name in ("check.md", "_index.md"):
                continue
            s = front(step)
            if status(s) in ("done", "skipped"):
                continue
            rel = step.relative_to(root).as_posix()
            desc = str(s.get("description") or step.stem).strip()
            line = f"[{desc}]({rel}) ({slug})"
            open_blockers = []
            for b in as_list(s.get("blocked-by")):
                target_b = (step.parent / b).resolve()
                if not target_b.exists() or status(front(target_b)) not in ("done", "skipped"):
                    open_blockers.append(b)
            if open_blockers:
                blocked.append(f"- {line}, blocked by {', '.join(open_blockers)}")
            d = parse_date(s.get("due"))
            rec = str(s.get("recurs") or "").strip().lower()
            until = parse_date(s.get("until"))
            paid_dates = {pd for pd in (parse_date(x) for x in as_list(s.get("paid"))) if pd}
            is_recurring = rec in ("weekly", "monthly", "yearly")
            plan_info[slug]["steps"].append((d, desc, rel, is_recurring))
            if d:
                rrule = ""
                if is_recurring:
                    rrule = f"FREQ={rec.upper()}" + (f";UNTIL={until.strftime('%Y%m%d')}" if until else "")
                ics_events.append((d, f"step:{rel}", f"{desc} ({slug})", f"Seraph step: {rel}", rrule, paid_dates if is_recurring else ()))
                occ_dates = expand_recurring_dates(d, rec, until, today, soon, paid_dates=paid_dates) if is_recurring else ([d] if d not in paid_dates else [])
                for occ in occ_dates:
                    if occ < today:
                        overdue.append((occ, f"- {occ} {line}"))
                        notify_items.append((f"{rel}|{occ.isoformat()}", occ, f"Overdue: {desc} ({slug})"))
                    elif occ <= soon:
                        due.append((occ, f"- {occ} {line}"))
                        if occ == today:
                            notify_items.append((f"{rel}|{occ.isoformat()}", occ, f"Due today: {desc} ({slug})"))
                        elif occ <= lead_soon:
                            notify_items.append((f"{rel}|{occ.isoformat()}|lead", occ, f"Due {occ}: {desc} ({slug})"))
            # Optional money fields
            amt = parse_decimal(s.get("amount"))
            curr = str(s.get("currency") or "").strip()
            flow = str(s.get("flow") or "").strip().lower()
            if amt is not None and re.fullmatch(r"[A-Z]{3}", curr) and flow in ("in", "out"):
                occs = expand_money_dates(d, rec, until, today, soon, paid_dates=paid_dates)
                for occ in occs:
                    bucket = money_totals.setdefault(curr, {"in": Decimal("0"), "out": Decimal("0")})
                    bucket[flow] += amt
                    sign = "+" if flow == "in" else "-"
                    d_label = occ.isoformat() if occ else "undated"
                    tag = " (overdue)" if (occ and occ < today) else ""
                    sort_key = (occ or dt.date.max, curr, rel)
                    money_items.append((sort_key, f"- {d_label} {sign}{amt:,.2f} {curr} {line}{tag}"))
            for c in as_list(s.get("claims")):
                claim_p = (code_root / c).resolve() if (code_root / c).exists() else (root / c).resolve()
                cited_claims.setdefault(claim_p, set()).add(slug)

    docs_dir = root / "docs"
    doc_info = {}
    if docs_dir.is_dir():
        for card in sorted(docs_dir.glob("*.md")):
            df = front(card)
            doc_rel = card.relative_to(root).as_posix()
            doc_info[doc_rel] = {
                "name": str(df.get("description") or card.stem).strip(),
                "expires": parse_date(df.get("expires")),
            }
            # A doc card can name its plans in used-by: instead of the plan naming it in uses:.
            for u in as_list(df.get("used-by")):
                u = norm_rel(u)
                slug_u = u.split("/")[1] if u.startswith("plans/") and u.count("/") >= 1 else u
                if slug_u in plan_info and doc_rel not in plan_info[slug_u]["docs"]:
                    plan_info[slug_u]["docs"].append(doc_rel)
            d = parse_date(df.get("expires"))
            if d and d <= doc_soon:
                rel = card.relative_to(root).as_posix()
                word = "expired" if d < today else "expires"
                expiring.append((d, f"- {d} [{card.stem}]({rel}) {word}"))
                ics_events.append((d, f"doc:{rel}", f"{card.stem} {word}", f"Seraph document: {rel}", ""))
                if d <= doc_urgent:
                    notify_items.append((f"{rel}|{d.isoformat()}", d, f"Doc {word}: {card.stem}"))

    clashes = find_clashes(plan_info, doc_info, today)
    for cdate, ckey, ctext in clashes:
        plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", ctext)
        notify_items.append((f"clash|{ckey}", cdate, f"Clash: {plain}"))

    for claim, slugs in sorted(cited_claims.items()):
        if not claim.exists():
            stale.append(f"- missing claim {claim.name}, cited by {', '.join(sorted(slugs))}")
            continue
        cf = front(claim)
        try:
            rel = claim.relative_to(code_root).as_posix()
        except ValueError:
            rel = claim.relative_to(root).as_posix()
        cst = status(cf)
        if cst in ("not checked", "disputed"):
            stale.append(f"- [{claim.stem}]({rel}) is `{cst}`; verify before relying on it (cited by {', '.join(sorted(slugs))})")
        d = parse_date(cf.get("expires"))
        if d and d < today:
            stale.append(f"- [{claim.stem}]({rel}) expired {d}; verify again (cited by {', '.join(sorted(slugs))})")

    money_rows = []
    for curr in sorted(money_totals):
        inc = money_totals[curr]["in"]
        out_amt = money_totals[curr]["out"]
        net = inc - out_amt
        sign = "+" if net > 0 else ""
        money_rows.append(f"- **{curr}**: net {sign}{net:,.2f} (in {inc:,.2f}, out {out_amt:,.2f})")
    money_rows += [row for _, row in sorted(money_items, key=lambda x: x[0])]

    out = [
        "# Now - what needs attention",
        "",
        f"Generated by `_tools/now.py` on {today}. Never edit by hand: rerun it.",
        "",
    ]
    for title, rows in (
        ("Clashes to sort out", [f"- {text}" for _, _, text in clashes]),
        ("Overdue", [r for _, r in sorted(overdue)]),
        (f"Due in the next {days} days", [r for _, r in sorted(due)]),
        ("Open plans (before active)", intake_open),
        (f"Money ahead (next {days} days)", money_rows),
        ("Documents expiring within 90 days", [r for _, r in sorted(expiring)]),
        ("Stale: verify again before relying on it", stale),
        ("Waiting on another plan", waiting),
        ("Blocked steps", blocked),
    ):
        out += [f"## {title}", ""] + (rows or ["- nothing"]) + [""]
    root.mkdir(parents=True, exist_ok=True)
    (root / "now.md").write_text("\n".join(out), encoding="utf-8")
    if plans_dir.is_dir():
        subprocess.run(
            [sys.executable, "-I", str(code_root / "_tools" / "index.py"), str(plans_dir)],
            cwd=root,
            stdout=subprocess.DEVNULL,
            check=False,
        )
    print(
        f"wrote now.md: {len(clashes)} clash(es), {len(overdue)} overdue, {len(due)} due soon, {len(intake_open)} at intake, "
        f"{len(money_items)} money item(s), {len(expiring)} expiring, {len(stale)} stale"
    )

    if args.ics:
        count = write_ics(args.ics, ics_events, today)
        print(f"wrote {args.ics}: {count} event(s)")

    if args.notify:
        token = args.notify_token or os.environ.get("SERAPH_NTFY_TOKEN", "")
        state_path = Path(args.notify_state) if args.notify_state else (root / ".seraph-notify-state.json")
        send_notifications(
            args.notify,
            notify_items,
            state_path,
            today,
            token=token,
            detail=args.notify_detail,
            dry_run=args.dry_run,
        )


if __name__ == "__main__":
    main()
