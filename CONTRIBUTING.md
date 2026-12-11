# Contributing to Seraph `commons/`

The public `commons/` folder is the heart of Seraph: verified official rules (`commons/claims/<cc>/`) and real-life moment playbooks (`commons/playbooks/<cc>/`) shared by everyone.

## Before you open a PR

1. **Fetch official rank 1–2 sources with `_tools/fetch.py`** (government statutes, official agencies, embassies, consumer authorities — never blogs, forums, or AI summaries):
   ```bash
   python3 -I _tools/fetch.py <official-url> <kebab-key> "<Publisher>"
   ```
   This saves the text with `URL`, `Final URL`, `Fetched`, `Publisher`, `SHA256`, and `Text-SHA256` headers. Never fabricate hashes. If a page requires JavaScript or manual paste, mark `Provenance: pasted-by-user` and keep the claim `status: not checked` until fetched or reviewed.
2. **Respect publisher copyright.** See [commons/SOURCES-NOTICE.md](commons/SOURCES-NOTICE.md). Official statutory texts and open-licensed government pages (e.g., German statutes under § 5 UrhG, UK OGL v3.0, EU CC BY 4.0) may be stored verbatim. If a publisher's terms restrict full-page republication, do not commit the full page — keep only brief attributed quotes and let CI verify the live source.
3. **Never include personal data.** No real names, addresses, IBANs, case numbers, or private emails in `commons/`.
4. **Run all local checks until every check passes with zero errors:**
   ```bash
   python3 -I -m unittest discover -s tests -v
   python3 -I _tools/quotes.py commons
   python3 -I _tools/links.py .
   python3 -I _tools/check.py --all --release
   ```

## Review policy for outside rules

Exact quote matching proves a sentence exists on the official page — it does **not** prove the rule summary interprets the law accurately. Every PR adding or changing a rule in `commons/claims/` requires review by a maintainer or named country reviewer who verifies:

- The quote actually supports the claim's summary, numbers, conditions, and exceptions.
- The `checked:` and `expires:` dates are reasonable for how often that law or fee changes.
- The publisher URL is genuinely official and respects [commons/SOURCES-NOTICE.md](commons/SOURCES-NOTICE.md).

## Country maintainers wanted

Depth beats breadth. If you know the tenancy, employment, tax, or residency rules for your country and want to serve as a country reviewer for `commons/claims/<cc>/`, open an issue or PR introducing yourself!
