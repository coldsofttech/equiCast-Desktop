import { StrictMode } from 'react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { AccountDetail } from './AccountDetail.jsx';

const api = vi.hoisted(() => ({
  createHolding: vi.fn(),
  createPie: vi.fn(),
  getAccount: vi.fn(),
  listHoldings: vi.fn(),
  listPies: vi.fn(),
  previewImport: vi.fn(),
  commitImport: vi.fn(),
  removeAccount: vi.fn(),
  updateAccount: vi.fn(),
  useAccountTypes: () => [{ code: 'ISA', name: 'Individual Savings Account' }],
}));
vi.mock('../../../../api/accounts/index.js', () => api);

// The search fetches its own data and has its own tests; stand in a single result.
vi.mock('../../../../shared/components/HoldingSearch/HoldingSearch.jsx', () => ({
  /** @param {{ onSelect: (item: object) => void }} props */
  HoldingSearch: ({ onSelect }) => (
    <button
      type="button"
      onClick={() =>
        onSelect({
          symbol: 'VWRL.L',
          name: 'Vanguard FTSE All-World',
          exchange: 'LSE',
          instrument_type: 'ETF',
          website: 'https://vanguard.example',
        })
      }
    >
      Pick VWRL
    </button>
  ),
}));

const account = {
  id: 7,
  name: 'Main ISA',
  description: 'Long term',
  icon: '',
  account_type: 'ISA',
  vendor: 'Vanguard',
};
const holding = {
  id: 1,
  ticker: 'VWRL.L',
  name: 'Vanguard FTSE All-World',
  instrument_type: 'ETF',
  icon_url: null,
  quantity: 2,
  average_price: 100,
};
const pie = { id: 3, name: 'Growth', description: 'Tech', icon: '' };

function renderPage({ balancesHidden = false } = {}) {
  return render(
    <StrictMode>
      <MemoryRouter initialEntries={['/accounts/7']}>
        <Routes>
          <Route
            path="/accounts/:accountId"
            element={
              <AccountDetail user={{ id: 1, currency: 'GBP' }} balancesHidden={balancesHidden} />
            }
          />
          <Route path="/accounts" element={<h1>Accounts list</h1>} />
        </Routes>
      </MemoryRouter>
    </StrictMode>,
  );
}

/** Opens the delete confirmation and presses its Delete account button. */
async function confirmDelete() {
  const user = userEvent.setup();
  await screen.findByRole('heading', { name: 'Main ISA' });
  await user.click(screen.getByRole('button', { name: 'Delete account' }));
  const drawer = /** @type {HTMLElement} */ (
    screen.getByText(/permanently delete/).closest('.spotlight-confirm')
  );
  await user.click(within(drawer).getByRole('button', { name: 'Delete account' }));
}

