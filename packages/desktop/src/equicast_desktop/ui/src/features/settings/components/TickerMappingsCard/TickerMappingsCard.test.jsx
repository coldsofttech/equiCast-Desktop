import { StrictMode } from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { TickerMappingsCard } from './TickerMappingsCard.jsx';

const api = vi.hoisted(() => ({
  listTickerMappings: vi.fn(),
  updateTickerMapping: vi.fn(),
  deleteTickerMapping: vi.fn(),
}));
vi.mock('../../../../api/ticker-mappings/index.js', () => api);

const mapping = (id, source_ticker, symbol) => ({
  id,
  source: 'trading212',
  source_ticker,
  isin: 'IE00B3XXRP09',
  symbol,
  currency: 'GBp',
});

function renderCard() {
  return render(
    <StrictMode>
      <TickerMappingsCard user={{ id: 1 }} />
    </StrictMode>,
  );
}

describe('TickerMappingsCard', () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('lists the saved mappings', async () => {
    api.listTickerMappings.mockResolvedValue([mapping(1, 'VUSA', 'VUSA.L')]);
    const { container } = renderCard();

    expect(await screen.findByRole('textbox', { name: 'Symbol for VUSA' })).toHaveValue('VUSA.L');
    expect(screen.getByText('IE00B3XXRP09')).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('says so when there are none, and when a search finds none', async () => {
    api.listTickerMappings.mockResolvedValue([]);
    const user = userEvent.setup();
    renderCard();

    expect(await screen.findByText('No mappings saved yet.')).toBeInTheDocument();
    await user.type(screen.getByRole('searchbox', { name: 'Search mappings' }), 'zz');

    expect(await screen.findByText('No mappings match.')).toBeInTheDocument();
    expect(api.listTickerMappings).toHaveBeenLastCalledWith(1, 'zz');
  });

  it('saves a changed symbol and shows the list again', async () => {
    let rows = [mapping(1, 'VUSA', 'VUSA.L')];
    api.listTickerMappings.mockImplementation(async () => rows);
    api.updateTickerMapping.mockImplementation(async (_user, _id, symbol) => {
      rows = [mapping(1, 'VUSA', symbol)];
    });
    const user = userEvent.setup();
    renderCard();

    const save = await screen.findByRole('button', { name: 'Save VUSA' });
    expect(save).toBeDisabled();
    const input = screen.getByRole('textbox', { name: 'Symbol for VUSA' });
    await user.clear(input);
    await user.type(input, 'VUSA.AS');
    await user.click(save);

    expect(api.updateTickerMapping).toHaveBeenCalledWith(1, 1, 'VUSA.AS');
    expect(await screen.findByRole('textbox', { name: 'Symbol for VUSA' })).toHaveValue('VUSA.AS');
  });

  it('deletes a mapping', async () => {
    let rows = [mapping(1, 'VUSA', 'VUSA.L')];
    api.listTickerMappings.mockImplementation(async () => rows);
    api.deleteTickerMapping.mockImplementation(async () => {
      rows = [];
    });
    const user = userEvent.setup();
    renderCard();

    await user.click(await screen.findByRole('button', { name: 'Delete VUSA' }));

    expect(api.deleteTickerMapping).toHaveBeenCalledWith(1, 1);
    expect(await screen.findByText('No mappings saved yet.')).toBeInTheDocument();
  });

  it('shows a failed call', async () => {
    api.listTickerMappings.mockRejectedValue(new Error('offline'));
    renderCard();

    expect(await screen.findByRole('alert')).toHaveTextContent('offline');
  });

  it('shows a failed change', async () => {
    api.listTickerMappings.mockResolvedValue([mapping(1, 'VUSA', 'VUSA.L')]);
    api.deleteTickerMapping.mockRejectedValue(new Error('mapping not found'));
    const user = userEvent.setup();
    renderCard();

    await user.click(await screen.findByRole('button', { name: 'Delete VUSA' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('mapping not found');
  });
});
