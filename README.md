# python-cornea-ui-public-repo-template

[![CI](https://github.com/coldsofttech/python-cornea-ui-public-repo-template/actions/workflows/ci.yml/badge.svg)](https://github.com/coldsofttech/python-cornea-ui-public-repo-template/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/python-cornea-ui-public-repo-template)](https://pypi.org/project/python-cornea-ui-public-repo-template/)
[![Python versions](https://img.shields.io/pypi/pyversions/python-cornea-ui-public-repo-template)](https://pypi.org/project/python-cornea-ui-public-repo-template/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![License](https://img.shields.io/github/license/coldsofttech/python-cornea-ui-public-repo-template)](LICENSE)
[![Built with Cornea Shell](https://img.shields.io/badge/built%20with-Cornea%20Shell-blue)](https://github.com/coldsofttech/CorneaShell)
[![React](https://img.shields.io/badge/React-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-646CFF?logo=vite&logoColor=white)](https://vite.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![PyInstaller](https://img.shields.io/badge/PyInstaller-installers-blue)](https://pyinstaller.org/)
[![NSIS](https://img.shields.io/badge/NSIS-Windows%20setup-blue)](https://nsis.sourceforge.io/)
[![nfpm](https://img.shields.io/badge/nfpm-deb%20%26%20rpm-blue)](https://nfpm.goreleaser.com/)

A ready-to-use starting point for public Python tools that come with an HTTP API and a desktop window. The window runs a React app on Windows, hosted by [Cornea Shell](https://github.com/coldsofttech/CorneaShell). It also includes automated testing, linting, one-step releases to PyPI, and the community and security files a public repository needs.

## What you get

- ISINs that your market data provider is missing: enter your own on a holding's page, or report it so everyone gets it, with a community list the app downloads on start
- Issuer websites for ETFs and funds, kept up to date from a list the app downloads on start
- A desktop window (Windows) with an example React app that talks to Python, started with `equicast-desktop`
- An HTTP API you can also run on its own, on any system
- A separate typed library, so your logic is reused by the API and the window
- Fast, reproducible setup with [uv](https://docs.astral.sh/uv/)
- Linting, formatting and type checking before every commit and in CI
- Automated tests on Python 3.11 to 3.15 (Ubuntu) and 3.11 (Windows and macOS)
- Publishing to PyPI when you create a GitHub release, with no stored tokens
- Contribution, conduct, support and security-reporting guidelines
- Issue forms, a pull request template and automated dependency updates

## Getting started

1. Click **Use this template** on GitHub and create your new repository.
2. Run the **Init** workflow from the Actions tab, giving it a short lowercase name (for example `acme`) and a display title, and merge the pull request it opens. This fills in your owner and repository name and renames the example packages and commands to yours. See the [development guide](docs/development.md).
3. Set the publisher name shown in Add/Remove Programs and the file properties with `publisher` under `[tool.installer]` in the root `pyproject.toml` (the first author is used if you leave it out). Then replace the example React app, API routes, window action and icon with your own, and the placeholder installer icon and wizard images in `brand/`.
4. Add your contact details in `CODE_OF_CONDUCT.md`, delete `.github/workflows/init.yml`, and replace this description.
5. Apply the repository protections by following the [setup guide](docs/repo-setup.md). Before your first release, work through the checklist in the [releasing guide](docs/releasing.md).
6. Install dependencies and commit checks:

   ```bash
   uv sync
   uv run pre-commit install --hook-type pre-commit --hook-type post-commit
   ```

## Installation

The Python package is the core library. Requires Python 3.11 or newer. The recommended way to install a tool is in its own isolated environment:

```bash
uv tool install python-cornea-ui-public-repo-template
```

Or with pipx:

```bash
pipx install python-cornea-ui-public-repo-template
```

For the desktop window, use the Windows installer. The API and the window are not part of the Python package. Or use a ready-made installer from the [releases page](https://github.com/coldsofttech/python-cornea-ui-public-repo-template/releases), where each file has a checksum in `SHA256SUMS.txt`:

- **Windows:** the setup program installs for you or for everyone, and can add the command to your PATH. winget and Scoop are available once the maintainer enables them.
- **Linux:** a `.deb` (Debian, Ubuntu) or `.rpm` (Fedora) package.
- **macOS:** Homebrew, once the maintainer enables it.

See the [releasing guide](docs/releasing.md) for the install commands of each.

The window needs Windows 10 or 11 with the Microsoft Edge WebView2 runtime, which is already installed on current versions. You do not need Node to use the installed tool.

## Usage

```console
$ equicast-desktop
```

The window starts on a sign-in screen. You can sign in or create an account; accounts are saved in `%LOCALAPPDATA%\ColdSoft Technologies\equiCast\equiCast.db` and you sign in with it on every launch. With one or two accounts, sign-in shows a tile for each; click yours and enter your password. With three or more, you type your username instead.

When you create an account you also pick and answer three security questions, one from each of three sets. If you forget your password, choose **Forgot password?** on the sign-in screen, answer them (capital letters don't matter, but spelling and punctuation do) and set a new password. After five wrong attempts, resetting is locked for five minutes. You can change the questions any time in **Profile**, and an account without them is asked to set them the next time you sign in.

Click your avatar and choose **Profile** to change your first name, last name, username and profile picture, or to change your password; the picture then shows on your avatar. Choose **Settings** to pick your default currency (GBP, USD, EUR or INR), transaction type (average cost or per-transaction), tax residency (UK) and income tax band (basic 20%, higher 40% or additional 45%), and how many days of news a holding shows (7, 14, 30, 60 or 90), how often a holding's live price refreshes (every 1 to 60 minutes, 5 by default), to **Reset cache** (after confirming, this deletes the market data stored on your computer and it is downloaded again when needed), or to delete your account after confirming your password. Updating from an earlier version resets the account database, so create your account again.

Choose **Accounts** to create an ISA, GIA, SIPP, LISA or JISA account. Give it a name (unique among your accounts) and, if you like, a description, vendor and icon. Click an account to open its page with its value, profit and loss, and income. Use **Edit** to change its details, or **Delete account** to remove it after confirming. In the account's **Holdings** section, click **Add Holding** to search for a ticker or company name (for example `AAPL`) and press Enter to see matches from Yahoo Finance. Click a result to add it to the account's Holdings. Searching needs an internet connection, and Yahoo data is unofficial and may be delayed.

To load positions you already hold, click **Import holdings** in the account's **Holdings** section, or use **Import positions** in **Settings** and pick the account. Choose a CSV with the columns `ticker`, `no_of_shares` and `average_price` (**Download a template** gives you one), check the positions it would create or extend, untick any you do not want, and click **Import**. A ticker you already hold keeps its shares and gains the file's at a combined average price. You can also import a file of individual trades with the columns `date`, `ticker`, `type` (`BUY` or `SELL`), `no_of_shares` and `price_native` (optional `external_id`, `currency`, `fx_rate`, `sdrt`, `fx_fee`): equicast replays them in date order, lists any sell larger than what you held on that date, and skips trades you already imported from another file. A trade's price is multiplied by its `fx_rate` and a buy's `sdrt` and `fx_fee` are added to its cost, so the average price is in your default currency; prices in pence (`GBp`) are read as pounds, and a trade in another currency with no `fx_rate` is converted at the exchange rate on its trade date (the review shows the original price, the rate and the converted average price). A positions file's `average_price` is taken as already in your default currency. Rows that cannot be used are listed and skipped, and the same file cannot be imported into an account twice. If you import only some of a file's tickers, you can import the same file again later for the rest: the review lists the tickers already imported from it and leaves them out. If your **Transaction type** in Settings is *per transaction*, a file of positions cannot be imported (import trades instead, or switch to *average cost*, which you can only do while no account or pie holds any shares); if it is *average cost*, trades are folded into one position per holding and the review says so.

You can also import your Trading 212 history: in Trading 212 choose **Settings, History, Export** with orders included, then pick the file the same way. Your buys and sells are brought in, and deposits, dividends, interest and similar rows are listed under **Not trades**. Each Trading 212 ticker is matched to a market symbol, found by its ISIN or guessed from its currency, and the review shows where each came from. Correct a wrong one or fill in a missing one by typing a symbol and pressing Enter to search; the review updates its positions and trades as soon as you pick one; an instrument with no symbol is left out and the rest are imported. Your choices are remembered for the next import and can be changed or deleted in **Settings, Ticker mappings**, which never changes holdings you already imported. If your file has a stock split or similar, the review warns you, because equicast does not apply it. You can import one export per year; a trade that appears in two of them is only counted once, and importing the oldest first keeps the average price right.

The account page works like a pie's, across its direct holdings and all its pies together: today's change in the header, a summary row with highlights (how many pies and direct holdings, best and worst holding and pie, largest weight, realised and unrealised profit), a value chart you can **Compare against another account** as percentage change, and, beneath the pies and holdings, sector, asset and market cap allocation, a CAGR card and a Holdings heatmap.

In the account's **Pies** section, click **Add Pie** to create a named slice of the account. Click a pie to open it. **Edit allocations** lets you add any ticker, remove one and type each holding's target percentage (up to 2 decimals); a live total shows how much is left to allocate, and **Save allocations** only turns on when the total is exactly 100%. **Auto-rebalance** can scale your numbers to 100% (Proportional), give every holding the same share (Equal split), or copy the current actual weights (Match actuals, once something has a value); it only fills the boxes in, so nothing changes until you save. Each pie holding has its own quantity, and the pie shows its target, actual share and drift. **Import** moves a percentage of an account holding into the pie, and **Export** moves it back; targets never change when you move, and a ticker newly imported starts at 0% until you give it a target. A holding that still has a quantity can't be removed, and a pie can only be deleted once none of its holdings has a quantity. Pie values use the latest market price, so they need an internet connection. The pie's header mirrors a stock's: it shows how many holdings the pie has, today's change since the previous close, and a summary row of value, invested, holdings, today, profit or loss and income, with the best and worst holding, the largest weight and your realised and unrealised profit beneath it. Between the summary cards and the holdings, a chart shows how the pie's value has moved against what you invested (the dashed blue line), with the same periods as a stock's chart: **1D** and the short periods refresh on the live refresh interval in Settings. Choose **Line** or **Area**, or **Compare against another pie** (those in the same account are listed first) to see both as percentage change since the period began. It is rebuilt from the pie's trades, so shares moved in from the account or opening balances count from the pie's first trade. Beneath the holdings, a **Sector allocation** card shows how much of the pie's value sits in each sector as bars, largest first; click a sector to see its industries, and holdings with no known sector are grouped as *Other*. Below it, **Asset allocation** (stocks, ETFs, funds, crypto and so on) and **Market cap allocation** (mega, large, mid, small and micro cap, with funds counted by their net assets) sit side by side, each showing its share of the pie's value. At the bottom, a **CAGR** card shows the pie's yearly growth over the last 1, 2, 3, 5 and 10 years (those with enough history), blending each holding's own price growth by its current value, so it reflects how the holdings performed rather than when you bought them. Under it, a **Holdings heatmap** draws each holding as a tile whose size is its share of the pie's value and whose colour is its total return since you bought it (greener for gains, redder for losses); small holdings under 2% are grouped as *Other*, and hovering a tile shows its details.

Press **Ctrl+K** (**Cmd+K** on macOS) anywhere in the app to open the ticker search from the bottom bar; press it again or Esc to close it. Use the Up and Down arrow keys to move through the results and Enter to pick one. The same keys work in the chart's compare box.

Choose the funnel icon in the bottom bar, or press **Ctrl+Shift+K** (**Cmd+Shift+K** on macOS), to open the **Screener**; pressing it again on the Screener moves you to the ticker box. Pick a type (stocks, ETFs, funds, indexes, currencies, futures or crypto), then a preset such as Top movers or High dividend, or set your own filters: region, exchange, sector, industry, size, price, day change, P/E, dividend yield and beta (the Low volatility chip picks beta 0.8 or less); ETFs also have growth, fund family, fund age (how long ago it launched) and expense ratio, and chips such as Low cost and Large funds (for stocks, sector and industry fill in gradually over the first few refreshes). Results update as you change a filter; click a column heading to sort, remove a filter by clicking its chip, and click a result to open it. The Screener works from prices and figures kept on your computer, so it is fast and works offline. They are refreshed in the background (once on the first start of each day by default; choose Daily, Weekly or Only when I ask in the gear panel beside the title, where you can also refresh now, reset your Screener data (click **Reset cache** twice to confirm; it downloads again for your scope) and set how many requests run at once; each user has their own). The first refresh downloads prices for everything and takes a few minutes. Looking up each security's website, growth and chart takes much longer, so the gear beside the title lets you choose which securities get them: pick by type, region, exchange, sector, industry or your own list of tickers (or choose Everything), and the panel shows how many that is and about how long the download takes. **Growth (years)** in the same panel (1 to 10, default 1) sets how many years back growth and price charts reach; a longer period downloads more history, and a shorter one just trims what is kept. You start with the largest securities of your country, and the list shows only the securities in your scope; tick **Show all** above the results to also list the rest, which have a price and day change only. Your choice is remembered. Data comes from Yahoo Finance and may be delayed. If you cannot find a ticker, search for it and choose **Request this ticker on GitHub**.

On a stock or fund you own, the **Owned shares** section (between Dividends and About) lists every account and pie that holds it: shares, average price in the market's currency and in yours, what you invested, its value and your profit or loss, with a total row when it is held in more than one place. It shows the account chosen at the top, and **See all accounts** lists every one. Click a heading to sort. The bin icon removes the holding and all its transactions from that account after you confirm; a holding inside a pie is removed from the pie's allocations instead.

Below About, the **Transactions** section lists the buys and sells of the account chosen at the top, newest first and five at a time (use **Previous** and **Next** for more). **All**, **Buy** and **Sell** buttons above the table filter it, and clicking a column heading sorts by it. Each row shows its date, whether it was a buy or a sell, the shares, the price in the market's currency, the exchange rate when that currency differs from yours, the price in your currency and the total value, plus a **Balance** column with the shares you held after that trade and, under a sell's value, the profit or loss it realised (against your average cost at the time). Pencil and bin icons edit or delete a trade, and **Add transaction** records a new one; shares and average price update to match. A holding with no recorded trades shows its position as one opening buy. Edited trades are marked, and hovering the mark shows what they were; a deleted trade is kept out of sight for your records, and a change that would sell shares you did not own on that date is refused. A pie's page and an account's page show the same **Transactions** section beneath their Holdings heatmap, covering every holding in the pie (or in the account and its pies) with an extra **Holding** column; **Add transaction** there searches for the holding it is for, which can be one you do not hold yet (and, on an account, asks which pie, if any).

Futures (for example `GC=F` for gold) have their own page with the price chart, news, CAGR and stats; key events, buy/sell rating and dividends are left out because they don't apply. Anything without a provider icon shows a chart icon, and futures show a gold, oil or grain icon by commodity.

Currency pairs (for example `EURUSD=X`) have their own page with the price chart, news, rate change (CAGR) and stats; key events, buy/sell rating and dividends are left out because they don't apply. They show an exchange-arrows icon, and can be compared with other currencies, indexes, futures, ETFs and crypto.

Cryptocurrencies (for example `BTC-USD`) have their own page with the price chart, news, CAGR and a stats card limited to market cap and risk; key events, buy/sell rating and dividends are left out because they don't apply. They show a coin icon, and can be compared with other crypto, stocks, ETFs, futures, indexes and currencies.

equiCast keeps a log of problems in `%LOCALAPPDATA%\ColdSoft Technologies\equiCast\logs`, one file per part of the app (`api.log` also holds the window's own problems). Each file is capped at 10 MB and keeps four older copies. In **App settings**, the **Logs** card sets how much is written (warnings and errors only by default, or more detail for troubleshooting; it applies at once) and can delete the logs after confirming. See [Logging](docs/logging.md) for details.

`equicast-desktop` opens the app window. `equicast-desktop --no-window` prints an address you can open in a browser instead. On other systems it explains that the window needs Windows; the API works everywhere.

See the [API guide](docs/api.md) to run the API on its own.

> After renaming the commands, update the examples above. Once you have written your tool's real behavior, replace this example with a short walkthrough.

## Development

```bash
git clone https://github.com/coldsofttech/python-cornea-ui-public-repo-template.git
cd python-cornea-ui-public-repo-template
uv sync
npm ci --prefix packages/desktop/src/equicast_desktop/ui
npm run build --prefix packages/desktop/src/equicast_desktop/ui
uv run python -m equicast_desktop
```

See the [development guide](docs/development.md) for testing, hot reload, linting and releasing.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Please report security issues privately as described in [SECURITY.md](SECURITY.md).

## License

Released under the [MIT License](LICENSE).