describe('AccountDetail', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'IntersectionObserver',
      class {
        observe() {}
        disconnect() {}
      },
    );
    vi.resetAllMocks();
    api.getAccount.mockResolvedValue(account);
    api.listHoldings.mockResolvedValue([holding]);
    api.listPies.mockResolvedValue([pie]);
  });

  it('shows the account with its pies and holdings', async () => {
    const { container } = renderPage();
    expect(await screen.findByRole('heading', { name: 'Main ISA' })).toBeInTheDocument();
    expect(api.getAccount).toHaveBeenCalledWith(1, 7);
    expect(screen.getByText('Vanguard')).toBeInTheDocument();
    expect(screen.getByText('Long term')).toBeInTheDocument();
    expect(screen.getByText('Growth')).toBeInTheDocument();
    expect(screen.getByText('VWRL.L')).toBeInTheDocument();
    expect(screen.getByText('2 shares')).toBeInTheDocument();
    expect(screen.getByText('£200.00')).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('shows empty states when there are no pies or holdings', async () => {
    api.listHoldings.mockResolvedValue([]);
    api.listPies.mockResolvedValue([]);
    renderPage();
    expect(await screen.findByText('No pies yet')).toBeInTheDocument();
    expect(screen.getByText('No direct holdings')).toBeInTheDocument();
  });

  it('hides the balances when asked', async () => {
    renderPage({ balancesHidden: true });
    await screen.findByRole('heading', { name: 'Main ISA' });
    expect(screen.queryByText('£200.00')).not.toBeInTheDocument();
    expect(screen.getAllByText('••••••').length).toBeGreaterThan(0);
  });

  it('shows a failed load with a way back', async () => {
    api.getAccount.mockRejectedValue(new Error('Account not found'));
    renderPage();
    expect(await screen.findByRole('alert')).toHaveTextContent('Account not found');
    expect(screen.getByRole('link', { name: 'Back to accounts' })).toHaveAttribute(
      'href',
      '/accounts',
    );
  });

  it('saves edits to the account', async () => {
    const user = userEvent.setup();
    api.updateAccount.mockResolvedValue({ ...account, name: 'Renamed ISA' });
    renderPage();
    await screen.findByRole('heading', { name: 'Main ISA' });
    await user.click(screen.getByRole('button', { name: 'Edit account' }));
    const name = screen.getByRole('textbox', { name: /Name/ });
    await user.clear(name);
    await user.type(name, 'Renamed ISA');
    await user.click(screen.getByRole('button', { name: 'Save changes' }));
    expect(await screen.findByRole('heading', { name: 'Renamed ISA' })).toBeInTheDocument();
    expect(api.updateAccount).toHaveBeenCalledWith(
      1,
      7,
      expect.objectContaining({ name: 'Renamed ISA' }),
    );
    expect(screen.queryByRole('textbox', { name: /Name/ })).not.toBeInTheDocument();
  });

  it('adds a pie', async () => {
    const user = userEvent.setup();
    api.createPie.mockResolvedValue({ id: 4, name: 'Income', description: '', icon: '' });
    renderPage();
    await screen.findByRole('heading', { name: 'Main ISA' });
    await user.click(screen.getByRole('button', { name: 'Add Pie' }));
    await user.type(screen.getByRole('textbox', { name: /Name/ }), 'Income');
    await user.click(screen.getByRole('button', { name: 'Add pie' }));
    expect(await screen.findByText('Income')).toBeInTheDocument();
    expect(api.createPie).toHaveBeenCalledWith(1, 7, {
      name: 'Income',
      description: '',
      icon: null,
    });
  });

  it('adds a holding picked from the search', async () => {
    const user = userEvent.setup();
    api.listHoldings.mockResolvedValue([]);
    api.createHolding.mockResolvedValue(holding);
    renderPage();
    await screen.findByRole('heading', { name: 'Main ISA' });
    await user.click(screen.getByRole('button', { name: 'Add Holding' }));
    await user.click(screen.getByRole('button', { name: 'Pick VWRL' }));
    expect(await screen.findByText('2 shares')).toBeInTheDocument();
    expect(api.createHolding).toHaveBeenCalledWith(1, 7, {
      ticker: 'VWRL.L',
      name: 'Vanguard FTSE All-World',
      exchange: 'LSE',
      instrument_type: 'ETF',
      website: 'https://vanguard.example',
    });
  });

  it('deletes the account after confirming and returns to the list', async () => {
    api.removeAccount.mockResolvedValue(undefined);
    renderPage();
    await confirmDelete();
    expect(api.removeAccount).toHaveBeenCalledWith(1, 7);
    expect(await screen.findByRole('heading', { name: 'Accounts list' })).toBeInTheDocument();
  });

  it('shows a failed delete and keeps the account', async () => {
    api.removeAccount.mockRejectedValue(new Error('Cannot delete'));
    renderPage();
    await confirmDelete();
    expect(await screen.findByRole('alert')).toHaveTextContent('Cannot delete');
    expect(screen.getByRole('heading', { name: 'Main ISA' })).toBeInTheDocument();
  });
});
