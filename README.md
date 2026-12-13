# atw-book-factory (public)

Factory **code** for the ATW-GLOBAL publishing lines (Ubuntu Talks books, ATW books). Public so build minutes on GitHub Actions are free.

## What is here
- `factory/`: book build code (page layout, final PDF/EPUB steps, reader, palette tools, source extraction, QA prompt).
- `data/language-palettes.json`: national-colour palette per language.

## What is deliberately NOT here
Manuscripts and title folders, built PDFs/EPUBs/covers, FSI/Peace Corps source files, preview keys, prices, customer or order data, and any secret. Unreleased paid books stay private (private repo + R2). Secrets live only in this repo's Actions secrets.

## Status
Code copied from `atw-global/ubuntu-talks-whop`. Paths still assume that repo's layout; the build workflow that fetches private titles with a read-only token is not wired yet.
