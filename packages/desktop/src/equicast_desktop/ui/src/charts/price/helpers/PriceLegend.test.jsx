import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render } from '@testing-library/react';
import { PriceLegend } from './PriceLegend.jsx';
import { change, price } from './priceFormat.js';

const single = { name: 'Apple Inc.', symbol: 'AAPL', gain: 0.1, comparing: false, current: 123.4 };
const compared = {
  ...single,
  comparing: true,
  compare: { name: 'Microsoft', symbol: 'MSFT' },
  compareGain: -0.05,
};

describe('PriceLegend', () => {
  it('shows the name, its change and the current price', () => {
    const { container } = render(<PriceLegend {...single} />);
    expect(container).toHaveTextContent('Apple Inc.');
    expect(container).toHaveTextContent(change(0.1));
    expect(container).toHaveTextContent(`Current price: ${price(123.4)}`);
  });

  it('falls back to the symbol when there is no name', () => {
    const { container } = render(<PriceLegend {...single} name={undefined} />);
    expect(container).toHaveTextContent('AAPL');
  });

  it('colours a rise and a fall differently', () => {
    const { container, rerender } = render(<PriceLegend {...single} />);
    expect(container.querySelector('.cagr-up-text')).not.toBeNull();
    rerender(<PriceLegend {...single} gain={-0.1} />);
    expect(container.querySelector('.cagr-down-text')).not.toBeNull();
    expect(container.querySelector('.cagr-up-text')).toBeNull();
  });

  it('shows both instruments with cumulative change when comparing', () => {
    const { container } = render(<PriceLegend {...compared} />);
    expect(container).toHaveTextContent('Apple Inc.');
    expect(container).toHaveTextContent('Microsoft');
    expect(container).toHaveTextContent(change(0.1));
    expect(container).toHaveTextContent(change(-0.05));
    expect(container.querySelectorAll('.muted')).toHaveLength(2);
    expect(container).not.toHaveTextContent('Current price');
  });

  it('names the compared instrument by symbol when it has no name', () => {
    const { container } = render(<PriceLegend {...compared} compare={{ symbol: 'MSFT' }} />);
    expect(container).toHaveTextContent('MSFT');
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<PriceLegend {...compared} />);
    expect(await axe(container)).toHaveNoViolations();
  });
});

describe('PriceLegend for a value series', () => {
  it('names the current figure and shows what it cost', () => {
    const { container } = render(
      <PriceLegend {...single} currentLabel="Current value" invested={80} />,
    );
    expect(container).toHaveTextContent(`Current value: ${price(123.4)}`);
    expect(container).toHaveTextContent(`Invested: ${price(80)}`);
  });

  it('hides the cost while comparing', () => {
    const { container } = render(<PriceLegend {...compared} invested={80} />);
    expect(container).not.toHaveTextContent('Invested');
  });
});
