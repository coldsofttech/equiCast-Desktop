import { StrictMode } from 'react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ImportCard } from './ImportCard.jsx';

const api = vi.hoisted(() => ({
  listAccounts: vi.fn(),
  previewImport: vi.fn(),
  commitImport: vi.fn(),
}));
vi.mock('../../../../api/accounts/index.js', () => api);

function renderCard() {
  return render(
    <StrictMode>
      <MemoryRouter>
        <ImportCard user={{ id: 1 }} />
      </MemoryRouter>
    </StrictMode>,
  );
}

describe('ImportCard', () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('asks for an account first when there are none', async () => {
    api.listAccounts.mockResolvedValue([]);
    const { container } = renderCard();

    expect(await screen.findByText(/Add an account first/)).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('opens the import for the chosen account', async () => {
    api.listAccounts.mockResolvedValue([
      { id: 5, name: 'ISA' },
      { id: 6, name: 'GIA' },
    ]);
    api.previewImport.mockResolvedValue({
      import_id: 'x',
      positions: [],
      invalid_rows: [],
    });
    const user = userEvent.setup();
    const { container } = renderCard();

    const select = await screen.findByRole('combobox', { name: 'Account' });
    expect(select).toHaveValue('5');
    // The drawer's own markup is covered by its tests, so check the card before it opens.
    expect(await axe(container)).toHaveNoViolations();
    await user.selectOptions(select, 'GIA');
    await user.click(screen.getByRole('button', { name: 'Import…' }));
    await user.upload(
      await screen.findByLabelText('CSV file'),
      new File(['ticker,no_of_shares,average_price\n'], 'in.csv'),
    );

    expect(api.previewImport).toHaveBeenCalledWith(1, 6, expect.any(Object));
  });

  it('stays quiet when the accounts cannot be loaded', async () => {
    api.listAccounts.mockRejectedValue(new Error('down'));
    renderCard();

    expect(await screen.findByText(/Add an account first/)).toBeInTheDocument();
  });
});
