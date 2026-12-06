import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PieMoveForm } from './PieMoveForm.jsx';

const options = [
  { symbol: 'AAPL', quantity: 4 },
  { symbol: 'MSFT', quantity: 10 },
];

function renderForm(props = {}) {
  const onSubmit = vi.fn(async () => {});
  const view = render(
    <PieMoveForm mode="import" options={options} onSubmit={onSubmit} {...props} />,
  );
  return { ...view, onSubmit };
}

const percentBox = () => screen.getByRole('textbox', { name: 'Percentage of the quantity held' });

describe('PieMoveForm', () => {
  it('starts on the first holding at 100% and has no accessibility violations', async () => {
    const { container } = renderForm();
    expect(screen.getByRole('button', { name: /AAPL/, pressed: true })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /MSFT/, pressed: false })).toBeInTheDocument();
    expect(percentBox()).toHaveValue('100');
    expect(screen.getByText('Moves about 4 of 4 shares.')).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('submits the chosen holding and percentage', async () => {
    const user = userEvent.setup();
    const { onSubmit } = renderForm();
    await user.click(screen.getByRole('button', { name: /MSFT/ }));
    await user.clear(percentBox());
    await user.type(percentBox(), '25.5');
    expect(screen.getByText('Moves about 2.55 of 10 shares.')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Import into pie' }));
    expect(onSubmit).toHaveBeenCalledWith({ symbol: 'MSFT', percent: 25.5 });
  });

  it('filters the holdings by ticker or name and says when none match', async () => {
    const user = userEvent.setup();
    renderForm({ instruments: { AAPL: { name: 'Apple' }, MSFT: { name: 'Microsoft' } } });
    const search = screen.getByRole('searchbox');
    const list = screen.getByRole('list', { name: 'Holdings' });

    await user.type(search, 'micro');
    expect(within(list).getAllByRole('listitem')).toHaveLength(1);
    expect(within(list).getByRole('button', { name: /MSFT/ })).toBeInTheDocument();

    await user.clear(search);
    await user.type(search, 'zzz');
    expect(within(list).getByText('No matches found.')).toBeInTheDocument();
  });

  it('can move a number of shares instead of a percentage', async () => {
    const user = userEvent.setup();
    const { onSubmit } = renderForm();

    await user.click(screen.getByRole('button', { name: 'Shares' }));
    const box = screen.getByRole('textbox', { name: 'Number of shares' });
    expect(box).toHaveValue('4');
    await user.clear(box);
    await user.type(box, '1');
    expect(screen.getByText('Moves 25% of 4 shares.')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Import into pie' }));

    expect(onSubmit).toHaveBeenCalledWith({ symbol: 'AAPL', percent: 25 });
  });

  it('refuses more shares than are held and follows the holding picked', async () => {
    const user = userEvent.setup();
    renderForm();

    await user.click(screen.getByRole('button', { name: 'Shares' }));
    await user.click(screen.getByRole('button', { name: /MSFT/ }));
    const box = screen.getByRole('textbox', { name: 'Number of shares' });
    expect(box).toHaveValue('10');
    await user.clear(box);
    await user.type(box, '11');

    expect(screen.getByRole('button', { name: 'Import into pie' })).toBeDisabled();
  });

  it('keeps the percentage when switching back from shares', async () => {
    const user = userEvent.setup();
    renderForm();

    await user.click(screen.getByRole('button', { name: 'Shares' }));
    await user.click(screen.getByRole('button', { name: 'Percentage' }));

    expect(percentBox()).toHaveValue('100');
  });

  it('labels the button for the mode', () => {
    renderForm({ mode: 'export' });
    expect(screen.getByRole('button', { name: 'Export to account' })).toBeInTheDocument();
  });

  it.each(['0', '100.5', '1.123456789', 'abc', ''])(
    'disables the button for "%s"',
    async (text) => {
      const user = userEvent.setup();
      renderForm();
      await user.clear(percentBox());
      if (text) await user.type(percentBox(), text);
      expect(screen.getByRole('button', { name: 'Import into pie' })).toBeDisabled();
      expect(percentBox()).toHaveAttribute('aria-invalid', 'true');
    },
  );

  it('shows the error when the move fails and lets the user retry', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockRejectedValue(new Error('there is no AAPL quantity to move'));
    renderForm({ onSubmit });
    await user.click(screen.getByRole('button', { name: 'Import into pie' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('there is no AAPL quantity to move');
    expect(screen.getByRole('button', { name: 'Import into pie' })).toBeEnabled();
  });

  it.each([
    ['import', /no holding with a quantity to move into the pie/],
    ['export', /no holding with a quantity to move into the account/],
  ])('explains when there is nothing to %s', (mode, message) => {
    renderForm({ mode, options: [] });
    expect(screen.getByText(message)).toBeInTheDocument();
    expect(screen.queryByRole('button')).not.toBeInTheDocument();
  });
});
