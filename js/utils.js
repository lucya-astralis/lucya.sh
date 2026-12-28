export const pad2 = n => String(n).padStart(2, '0');
export const escHtml = (s) => String(s).replace(/[&<>"']/g, c => (
    {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]
  ));


// On a phone a group of keys is one line that runs off the edge: the key picked is brought
// into it. Only the line scrolls, never the page.
export const bringIn = (key) => {
  const row = key.parentElement;
  if (row.scrollWidth <= row.clientWidth) return;
  const own = key.getBoundingClientRect(), line = row.getBoundingClientRect();
  if (own.left < line.left) row.scrollLeft += own.left - line.left;
  else if (own.right > line.right - 34) row.scrollLeft += own.right - line.right + 34;       // clear of its fade
};
