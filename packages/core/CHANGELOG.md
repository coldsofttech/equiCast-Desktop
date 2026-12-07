# Changelog

All notable changes to `equicast` are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- The transactions of every holding in an account, or in one of its pies, can be listed together.
- An account's value over time and its realised profit can be worked out from its trades, with its direct holdings and pies together.
- A pie's realised profit and its change since the previous close can be worked out from its trades and prices.
- Growth rates of several holdings can be blended into one by their current value.
- A total value can be spread across asset classes (stocks, ETFs, funds and so on) and market cap bands (mega to micro), with the bands set in the market config.
- A total value can be spread across sectors and their industries, with unknown ones grouped as Other.
- A pie's value and invested amount over time can be rebuilt from its trades and the market's prices.
- A holding's trades can be filtered by buy or sell and sorted, and each shows the shares held after it and, for a sell, the profit or loss it realised.
- A holding's trades can be listed, added, edited and deleted; the holding's shares and average price follow, and what a trade was before an edit or delete is kept.
- A holding kept in an account can be removed together with its trades, and a pie's holding can be valued in the currency its market quotes.
- A holding's price and average cost can be given in the currency its market quotes, worked out from what its buys paid.
- Every confirmed import is recorded with its date, account, holdings, trades and total value, so it can be looked back at.
- A trades import converts a trade in another currency at the exchange rate on its trade date, and keeps that rate's date with the trade.
- Holdings can be valued at the latest prices in the user's currency: value, profit or loss and its percentage, with prices quoted in pence or another currency converted.
- A holding imported from an Average Price file records the day it was imported.
- An Average Price import converts prices in another currency to your currency at the current exchange rate, including pence and other minor currencies, and keeps the rate on the holding.
- `ImportStore.remap` and `commit` take `destinations` to import a symbol into a pie; the ledger records a `pie_id` (migration `0023`).
- A holding has a `currency`, set by an import, and an imported trade's average price uses its exchange rate and a buy's fees, with `GBp` prices read as pounds.
- An import records which tickers of a file were imported, so the rest of a partly imported file can be previewed and imported later.
- A previewed import can be worked out again with the symbols the user has chosen, without saving anything.

### Fixed

- Importing an average-price file in pence (`GBp`/`GBX`) or another currency saves the converted price, as the preview showed, instead of the file's original price.
- A failed import no longer saves the ticker mappings it chose, and a saved import always keeps them.
- Changing the transaction type is refused while any of the user's accounts, or a pie in one, holds shares.
- A file of positions is refused when the user's transaction type is per transaction, and a trades preview notes when trades are folded into an average cost.
- Moving a holding into or out of a pie accepts a percentage with up to 8 decimals, so fractional share counts move exactly.
- A Trading 212 export imported into a per-transaction account becomes one entry per trade, rebuilds the position by date whatever order files arrive in, and adds nothing when imported again.
- Importing a Trading 212 History export, replayed by date into the account, with deposits, dividends and other rows counted and splits and similar flagged.
- A saved ticker mapping from a broker's ticker to a market symbol, resolved by a saved choice, then the ISIN, then a guess from the currency, and remembered once an import is confirmed; mappings can be listed, changed and deleted.
- An import leaves out an instrument with no symbol and imports the rest, instead of refusing the file.
- Importing dated buys and sells from a CSV, replayed by date into a new transactions ledger that spots trades already imported.
- Importing positions from a CSV into an account, extending what is already held and refusing a file that was imported before.
- The core library behind equiCast, which never prints or exits so any front end can reuse it.
- Sign-in with a local user database, with each user's data kept on their own computer.
- Profiles with a name, username and picture, shown as tiles on the sign-in screen when there are one or two accounts.
- Password changes that refuse a password you used before, and a forgotten password reset with security questions.
- Settings for currency, transaction type and tax details, and a way to delete your account.
- Investment accounts with their own detail page, and holdings found by searching Yahoo Finance for a ticker.
- Pies to group holdings within an account, and ISIN overrides for securities with a wrong or missing ISIN.
- Pie holdings with target allocations that always total 100%, actual weight and drift, and moving quantity between an account and its pies.
- A search across your accounts, pies and holdings.
- For each holding, a price chart with key events, growth, rating, statistics, about and news, and dividends converted to your currency.
- A market data vendor you choose for yourself, with the lifetime of cached answers set in the settings.
- A Screener that runs on locally refreshed data, with its own data and settings for each user.
- A choice of which Screener securities get websites, growth and charts, and of how many years of growth and chart are downloaded.
- File logging with a log level you choose in the App settings.
- Limits and choices are read from TOML files shipped with the package.
