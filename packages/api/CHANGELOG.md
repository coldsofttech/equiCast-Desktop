# Changelog

All notable changes to `equicast-api` are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Endpoints list the transactions of every holding in an account and in a pie.

### Fixed

- A pie's holdings are valued in the user's currency, so a holding quoted in pence is no longer inflated 100 times.

### Added

- Accounts have value history, summary, sector, asset class, market cap and growth endpoints, counting the direct holdings and pies together.
- A pie's realised profit and its change since the previous close are available.
- A pie's growth over 1 to 10 years is available, blending its holdings by current value.
- A pie's asset allocation and market cap allocation are available, weighted by current value.
- A pie's sector allocation is available, with each sector's industries, weighted by current value.
- A pie's value and invested amount over time are available, daily or intraday, in your currency.
- Listing a holding's transactions accepts `side`, `sort` and `ascending`, and each trade reports the shares held after it and a sell's realised profit or loss.
- An instrument close endpoint returns the close on a given day, with the exchange rate to another currency.
- List, add, change and delete a holding's transactions, a page at a time, with pie trades included.
- A holding in an account can be deleted with its trades, and a pie's holdings now include their price and cost in the market's currency.
- A holding reports its price, average price and cost in the currency its market quotes, and whether that cost is approximate.
- List your confirmed imports, and see the holdings and trades of each.
- A trades import preview shows each trade's exchange rate, the rate's date and its price in the user's currency.
- Listing accounts now values pies too and includes each account's pie count.
- Holdings and accounts now include their latest price, value, profit or loss and profit %, in the user's currency.
- An Average Price import preview converts prices to the user's currency at the current exchange rate and returns each position's currency, rate and original price.
- Import preview, remap and commit take `destinations` (symbol to pie id) and the preview lists the account's `pies`.
- A holding returns its `currency`, empty until an import records it.
- The import preview lists `already_imported` tickers and accepts a partly imported file again, refusing it with 409 only once every ticker is imported.
- A route to preview an import again with the symbols chosen so far, keeping the same import id.
- Updating settings returns 422 when it changes the transaction type while the user holds shares.
- The import preview returns `notes`, and refuses a positions file with a 422 when the user's transaction type is per transaction.
- The import preview and commit read a Trading 212 export: they return each ticker with its market symbol, the rows that are not trades and any splits, and a commit can set symbols and leaves out any instrument with none.
- Routes to list, change and delete the saved ticker mappings.
- The import preview and commit accept a trades CSV and report trades added, duplicates skipped and sells rejected.
- Previewing and committing a positions CSV import into an account.
- The equiCast API as a standalone package, with health and readiness checks.
- Sign-in, profile, password change and a forgotten password reset with security questions.
- Settings for currency, transaction type, tax details, the market data vendor and the log level, and a way to delete your account along with its market and Screener data.
- Investment accounts, holdings found by ticker search, pies and ISIN overrides, and a search across them.
- Pies you can fill with holdings, each with a target percentage that always totals 100%, plus renaming, deleting and moving holdings between a pie and its account.
- Market data for each holding and instrument: price chart with key events, growth, rating, statistics, about, news and dividends converted to your currency, with pages suited to funds, indexes and futures.
- The Screener: filters, sorting and paging for every security type, ready-made chips, refresh progress and a way to reset its data.
- Each user's own Screener data and scope, including which securities get websites, growth and charts and how many years of growth and chart are downloaded.
- Requests need an API key unless authentication is switched off, and errors are reported as problem details.
- Settings are read from `EQUICAST_API_*` environment variables or a `.env` file; an example is in `.env.example`.
- Problems are written to the equiCast log files.

### Changed

- Getting one account returns its direct holdings and its pies (each with its holdings), all valued, and the account's totals include its pies.
