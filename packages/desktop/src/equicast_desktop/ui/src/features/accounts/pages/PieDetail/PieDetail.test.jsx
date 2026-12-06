import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PieDetail } from './PieDetail.jsx';

const api = vi.hoisted(() => ({
  exportFromPie: vi.fn(),
  getAccount: vi.fn(),
  getInstrument: vi.fn(),
  importIntoPie: vi.fn(),
  listHoldings: vi.fn(),
  listPieHoldings: vi.fn(),
  listPies: vi.fn(),
  replacePieHoldings: vi.fn(),
}));
vi.mock('../../../../api/accounts/index.js', () => api);
vi.mock('../../../../api/instruments/index.js', () => api);
vi.mock('../../components/PieValueChart/PieValueChart.jsx', () => ({
  PieValueChart: () => <p>Value chart</p>,
}));

const pie = { id: 3, name: 'Growth', description: 'Tech', icon: '' };
const accountHolding = {
  ticker: 'AAPL',
  name: 'Apple',
  instrument_type: 'Equity',
  icon_url: null,
  quantity: 4,
};
const inPie = {
  symbol: 'AAPL',
  target_pct: 60,
  quantity: 2,
  average_price: 10,
  price: 20,
  value: 40,
  actual_pct: 80,
  drift_pct: 20,
};
const empty = {
  symbol: 'MSFT',
  target_pct: 40,
  quantity: 0,
  average_price: 0,
  price: null,
  value: 0,
  actual_pct: 0,
  drift_pct: -40,
};

function renderPage({ balancesHidden = false } = {}) {
  return render(
    <MemoryRouter initialEntries={['/accounts/7/pies/3']}>
      <Routes>
        <Route
          path="/accounts/:accountId/pies/:pieId"
          element={<PieDetail user={{ id: 1, currency: 'GBP' }} balancesHidden={balancesHidden} />}
        />
      </Routes>
    </MemoryRouter>,
  );
}

describe('PieDetail', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    vi.stubGlobal(
      'IntersectionObserver',
      class {
        observe() {}
        disconnect() {}
      },
    );
    api.listPies.mockResolvedValue([pie]);
    api.getAccount.mockResolvedValue({ id: 7, name: 'Main ISA' });
    api.listHoldings.mockResolvedValue([accountHolding]);
    api.listPieHoldings.mockResolvedValue([inPie, empty]);
    api.getInstrument.mockRejectedValue(new Error('offline'));
  });

  it('shows the pie with each holding’s target, actual weight and drift', async () => {
    const { container } = renderPage();
    expect(await screen.findByRole('heading', { name: 'Growth' })).toBeInTheDocument();
    expect(api.listPieHoldings).toHaveBeenCalledWith(1, 7, 3);
    expect(screen.getByText('Main ISA')).toBeInTheDocument();
    expect(screen.getByText('80.00% / 60.00%')).toBeInTheDocument();
    expect(screen.getByText('0.00% / 40.00%')).toBeInTheDocument();
    expect(screen.getByText(/^2 shares/)).toBeInTheDocument();
    expect(screen.getAllByText('£40.00').length).toBeGreaterThan(0);
    expect(await axe(container)).toHaveNoViolations();
  });

  it('shows the value chart between the summary and the holdings', async () => {
    renderPage();
    const chart = await screen.findByText('Value chart');
    const holdings = screen.getByRole('heading', { name: 'Holdings' });
    expect(chart.compareDocumentPosition(holdings) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it('shows a dash for a holding with no price, and looks up details the account lacks', async () => {
    api.listPieHoldings.mockResolvedValue([
      { ...inPie, symbol: 'NVDA', value: null, actual_pct: null, drift_pct: null },
    ]);
    api.getInstrument.mockResolvedValue({ name: 'Nvidia', icon_url: null, quote_type: 'Equity' });
    renderPage();
    expect(await screen.findByText('Nvidia')).toBeInTheDocument();
    expect(api.getInstrument).toHaveBeenCalledWith('NVDA');
    expect(screen.getByText('— / 60.00%')).toBeInTheDocument();
  });

  it('masks the figures when balances are hidden', async () => {
    renderPage({ balancesHidden: true });
    await screen.findByRole('heading', { name: 'Growth' });
    expect(screen.queryByText('£40.00')).toBeNull();
    expect(screen.getAllByText('••••••').length).toBeGreaterThan(0);
  });

  it('says so when the pie is empty', async () => {
    api.listPieHoldings.mockResolvedValue([]);
    renderPage();
    expect(await screen.findByText('No holdings yet')).toBeInTheDocument();
  });

  it('shows an error and a way back when the pie cannot be loaded', async () => {
    api.listPies.mockResolvedValue([]);
    renderPage();
    expect(await screen.findByRole('alert')).toHaveTextContent('pie not found');
    expect(screen.getByRole('link', { name: 'Back to account' })).toHaveAttribute(
      'href',
      '/accounts/7',
    );
  });

  it('edits the allocations and shows the saved holdings', async () => {
    const user = userEvent.setup();
    api.replacePieHoldings.mockResolvedValue([{ ...inPie, target_pct: 100 }]);
    renderPage();
    await user.click(await screen.findByRole('button', { name: 'Edit allocations' }));
    const box = screen.getByRole('textbox', { name: 'AAPL allocation in percent' });
    await user.clear(box);
    await user.type(box, '100');
    await user.click(screen.getByRole('button', { name: 'Remove MSFT' }));
    await user.click(screen.getByRole('button', { name: 'Save allocations' }));
    expect(api.replacePieHoldings).toHaveBeenCalledWith(1, 7, 3, [
      { symbol: 'AAPL', target_pct: 100 },
    ]);
    expect(await screen.findByText('80.00% / 100.00%')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Edit allocations' })).toBeInTheDocument();
  });

  it('imports from the account and shows the result', async () => {
    const user = userEvent.setup();
    api.importIntoPie.mockResolvedValue([{ ...inPie, quantity: 3 }]);
    renderPage();
    await user.click(await screen.findByRole('button', { name: 'Import' }));
    expect(await screen.findByRole('button', { name: /AAPL/, pressed: true })).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Import into pie' }));
    expect(api.importIntoPie).toHaveBeenCalledWith(1, 7, 3, { symbol: 'AAPL', percent: 100 });
    expect(await screen.findByText(/^3 shares/)).toBeInTheDocument();
  });

  it('offers only pie holdings with a quantity to export', async () => {
    const user = userEvent.setup();
    api.exportFromPie.mockResolvedValue([empty]);
    renderPage();
    await user.click(await screen.findByRole('button', { name: 'Export' }));
    const holdings = await screen.findByRole('list', { name: 'Holdings' });
    expect(within(holdings).getAllByRole('listitem')).toHaveLength(1);
    await user.click(screen.getByRole('button', { name: 'Export to account' }));
    expect(api.exportFromPie).toHaveBeenCalledWith(1, 7, 3, { symbol: 'AAPL', percent: 100 });
  });

  it('shows an error if the holdings to move cannot be loaded', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByRole('heading', { name: 'Growth' });
    api.listHoldings.mockRejectedValue(new Error('network down'));
    await user.click(screen.getByRole('button', { name: 'Import' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('network down');
  });
});
