#!/usr/bin/env python3
"""Permanent stdlib regression test suite for Seraph guardrails, provenance, MCP, hooks, and now.py.

Run:
    python3 -I -m unittest discover -s tests -v
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "_tools"))
sys.path.insert(0, str(ROOT / "doors"))

import check  # noqa: E402
import fetch  # noqa: E402
import quotes  # noqa: E402
from mcp_server import SeraphEngine, SeraphSecurityError  # noqa: E402


_REAL_ENV = {}
_FAKE_HOME = None


def setUpModule():
    """Point HOME at a scratch folder so no test can read or write the real ~/.seraph."""
    global _FAKE_HOME
    _FAKE_HOME = tempfile.TemporaryDirectory()
    for key in ("HOME", "USERPROFILE", "SERAPH_DATA_DIR"):
        _REAL_ENV[key] = os.environ.get(key)
    os.environ["HOME"] = os.environ["USERPROFILE"] = _FAKE_HOME.name
    os.environ.pop("SERAPH_DATA_DIR", None)


def tearDownModule():
    for key, value in _REAL_ENV.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value
    _FAKE_HOME.cleanup()


def copy_public(dst):
    """A public-only copy of the code folder: no generated indexes, no private files."""
    skip = shutil.ignore_patterns("__pycache__", "_index.md", ".seraph-data")
    for name in ("_tools", "_shared", "_templates", "_meta", "doors", "setup"):
        shutil.copytree(ROOT / name, dst / name, ignore=skip)
    for name in ("AGENTS.md", "CONTEXT.md", ".gitignore"):
        shutil.copy2(ROOT / name, dst / name)


def fetched_raw(body, url="https://www.example.gov/page"):
    """A raw source shaped exactly like fetch.py's output, with a matching Text-SHA256."""
    import hashlib
    return (
        f"URL: {url}\nFinal URL: {url}\nFetched: 2026-12-10\nPublisher: Example\n"
        f"SHA256: {'a' * 64}\nText-SHA256: {hashlib.sha256(body.encode('utf-8')).hexdigest()}\n\n{body}"
    )


RULE_TEXT = "Die Miete muss seit 15 Monaten unverändert sein, bevor eine Erhöhung wirksam wird.\n"


def write_rule(data, quote="Die Miete muss seit 15 Monaten unverändert sein", status="verified", key="gov-rent"):
    """A saved page and one claim quoting it, in the data folder's rules/."""
    raw = data / "rules" / "sources" / "raw" / f"{key}.md"
    raw.parent.mkdir(parents=True, exist_ok=True)
    raw.write_text(fetched_raw(RULE_TEXT), encoding="utf-8")
    claim = data / "rules" / "de" / f"{key}-claim.md"
    claim.parent.mkdir(parents=True, exist_ok=True)
    claim.write_text(
        f'---\ntype: claim\ndescription: "Rent must be unchanged for 15 months"\nwhere: ["DE"]\nstatus: {status}\n'
        f'checked: "2026-12-09"\nexpires: "2027-06-09"\nsources: ["{key}"]\n---\n\n# Rent\n\n## In their words\n- "{quote}" ({key})\n',
        encoding="utf-8",
    )
    return raw, claim


