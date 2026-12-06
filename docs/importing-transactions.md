# Importing positions and trades

How a CSV becomes holdings. For what users see, read the Accounts section of the [README](../README.md). The plan for the later steps is in `.temp/import-transactions.md`.

## Scope today

Steps 1 to 4: a CSV of positions (`average_price` source), of dated trades (`trades` source) or the Trading 212 History export (`trading212` source) into an **account**, with a saved ticker mapping. Each instrument can go into the account or one of its pies (`destinations`, below). A Trading 212 file goes through the same replay and ledger in either cost-basis mode.

## The file

| Column | Required | Notes |
| --- | --- | --- |
| `ticker` | Yes | Stored upper-case. Use the Yahoo symbol (`VOD.L`, not `VOD`). |
| `no_of_shares` | Yes | Above 0. Thousands separators (`1,200`) are accepted. |
| `average_price` | Yes | Above 0, in the instrument's own currency. |
| `currency` | No | Read and normalised (`GBX` becomes `GBp`) but not stored yet. |

Header names are matched case-insensitively. The file must be UTF-8 (a BOM is fine). Blank lines are skipped. A missing required column or a file that is not UTF-8 refuses the whole file (`ImportParseError`, 422); any other bad row is left out and listed with its row number and reason, and never stops the rest.

## Which file goes into which account

The user's **transaction type** decides:

| File | Average cost | Per transaction |
| --- | --- | --- |
| Positions (`average_price`) | Accepted | **Refused** (422): a position has no trades to keep, so the user is told to import trades or switch to average cost |
| Trades (`trades`, `trading212`) | Accepted, with a note in the review that the trades are folded into one position per holding | Accepted, one ledger entry per trade |

The transaction type itself cannot be changed while any of the user's accounts, or a pie in one, holds shares (`SettingsRepository.update`, 422), so a user with holdings cannot switch modes to get a file in; they would have to sell or remove the shares first. The refusal is checked at preview and again at commit, in case the setting changed in between. The note is `ImportPreview.notes`, returned by the API as `notes` and shown in the review.

## The trades file

| Column | Required | Notes |
| --- | --- | --- |
| `date` | Yes | `YYYY-MM-DD`. |
| `ticker` | Yes | As for positions. |
| `type` | Yes | `BUY` or `SELL`, any case. |
| `no_of_shares` | Yes | Above 0. |
| `price_native` | Yes | Above 0, in the instrument's own currency. |
| `currency` | No | `GBX` becomes `GBp`. Kept on the ledger entry. |
| `fx_rate` | No | Rate from the instrument's currency to your default currency. A price is multiplied by it; a row without one keeps its price. A `GBp` price is divided by 100 first. |
| `sdrt`, `fx_fee` | No | Fees in your default currency. On a buy they are added to the cost, spread over its shares; on a sell they do not change the average price. |
| `external_id` | No | Used to recognise the same trade in another file. |
| `isin` | No | Used to find the market symbol (see [Ticker mapping](#ticker-mapping)). |

Use `source: "auto"` to let the header decide: a file with `Action` and `Time` columns is read as Trading 212, one with `date` and `type` columns as trades, anything else as positions.

## The Trading 212 file

Export it from Trading 212 under **Settings, History, Export** with orders included. The reader is `equicast_integrations.trading212`.

- **Required columns**: `Action`, `Time` (or `Time (UTC)`), `Ticker`, `No. of shares`, `Price / share`, `Currency (Price / share)`, `Exchange rate` and `ID`. A missing one refuses the file and names each. `ISIN`, `Name` and the fee columns are optional and never refuse a file.
- **Trades**: `Market buy`, `Limit buy`, `Stop buy`, `Stop limit buy` and the four sells. Every other action is skipped and counted by name (deposits, withdrawals, dividends, interest, currency conversions) and shown in the review under **Not trades**.
- **Bad rows**: a buy or sell whose data cannot be used, such as a price of `0E-10` left by a corporate action, is listed with its row number and never stops the file.
- **Corporate actions**: a row whose action contains split, spin-off, acquisition, merger, consolidation or a stock distribution is skipped, and when it is for an instrument in the file the review warns that the share count may be wrong. They are not applied.
- **FX**: the export's `Exchange rate` is default currency to the instrument's, so the reader inverts it once, in `parse_trading212`, to the instrument-to-default rate kept as `fx_rate`. A blank, `Not available` or zero rate is no rate.
- **Fees**: `Stamp duty reserve tax` and `Currency conversion fee` are read as already in your default currency. A buy's fees are added to its cost (see `cost_price` in `equicast.imports`); the converted price is kept on the ledger entry as `cost_price`, so a per-transaction account rebuilds from it. Entries from before this was kept have none and use their price as it was.

A holding records the instrument's `currency` the first time an import sets it (a positions file's price is taken as already in your default currency, so its `currency` only labels the holding). A trade in a currency other than your default with no `fx_rate` is converted at the rate on its trade date, which is kept as `fx_rate_date` on the stored trade. A trade whose rate cannot be found is listed as invalid.
- **GBX** is read as `GBp`.
- **Dedup**: the order `ID` is the trade's key (`t212:<ID>`), so several exports, one per year, import cleanly and a trade in two of them counts once. A row with no `ID` falls back to a hash of the trade.
- **Order**: in average-cost mode each file is folded into what the account holds, so the quantities agree whatever order files are imported in, but the average price follows the order, because a later file's older trades are not placed by date among the earlier ones. Import files oldest first. In a **per-transaction** account the position is rebuilt from the ledger by date, so the order does not matter at all: each trade is one ledger entry keyed `t212:<ID>`, an overlapping export adds only the new trades, and the same file again is refused.

## Ticker mapping

A broker's ticker is its own (`VUSA`, `RR`), so each distinct instrument of a file is mapped to the symbol the market provider uses (`VUSA.L`). `equicast.ticker_mapping.TickerMapper` resolves in this order:

1. **Saved mapping**, per user and source, keyed by ticker and ISIN. A mapping saved without an ISIN also applies to a row that has one; one saved for an ISIN is not reused for the same ticker under another ISIN (a corporate-action swap).
2. **ISIN lookup** through the market search, when the file gives an ISIN. Several matches are ranked: the listing in the row's currency first (`.L` for pence or pounds, the ISIN country's exchange for euro), and the rest are offered as candidates.
3. **Guess** from the ticker and currency: USD as is, GBP or GBX as `<ticker>.L`, EUR from the ISIN's country (`DE` `.DE`, `FR` `.PA`, `NL` `.AS`, `IE` `.IR`, `IT` `.MI` and more).
4. **None**: the instrument has no symbol and is left out unless the user types one.

