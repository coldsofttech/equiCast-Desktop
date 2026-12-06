# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- An import can send each instrument into one of the account's pies instead of the account; a new pie symbol starts at 0%.
- Imported trades now use their exchange rate and fees in the average price, pence are read as pounds, and each holding remembers its currency.
- A file you imported only in part can be imported again for the tickers you left out, without repeating the ones already imported.
- The import review updates its positions and trades as soon as you correct a ticker's symbol, instead of only when you import.
- The transaction type in Settings cannot be changed while any of your accounts or pies holds shares.
- A file of positions can no longer be imported when your transaction type is per transaction, and a trades file says in the review when it is folded into an average.
- Trading 212 history also imports into accounts that keep every transaction, one entry per trade, without repeating trades you already imported.
- Import your Trading 212 history into an account, with each ticker matched to a market symbol you can correct and equiCast remembers (**Settings, Ticker mappings**).
- Import a CSV of dated buys and sells into an account, skipping trades already imported.
- Import holdings from a CSV of tickers, shares and average prices into an account, from the account page or Settings.
- The Screener's Futures tab shows each contract's expiry, can filter by days to expiry and open interest, and has an **Expiring soon** chip (contracts expiring within 30 days). Existing futures fill in over the next refresh.
- The Screener's Crypto tab can filter by 24-hour volume and circulating supply, has a **Stablecoins** chip, and lists 12 more coins, including USDT, USDC, DAI and USDe. Existing coins fill in over the next refresh.
- The Screener's Currencies tab has **Stable pairs** (replacing its Low volatility chip) and **Most volatile** chips, and the Indexes, Currencies and Crypto tabs show a volatility column.
- The Screener's Futures tab can filter by category (energy, metals, agriculture, indices, rates) and has **Energy**, **Metals** and **Agriculture** chips.
- The Screener's Currencies tab lists 17 more pairs, including each major currency against the US dollar (such as EUR/USD and GBP/USD).
- The Screener's Currencies tab can filter by base and quote currency and has **Majors**, **USD pairs** and **Strengthening vs USD** chips.
- The Screener's Futures and Crypto tabs show average volume, can filter by it, and have a **Most active** chip. Futures can also filter by exchange.
- The Screener's Crypto tab has **Large caps** and **Small caps** chips.
- The Screener's Indexes, Currencies and Crypto tabs can filter by volatility (how much the price moved over the last year) and have a **Low volatility** chip. Existing instruments fill in over the next refresh.
- The Screener's Indexes tab has a **Broad markets** chip (S&P 500, FTSE 100, Nikkei and other major indexes) and no longer offers a price filter, since index levels can't be compared.
- The Screener's Indexes, Currencies, Futures and Crypto tabs now show a price chart and growth, can filter by growth, and have **Top Growers** and **Steady Growers** chips.
- The Screener's ETFs tab now shows a price chart and growth for each ETF, and can filter by P/E, dividend yield and growth.
- The Screener's ETFs tab can filter by fund family, fund age (how long ago it launched) and expense ratio, and has a **Low cost** chip. Existing ETFs fill in over the next refresh.
- The Screener's ETFs tab can filter by category; listings without one (such as many Ireland-listed funds) are left out when a category is chosen.
- The Screener's ETFs tab has **Top Growers**, **Steady Growers**, **Large funds**, **High dividend** and **Low P/E** chips.
- The Screener's Funds tab now shows a price chart and growth, can filter by dividend yield, growth, fund family, category, fund age and expense ratio, and has **Top Growers**, **Steady Growers**, **Large funds**, **High dividend** and **Low cost** chips.
- The Screener's Stocks, ETFs and Funds tabs can filter by beta (5-year for stocks, 3-year for ETFs and funds) and have a **Low volatility** chip. Existing securities fill in over the next refresh.
- The Screener gear panel has a **Reset cache** button (click twice to confirm) that clears your Screener data and downloads it again for your scope.
- The Screener has a **Top Growers** chip for Stocks that lists the fastest growing securities first.
- The Screener has a **Steady Growers** chip for Stocks: securities growing over your chosen Growth (years) and up on the day, best growth first.
- The Screener scope panel has a **Growth (years)** setting (1 to 10, default 1) that sets how far back growth and price charts reach; raising it downloads the longer history for your securities.

### Changed

