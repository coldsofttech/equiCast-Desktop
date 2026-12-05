# Importing positions and trades

How a CSV becomes holdings. For what users see, read the Accounts section of the [README](../README.md). The plan for the later steps (Trading 212 and a ticker mapping) is in `.temp/import-transactions.md`.

## Scope today

Steps 1 and 2: a CSV of positions (`average_price` source) or of dated trades (`trades` source) into an **account**. Importing into a pie, correcting tickers in review and broker exports are not built.

## The file

| Column | Required | Notes |
| --- | --- | --- |
| `ticker` | Yes | Stored upper-case. Use the Yahoo symbol (`VOD.L`, not `VOD`). |
| `no_of_shares` | Yes | Above 0. Thousands separators (`1,200`) are accepted. |
| `average_price` | Yes | Above 0, in the instrument's own currency. |
| `currency` | No | Read and normalised (`GBX` becomes `GBp`) but not stored yet. |

Header names are matched case-insensitively. The file must be UTF-8 (a BOM is fine). Blank lines are skipped. A missing required column or a file that is not UTF-8 refuses the whole file (`ImportParseError`, 422); any other bad row is left out and listed with its row number and reason, and never stops the rest.

## The trades file

| Column | Required | Notes |
| --- | --- | --- |
| `date` | Yes | `YYYY-MM-DD`. |
| `ticker` | Yes | As for positions. |
| `type` | Yes | `BUY` or `SELL`, any case. |
| `no_of_shares` | Yes | Above 0. |
| `price_native` | Yes | Above 0, in the instrument's own currency. |
| `currency` | No | `GBX` becomes `GBp`. Kept on the ledger entry. |
| `fx_rate` | No | Rate from the instrument's currency to your default currency. Kept, not applied to the average price. |
| `sdrt`, `fx_fee` | No | Fees in your default currency. Kept, not added to the average price. |
| `external_id` | No | Used to recognise the same trade in another file. |
| `isin` | No | Accepted and ignored for now. |

Use `source: "auto"` to let the header decide: a file with `date` and `type` columns is read as trades, anything else as positions.

### Replay and duplicates

Trades are replayed **by date** (then row order), so a sell between two buys uses the average at that point. A buy recombines the average; a sell lowers the quantity and leaves the average. A sell larger than the quantity held on its date is **rejected** (listed with the invalid rows) and the rest carry on. A trade is a duplicate when its `external_id`, or without one a hash of `date, ticker, side, quantity, price`, is already on the account's ledger or repeated in the file; duplicates are listed and skipped, so overlapping exports import cleanly.

### The ledger

`transactions` (migration `0019`) holds one row per imported trade, unique on `(account_id, ticker, dedup_key)`. Both cost-basis modes write it, so duplicates are recognised in either:

- **Average cost**: the replay starts from what the account holds, and the result replaces that holding's quantity and average price.
- **Per transaction**: the position is rebuilt from the ledger. A holding with no entries yet gets one **opening balance** entry (dated `0001-01-01`, key `opening`), so existing quantity is kept, and a new trade dated before existing ones is replayed in order.

A holding's quantity is not otherwise derived from the ledger yet: editing a holding by hand changes the holding, not the ledger.

## Flow

`equicast.ImportStore` in core, served by `routers/v1/users/accounts/imports.py`:

1. **Preview**: `POST /api/v1/users/{user_id}/accounts/{account_id}/imports` with `{source, content}` (the file's text as JSON, so the API needs no multipart dependency). Nothing is written. The response has an `import_id`, the planned positions and the rows left out; for trades it also lists the `trades` to add and the `duplicates` to skip. The parsed rows are kept in memory (per process) for 15 minutes.
2. **Commit**: `POST /api/v1/users/{user_id}/imports/{import_id}/commit` with `{tickers}` (`null` or omitted imports every ticker). Positions are worked out again from what the account holds at that moment, then written in one transaction (with the ledger entries, for trades). The response adds `trades_added`, `duplicates_skipped` and `rejected`.

Limits: 5 MB, 5,000 rows, 40 characters of source, 20 per ticker.

## Rules

- A ticker repeated in the file is combined at a weighted average first.
- A ticker the account already holds is **extended**, never replaced: quantities add and the average price is recombined. A held ticker with quantity 0 takes the file's price.
- Quantity is rounded to 8 decimals, as when moving quantity between a pie and its account.
- A new holding is created with only its ticker, quantity and price, like exporting a pie holding that the account does not hold. Name, exchange and type stay empty.
- Rows are validated like a hand-added holding (ticker length, finite numbers); a failing row goes to the rows left out.

## Re-import protection

`import_batches` (migration `0018`; the source is part of the key, so a trades file and a positions file never clash) records `(account_id, source, SHA-256 of the file)`; that triple is unique. A file already imported into an account is refused at preview and again at commit (`DuplicateImportError`, 409), so two open previews of one file commit only once. The same file can still go into another account. Importing only some tickers also records the file, so the rest cannot be imported from it later; edit the file to import them.

## Errors

| Error | HTTP |
| --- | --- |
| Unknown source, unreadable or oversized file, ticker not in the file (`ValidationError`) | 422 |
| No such account (`UnknownAccountError`), unknown or expired import, or another user's (`UnknownImportError`) | 404 |
| File already imported (`DuplicateImportError`) | 409 |

## Adding a source

A source is a function that takes a file-like object and returns a `ParseResult`, added to `PRESETS` in `equicast/imports.py`. Parsers stay pure: no storage and no network.
