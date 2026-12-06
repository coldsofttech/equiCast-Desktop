import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render } from '@testing-library/react';
import { PriceReadout } from './PriceReadout.jsx';
import { price } from './priceFormat.js';

const shown = { date: '2024-05-01', open: 10, high: 12, low: 9, close: 11 };
const single = { shown, symbol: 'AAPL', comparing: false };
const compared = {
  shown,
  symbol: 'AAPL',
  comparing: true,
  compare: { symbol: 'MSFT' },
  compareShown: { close: 20 },
};

describe('PriceReadout', () => {
  it('shows the date with open, high, low and close', () => {
    const { container } = render(<PriceReadout {...single} />);
    expect(container).toHaveTextContent('2024-05-01');
    expect(container).toHaveTextContent(`O ${price(10)}`);
    expect(container).toHaveTextContent(`H ${price(12)}`);
    expect(container).toHaveTextContent(`L ${price(9)}`);
    expect(container).toHaveTextContent(`C ${price(11)}`);
  });

  it("shows each instrument's close when comparing", () => {
    const { container } = render(<PriceReadout {...compared} />);
    expect(container).toHaveTextContent(`AAPL ${price(11)}`);
    expect(container).toHaveTextContent(`MSFT ${price(20)}`);
    expect(container).not.toHaveTextContent(`O ${price(10)}`);
  });

  it('leaves out the compared instrument when it has no bar there', () => {
    const { container } = render(<PriceReadout {...compared} compareShown={null} />);
    expect(container).toHaveTextContent(`AAPL ${price(11)}`);
    expect(container).not.toHaveTextContent('MSFT');
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<PriceReadout {...compared} />);
    expect(await axe(container)).toHaveNoViolations();
  });
});

describe('PriceReadout for a value series', () => {
  it('shows the value and what it cost instead of open, high, low and close', () => {
    const { container } = render(
      <PriceReadout
        {...single}
        shown={{ ...shown, invested: 8 }}
        format={(value) => `£${value}`}
      />,
    );
    expect(container).toHaveTextContent('Value £11');
    expect(container).toHaveTextContent('Invested £8');
    expect(container).not.toHaveTextContent('O ');
  });
});
