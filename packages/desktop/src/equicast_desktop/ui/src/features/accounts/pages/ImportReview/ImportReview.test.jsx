import { StrictMode } from 'react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ImportReview } from './ImportReview.jsx';

const accounts = vi.hoisted(() => ({ commitImport: vi.fn() }));
vi.mock('../../../../api/accounts/index.js', () => accounts);
const instruments = vi.hoisted(() => ({ getInstrument: vi.fn(), getStats: vi.fn() }));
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
  invalid_rows: [{ row_number: 4, ticker: 'MSFT', reason: 'sells 1 but only 0 held on 2024-03-01' }],
};

function renderReview() {
  return render(
    <StrictMode>
      <MemoryRouter initialEntries={[{ pathname: '/import/review', state: { preview, accountId: 1 } }]}>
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
