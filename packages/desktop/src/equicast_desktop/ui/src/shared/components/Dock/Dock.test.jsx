import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, useLocation } from 'react-router-dom';
import { Dock } from './Dock.jsx';

function Where() {
  return <p data-testid="where">{useLocation().pathname}</p>;
}

function setup(path = '/dashboard') {
  render(
    <MemoryRouter initialEntries={[path]}>
      <Dock
        theme="dark"
        onToggleTheme={() => {}}
        balancesHidden={false}
        onToggleBalances={() => {}}
        user={null}
        onLogout={() => {}}
      />
      <Where />
      <input id="screener-text" aria-label="Ticker or name" />
    </MemoryRouter>,
  );
  return userEvent.setup();
}

describe('Dock shortcuts', () => {
  it('opens the Screener with Ctrl+Shift+K', async () => {
    const user = setup();

    await user.keyboard('{Control>}{Shift>}k{/Shift}{/Control}');

    expect(screen.getByTestId('where')).toHaveTextContent('/screener');
  });

  it('focuses the ticker box when the Screener is already open', async () => {
    const user = setup('/screener');

    await user.keyboard('{Control>}{Shift>}k{/Shift}{/Control}');

    expect(screen.getByLabelText('Ticker or name')).toHaveFocus();
  });

  it('keeps Ctrl+K for the ticker search', async () => {
    const user = setup();

    await user.keyboard('{Control>}k{/Control}');

    expect(screen.getByTestId('where')).toHaveTextContent('/dashboard');
    expect(screen.getByRole('button', { name: 'Search tickers' })).toHaveAttribute(
      'aria-expanded',
      'true',
    );
  });

  it('announces the shortcut on the Screener button', () => {
    setup();

    const button = screen.getByRole('button', { name: 'Screener' });
    expect(button).toHaveAttribute('title', 'Screener (Ctrl+Shift+K)');
    expect(button).toHaveAttribute('aria-keyshortcuts', 'Control+Shift+K');
  });
});
