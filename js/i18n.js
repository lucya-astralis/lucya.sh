// ---------- LANGUAGE : English or Japanese ---------------------------
// The page ships in English; Japanese is laid over it here. Precedence: ?lang= in the
// URL (and it is remembered), then the visitor's earlier choice, then the browser's own
// language. The key is the one legal.html keeps its en/de choice under, so 'de' there
// simply means English here.
//
// Static markup carries its Japanese beside the English:
//   data-ja           the element's content (may hold markup)
//   data-ja-label     aria-label        data-ja-alt    alt
//   data-ja-title     title
// An element marked lang="ja" with a data-ja is the Japanese aside under an English
// heading: in Japanese the two trade places, so its data-ja is English and it becomes
// lang="en". The scripts ask L(en, ja) for what they write.
const KEY = 'lucya-lang';

const pick = () => {
  let param = null;
  try { param = new URL(location.href).searchParams.get('lang'); } catch { /* keep null */ }
  if (param === 'ja' || param === 'en') {
    try { localStorage.setItem(KEY, param); } catch { /* private mode */ }
    return param;
  }
  let stored = null;
  try { stored = localStorage.getItem(KEY); } catch { /* private mode */ }
  if (stored === 'ja') return 'ja';
  if (stored === 'en' || stored === 'de') return 'en';
  const langs = navigator.languages?.length ? navigator.languages : [navigator.language || 'en'];
  return String(langs[0]).toLowerCase().startsWith('ja') ? 'ja' : 'en';
};

export const lang = pick();
export const JA = lang === 'ja';
export const L = (en, ja) => (JA ? ja : en);
// for dates and times written out by the scripts
export const LOCALE = JA ? 'ja-JP' : 'en-GB';

const META = {
  title: 'lucya.sh · システム管理者、ホームラボ＆レトロテック',
  description: 'ドイツ・バイエルン在住のシステム管理者 lucya の個人サイト。ホームラボとサーバー、レトロテック、宇宙開発、アニメ、そしてウェブの創作プロジェクト。',
};

function applyJapanese() {
  const root = document.documentElement;
  root.lang = 'ja';
  root.classList.add('is-ja');

  for (const el of document.querySelectorAll('[data-ja]')) {
    if (el.lang === 'ja') el.lang = 'en';
    el.innerHTML = el.dataset.ja;
  }
  for (const [data, attr] of [['jaLabel', 'aria-label'], ['jaAlt', 'alt'], ['jaTitle', 'title']]) {
    const sel = `[data-${data.replace(/[A-Z]/g, (c) => `-${c.toLowerCase()}`)}]`;
    for (const el of document.querySelectorAll(sel)) el.setAttribute(attr, el.dataset[data]);
  }

  document.title = META.title;
  const set = (sel, attr, value) => document.querySelector(sel)?.setAttribute(attr, value);
  set('meta[name="description"]', 'content', META.description);
  set('meta[property="og:title"]', 'content', META.title);
  set('meta[property="og:description"]', 'content', META.description);
  set('meta[property="og:locale"]', 'content', 'ja_JP');
  set('meta[name="twitter:title"]', 'content', META.title);
  set('meta[name="twitter:description"]', 'content', META.description);
  set('link[rel="canonical"]', 'href', 'https://lucya.sh/?lang=ja');

  // Japanese glyphs for the site's own faces: the Latin stays Space Grotesk and
  // JetBrains Mono, the kana and kanji come from a Noto Sans JP cut to this page's text
  // (tools/make_ja_font.py). Only the Japanese page asks for it.
  const face = (family) => `@font-face{font-family:"${family}";src:url("fonts/NotoSansJP-ja.woff2?v=e649214747") format("woff2");` +
    'font-weight:300 700;font-display:swap;unicode-range:U+3000-303F,U+3040-30FF,U+3400-4DBF,U+4E00-9FFF,U+FF00-FFEF;}';
  const style = document.createElement('style');
  style.textContent = face('Space Grotesk') + face('JetBrains Mono');
  document.head.append(style);
}

// the switches: each goes to the other language
function wireSwitches() {
  for (const a of document.querySelectorAll('[data-lang-to]')) {
    const to = a.dataset.langTo;
    a.toggleAttribute('aria-current', to === lang);
    if (to === lang) a.removeAttribute('href');
  }
  const flip = document.querySelector('[data-lang-flip]');
  if (flip && JA) {
    flip.href = '?lang=en';
    flip.hreflang = flip.lang = 'en';
    flip.textContent = 'EN';
    flip.setAttribute('aria-label', 'English');
  }
}

if (JA) applyJapanese();
wireSwitches();