- The Screener and market data now take up much less space on disk, and Reset cache gives the space back.
- The Screener now lists only the securities in your scope; tick "Show all" above the results to list the rest too, and your choice is remembered.
- The `EXAMPLE_API_LOG_LEVEL` setting is gone; the log level is now chosen in App settings.
- Reset cache in the app settings now also clears the Screener's data, which is downloaded again on the next refresh.
- The Screener's refresh schedule and threads moved from App settings to the Screener's gear panel, and are now set per user.
- Each user on a computer now has their own market and Screener data, and Reset cache clears only the signed-in user's. Only one Screener download runs at a time.
- Closing the app now stops the Screener download and leaves nothing running in the background; it carries on at the next start.

### Fixed

- The Screener now recovers by itself if its saved data is deleted while the app is open or before it starts, and downloads it again.
- Signing back in after logging out now opens the home screen instead of the page you were last on.
- The Screener now pauses and carries on by itself when Yahoo Finance limits requests, instead of stopping the download, and says so while it waits; the second step (websites, growth and charts) keeps going until it is done.

### Added

- A gear on the Screener chooses which securities get their website, growth and chart, by type, region, exchange, sector, industry or ticker, or everything; new users start with the largest securities of their country, so the first download is much shorter.
- equiCast now keeps log files of problems in its app data folder, and App settings can set how much detail is written or delete them.
- The Screener shows a small green or red line chart of the last year's prices beside each security's growth on large screens; it fills in as the growth lookup runs.
- The Screener shows each security's growth over the last year (CAGR) on large screens, and can filter and sort by it; it fills in after the first download.
- The Screener refreshes market cap, P/E, dividend yield and volume weekly, and sectors monthly, instead of on every update.
- The Screener shows each company's own icon instead of a generic one, once its details have been looked up.
- The Screener can fetch its data on several threads at once, chosen in the app settings, so its first download finishes sooner.
- The growth and risk figures (CAGR, volatility, Sharpe ratio and the like) now live in their own `equicast-metrics` package.
- The Screener can filter stocks by sector and industry; they come with the first download of prices.
- The Screener's data update now says whether it is downloading prices or looking up sectors.
- A Screener in the bottom bar finds stocks, ETFs, funds, indexes, currencies, futures and crypto by region, exchange, size, price, day change, P/E and dividend yield, with live results, removable filter chips, sortable columns and preset screens. It works from data kept on your computer and refreshed in the background (daily, weekly or on request, chosen in Settings).
- Press Ctrl+Shift+K (Cmd+Shift+K on macOS) anywhere to open the Screener, or to jump to its ticker box when it is already open.
- Searching for a ticker that is not found now falls back to the Screener's data, and offers to request it on GitHub.
- Missing a ticker? Open a Missing ticker request on GitHub; once added it reaches the app when it starts, without a new release.
- Forgot your password? Answer three security questions you set when creating your account (or later in Profile) to choose a new one.
- The sign-in screen shows profile tiles to pick from when there are one or two accounts.
- Crypto pages now skip key events, the buy/sell rating and dividends, show only market cap and risk stats with their own icon, and can be compared with other crypto, stocks, ETFs, futures, indexes and currencies.
- Currency pages now skip key events, the buy/sell rating and dividends, show CAGR as rate change with their own icon, and can be compared with other currencies, indexes, futures, ETFs and crypto.
- Futures pages now skip key events, the buy/sell rating and dividends, and can be compared with indexes, ETFs, stocks and crypto.
- Instruments without a provider icon now show a chart icon, and futures show a gold, oil or grain icon by commodity.
- The price chart's compare search now supports the Up and Down arrow keys.
- A holding's page now shows its dividends as cards, with a chart of every payment per payment or per year, each valued in your currency at the exchange rate on its date.
- Index pages now skip key events, show the buy/sell rating only when the index reports trading volume, label CAGR as price return, and offer index, ETF, stock, fund, future and crypto comparisons on the chart.
- Press Ctrl+K (Cmd+K on macOS) anywhere to open or close the ticker search, and use the Up and Down arrow keys to move through the results.
- Fund issuer websites are now refreshed from GitHub Pages when the app starts, so new issuers arrive without a new release.
- Indexes now show their provider's icon (S&P, Nasdaq, MSCI and others, refreshed from GitHub Pages), or a chart icon when no provider is known.
- How long each kind of market data is kept before it is fetched again can now be set in one file, `caches.toml`.
- The price chart has a Key events switch that marks earnings (including the next expected report), analyst rating changes and stock splits under the chart, with filters by type and a details popup, on every period.
- A holding's page now keeps a slim header with its name, exchange, quote type and price visible as you scroll.
- The price chart has a 1D period, and 1D, 1W, 1M (and YTD in the first six months of the year) now use hourly prices refreshed at your live price refresh rate; longer periods, including the new 3M, use daily prices. Settings has a Default prices series option, from 1D to MAX (MAX by default). This adds a setting to the local database.
- A holding's page now shows its live price (with currency symbol) and day change at the top right, and the chart's current price line follows it. Settings has a Live price refresh option, from 1 to 60 minutes (5 by default). This adds a setting to the local database.
- A holding's page now shows a green Market open or grey Market closed badge beside its title.
- The Profile page now has a Change password box that rejects your current password and your last 3 passwords. This adds a table to the local database. Password fields also show an eye icon to reveal what you typed.
- Choosing a ticker in search now opens its holding page, showing its name, exchange, quote type, ISIN and tax domicile.
- The desktop app now opens on a sign-in screen. You can sign in or create an account, which is kept in a local database in your app data folder.
- A new Profile page, opened from your avatar, lets you change your first name, last name, username and profile picture. This release resets the local account database, so create your account again.
- A new Settings page, opened from your avatar, lets you choose your default currency, transaction type, tax residency and income tax band, or delete your account. This also resets the local account database.
- A new Accounts page, opened from your avatar, lets you create ISA, GIA, SIPP, LISA or JISA accounts with an optional description, vendor and icon. This also resets the local database.
- Click an account to open its page, where you can see its value, profit and loss, and income, edit its details or delete it.
- An account's Holdings section now has an Add Holding button that opens a ticker search; type a ticker or name and press Enter to see matching instruments from Yahoo Finance, each with its company icon and a Stock or ETF badge. Click a result to add it to the account. Repeated searches are answered from a one-day cache kept on your computer.
- An account's Pies section now has an Add Pie button that opens a form for a name, an optional description and an icon, and lists the pies you add. This adds a table to the local database.
- Settings now has a Reset cache button that, after you confirm, deletes the market data stored on your computer.
- Settings now saves your market data provider (Yahoo Finance for now) and the app uses it for all market data.
- A holding's page now shows a News section, between Stats and About, with the newest headlines as tiles; click one to read it, or See all for the full list with filters. Settings lets you choose how many days of news to show (default 30).
- A holding's page now shows its ISIN and where it came from. If none is found you can enter your own, or save it and report it to the community for review; community-found ISINs are downloaded when the app starts, and Settings can refresh them.

