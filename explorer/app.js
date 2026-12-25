'use strict';
(() => {
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
  const D = JSON.parse($('#data').textContent);
  const { trees, nodes, pairs, refs } = D;
  const versions = Object.keys(refs);
  const V = new Map(versions.map((v, i) => [v, i]));
  const names = ['Shared changes', 'Patch replay', 'Upstream match', 'Packaging', 'Comparison only'];
  const kinds = ['shared', 'replay', 'exact', 'packaging', 'baseline'];
  const kindName = (kind) => names[kinds.indexOf(kind)];
  const SRC = 'https://github.com/0-gio/linux';
  const ATLAS = 'https://github.com/0-gio/kernel-atlas/blob/' + D.revision;
  const fmt = (n) => n.toLocaleString('en-US');
  const compact = (n) =>
    n >= 1e6 ? +(n / 1e6).toFixed(2) + 'M' : n >= 1000 ? +(n / 1e3).toFixed(1) + 'k' : fmt(n);
  const plural = (n, word) => fmt(n) + ' ' + word + (n === 1 ? '' : 's');
  const maxmin = (x, a, b) => Math.max(a, Math.min(b, x));
  const uniq = (arr) => [...new Set(arr)];
  const esc = (s) =>
    String(s).replace(
      /[&<>"']/g,
      (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]
    );
  const norm = (text) =>
    String(text)
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '');
  const short = (id) => id.slice(0, 9);
  const nice = (model) =>
    model
      .replace(/^fritzbox/i, 'FRITZ!Box')
      .replace(/^fritzrepeater/i, 'FRITZ!Repeater')
      .replace(/^fritzwlan/i, 'FRITZ!WLAN')
      .replace(/^fritzpowerline/i, 'FRITZ!Powerline')
      .replace(/^fritzmesh/i, 'FRITZ!Mesh')
      .replace(/^fritzsmart/i, 'FRITZ!Smart')
      .replace(/^(FRITZ!.*)$/i, (s) =>
        s
          .split('-')
          .map((p, i) =>
            !i
              ? p
              : /^(ax|lte|usb|dsl|vdsl|ac|xgs|5g|a|b|e|wlan|pro|ii|iii)$/i.test(p)
                ? p.toUpperCase()
                : p.slice(0, 1).toUpperCase() + p.slice(1)
          )
          .join(' ')
      );
  const series = (v) => (v.startsWith('Chromium') ? 'ChromiumOS' : v.split('.').slice(0, 2).join('.'));
  const baseLabel = (v) => (v.startsWith('Chromium') ? v : 'Linux ' + v);
  const collator = new Intl.Collator('en', { numeric: true, sensitivity: 'base' });
  const order = (a, b) => collator.compare(a, b);
  const lines = (m, type) => (type === 'files' ? m[4] : type === 'all' ? m[0] + m[1] : m[2] + m[3]);
  const add = (a, b) => a.map((v, i) => v + b[i]);
  const empty = [0, 0, 0, 0, 0, 0];
  const dir = (a, b) => {
    const d = pairs[a < b ? a + b : b + a];
    if (!d || a < b) return d;
    // A reverse comparison can align repeated lines differently.
    return d.length === 10 ? [d[6], d[7], d[8], d[9], d[4], d[5]] : [d[1], d[0], d[3], d[2], d[4], d[5]];
  };
  const idList = Object.keys(trees);
  const byBase = Object.fromEntries(versions.map((v) => [v, []]));
  const byStage = {};
  const recs = [];
  const byRecord = new Map();
  const prefix = (id) => idList.find((k) => k.startsWith(id));
  for (const id of idList) {
    const t = trees[id];
    t.id = id;
    t.records.sort((a, b) => order(a.models[0], b.models[0]) || order(a.firmware, b.firmware));
    t.vendors = uniq(t.records.map((r) => r.vendor));
    t.models = uniq(t.records.flatMap((r) => r.models.map(nice)));
    t.search = [
      baseLabel(t.v),
      kindName(t.evidence),
      t.markers.target || '',
      t.markers.sdk || '',
      t.markers.catalogue_chips || '',
    ].map(norm);
    t.identifiers = [t.hash, t.tip, t.branch, refs[t.v], ...t.path.map((n) => nodes[n].sha)].map(norm);
    for (const r of t.records) {
      r.search = [r.vendor, ...r.models, r.source, r.version].map(norm);
      r.identifiers = [r.id, r.pub, r.tag].map(norm);
      (/^[a-f0-9]{40}$/i.test(r.firmware) ? r.identifiers : r.search).push(norm(r.firmware));
      recs.push(r);
      byRecord.set(r.id, { id, r });
    }
    byBase[t.v].push(id);
    for (const n of t.path) (byStage[n] ??= []).push(id);
  }
  const vendors = uniq(recs.map((r) => r.vendor)).sort(order);
  const sdks = uniq(idList.map((k) => trees[k].markers.sdk).filter(Boolean)).sort(order);
  const presets = {
    featured: {
      title: 'Featured pairs',
      text: 'Four forks across Linux releases',
      ids: ['4a535c', '3ee236', '960c41', 'd9f05e', '7fabf3', '13fb40', '6233f6', '10b336'].map(prefix),
    },
    devices: {
      title: 'Device comparisons',
      text: 'Models and firmware on shared bases',
      ids: ['cc6b05', '4666e9', '8d7258', '20ce5f', '749fcf', '05454e', '789f28', '78475c'].map(prefix),
    },
    replay: {
      title: 'Patch replays',
      text: 'Trees with an ordered patch series',
      ids: idList.filter((id) => trees[id].evidence === 'replay'),
    },
    all: { title: 'All baselines', text: 'Every kernel, in version order', ids: idList },
  };
  const metrics = { source: 'Source lines', all: 'All text lines', files: 'Files changed' };
  const scales = { sqrt: 'Square root', linear: 'Linear', steps: 'Equal steps' };
  const icons = {
    skyline: 'M3 20V11H8V20M8 20V4H14V20M14 20V8H20V20M2 20H22',
    list: 'M8 6H21M8 12H21M8 18H21M3 6H4M3 12H4M3 18H4',
    compare: 'M3 7H20M16 3L20 7L16 11M21 17H4M8 13L4 17L8 21',
    help: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9a3 3 0 1 1 5 2.2Q12 12.4 12 14M12 17v.2',
    out: 'M5 19 19 5M6 5H19V18',
    search: 'M17.5 10.5A7 7 0 1 1 3.5 10.5A7 7 0 1 1 17.5 10.5M16 16L21 21',
    sliders:
      'M3 7H7M11 7H21M3 17H13M17 17H21M9 5a2 2 0 1 1 0 4 2 2 0 1 1 0-4M15 15a2 2 0 1 1 0 4 2 2 0 1 1 0-4',
    download: 'M12 3V16M7 11L12 16L17 11M4 16V21H20V16',
    down: 'M5 9L12 16L19 9',
    next: 'M9 5L16 12L9 19',
    prev: 'M15 5L8 12L15 19',
    close: 'M5 5L19 19M5 19L19 5',
    more: 'M4 12H20M12 4V20',
    less: 'M4 12H20',
    tree: 'M5 8V16M8 6H13Q18 6 18 12V16M2 5a3 3 0 1 1 6 0 3 3 0 1 1-6 0M2 19a3 3 0 1 1 6 0 3 3 0 1 1-6 0M15 19a3 3 0 1 1 6 0 3 3 0 1 1-6 0',
    layers: 'M2 7L12 2L22 7L12 12ZM2 12L12 17L22 12M2 17L12 22L22 17',
    height: 'M5 3V21M2 6L5 3L8 6M2 18L5 21L8 18M12 4H22M12 12H18M12 20H22',
    expand: 'M3 9V3H9M15 3H21V9M3 15V21H9M21 15V21H15',
    shrink: 'M3 9H9V3M15 3V9H21M3 15H9V21M15 21V15H21',
    copy: 'M8 8H20V21H8ZM4 16V3H16',
    pin: 'M6 4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v17l-6-4-6 4z',
    link: 'M10 14L14 10M8 11L5 14a4 4 0 1 0 5 5L14 15M10 9L14 5a4 4 0 1 1 5 5L16 13',
    check: 'M4 12L10 18L20 6',
    info: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 11V17M12 7V7.2',
    arrow: 'M3 12H21M15 6L21 12L15 18',
    back: 'M21 12H3M9 6L3 12L9 18',
    sort: 'M4 9L8 5L12 9M8 5V19M20 15L16 19L12 15M16 5V19',
    inspect: 'M3 5H21V19H3ZM14 5V19',
    dot: 'M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
    size: 'M4 20V12M12 20V4M20 20V8',
    axis: 'M3 4V20H21M7 16L13 7L20 5',
    reset: 'M4 10a8 8 0 1 1 2 8M4 4V10H10',
    github:
      'M12 1a11 11 0 0 0-3.47 21.44c.55.1.75-.24.75-.53v-2.05c-3.06.67-3.7-1.3-3.7-1.3-.5-1.27-1.22-1.61-1.22-1.61-1-.69.08-.68.08-.68 1.1.08 1.69 1.14 1.69 1.14.98 1.68 2.58 1.19 3.2.91.1-.71.39-1.19.7-1.46-2.43-.28-4.99-1.22-4.99-5.44 0-1.2.43-2.18 1.14-2.95-.12-.28-.5-1.4.1-2.91 0 0 .92-.3 3.02 1.12a10.47 10.47 0 0 1 5.5 0c2.1-1.42 3.02-1.12 3.02-1.12.6 1.51.22 2.63.11 2.91a4.26 4.26 0 0 1 1.13 2.95c0 4.23-2.57 5.15-5.01 5.42.4.34.74 1 .74 2.03v3.02c0 .29.2.64.76.53A11 11 0 0 0 12 1Z',
  };
  function icon(name, cls = '') {
    return (
      '<svg aria-hidden="true" viewBox="0 0 24 24" class="icon ' +
      cls +
      '"><path d="' +
      icons[name] +
      '"' +
      (name === 'github' ? ' fill="currentColor" stroke="none"' : '') +
      '/></svg>'
    );
  }
  $$('i[data-icon]').forEach((i) => (i.outerHTML = icon(i.dataset.icon, i.className)));
  $('#method').href = ATLAS + '/genealogy/METHOD.md';
  $('#offline').hidden = !['https:', 'http:'].includes(location.protocol);
  const ext = (url, label, cls = 'jump') =>
    '<a class="' +
    cls +
    '" href="' +
    esc(url) +
    '" target="_blank" rel="noopener noreferrer">' +
    esc(label) +
    icon('out', 'out') +
    '</a>';
  const cLink = (sha, label, cls = 'hash jump') => ext(SRC + '/commit/' + sha, label || short(sha), cls);
  const diffLink = (a, b, label, cls) => ext(SRC + '/compare/' + a + '..' + b, label, cls);
  const btn = (action, body, key = '', cls = 'button', attrs = '') =>
    '<button class="' +
    cls +
    '" data-action="' +
    action +
    '" data-key="' +
    esc(key) +
    '" ' +
    attrs +
    '>' +
    body +
    '</button>';
  const ib = (action, img, title, key = '', cls = 'iconbtn', disabled = false) =>
    btn(
      action,
      icon(img),
      key,
      cls,
      'aria-label="' + esc(title) + '" title="' + esc(title) + '" ' + (disabled ? 'disabled' : '')
    );
  const anchor = (id, n = 0) => trees[id].records[n] || trees[id].records[0];
  const sortedVersions = (ids) => uniq(ids.map((id) => trees[id].v)).sort((a, b) => V.get(a) - V.get(b));
  const defaults = {
    view: 'skyline',
    set: 'featured',
    base: '',
    sel: prefix('13fb40'),
    rec: '',
    alias: 0,
    node: '',
    segment: '',
    metric: 'source',
    scale: 'sqrt',
    depth: 'compact',
    filter: '',
    vendor: '',
    series: '',
    kind: '',
    ay: '',
    by: '',
    ar: '',
    br: '',
    ai: 0,
    bi: 0,
    tab: 'path',
    sort: 'base',
    reverse: 0,
    pos: 0,
    page: 0,
    zoom: 0,
    wide: 0,
    fit: 0,
    pins: '',
    sdk: '',
  };
  const allowed = {
    view: ['skyline', 'compare', 'catalogue'],
    set: [...Object.keys(presets), 'duo', 'pins'],
    metric: Object.keys(metrics),
    scale: Object.keys(scales),
    depth: ['compact', 'detail'],
    base: versions,
    vendor: vendors,
    series: uniq(versions.map(series)),
    kind: kinds,
    sdk: sdks,
    tab: ['path', 'related', 'records'],
    sort: ['base', 'device', 'vendor', 'size', 'records', 'evidence'],
  };
  // Store publication IDs in the fragment. Each distinct source tree can be pinned once.
  let pinCache, pinKey;
  function pins(val = state.pins) {
    if (val === pinKey) return pinCache;
    const list = new Map();
    for (const token of val.split(',')) {
      const [rec, part] = token.split(':');
      const row = byRecord.get(rec);
      if (row) list.set(row.id, { r: row.r, alias: row.r.models[+part] ? +part : 0 });
    }
    pinKey = val;
    pinCache = list;
    return list;
  }
  function encodePins(list) {
    return [...list.values()].map(({ r, alias }) => r.id + (alias ? ':' + alias : '')).join(',');
  }
  function custom() {
    return state.view === 'skyline' && state.set === 'pins' && !state.base && !activeFilters().length;
  }
  function pinButton(id) {
    const chosen = pins().has(id);
    const label = (chosen ? 'Unpin ' : 'Pin ') + model(id) + (chosen ? '' : ' to a custom skyline');
    return btn(
      'pin',
      icon('pin'),
      id,
      'iconbtn flat',
      'aria-label="' + esc(label) + '" title="' + esc(label) + '" aria-pressed="' + chosen + '"'
    );
  }
  function togglePin(id) {
    const list = new Map(pins());
    const remove = list.delete(id);
    if (!remove) list.set(id, choice(id));
    state.pins = encodePins(list);
    if (!list.size && state.set === 'pins') state.set = 'all';
    toast(remove ? 'Tree unpinned' : plural(list.size, 'tree') + ' pinned');
  }
  function fromHash() {
    const s = { ...defaults };
    let [view, query] = location.hash.slice(1).split('?');
    if (allowed.view.includes(view)) s.view = view;
    const p = new URLSearchParams(query);
    for (const [k, val] of p) {
      if (k === 'view' || !Object.hasOwn(defaults, k)) continue;
      if (
        allowed[k]?.includes(val) ||
        (['ay', 'by', 'sel'].includes(k) && Object.hasOwn(trees, val)) ||
        (['node', 'segment'].includes(k) && Object.hasOwn(nodes, val)) ||
        (['rec', 'ar', 'br'].includes(k) && recs.some((r) => r.id === val))
      )
        s[k] = val;
      if (k === 'filter') s[k] = val.slice(0, 100);
      if (k === 'pins') s.pins = encodePins(pins(val));
      if (typeof defaults[k] === 'number' && /^-?\d{1,3}$/.test(val)) s[k] = +val;
    }
    s.zoom = maxmin(s.zoom, -4, 5);
    for (const [tree, key, alias] of [
      ['sel', 'rec', 'alias'],
      ['ay', 'ar', 'ai'],
      ['by', 'br', 'bi'],
    ]) {
      const r = trees[s[tree]]?.records.find((r) => r.id === s[key]);
      if (!r) s[key] = '';
      if (!r?.models[s[alias]]) s[alias] = 0;
    }
    if (!trees[s.sel].path.includes(s.node)) s.node = '';
    const chain = trees[s.sel].path;
    if (!s.node || !chain.includes(s.segment) || chain.indexOf(s.node) < chain.indexOf(s.segment))
      s.segment = '';
    if (s.set === 'duo' && (!s.ay || !s.by || s.ay === s.by)) s.set = 'featured';
    if (s.set === 'pins' && !s.pins) s.set = 'featured';
    return s;
  }
  let state = fromHash(),
    available = [],
    groups = [],
    shown = [],
    limit = 4,
    maxColumns = 4,
    pendingScroll = true;
  const hash = () => {
    const p = new URLSearchParams();
    for (const [k, val] of Object.entries(state))
      if (k !== 'view' && val !== defaults[k] && val !== '') p.set(k, val);
    return '#' + state.view + (p.size ? '?' + p : '');
  };
  function save(replace = false) {
    if (location.hash !== hash()) history[replace ? 'replaceState' : 'pushState'](null, '', hash());
  }
  const filterKeys = ['vendor', 'series', 'sdk', 'kind', 'filter'];
  const activeFilters = () => filterKeys.filter((k) => state[k]);
  // Keep dotted Linux releases intact. A short version or device number should
  // not match arbitrary substrings inside the hundreds of opaque Git IDs.
  function tokens(s) {
    return s
      .trim()
      .split(/\s+/)
      .map((w) => {
        const v = w.replace(/^linux-?v?|^v/i, '');
        return /^[2-6](?:\.\d+){1,3}$/.test(v) && versions.some((x) => versionMatches(x, v)) ? v : norm(w);
      })
      .filter(Boolean);
  }
  function versionMatches(v, w) {
    return v === w || v.startsWith(w + '.');
  }
  function hasTerm(item, w) {
    return (
      item.search.some((value) => value.includes(w)) ||
      (w.length >= 6 && item.identifiers.some((value) => value.includes(w)))
    );
  }
  function matchingRecords(t, words, vendor = '') {
    const left = words.filter((w) => (w.includes('.') ? !versionMatches(t.v, w) : !hasTerm(t, w)));
    return t.records.filter((r) => (!vendor || r.vendor === vendor) && left.every((w) => hasTerm(r, w)));
  }
  function matches(t, words, vendor = '') {
    const candidates = matchingRecords(t, words, vendor);
    // Prefer the actual matching publication, especially for trees reused by several OEMs.
    return (
      candidates.find((r) => words.length && words.every((w) => w.includes('.') || hasTerm(r, w))) ||
      candidates[0]
    );
  }
  function filtered(s) {
    const words = tokens(s.filter);
    return idList.filter((k) => {
      const t = trees[k];
      return (
        (!s.series || series(t.v) === s.series) &&
        (!s.kind || t.evidence === s.kind) &&
        (!s.sdk || t.markers.sdk === s.sdk) &&
        matches(t, words, s.vendor)
      );
    });
  }
  // A Git tree can be reused across firmware, models and even manufacturers.
  // Keep both publications when a comparison is swapped, bookmarked or redrawn.
  function slotFor(id) {
    if (state.view !== 'compare' && !(state.set === 'duo' && !state.base && !activeFilters().length))
      return '';
    return state.ay === id ? 'a' : state.by === id ? 'b' : '';
  }
  function choice(id) {
    const t = trees[id];
    if (custom() && pins().has(id)) return pins().get(id);
    const slot = slotFor(id);
    if (slot) {
      const r = t.records.find((r) => r.id === state[slot + 'r']) || anchor(id);
      return { r, alias: state[slot + 'i'] || 0 };
    }
    const explicit = id === state.sel && t.records.find((r) => r.id === state.rec);
    if (explicit) return { r: explicit, alias: state.alias };
    const words = tokens(state.filter);
    const r = matches(t, words, state.vendor) || anchor(id);
    const alias = r.models.findIndex((m) => words.some((w) => norm(m).includes(w)));
    return { r, alias: Math.max(0, alias) };
  }
  function setChoice(slot, id, r, alias = 0) {
    state[slot + 'y'] = id;
    state[slot + 'r'] = id && r && (r !== anchor(id) || alias) ? r.id : '';
    state[slot + 'i'] = alias;
  }
  function record(id) {
    return choice(id).r;
  }
  function model(id) {
    const { r, alias } = choice(id);
    return nice(r.models[alias] || r.models[0]);
  }
  function miniature(id) {
    const label = model(id)
      .replace(/^FRITZ!Box /, '')
      .replace(/^FRITZ!Repeater /, 'Repeater ')
      .replace(/ \(.*\)$/, '');
    return label;
  }
  function clearFilters() {
    for (const k of filterKeys) state[k] = '';
    state.page = 0;
  }
  function select(id, rec = '', n = '', segment = '') {
    Object.assign(state, { sel: id, rec, node: n, segment, tab: 'path', alias: 0 });
  }
  function focus(id, rec = '', node = '') {
    if (!filtered(state).includes(id)) clearFilters();
    select(id, rec, node);
    Object.assign(state, {
      view: 'skyline',
      base: trees[id].v,
      set: 'all',
      pos: 0,
      wide: 0,
      zoom: 0,
      fit: 0,
    });
    pendingScroll = true;
  }
  function preferredPeer(id) {
    if (!id) return '';
    if (custom() && pins().size === 2 && pins().has(id)) return [...pins().keys()].find((k) => k !== id);
    const t = trees[id];
    const featured = Object.values(presets)
      .slice(0, 2)
      .map((r) => r.ids)
      .find((ids) => ids.includes(id));
    return (
      featured?.find((x) => x !== id && trees[x].v === t.v) ||
      t.peers.find((r) => r.kinds.includes('same base'))?.id ||
      t.peers[0]?.id ||
      byBase[t.v].find((x) => x !== id) ||
      ''
    );
  }
  function labelInfo(id) {
    const r = record(id);
    return r.vendor + ' ' + model(id) + ' · ' + r.firmware;
  }
  function shareView() {
    const url = new URL(location.href);
    url.hash = hash();
    const manual = () =>
      openDialog(
        'Link to this view',
        '<p>Copy this address to reopen the same selection.</p><input aria-label="Link to this view" value="' +
          esc(url.href) +
          '" readonly onfocus="this.select()">',
        'small-dialog'
      );
    if (!navigator.clipboard?.writeText) return manual();
    navigator.clipboard.writeText(url.href).then(() => toast('View link copied'), manual);
  }
  let toastTimer;
  function toast(text) {
    $('#status').textContent = text;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => ($('#status').textContent = ''), 2400);
  }

  // Build only from actual commit parents. The horizontal ruler orders releases by version.
  function branches(ids, detailed) {
    const root = { children: new Map(), ids: [], path: [] };
    for (const id of ids) {
      let p = root;
      p.ids.push(id);
      for (const n of trees[id].path) {
        if (!p.children.has(n)) p.children.set(n, { children: new Map(), ids: [], path: [n] });
        p = p.children.get(n);
        p.ids.push(id);
      }
      p.tip = id;
    }
    function compress(node) {
      // Never hide a fork. Keep the different stages of a single path accessible.
      if (!detailed && ids.length > 1) {
        while (node.children.size === 1 && !node.tip) {
          const child = [...node.children.values()][0];
          if (!child.path.length) break;
          node.path.push(...child.path);
          node.tip = child.tip;
          node.children = child.children;
        }
      }
      if (node.tip && node.children.size) {
        node.children.set('end', { children: new Map(), ids: [node.tip], path: [], tip: node.tip });
        node.tip = null;
      }
      node.steps = node.path.map((n) => nodes[n]);
      node.stats = node.steps.reduce((a, n) => add(a, n.m), empty);
      node.children = [...node.children.values()].map(compress);
      return node;
    }
    if (root.tip) {
      root.children.set('match', { children: new Map(), ids: [root.tip], path: [], tip: root.tip });
    }
    return [...root.children.values()].map(compress);
  }
  function graphLayout(group, w, h) {
    const single = group.length === 1;
    const side = w < 620 ? 14 : 19;
    const tallest = Math.max(...group.map((g) => g.ids.length));
    const minLeaf = single && !state.fit ? Math.min(145, Math.max(110, (w - 2 * side - 20) / tallest)) : 5;
    const step = Math.max((w - 2 * side) / group.length, minLeaf * tallest + 20);
    const width = Math.round(step * group.length + 2 * side);
    const gap = single
      ? Math.max(20, Math.min(step * 0.27, step - Math.min(step, Math.max(tallest * 170, 325))))
      : maxmin(step * 0.145, 16, 48);
    const span = step - gap;
    const body = group.map((g, i) => {
      const forest = branches(g.ids, state.depth === 'detail');
      const leaf = span / g.ids.length;
      return { ...g, left: side + i * step + gap / 2, forest, leaf, span };
    });
    const base = Math.round(h - 57),
      room = base - 76;
    const measure = (node, k) => {
      if (!node.path.length) return 0;
      if (state.scale === 'steps') return k;
      const value = lines(node.stats, state.metric);
      if (state.scale === 'linear') return k * value;
      return Math.max(node.children.length ? 25 : 20, k * Math.sqrt(value));
    };
    const extent = (node, k) => measure(node, k) + Math.max(0, ...node.children.map((n) => extent(n, k)));
    const extentAll = (k) => Math.max(0, ...body.flatMap((g) => g.forest.map((n) => extent(n, k))));
    let low = 0,
      high = room;
    for (let i = 0; i < 42; i++) {
      const k = (low + high) / 2;
      if (extentAll(k) > room) high = k;
      else low = k;
    }
    const cap = room / Math.max(room, extentAll(low));
    for (const g of body) {
      function place(n, left, bottom) {
        n.left = Math.round(left);
        n.end = Math.round(left + g.leaf * n.ids.length);
        n.bottom = bottom;
        n.top = bottom - measure(n, low) * cap;
        let x = left;
        for (const child of n.children) {
          place(child, x, n.top);
          x += g.leaf * child.ids.length;
        }
      }
      let x = g.left;
      for (const n of g.forest) {
        place(n, x, base);
        x += g.leaf * n.ids.length;
      }
    }
    return { body, width, base };
  }
  const textWidth = (() => {
    const context = document.createElement('canvas').getContext('2d');
    return (s, size = 13, weight = 550, font = 'Geist') => {
      context.font = weight + ' ' + size + 'px ' + font;
      return context.measureText(s).width;
    };
  })();
  function fit(s, w, size, weight = 550, font = 'Geist') {
    if (textWidth(s, size, weight, font) < w) return s;
    while (s.length > 1 && textWidth(s + '…', size, weight, font) > w) s = s.slice(0, -1);
    return s + '…';
  }
  const line = (d, thick = 1.15) => '<path class="ink" stroke-width="' + thick + '" d="' + d + '"/>';
  const circle = (x, y, r = 3.8, filled = true) =>
    '<circle cx="' +
    x +
    '" cy="' +
    y +
    '" r="' +
    r +
    '" fill="' +
    (filled ? 'black' : 'white') +
    '" stroke="black" stroke-width="1.5" pointer-events="none"/>';
  const txt = (x, y, value, size = 13, weight = 500, cls = '') =>
    '<text x="' +
    x +
    '" y="' +
    y +
    '" text-anchor="middle" dominant-baseline="central" font-size="' +
    size +
    '" font-weight="' +
    weight +
    '" class="' +
    cls +
    '">' +
    esc(value) +
    '</text>';
  const rect = (x, y, w, h, cls = '', radius = 0) =>
    '<rect x="' +
    x +
    '" y="' +
    y +
    '" width="' +
    Math.max(0, w) +
    '" height="' +
    Math.max(0, h) +
    '" rx="' +
    radius +
    '" class="' +
    cls +
    '" fill="none"/>';
  function hot(action, key, description, inner, extra = '') {
    return (
      '<g class="hot" role="button" tabindex="0" data-action="' +
      action +
      '" data-key="' +
      esc(key) +
      '" aria-label="' +
      esc(description) +
      '" ' +
      extra +
      '>' +
      inner +
      '</g>'
    );
  }
  function drawChart() {
    const port = $('.viewport'),
      svg = $('#chart');
    if (!port || !shown.length) return;
    const { body, width, base } = graphLayout(shown, port.clientWidth, port.clientHeight);
    if (width < 20 || base < 30) return;
    const unit = state.metric === 'files' ? 'files' : 'lines';
    svg.setAttribute('width', width);
    svg.style.width = width + 'px';
    svg.style.height = port.clientHeight + 'px';
    let boxes = '',
      spines = '',
      labels = '',
      points = '',
      selected = '',
      bottomLabels = '';
    let sx = 0,
      sw = 0;
    const dense = body.some((g) => g.leaf < 58);
    for (const g of body) {
      const center = g.left + g.span / 2;
      const details = g.leaf >= 58;
      const labW = g.leaf - 3;
      const duplicate = (id) => g.ids.some((j) => id !== j && miniature(id) === miniature(j));
      const small = g.leaf < 89;
      const draw = (n, atBase = false) => {
        const x = n.left,
          y = Math.round(n.top),
          end = n.end,
          b = Math.round(n.bottom),
          w = end - x,
          h = b - y,
          mid = (x + end) / 2;
        const tip = n.tip;
        const id = tip || (n.ids.includes(state.sel) ? state.sel : n.ids[0]);
        const active = n.ids.includes(state.sel) && (state.node ? n.path.includes(state.node) : !!tip);
        const v = lines(n.stats, state.metric),
          size = compact(v);
        const groupTitle =
          n.steps.length === 1 ? n.steps[0].label : n.ids.length > 1 ? 'Shared changes' : 'Change block';
        const title = tip ? labelInfo(id) : groupTitle;
        const key = tip ? id : id + '~' + n.path.at(-1) + '~' + n.path[0];
        const explain =
          title +
          ', ' +
          (n.path.length
            ? fmt(v) + ' ' + unit
            : trees[id].path.length
              ? 'ends at the shared stage'
              : 'identical to the reference');
        const chosen = active && h > 3;
        if (active) {
          sx = x;
          sw = w;
        }
        if (n.path.length && h > 0) {
          const shell = rect(x, y, w, h, 'hit');
          boxes += hot(
            'block',
            key,
            explain,
            shell,
            'data-block="' + n.path.join(',') + '" data-leaf="' + !!tip + '"'
          );
          boxes += line('M' + x + ' ' + y + 'H' + end + 'V' + b);
          spines += line('M' + x + ' ' + b + 'V' + y, 2.75);
          if (n.children.length > 1) {
            const last = n.children.at(-1).left;
            spines += line('M' + x + ' ' + y + 'H' + last, 2.75);
            points += circle(x, y, w < 26 ? 1.6 : 3.65);
          }
          if (chosen) selected += rect(x + 1.2, y + 1.2, w - 2.4, h - 2.4, 'selected-edge');
          if (state.node && active && h > 8 && w > 8)
            selected += rect(x + 4, y + 4, w - 8, h - 8, 'selected-edge');
          const unitText = state.scale === 'steps' ? plural(n.path.length, 'stage') : size;
          if (h >= 43 && w >= 120 && !tip) {
            const name = fit(groupTitle, w - 20, 12, 500);
            labels += txt(mid, (b + y) / 2 - 9, name, 12, 500);
            labels += txt(
              mid,
              (b + y) / 2 + 10,
              unitText + (state.scale === 'steps' ? '' : state.metric === 'files' ? ' files' : ' LOC'),
              12,
              500,
              'txt-mono'
            );
          } else if (h >= 20 && w > textWidth(unitText, 12, 500, 'Plex') + 11) {
            labels += txt(mid, (y + b) / 2, unitText, 12, 500, 'txt-mono');
          }
        } else if (n.path.length) {
          points += line('M' + x + ' ' + b + 'H' + end, 1.3);
        }
        if (atBase) points += circle(x, base, g.leaf < 21 ? 2.55 : 4.4);
        if (tip) {
          if (details) {
            let top = record(id).vendor,
              lower = miniature(id);
            if (duplicate(id)) {
              top = miniature(id);
              const f = record(id).firmware;
              lower = /^\d\d\.\d\d$/.test(f) ? 'FW ' + f : short(id);
              if (g.ids.some((j) => j !== id && miniature(j) === miniature(id) && record(j).firmware === f))
                lower = short(id);
            }
            const fs = small ? 11 : 12.5;
            const W = labW - (active ? 10 : 3);
            top = fit(top.toUpperCase(), W - 6, 10, 500, 'Plex');
            lower = fit(lower, W, fs, 590);
            const tw = Math.min(
              labW,
              Math.max(textWidth(top, 10, 500, 'Plex') + 21, textWidth(lower, fs, 590) + 16)
            );
            const labelY = y - 33;
            let inner = rect(
              mid - tw / 2,
              labelY - 21,
              tw,
              42,
              'tip-tag ' + (active ? 'active-tag' : 'bg'),
              4
            );
            if (active) inner += '<path d="M' + (mid - 5) + ' ' + (y - 14) + 'l5 6 5-6Z" fill="black"/>';
            inner += txt(mid, labelY - 8, top, 10, 500, 'txt-mono cap ' + (active ? 'label-active' : ''));
            inner += txt(mid, labelY + 8, lower, fs, 590, active ? 'label-active' : '');
            labels += hot(
              'block',
              id,
              explain,
              inner,
              'data-block="' + n.path.join(',') + '" data-leaf="true"'
            );
          } else {
            const smallW = maxmin(w * 0.72, 4, 11);
            points += rect(mid - smallW / 2, y - 9, smallW, 6, active ? 'active-tag' : 'bg');
            labels += hot(
              'block',
              id,
              explain,
              rect(x, y - 18, w, 18, 'hit') + circle(mid, y - 9, Math.min(3, w / 3), active),
              'data-block="' + n.path.join(',') + '" data-leaf="true"'
            );
            if (active) labels += line('M' + mid + ' ' + (y - 14) + 'V' + (y - 33), 1.8);
          }
        }
        for (const c of n.children) draw(c);
      };
      for (const n of g.forest) draw(n, true);
      const ver = g.v;
      const availableAt = available.filter((id) => trees[id].v === ver).length;
      const caption =
        availableAt > g.ids.length
          ? g.ids.length + ' of ' + plural(availableAt, 'tree')
          : plural(g.ids.length, 'tree');
      const title = fit(baseLabel(ver), g.span + 6, 14, 590);
      bottomLabels += hot(
        'baseline',
        ver,
        'Inspect ' + baseLabel(ver) + ', ' + caption,
        rect(g.left, base + 2, g.span, 53, '') +
          txt(center, base + 19, title, 14, 590, 'base-link') +
          txt(center, base + 40, caption, 11, 500, 'txt-mono')
      );
    }
    const ruler = line('M4 ' + base + 'H' + (width - 5) + 'm-9 -6 9 6-9 6', 2.3);
    if (body.length === 1 && body[0].ids.length === 1 && !trees[body[0].ids[0]].path.length) {
      const mid = width / 2,
        at = base * 0.39;
      labels +=
        txt(mid, at, 'Upstream match', 21, 560) +
        txt(mid, at + 29, 'No downstream changes', 13, 430) +
        line('M' + mid + ' ' + (at + 49) + 'V' + (base - 70));
    }
    svg.innerHTML = boxes + spines + selected + ruler + points + labels + bottomLabels;
    if (pendingScroll) {
      port.scrollLeft = maxmin(sx + sw / 2 - port.clientWidth / 2, 0, width - port.clientWidth);
      pendingScroll = false;
    }
    if ($('#detailNote'))
      $('#detailNote').textContent =
        width > port.clientWidth + 2
          ? 'Scroll sideways for more trees'
          : dense
            ? 'Choose a baseline to expand'
            : '';
    positionStrip(port);
  }

  function matchesBase(v) {
    return available.filter((id) => trees[id].v === v);
  }
  function computeGroups() {
    const set = state.base || activeFilters().length ? 'all' : state.set;
    const members =
      set === 'duo' ? [state.ay, state.by] : set === 'pins' ? [...pins().keys()] : presets[set].ids;
    let ids = members.filter((id) => available.includes(id) && (!state.base || state.base === trees[id].v));
    const vs = sortedVersions(ids);
    groups = vs.map((v) => {
      let group = ids.filter((id) => trees[id].v === v);
      if (!['featured', 'devices', 'duo', 'pins'].includes(set))
        group = group.sort((a, b) => order(labelInfo(a), labelInfo(b)) || order(a, b));
      return { v, ids: group };
    });
    const width =
      $('.board').clientWidth - (state.wide ? 0 : parseFloat(getComputedStyle($('.board')).paddingRight));
    const normal = Math.min(
      groups.length,
      set === 'duo' ? 2 : width < 425 ? 1 : width < 665 ? 2 : width < 826 ? 3 : width < 1310 ? 4 : 5
    );
    maxColumns = Math.max(1, Math.min(groups.length, Math.floor(width / 130), 9));
    state.zoom = maxmin(state.zoom, 1 - normal, maxColumns - normal);
    limit = normal + state.zoom;
    state.pos = maxmin(state.pos, 0, Math.max(0, groups.length - limit));
    const at = groups.findIndex((g) => g.ids.includes(state.sel));
    if (at < 0 && ids.length) select(groups[state.pos].ids[0]);
    if (at >= 0 && (at < state.pos || at >= state.pos + limit))
      state.pos = maxmin(at - Math.floor(limit / 2), 0, Math.max(0, groups.length - limit));
    shown = groups.slice(state.pos, state.pos + limit);
  }
  function navigatorStrip() {
    const vs = versions.filter((v) => matchesBase(v).length);
    const mx = Math.max(...vs.map((v) => matchesBase(v).length));
    const idx = V.get(trees[state.sel].v);
    const selected = shown.map((g) => g.v);
    const bars = versions
      .map((v, i) => {
        const n = matchesBase(v).length;
        const cl = [selected.includes(v) ? 'visible' : '', idx === i ? 'current' : ''].join(' ');
        const desc = baseLabel(v) + ' · ' + plural(n, 'tree');
        return btn(
          'baseline',
          '',
          v,
          cl,
          'aria-label="' +
            esc(desc) +
            '" data-tt="' +
            esc(desc) +
            '" style="--h:' +
            Math.round(n ? 5 + (38 * n) / mx : 3) +
            'px" ' +
            (n ? '' : 'disabled')
        );
      })
      .join('');
    const marks = versions.length;
    const labelled = versions.filter(
      (v, i) => i === 0 || i === marks - 1 || v === '3.4' || v === '4.1.38' || v === '5.4.164'
    );
    const ticks = labelled
      .map(
        (v, i) =>
          '<span ' +
          (!i || i === labelled.length - 1 ? '' : 'style="left:' + ((V.get(v) + 0.5) / marks) * 100 + '%"') +
          '>' +
          esc(v) +
          '</span>'
      )
      .join('');
    return (
      '<div class="release-strip"><div class="inrow"><div class="eyebrow">Baseline index</div>' +
      btn('collection', plural(vs.length, 'baseline') + icon('arrow'), 'all', 'plain') +
      '</div>' +
      '<div class="strip" aria-label="Tree count by Linux reference">' +
      bars +
      '</div><div class="ticks">' +
      ticks +
      '</div></div>'
    );
  }
  function toolbar() {
    const label = state.base
      ? baseLabel(state.base)
      : custom()
        ? 'Pinned trees'
        : state.set === 'duo'
          ? 'Selected pair'
          : presets[activeFilters().length ? 'all' : state.set].title;
    const many = shown.length === 1 && shown[0].ids.length > Math.floor(($('.board').clientWidth - 60) / 110);
    const zoom =
      groups.length > 1
        ? '<div class="segmented">' +
          ib('zoom', 'less', 'Show more baselines', 'out', '', limit === maxColumns) +
          ib('zoom', 'more', 'Show fewer baselines', 'in', '', limit <= 1) +
          '</div>'
        : '';
    const spread = many
      ? btn('fit', state.fit ? 'Labels' : 'Fit all', '', 'button fit') +
        (state.fit
          ? ''
          : '<div class="segmented pan">' +
            ib('pan', 'prev', 'Scroll left', '-1', '') +
            ib('pan', 'next', 'Scroll right', '1', '') +
            '</div>')
      : '';
    return (
      '<div class="controlbar">' +
      (state.base ? ib('back-set', 'back', 'Return to the skyline', '', 'iconbtn small') : '') +
      btn(
        'sets',
        icon('layers') + esc(label) + icon('down', 'down'),
        '',
        'button selector',
        'aria-haspopup="menu"'
      ) +
      btn(
        'metric',
        icon('height') + metrics[state.metric] + icon('down', 'down'),
        '',
        'button selector',
        'aria-haspopup="menu"'
      ) +
      '<div class="ctrl">' +
      spread +
      zoom +
      ib('wide', state.wide ? 'shrink' : 'expand', state.wide ? 'Show inspector' : 'Expand chart') +
      '</div></div>'
    );
  }
  function graphFoot() {
    const arrows = groups.length > limit;
    const foot =
      '<div class="legend"><span class="leg"><svg width="23" height="16" viewBox="0 0 23 16" aria-hidden="true">' +
      line('M1 12H22M7 12V2', 2) +
      circle(7, 12, 2.5) +
      '</svg>Linux base</span>' +
      '<span class="leg"><svg width="21" height="16" viewBox="0 0 21 16" aria-hidden="true">' +
      line('M4 16V1M4 7H16V1', 2) +
      circle(4, 7, 2.5) +
      '</svg>Fork</span>' +
      '<span class="leg"><svg width="18" height="15" aria-hidden="true">' +
      line('M1 1H17V14H1Z') +
      '</svg>Changes</span></div>';
    const right = arrows
      ? '<div class="pager">' +
        ib('move', 'prev', 'Previous baselines', '-1', 'iconbtn small', !state.pos) +
        '<span class="mono">' +
        (state.pos + 1) +
        (limit > 1 ? '–' + (state.pos + shown.length) : '') +
        ' / ' +
        groups.length +
        '</span>' +
        ib('move', 'next', 'Next baselines', '1', 'iconbtn small', state.pos + limit >= groups.length) +
        '</div>'
      : btn('metric', scales[state.scale] + ' scale ' + icon('info'), '', 'measure-hint');
    return '<div class="graphnote">' + foot + right + '</div>';
  }
  function positionStrip(port) {
    const end = port.scrollWidth - port.clientWidth;
    const [left, right] = $$('.pan button');
    if (left) {
      left.disabled = port.scrollLeft < 2;
      right.disabled = port.scrollLeft >= end - 2;
    }
    if (shown.length === 1) {
      const shift = port.scrollLeft - end / 2;
      $$('#chart g[data-action="baseline"] text').forEach((t) =>
        t.setAttribute('transform', 'translate(' + shift + ' 0)')
      );
    }
  }
  function displaySky() {
    const oldLeft = $('.viewport')?.scrollLeft || 0,
      restore = !pendingScroll;
    $('#workspace').innerHTML =
      '<div class="explore ' +
      (state.wide ? 'wide' : '') +
      '"><section class="board ' +
      (state.wide ? 'expanded' : '') +
      '" aria-label="Kernel skyline"></section><aside class="aside" id="inspect" aria-label="Tree inspector"></aside></div>';
    computeGroups();
    if (!shown.length) {
      $('#workspace').innerHTML = noResults();
      return;
    }
    $('.board').innerHTML =
      toolbar() +
      '<div class="stage"><div class="viewport"><svg id="chart" role="group" aria-label="Downstream changes by Linux baseline. Select a block or device for details."></svg></div><div id="detailNote"></div></div>' +
      graphFoot() +
      navigatorStrip();
    renderPanel();
    drawChart();
    const port = $('.viewport');
    if (restore) port.scrollLeft = oldLeft;
    port.addEventListener('scroll', () => positionStrip(port), { passive: true });
    port.addEventListener(
      'wheel',
      (ev) => {
        if (!ev.shiftKey || !ev.deltaY || port.scrollWidth <= port.clientWidth) return;
        ev.preventDefault();
        port.scrollLeft += ev.deltaY;
      },
      { passive: false }
    );
    positionStrip(port);
  }
  const paneTitles = { path: 'Lineage', related: 'Related', records: 'Records' };
  function counts(m, metric = 'source') {
    const a = metric === 'all' ? 0 : 2;
    return (
      '<div class="kpi">' +
      [
        ['Added', '+' + fmt(m[a])],
        ['Removed', '−' + fmt(m[a + 1])],
        ['Files', fmt(m[4])],
      ]
        .map(([k, v]) => '<div><span>' + k + '</span><b>' + v + '</b></div>')
        .join('') +
      '</div>'
    );
  }
  function witness(n) {
    if (!n.witness) return '';
    const [total, path, added] = n.witness;
    return (
      '<div class="explain">' +
      plural(total, 'identical source path') +
      ' in this group' +
      (total > added ? ', including ' + fmt(added) + ' beyond the parent group' : '') +
      '. ' +
      ext(SRC + '/blob/' + n.sha + '/' + encodeURI(path), 'Example') +
      '</div>'
    );
  }
  function markerLinks(t) {
    const links = [];
    for (const [key, label] of [
      ['sdk', 'SDK marker'],
      ['target', 'Target'],
    ]) {
      const value = t.markers[key],
        file = t.markers[key + '_source'];
      if (!value) continue;
      const url =
        file && byRecord.has(file)
          ? ATLAS + '/releases/' + file.slice(0, 12) + '.json'
          : file
            ? SRC + '/blob/' + t.tip + '/' + encodeURI(file)
            : '';
      links.push(label + ' · ' + (url ? ext(url, value) : esc(value)));
    }
    return links.length ? '<div class="hint">' + links.join('<br>') + '</div>' : '';
  }
  function stageDescription(n) {
    if (n.kind.startsWith('replay')) return 'Reconstructed from the ordered patch or overlay inputs.';
    return (
      {
        common:
          'These trees share the same changes. Their original author and SDK version remain unconfirmed.',
        named: 'These paths contain the publisher’s name. The name alone cannot establish authorship.',
        publisher: 'These files are grouped by the publisher’s name in their paths.',
        layout: 'Missing files and file mode changes are grouped here.',
        links: 'The archive contains regular file copies in place of symbolic links.',
        platform: 'These paths name a hardware platform. Its exact SDK release is unknown.',
        recurring: 'The same files appear on another baseline. The direction of inheritance is unknown.',
        source: 'The Linux release provides a comparison point. No independent SDK parent is established.',
        publication: 'This stage completes the exact source tree from the publication.',
      }[n.kind] || 'This stage isolates part of the published changes.'
    );
  }
  function stageLine(id, n, last) {
    const t = trees[id],
      s = nodes[n];
    const lead = s.label;
    const isNode = state.node === n;
    const amount = lines(s.m, state.metric);
    const suffix = state.metric === 'files' ? 'files' : 'LOC';
    return (
      '<li class="' +
      (last ? 'end ' : '') +
      (isNode ? 'picked' : '') +
      '"><div class="inrow">' +
      btn('stage', esc(lead) + icon('down', 'down'), n, 'stage-select', 'aria-expanded="' + isNode + '"') +
      '<span class="num">' +
      fmt(amount) +
      ' ' +
      suffix +
      '</span></div>' +
      '<div class="minor">' +
      cLink(s.sha) +
      '<span>·</span>' +
      (s.count > 1 ? btn('members', plural(s.count, 'tree'), n, 'link') : '1 tree') +
      '</div>' +
      (isNode
        ? '<div class="detail">' +
          counts(s.m, state.metric) +
          '<p class="explain">' +
          stageDescription(s) +
          '</p>' +
          witness(s) +
          diffLink(s.parent, s.sha, 'View stage diff') +
          '</div>'
        : '') +
      '</li>'
    );
  }
  function pathView(id) {
    const t = trees[id];
    const intro = t.path.length
      ? ''
      : '<p class="explain">The complete publication is identical to this reference, including file modes.</p>';
    return (
      '<ol class="timeline"><li><div class="inrow"><b>' +
      esc(baseLabel(t.v)) +
      '</b><span class="tiny">Baseline</span></div>' +
      '<div class="minor">' +
      cLink(refs[t.v]) +
      '</div></li>' +
      t.path.map((n, i) => stageLine(id, n, i === t.path.length - 1)).join('') +
      '</ol>' +
      intro +
      markerLinks(t) +
      (t.replay
        ? '<p class="hint">' +
          esc(t.replay[0]) +
          ' replay matches ' +
          t.replay[1] +
          ' of ' +
          t.replay[2] +
          ' affected paths.</p>'
        : '') +
      (t.evidence === 'baseline'
        ? '<p class="hint">SDK parent unconfirmed. ' +
          ext(ATLAS + '/genealogy/CASES.md', 'Archive review') +
          '</p>'
        : '') +
      btn('evidence', icon('info') + kindName(t.evidence) + icon('next'), '', 'evidence')
    );
  }
  function relatedView(id) {
    const t = trees[id];
    let list = t.peers.slice().sort((a, b) => b.shared - a.shared);
    const seen = new Set(list.map((r) => r.id));
    const others = byBase[t.v]
      .filter((k) => k !== id && !seen.has(k))
      .sort((a, b) => (dir(id, a)?.[4] ?? Infinity) - (dir(id, b)?.[4] ?? Infinity));
    function one(k, note) {
      return (
        '<div class="peer">' +
        btn(
          'open-tree',
          '<strong>' +
            esc(model(k)) +
            '</strong><span>' +
            esc(record(k).vendor) +
            ' · ' +
            esc(trees[k].v) +
            '</span><span>' +
            note +
            '</span>',
          k,
          'peer-text'
        ) +
        ib('pair', 'compare', 'Compare with ' + model(k), k, 'iconbtn small') +
        '</div>'
      );
    }
    return (
      (list.length
        ? '<p class="explain">Matches count identical changes to source files. Overlap alone cannot establish ancestry.</p>' +
          list.map((p) => one(p.id, fmt(p.shared) + ' matching paths')).join('')
        : '') +
      (others.length
        ? '<h3 class="eyebrow">Other trees on this base</h3>' +
          others
            .map((k) => one(k, dir(id, k) ? plural(dir(id, k)[4], 'file') + ' different' : 'Same reference'))
            .join('')
        : '') +
      (!list.length && !others.length
        ? '<p class="explain">There are no qualifying overlaps or other trees on this baseline.</p>'
        : '')
    );
  }
  function recordsView(id) {
    const t = trees[id];
    return t.records
      .map(
        (r, i) =>
          '<article class="record"><div class="eyebrow">' +
          esc(r.vendor) +
          '</div><strong>' +
          esc(r.models.map(nice).join(', ')) +
          '</strong>' +
          '<p>' +
          esc(r.firmware) +
          '</p><div class="hash">' +
          esc(r.source) +
          '</div><div class="minor">' +
          ext(ATLAS + '/releases/' + r.id.split('-')[0] + '.json', 'Record ' + r.id.split('-')[1]) +
          ext(SRC + '/tree/' + r.tag, 'Release tag') +
          (t.records.length > 1
            ? btn('choose-rec', record(id) === r ? 'Selected' : 'Select', r.id, 'link')
            : '') +
          '</div></article>'
      )
      .join('');
  }
  function renderLayer(t) {
    const start = t.path.indexOf(state.segment),
      end = t.path.indexOf(state.node);
    const ids = t.path.slice(start, end + 1);
    const list = ids.map((n) => nodes[n]),
      last = list.at(-1),
      members = byStage[state.node];
    const m = list.reduce((v, n) => add(v, n.m), empty);
    const one = ids.length === 1;
    const title = one ? last.label : members.length > 1 ? 'Shared changes' : 'Change block';
    const explanation = one
      ? stageDescription(last)
      : 'Every tree listed below includes all of these consecutive stages.';
    const stages = list
      .map(
        (n) =>
          '<li><b>' +
          esc(n.label) +
          '</b>' +
          cLink(n.sha) +
          '<span class="mono">' +
          compact(lines(n.m, state.metric)) +
          (state.metric === 'files' ? ' files' : ' LOC') +
          '</span></li>'
      )
      .join('');
    const children = members
      .map((id) =>
        btn(
          'back-tree',
          '<b>' +
            esc(model(id)) +
            '</b><span>' +
            esc(record(id).vendor + ' · ' + record(id).firmware) +
            '</span>',
          id,
          'peer-text layer-child'
        )
      )
      .join('');
    const units = state.metric === 'all' ? 'all text lines' : 'source lines';
    $('#inspect').innerHTML =
      '<div class="inrow inspector-head"><span class="eyebrow">' +
      icon('layers') +
      'Layer inspector</span>' +
      ib('share', 'link', 'Copy link to this view', '', 'iconbtn flat') +
      '</div>' +
      '<div class="ins-body"><section class="identity"><div class="device">' +
      esc(baseLabel(t.v)) +
      ' · ' +
      plural(members.length, 'tree') +
      '</div>' +
      '<h2>' +
      esc(title) +
      '</h2><div class="tree-code">' +
      cLink(last.sha) +
      ' · ' +
      plural(ids.length, 'stage') +
      '</div>' +
      '<div class="netlabel">' +
      (one ? 'Change from parent' : 'Sum of visible stages') +
      ' · ' +
      units +
      '</div>' +
      counts(m, state.metric) +
      '<div class="actions">' +
      diffLink(list[0].parent, last.sha, one ? 'Stage diff' : 'Net diff', 'button primary') +
      ext(SRC + '/tree/' + last.sha, 'Source', 'button') +
      '</div></section>' +
      '<section class="ins-info"><div class="eyebrow">Included stages</div><div class="tabbody layer-body">' +
      '<ol class="trail">' +
      stages +
      '</ol><p class="explain">' +
      explanation +
      '</p>' +
      witness(last) +
      '<h3 class="eyebrow">Dependent trees</h3>' +
      children +
      '</div></section></div>' +
      btn('back-tree', icon('back') + 'Back to ' + esc(model(t.id)), t.id, 'layer-back');
  }
  function renderPanel() {
    const id = state.sel,
      t = trees[id],
      r = record(id);
    if (state.segment && state.node) return renderLayer(t);
    const chip = t.markers.catalogue_chips || t.markers.target || '';
    const detail = [r.vendor, chip].filter(Boolean).join(' · ');
    const pathTab = state.tab === 'path';
    const plus = state.metric === 'all' ? 'all text lines' : 'source lines';
    const fw = r.vendor === 'AVM' ? ' · FW ' + esc(r.firmware) : '';
    const codeLink = SRC + '/tree/' + (t.branch || t.tip);
    $('#inspect').innerHTML =
      '<div class="inrow inspector-head"><span class="eyebrow">' +
      icon('tree') +
      'Tree inspector</span>' +
      '<div class="inline">' +
      pinButton(id) +
      ib('share', 'link', 'Copy link to this view', '', 'iconbtn flat') +
      '</div></div>' +
      '<div class="ins-body"><section class="identity"><div class="device">' +
      esc(detail) +
      fw +
      '</div>' +
      '<h2>' +
      esc(model(id)) +
      '</h2><div class="tree-code">' +
      btn('copy', icon('copy') + id, t.hash, 'hash-copy', 'title="Copy full tree ID"') +
      (t.records.length > 1
        ? btn('tab', plural(t.records.length, 'record'), 'records', 'link')
        : t.models.length > 1
          ? btn('tab', plural(t.models.length, 'model'), 'records', 'link')
          : '') +
      '</div>' +
      '<div class="netlabel">vs. ' +
      esc(baseLabel(t.v)) +
      ' · ' +
      plus +
      '</div>' +
      counts(t.net, state.metric) +
      '<div class="actions">' +
      btn('compare', icon('compare') + 'Compare', id, 'button primary') +
      ext(codeLink, 'Source', 'button') +
      '</div></section>' +
      '<section class="ins-info"><div class="tabs">' +
      Object.entries(paneTitles)
        .map(([k, label]) =>
          btn('tab', label, k, k === state.tab ? 'current' : '', 'aria-pressed="' + (k === state.tab) + '"')
        )
        .join('') +
      '</div>' +
      '<div class="tabbody">' +
      (pathTab ? pathView(id) : state.tab === 'related' ? relatedView(id) : recordsView(id)) +
      '</div></section></div>';
  }

  function noResults() {
    return (
      '<section class="empty"><h2>No matching trees</h2><p>Try another device, release or combination of filters.</p>' +
      btn('clear', 'Reset filters', '', 'button primary') +
      '</section>'
    );
  }
  function render() {
    available = filtered(state);
    const compare = state.view === 'compare';
    $$('.nav a').forEach((a) =>
      a.dataset.key === state.view
        ? a.setAttribute('aria-current', 'page')
        : a.removeAttribute('aria-current')
    );
    $('#title').textContent = {
      skyline: 'Kernel genealogy',
      catalogue: 'Tree catalogue',
      compare: 'Compare trees',
    }[state.view];
    $('#searchbar').hidden = compare;
    $('#compare-actions').hidden = !compare;
    $('#compare-actions').innerHTML =
      btn('duo', icon('skyline') + 'Show skyline') + btn('share', icon('link') + 'Copy link');
    const found = available.map((id) => trees[id]);
    const words = tokens(state.filter);
    const nVendors = uniq(
      found.flatMap((t) => matchingRecords(t, words, state.vendor).map((r) => r.vendor))
    ).length;
    $('#meta').innerHTML = compare
      ? 'Follow two paths from their reference baselines.'
      : '<span><b>' +
        available.length +
        '</b> source tree' +
        (available.length === 1 ? '' : 's') +
        '</span><i></i><span><b>' +
        sortedVersions(available).length +
        '</b> baseline' +
        (sortedVersions(available).length === 1 ? '' : 's') +
        '</span><i></i><span><b>' +
        nVendors +
        '</b> vendor' +
        (nVendors === 1 ? '' : 's') +
        '</span>';
    const chips = activeFilters();
    $('#chips').hidden = compare || (!chips.length && !state.pins);
    $('#chips').innerHTML =
      chips
        .map((k) =>
          btn(
            'clear-one',
            esc(k === 'kind' ? kindName(state[k]) : k === 'series' ? state[k] + '.x' : state[k]) +
              icon('close'),
            k,
            'button small'
          )
        )
        .join('') +
      (chips.length ? btn('clear', 'Clear filters', '', 'plain') : '') +
      (state.pins
        ? btn(
            'collection',
            icon('pin') +
              (custom() ? '' : 'Show ') +
              pins().size +
              ' pinned' +
              (custom() ? '' : icon('arrow')),
            'pins',
            custom() ? 'button small primary' : 'button small'
          ) + btn('clear-pins', 'Clear pins', '', 'plain')
        : '');
    $('#filter-count').textContent = chips.length || '';
    if (compare) displayCompare();
    else if (state.view === 'catalogue') displayCatalogue();
    else displaySky();
    $('[data-action="svg"]').hidden = !$('#chart');
    document.title = $('#title').textContent + ' · Kernel Atlas';
  }
  function renderAndSave(replace = false) {
    render();
    save(replace);
  }

  // Reusable selectors, search and filters.
  const pop = $('#popup'),
    modal = $('#dialog'),
    tipBox = $('#tooltip');
  const nativePopup = typeof pop.showPopover === 'function';
  if (!nativePopup) pop.hidden = true;
  let opener,
    searchMode = '',
    hits = [],
    cursor = -1,
    remembered = null;
  const closePop = () => {
    if (!nativePopup) pop.hidden = true;
    else if (pop.matches(':popover-open')) pop.hidePopover();
    if (opener) opener.setAttribute('aria-expanded', 'false');
    opener = null;
  };
  function popup(button, body) {
    if (opener === button) {
      closePop();
      return;
    }
    closePop();
    opener = button;
    button.setAttribute('aria-expanded', 'true');
    pop.innerHTML = body;
    if (nativePopup) pop.showPopover();
    else pop.hidden = false;
    const r = button.getBoundingClientRect(),
      w = pop.offsetWidth,
      h = pop.offsetHeight;
    pop.style.left = maxmin(r.left, 12, innerWidth - w - 16) + 'px';
    const top = r.bottom + 7 + h < innerHeight - 12 ? r.bottom + 7 : r.top - h - 7;
    pop.style.top = maxmin(top, 12, innerHeight - h - 12) + 'px';
    pop.querySelector('button:not([disabled])')?.focus({ preventScroll: true });
  }
  function menuItem(action, key, title, desc, current, disabled = false) {
    const inner =
      '<span><b>' +
      esc(title) +
      '</b>' +
      (desc ? '<small>' + esc(desc) + '</small>' : '') +
      '</span>' +
      (current ? icon('check') : '');
    return btn(
      action,
      inner,
      key,
      'menuitem',
      'aria-pressed="' + !!current + '"' + (disabled ? ' disabled' : '')
    );
  }
  function setsMenu(el) {
    popup(
      el,
      '<div class="eyebrow">Explore</div>' +
        (state.pins
          ? menuItem(
              'collection',
              'pins',
              'Pinned trees',
              plural(pins().size, 'tree') + ' in your skyline',
              custom()
            )
          : '') +
        Object.entries(presets)
          .map(([k, p]) => menuItem('collection', k, p.title, p.text, !state.base && state.set === k))
          .join('') +
        '<hr>' +
        menuItem('choose-base', '', 'Find a baseline…', 'Jump to a release or reference', !!state.base)
    );
  }
  function metricsMenu(el) {
    popup(
      el,
      '<div class="eyebrow">Block height</div>' +
        Object.entries(metrics)
          .map(([k, name]) =>
            menuItem(
              'set-metric',
              k,
              name,
              {
                source: 'Source additions and deletions',
                all: 'Includes packaging and generated text',
                files: 'Includes binaries and mode changes',
              }[k],
              state.metric === k
            )
          )
          .join('') +
        '<hr><div class="eyebrow">Scale</div>' +
        Object.entries(scales)
          .map(([k, name]) => menuItem('set-scale', k, name, '', state.scale === k))
          .join('') +
        '<hr><div class="eyebrow">Stack detail</div>' +
        menuItem('set-depth', 'compact', 'Group between forks', '', state.depth === 'compact') +
        menuItem('set-depth', 'detail', 'Show each stage', '', state.depth === 'detail')
    );
  }
  function openDialog(title, content, cls = '') {
    closePop();
    hideTip();
    modal.className = cls;
    modal.innerHTML =
      '<div class="dialog-head"><h2 id="dialog-title">' +
      esc(title) +
      '</h2>' +
      ib('dismiss', 'close', 'Close dialog', '', 'iconbtn flat') +
      '</div>' +
      content;
    if (!modal.open) modal.showModal();
    modal.scrollTop = 0;
    const first = $('input:not([type=checkbox]),select', modal);
    if (first) first.focus();
  }
  function field(label, name, values, current, any) {
    return (
      '<label class="field">' +
      label +
      '<select name="' +
      name +
      '"><option value="">' +
      any +
      '</option>' +
      values
        .map(
          ([key, label]) =>
            '<option value="' +
            esc(key) +
            '" ' +
            (current === key ? 'selected' : '') +
            '>' +
            esc(label) +
            '</option>'
        )
        .join('') +
      '</select></label>'
    );
  }
  function filtersDialog() {
    const counts = vendors.map((v) => [
      v,
      v + ' (' + idList.filter((k) => trees[k].vendors.includes(v)).length + ')',
    ]);
    openDialog(
      'Filter trees',
      '<form id="filters"><label class="field">Device, version or ID<input type="search" name="filter" value="' +
        esc(state.filter) +
        '" placeholder="e.g. 7590, MT7621 or 3.14.43" maxlength="100"></label>' +
        field('Vendor', 'vendor', counts, state.vendor, 'All vendors') +
        field(
          'Kernel series',
          'series',
          allowed.series.map((v) => [v, v.startsWith('Chromium') ? v : 'Linux ' + v + '.x']),
          state.series,
          'All series'
        ) +
        field(
          'SDK marker',
          'sdk',
          sdks.map((v) => [v, v + ' (' + idList.filter((id) => trees[id].markers.sdk === v).length + ')']),
          state.sdk,
          'All markers'
        ) +
        field(
          'Evidence',
          'kind',
          kinds.map((k) => [k, kindName(k)]),
          state.kind,
          'All evidence'
        ) +
        '<div class="dialog-buttons">' +
        btn('filter-reset', 'Reset', '', 'plain', 'type="button"') +
        '<button class="button primary" id="apply">Apply filters</button></div></form>',
      'small-dialog'
    );
    $('#filters').addEventListener('input', filterPreview);
    $('#filters').addEventListener('submit', (ev) => {
      ev.preventDefault();
      const filters = Object.fromEntries(new FormData(ev.currentTarget));
      Object.assign(state, filters, {
        set: 'all',
        pos: 0,
        page: 0,
        base: '',
        node: '',
        rec: '',
        segment: '',
        alias: 0,
        zoom: 0,
        fit: 0,
      });
      modal.close();
      renderAndSave();
    });
    filterPreview();
  }
  function filterPreview() {
    const n = filtered(Object.fromEntries(new FormData($('#filters')))).length;
    $('#apply').textContent = n ? 'Show ' + plural(n, 'tree') : 'No matching trees';
    $('#apply').disabled = !n;
  }
  function searchDialog(mode = 'find', query = '') {
    searchMode = mode;
    const title =
      mode === 'base'
        ? 'Choose a baseline'
        : mode === 'find'
          ? 'Find a kernel'
          : 'Choose tree ' + (mode === 'ay' ? 'A' : 'B');
    const placeholder =
      mode === 'base' ? 'Type a Linux version' : 'Device, vendor, Linux version, SDK or Git ID';
    openDialog(
      title,
      '<div class="search-input">' +
        icon('search') +
        '<input type="search" id="query" value="' +
        esc(query) +
        '" placeholder="' +
        placeholder +
        '" autocomplete="off" aria-label="' +
        title +
        '" role="combobox" aria-controls="results" aria-autocomplete="list" aria-expanded="true" maxlength="100"></div>' +
        '<div id="results" role="listbox" aria-label="Matching kernels"></div><div class="searchfoot"><span id="matches"></span><span>↑ ↓ &nbsp; Navigate &nbsp; ↵ &nbsp; Choose</span></div>',
      'search-dialog'
    );
    $('#query').addEventListener('input', () => searchResults());
    $('#query').addEventListener('keydown', (ev) => {
      if (!hits.length) return;
      if (ev.key === 'Enter' && hits[cursor]) {
        ev.preventDefault();
        pickHit(cursor);
      }
      if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') {
        ev.preventDefault();
        moveCursor((cursor + (ev.key === 'ArrowDown' ? 1 : -1) + hits.length) % hits.length, true);
      }
    });
    searchResults();
  }
  function moveCursor(i, scroll) {
    const curr = $('[aria-selected=true]', $('#results'));
    curr?.setAttribute('aria-selected', 'false');
    cursor = i;
    const hit = $('#result-' + cursor);
    if (hit) {
      hit.setAttribute('aria-selected', 'true');
      $('#query').setAttribute('aria-activedescendant', hit.id);
      if (scroll) hit.scrollIntoView({ block: 'nearest' });
    }
  }
  function searchResults() {
    const q = $('#query').value.trim(),
      words = tokens(q),
      s = norm(q);
    const searchBases = searchMode === 'base';
    const a = state[searchMode === 'ay' ? 'by' : 'ay'];
    let results = [];
    if (searchBases || (searchMode === 'find' && s)) {
      for (const v of versions) {
        if (
          words.every((w) =>
            w.includes('.')
              ? versionMatches(v, w)
              : norm(baseLabel(v)).includes(w) || (w.length >= 6 && refs[v].includes(w))
          )
        ) {
          results.push({
            v,
            score: norm(v) === s ? 0 : 7,
            icon: 'layers',
            title: baseLabel(v),
            subtitle: 'Baseline · ' + plural(byBase[v].length, 'tree'),
            hint: short(refs[v]),
          });
        }
      }
    }
    if (!searchBases) {
      const suggested =
        searchMode === 'find'
          ? presets.featured.ids
          : uniq([
              preferredPeer(a),
              ...(trees[a]?.peers || []).map((p) => p.id),
              ...(byBase[trees[a]?.v] || []),
            ]).filter(Boolean);
      for (const id of idList) {
        if (searchMode !== 'find' && id === a) continue;
        const t = trees[id],
          r = matches(t, words);
        if (!r) continue;
        const matchedModel =
          r.models.find((m) => s && norm(m).includes(s)) ||
          r.models.find((m) => words.some((w) => norm(m).includes(w))) ||
          r.models[0];
        const look = norm(matchedModel);
        const pos = suggested.indexOf(id);
        const score = !s
          ? pos >= 0
            ? pos
            : 999
          : t.hash.startsWith(s) || t.tip.startsWith(s) || look === s
            ? 0
            : look.startsWith(s)
              ? 1
              : look.includes(s)
                ? 2
                : norm(t.v) === s
                  ? 3
                  : 4;
        results.push({
          id,
          r,
          score,
          alias: r.models.indexOf(matchedModel),
          icon: 'tree',
          title: r.vendor + ' ' + nice(matchedModel),
          subtitle: baseLabel(t.v) + ' · ' + r.firmware,
          hint: short(id),
        });
      }
    }
    results.sort((a, b) => a.score - b.score || (!s && searchBases ? 0 : order(a.title, b.title)));
    const total = results.length;
    hits = results.slice(0, searchBases ? 68 : 65);
    if (s && searchMode === 'find' && total)
      hits.push({
        filter: q,
        title: 'See all matching trees in the catalogue',
        icon: 'list',
        hint: '↗',
        subtitle: q,
      });
    $('#results').innerHTML =
      hits
        .map((r, i) =>
          btn(
            'hit',
            icon(r.icon) +
              '<span><b>' +
              esc(r.title) +
              '</b><small>' +
              esc(r.subtitle) +
              '</small></span><span class="hash">' +
              esc(r.hint) +
              '</span>',
            i,
            'option',
            'id="result-' + i + '" role="option" aria-selected="false" tabindex="-1"'
          )
        )
        .join('') || '<p class="zero">No matches. Try a shorter name or a version number.</p>';
    $('#results').scrollTop = 0;
    $('#matches').textContent =
      (s || searchBases ? plural(total, 'result') : 'Suggested trees') +
      (total > hits.length && s ? ' · showing ' + (searchBases ? 68 : 65) : '');
    moveCursor(0, false);
  }
  function pickHit(i) {
    const h = hits[i];
    if (!h) return;
    modal.close();
    if (h.filter) {
      clearFilters();
      Object.assign(state, { view: 'catalogue', filter: h.filter, base: '', set: 'all', page: 0, pos: 0 });
    } else if (h.v) {
      clearFilters();
      setBase(h.v);
    } else if (searchMode === 'find') {
      clearFilters();
      focus(h.id, h.r.id);
      state.alias = h.alias;
    } else {
      setChoice(searchMode[0], h.id, h.r, h.alias);
    }
    renderAndSave();
  }
  function evidenceDialog() {
    const t = trees[state.sel],
      s = t.score;
    let rows = [
      ['Source tree', t.hash],
      ['Declared version', record(t.id).version],
      ['Reference', baseLabel(t.v)],
      ['Tip commit', t.tip],
      ['Evidence', kindName(t.evidence)],
      ['Target marker', t.markers.target],
      ['SDK marker', t.markers.sdk],
      ['Catalogue chips', t.markers.catalogue_chips],
    ];
    if (s) {
      rows.push(
        ['Identical source paths', fmt(s.matched) + ' of ' + fmt(s.total)],
        ['Best content match', baseLabel(s.winner)],
        ['Next best match', baseLabel(s.second)],
        ['Lead of best match', plural(s.margin, 'file')]
      );
    }
    const explanation = {
      shared:
        'The synthetic shared stages contain exact changes common to their descendants. They do not identify the original SDK author or date.',
      exact: 'The complete publication tree equals the reference tree, including modes and non-code files.',
      replay:
        'Recorded overlays or prerequisites and patches were replayed in order. Any remaining published differences are separate.',
      packaging:
        'Thousands of upstream symbolic links were copied into regular files. The remaining omissions are recorded separately.',
      baseline:
        'The publication can be compared to this Linux release. An independent SDK parent remains unknown.',
    };
    const more = !s ? '/history/README.md' : '/genealogy/versions/' + t.v + '.md#' + t.id;
    openDialog(
      'Evidence',
      '<p>' +
        explanation[t.evidence] +
        '</p>' +
        (s && t.v !== s.winner
          ? '<p>The supplied patch series supports ' + esc(t.v) + ' over the closest content match.</p>'
          : '') +
        '<dl class="evidence-table">' +
        rows
          .filter((r) => r[1])
          .map(([label, v]) => '<div><dt>' + label + '</dt><dd>' + esc(v) + '</dd></div>')
          .join('') +
        '</dl>' +
        '<div class="dialog-buttons">' +
        ext(ATLAS + more, 'Full evidence', 'button') +
        (t.tip !== refs[t.v] ? diffLink(refs[t.v], t.tip, 'Net diff', 'button primary') : '') +
        '</div>'
    );
  }
  function guide() {
    openDialog(
      'Reading the skyline',
      '<div class="guide-demo"><svg width="220" height="128" aria-hidden="true" viewBox="0 0 220 128">' +
        line('M8 113H210m-7 -5 7 5-7 5M28 113V64H110V18', 2.6) +
        line('M28 64V35H110M110 18H192V113M110 64H192', 1.2) +
        circle(28, 113) +
        circle(28, 64) +
        txt(110, 89, 'Shared changes', 12) +
        txt(69, 49, 'Tree A', 11) +
        txt(151, 41, 'Tree B', 11) +
        '</svg></div>' +
        '<h3>Read up from Linux</h3><p>Baselines have equal spacing and run from older to newer versions. The ruler gives version order, including stable releases. It does not imply that adjacent releases are direct Git parents. ChromiumOS is a separate reference.</p>' +
        '<p>Follow each thick spine up from its dot. At a fork, the branches above share everything below. A publication at the baseline has no downstream changes. The black label marks your selection.</p>' +
        '<h3>Build your own skyline</h3><p>Use the bookmark ' +
        icon('pin') +
        ' in the inspector or catalogue to pin any trees. Choose Show pinned to put them on one timeline. Pin just one to see its full stack. Copy the view link to keep your selection.</p>' +
        '<h3>What the numbers measure</h3><p>Height represents lines added plus lines removed, or changed files. Each block sums its stages. Compact mode groups consecutive stages between visible forks. The inspector gives the direct diff from the reference, which can be smaller if a line changed twice.</p>' +
        '<p>Square root scaling keeps large and small changes readable. Tiny blocks have a minimum height in this mode. Choose linear for proportional heights or equal steps to study the order. The scale fits the visible baselines.</p>' +
        '<h3>What can be inferred</h3><p>Shared changes are reconstructed using exact Git entries. They do not prove a historical vendor fork. The Related tab shows source overlap, including across releases. See Records for all publications of a tree.</p>' +
        '<p>Filter by SDK marker to explore a named platform. Follow its link in Lineage to see the file or release record behind the name. A matching marker alone cannot establish a parent commit.</p>' +
        '<p>The baseline index shows tree counts. Filled bars are on screen. Choose any bar or baseline label to inspect all of its trees. Use <kbd>/</kbd> for search and <kbd>?</kbd> for this guide.</p>' +
        '<div class="dialog-buttons">' +
        ext(ATLAS + '/genealogy/METHOD.md', 'Read the method') +
        btn('dismiss', 'Got it', '', 'button primary') +
        '</div>'
    );
  }

  // A sortable, keyboard-accessible index. One row per distinct Git tree.
  const pageSize = 24;
  function paging(max) {
    return (
      '<div class="pager">' +
      ib('page', 'prev', 'Previous page', '-1', 'iconbtn small', !state.page) +
      '<span class="mono">' +
      (state.page + 1) +
      ' / ' +
      max +
      '</span>' +
      ib('page', 'next', 'Next page', '1', 'iconbtn small', state.page + 1 >= max) +
      '</div>'
    );
  }
  function sortedIds() {
    const ids = available.slice();
    const key = (id) => {
      const t = trees[id];
      return {
        base: V.get(t.v),
        device: model(id),
        vendor: record(id).vendor,
        size: lines(t.net, 'source'),
        records: t.records.length,
        evidence: kindName(t.evidence),
      }[state.sort];
    };
    ids.sort((a, b) => {
      const x = key(a),
        y = key(b);
      return (
        (state.reverse ? -1 : 1) * (typeof x === 'number' ? x - y : order(x, y)) ||
        order(labelInfo(a), labelInfo(b)) ||
        order(a, b)
      );
    });
    return ids;
  }
  function displayCatalogue() {
    const max = Math.ceil(available.length / pageSize);
    if (!max) {
      $('#workspace').innerHTML = noResults();
      return;
    }
    state.page = maxmin(state.page, 0, max - 1);
    const start = state.page * pageSize;
    const ids = sortedIds().slice(start, start + pageSize);
    const top =
      '<div class="inrow catalogue-bar"><span class="eyebrow">Trees ' +
      (start + 1) +
      '–' +
      (start + ids.length) +
      ' of ' +
      available.length +
      '</span>' +
      '<div class="inline">' +
      ib('share', 'link', 'Copy link to this view', '', 'iconbtn small') +
      paging(max) +
      '</div></div>';
    const cols = [
      ['base', 'Baseline'],
      ['vendor', 'Vendor'],
      ['device', 'Device & publication'],
      ['evidence', 'Evidence'],
      ['size', 'Source LOC'],
      ['records', 'Records'],
    ];
    const headers = cols
      .map(
        ([k, t]) =>
          '<th data-col="' +
          k +
          '" ' +
          (state.sort === k ? 'aria-sort="' + (state.reverse ? 'descending' : 'ascending') + '"' : '') +
          '>' +
          btn(
            'sort',
            t + (state.sort === k ? '<span>' + (state.reverse ? '↓' : '↑') + '</span>' : icon('sort')),
            k,
            'sort'
          ) +
          '</th>'
      )
      .join('');
    const body = ids
      .map((id) => {
        const t = trees[id],
          r = record(id);
        return (
          '<tr data-row="' +
          id +
          '"><td class="base-td">' +
          btn('baseline', esc(t.v), t.v, 'mono table-link') +
          '</td>' +
          '<td class="vendor-td">' +
          esc(r.vendor) +
          '</td><td class="device-td">' +
          btn('open-tree', esc(model(id)), id, 'table-link') +
          (t.models.length > 1 ? ' <span class="extra">+' + (t.models.length - 1) + '</span>' : '') +
          '<span class="subtext">' +
          esc(r.firmware) +
          ' · ' +
          id +
          '</span></td><td class="kind-td">' +
          kindName(t.evidence) +
          '</td>' +
          '<td class="size-td mono">' +
          fmt(lines(t.net, 'source')) +
          '</td><td class="rec-td mono">' +
          t.records.length +
          '</td>' +
          '<td class="rowactions">' +
          pinButton(id) +
          ib('compare', 'compare', 'Compare ' + model(id), id, 'iconbtn flat') +
          ib('open-tree', 'next', 'Inspect ' + model(id), id, 'iconbtn flat') +
          '</td></tr>'
        );
      })
      .join('');
    $('#workspace').innerHTML =
      top +
      '<div class="mobile-sort">' +
      field('Sort by', 'mobile-sort', cols, state.sort, 'Default') +
      ib('flip', 'sort', 'Reverse sort') +
      '</div><table class="results-table"><thead><tr>' +
      headers +
      '<th aria-label="Actions"></th></tr></thead>' +
      '<tbody>' +
      body +
      '</tbody></table><div class="inrow catalogue-bar"><span>Source LOC counts additions and deletions from each reference.</span>' +
      paging(max) +
      '</div>';
  }
  function commonPath(a, b) {
    const A = trees[a],
      B = trees[b],
      common = [];
    if (!A || !B || A.v !== B.v) return null;
    for (let i = 0; i < A.path.length && A.path[i] === B.path[i]; i++) common.push(A.path[i]);
    return common;
  }
  function compareSide(id, slot) {
    const tag = slot === 'ay' ? 'A' : 'B';
    if (!id)
      return (
        '<div class="compare-side blank">' +
        btn('choose', icon('more') + 'Choose tree ' + tag, slot) +
        '</div>'
      );
    const t = trees[id],
      r = record(id);
    const name = model(id);
    return (
      '<section class="compare-side"><div class="inrow"><span class="eyebrow"><span class="tag">' +
      tag +
      '</span>' +
      esc(r.vendor) +
      '</span>' +
      btn('choose', 'Change ' + icon('down', 'down'), slot, 'plain') +
      '</div><h2>' +
      esc(name) +
      '</h2>' +
      '<p class="firmware">' +
      esc(r.firmware) +
      (t.records.length > 1 ? ' · ' + plural(t.records.length, 'record') : '') +
      '</p>' +
      '<p class="tree-code">' +
      cLink(t.tip, short(t.tip)) +
      '<span>·</span>' +
      btn('open-tree', 'Inspect ' + icon('arrow'), id, 'plain') +
      '</p>' +
      '<div class="netlabel">vs. ' +
      esc(baseLabel(t.v)) +
      ' · source lines</div>' +
      counts(t.net) +
      '</section>'
    );
  }
  function trail(t, items, base = false) {
    return (
      '<ol class="trail">' +
      (base ? '<li><b>' + esc(baseLabel(t.v)) + '</b>' + cLink(refs[t.v]) + '</li>' : '') +
      items
        .map((n) => {
          const s = nodes[n];
          return (
            '<li><b>' +
            esc(s.label) +
            '</b>' +
            cLink(s.sha) +
            '<span class="mono">' +
            fmt(lines(s.m, 'source')) +
            ' LOC</span></li>'
          );
        })
        .join('') +
      '</ol>'
    );
  }
  function displayCompare() {
    if (!state.ay) state.ay = state.sel;
    if (!state.by || state.by === state.ay) setChoice('b', preferredPeer(state.ay));
    const a = state.ay,
      b = state.by,
      A = trees[a],
      B = trees[b];
    $('[data-action="duo"]').hidden = !b;
    const sections =
      '<div class="compare-cards">' +
      compareSide(a, 'ay') +
      ib('swap', 'compare', 'Swap trees', '', 'iconbtn swap', !b) +
      compareSide(b, 'by') +
      '</div>';
    if (!b) {
      $('#workspace').innerHTML =
        sections + '<p class="empty">Choose a second tree to see where the paths diverge.</p>';
      return;
    }
    const common = commonPath(a, b);
    const last = common?.length ? nodes[common.at(-1)].sha : common ? refs[A.v] : '';
    const m = dir(a, b);
    const peer = A.peers.find((x) => x.id === b) || B.peers.find((x) => x.id === a);
    const desc = common?.length
      ? 'The paths share ' + plural(common.length, 'reconstructed stage') + ' above ' + baseLabel(A.v) + '.'
      : common
        ? 'The paths meet at ' + baseLabel(A.v) + '. They have no shared downstream stage.'
        : 'The references differ. No common downstream parent is recorded.';
    const delta = m
      ? '<div class="diffnums">' +
        [
          ['Files changed', fmt(m[4])],
          ['Source added', '+' + fmt(m[2])],
          ['Source removed', '−' + fmt(m[3])],
          ['All text added', '+' + fmt(m[0])],
          ['All text removed', '−' + fmt(m[1])],
        ]
          .map(([k, v]) => '<div><span>' + k + '</span><b>' + v + '</b></div>')
          .join('') +
        '</div>' +
        (pairs[a < b ? a + b : b + a].length === 10
          ? '<p class="notice">Git aligns some lines differently in reverse. Both directions were measured independently.</p>'
          : '')
      : '<p class="notice">Offline counts cover every pair on the same baseline and the recorded source overlaps. GitHub may limit large diffs or omit unrelated histories.</p>';
    const sameSDK = A.markers.sdk && A.markers.sdk === B.markers.sdk;
    const fork =
      '<div class="fork-info"><div class="inrow"><h2>' +
      (common ? 'Where the paths meet' : 'Separate baselines') +
      '</h2>' +
      (last ? cLink(last, 'Common commit') : '') +
      '</div><p>' +
      esc(desc) +
      '</p>' +
      (sameSDK ? '<p>Both publications contain the SDK marker ' + esc(A.markers.sdk) + '.</p>' : '') +
      (peer
        ? '<p>' +
          plural(peer.shared, 'identical changed source path') +
          ' · ' +
          ext(SRC + '/blob/' + A.tip + '/' + encodeURI(peer.example), 'Example file') +
          '</p>'
        : '') +
      (common
        ? '<div class="common-trail">' + trail(A, common, true) + '</div><div class="fork-line"></div>'
        : '') +
      '<div class="after-fork">' +
      [A, B]
        .map((t, i) => {
          const ids = t.path.slice(common?.length || 0);
          return (
            '<div><div class="tagrow"><span class="tag">' +
            (i ? 'B' : 'A') +
            '</span><strong>' +
            esc(model(t.id)) +
            '</strong></div>' +
            (ids.length || !common ? trail(t, ids, !common) : '<p>This tree ends at the common commit.</p>') +
            '</div>'
          );
        })
        .join('') +
      '</div></div>';
    $('#workspace').innerHTML =
      sections +
      '<section class="difference"><div class="inrow"><h2>Direct diff <span class="mono">A → B</span></h2>' +
      diffLink(A.tip, B.tip, 'GitHub diff', 'button') +
      '</div>' +
      delta +
      '</section>' +
      fork;
  }
  function compare(a, b) {
    b = b || preferredPeer(a);
    const A = choice(a),
      B = b && choice(b);
    setChoice('a', a, A.r, A.alias);
    setChoice('b', b, B?.r, B?.alias);
    state.view = 'compare';
  }
  function asCSV() {
    const matrix = [
      [
        'tree',
        'vendor',
        'device',
        'firmware',
        'baseline',
        'evidence',
        'source_added',
        'source_removed',
        'all_added',
        'all_removed',
        'files',
        'commit',
        'release_tag',
        'record',
      ],
    ];
    const ids =
      state.view === 'compare'
        ? [state.ay, state.by].filter(Boolean)
        : custom()
          ? [...pins().keys()]
          : sortedIds();
    for (const id of ids) {
      const t = trees[id];
      const rows =
        state.view === 'compare' ? t.records : matchingRecords(t, tokens(state.filter), state.vendor);
      for (const r of rows) {
        matrix.push([
          t.hash,
          r.vendor,
          r.models.map(nice).join(', '),
          r.firmware,
          t.v,
          kindName(t.evidence),
          t.net[2],
          t.net[3],
          t.net[0],
          t.net[1],
          t.net[4],
          t.tip,
          r.tag,
          r.id,
        ]);
      }
    }
    const csv =
      matrix
        .map((row) =>
          row
            .map(
              (s) =>
                '"' +
                String(s)
                  .replace(/^([=+@\-\t\r])/, "'$1")
                  .replaceAll('"', '""') +
                '"'
            )
            .join(',')
        )
        .join('\r\n') + '\r\n';
    download(csv, 'text/csv', 'kernel-atlas.csv');
    toast(plural(matrix.length - 1, 'record') + ' exported');
  }
  function download(body, format, name) {
    const blob = new Blob([body], { type: format + ';charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  function asSVG() {
    const chart = $('#chart');
    if (!chart) return;
    // Preserve the full horizontal extent, including branches outside the viewport.
    const copy = chart.cloneNode(true);
    const width = Number(chart.getAttribute('width'));
    const w = Math.max(width + 52, 500),
      h = chart.clientHeight + 118;
    const count = shown.reduce((sum, g) => sum + g.ids.length, 0);
    const heading = metrics[state.metric] + ' · ' + scales[state.scale] + ' scale';
    const selected = state.segment
      ? nodes[state.node].label + ' · ' + state.node
      : record(state.sel).vendor + ' ' + model(state.sel) + ' · ' + state.sel;
    const footer =
      plural(count, 'tree') + ' on ' + plural(shown.length, 'baseline') + '     /     ' + selected;
    $$('[data-action="baseline"] text', copy).forEach((t) => t.removeAttribute('transform'));
    for (const g of $$('[data-action]', copy)) {
      const title = document.createElementNS('http://www.w3.org/2000/svg', 'title');
      title.textContent = g.getAttribute('aria-label');
      g.prepend(title);
      for (const a of [...g.attributes]) g.removeAttribute(a.name);
    }
    const styles = [...$('style').sheet.cssRules]
      .filter(
        (r) =>
          r.type === CSSRule.FONT_FACE_RULE ||
          (r.selectorText?.startsWith('#chart') && !r.selectorText.includes(':'))
      )
      .map((r) => r.cssText)
      .join('\n');
    const fragment = Array.from(copy.children, (el) => new XMLSerializer().serializeToString(el)).join('');
    const svg =
      '<svg xmlns="http://www.w3.org/2000/svg" width="' +
      w +
      '" height="' +
      h +
      '" viewBox="0 0 ' +
      w +
      ' ' +
      h +
      '">' +
      '<title>Kernel Atlas · ' +
      esc(heading) +
      '</title><desc>' +
      esc(footer) +
      '</desc>' +
      '<metadata>' +
      esc($('#font-licenses').textContent) +
      '</metadata>' +
      '<style>' +
      esc(styles) +
      ' svg{--sans:Geist,Arial,sans-serif;--mono:Plex,monospace;color:black;font-family:var(--sans)}</style>' +
      '<rect width="100%" height="100%" fill="white"/>' +
      '<text x="26" y="43" font-size="28" font-weight="500" font-family="Newsreader,serif">Kernel Atlas</text>' +
      '<text x="' +
      (w - 26) +
      '" y="41" text-anchor="end" font-size="14">' +
      esc(heading) +
      '</text>' +
      '<g id="chart" transform="translate(' +
      (w - width) / 2 +
      ' 60)">' +
      fragment +
      '</g>' +
      '<text x="26" y="' +
      (h - 23) +
      '" font-size="13">' +
      esc(fit(footer, w - 56, 13, 400)) +
      '</text></svg>';
    download(svg, 'image/svg+xml', 'kernel-atlas-skyline.svg');
    toast('Skyline exported');
  }

  // Interaction and history.
  function hideTip() {
    tipBox.hidden = true;
  }
  function showTip(hit, e) {
    if (!hit || modal.open || opener) return hideTip();
    if (hit.dataset.tt) tipBox.textContent = hit.dataset.tt;
    else {
      const [id] = hit.dataset.key.split('~'),
        t = trees[id];
      const path = hit.dataset.block.split(',').filter(Boolean);
      const steps = path.map((k) => nodes[k]);
      const m = steps.reduce((a, s) => add(a, s.m), empty);
      const a = state.metric === 'all' ? 0 : 2;
      const leaf = hit.dataset.leaf === 'true',
        n = steps.at(-1);
      let heading = leaf
        ? record(id).vendor + ' ' + model(id)
        : n?.count > 1
          ? 'Shared by ' + plural(n.count, 'tree')
          : n?.label;
      const qualified = leaf && t.records.length > 1 ? ' · ' + plural(t.records.length, 'record') : '';
      const info = leaf ? record(id).firmware : steps.map((s) => s.label).join(' · ');
      tipBox.innerHTML =
        '<b>' +
        esc(heading) +
        '</b><span>' +
        esc(baseLabel(t.v) + qualified) +
        '</span><span>' +
        esc(info) +
        '</span>' +
        (n
          ? '<span class="mono">+' +
            fmt(m[a]) +
            ' / −' +
            fmt(m[a + 1]) +
            ' · ' +
            plural(m[4], 'file') +
            '</span>'
          : t.path.length
            ? '<span>Ends at the shared stage</span>'
            : '<span>Identical to this reference</span>') +
        (steps.length > 1 ? '<span>Sum of ' + steps.length + ' stages in this block</span>' : '');
    }
    tipBox.hidden = false;
    const mx = innerWidth - tipBox.offsetWidth - 15,
      my = innerHeight - tipBox.offsetHeight - 10;
    tipBox.style.left = maxmin(e.clientX + 16, 8, mx) + 'px';
    tipBox.style.top =
      maxmin(e.clientY + 20 > my ? e.clientY - tipBox.offsetHeight - 16 : e.clientY + 20, 8, my) + 'px';
  }
  function setBase(v) {
    if (!state.base) remembered = { ...state };
    const current = filtered(state).filter((id) => trees[id].v === v);
    if (!current.length) return;
    const preserve = current.includes(state.sel);
    if (!preserve) select(current[0]);
    Object.assign(state, {
      base: v,
      view: 'skyline',
      pos: 0,
      node: '',
      segment: '',
      zoom: 0,
      tab: 'path',
      fit: 0,
    });
    pendingScroll = true;
  }
  function collection(key) {
    if (key !== 'all') clearFilters();
    Object.assign(state, {
      view: 'skyline',
      set: key,
      base: '',
      pos: 0,
      node: '',
      segment: '',
      zoom: 0,
      tab: 'path',
      fit: 0,
    });
    remembered = null;
    pendingScroll = true;
    if (key === 'pins') select(pins().has(state.sel) ? state.sel : pins().keys().next().value);
    else if (key !== 'all') select(key === 'featured' ? defaults.sel : presets[key].ids[0]);
  }
  function step(direction) {
    if (!groups.length || limit === groups.length) return;
    state.pos = maxmin(state.pos + direction * limit, 0, groups.length - limit);
    select(groups[state.pos].ids[0]);
    pendingScroll = true;
    renderAndSave();
  }
  function members(n) {
    openDialog(
      'Trees sharing this stage',
      '<p>' +
        esc(nodes[n].label) +
        ' · ' +
        cLink(nodes[n].sha) +
        '</p>' +
        byStage[n]
          .map((id) =>
            btn(
              'open-tree',
              '<span><b>' +
                esc(model(id)) +
                '</b><small>' +
                esc(record(id).vendor + ' · ' + record(id).firmware) +
                '</small></span><span class="hash">' +
                short(id) +
                '</span>',
              id,
              'option'
            )
          )
          .join('')
    );
  }
  function scrollToPanel() {
    if (innerWidth <= 1020) {
      const panel = $('#inspect');
      if (panel)
        panel.scrollIntoView({
          behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
          block: 'start',
        });
    }
  }
  function act(el) {
    const action = el.dataset.action,
      key = el.dataset.key || '';
    const oldView = state.view;
    let scrollTop = false,
      inspect = false,
      panelOnly = false,
      focusStage = false;
    hideTip();
    if (action !== 'metric' && action !== 'sets') closePop();
    switch (action) {
      case 'skip':
        return $('#main').focus();
      case 'home':
        state = { ...defaults, pins: state.pins };
        remembered = null;
        pendingScroll = true;
        scrollTop = true;
        break;
      case 'view':
        if (
          key === 'compare' &&
          (!state.ay || (oldView === 'skyline' && state.ay !== state.sel && state.by !== state.sel))
        )
          compare(state.sel);
        state.view = key;
        if (key === 'skyline' && oldView === 'skyline') {
          collection('featured');
          state.wide = 0;
        }
        scrollTop = true;
        break;
      case 'search':
        return searchDialog();
      case 'choose':
        return searchDialog(key);
      case 'choose-base':
        return searchDialog('base');
      case 'hit':
        return pickHit(+key);
      case 'guide':
        return guide();
      case 'evidence':
        return evidenceDialog();
      case 'share':
        return shareView();
      case 'copy':
        if (navigator.clipboard?.writeText)
          navigator.clipboard.writeText(key).then(
            () => toast('Tree ID copied'),
            () => openDialog('Tree ID', '<p class="mono">' + key + '</p>')
          );
        else openDialog('Tree ID', '<p class="mono">' + key + '</p>');
        return;
      case 'dismiss':
        return modal.close();
      case 'filters':
        return filtersDialog();
      case 'filter-reset':
        for (const f of $('#filters').elements) if (f.name) f.value = '';
        return filterPreview();
      case 'clear-one':
        state[key] = '';
        state.page = state.pos = 0;
        state.base = '';
        break;
      case 'clear':
        clearFilters();
        state.base = '';
        state.set = 'all';
        state.pos = 0;
        break;
      case 'sets':
        return setsMenu(el);
      case 'pin':
        togglePin(key);
        pendingScroll = custom();
        break;
      case 'clear-pins':
        state.pins = '';
        if (state.set === 'pins') state.set = 'all';
        break;
      case 'collection':
        collection(key);
        break;
      case 'metric':
        return metricsMenu(el);
      case 'set-metric':
        state.metric = key;
        break;
      case 'set-scale':
        state.scale = key;
        break;
      case 'set-depth':
        state.depth = key;
        break;
      case 'back-set':
        if (remembered) {
          state = {
            ...remembered,
            pins: state.pins,
            view: 'skyline',
            metric: state.metric,
            depth: state.depth,
            scale: state.scale,
          };
          if (!state.pins && state.set === 'pins') state.set = 'all';
        } else {
          state.base = '';
          state.set = 'all';
          state.zoom = 0;
        }
        remembered = null;
        pendingScroll = true;
        break;
      case 'baseline':
        setBase(key);
        break;
      case 'zoom':
        state.zoom += key === 'in' ? -1 : 1;
        pendingScroll = true;
        break;
      case 'fit':
        state.fit = +!state.fit;
        pendingScroll = true;
        break;
      case 'pan': {
        const port = $('.viewport');
        port.scrollBy({
          left: port.clientWidth * 0.8 * Number(key),
          behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
        });
        return;
      }
      case 'move':
        return step(+key);
      case 'wide':
        state.wide = +!state.wide;
        pendingScroll = true;
        break;
      case 'open-tree': {
        if (modal.open) modal.close();
        const { r, alias } = choice(key);
        focus(key, r.id);
        state.alias = alias;
        scrollTop = true;
        remembered = null;
        break;
      }
      case 'block': {
        const [id, n, first] = key.split('~');
        const prev = state.sel;
        const alias = state.alias;
        select(id, id === prev ? state.rec : '', n || '', first || '');
        if (id === prev) state.alias = alias;
        if (state.wide) state.wide = 0;
        else panelOnly = true;
        inspect = true;
        focusStage = !!n;
        break;
      }
      case 'back-tree': {
        if (!shown.some((g) => g.ids.includes(key))) {
          focus(key);
          break;
        }
        select(key, record(key).id);
        panelOnly = true;
        pendingScroll = true;
        break;
      }
      case 'tab':
        state.tab = key;
        panelOnly = true;
        break;
      case 'stage':
        state.node = state.node === key ? '' : key;
        panelOnly = true;
        focusStage = true;
        break;
      case 'members':
        return members(key);
      case 'choose-rec': {
        state.rec = key;
        state.alias = 0;
        const slot = slotFor(state.sel);
        if (slot)
          setChoice(
            slot,
            state.sel,
            trees[state.sel].records.find((r) => r.id === key)
          );
        if (custom())
          state.pins = encodePins(
            new Map(pins()).set(state.sel, {
              r: trees[state.sel].records.find((r) => r.id === key),
              alias: 0,
            })
          );
        panelOnly = true;
        break;
      }
      case 'pair':
        compare(state.sel, key);
        break;
      case 'compare':
        compare(key);
        break;
      case 'duo':
        clearFilters();
        select(state.ay);
        Object.assign(state, { set: 'duo', view: 'skyline', base: '', zoom: 0, pos: 0, fit: 0, wide: 0 });
        pendingScroll = true;
        break;
      case 'swap':
        for (const k of ['y', 'r', 'i']) [state['a' + k], state['b' + k]] = [state['b' + k], state['a' + k]];
        break;
      case 'sort':
        state.reverse = state.sort === key ? +!state.reverse : +['size', 'records'].includes(key);
        state.sort = key;
        state.page = 0;
        break;
      case 'flip':
        state.reverse = +!state.reverse;
        state.page = 0;
        break;
      case 'page':
        state.page += Number(key);
        scrollTop = true;
        break;
      case 'download':
        return asCSV();
      case 'svg':
        return asSVG();
      default:
        return;
    }
    if (panelOnly) {
      const st = $('.tabbody').scrollTop;
      renderPanel();
      drawChart();
      if (action !== 'tab' && action !== 'block' && action !== 'back-tree') $('.tabbody').scrollTop = st;
      if (focusStage && state.node) {
        const selected = $('.timeline .picked');
        if (selected) {
          const box = $('#inspect .tabbody');
          const rect = selected.getBoundingClientRect(),
            view = box.getBoundingClientRect();
          if (rect.top < view.top || rect.bottom > view.bottom) box.scrollTop += rect.top - view.top - 12;
        }
      }
      save();
    } else renderAndSave();
    if (inspect) scrollToPanel();
    else if (oldView !== state.view || scrollTop) window.scrollTo(0, 0);
  }
  document.addEventListener('click', (e) => {
    const button = e.target.closest('[data-action]');
    if (!button) {
      const row = e.target.closest('tr[data-row]');
      if (row) act($('[data-action="open-tree"]', row));
      if (e.target === modal) {
        const r = modal.getBoundingClientRect();
        if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
          modal.close();
      }
      closePop();
      return;
    }
    e.preventDefault();
    const wasKey = e.detail === 0 && !modal.open;
    const { key, action } = button.dataset;
    act(button);
    if (wasKey && !opener && !modal.open && !document.contains(button)) {
      const twin = $$('[data-action]').find(
        (b) => b.dataset.action === action && b.dataset.key === key && b.getClientRects().length
      );
      twin?.focus({ preventScroll: true });
    }
  });
  document.addEventListener('change', (e) => {
    if (e.target.name === 'mobile-sort') {
      state.sort = e.target.value || 'base';
      state.reverse = +(state.sort === 'size' || state.sort === 'records');
      state.page = 0;
      renderAndSave();
    }
  });
  document.addEventListener('keydown', (e) => {
    if (modal.open || e.metaKey || e.ctrlKey || e.altKey) return;
    if (opener) {
      if (e.key === 'Escape') {
        e.preventDefault();
        opener.focus();
        closePop();
        return;
      }
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        const list = $$('button', pop),
          ix = list.indexOf(document.activeElement);
        list[(ix + (e.key === 'ArrowDown' ? 1 : -1) + list.length) % list.length].focus();
        e.preventDefault();
      } else if (e.key === 'Tab') closePop();
      return;
    }
    if (e.target.matches('input,select,textarea')) return;
    if (e.key === '/' || e.key === '?') {
      e.preventDefault();
      e.key === '?' ? guide() : searchDialog();
      return;
    }
    if (e.key === 'Escape' && state.wide) {
      state.wide = 0;
      renderAndSave();
      return;
    }
    if (e.target.matches('#chart .hot') && ['Enter', ' '].includes(e.key)) {
      e.preventDefault();
      e.target.dispatchEvent(new MouseEvent('click', { bubbles: true }));
      return;
    }
    if (state.view === 'skyline' && ['ArrowLeft', 'ArrowRight'].includes(e.key) && !state.base) {
      e.preventDefault();
      step(e.key === 'ArrowLeft' ? -1 : 1);
    }
  });
  document.addEventListener('pointermove', (e) => {
    if (e.pointerType === 'touch') return;
    const opt = e.target.closest('#results .option');
    if (opt) moveCursor(+opt.dataset.key, false);
    const hit = e.target.closest('[data-block],[data-tt]');
    if (hit) showTip(hit, e);
    else hideTip();
  });
  document.addEventListener('pointerleave', hideTip);
  window.addEventListener('scroll', hideTip, true);
  window.addEventListener('hashchange', () => {
    if (modal.open) modal.close();
    hideTip();
    closePop();
    state = fromHash();
    pendingScroll = true;
    remembered = null;
    render();
  });
  let frame;
  window.addEventListener('resize', () => {
    cancelAnimationFrame(frame);
    closePop();
    hideTip();
    frame = requestAnimationFrame(() => {
      if (state.view === 'skyline') {
        pendingScroll = true;
        render();
      }
    });
  });
  const resize = new ResizeObserver(() => drawChart());
  resize.observe($('#workspace'));
  render();
  document.fonts.ready.then(drawChart);
})();