class TestSecretScanner(unittest.TestCase):
    def test_unspaced_and_variant_ibans_and_cards_caught(self):
        cases = [
            ("IBAN DE89370400440532013000", "IBAN"),
            ("BE68539007547034", "IBAN"),
            ("iban de89 3704 0044 0532 0130 00", "IBAN"),
            ("DE89.3704.0044.0532.0130.00", "IBAN"),
            ("DE89\u200b370400440532013000", "IBAN"),
            ("DE89\u2060370400440532013000", "IBAN"),
            ("https://bank.de/?iban=DE89370400440532013000", "IBAN"),
            ("card 4111111111111111", "payment card number"),
            ("4111.1111.1111.1111", "payment card number"),
            ("4111/1111/1111/1111", "payment card number"),
            ("-----BEGIN PGP PRIVATE KEY BLOCK-----", "private key or API token"),
            ("sk_live_" + "1234567890abcdef12345678", "private key or API token"),
            ("github_pat_" + "1234567890abcdef12345678", "private key or API token"),
            ("xoxb-" + "1234567890-abcdef", "private key or API token"),
            ("AIza" + "SyDaGmWKa4JsXZ-HjGw7ISLn_3namBGqeQE", "private key or API token"),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertIn(expected, check.scan_raw_secrets(text))

    def test_only_ibans_cards_and_keys_are_scanned(self):
        # The pointers-not-numbers rule covers every ID; the scanner only catches the few obvious ones.
        for text in ("SSN 123 45 6789", "Steuer-ID 65 929 970 489", "Reisepassnummer C01X00T47"):
            with self.subTest(text=text):
                self.assertEqual(check.scan_raw_secrets(text), [])

    def test_private_cards_warn_public_files_block(self):
        iban = "IBAN DE89 3704 0044 0532 0130 00"
        for rel, rule in (("life/people/me.md", "W-PRIV-03"), ("docs/bank.md", "W-PRIV-03"),
                          ("rules/de/x.md", "W-PRIV-03"), ("README.md", "R-PRIV-03"), ("_shared/voice.md", "R-PRIV-03")):
            with self.subTest(rel=rel):
                violations = []
                check.check_raw_secrets_text(rel, iban, violations)
                self.assertEqual([v[0] for v in violations], [rule])
                self.assertEqual(bool(check.blocking(violations)), rule.startswith("R-"))

    def test_false_positives_suppressed(self):
        clean_samples = [
            "Amazon.de order 805979998169",
            "Rechnung Nr. 4610085427120",
            "Aktenzeichen 123-45-6789",
            "https://shop.example.com/orders/4714100819833283",
            "https://shop.example.com/orders/4111111111111111",
            "Passport expires 2031-05-10, vault-ref: Bitwarden > Passports",
        ]
        for text in clean_samples:
            with self.subTest(text=text):
                self.assertEqual(check.scan_raw_secrets(text), [])

    def test_authority_iban_in_fetched_raw_source_allowed(self):
        violations = []
        check.check_raw_secrets_text(
            "rules/sources/raw/bundeskasse-fee.md",
            fetched_raw("Überweisen Sie die Gebühr an die Bundeskasse, IBAN DE89 3704 0044 0532 0130 00.\n"),
            violations,
        )
        self.assertEqual(violations, [])

    def test_iban_in_pasted_or_unhashed_raw_source_warns(self):
        # A pasted page may be the user's own letter: it lives in the private folder, so warn like any card.
        letter = "Dear tenant, please pay to my account IBAN DE89 3704 0044 0532 0130 00.\n"
        for text in (
            "Provenance: pasted-by-user\nURL: https://example.org/letter\n\n" + letter,
            letter,
            fetched_raw(letter).replace("Dear tenant", "Dear Tenant"),  # body edited after fetch
        ):
            with self.subTest(text=text[:40]):
                violations = []
                check.check_raw_secrets_text("rules/sources/raw/letter.md", text, violations)
                self.assertEqual([r for r, _, _ in violations], ["W-PRIV-03"])

class TestQuotesAndProvenance(unittest.TestCase):
    def test_word_boundaries_and_multilingual_negations(self):
        self.assertIsNotNone(quotes.match_in_order(["5 monaten unverändert ist"], "seit 15 monaten unverändert ist")[0])
        self.assertIsNotNone(quotes.match_in_order(["wirksam"], "ist unwirksam")[0])
        for neg in ("nicht", "kein", "unwirksam", "nie", "bez", "pas", "sans"):
            self.assertIsNotNone(quotes.NEGATION.search(neg))
        err, _, _ = quotes.check_quote("3", "k", None, {"k": ("plain", "1 2 3 4")})
        self.assertIsNotNone(err)

    def test_header_stripping_blocks_metadata_quotes(self):
        raw = "URL: https://example.gov/law\nFinal URL: https://example.gov/law\nFetched: 2026-12-09\nPublisher: BMJ\nSHA256: " + ("a" * 64) + "\n\nActual statutory body text here.\n"
        body, hdrs = quotes.strip_raw_headers(raw)
        self.assertNotIn("Publisher", body)
        self.assertIn("Actual statutory body text here.", body)
        self.assertEqual(hdrs.get("publisher"), "BMJ")

    def test_ssrf_guard_blocks_internal_urls(self):
        for bad in (
            "file:///etc/passwd",
            "http://127.0.0.1:8766/",
            "http://localhost/admin",
            "http://169.254.169.254/latest/meta-data/",
            "http://10.0.0.1/",
            "http://192.168.1.1/",
            "http://[::1]/",
        ):
            with self.subTest(url=bad):
                self.assertIsNotNone(fetch.validate_public_url(bad))


class TestSandboxEndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.S = self.base / "S"
        self.D = self.base / "D"
        self.R = self.base / "R"
        self.outside = self.base / "outside"
        for p in (
            self.D / "life" / "people",
            self.D / "plans" / "p1" / "01_intake" / "output",
            self.D / "plans" / "p1" / "03_steps" / "output",
            self.R,
            self.outside,
        ):
            p.mkdir(parents=True, exist_ok=True)
        copy_public(self.S)

    def tearDown(self):
        for p in Path(tempfile.gettempdir()).glob("seraph-check-retries-*.json"):
            p.unlink(missing_ok=True)
        self.tmp.cleanup()

    def _run_hook(self, payload, agent="claude", cwd=None, extra_env=None):
        env = dict(**(extra_env or {}))
        return subprocess.run(
            [sys.executable, "-I", str(self.S / "_tools" / "check.py"), "--root", str(self.S), "--data-dir", str(self.D), "--hook", "--agent", agent],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            cwd=str(cwd or self.S),
            env={**subprocess.os.environ, **env} if extra_env else None,
            check=False,
        )

    def quotes(self):
        return subprocess.run([sys.executable, "-I", str(self.S / "_tools" / "quotes.py"), str(self.D / "rules")],
                              capture_output=True, text=True)

    def test_c2_fake_quote_fails(self):
        write_rule(self.D)
        self.assertEqual(self.quotes().returncode, 0, self.quotes().stdout)
        write_rule(self.D, quote="Der Mieter muss jeder Mieterhöhung innerhalb von sieben Tagen zustimmen")
        self.assertNotEqual(self.quotes().returncode, 0)

    def test_c3_and_n1_text_sha256_tamper_and_pasted_provenance(self):
        raw, _ = write_rule(self.D)
        raw.write_text(raw.read_text(encoding="utf-8").replace("unverändert", "geändert"), encoding="utf-8")
        res = self.quotes()
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Text-SHA256", res.stdout)

        raw, claim = write_rule(self.D, key="zz-pasted")
        raw.write_text("URL: https://example.gov/x\nFetched: 2026-12-11\nPublisher: Gov\nProvenance: pasted-by-user\n\n" + RULE_TEXT,
                       encoding="utf-8")
        rc = subprocess.run([sys.executable, "-I", str(self.S / "_tools" / "check.py"), "--root", str(self.S),
                             "--data-dir", str(self.D), "--file", str(claim)], capture_output=True, text=True)
        self.assertNotEqual(rc.returncode, 0)
        self.assertIn("pasted-by-user", rc.stdout)

    def test_mcp_containment_and_n2_status_bypass_blocked(self):
        eng = SeraphEngine(self.S, self.D)
        with self.assertRaises(SeraphSecurityError):
            eng.write_card("rules/sources/raw/fake.md", "fake")
        with self.assertRaises(SeraphSecurityError):
            eng.search_rules("", "../../../outside")
        with self.assertRaises(SeraphSecurityError):
            eng.read_card("_shared/voice.md")
        (self.D / "now.md").write_text("# now\n", encoding="utf-8")
        (self.D / "life" / "now-alias.md").symlink_to("../now.md")
        with self.assertRaises(SeraphSecurityError):
            eng.write_card("life/now-alias.md", "# hand-edited")
        (self.outside / "secret.md").write_text("outside\n", encoding="utf-8")
        (self.D / "rules").mkdir(exist_ok=True)
        (self.D / "rules" / "escape").symlink_to(self.outside)
        with self.assertRaises(SeraphSecurityError):
            eng.read_card("rules/escape/secret.md")
        with self.assertRaises(SeraphSecurityError):
            eng.write_card("plans/p2/CONTEXT.md", "---\ntype: plan\ntitle: P2\nstatus: done\n---\n# P2\n")
        (self.D / "plans" / "p1" / "CONTEXT.md").write_text("---\ntype: plan\ntitle: P1\nstatus: active\nopened: 2026-11-15\n---\n# P1\n", encoding="utf-8")
        with self.assertRaises(SeraphSecurityError):
            eng.write_card("plans/p1/CONTEXT.md", "---\ntype: plan\ntitle: P1\nopened: 2026-11-15\n---\n# P1\n")

    def test_mcp_search_finds_the_users_rules(self):
        write_rule(self.D)
        hits = SeraphEngine(self.S, self.D).search_rules("15 months", "de")
        self.assertEqual([h["path"] for h in hits], ["rules/de/gov-rent-claim.md"])

    def test_hooks_isolation_move_to_no_cwd_and_subdir(self):
        # Ancestor cwd stays silent
        r_parent = self._run_hook(
            {"hook_event_name": "Stop", "cwd": str(self.base), "last_assistant_message": "I will notify you when CI passes."},
            agent="claude",
        )
        self.assertEqual(r_parent.returncode, 0)

        # Unrelated coding repo stays silent
        r_other = self._run_hook(
            {"hookEventName": "PreToolUse", "cwd": str(self.R), "workspacePaths": [str(self.R)],
             "toolCall": {"args": {"Path": str(self.R / "test.py"), "Content": "IBAN DE89370400440532013000"}}},
            agent="antigravity",
        )
        self.assertEqual(json.loads(r_other.stdout).get("decision"), "allow")

        # No-cwd payload inside D falls back to os.getcwd(): a hand edit of generated now.md is refused,
        # while a raw IBAN in a private card is let through before the write (it only warns afterwards)
        r_nocwd = self._run_hook(
            {"hookEventName": "PreToolUse", "toolCall": {"args": {"path": "now.md", "content": "edited by hand"}}},
            agent="antigravity",
            cwd=self.D,
        )
        self.assertEqual(json.loads(r_nocwd.stdout).get("decision"), "deny")
        r_card = self._run_hook(
            {"hookEventName": "PreToolUse", "toolCall": {"args": {"path": "life/people/me.md", "content": "IBAN DE89370400440532013000"}}},
            agent="antigravity",
            cwd=self.D,
        )
        self.assertEqual(json.loads(r_card.stdout).get("decision"), "allow")
        r_public = self._run_hook(
            {"hook_event_name": "PreToolUse", "cwd": str(self.S),
             "tool_input": {"file_path": str(self.S / "_shared" / "x.md"), "content": "IBAN DE89370400440532013000"}},
            agent="claude",
        )
        self.assertEqual(r_public.returncode, 2, "a public file refuses it before the write")
        self.assertIn("R-PRIV-03", r_public.stderr)

        # Subdir PostToolUse resolves against hook_cwd and tells the agent about the IBAN it just saved
        intake = self.D / "plans" / "p1" / "01_intake" / "output" / "intake.md"
        intake.write_text("IBAN DE89370400440532013000\n", encoding="utf-8")
        r_sub = self._run_hook(
            {"hook_event_name": "PostToolUse", "cwd": str(self.D / "plans" / "p1"), "tool_input": {"file_path": "01_intake/output/intake.md"}},
            agent="claude",
        )
        self.assertEqual(r_sub.returncode, 2)
        self.assertIn("W-PRIV-03", r_sub.stderr)

        # ...and never holds up the end of the turn for it
        r_stop = self._run_hook({"hook_event_name": "Stop", "cwd": str(self.D), "session_id": "warn-only"}, agent="claude")
        self.assertEqual(r_stop.returncode, 0, r_stop.stderr)
        intake.unlink()

    def test_recurring_money_paid_validation_and_ics_exdate(self):
        (self.D / "plans" / "p1" / "CONTEXT.md").write_text("---\ntype: plan\ntitle: P1\nstatus: active\nopened: 2026-10-01\n---\n# P1\n", encoding="utf-8")
        step = self.D / "plans" / "p1" / "03_steps" / "output" / "rent.md"
        step.write_text("---\ntype: step\ndescription: Rent\nstatus: todo\ndue: 2026-11-01\nrecurs: monthly\npaid: [5 Dec]\namount: 1200\ncurrency: EUR\nflow: out\n---\n", encoding="utf-8")
        viols, _ = check.run_file_mode(self.S, str(step), data_root=self.D)
        self.assertTrue(any(r == "R-DATE-01" for r, _, _ in viols))

        step.write_text("---\ntype: step\ndescription: Rent\nstatus: todo\ndue: 2026-11-01\nrecurs: monthly\npaid: [2026-12-01]\namount: 1200\ncurrency: EUR\nflow: out\n---\n", encoding="utf-8")
        ics_p = self.base / "out.ics"
        rn = subprocess.run(
            [sys.executable, "-I", str(self.S / "_tools" / "now.py"), str(self.S), "--data-dir", str(self.D), "--today", "2026-12-11", "--ics", str(ics_p)],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(rn.returncode, 0, rn.stdout + rn.stderr)
        now_md = (self.D / "now.md").read_text(encoding="utf-8")
        self.assertIn("2026-11-01", now_md)  # unpaid >31d still overdue
        self.assertNotIn("2026-12-01", now_md)  # paid date skipped
        self.assertIn("2027-01-01", now_md)  # upcoming occurrence present
        ics_text = ics_p.read_text(encoding="utf-8")
        self.assertIn("RRULE:FREQ=MONTHLY", ics_text)
        self.assertIn("EXDATE;VALUE=DATE:20261201", ics_text)


class TestClashes(unittest.TestCase):
    """now.py spots dates that collide across cards, with no model call."""

    def setUp(self):
        import now
        self.now = now
        self.tmp = tempfile.TemporaryDirectory()
        self.D = Path(self.tmp.name)
        (self.D / "docs").mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def plan(self, slug, title, status="active", starts="none", ends="none", months=0, uses=(), depends=(), steps=(),
             valid_from="ends"):
        folder = self.D / "plans" / slug
        (folder / "03_steps" / "output").mkdir(parents=True)
        (folder / "CONTEXT.md").write_text(
            f'---\ntype: plan\ntitle: "{title}"\nstatus: {status}\nopened: 2026-12-01\nstarts: {starts}\nends: {ends}\n'
            f"docs-valid-months: {months}\ndocs-valid-from: {valid_from}\nuses: {json.dumps(list(uses))}\ndepends-on: {json.dumps(list(depends))}\n---\n# {title}\n",
            encoding="utf-8",
        )
        for name, desc, due, extra in steps:
            (folder / "03_steps" / "output" / f"{name}.md").write_text(
                f'---\ntype: step\ndescription: "{desc}"\nstatus: todo\ndue: {due}\n{extra}---\n# {desc}\n', encoding="utf-8"
            )

    def doc(self, slug, desc, expires):
        (self.D / "docs" / f"{slug}.md").write_text(
            f'---\ntype: doc\ndescription: "{desc}"\nkind: passport\nexpires: {expires}\n---\n# {desc}\n', encoding="utf-8"
        )

    def run_now(self, today="2026-12-11"):
        r = subprocess.run(
            [sys.executable, "-I", str(ROOT / "_tools" / "now.py"), str(ROOT), "--data-dir", str(self.D), "--today", today],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        text = (self.D / "now.md").read_text(encoding="utf-8")
        return text.split("## Clashes to sort out", 1)[1].split("\n## ", 1)[0]

    def test_passport_too_short_for_entry_rule(self):
        self.doc("passport", "Your passport", "2027-07-10")
        self.plan("2027-03-trip", "Spring trip", starts="2027-03-01", ends="2027-03-15", months=6, uses=["docs/passport.md"])
        clashes = self.run_now()
        self.assertIn("Your passport", clashes)
        self.assertIn("needs it valid until 2027-09-15 (6 months after it ends on 2027-03-15)", clashes)

    def test_rule_counted_from_arrival(self):
        # An entry rule that counts six months from arrival, not from leaving.
        self.doc("passport", "Your passport", "2027-08-20")
        self.plan("2027-03-trip", "Spring trip", starts="2027-03-01", ends="2027-03-15", months=6,
                  valid_from="starts", uses=["docs/passport.md"])
        self.assertIn("needs it valid until 2027-09-01 (6 months after it starts on 2027-03-01)", self.run_now())
        self.doc("passport", "Your passport", "2027-09-05")
        self.assertEqual(self.run_now().strip(), "- nothing")

    def test_document_must_last_the_whole_plan_even_with_no_rule(self):
        self.doc("passport", "Your passport", "2027-03-10")
        self.plan("2027-03-trip", "Spring trip", starts="2027-03-01", ends="2027-03-15", valid_from="starts",
                  uses=["docs/passport.md"])
        self.assertIn("expires 2027-03-10, during", self.run_now())

    def test_passport_runs_out_during_trip_and_before_trip(self):
        self.doc("p1", "Partner's passport", "2027-03-05")
        self.doc("p2", "Child's passport", "2027-02-01")
        self.plan("2027-03-trip", "Spring trip", starts="2027-03-01", ends="2027-03-15", uses=["docs/p1.md", "./docs/p2.md"])
        clashes = self.run_now()
        self.assertIn("Partner's passport](docs/p1.md) expires 2027-03-05, during", clashes)
        self.assertIn("Child's passport](docs/p2.md) expires 2027-02-01, before", clashes)

    def test_deadline_during_another_plan_and_overlap_and_dependency(self):
        self.plan("2027-03-trip", "Spring trip", starts="2027-03-01", ends="2027-03-15", depends=["2027-01-passport"])
        self.plan("2027-01-lease", "End the lease", starts="2027-03-10", ends="2027-03-31",
                  steps=[("01-handback", "Hand back the keys", "2027-03-12", ""),
                         ("02-rent", "Rent", "2027-01-01", 'recurs: monthly\namount: "900"\ncurrency: EUR\nflow: out\n')])
        self.plan("2027-01-passport", "Renew passport", steps=[("01-collect", "Collect new passport", "2027-03-20", "")])
        clashes = self.run_now()
        self.assertIn("[Hand back the keys](plans/2027-01-lease/03_steps/output/01-handback.md) (End the lease) is due 2027-03-12, during [Spring trip]", clashes)
        self.assertIn("overlaps", clashes)
        self.assertIn("starts 2027-03-01, but it waits on [Renew passport]", clashes)
        self.assertNotIn("[Rent]", clashes)  # recurring rent during a trip is normal, not a clash

    def test_no_false_clashes(self):
        self.doc("passport", "Your passport", "2030-01-01")
        self.plan("2026-06-trip", "Past trip", starts="2026-06-01", ends="2026-06-10", uses=["docs/passport.md"])
        self.plan("2027-03-trip", "Spring trip", starts="2027-03-01", ends="2027-03-15", months=6, uses=["docs/passport.md"])
        self.plan("2027-01-plain", "No dates", steps=[("01-x", "Something", "2027-04-05", "")])
        self.assertEqual(self.run_now().strip(), "- nothing")

    def test_plan_date_fields_checked(self):
        rel = "plans/p/CONTEXT.md"
        p = self.D / rel
        p.parent.mkdir(parents=True)
        p.write_text("---\ntype: plan\ntitle: T\nstatus: intake\nopened: 2026-12-01\nstarts: 2027-03-15\nends: 2027-03-01\n"
                     "docs-valid-months: six\ndocs-valid-from: arrival\n---\n# T\n", encoding="utf-8")
        viols = []
        check.check_card(p, rel, ROOT, self.D, viols)
        self.assertTrue(any(r == "R-DATE-01" and "before" in m for r, _, m in viols))
        self.assertTrue(any("docs-valid-months" in m for _, _, m in viols))
        self.assertTrue(any("docs-valid-from" in m for _, _, m in viols))
        p.write_text("---\ntype: plan\ntitle: T\nstatus: intake\nopened: 2026-12-01\nstarts: none\nends: none\n"
                     "docs-valid-months: 0\n---\n# T\n", encoding="utf-8")
        viols = []
        check.check_card(p, rel, ROOT, self.D, viols)
        self.assertEqual([v for v in viols if v[0] in ("R-DATE-01", "R-SCHEMA-01")], [])



class TestDataFolder(unittest.TestCase):
    """Private files default to ~/.seraph, so plugin updates and fresh clones never touch them."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.code = self.base / "code"
        self.project = self.base / "some-project"
        self.project.mkdir()
        shutil.copytree(ROOT / "_tools", self.code / "_tools", ignore=shutil.ignore_patterns("__pycache__"))
        # Each test gets its own fake home inside its own temp folder, so nothing here can reach a real
        # ~/.seraph, even if this class is moved away from setUpModule. Nothing is ever deleted by hand.
        home = self.base / "home"
        home.mkdir()
        self.saved_env = {k: os.environ.get(k) for k in ("HOME", "USERPROFILE", "SERAPH_DATA_DIR")}
        os.environ["HOME"] = os.environ["USERPROFILE"] = str(home)
        os.environ.pop("SERAPH_DATA_DIR", None)
        self.home_data = home / ".seraph"

    def tearDown(self):
        for key, value in self.saved_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self.tmp.cleanup()

    def tool(self, name, *args, env=None, cwd=None, stdin=None):
        return subprocess.run(
            [sys.executable, "-I", str(self.code / "_tools" / name), *args],
            input=stdin, capture_output=True, text=True, check=False,
            cwd=str(cwd or self.code), env={**os.environ, **(env or {})},
        )

    def test_default_is_hidden_home_folder(self):
        import _paths
        self.assertEqual(_paths.resolve_roots(self.code)[1], self.home_data.resolve())
        os.environ["SERAPH_DATA_DIR"] = str(self.base / "elsewhere")
        try:
            self.assertEqual(_paths.resolve_roots(self.code)[1], (self.base / "elsewhere").resolve())
        finally:
            os.environ.pop("SERAPH_DATA_DIR")
        (self.code / "USER.md").write_text("---\ntype: user\n---\n", encoding="utf-8")
        self.assertEqual(_paths.resolve_roots(self.code)[1], self.code.resolve(), "a workspace set up in place keeps its files")

    def test_now_prints_and_creates_the_folder(self):
        r = self.tool("now.py", "--where")
        self.assertEqual(r.stdout.strip(), str(self.home_data.resolve()))
        self.assertFalse(self.home_data.exists())
        r = self.tool("now.py", "--today", "2026-12-11")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((self.home_data / "now.md").is_file())
        self.assertFalse((self.code / "now.md").exists())

    def test_plugin_hook_guards_home_folder_and_ignores_other_projects(self):
        env = {"CLAUDE_PLUGIN_ROOT": str(self.code)}
        secret = "IBAN DE89370400440532013000"
        card = self.home_data / "life" / "people" / "me.md"
        card.parent.mkdir(parents=True)
        card.write_text(secret + "\n", encoding="utf-8")
        r = self.tool("check.py", "--hook", "--agent", "claude", env=env, cwd=self.project, stdin=json.dumps(
            {"hook_event_name": "PostToolUse", "cwd": str(self.project), "tool_input": {"file_path": str(card)}}))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("W-PRIV-03", r.stderr)
        r = self.tool("check.py", "--hook", "--agent", "claude", env=env, cwd=self.project, stdin=json.dumps(
            {"hook_event_name": "PreToolUse", "cwd": str(self.project),
             "tool_input": {"file_path": str(self.project / "notes.md"), "content": secret}}))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_rules_are_saved_and_checked_in_the_data_folder(self):
        write_rule(self.home_data)
        r = self.tool("quotes.py")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("1 quotes checked", r.stdout)
        r = self.tool("index.py", "rules/de")
        self.assertTrue((self.home_data / "rules" / "de" / "_index.md").is_file(), r.stdout + r.stderr)
        self.assertFalse((self.code / "rules").exists())

    def test_expired_rule_a_plan_uses_is_flagged(self):
        write_rule(self.home_data)
        plan = self.home_data / "plans" / "2027-01-rent"
        plan.mkdir(parents=True)
        (plan / "CONTEXT.md").write_text('---\ntype: plan\ntitle: "Rent"\nstatus: active\nopened: 2026-12-01\n'
                                         'uses: ["rules/de/gov-rent-claim.md"]\n---\n# Rent\n', encoding="utf-8")
        r = self.tool("now.py", "--today", "2027-07-01")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("gov-rent-claim](rules/de/gov-rent-claim.md) expired 2027-06-09", (self.home_data / "now.md").read_text(encoding="utf-8"))


class TestNothingPrewritten(unittest.TestCase):
    """The repo is the factory only: no rules, playbooks or answers ship in it."""

    def test_no_claim_or_playbook_outside_the_templates(self):
        for path in ROOT.rglob("*.md"):
            rel = path.relative_to(ROOT).as_posix()
            if rel.startswith(("_templates/", ".git/")) or check.is_private_path(rel):
                continue
            head = path.read_text(encoding="utf-8-sig", errors="replace")[:200]
            with self.subTest(rel=rel):
                self.assertNotRegex(head, r"(?m)^type:\s*(claim|playbook)\b")
        self.assertFalse((ROOT / "commons").exists())


if __name__ == "__main__":
    unittest.main()


class TestPipeline(unittest.TestCase):
    """Three stages: 01_intake, 02_rules (research and verify), 03_steps (plan and guide)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.D = Path(self.tmp.name)
        self.plan = self.D / "plans" / "2027-01-move"
        for stage in ("01_intake", "02_rules", "03_steps"):
            (self.plan / stage / "output").mkdir(parents=True)
        self.set_status("researching")

    def tearDown(self):
        self.tmp.cleanup()

    def set_status(self, st):
        (self.plan / "CONTEXT.md").write_text(f'---\ntype: plan\ntitle: "Move"\nstatus: {st}\nopened: 2027-01-02\n---\n# Move\n', encoding="utf-8")

    def status_violations(self):
        viols = []
        check.check_plan_statuses(self.D, viols)
        return [v for v in viols if v[0] == "R-STATUS-01"]

    def test_template_has_exactly_three_stages(self):
        stages = sorted(p.name for p in (ROOT / "_templates" / "plan").iterdir() if p.is_dir())
        self.assertEqual(stages, ["01_intake", "02_rules", "03_steps"])
        self.assertNotIn("size:", (ROOT / "_templates" / "plan" / "CONTEXT.md").read_text(encoding="utf-8"))

    def test_status_must_follow_the_rules_check_and_the_steps(self):
        self.assertEqual(self.status_violations(), [])
        (self.plan / "02_rules" / "output" / "check.md").write_text("pass\n", encoding="utf-8")
        self.assertEqual(len(self.status_violations()), 1, "rules passed but still researching")
        self.set_status("planning")
        (self.plan / "03_steps" / "output" / "01-book-van.md").write_text("---\ntype: step\nstatus: todo\n---\n# x\n", encoding="utf-8")
        self.assertEqual(self.status_violations(), [], "step cards are drafted while planning")
        self.set_status("researching")
        self.assertTrue(self.status_violations(), "step cards before the rules passed")

    def test_check_and_mcp_share_one_gate(self):
        eng = SeraphEngine(ROOT, self.D)
        for st in ("planning", "active", "done"):
            self.set_status(st)
            self.assertTrue(self.status_violations(), f"`{st}` on disk with no rules check")
            self.set_status("researching")
            with self.assertRaises(SeraphSecurityError):
                eng.advance_stage("2027-01-move", st)
        (self.plan / "02_rules" / "output" / "check.md").write_text("pass\n", encoding="utf-8")
        (self.plan / "03_steps" / "output" / "01-book-van.md").write_text("---\ntype: step\nstatus: todo\n---\n# x\n", encoding="utf-8")
        self.set_status("done")
        self.assertIn("open step", self.status_violations()[0][2], "check.py sees the open step the MCP gate refuses")

    def test_mcp_gate_needs_rules_check_and_closed_steps(self):
        eng = SeraphEngine(ROOT, self.D)
        with self.assertRaises(SeraphSecurityError):
            eng.advance_stage("2027-01-move", "planning")
        (self.plan / "02_rules" / "output" / "check.md").write_text("pass\n", encoding="utf-8")
        self.assertEqual(eng.advance_stage("2027-01-move", "planning")["status"], "planning")
        with self.assertRaises(SeraphSecurityError):
            eng.advance_stage("2027-01-move", "verifying")
        step = self.plan / "03_steps" / "output" / "01-book-van.md"
        step.write_text("---\ntype: step\nstatus: todo\n---\n# x\n", encoding="utf-8")
        eng.advance_stage("2027-01-move", "active")
        with self.assertRaises(SeraphSecurityError):
            eng.advance_stage("2027-01-move", "done")
        step.write_text("---\ntype: step\nstatus: done\n---\n# x\n", encoding="utf-8")
        self.assertEqual(eng.advance_stage("2027-01-move", "done")["status"], "done")