### Changed

- Option contracts and money market funds no longer appear in ticker search.
- The list of securities the Screener starts from moved into the `equicast-screener` package; `Listing` and the listings are imported from `equicast_screener` instead of `equicast_market`.
- The library and the command line are now published as two packages, `example-package` and `example-cli`; installing the command line brings in the library.
- The desktop app is now `equicast-desktop` and opens on a new Dashboard page, with a light and a dark theme.

### Fixed

- News no longer fails to load when an article has a very long summary.

## [0.1.2] - 2026-11-11

### Added

- Optional `publisher` setting for the name shown in Add/Remove Programs and the file properties, and an optional `--publisher` for the init script.

### Removed

- The command line (`example-cli`) is no longer part of the project.

### Changed

- The command line and the window install into separate folders (`<publisher>\<name>\CLI` and `\UI`), so uninstalling one no longer affects the other.
- Smaller installers: dev tools and unneeded package metadata are left out.
- Setups are named `<name>-cli-<version>.setup.exe` and `<name>-<version>.setup.exe`.
- The window is shipped only in the UI installer.
- Both installers share one Start Menu folder, with one shortcut per product.
- Installer pages use the brand art, and the build gained a `--sync` option.

### Fixed

- The installer no longer bundles library `.py` files as data.
- Building the installer for a single product now works.

### Removed

- Claude Code configuration and instructions.

## [0.1.1] - 2026-11-08

### Removed

- The command line (`example-cli`) is no longer part of the project.

### Changed

- Updated the `oasdiff` GitHub Action used to check API changes.

## [0.1.0] - 2026-11-01

### Added

- The API, window and installer layers.

### Removed

- The command line (`example-cli`) is no longer part of the project.

### Changed

- Updated `@testing-library/jest-dom` in the window's frontend.
