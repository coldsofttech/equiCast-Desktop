/**
 * @param {number} amount A profit or loss.
 * @param {string} [base] Classes the element already has.
 * @returns {string} `base` plus `gain` for a profit or `loss` for a loss, so a figure that rounds
 *   to nothing keeps the base look.
 */
export function profitClass(amount, base = '') {
  const cents = Math.round(amount * 100);
  const tone = cents > 0 ? 'gain' : cents < 0 ? 'loss' : '';
  return [base, tone].filter(Boolean).join(' ');
}
