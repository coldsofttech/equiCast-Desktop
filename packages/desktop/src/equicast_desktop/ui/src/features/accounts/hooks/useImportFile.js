import { useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { previewImport } from '../../../api/accounts/index.js';

/**
 * The generic reader for a file: the header tells a trades file (date, type) from a positions file.
 * @param {string} content
 */
function genericSource(content) {
  const header = content.replace(/^\uFEFF/, '').split(/\r?\n/, 1)[0] ?? '';
  const columns = header.split(',').map((name) => name.trim().toLowerCase());
  return columns.includes('date') && columns.includes('type') ? 'trades' : 'average_price';
}

/**
 * Pick a CSV for an account, parse it, and open the review page.
 *
 * Render `<input {...inputProps} />` (hidden) and `<ImportSourcePicker {...pickerProps} />` once,
 * then call `start(account)` from a button: it asks for the kind of file (detect from file,
 * generic or Trading 212), then opens the file chooser.
 *
 * @param {number} userId
 */
export function useImportFile(userId) {
  const navigate = useNavigate();
  const input = useRef(/** @type {HTMLInputElement | null} */ (null));
  const account = useRef(/** @type {{ id: number, name: string } | null} */ (null));
  const source = useRef('auto');
  const [picking, setPicking] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  /** @param {{ id: number, name: string }} chosen */
  function start(chosen) {
    account.current = chosen;
    setPicking(true);
  }

  /** @param {string} kind */
  function select(kind) {
    source.current = kind;
    setPicking(false);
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
      const content = await file.text();
      const preview = await previewImport(userId, target.id, {
        source: source.current === 'generic' ? genericSource(content) : source.current,
        content,
      });
      navigate('/import/review', {
        state: { preview, accountId: target.id, accountName: target.name },
      });
    } catch (err) {
      const message = err instanceof Error ? err.message : String(err);
      setError(message.charAt(0).toUpperCase() + message.slice(1));
    } finally {
      setBusy(false);
    }
  }

  return {
    start,
    busy,
    error,
    pickerProps: { open: picking, onSelect: select, onClose: () => setPicking(false) },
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
