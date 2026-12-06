import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ValueChart } from './ValueChart.jsx';

/** 120 daily points from 2024-01-01 whose value climbs from 100 and whose cost is flat. */
function history(offset = 0) {
  const start = Date.UTC(2024, 0, 1);
  const dates = Array.from({ length: 120 }, (_, i) =>
    new Date(start + i * 86_400_000).toISOString().slice(0, 10),
  );
  const close = dates.map((_, i) => 100 + offset + i);
  return { dates, open: close, high: close, low: close, close, invested: dates.map(() => 90) };
}

const items = [
  { id: '1:2', label: 'Energy', group: 'This account' },
  { id: '9:4', label: 'Bonds', group: 'Other ISA' },
];

function renderChart(props = {}) {
  const loadDaily = vi.fn().mockResolvedValue(history());
  const loadIntraday = vi.fn().mockRejectedValue(new Error('no intraday'));
  const loadCompare = vi.fn().mockResolvedValue(history(50));
  render(
    <ValueChart
      name="Growth"
      noun="pie"
      currency="GBP"
      loadDaily={loadDaily}
      loadIntraday={loadIntraday}
      compareItems={items}
      loadCompare={loadCompare}
      {...props}
    />,
  );
  return { loadDaily, loadIntraday, loadCompare };
}

describe('ValueChart', () => {
  it('shows a loading state, then the value without the cost', async () => {
    renderChart();
    expect(screen.getByRole('status')).toHaveTextContent('Loading chart…');
    expect(await screen.findByRole('img', { name: 'Growth line chart, MAX' })).toBeInTheDocument();
    expect(screen.queryByText(/Current value/)).not.toBeInTheDocument();
    expect(screen.queryByText(/Invested/)).not.toBeInTheDocument();
  });

  it('shows the cost only once Show invested is ticked', async () => {
    const user = userEvent.setup();
    renderChart();
    await screen.findByRole('img');
    expect(screen.getByRole('button', { name: 'Show invested' })).toHaveAttribute(
      'aria-pressed',
      'false',
    );
    await user.click(screen.getByRole('button', { name: 'Show invested' }));
    expect(screen.getAllByText(/Invested/).length).toBeGreaterThan(0);
    await user.click(screen.getByRole('button', { name: 'Show invested' }));
    expect(screen.queryByText(/Invested/)).not.toBeInTheDocument();
  });

  it('says so when no pie matches what was typed', async () => {
    const user = userEvent.setup();
    renderChart();
    await screen.findByRole('img');
    await user.type(screen.getByRole('searchbox'), 'zzz{Enter}');
    expect(screen.getByText(/No matching pies/)).toBeInTheDocument();
  });

  it('starts on the default period, or the full range when the history is shorter', async () => {
    renderChart({ defaultPeriod: '1M' });
    await screen.findByRole('img', { name: 'Growth line chart, 1M' });
    expect(screen.getByRole('button', { name: '1M' })).toHaveAttribute('aria-pressed', 'true');
  });

  it('falls back to the full range for a period the history does not cover', async () => {
    renderChart({ defaultPeriod: '10Y' });
    await screen.findByRole('img', { name: 'Growth line chart, MAX' });
  });

  it('offers only line and area, never candles', async () => {
    renderChart();
    await screen.findByRole('img');
    const modes = screen.getByRole('group', { name: 'Chart type' });
    expect([...modes.querySelectorAll('button')].map((b) => b.textContent)).toEqual([
      'Line',
      'Area',
    ]);
  });

  it('shows a failed call', async () => {
    renderChart({ loadDaily: vi.fn().mockRejectedValue(new Error('Boom')) });
    expect(await screen.findByRole('alert')).toHaveTextContent('Boom');
  });

  it('says so when there is no history', async () => {
    const empty = { dates: [], open: [], high: [], low: [], close: [], invested: [] };
    renderChart({ loadDaily: vi.fn().mockResolvedValue(empty) });
    expect(await screen.findByText('No value history yet.')).toBeInTheDocument();
  });

  it('asks for the intraday bars of the day period', async () => {
    const { loadIntraday } = renderChart();
    await screen.findByRole('img');
    await userEvent.setup().click(screen.getByRole('button', { name: '1D' }));
    expect(loadIntraday).toHaveBeenCalledWith('5m');
  });

  it('compares against another pie as a change since the period began', async () => {
    const user = userEvent.setup();
    const { loadCompare } = renderChart();
    await screen.findByRole('img');
    await user.type(screen.getByRole('searchbox'), 'ener{Enter}');
    expect(screen.queryByRole('button', { name: /Bonds/ })).not.toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /Energy/ }));
    expect(loadCompare).toHaveBeenCalledWith('1:2');
    const stop = await screen.findByRole('button', { name: 'Stop comparing with Energy' });
    await user.click(stop);
    expect(screen.getByRole('group', { name: 'Chart type' })).toBeInTheDocument();
  });

  it('has no accessibility violations', async () => {
    const { container } = render(
      <ValueChart
        name="Growth"
        noun="pie"
        currency="GBP"
        loadDaily={() => Promise.resolve(history())}
        loadIntraday={() => Promise.reject(new Error('no intraday'))}
      />,
    );
    await screen.findByRole('img');
    expect(await axe(container)).toHaveNoViolations();
  });
});