A failed lookup never fails the preview; it falls through to the guess. The `match` of each instrument is `saved`, `isin`, `ticker` (a guess), `manual` (typed in review) or `none`.

A generic file's tickers are already market symbols, so nothing is looked up or guessed for it; a saved mapping still applies, and only a symbol the user changed in review is saved. A Trading 212 symbol is saved when the import is committed, whether suggested or typed, and only for instruments that were imported.

`ticker_mappings` (migration `0020`) holds `(user_id, source, source_ticker, isin, symbol, exchange, currency, updated_at)`, unique on `(user_id, source, source_ticker, isin)`, with no foreign keys like the other tables. **Settings, Ticker mappings** lists, searches, edits and deletes them. Deleting or editing one never touches holdings already imported.

### Replay and duplicates

Trades are replayed **by date** (then row order), so a sell between two buys uses the average at that point. A buy recombines the average; a sell lowers the quantity and leaves the average. A sell larger than the quantity held on its date is **rejected** (listed with the invalid rows) and the rest carry on. A trade is a duplicate when its `external_id`, or without one a hash of `date, ticker, side, quantity, price`, is already on the account's ledger or repeated in the file; duplicates are listed and skipped, so overlapping exports import cleanly.

### The ledger

`transactions` (migration `0019`) holds one row per imported trade, unique on `(account_id, ticker, dedup_key)`. Both cost-basis modes write it, so duplicates are recognised in either:

- **Average cost**: the replay starts from what the account holds, and the result replaces that holding's quantity and average price.
- **Per transaction**: the position is rebuilt from the ledger. A holding with no entries yet gets one **opening balance** entry (dated `0001-01-01`, key `opening`), so existing quantity is kept, and a new trade dated before existing ones is replayed in order.

A holding's quantity is not otherwise derived from the ledger yet: editing a holding by hand changes the holding, not the ledger.

## Flow

`equicast.ImportStore` in core, served by `routers/v1/users/accounts/imports.py`:

1. **Preview**: `POST /api/v1/users/{user_id}/accounts/{account_id}/imports` with `{source, content}` (the file's text as JSON, so the API needs no multipart dependency). Nothing is written. The response has an `import_id`, the planned positions and the rows left out; for trades it also lists the `trades` to add and the `duplicates` to skip. `instruments` lists each ticker of the file with its symbol and where it came from, `skipped` counts the rows that are not trades by action, and `corporate_actions` lists splits and the like on an imported instrument. The parsed rows are kept in memory (per process) for 15 minutes.
2. **Remap** (optional): `POST /api/v1/users/{user_id}/imports/{import_id}/remap` with `{mappings}` (every symbol chosen so far, by the ticker as the file gives it) works the preview out again, over the suggestions of the first one, and returns it with the same `import_id`. Nothing is saved and the expiry is unchanged. The review calls it shortly after each symbol change, so the positions and trades follow the symbols; a position that newly appears is ticked and the rest keep their state. `ImportStore.remap` re-plans from the stored rows, the invalid rows, the skipped counts and the corporate-action warnings of the first preview.
3. **Commit**: `POST /api/v1/users/{user_id}/imports/{import_id}/commit` with `{tickers, mappings}`. `tickers` are symbols as the preview lists them (`null` or omitted imports every instrument that has one) and `mappings` sets or replaces a symbol by the ticker as the file gives it. An instrument with no symbol is left out and returned as `unresolved`, so a partly matched file imports the rest. Positions are worked out again from what the account holds at that moment, then written in one transaction (with the ledger entries, for trades). The response adds `trades_added`, `duplicates_skipped`, `rejected` and `unresolved`.

Saved mappings are managed under `GET /api/v1/users/{user_id}/ticker-mappings` (with `q` to search), `PUT .../ticker-mappings/{mapping_id}` (`{symbol}`) and `DELETE .../ticker-mappings/{mapping_id}`.

Limits: 5 MB, 5,000 rows, 40 characters of source, 20 per ticker.

## Rules

- A ticker repeated in the file is combined at a weighted average first.
- A ticker the account already holds is **extended**, never replaced: quantities add and the average price is recombined. A held ticker with quantity 0 takes the file's price.
- Quantity is rounded to 8 decimals, as when moving quantity between a pie and its account.
- A new holding is created with only its ticker, quantity and price, like exporting a pie holding that the account does not hold. Name, exchange and type stay empty.
- Rows are validated like a hand-added holding (ticker length, finite numbers); a failing row goes to the rows left out.

## Re-import protection

`import_batches` (migration `0018`; the source is part of the key, so a trades file and a positions file never clash) records `(account_id, source, SHA-256 of the file)` once per account. `import_batch_tickers` (migration `0021`) records, for that batch, each ticker of the file that was imported, as the file gives it, unique per batch.

- **Importing only some tickers** records only those. Previewing the same file again leaves them out (`already_imported`, listed in the review and not counted as instruments, positions or trades) and offers the rest. Importing the rest adds its tickers to the same batch.
- **Every ticker imported** refuses the file at preview (`DuplicateImportError`, 409).
- **Two open previews** of one file can still not both import a ticker: the second commit fails on the unique ticker (409).
- **A file imported before tickers were recorded** has a batch with no tickers and stays refused as a whole.
- The same file can still go into another account.

## Errors

| Error | HTTP |
| --- | --- |
| Unknown source, unreadable or oversized file, ticker not in the file, invalid symbol (`ValidationError`) | 422 |
| No such account (`UnknownAccountError`), unknown or expired import, or another user's (`UnknownImportError`), no such mapping (`UnknownTickerMappingError`) | 404 |
| File already imported (`DuplicateImportError`) | 409 |

## Adding a source

A source is a folder in `packages/integrations` (`equicast_integrations`) with a parser that takes a file-like object and returns a `ParseResult`, and an `ImportProvider` (name, label, kind `positions` or `trades`, the parser and a `matches` test on the header) added to `PROVIDERS` in `registry.py`. Parsers stay pure: no storage and no network. The package never imports `equicast`, which depends on it, so everything that needs the database, the market or the mapper (planning, tickers, the ledger) stays in core. `equicast.imports` re-exports the row types and `PRESETS` for existing callers.

## Pie destinations

`remap` and `commit` take `destinations`, a map of symbol to pie id (`0` or absent is the account). The planner runs once per destination, on that destination's holdings and ledger, so a pie is extended, not replaced, and an oversell is checked against the pie. A symbol new to a pie is created at a 0% target and the account's own holding is left alone; a symbol goes to one place per import. Ledger entries carry `transactions.pie_id` (migration `0023`), and a pie's `dedup_key` is prefixed `pie<id>:` so the same trade can sit in the account and in a pie. Pie holdings have no currency, so none is stored for them.
