# Seraph Emergency Recovery Sheet (PRINT ONLY)

> **Print this sheet and fill it in by hand with a pen.**
> Never type passwords or recovery keys into Seraph, chat, or any file on an unlocked drive.
> Store the printed copy in a fireproof safe, sealed envelope, or with a trusted family member.

## 1. Device / Disk Encryption (OS Full-Disk Encryption)
- Device(s): ___________________________________________
- OS disk recovery key (FileVault / BitLocker / LUKS2):
  ______________________________________________________

## 2. Password Manager (Tier 2 — IDs, numbers, logins)
- Vault app (Bitwarden / KeePassXC / 1Password / other):
  ______________________________________________________
- Account email or `.kdbx` file location:
  ______________________________________________________
- Master password (or memory hint):
  ______________________________________________________
- 2FA recovery code(s):
  ______________________________________________________
- Emergency Access / trusted heir contact:
  ______________________________________________________

## 3. Encrypted Cloud Sync / Document Scans (if used)
- App (Cryptomator / OS folder / other) & cloud account:
  ______________________________________________________
- Vault recovery key (e.g., Cryptomator 44-word key):
  ______________________________________________________
  ______________________________________________________

## 4. Offline Seraph Life Backup (`tar | age`)
- Where `.tar.age` backups are stored:
  ______________________________________________________
- Backup recovery key / passphrase (2nd `age` recipient):
  ______________________________________________________
- Last tested restore date: ____________________________

## Anti-lockout rules
- Never store this sheet inside the vault or drive it unlocks.
- Test restoring a backup every 6 months (`python3 -I _tools/backup.py --verify ...`).
