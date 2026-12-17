import { pad2 } from './utils.js';
import { L, JA } from './i18n.js?v=abb6008a40';

// the conditions in Japanese, by WMO code: the puller writes them in English only
const JA_SKY = [[0, '快晴'], [1, '晴れ'], [2, '晴れ時々曇り'], [3, '曇り'], [48, '霧'], [57, '霧雨'], [61, '小雨'], [63, '雨'],
  [67, '強い雨'], [71, '小雪'], [73, '雪'], [77, '大雪'], [80, 'にわか雨'], [82, '強いにわか雨'], [86, 'にわか雪'], [94, ''], [99, '雷雨']];
const skyText = (code, text) => {
  if (!JA || !Number.isFinite(code)) return text || '';
  return (JA_SKY.find(([upTo]) => code <= upTo) || [])[1] || text || '';
};

// the weather as one drawn icon, not a text glyph: those come from whatever font has them,
// each its own size and height, so none sits where it should beside the text or in a circle
const SKY = {
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6"/>',
  moon: '<path d="M19.5 14.6A7.8 7.8 0 1 1 9.4 4.5a6.3 6.3 0 0 0 10.1 10.1Z"/>',
  cloud: '<path d="M7.2 18.5h9.6a4.2 4.2 0 0 0 .5-8.37 5.8 5.8 0 0 0-11.1 1.6A3.4 3.4 0 0 0 7.2 18.5Z"/>',
  fog: '<path d="M4 8h16M3 12h18M5 16h14"/>',
  snow: '<path d="M12 3.5v17M4.6 7.75l14.8 8.5M4.6 16.25l14.8-8.5"/>',
  storm: '<path d="M13.5 2.5 6 13.2h5.2L10.4 21.5 18 10.8h-5.2l.7-8.3Z"/>',
  rain: '<path d="M7.2 14.5h9.6a4.2 4.2 0 0 0 .5-8.37 5.8 5.8 0 0 0-11.1 1.6A3.4 3.4 0 0 0 7.2 14.5Z"/><path d="M8.5 17.5l-1 2.5M12.5 17.5l-1 2.5M16.5 17.5l-1 2.5"/>',
  calm: '<circle cx="12" cy="12" r="1.6" fill="currentColor"/>',
};
const skyOf = (code, day) => (code === 0 || code === 1 ? (day ? 'sun' : 'moon')
  : code === 2 || code === 3 ? 'cloud'
  : code === 45 || code === 48 ? 'fog'
  : (code >= 71 && code <= 77) || code === 85 || code === 86 ? 'snow'
  : code >= 95 ? 'storm'
  : code >= 51 ? 'rain'
  : 'calm');
export const skyIcon = (code, day) => `<svg viewBox="0 0 24 24" aria-hidden="true">${SKY[skyOf(code, day)]}</svg>`;

