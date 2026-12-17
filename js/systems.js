import { escHtml } from './utils.js';
import { L, JA } from './i18n.js?v=abb6008a40';
import { neofetchData, rackData } from './systems-data.js?v=57248ec8c4';

export function initSystems(statusFeed) {
  // ---------- THE MACHINES : one index, one terminal ------------
  // The 3D stack (concept/rack/rack3d.js) stands on the left; on the right every
  // machine has a name in one short index, and the one picked shows its neofetch
  // sheet in the terminal under it. The index runs the rack top to bottom, as
  // rackData has it, then every sheet the rack does not hold, by group. A rack
  // unit with no sheet yet (the reserves) gets a short one made from its entry,
  // so a pick never lands on an empty screen.
  // The stack hears about it through events on #rackView: this sends rack:select
  // (a machine picked by hand), rack:hover and rack:filter, and takes rack:pick (a
  // machine clicked in 3D) and rack:point (one under the pointer there).
  const rackView  = document.getElementById('rackView');
  const hostIndex = document.getElementById('hostIndex');
  const nPanes    = document.getElementById('nPanes');
  const hostNote  = document.getElementById('hostNote');
  const rackLegend = document.getElementById('rackLegend');
  if (!hostIndex || !nPanes) return;

  // raw sheets use inline <span style="color:..."> and occasionally a
  // malformed <span/> as the closer: we sanitize on inject.
  // Sheets are hand-transcribed snapshots. Entries with a `live` id get
  // their volatile figures (uptime, memory, cpu, temperature, storage,
  // pool/disk/fan health, ports, traffic, service counts) rewritten
  // from status.json; those spans carry .nlive so the dotted underline
  // says which numbers are current and which are from the dump.
  const sanitize = s => s.replace(/<span\/>/g, '</span>');

  const STATE_LABEL = JA ? { on: '稼働中', standby: 'オンデマンド', off: '予備' } : { on: 'online', standby: 'on demand', off: 'reserve' };
  const UNITS = 8;   // under a LACK table's top: a ninth would not fit
  const uspan = (low, high) => (low === high ? `U${low}` : `U${low}–${high}`);
  const TABLE_JA = { upper: '上段', lower: '下段' };
  const where = (unit) => (unit.table === 'top' ? L('on top of the rack', 'ラックの上')
    : L(`${unit.table} LACK`, `${TABLE_JA[unit.table] || unit.table}の LACK`) + ` · ${uspan(unit.at, unit.at + unit.u - 1)}`);
  const emit = (type, detail) => rackView?.dispatchEvent(new CustomEvent(type, { detail }));

  // the machines in daily use carry a mark; the page opens on the main server
  const MAIN = ['kira', 'aoi', 'vanta', 'chimera'];
  const OPEN = 'chimera';
  const GROUPS = [
    { id: 'rack',    label: L('Rack', 'ラック') },
    { id: 'server',  label: L('Server', 'サーバー') },
    { id: 'desktop', label: L('Desktop', 'デスクトップ') },
    { id: 'mobile',  label: L('Mobile', 'モバイル') },
  ];

  const sheetOf = new Map(neofetchData.map(e => [e.id, e]));
  const inRack = new Set(rackData.map(u => u.neofetch).filter(Boolean));
  const loose = neofetchData.filter(e => !inRack.has(e.id));
  const isMain = h => MAIN.includes(h.id);
  const mainsFirst = list => [...list.filter(isMain), ...list.filter(h => !isMain(h))];
  const hosts = [
    ...rackData.map(unit => ({ id: unit.id, group: 'rack', label: unit.id, unit, sheet: sheetOf.get(unit.neofetch) || null })),
    ...loose.map(e => ({ id: e.id, group: e.group, label: e.tab, unit: null, sheet: e })),
  ];
  // an entry with an unknown group still shows up, in a trailing bucket
  const buckets = [...GROUPS, { id: null, label: L('Other', 'その他') }]
    .map(g => {
      const items = hosts.filter(h => (g.id ? h.group === g.id : !GROUPS.some(x => x.id === h.group)));
      return { label: g.label, items: g.id === 'rack' ? items : mainsFirst(items) };
    })
    .filter(b => b.items.length);

  // ---- the terminal: a pane per machine ----
  // The widest line sets the type, so every sheet fills the terminal's width. Live
  // figures can make a line longer than the dump had it, never shorter than the
  // widest before, so the type only ever steps down and does not jitter.
  const widest = (text) => Math.max(0, ...text.split('\n').map(l => [...l].length));
  const fit = (pane) => {
    const info = pane.querySelector('.nterm__info');
    const head = Number(pane.dataset.head) || 0;
    const wide = info ? widest(info.textContent) : widest(pane.querySelector('.nterm__body').textContent);
    const cols = Math.max(40, Number(pane.dataset.cols) || 0, head + wide);
    if (cols === Number(pane.dataset.cols)) return;
    pane.dataset.cols = cols;
    pane.style.setProperty('--cols', cols + 1);
    if (info) pane.style.setProperty('--info', cols - head + 1);
  };

  // A sheet is a logo with the info beside it. Where the info starts in a column of
  // its own (at the user@host line, with nothing of the logo running into it), the
  // two are split apart: side by side they read as before, and a terminal too narrow
  // for both sets the logo over the info instead of cutting the info off. The blank
  // lines that only line the two up are kept apart, so they can drop out there.
  const split = (pane) => {
    const pre = pane.querySelector('.nterm__body');
    const lines = pre.textContent.split('\n').map(l => [...l]);
    const head = lines.slice(0, 4).map(l => l.join('').search(/\S+@\S/)).find(c => c > 0);
    if (!(head > 0) || lines.some(l => l.length >= head && l[head - 1].trim())) return;
    const rows = { logo: lines.map(() => []), info: lines.map(() => []) };
    let line = 0, col = 0;
    const sideAt = () => (col < head ? 'logo' : 'info');
    // a piece of text, or an empty live cell, under copies of the spans it sat in
    const place = (node, chain, side) => {
      let top = node;
      for (let i = chain.length - 1; i >= 0; i--) {
        const copy = chain[i].cloneNode(false);
        copy.append(top);
        top = copy;
      }
      rows[side][line].push(top);
    };
    const walk = (node, chain) => {
      if (node.nodeType === Node.TEXT_NODE) {
        let buf = '', side = sideAt();
        const flush = () => { if (buf) place(document.createTextNode(buf), chain, side); buf = ''; };
        for (const ch of node.data) {
          if (ch === '\n') { flush(); line++; col = 0; side = sideAt(); continue; }
          if (sideAt() !== side) { flush(); side = sideAt(); }
          buf += ch;
          col++;
        }
        flush();
      } else if (node.nodeType === Node.ELEMENT_NODE) {
        if (!node.textContent) place(node.cloneNode(true), chain, sideAt());
        else for (const child of node.childNodes) walk(child, [...chain, node]);
      }
    };
    for (const child of pre.childNodes) walk(child, []);

    const block = (name) => {
      const el = document.createElement('span');
      el.className = `nterm__${name}`;
      const text = rows[name].map(r => r.map(n => n.textContent).join(''));
      const first = text.findIndex(t => t.trim()), last = text.findLastIndex(t => t.trim());
      let pad = null;
      const padEl = () => pad || (pad = el.appendChild(Object.assign(document.createElement('span'), { className: 'nterm__pad' })));
      rows[name].forEach((nodes, i) => {
        const outside = i < first || i > last;
        if (i > 0) (i <= first || i > last ? padEl() : el).append('\n');
        if (outside) padEl().append(...nodes);
        else { pad = null; el.append(...nodes); }
      });
      return el;
    };
    pre.replaceChildren(block('logo'), block('info'));
    pre.classList.add('is-split');
    pane.dataset.head = head;
    pane.style.setProperty('--head', head);
  };
  const paneOf = (host) => {
    const pane = document.createElement('div');
    pane.className = 'nterm';
    pane.dataset.pane = host.id;
    const { sheet, unit } = host;
    let title, body, badge = '';
    if (sheet) {
      title = sheet.title;
      body = sanitize(sheet.content);
      if (sheet.live) {
        pane.dataset.liveHost = sheet.live;
        pane.dataset.liveState = 'off';
        if (sheet.memTotal) pane.dataset.memTotal = String(sheet.memTotal);
        badge = '<span class="nterm__live" data-live="badge">snapshot</span>';
      }
    } else {
      // no sheet yet: what the inventory knows, set the way the sheets are
      const key = (k, v) => `<span class="nterm__key">${k}:</span> ${escHtml(v)}`;
      title = `${unit.id} // ${unit.role} · no sheet yet`;
      body = [
        escHtml(unit.id),
        `<span class="nterm__key">${'-'.repeat(unit.id.length)}</span>`,
        key('Chassis', unit.chassis || 'unknown'),
        key('Place', where(unit)),
        key('State', unit.state === 'off' ? 'reserve, racked and powered off' : STATE_LABEL[unit.state]),
      ].join('\n');
    }
    pane.innerHTML = `
      <div class="nterm__bar">
        <span class="nterm__dot"></span><span class="nterm__dot"></span><span class="nterm__dot"></span>
        <span class="nterm__title">${title}</span>
        ${badge}
      </div>
      <pre class="nterm__body">${body}</pre>
    `;
    split(pane);
    fit(pane);
    return pane;
  };
  nPanes.append(...hosts.map(paneOf));
  const panes = Array.from(nPanes.children);

  // ---- the index ----
  buckets.forEach(bucket => {
    const label = document.createElement('span');
    label.className = 'hosts__grp';
    label.setAttribute('aria-hidden', 'true');
    label.textContent = bucket.label;
    const set = document.createElement('div');
    set.className = 'hosts__set';
    for (const host of bucket.items) {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'host' + (isMain(host) ? ' host--main' : '');
      b.dataset.host = host.id;
      b.setAttribute('aria-pressed', 'false');
      if (host.unit) {
        b.dataset.state = host.unit.state;
        b.title = `${where(host.unit)} · ${host.unit.chassis || ''}`;
        b.setAttribute('aria-label', `${host.id}, ${where(host.unit)}, ${STATE_LABEL[host.unit.state]}`);
        b.innerHTML = `<span class="host__led"></span>${escHtml(host.label)}`;
      } else {
        b.textContent = host.label;
      }
      set.appendChild(b);
    }
    hostIndex.append(label, set);
  });
  const hostEls = Array.from(hostIndex.querySelectorAll('.host'));
  // the rack's lamps wake from the top down
  hostEls.filter(el => el.dataset.state).forEach((el, i) => el.style.setProperty('--i', i));

  // ---- live figures from the checkmk feed ---------------------
  // Only the .nlive spans are rewritten — the rest of a sheet stays
  // the hand-transcribed dump. When the probe is missing or the host
  // is down, every cell falls back to its dump value and the pane
  // drops the "live" marking, so nothing on screen ever claims to be
  // current when it is not.
  const livePanes = Array.from(nPanes.querySelectorAll('.nterm[data-live-host]'));
  if (livePanes.length) {
    const fmtUptime = (s) => {
      const t = Math.max(0, Math.floor(Number(s) || 0));
      const d = Math.floor(t / 86400), h = Math.floor((t % 86400) / 3600), m = Math.floor((t % 3600) / 60);
      const unit = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
      const out = [];
      if (d) out.push(unit(d, 'day'));
      if (d || h) out.push(unit(h, 'hour'));
      out.push(unit(m, 'min'));
      return out.join(', ');
    };
    // sheet palette: green / amber / red, same hexes the dumps use
    const band = (v, warn, crit) => v >= crit ? '#da0a0a' : v >= warn ? '#e5c07b' : '#06e236';
    const fmtAge = (ts) => {
      const a = Math.max(0, Math.floor(Date.now() / 1000) - Number(ts || 0));
      return a < 60 ? `${a}s` : a < 3600 ? `${Math.floor(a / 60)}m`
           : a < 86400 ? `${Math.floor(a / 3600)}h` : `${Math.floor(a / 86400)}d`;
    };

    const fmtGib = (g) => g >= 1024 ? `${(g / 1024).toFixed(2)} TiB` : `${g.toFixed(2)} GiB`;

    let feedTs = 0;

    const paint = (data) => {
      feedTs = Number((data && data.ts) || 0);
      const hosts = (data && Array.isArray(data.hosts)) ? data.hosts : [];

      livePanes.forEach(pane => {
        const h = hosts.find(x => x && x.name === pane.dataset.liveHost) || null;
        const cells = Array.from(pane.querySelectorAll('.nlive'));
        const badge = pane.querySelector('[data-live="badge"]');

        // remember the dump value once, then always start from it
        cells.forEach(el => {
          if (el.dataset.snap === undefined) {
            el.dataset.snap = el.textContent;
            el.dataset.snapColor = el.style.color || '';
          }
          el.textContent = el.dataset.snap;
          el.style.color = el.dataset.snapColor;
        });

        const put = (key, text, color) => {
          pane.querySelectorAll(`.nlive[data-live="${key}"]`).forEach(el => {
            el.textContent = text;
            if (color) el.style.color = color;
          });
        };

        if (!h || String(h.state).toLowerCase() !== 'up') {
          pane.dataset.liveState = 'off';
          if (badge) {
            badge.dataset.state = h ? 'down' : 'off';
            badge.textContent = h ? `${h.state || 'down'}` : 'snapshot';
          }
          return;
        }

        pane.dataset.liveState = 'on';
        const crit = Number(h.svc_crit) || 0, warn = Number(h.svc_warn) || 0;
        if (badge) {
          badge.dataset.state = crit > 0 ? 'crit' : warn > 0 ? 'warn' : 'on';
          badge.dataset.svc = crit > 0 ? `${crit} crit` : warn > 0 ? `${warn} warn` : '';
        }

        if (h.uptime_s != null) put('uptime', fmtUptime(h.uptime_s));

        // the feed ships absolute memory when the check reports bytes;
        // where it only knows the percentage, fall back to that percent
        // of the installed memory from the sheet
        const memPct = Number(h.mem_pct);
        const usedGib = Number(h.mem_used_gib), totalGib = Number(h.mem_total_gib);
        const memTotal = totalGib > 0 ? totalGib : Number(pane.dataset.memTotal);
        if (totalGib > 0) put('mem-total', `${totalGib.toFixed(2)} GiB`);
        if (isFinite(memPct)) {
          put('mem-pct', `${memPct.toFixed(1)}%`, band(memPct, 75, 90));
          if (usedGib > 0) put('mem-used', `${usedGib.toFixed(2)} GiB`);
          else if (memTotal > 0) put('mem-used', `${(memTotal * memPct / 100).toFixed(2)} GiB`);
        }

        const cpu = Number(h.cpu_pct);
        if (isFinite(cpu)) {
          const load = Number(h.load1);
          put('cpu', `${cpu.toFixed(1)}%` + (isFinite(load) ? ` (load ${load.toFixed(2)})` : ''),
              band(cpu, 60, 85));
        }

        const temp = Number(h.temp_c);
        if (isFinite(temp) && h.temp_c != null) put('temp', `[${temp.toFixed(0)} °C]`, band(temp, 75, 85));
        if (isFinite(temp) && h.temp_c != null) put('temp-c', `${temp.toFixed(1)} °C`, band(temp, 60, 75));
        const diskTemp = Number(h.disk_temp_c);
        if (isFinite(diskTemp) && h.disk_temp_c != null) put('disk-temp', `${diskTemp.toFixed(0)} °C`, band(diskTemp, 45, 55));

        // filesystem the probe watches — the root fs on the hypervisors,
        // the data volumes summed on the NAS
        const fsUsed = Number(h.fs_used_gib), fsTotal = Number(h.fs_total_gib);
        if (fsTotal > 0 && isFinite(fsUsed)) {
          const pct = isFinite(Number(h.fs_pct)) && h.fs_pct != null ? Number(h.fs_pct) : fsUsed / fsTotal * 100;
          put('disk-used', fmtGib(fsUsed));
          put('disk-total', fmtGib(fsTotal));
          put('disk-pct', `${pct.toFixed(pct < 10 ? 1 : 0)}%`, band(pct, 75, 90));
        }

        // n of m healthy — anything short of all is a fault, not a level
        const ratio = (key, ok, total, word) => {
          const o = Number(ok), t = Number(total);
          if (t > 0 && isFinite(o)) put(key, `${o}/${t} ${word}`, o >= t ? '#06e236' : '#da0a0a');
        };
        ratio('pools', h.pools_ok, h.pools_total, 'online');
        ratio('disks', h.disks_ok, h.disks_total, 'healthy');
        ratio('fans',  h.fans_ok,  h.fans_total,  'ok');
        ratio('ports', h.ports_up, h.ports_monitored, 'up');

        const traffic = Number(h.traffic_bps);
        if (isFinite(traffic) && h.traffic_bps != null) {
          put('traffic', traffic >= 1e9 ? `${(traffic / 1e9).toFixed(2)} Gbit/s` : `${(traffic / 1e6).toFixed(2)} Mbit/s`);
        }

        if (h.svc_ok != null) {
          const ok = Number(h.svc_ok) || 0;
          put('svc', `${ok} ok` + (warn ? ` · ${warn} warn` : '') + (crit ? ` · ${crit} crit` : ''),
              crit ? '#da0a0a' : warn ? '#e5c07b' : '#06e236');
        }
      });

      livePanes.forEach(fit);
      tickBadges();
    };

    // the badge carries the feed age and, when the host has failing
    // services, how many — the sheet itself stays a spec sheet
    const tickBadges = () => {
      livePanes.forEach(pane => {
        const badge = pane.querySelector('[data-live="badge"]');
        if (!badge || pane.dataset.liveState !== 'on') return;
        badge.textContent = `live · ${fmtAge(feedTs)}` + (badge.dataset.svc ? ` · ${badge.dataset.svc}` : '');
      });
    };

    statusFeed.subscribe(paint);
    setInterval(tickBadges, 1000);
  }

  // ---- drive lights ----
  // Each poll writes the next stretch of flicker for every rack host that reported in,
  // more of it the busier the host. No fresh figure, no flicker: the lamp just stands.
  const flicker = (load, span) => {
    const marks = Array.from({ length: 6 + Math.round(load * 18) }, () => Math.random() * (span - 300)).sort((a, b) => a - b);
    const frames = [{ offset: 0, opacity: 1 }];
    let free = 0;
    for (const at of marks) {
      if (at < free) continue;
      for (const [dt, opacity] of [[0, 1], [30, .25], [90, 1], [130, .4], [190, 1]]) frames.push({ offset: (at + dt) / span, opacity });
      free = at + 190;
    }
    frames.push({ offset: 1, opacity: 1 });
    return frames;
  };
  const rackEls = hostEls.filter(el => el.dataset.state);
  if (!window.LUCYA_LITE && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    const running = new Map();
    statusFeed.subscribe((data) => {
      const fresh = data && Date.now() / 1000 - Number(data.ts || 0) <= 120;
      const live = (fresh && data.hosts) || [];
      rackEls.forEach(el => {
        running.get(el)?.cancel();
        running.delete(el);
        const h = live.find(x => x?.name === el.dataset.host);
        if (String(h?.state).toLowerCase() !== 'up') return;
        const load = Math.min(1, (Number(h.cpu_pct) || 0) / 100);
        running.set(el, el.querySelector('.host__led').animate(flicker(load, statusFeed.every), { duration: statusFeed.every }));
      });
    });
  }

  // under the stage: how many machines there are in all, and how full the rack is
  const countEl = document.getElementById('rackCount');
  if (countEl) {
    const racked = rackData.filter(u => u.table !== 'top');
    const used = racked.reduce((s, u) => s + u.u, 0);
    countEl.textContent = L(`${hosts.length} MACHINES · RACK ${used} / ${2 * UNITS}U`, `${hosts.length} 台 · ラック ${used} / ${2 * UNITS}U`);
  }

  // ---- under the terminal: where a rack machine sits, and what it is for ----
  // (a made-up sheet already says where and what, so it only gets the note)
  const renderNote = (host) => {
    if (!hostNote) return;
    const { unit, sheet } = host;
    if (!unit) {
      hostNote.removeAttribute('data-state');
      hostNote.textContent = '';
      return;
    }
    hostNote.dataset.state = unit.state;
    hostNote.innerHTML =
      (sheet ? `<span class="hostnote__meta"><span class="host__led"></span><span>${escHtml(STATE_LABEL[unit.state])} · ${escHtml(where(unit))} · ${escHtml(unit.chassis || L('spec pending', '仕様は未定'))}</span></span>` : '') +
      escHtml(L(unit.note, unit.noteJa || unit.note) || '');
  };

  // the whole sheet, logo and all, a line at a time: each line its pieces of text with
  // the colour they are printed in ('' where the sheet gives none)
  const runsOf = (html) => {
    const tpl = document.createElement('template');
    tpl.innerHTML = html;
    const lines = [[]];
    const walk = (node, color) => {
      for (const child of node.childNodes) {
        if (child.nodeType === Node.TEXT_NODE) {
          child.data.split('\n').forEach((piece, i) => {
            if (i) lines.push([]);
            if (piece) lines[lines.length - 1].push([piece, color]);
          });
        } else if (child.nodeType === Node.ELEMENT_NODE) {
          walk(child, child.style?.color || color);
        }
      }
    };
    walk(tpl.content, '');
    return lines;
  };

  // a machine outside the rack with a model of its own, for the stage to show in the
  // rack's place: the model's name, and for its display the info half of its sheet and
  // the whole sheet in its colours
  const asideOf = (host) => {
    if (host.unit || !host.sheet?.model) return null;
    const pane = panes.find(p => p.dataset.pane === host.id);
    const text = (pane?.querySelector('.nterm__info') || pane?.querySelector('.nterm__body'))?.textContent || '';
    return { model: host.sheet.model, name: host.id, lines: text.split('\n'), runs: runsOf(host.sheet.content || '') };
  };

  let currentId = null;
  // opts.focus follows keyboard stepping and opts.hand says a person picked it here,
  // which the 3D stack turns to (for a machine outside the rack, it shows that one's
  // own model in its place, or else turns back to the whole). The initial selection
  // passes neither, so the stack opens on the whole.
  // Nothing here scrolls: a pick never moves the page.
  const select = (id, opts) => {
    const o = opts || {};
    const host = hosts.find(h => h.id === id);
    if (!host) return;
    if (id !== currentId) {
      currentId = id;
      hostEls.forEach(el => {
        const on = el.dataset.host === id;
        el.classList.toggle('is-active', on);
        el.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      panes.forEach(p => p.classList.toggle('is-active', p.dataset.pane === id));
      renderNote(host);
    }
    if (o.focus) hostEls.find(el => el.dataset.host === id)?.focus();
    if (o.hand) emit('rack:select', { unit: host.unit, aside: asideOf(host) });
  };

  hostIndex.addEventListener('click', (e) => {
    const btn = e.target.closest('.host');
    if (btn) select(btn.dataset.host, { hand: true });
  });
  // the 3D stack shows where a machine is while the pointer rests on it here
  let hovered = null;
  const hoverTo = (id) => {
    if (id === hovered) return;
    hovered = id;
    emit('rack:hover', { unit: rackData.find(u => u.id === id) || null });
  };
  hostIndex.addEventListener('pointerover', (e) => {
    if (e.pointerType === 'mouse') hoverTo(e.target.closest('.host')?.dataset.host || null);
  });
  hostIndex.addEventListener('pointerleave', () => hoverTo(null));
  rackView?.addEventListener('rack:pick', (e) => select(e.detail.id));
  rackView?.addEventListener('rack:point', (e) => {
    rackEls.forEach(el => el.classList.toggle('is-hover', el.dataset.host === e.detail.id));
  });

  // arrow keys step through the index. stopPropagation keeps set-nav
  // (window-level keydown) from swapping panels while we're in here.
  const STEP = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 };
  hostIndex.addEventListener('keydown', (e) => {
    const step = STEP[e.key];
    if (!step || !e.target.closest('.host')) return;
    e.preventDefault();
    e.stopPropagation();
    let i = hostEls.findIndex(el => el.dataset.host === currentId);
    // walk past machines the legend filter has dimmed out
    for (let n = i + step; n >= 0 && n < hostEls.length; n += step) {
      if (!hostEls[n].classList.contains('is-dim')) { i = n; break; }
    }
    select(hostEls[i].dataset.host, { focus: true, hand: true });
  });

  // ---- the legend under the stack doubles as a state filter ----
  if (rackLegend) {
    const active = new Set(['on', 'standby', 'off']);
    ['on', 'standby', 'off'].forEach(state => {
      const n = rackData.filter(u => u.state === state).length;
      const chip = document.createElement('button');
      chip.type = 'button';
      chip.className = 'rackchip';
      chip.dataset.state = state;
      chip.setAttribute('aria-pressed', 'true');
      chip.innerHTML = `<span class="rackchip__led"></span>${STATE_LABEL[state]} <b>${n}</b>`;
      rackLegend.appendChild(chip);
    });
    rackLegend.addEventListener('click', (e) => {
      const chip = e.target.closest('.rackchip');
      if (!chip) return;
      const state = chip.dataset.state;
      if (active.has(state)) active.delete(state); else active.add(state);
      if (!active.size) ['on', 'standby', 'off'].forEach(s => active.add(s));
      rackLegend.querySelectorAll('.rackchip').forEach(c => {
        const on = active.has(c.dataset.state);
        c.classList.toggle('is-off', !on);
        c.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      rackEls.forEach(el => el.classList.toggle('is-dim', !active.has(el.dataset.state)));
      emit('rack:filter', { states: new Set(active) });
    });
  }

  select(hosts.some(h => h.id === OPEN) ? OPEN : hosts[0].id);
}
