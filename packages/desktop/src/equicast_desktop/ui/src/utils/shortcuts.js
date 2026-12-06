import shortcuts from '../config/shortcuts.json';

/**
 * A shortcut from `config/shortcuts.json`, ready for the keyboard handler and for the hints: the
 * matcher for a key press, the label for a tooltip and the `aria-keyshortcuts` value.
 *
 * @param {string} id
 */
export function shortcut(id) {
  const found = shortcuts.find((item) => item.id === id);
  if (!found) throw new Error(`Unknown shortcut: ${id}`);
  const key = found.keys[found.keys.length - 1].toLowerCase();
  const has = (/** @type {string} */ modifier) => found.keys.includes(modifier);

  return {
    ...found,
    label: found.keys.join('+'),
    aria: found.keys.map((part) => (part === 'Ctrl' ? 'Control' : part)).join('+'),
    /** @param {KeyboardEvent} event */
    matches: (event) =>
      event.key.toLowerCase() === key &&
      event.ctrlKey === has('Ctrl') &&
      event.shiftKey === has('Shift') &&
      event.altKey === has('Alt'),
  };
}

export { shortcuts };