export function initWeather() {
  // ---------- WEATHER : /weather.json from server/weather.py ------
  // One KPI card says where I am right now (WEATHER_PLACE on the server)
  // and pairs the local time there with the conditions. The puller writes every 10 min; a missing file or
  // one older than WX_STALE_S puts the card back into its "awaiting"
  // state rather than showing old weather as current.
  const card = document.getElementById('wxMetric');
  if (!card) return;
  const $ = id => document.getElementById(id);
  const WX_POLL_MS = 10 * 60 * 1000;
  const WX_STALE_S = 3 * 3600;

  const num = v => typeof v === 'number' && Number.isFinite(v);
  const deg = v => `${Math.round(v)}°`;

  let wx = null;   // last fresh payload, or null

  // hours, minutes and UTC offset at the location, from its IANA zone
  const zoned = (tz) => {
    try {
      const parts = new Intl.DateTimeFormat('en-GB', {
        timeZone: tz, hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
        timeZoneName: 'shortOffset'
      }).formatToParts(new Date());
      const get = t => (parts.find(p => p.type === t) || {}).value || '';
      return {
        h: Number(get('hour')), m: Number(get('minute')),
        offset: get('timeZoneName').replace('GMT', 'UTC') || 'UTC'
      };
    } catch (_) {
      return null;
    }
  };

  const tick = () => {
    const z = wx && wx.tz ? zoned(wx.tz) : null;
    $('wxTime').textContent = z ? `${pad2(z.h)}:${pad2(z.m)}` : '-';
    $('wxOffset').textContent = z ? z.offset : '-';
    // the tick is how far the location is through its day
    $('wxSky').style.setProperty('--now', z ? `${(z.h * 60 + z.m) / 14.4}%` : '0%');
    $('wxDay').style.visibility = z ? '' : 'hidden';
    // the same moment for whatever else follows the sun there
    const rise = pct(wx?.today?.sunrise), set = pct(wx?.today?.sunset);
    if (z && rise !== null && set !== null && rise < set) {
      window.dispatchEvent(new CustomEvent('lucya:sky', { detail: { now: (z.h * 60 + z.m) / 1440, rise: rise / 100, set: set / 100 } }));
    }
  };

  // the sky band: night, amber at sunrise and sunset, blue day between
  const pct = hhmm => {
    const [h, m] = String(hhmm || '').split(':').map(Number);
    return Number.isFinite(h) && Number.isFinite(m) ? (h * 60 + m) / 14.4 : null;
  };
  const sky = (rise, set) => {
    const a = pct(rise), b = pct(set);
    if (a === null || b === null || b <= a) return '';
    const night = '#1c2350', glow = 'var(--acc-amb)', day = 'var(--acc-cy)';
    return `linear-gradient(90deg, ${night} 0%, ${night} ${a - 4}%, ${glow} ${a}%, ${day} ${a + 6}%, ` +
      `${day} ${b - 6}%, ${glow} ${b}%, ${night} ${b + 4}%, ${night} 100%)`;
  };

  const render = () => {
    // the island shows it too while no music plays (concept.js)
    window.dispatchEvent(new CustomEvent('lucya:weather', {
      detail: wx && wx.tz ? { place: wx.place, tz: wx.tz, temp: Math.round(wx.temp_c), code: wx.code, day: !!wx.is_day, text: skyText(wx.code, wx.text) } : null
    }));
    if (!wx) {
      $('wxPlace').textContent = L("I'M IN · -", '現在地 · -');
      $('wxNow').textContent = L('AWAITING WEATHER', '天気を待っています');
      $('wxRange').textContent = '- / -';
      $('wxSun').textContent = L('SUN -', '日照 -');
      $('wxSky').style.background = '';
      $('wxEu').hidden = $('wxJp').hidden = true;
      card.title = L('Where I am right now · no weather data available', '現在地 · 天気データがありません');
      tick();
      return;
    }
    const t = wx.today || {};
    $('wxPlace').textContent = L(`I'M IN · ${String(wx.place || '-').toUpperCase()}`, `現在地 · ${String(wx.place || '-').toUpperCase()}`);
    $('wxNow').innerHTML = `${skyIcon(wx.code, wx.is_day)}<span></span>`;
    $('wxNow').lastChild.textContent = `${Math.round(wx.temp_c)}°C ${skyText(wx.code, String(wx.text || '').toUpperCase())}`;
    $('wxRange').textContent = num(t.min_c) && num(t.max_c) ? L(`L ${deg(t.min_c)} / H ${deg(t.max_c)}`, `最低 ${deg(t.min_c)} / 最高 ${deg(t.max_c)}`) : '- / -';
    $('wxSun').textContent = t.sunrise && t.sunset ? L(`SUN ${t.sunrise}–${t.sunset}`, `日照 ${t.sunrise}–${t.sunset}`) : L('SUN -', '日照 -');
    $('wxSky').style.background = sky(t.sunrise, t.sunset);
    // the flag band follows the time zone, so it changes by itself with the location
    const tz = String(wx.tz || '');
    $('wxEu').hidden = !tz.startsWith('Europe/');
    $('wxJp').hidden = tz !== 'Asia/Tokyo';
    const tip = [L(`Where I am right now: ${wx.place || 'unknown'}`, `現在地：${wx.place || '不明'}`)];
    if (num(wx.feels_c)) tip.push(L(`feels like ${deg(wx.feels_c)}`, `体感 ${deg(wx.feels_c)}`));
    if (num(wx.humidity_pct)) tip.push(L(`humidity ${Math.round(wx.humidity_pct)}%`, `湿度 ${Math.round(wx.humidity_pct)}%`));
    if (num(wx.wind_kmh)) tip.push(L(`wind ${Math.round(wx.wind_kmh)} km/h`, `風速 ${Math.round(wx.wind_kmh)} km/h`));
    tip.push(`Open-Meteo · ${new Date(Number(wx.ts) * 1000).toLocaleString(L(undefined, 'ja-JP'))}`);
    card.title = tip.join(' · ');
    tick();
  };

  // a tab coming back asks again only once the last answer is a minute old:
  // the file changes every 10 minutes, and switching tabs shouldn't refetch it
  let asked = 0;
  const refresh = async () => {
    if (document.hidden) return;
    asked = Date.now();
    try {
      const r = await fetch('/weather.json?t=' + Date.now(), { cache: 'no-store' });
      const d = r.ok ? await r.json() : null;
      // age by the server's Date header, so a wrong client clock can't
      // hide fresh weather (same as the now-playing card)
      const date = Date.parse(r.headers.get('Date') || '');
      const now = (Number.isFinite(date) ? date : Date.now()) / 1000;
      wx = d && num(d.temp_c) && now - Number(d.ts || 0) < WX_STALE_S ? d : null;
    } catch (_) {
      // keep what is shown through a blip; a stale file clears it next time
      if (wx && Date.now() / 1000 - Number(wx.ts || 0) >= WX_STALE_S) wx = null;
    }
    render();
  };

  render();
  refresh();
  setInterval(refresh, WX_POLL_MS);
  setInterval(tick, 5000);
  document.addEventListener('visibilitychange', () => {
    if (Date.now() - asked >= 60000) refresh();
  });
}
