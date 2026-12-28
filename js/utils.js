export const pad2 = n => String(n).padStart(2, '0');
export const escHtml = (s) => String(s).replace(/[&<>"']/g, c => (
    {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]
  ));


/** On a phone or a tablet, in place of a list of keys: one line that says what is picked, with a key to
 *  either side for the one before and after. The middle is a <select>, so the device brings its
 *  own list. `groups` are [title, [{ id, text }]]; onPick gets an id, onStep -1 or 1. */
export const picker = ({ label, groups, empty, onPick, onStep }) => {
  const root = document.createElement('div');
  root.className = 'picker';
  root.setAttribute('role', 'group');
  root.setAttribute('aria-label', label);
  const step = (by, sign, name) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = sign;
    b.setAttribute('aria-label', name);
    b.addEventListener('click', () => onStep(by));
    return b;
  };
  const mid = document.createElement('div');
  mid.className = 'picker__mid';
  const now = document.createElement('span');
  now.className = 'picker__now';
  now.setAttribute('aria-hidden', 'true');
  const list = document.createElement('select');
  list.setAttribute('aria-label', label);
  if (empty) {
    const none = new Option(empty, '');
    none.disabled = none.hidden = true;
    list.append(none);
  }
  for (const [title, items] of groups) {
    const set = document.createElement('optgroup');
    set.label = title;
    set.append(...items.map((i) => new Option(i.text, i.id)));
    list.append(set);
  }
  list.addEventListener('change', () => onPick(list.value));
  mid.append(now, list);
  root.append(step(-1, '‹', 'Previous'), mid, step(1, '›', 'Next'));
  /** what is picked ('' for nothing), and what the line shows for it */
  const show = (id, ...nodes) => {
    list.value = id;
    now.replaceChildren(...nodes);
  };
  return { root, show };
};
