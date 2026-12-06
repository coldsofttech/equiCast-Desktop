import { beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import { deleteTickerMapping, listTickerMappings, updateTickerMapping } from './ticker-mappings.js';

vi.mock('../core/api.js', () => ({
  request: vi.fn().mockResolvedValue({ ok: true }),
  remember: vi.fn(/** @param {unknown} value */ (value) => value),
}));

beforeEach(() => vi.mocked(request).mockClear());

/** @type {[name: string, call: () => Promise<unknown>, path: string, options?: RequestInit][]} */
const cases = [
  ['lists every mapping', () => listTickerMappings(1), '/users/1/ticker-mappings'],
  [
    'searches the mappings',
    () => listTickerMappings(1, 'VU SA'),
    '/users/1/ticker-mappings?q=VU%20SA',
  ],
  [
    'changes a symbol',
    () => updateTickerMapping(1, 7, 'VUSA.AS'),
    '/users/1/ticker-mappings/7',
    { method: 'PUT', body: JSON.stringify({ symbol: 'VUSA.AS' }) },
  ],
  [
    'deletes a mapping',
    () => deleteTickerMapping(1, 7),
    '/users/1/ticker-mappings/7',
    { method: 'DELETE' },
  ],
];

describe('ticker mapping calls', () => {
  it.each(cases)('%s', async (_name, call, path, options) => {
    await call();

    if (options) expect(request).toHaveBeenCalledWith(path, options);
    else expect(request).toHaveBeenCalledWith(path);
  });
});
