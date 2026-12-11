# Contributing to Seraph

Seraph ships no rules, guides or answers: each user's agent researches and proves the rules their own plans need, and keeps them in their private data folder. What lives here is the factory: the stage contracts (`_templates/plan/`), the shared rules (`_shared/`), the templates, and the scripts in `_tools/` that check the work.

## Good changes

- A stage contract that makes the agent ask, research or check better, with the reason in the pull request.
- A script fix, with a test in `tests/test_seraph.py` that fails without it.
- Fewer words. If a line in a contract never changes what the agent does, cut it.

## Never

- Real personal data in an issue, pull request or test. Use made-up names and numbers.
- Pre-written rules, playbooks or example answers. They go stale and they belong to someone else's life.

## Before you open a pull request

Run every check until it passes:

```bash
python3 -I -m unittest discover -s tests -v
python3 -I _tools/links.py .
python3 -I _tools/check.py --all --release
```
