# Changelog

All notable changes to `equicast-desktop` are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- A pie and an account page show a Transactions card beneath the Holdings heatmap, listing the trades of all their holdings with filters, edit and delete, and **Add transaction** searches for the holding, including one you do not hold yet (and, on an account, picks the pie).
- An account page now matches a pie's: a header with today's change, an updated summary row and highlights (pies and direct holdings, best and worst holding and pie, largest weight, realised and unrealised profit), a value chart comparable with other accounts, sector, asset and market cap allocation, a CAGR card and a Holdings heatmap.
- A pie page header now matches a holding's: it shows how many holdings the pie has, today's change, and Holdings and Today figures, with its best and worst holding, largest weight and realised and unrealised profit beneath.
- A pie page shows a Holdings heatmap beneath the CAGR card, with tiles sized by value and coloured by total return, and small holdings grouped as Other.
- A pie page shows a CAGR card beneath the allocations, with its holdings' growth over 1 to 10 years.
- A pie page shows Asset allocation and Market cap allocation cards side by side beneath Sector allocation.
- A pie page shows a Sector allocation card beneath Holdings; click a sector to see its industries.
- A pie page shows a chart of its value over time against what you invested, with the same periods as a stock's chart, and can be compared with another pie.
- The Transactions section can be filtered to buys or sells and sorted by any column, and shows the shares held after each trade and the profit or loss a sell realised.
- Picking a date on a transaction fills in that day's closing price and exchange rate, which you can still change.
- The holding page has a Transactions section below About listing your trades with their type, shares, prices, exchange rate and value, with add, edit and delete.
- The holding page has an Owned Shares section listing where you hold the stock, in accounts and pies, with shares, average price, invested, value and profit or loss, and a way to remove it from an account; it shows the chosen account, with See all accounts to list every one.
- The holding page shows a summary of total value, invested, shares, average price, profit or loss and income for the chosen account, each in your currency and the market's.
- The frozen title bar on a holding you own now also shows its total value and profit or loss %, with shares and the profit or loss amount on wide windows.
- A holding page shows a coloured chip with the account that owns it, with a list to switch when several accounts hold it.
- The price chart on a holding page draws a dashed amber line for the selected account's average price, with an "Average price" entry beside the current price.

### Changed

- The holding page's frozen title bar also shows the account chip.
- Prices beside the holding chart show their currency, and the live price's change and update time share one line.
- The import review page has a title bar that stays in view while you scroll, showing "Import" and the account name.
- A pie's holdings and an account's pies can be sorted by name, total value, or profit or loss, and the pie page shows a spinner while loading.
- An account's pies show only their holding count, and a new pie shows £0.00 instead of NaN.
- The trades of an import show their original price, exchange rate and average price in your currency.
- The dashboard shows each account's real value, profit or loss and pie and holding counts, and a net worth total.
- The account page's summary shows a large Value with Invested, Profit/loss and Income beneath it, instead of three cards.
- A pie's summary uses the same layout as an account's, and adding a pie opens in a centred dialog instead of a side drawer.

### Fixed

- Adding a pie no longer shows "Something went wrong".
- **Add transaction** on an account page now asks for the exchange rate when the holding trades in another currency, such as NVDA in USD.

### Added

- Import has a Transactions tab listing every import you confirmed; open one to see its holdings and trades.
- A sort button beside Add on an account's Holdings: Alphabetical, Total value, Profit/loss (amount or %), with a repeat click flipping the direction; your choice is remembered.
- Profit/loss and profit/loss % show in green for a profit and red for a loss on the account, accounts list and pie pages.
- An account's value, profit/loss and profit/loss % (and each holding's) show live figures from the app's calculations, refreshed on your Live price refresh setting; the Accounts list shows the same totals.
- The import review shows the original price (on wide windows), the FX rate and the average price in your currency for an Average Price file.
- The import review has a **Goes into** choice per instrument: the account or one of its pies.
- The import review shows a position's average price in your default currency, not the instrument's.
- The import review says which tickers of a file were imported from it earlier and are left out.
- The import review refreshes its positions and trades after a symbol is corrected, keeps your ticks, and ticks a position that newly appears.
- The import review shows a note when trades will be folded into an average cost.
- The file type picker shows a Trading 212 mark instead of a chart icon.
- Moving a holding into or out of a pie now picks it from a search-style list and lets you enter either a percentage or a number of shares; quantities read "2 shares".
- Confirming an account deletion in a search-style popup instead of a side panel.
- Choosing the file type (auto-detect, generic or Trading 212) from a search-style popup when importing, on an account and in Settings.
- Importing a Trading 212 export: the review shows the market symbol matched to each ticker, lets you correct or find one, lists the rows that are not trades and warns about splits and similar.
- A **Ticker mappings** card in Settings to search, change and delete the symbols equiCast remembers for a broker's tickers.
- Importing a CSV of dated buys and sells, with the trades to add and the ones already imported shown in the review with each holding's icon, name and type.
- An import wizard for holdings, opened from an account's Holdings section or from Settings, with a downloadable CSV template.
- The equiCast desktop app: a native Windows window for the tool, with a `--no-window` mode that only serves the app so a browser can be used.
- Sign-in with profile tiles when there are one or two accounts, a floating chip cloud on the brand panel, and a forgotten password reset with security questions.
- A Dashboard with a greeting by name, an Accounts page with account cards, and account pages with holdings and pies.
- Pie pages now show Value, Profit / loss and Income / dividends cards like accounts, use icons for Import, Export and Edit allocations, and go back through the dock arrow.
- Clicking a holding card on an account or pie page opens that holding's page.
- A back button on the holding page returns to the page you came from.
- A page for each pie where you set target allocations, rebalance them automatically, and import or export holdings between the pie and its account.
- Profile and Settings pages for name, username, picture, password, currency, transaction type, tax details and the market data vendor, with Delete account on the Profile page.
- Ticker search, also opened with Ctrl+K and moved through with the arrow keys, that leaves out option contracts, and a spotlight search across your accounts.
- A page for each holding with a price chart and key events, growth, rating, statistics, about, news and dividends in your currency, with layouts suited to stocks, funds, ETFs, indexes, futures, currencies and crypto, and icons for instruments without one.
- ISIN overrides for securities with a wrong or missing ISIN.
- A Screener with a tab for each security type, filters, sorting, charts, growth, ready-made chips and a guide to its scope rules.
- A gear panel in the Screener for each user's scope, years of growth and chart, refresh schedule and threads, with a Reset cache button, and a shorter data line on small screens.
- A log level you choose in the App settings, with the logs shown in the app.
