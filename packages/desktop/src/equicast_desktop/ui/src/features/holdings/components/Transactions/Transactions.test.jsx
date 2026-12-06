import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Transactions } from './Transactions.jsx';

const trade = (id, extra = {}) => ({
  id,
  trade_date: '2024-03-0' + id,
  side: 'BUY',
  quantity: 2,
  price: 100,
  currency: 'USD',
  fx_rate: 0.8,
  cost_price: 80,
  total_value: 160,
  pie_id: 0,
  pie_name: '',
  opening: false,
  balance: 2,
  realised: null,
  edited_at: null,
  original: null,
  ...extra,
});

function mockApi(items, total = items.length) {
  const fetchMock = vi.fn(async (url, options) => {
    const method = options?.method ?? 'GET';
    const ok = (body) => ({ ok: true, status: 200, json: async () => body });
    if (method === 'GET') return ok({ total, items });
    return { ok: true, status: 204, json: async () => null };
  });
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

const renderSection = (props = {}) =>
  render(
    <Transactions
      userId={1}
      accountId={2}
      symbol="AAPL"
      currency="GBP"
      marketCurrency="USD"
      onChanged={vi.fn()}
      {...props}
    />,
  );

afterEach(() => vi.unstubAllGlobals());

describe('Transactions', () => {
  it('lists the trades with their type, rate and prices', async () => {
    mockApi([trade(1), trade(2, { side: 'SELL' })]);
    const { container } = renderSection();
    expect(await screen.findByRole('table', { name: 'Transactions' })).toBeInTheDocument();
    const table = screen.getByRole('table', { name: 'Transactions' });
    expect(within(table).getByText('Buy')).toBeInTheDocument();
    expect(within(table).getByText('Sell')).toBeInTheDocument();
    expect(screen.getAllByText('0.8')).toHaveLength(2);
    expect(await axe(container)).toHaveNoViolations();
  });

  it('shows the balance and the profit a sell realised', async () => {
    mockApi([trade(1, { side: 'SELL', balance: 8, realised: 20 })]);
    renderSection();
    expect(await screen.findByText('8')).toBeInTheDocument();
    expect(screen.getByTitle(/realised by this sell/)).toHaveTextContent('+');
  });

  it('asks for one side and for a column order', async () => {
    const fetchMock = mockApi([trade(1)]);
    renderSection();
    await screen.findByRole('table', { name: 'Transactions' });
    await userEvent.click(screen.getByRole('button', { name: 'Sell' }));
    await waitFor(() => expect(fetchMock.mock.calls.at(-1)[0]).toContain('side=SELL'));
    await userEvent.click(screen.getByRole('button', { name: /^Shares/ }));
    await waitFor(() => expect(fetchMock.mock.calls.at(-1)[0]).toContain('sort=quantity'));
    await userEvent.click(screen.getByRole('button', { name: /^Shares/ }));
    await waitFor(() => expect(fetchMock.mock.calls.at(-1)[0]).toContain('ascending=true'));
  });

  it('says so when there are no trades', async () => {
    mockApi([]);
    renderSection();
    expect(await screen.findByText('No transactions recorded.')).toBeInTheDocument();
  });

  it('pages when there are more than five', async () => {
    const fetchMock = mockApi([trade(1)], 7);
    renderSection();
    await userEvent.click(await screen.findByRole('button', { name: 'Next' }));
    await waitFor(() =>
      expect(fetchMock.mock.calls.some(([url]) => String(url).includes('page=2'))).toBe(true),
    );
  });

  it('deletes a trade after confirming', async () => {
    const fetchMock = mockApi([trade(1)]);
    const onChanged = vi.fn();
    renderSection({ onChanged });
    await userEvent.click(await screen.findByRole('button', { name: /^Delete Buy/ }));
    await userEvent.click(screen.getByRole('button', { name: 'Delete transaction' }));
    await waitFor(() => expect(onChanged).toHaveBeenCalled());
    expect(fetchMock.mock.calls.some(([, options]) => options?.method === 'DELETE')).toBe(true);
  });

  it('adds a trade from the dialog', async () => {
    const fetchMock = mockApi([trade(1)]);
    renderSection();
    await userEvent.click(await screen.findByRole('button', { name: 'Add transaction' }));
    const dialog = within(screen.getByRole('dialog'));
    await userEvent.type(dialog.getByLabelText(/Shares/), '3');
    await userEvent.type(dialog.getByLabelText(/Price per share/), '50');
    await userEvent.click(dialog.getByRole('button', { name: 'Add transaction' }));
    await waitFor(() =>
      expect(fetchMock.mock.calls.some(([, options]) => options?.method === 'POST')).toBe(true),
    );
  });
});
