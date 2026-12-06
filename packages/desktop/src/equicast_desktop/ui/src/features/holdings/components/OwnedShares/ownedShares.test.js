import { describe, expect, it } from 'vitest';
import { accountRow, accountsOf, pieRow, sortRows, totalsOf } from './ownedShares.js';

const account = { id: 1, name: 'ISA' };
const held = {
  quantity: 2,
  average_price: 10,
  value: 30,
  profit: 10,
  profit_pct: 50,
  base_currency: 'USD',
  base_average_price: 12,
  base_approximate: true,
};

describe('ownedShares', () => {
  it('reads an account holding into a row', () => {
    const row = accountRow(account, held);
    expect(row).toMatchObject({ pieId: null, invested: 20, value: 30, listingCurrency: 'USD' });
  });

  it('values a pie holding without a price at its cost', () => {
    const row = pieRow(account, { id: 7, name: 'Tech' }, { quantity: 2, average_price: 10 });
    expect(row).toMatchObject({ pieId: 7, pieName: 'Tech', value: 20, profit: 0, profitPct: 0 });
  });

  it('sorts by a column in either direction', () => {
    const rows = [accountRow(account, held), pieRow(account, { id: 7, name: 'Tech' }, { quantity: 5, average_price: 1 })];
    expect(sortRows(rows, { key: 'quantity', ascending: true }).map((row) => row.quantity)).toEqual([2, 5]);
    expect(sortRows(rows, { key: 'quantity', ascending: false }).map((row) => row.quantity)).toEqual([5, 2]);
  });

  it('totals shares, value and the blended average price', () => {
    const rows = [accountRow(account, held), pieRow(account, { id: 7, name: 'Tech' }, { quantity: 2, average_price: 20 })];
    expect(totalsOf(rows)).toMatchObject({ quantity: 4, invested: 60, value: 70, averagePrice: 15 });
  });

  it('adds the direct and pie holdings of an account into one', () => {
    const rows = [
      accountRow(account, { ...held, base_price: 15, base_cost: 24 }),
      pieRow(account, { id: 7, name: 'Tech' }, { quantity: 2, average_price: 20, base_price: 15, base_cost: 30 }),
      accountRow({ id: 2, name: 'JISA' }, held),
    ];
    const [isa, jisa] = accountsOf(rows);
    expect(isa).toMatchObject({ id: 1, quantity: 4, averagePrice: 15, baseCost: 54, baseAveragePrice: 13.5 });
    expect(jisa.id).toBe(2);
  });
});
