/**
 * @typedef {object} Rect
 * @property {number} x
 * @property {number} y
 * @property {number} w
 * @property {number} h
 */

/**
 * @param {{area: number}[]} row
 * @param {number} side
 */
function worst(row, side) {
  const sum = row.reduce((total, node) => total + node.area, 0);
  const areas = row.map((node) => node.area);
  const squared = side * side;
  return Math.max((squared * Math.max(...areas)) / (sum * sum), (sum * sum) / (squared * Math.min(...areas)));
}

/**
 * Squarified treemap: lay `items` out in a `width` x `height` box, each with an area in proportion
 * to its `value`, as close to square as it can. Items must be sorted largest first.
 * @template {{value: number}} T
 * @param {T[]} items
 * @param {number} width
 * @param {number} height
 * @returns {(Rect & {item: T})[]}
 */
export function treemap(items, width, height) {
  const total = items.reduce((sum, item) => sum + item.value, 0);
  if (total <= 0) return [];
  const scale = (width * height) / total;
  const nodes = items.map((item) => ({ item, area: item.value * scale }));
  const placed = /** @type {(Rect & {item: T})[]} */ ([]);
  let [x, y, w, h] = [0, 0, width, height];
  let row = /** @type {typeof nodes} */ ([]);

  const flush = () => {
    const sum = row.reduce((total, node) => total + node.area, 0);
    if (w >= h) {
      const column = sum / h;
      let top = y;
      for (const node of row) {
        const height = node.area / column;
        placed.push({ item: node.item, x, y: top, w: column, h: height });
        top += height;
      }
      x += column;
      w -= column;
    } else {
      const thickness = sum / w;
      let left = x;
      for (const node of row) {
        const width = node.area / thickness;
        placed.push({ item: node.item, x: left, y, w: width, h: thickness });
        left += width;
      }
      y += thickness;
      h -= thickness;
    }
    row = [];
  };

  for (const node of nodes) {
    const side = Math.min(w, h);
    if (row.length && worst([...row, node], side) > worst(row, side)) flush();
    row.push(node);
  }
  if (row.length) flush();
  return placed;
}
