# Privacy - what stays private and how

1. The user's life lives in `USER.md`, `life/`, `docs/`, `plans/`, `rules/` and `now.md`, in the data folder (`~/.seraph` by default). Never copy their contents into a tracked file; where the data folder is inside a git repo, they stay in its `.gitignore`. [R-PRIV-01]
2. A claim states a general rule ("a newborn must be registered within N days"), never the user's case, so any later plan can reuse it. The user's case lives in their plan, which links to the claim.
3. Sensitive numbers (passport, tax ID, SSN, IBAN, Aadhaar, bank account, payment cards) are never written into cards. A card holds only planning dates and a pointer (`vault-ref:` / `file-ref:`) to the user's password manager or cold vault. If the user pastes a raw ID in chat, do not save it: replace it with a pointer, and note that it entered the chat transcript. `check.py` warns about an IBAN, card number or key in a private card, and refuses one anywhere public. [R-PRIV-03]
4. Document scans and PDFs stay outside the Seraph workspace (for example in Cryptomator or an encrypted local folder). A doc card holds `vault-ref:` and `file-ref:` pointers, never raw files or numbers.
5. Research never sees the user's private facts: it reads only the general questions intake wrote. Search queries and fetched URLs never carry the user's name or numbers.
6. "Do NOT load" lists are instructions, not locks: an agent can still open any file. They keep each step small and keep private facts out of the stages that touch the web; follow them.
