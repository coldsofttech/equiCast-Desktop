# Importing positions

How a CSV becomes holdings. For what users see, read the Accounts section of the [README](../README.md). The plan for the later steps (per-transaction import, Trading 212 and a ticker mapping) is in `.temp/import-transactions.md`.

## Scope today

Step 1 only: a CSV of positions (`average_price` source) into an **account**. There is no transactions ledger yet, so a holding keeps just its `quantity` and `average_price`. Importing into a pie, checking tickers against the market provider, per-transaction files and broker exports are not built.

## The file

| Column | Required | Notes |
| --- | --- | --- |
| `ticker` | Yes | Stored upper-case. Use the Yahoo symbol (`VOD.L`, not `VOD`). |
| `no_of_shares` | Yes | Above 0. Thousands separators (`1,200`) are accepted. |
| `average_price` | Yes | Above 0, in the instrument's own currency. |
| `currency` | No | Read and normalised (`GBX` becomes `GBp`) but not stored yet. |

Header names are matched case-insensitively. The file must be UTF-8 (a BOM is fine). Blank lines are skipped. A missing required column or a file that is not UTF-8 refuses the whole file (`ImportParseError`, 422); any other bad row is left out and listed with its row number and reason, and never stops the rest.

## Flow

`equicast.ImportStore` in core, served by `routers/v1/users/accounts/imports.py`:

1. **Preview**: `POST /api/v1/users/{user_id}/accounts/{account_id}/imports` with `{source, content}` (the file's text as JSON, so the API needs no multipart dependency). Nothing is written. The response has an `import_id`, the planned positions and the rows left out. The parsed rows are kept in memory (per process) for 15 minutes.
2. **Commit**: `POST /api/v1/users/{user_id}/imports/{import_id}/commit` with `{tickers}` (`null` or omitted imports every ticker). Positions are worked out again from what the account holds at that moment, then written in one transaction.

Limits: 5 MB, 5,000 rows, 40 characters of source, 20 per ticker.

## Rules

- A ticker repeated in the file is combined at a weighted average first.
- A ticker the account already holds is **extended**, never replaced: quantities add and the average price is recombined. A held ticker with quantity 0 takes the file's price.
- Quantity is rounded to 8 decimals, as when moving quantity between a pie and its account.
- A new holding is created with only its ticker, quantity and price, like exporting a pie holding that the account does not hold. Name, exchange and type stay empty.
- Rows are validated like a hand-added holding (ticker length, finite numbers); a failing row goes to the rows left out.

## Re-import protection

`import_batches` (migration `0018`) records `(account_id, source, SHA-256 of the file)`; that triple is unique. A file already imported into an account is refused at preview and again at commit (`DuplicateImportError`, 409), so two open previews of one file commit only once. The same file can still go into another account. Importing only some tickers also records the file, so the rest cannot be imported from it later; edit the file to import them.

## Errors

| Error | HTTP |
| --- | --- |
| Unknown source, unreadable or oversized file, ticker not in the file (`ValidationError`) | 422 |
| No such account (`UnknownAccountError`), unknown or expired import, or another user's (`UnknownImportError`) | 404 |
| File already imported (`DuplicateImportError`) | 409 |

## Adding a source

A source is a function that takes a file-like object and returns a `ParseResult`, added to `PRESETS` in `equicast/imports.py`. Parsers stay pure: no storage and no network.
