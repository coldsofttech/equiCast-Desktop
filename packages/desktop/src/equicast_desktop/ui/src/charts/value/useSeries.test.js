import { describe, expect, it, vi } from 'vitest';
import { act, renderHook, waitFor } from '@testing-library/react';
import { useSeries } from './useSeries.js';

const convert = (/** @type {{ n: number[] }} */ body) =>
  body.n.map((n) => ({ date: String(n), time: n, open: n, high: n, low: n, close: n }));

describe('useSeries', () => {
  it('loads nothing without a fetcher', () => {
    const { result } = renderHook(() => useSeries(null, convert));
    expect(result.current).toEqual({ bars: null, error: '' });
  });

  it('loads and converts the bars', async () => {
    const fetcher = vi.fn().mockResolvedValue({ n: [1, 2] });
    const { result } = renderHook(() => useSeries(fetcher, convert));
    await waitFor(() => expect(result.current.bars).toHaveLength(2));
  });

  it('reports a failed call', async () => {
    const fetcher = vi.fn().mockRejectedValue(new Error('down'));
    const { result } = renderHook(() => useSeries(fetcher, convert));
    await waitFor(() => expect(result.current.error).toBe('down'));
    expect(result.current.bars).toBeNull();
  });

  it('reloads every few minutes', async () => {
    vi.useFakeTimers();
    try {
      const fetcher = vi.fn().mockResolvedValue({ n: [1] });
      renderHook(() => useSeries(fetcher, convert, 5));
      const loaded = fetcher.mock.calls.length;
      expect(loaded).toBeGreaterThan(0);
      await act(() => vi.advanceTimersByTimeAsync(5 * 60_000));
      expect(fetcher).toHaveBeenCalledTimes(loaded + 1);
    } finally {
      vi.useRealTimers();
    }
  });
});
