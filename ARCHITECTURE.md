# Seraph Architecture

Seraph keeps its core tools 100% Python standard library (`_tools/`), backed by plain markdown files and verified in CI.

## Core layers

| Layer | Files | What it does |
|---|---|---|
| **File-backed state machine** | `AGENTS.md`, `CONTEXT.md`, `_shared/`, `_templates/` | Built on [ICM](https://github.com/RinDig/icm-architect). Each stage loads only the cards it touches; urgent deadlines with an existing verified claim take the 1-turn fast path (`_shared/size-and-risk.md`). |
| **Open Bureaucracy Commons** | `commons/claims/`, `commons/playbooks/`, `commons/sources/raw/` | 50+ quote-verified official rules (102 quotes across DE, IE, PL, ID, EU) and life-moment playbooks, backed by fetched text snapshots with `SHA256` and `Text-SHA256` headers. |
| **Verbatim quote & tamper engine** | `_tools/quotes.py`, `_tools/fetch.py`, `_tools/verify_commons_ci.py` | Whole-word, Unicode-aware quote matching across EN/DE/PL/FR negations; recomputes `Text-SHA256` on every run to catch post-fetch edits; SSRF-safe HTTP(S) fetching honoring `robots.txt` and optional `pypdf` extraction; weekly GitHub Actions live re-fetch (`verify-commons.yml`). |
| **Cross-agent seatbelt hooks** | `_tools/check.py`, `hooks.json`, `hooks/hooks.json`, `.claude/settings.json` | Scoped strictly to the Seraph code folder and the private data folder (`~/.seraph` or `SERAPH_DATA_DIR`), and silent in unrelated coding repos. Checks card schema, duplicate frontmatter keys, `paid:` ISO dates, keep-out phrases, and checksummed raw-secret patterns (`R-PRIV-03`: ISO 13616 IBAN, Luhn cards, German Steuer-ID, Polish PESEL, Aadhaar Verhoeff, Irish PPSN, SSN, passports, private keys). |
| **Zero-token tracking & reminders** | `_tools/now.py`, `_tools/schedule_install.py` | Overdue and lookahead deadlines, open pre-active plans, recurring schedules with per-occurrence `paid:` tracking, exact `Decimal` multi-currency cash flow, RFC 5545 `.ics` export (`RRULE` + `EXDATE` + stable UIDs), lead-time `ntfy` pushes, and OS timer setup (`systemd`, `cron`, `launchd`). |
| **Local stdio MCP server** | `doors/mcp_server.py`, `.mcp.json`, `mcp_config.json` | Optional Door 2 server (official MCP Python SDK, zero-install launch via `uv run --no-project --with mcp`) with realpath/symlink containment, `R-PRIV-03` write checks, `search_commons` country validation, and stage-gate helpers (`SeraphEngine` is pure stdlib). |
| **Static commons site** | `_tools/build_site.py`, `.github/workflows/pages.yml` | Renders `commons/` into a searchable static HTML site with one shareable page per rule, source links, checked dates, and GitHub edit links. |
| **Encrypted backup & export** | `_tools/backup.py`, `_tools/export_public.py` | Filename-hiding tarball encrypted to two independent `age` recipients (daily + offline recovery) with restore verification; allowlist exporter for clean public releases. |
| **Regression tests & evals** | `tests/test_seraph.py`, `tests/evals/`, `_tools/passk.py` | Permanent stdlib `unittest` suite run in CI (`.github/workflows/ci.yml`), plus Harbor-compatible simulated-user evals and `pass^k` scoring. |

## Security boundary

Local hooks and MCP checks are **seatbelts for a cooperative agent**, not a sandbox against a hostile agent with unrestricted shell access. See [SECURITY.md](SECURITY.md) for the full threat model.
