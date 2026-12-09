---
type: playbook
description: "Responding to a residential rent increase or service-charge demand in Germany"
where: ["DE"]
triggers: ["rent increase", "Mieterhöhung", "Nebenkosten", "Betriebskosten", "landlord letter"]
claims:
  - commons/claims/de/gii-bgb-rent-increase-15-months.md
  - commons/claims/de/gii-bgb-rent-increase-consent-period.md
  - commons/claims/de/gii-bgb-service-charge-statement-deadlines.md
  - commons/claims/de/gii-bgb-prepayment-adjustment.md
checked: "2026-12-09"
expires: "2027-06-09"
---

# Rent increase or service-charge demand (Germany)

Check lease clauses, statutory waiting periods, and consent deadlines before agreeing to any rent increase or prepayment change.

## Ask first
- Does the lease contain a stepped rent (*Staffelmiete*) or index rent (*Indexmiete*) clause?
- When did the last rent increase take effect, and was it a comparative-rent increase or a modernisation/service-charge change (§§ 559–560)?
- What exact date did the landlord's letter arrive, and what new rent and effective date does it name?
- Is there an accompanying service-charge statement (*Nebenkostenabrechnung*) or prepayment increase?

## Hidden traps and knock-ons
- An email read receipt does not prove legal delivery; send formal objections or consent by traceable post (*Einwurf-Einschreiben*) or with written confirmation.
- Put the **real statutory consent deadline** in step `due:` (not an earlier "send now" target) and record the monthly `EUR` delta as money ahead across plans.
- Check whether the city has a local rent cap (*Mietpreisbremse*) or lower capping limit (*Kappungsgrenze*) — verify separately if relevant.
- If a job loss or separation plan is also open, tie the new rent to cash-flow and benefit plans.

## What to draft or prepare
- Ready-to-send German response letter stating whether consent is given, partial, or withheld, with `[FILL: <lease/contract reference> — from <vault pointer>]`.
- Note: lease **terminations** (§ 568 BGB) require physical wet-ink *Schriftform* (§ 126 BGB), never email.

## Verified rules
- [Rent unchanged for 15 months; demand earliest 1 year](../../claims/de/gii-bgb-rent-increase-15-months.md)
- [Tenant consent period until end of second month after receipt](../../claims/de/gii-bgb-rent-increase-consent-period.md)
- [Service-charge statement 12-month deadlines](../../claims/de/gii-bgb-service-charge-statement-deadlines.md)
- [Prepayment adjustment after service-charge statement](../../claims/de/gii-bgb-prepayment-adjustment.md)
