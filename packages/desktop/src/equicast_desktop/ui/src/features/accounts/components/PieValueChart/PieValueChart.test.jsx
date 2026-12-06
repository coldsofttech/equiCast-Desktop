import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render } from '@testing-library/react';
import { PieValueChart } from './PieValueChart.jsx';

const api = vi.hoisted(() => ({
  getPieValueHistory: vi.fn(),
  getPieValueIntraday: vi.fn(),
  listAccounts: vi.fn(),
  listPies: vi.fn(),
}));
const chart = vi.hoisted(() => vi.fn(() => null));
vi.mock('../../../../api/accounts/index.js', () => api);
vi.mock('../../../../charts/value/ValueChart.jsx', () => ({ ValueChart: chart }));

describe('PieValueChart', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    chart.mockReturnValue(null);
    api.listAccounts.mockResolvedValue([
      { id: 7, name: 'ISA' },
      { id: 8, name: 'SIPP' },
    ]);
    api.listPies.mockImplementation((_user, account) =>
      Promise.resolve(
        account === 7
          ? [
              { id: 3, name: 'Growth' },
              { id: 4, name: 'Income', icon: 'bs:BsBank' },
            ]
          : [{ id: 5, name: 'Bonds' }],
      ),
    );
  });

  const user = { id: 1, currency: 'GBP', live_refresh_minutes: 10, default_period: '1Y' };

  it('offers the other pies, this account first, and leaves out this one', async () => {
    render(<PieValueChart user={user} accountId={7} pieId={3} pieName="Growth" />);
    await vi.waitFor(() => {
      expect(chart.mock.calls.at(-1)?.[0].compareItems).toEqual([
        { id: '7:4', label: 'Income', icon: 'bs:BsBank', group: 'This account' },
        { id: '8:5', label: 'Bonds', icon: null, group: 'SIPP' },
      ]);
    });
    expect(chart.mock.calls.at(-1)?.[0]).toMatchObject({
      name: 'Growth',
      currency: 'GBP',
      refreshMinutes: 10,
      defaultPeriod: '1Y',
    });
  });

  it('loads this pie and the compared one from their own accounts', () => {
    render(<PieValueChart user={user} accountId={7} pieId={3} pieName="Growth" />);
    const props = chart.mock.calls.at(-1)?.[0];
    props.loadDaily();
    props.loadIntraday('5m');
    props.loadCompare('8:5');
    expect(api.getPieValueHistory).toHaveBeenCalledWith(1, 7, 3);
    expect(api.getPieValueIntraday).toHaveBeenCalledWith(1, 7, 3, '5m');
    expect(api.getPieValueHistory).toHaveBeenCalledWith(1, 8, 5);
  });

  it('offers no comparison when the other pies cannot be listed', async () => {
    api.listAccounts.mockRejectedValue(new Error('down'));
    render(<PieValueChart user={user} accountId={7} pieId={3} pieName="Growth" />);
    await vi.waitFor(() => expect(api.listAccounts).toHaveBeenCalled());
    expect(chart.mock.calls.at(-1)?.[0].compareItems).toEqual([]);
  });
});
