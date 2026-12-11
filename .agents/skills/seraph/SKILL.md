---
name: seraph
description: >-
  Personal life-admin harness for real-world deadlines, family and document
  tracking, and high-stakes decisions (visas, rent, healthcare, layoffs, moves)
  backed by quote-verified official rules. Not for software engineering or
  coding repos — activate only when the user brings a personal life event, asks
  what is due in Seraph, or needs verified official rules.
---

# Seraph

Use Seraph only for personal life admin: the user's people, documents, deadlines, money ahead, or a real-world decision that depends on official rules. Never for software projects or coding.

1. Open `AGENTS.md` in the Seraph code folder (the one holding `_tools/`, above this skill's folder) and follow it: it routes every request and names every rule.
2. The user's private cards live in their data folder: `~/.seraph`, unless `SERAPH_DATA_DIR` points elsewhere. `python3 -I <code folder>/_tools/now.py --where` prints it. Use full paths to it when you work from another folder.
