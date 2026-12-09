---
type: playbook
description: "Organising urgent short-term care and hospital discharge for a parent in Germany"
where: ["DE"]
triggers: ["parent hospital", "discharge", "Kurzzeitpflege", "Pflegezeit", "Sozialdienst", "care level"]
claims:
  - commons/claims/de/gii-pflegezg-short-term-leave.md
  - commons/claims/de/bmg-care-support-allowance.md
  - commons/claims/de/gii-sgb5-discharge-management.md
  - commons/claims/de/gii-sgb5-short-term-care-no-care-level.md
  - commons/claims/de/gii-sgb11-short-term-care-costs-covered.md
checked: "2026-12-09"
expires: "2027-06-09"
---

# Parent hospitalisation and urgent care (Germany)

Coordinate hospital discharge, employer leave, authority to act, and care-cost coverage before discharge day arrives.

## Ask first
- Do you hold a power of attorney (*Vorsorgevollmacht*) or written consent so the hospital and insurer (*Krankenkasse* / *Pflegekasse*) can talk to you?
- Does the parent already have a care level (*Pflegegrad* 1–5), and are there any signs of confusion or capacity issues?
- Which hospital, insurer, and city/district are involved, and what is the expected discharge date?
- Who else is affected (e.g., children at home needing care while you travel) and what is the parent's monthly budget for own-share costs?

## Hidden traps and knock-ons
- **Authority blocker:** Insurers and hospitals frequently refuse to speak with adult children without written authorisation — include an authorisation block on the first letter/form if the parent still has capacity.
- **Care-level split:** Short-term care under SGB XI requires care level 2–5; without a care level, check SGB V (§ 39c) transition coverage instead.
- **Own-share money trap:** Care insurance covers care costs, **not** board and lodging (*Unterkunft und Verpflegung*) — quantify that euro share early and track it in `now.md`.
- Contact hospital social services (*Sozialdienst*) immediately; they coordinate discharge management before release.

## What to draft or prepare
- Short phone script for hospital *Sozialdienst* and insurer.
- Employer notice email for short-term *Pflegezeit* leave (up to 10 working days) + care-support allowance (*Pflegeunterstützungsgeld*) request.
- Insurer letter with `[FILL: <insurance number> — from <vault pointer>]` and a signed authorisation line.

## Verified rules
- [Up to 10 working days off for acute care](../../claims/de/gii-pflegezg-short-term-leave.md)
- [Care support allowance (Pflegeunterstützungsgeld)](../../claims/de/bmg-care-support-allowance.md)
- [Hospital discharge management (Entlassmanagement)](../../claims/de/gii-sgb5-discharge-management.md)
- [Short-term care without a care level (§ 39c SGB V)](../../claims/de/gii-sgb5-short-term-care-no-care-level.md)
- [Short-term care costs covered under SGB XI](../../claims/de/gii-sgb11-short-term-care-costs-covered.md)
