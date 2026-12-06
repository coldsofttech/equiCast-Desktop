import { useEffect, useRef, useState } from 'react';

let canvas = /** @type {HTMLCanvasElement | null} */ (null);

/**
 * The width of some text in a font, in pixels; 0 where a canvas is not available.
 * @param {string} text
 * @param {string} font
 */
function textWidth(text, font) {
  canvas ??= document.createElement('canvas');
  const context = canvas.getContext?.('2d');
  if (!context) return 0;
  context.font = font;
  return context.measureText(text).width;
}

/**
 * Whether some text is too wide for its element, so a long figure can be shortened only when it
 * does not fit. The element's width and font are read when it is resized; the text is measured
 * on each render.
 *
 * @param {string} text The full text, including anything shown beside it.
 * @returns {[import('react').RefObject<HTMLElement | null>, boolean]}
 */
export function useOverflow(text) {
  const ref = useRef(/** @type {HTMLElement | null} */ (null));
  const [box, setBox] = useState({ width: 0, font: '' });

  useEffect(() => {
    const node = ref.current;
    if (!node || typeof ResizeObserver === 'undefined') return undefined;
    const observer = new ResizeObserver(() => {
      const style = getComputedStyle(node);
      const padding = parseFloat(style.paddingLeft) + parseFloat(style.paddingRight);
      setBox({ width: node.clientWidth - padding, font: style.font });
    });
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  return [ref, box.width > 0 && textWidth(text, box.font) > box.width];
}
