import { StrictMode } from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ImportWizard } from './ImportWizard.jsx';

const api = vi.hoisted(() => ({ previewImport: vi.fn(), commitImport: vi.fn() }));
vi.mock('../../../../api/accounts/index.js', () => api);

const preview = {
  import_id: 'abc',
  source: 'average_price',
  positions: [
    {
      ticker: 'AAPL',
      add_quantity: 2,
      add_average_price: 100,
      quantity: 2,
      average_price: 100,
      existing: false,
    },
    {
      ticker: 'MSFT',
      add_quantity: 1,
      add_average_price: 50,
      quantity: 3,
      average_price: 70.12345,
      existing: true,
    },
  ],
  invalid_rows: [{ row_number: 4, ticker: 'bad', reason: 'no_of_shares is missing' }],
};

const file = () => new File(['ticker,no_of_shares,average_price\nAAPL,2,100\n'], 'in.csv');

function renderWizard(props = {}) {
  const onImported = vi.fn();
  const view = render(
    <StrictMode>
      <ImportWizard userId={1} accountId={7} onImported={onImported} {...props} />
    </StrictMode>,
  );
  return { ...view, onImported };
}

async function choose(user) {
  await user.upload(screen.getByLabelText('CSV file'), file());
  await screen.findByRole('table');
}

describe('ImportWizard', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    api.previewImport.mockResolvedValue(preview);
    api.commitImport.mockResolvedValue({ positions: preview.positions });
  });

  it('asks for a file, offers a template and has no accessibility violations', async () => {
    const { container } = renderWizard();
    expect(screen.getByRole('link', { name: 'Download a template' })).toHaveAttribute(
      'download',
      'equicast-import-template.csv',
    );
    expect(await axe(container)).toHaveNoViolations();
  });

  it('previews the chosen file and lists positions and left-out rows', async () => {
    const user = userEvent.setup();
    const { container } = renderWizard();
    await choose(user);

    expect(api.previewImport).toHaveBeenCalledWith(1, 7, {
      source: 'average_price',
      content: 'ticker,no_of_shares,average_price\nAAPL,2,100\n',
    });
    expect(screen.getByText('70.1235')).toBeInTheDocument();
    expect(screen.getByText('Held')).toBeInTheDocument();
    expect(screen.getByText('Row 4 (bad): no_of_shares is missing')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Import 2 positions' })).toBeEnabled();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('imports every position when all are chosen', async () => {
    const user = userEvent.setup();
    const { onImported } = renderWizard();
    await choose(user);
    await user.click(screen.getByRole('button', { name: 'Import 2 positions' }));

    expect(api.commitImport).toHaveBeenCalledWith(1, 'abc', null);
    expect(await screen.findByRole('status')).toHaveTextContent('Imported 2 positions.');
    expect(onImported).toHaveBeenCalledTimes(1);
  });

  it('imports only the chosen tickers', async () => {
    const user = userEvent.setup();
    renderWizard();
    await choose(user);
    await user.click(screen.getByRole('checkbox', { name: 'Import AAPL' }));
    await user.click(screen.getByRole('button', { name: 'Import 1 position' }));

    expect(api.commitImport).toHaveBeenCalledWith(1, 'abc', ['MSFT']);
    expect(await screen.findByRole('status')).toHaveTextContent('Imported 2 positions.');
  });

  it('cannot import with nothing chosen', async () => {
    const user = userEvent.setup();
    renderWizard();
    await choose(user);
    await user.click(screen.getByRole('checkbox', { name: 'Import AAPL' }));
    await user.click(screen.getByRole('checkbox', { name: 'Import MSFT' }));

    expect(screen.getByRole('button', { name: 'Import 0 positions' })).toBeDisabled();
  });

  it('says so when the file has no usable rows', async () => {
    api.previewImport.mockResolvedValue({ ...preview, positions: [], invalid_rows: [] });
    const user = userEvent.setup();
    renderWizard();
    await user.upload(screen.getByLabelText('CSV file'), file());

    expect(await screen.findByText('No usable rows in this file.')).toBeInTheDocument();
  });

  it('shows a failed preview and lets the user choose again', async () => {
    api.previewImport.mockRejectedValue(new Error('missing required column(s): ticker'));
    const user = userEvent.setup();
    renderWizard();
    await user.upload(screen.getByLabelText('CSV file'), file());

    expect(await screen.findByRole('alert')).toHaveTextContent('missing required column(s)');
    expect(screen.getByLabelText('CSV file')).toBeEnabled();
  });

  it('shows a failed commit and keeps the review', async () => {
    api.commitImport.mockRejectedValue(new Error('this file was already imported'));
    const user = userEvent.setup();
    const { onImported } = renderWizard();
    await choose(user);
    await user.click(screen.getByRole('button', { name: 'Import 2 positions' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('already imported');
    await waitFor(() => expect(screen.getByRole('table')).toBeInTheDocument());
    expect(onImported).not.toHaveBeenCalled();
  });

  it('ignores an empty file choice', async () => {
    const user = userEvent.setup();
    renderWizard();
    await user.upload(screen.getByLabelText('CSV file'), []);
    expect(api.previewImport).not.toHaveBeenCalled();
  });
});
