import { StrictMode } from 'react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ImportReview } from './ImportReview.jsx';

const accounts = vi.hoisted(() => ({ commitImport: vi.fn() }));
vi.mock('../../../../api/accounts/index.js', () => accounts);
const instruments = vi.hoisted(() => ({
  getInstrument: vi.fn(),
  getStats: vi.fn(),
  searchMarket: vi.fn(),
}));
vi.mock('../../../../api/instruments/instruments.js', () => instruments);

const trade = (row_number, trade_date, side) => ({
  row_number,
  trade_date,
  ticker: 'AAPL',
  side,
  no_of_shares: 4,
  price: 150,
  currency: null,
});

const preview = {
  import_id: 'abc',
  kind: 'trades',
  positions: [
    {
      ticker: 'AAPL',
      add_quantity: 6,
      add_average_price: 100,
      quantity: 6,
      average_price: 100,
      existing: false,
    },
  ],
  trades: [trade(2, '2024-01-01', 'BUY')],
  duplicates: [trade(3, '2024-02-01', 'SELL')],
  invalid_rows: [
    { row_number: 4, ticker: 'MSFT', reason: 'sells 1 but only 0 held on 2024-03-01' },
  ],
};

function renderReview(shown = preview) {
  return render(
    <StrictMode>
      <MemoryRouter
        initialEntries={[{ pathname: '/import/review', state: { preview: shown, accountId: 1 } }]}
      >
        <ImportReview user={{ id: 1 }} />
      </MemoryRouter>
    </StrictMode>,
  );
}

describe('ImportReview with trades', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    instruments.getInstrument.mockResolvedValue({});
    instruments.getStats.mockResolvedValue({});
  });

  it('lists the trades to add, the ones already imported and the rejected sells', async () => {
    const { container } = renderReview();
    const user = userEvent.setup();

    expect(await screen.findByText(/replayed in date order/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /Trades to add/ }));
    expect(screen.getByRole('table', { name: 'Trades to add' })).toHaveTextContent('2024-01-01');
    await user.click(screen.getByRole('button', { name: /Already imported/ }));
    expect(screen.getByRole('table', { name: 'Already imported' })).toHaveTextContent('Sell');
    expect(screen.getByText(/only 0 held/)).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });
});

const instrument = (source_ticker, symbol, match, extra = {}) => ({
  source_ticker,
  isin: null,
  currency: 'USD',
  symbol,
  match,
  candidates: [],
  rows: 2,
  ...extra,
});

const found = [
  { symbol: 'VUSA.AS', exchange: 'AMS', name: 'Vanguard S&P 500', quote_type: 'ETF' },
  { symbol: 'VUSA.DE', exchange: 'GER', name: 'Vanguard S&P 500', quote_type: 'ETF' },
];

const t212 = {
  ...preview,
  source: 'trading212',
  positions: [{ ...preview.positions[0], ticker: 'AAPL' }],
  instruments: [
    instrument('AAPL', 'AAPL', 'isin'),
    instrument('VUSA', null, 'none', { isin: 'IE00B3XXRP09', candidates: ['VUSA.L', 'VUSA.AS'] }),
  ],
  skipped: { Deposit: 2, 'Stock split open': 1 },
  corporate_actions: [{ row_number: 9, ticker: 'AAPL', action: 'Stock split open' }],
};

describe('ImportReview with a Trading 212 file', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    instruments.getInstrument.mockResolvedValue({});
    instruments.getStats.mockResolvedValue({});
    accounts.commitImport.mockResolvedValue({});
  });

  it('shows the instruments, the rows that are not trades and the corporate actions', async () => {
    const { container } = renderReview(t212);
    const user = userEvent.setup();

    expect(await screen.findByRole('table', { name: 'Instruments' })).toHaveTextContent(
      'Not found',
    );
    expect(screen.getByRole('textbox', { name: 'Symbol for AAPL' })).toHaveValue('AAPL');
    expect(screen.getByRole('status')).toHaveTextContent(
      /corporate action.*AAPL.*Stock split open/,
    );
    await user.click(screen.getByRole('button', { name: /Not trades/ }));
    expect(screen.getByRole('table', { name: 'Rows that are not trades' })).toHaveTextContent(
      'Deposit',
    );
    expect(await axe(container)).toHaveNoViolations();
  });

  it('imports an unmatched instrument once it has a symbol', async () => {
    renderReview(t212);
    instruments.searchMarket.mockResolvedValue(found);
    const user = userEvent.setup();
    const button = await screen.findByRole('button', { name: 'Import 1 position' });

    await user.type(screen.getByRole('textbox', { name: 'Symbol for VUSA' }), '{Enter}');
    await user.click(await screen.findByRole('button', { name: /VUSA\.AS/ }));
    expect(screen.getByRole('button', { name: 'Import 2 positions' })).toBe(button);
    await user.click(button);

    expect(accounts.commitImport).toHaveBeenCalledWith(1, 'abc', null, { VUSA: 'VUSA.AS' });
  });

  it('sends only the ticked symbols when one was changed', async () => {
    renderReview({
      ...t212,
      positions: [
        { ...t212.positions[0], ticker: 'AAPL' },
        { ...t212.positions[0], ticker: 'MSFT' },
      ],
      instruments: [instrument('AAPL', 'AAPL', 'saved'), instrument('MSFT', 'MSFT', 'ticker')],
    });
    const user = userEvent.setup();

    await user.click(await screen.findByRole('checkbox', { name: 'Import MSFT' }));
    const symbol = screen.getByRole('textbox', { name: 'Symbol for AAPL' });
    await user.clear(symbol);
    await user.type(symbol, 'aapl.mx');
    await user.click(screen.getByRole('button', { name: 'Import 1 position' }));

    expect(accounts.commitImport).toHaveBeenCalledWith(1, 'abc', ['AAPL.MX'], { AAPL: 'AAPL.MX' });
  });

  it('finds matches in the market', async () => {
    instruments.searchMarket.mockResolvedValue(found);
    renderReview(t212);
    const user = userEvent.setup();

    await user.type(await screen.findByRole('textbox', { name: 'Symbol for VUSA' }), '{Enter}');

    // An empty box searches for the ISIN.
    expect(instruments.searchMarket).toHaveBeenCalledWith('IE00B3XXRP09');
    expect(await screen.findByRole('list', { name: /Matches for/ })).toHaveTextContent('VUSA.DE');
  });

  it('shows a failed search', async () => {
    instruments.searchMarket.mockRejectedValue(new Error('offline'));
    renderReview(t212);
    const user = userEvent.setup();

    await user.type(await screen.findByRole('textbox', { name: 'Symbol for VUSA' }), '{Enter}');

    expect(await screen.findByRole('alert')).toHaveTextContent('offline');
  });

  it('shows what the file will do in this account', async () => {
    renderReview({
      ...t212,
      notes: ['Your transaction type is average cost, so trades are folded.'],
    });

    expect(await screen.findByRole('note')).toHaveTextContent(
      'Your transaction type is average cost',
    );
  });

  it('hides the instruments of a file that is already market symbols', async () => {
    renderReview({
      ...preview,
      source: 'trades',
      instruments: [instrument('AAPL', 'AAPL', 'ticker')],
    });

    await screen.findByText(/replayed in date order/);
    expect(screen.queryByRole('button', { name: /Instruments/ })).not.toBeInTheDocument();
  });
});
