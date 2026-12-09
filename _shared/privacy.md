# Privacy - what stays private and how

1. The user's life lives in `USER.md`, `life/`, `docs/`, `plans/` and `now.md`. All of them are in `.gitignore`. Never remove them from it, and never copy their contents into a tracked file. [R-PRIV-01]
2. `commons/` is public. A claim states a general rule ("a newborn must be registered within N days"), never the user's case. The user's case lives in their plan, which links to the claim.
3. `commons/_meta/keep-out.txt` lists the user's names, address, email, phone, birth date, employer and ID numbers: everything that must never reach `commons/`. Setup writes it. The verify check fails if any of it appears in `commons/`, raw sources included. [R-PRIV-02]
4. Sensitive numbers (passport, tax ID, SSN, IBAN, Aadhaar, bank account, payment cards) are never written into cards. A card holds only planning dates and a pointer (`vault-ref:` / `file-ref:`) to the user's password manager or cold vault. If the user pastes a raw ID in chat, refuse to save it, replace it with a pointer, and note that it entered the chat transcript. [R-PRIV-03]
5. Document scans and PDFs stay outside the Seraph workspace (for example in Cryptomator or an encrypted local folder). A doc card holds `vault-ref:` and `file-ref:` pointers, never raw files or numbers.
6. Research never sees the user's private facts: it reads only the general questions intake wrote. Search queries and fetched URLs never carry the user's name or numbers.
7. "Do NOT load" lists are instructions, not locks: an agent can still open any file. They keep each step small and keep private facts out of the stages that touch the web; follow them.
