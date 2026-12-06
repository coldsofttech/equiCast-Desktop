# equicast-integrations

Readers for the files that bring positions and trades into equiCast: a generic CSV that anyone can
build from a spreadsheet, and the History export from Trading 212. Each reader is pure: it takes
a file and returns the rows it understood, the rows it could not use, and what it skipped. It
needs no network, no database and no account.

## What it does

- **Generic CSV**: one line per holding (`ticker, no_of_shares, average_price`) or one line per
  trade (`date, ticker, type, no_of_shares, price_native`).
- **Trading 212**: buys and sells from the History export. Deposits, dividends, interest and other
  rows are skipped and counted, and splits and other corporate actions are flagged because they
  change a share count the import cannot see.
- **Honest gaps**: a row that cannot be used is reported with its row number and the reason, and
  never stops the rest of the file.

## Install

The integrations are part of the equiCast workspace. From the repository root, `uv sync` installs
them with the rest. To use them from another project in the workspace, add them with
`uv add equicast-integrations`.

It needs Python 3.15 or newer.

## Use it

```python
from equicast_integrations import PROVIDERS

with open("history.csv", "rb") as file:
    result = PROVIDERS["trading212"].parse(file)

print(len(result.rows), "trades;", result.skipped)
```

A new broker is one folder with a reader and one entry in `PROVIDERS`.
