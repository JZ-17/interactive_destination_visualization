// Scroll helpers for the scenes that animate as the page scrolls.

export const prefersStill = () =>
  typeof window !== 'undefined' &&
  window.matchMedia('(prefers-reduced-motion: reduce)').matches;

export const clamp01 = (v) => Math.min(1, Math.max(0, v));

/**
 * Report how far `el` has been scrolled, 0..1. Returns a cleanup.
 * 'pin': a tall track with a sticky stage; 0 when its top meets the top of
 * the screen, 1 when its bottom meets the bottom.
 * 'pass': an ordinary block; 0 as it enters at the foot, 1 as it leaves the top.
 */
export function trackScroll(el, mode, report) {
  const read = () => {
    const { top, height } = el.getBoundingClientRect();
    const vh = window.innerHeight;
    if (mode === 'pin') {
      const span = height - vh;
      report(span > 0 ? clamp01(-top / span) : 0);
    } else {
      report(clamp01((vh - top) / (vh + height)));
    }
  };
  read();
  window.addEventListener('scroll', read, { passive: true });
  window.addEventListener('resize', read);
  return () => {
    window.removeEventListener('scroll', read);
    window.removeEventListener('resize', read);
  };
}
