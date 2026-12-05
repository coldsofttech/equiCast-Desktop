import { useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { previewImport } from '../../../api/accounts/index.js';

// The header tells a trades file (date, type) from a positions file.
const SOURCE = 'auto';

/**
 * Pick a CSV for an account, parse it, and open the review page.
 *
 * Render `<input {...inputProps} />` (hidden) once, then call `start(account)` from a button.
 *
 * @param {number} userId
 */
export function useImportFile(userId) {
  const navigate = useNavigate();
  const input = useRef(/** @type {HTMLInputElement | null} */ (null));
  const account = useRef(/** @type {{ id: number, name: string } | null} */ (null));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  /** @param {{ id: number, name: string }} chosen */
  function start(chosen) {
    account.current = chosen;
    input.current?.click();
  }

  /** @param {import('react').ChangeEvent<HTMLInputElement>} event */
  async function choose(event) {
    const file = event.target.files?.[0];
    event.target.value = '';
    const target = account.current;
    if (!file || !target) return;
    setError('');
    setBusy(true);
    try {
      const preview = await previewImport(userId, target.id, {
        source: SOURCE,
        content: await file.text(),
      });
      navigate('/import/review', {
        state: { preview, accountId: target.id, accountName: target.name },
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return {
    start,
    busy,
    error,
    inputProps: {
      ref: input,
      type: /** @type {const} */ ('file'),
      accept: '.csv,text/csv',
      'aria-label': 'CSV file',
      hidden: true,
      onChange: choose,
    },
  };
}
