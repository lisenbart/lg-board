/* @ds-bundle: {"format":4,"namespace":"LB","components":[{"name":"Button"},{"name":"StatusPill"},{"name":"StatusPop"},{"name":"DataTable"},{"name":"KpiStrip"},{"name":"Segmented"},{"name":"Topbar"},{"name":"Sidebar"},{"name":"LoadChip"},{"name":"EmptyState"}]} */
(function () {
  var React = window.React, h = React.createElement;
  function cx() { return Array.prototype.filter.call(arguments, Boolean).join(' '); }

  /* ---- Status catalogue: internal keys are FROZEN; only phase + client label are added ---- */
  var PHASES = ['start', 'work', 'review', 'client', 'fix', 'done', 'paused', 'cancelled'];
  var PHASE_LABEL = { start: 'Start', work: 'Work', review: 'Studio check', client: 'Client', fix: 'Fix', done: 'Done', paused: 'Paused', cancelled: 'Stopped' };
  var CLIENT_LABEL = { start: 'Ready to Start', work: 'WIP', review: 'WIP', fix: 'WIP', client: 'Client review', done: 'Closed', paused: 'On Pause', cancelled: 'Cancelled' };
  var PHASE_OF = {
    'Ready to Start': 'start',
    'WIP · Art': 'work', 'WIP · MD': 'work', 'WIP · DEV': 'work', 'to DEV': 'work', 'Add SFX': 'work', 'SFX in': 'work', 'Finalize · MD': 'work',
    'Art · LP': 'review', 'HTML · LP': 'review', 'TL Check': 'review', 'Ready to send': 'review', 'Sent to LP': 'review', 'Send · HTML': 'review',
    'Art · Client': 'client', 'HTML · Client': 'client', 'Preview · Client': 'client', 'Client': 'client',
    'Need Fixing': 'fix', 'Need Fixing · Art': 'fix', 'Need Fixing · HTML': 'fix', 'Need Fixing · Art/HTML': 'fix',
    'Closed': 'done', 'On Pause': 'paused', 'Cancelled': 'cancelled'
  };
  var LINES = {
    playables: ['Ready to Start', 'WIP · Art', 'Art · LP', 'Art · Client', 'Need Fixing · Art', 'to DEV', 'WIP · DEV', 'WIP · MD', 'HTML · LP', 'Send · HTML', 'HTML · Client', 'Need Fixing · HTML', 'Need Fixing · Art/HTML', 'Add SFX', 'SFX in', 'Closed', 'On Pause', 'Cancelled'],
    mgx: ['Ready to Start', 'WIP · MD', 'Finalize · MD', 'TL Check', 'Ready to send', 'Sent to LP', 'Preview · Client', 'Client', 'Need Fixing', 'Closed', 'On Pause', 'Cancelled']
  };
  function phaseOf(status) { return PHASE_OF[status] || 'work'; }

  function Button(p) {
    var v = p.variant || 'default';
    return h('button', { type: 'button', className: cx('lb-btn', v !== 'default' && 'lb-btn-' + v, p.icon && !p.children && 'lb-btn-icon', p.className), onClick: p.onClick, title: p.title, 'aria-label': p.ariaLabel }, p.icon || null, p.children);
  }

  function StatusPill(p) {
    var ph = phaseOf(p.status);
    var text = p.audience === 'client' ? CLIENT_LABEL[ph] : p.status;
    if (p.audience === 'client' && (ph === 'review' || ph === 'fix')) ph = 'work';
    var props = { className: cx('lb-pill', 'lb-ph-' + ph, 'lb-pill-fixed', p.current && 'lb-pill-current'), title: text };
    if (p.onClick) { props.type = 'button'; props.onClick = p.onClick; props['aria-haspopup'] = 'dialog'; return h('button', props, text); }
    return h('span', props, text);
  }

  function StatusPop(p) {
    var mode = p.mode || 'full';
    var pick = p.onPick || function () {};
    if (mode === 'next') {
      return h('div', { className: 'lb-pop lb-pop-next', role: 'dialog', 'aria-label': 'Next step' },
        h('div', { className: 'lb-pop-head' }, h('span', { className: 'lb-pop-title' }, 'Next step')),
        h('div', { className: 'lb-pop-actions' }, (p.options || []).map(function (s) { return h(StatusPill, { key: s, status: s, onClick: function () { pick(s); } }); })));
    }
    var list = p.statuses || LINES[p.line || 'playables'];
    var groups = PHASES.map(function (ph) { return { ph: ph, items: list.filter(function (s) { return phaseOf(s) === ph; }) }; }).filter(function (g) { return g.items.length; });
    return h('div', { className: 'lb-pop', role: 'dialog', 'aria-label': 'Status' },
      h('div', { className: 'lb-pop-head' }, h('span', { className: 'lb-pop-title' }, 'Status'), p.current ? h('span', { className: 'lb-pop-sub' }, 'now: ' + p.current) : null),
      p.actions && p.actions.length ? h('div', { className: 'lb-pop-actions', style: { paddingBottom: 8, marginBottom: 4, borderBottom: '1px solid var(--line-soft)' } }, p.actions.map(function (a, i) { return h(Button, { key: a, variant: i === 0 ? 'primary' : 'default', onClick: function () { pick(a); } }, a); })) : null,
      groups.map(function (g, gi) {
        return h('div', { key: g.ph, className: 'lb-pop-group', style: gi === 0 ? { borderTop: 0 } : null },
          h('span', { className: 'lb-pop-phase' }, PHASE_LABEL[g.ph]),
          h('div', { className: 'lb-pop-items' }, g.items.map(function (s) { return h(StatusPill, { key: s, status: s, current: s === p.current, onClick: function () { pick(s); } }); })));
      }));
  }

  function DataTable(p) {
    var cols = p.columns || [];
    return h('div', { className: 'lb-table-wrap', style: p.style },
      h('table', { className: 'lb-table' },
        h('thead', null, h('tr', null, cols.map(function (c) { return h('th', { key: c.key, className: c.align === 'num' ? 'lb-num' : null, style: c.width ? { width: c.width } : null }, c.label); }))),
        h('tbody', null, (p.rows || []).map(function (r, i) {
          if (r.kind === 'group') return h('tr', { key: i, className: 'lb-group' }, h('td', { colSpan: cols.length }, r.label));
          return h('tr', { key: i, className: cx(r.kind === 'total' && 'lb-total', r.tint && 'lb-tint-' + r.tint), onClick: r.onClick, style: r.onClick ? { cursor: 'pointer' } : null },
            cols.map(function (c) { var v = r.cells ? r.cells[c.key] : r[c.key]; return h('td', { key: c.key, className: cx(c.align === 'num' && 'lb-num', c.muted && 'lb-muted', c.strong && 'lb-strong') }, v == null ? '' : v); }));
        }))));
  }

  function KpiStrip(p) {
    var items = p.items || [];
    if (p.variant === 'cards') return h('div', { className: 'lb-kpi-cards' }, items.map(function (k, i) { return h('div', { key: i, className: 'lb-kpi-card' }, h('div', { className: 'v' }, k.value), h('div', { className: 'l' }, k.label)); }));
    var out = [];
    items.forEach(function (k, i) {
      if (k.sep && i) out.push(h('span', { key: 's' + i, className: 'lb-kpi-sep' }));
      out.push(h('span', { key: i, className: 'lb-kpi' }, h('b', null, k.value), k.label));
    });
    return h('div', { className: 'lb-kpis' }, out);
  }

  function Segmented(p) {
    var items = p.items || [];
    if (items.length < 2) return null;
    var on = p.onChange || function () {};
    if (p.variant === 'chips') return h('div', { className: 'lb-chips', role: 'group', 'aria-label': p.label }, items.map(function (it) {
      return h('button', { key: it.id, type: 'button', 'aria-pressed': it.id === p.value ? 'true' : 'false', onClick: function () { on(it.id); } }, it.color ? h('span', { className: 'lb-dot', style: { background: it.color } }) : null, it.label);
    }));
    return h('div', { className: 'lb-seg', role: 'tablist' }, items.map(function (it) {
      return h('button', { key: it.id, type: 'button', role: 'tab', 'aria-selected': it.id === p.value ? 'true' : 'false', onClick: function () { on(it.id); } }, it.label);
    }));
  }

  function Topbar(p) {
    var me = p.me || {};
    return h('header', { className: 'lb-topbar' },
      h('div', { className: 'lb-topbar-title' }, p.title, p.subtitle ? h('span', { className: 'sep' }, '·') : null, p.subtitle ? h('span', { className: 'lb-topbar-sub' }, p.subtitle) : null),
      p.month ? h('div', { className: 'lb-month' }, h('button', { type: 'button', 'aria-label': 'Previous month' }, '‹'), h('span', null, p.month), h('button', { type: 'button', 'aria-label': 'Next month' }, '›')) : null,
      h('span', { className: 'lb-spacer' }),
      p.right || null,
      p.notices != null ? h('span', { className: 'lb-bell' }, h(Button, { variant: 'ghost', icon: h('svg', { width: 16, height: 16, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 1.8, strokeLinecap: 'round', strokeLinejoin: 'round', 'aria-hidden': 'true' }, h('path', { d: 'M6 8a6 6 0 0 1 12 0c0 7 3 8 3 8H3s3-1 3-8' }), h('path', { d: 'M10 20a2 2 0 0 0 4 0' })), ariaLabel: 'Notices' }), p.notices > 0 ? h('span', { className: 'lb-badge' }, p.notices) : null) : null,
      me.name ? h('button', { type: 'button', className: 'lb-me', 'aria-label': 'Switch seat' }, h('span', { className: 'lb-av' }, me.initial || me.name[0]), h('span', null, me.name), h('span', { className: 'seat' }, me.seat), '▾') : null);
  }

  function Chev(open) {
    return h('svg', { width: 12, height: 12, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 2.4, strokeLinecap: 'round', 'aria-hidden': 'true', style: { color: 'var(--sidebar-label)' } }, h('path', { d: open ? 'M6 9l6 6 6-6' : 'M9 6l6 6-6 6' }));
  }
  function Sidebar(p) {
    var cur = p.current || '';
    var curClient = cur.indexOf('/') > 0 ? cur.split('/')[0] : null;
    var init = {}; (p.clients || []).forEach(function (c) { init[c.id] = p.open ? p.open.indexOf(c.id) >= 0 : c.id === curClient; });
    var st = React.useState(init), open = st[0], setOpen = st[1];
    return h('nav', { className: 'lb-side', style: p.style },
      h('div', { className: 'lb-side-brand' }, h('div', { className: 'lb-side-mark' }, 'LG'), h('div', { className: 'lb-side-word' }, 'LISENBART', h('br'), h('span', null, 'GAMES'))),
      h('div', { className: 'lb-side-label' }, 'PIPELINE'),
      (p.clients || []).map(function (c) {
        var isOpen = !!open[c.id];
        return h(React.Fragment, { key: c.id },
          h('button', { type: 'button', className: 'lb-side-client', 'aria-expanded': isOpen ? 'true' : 'false', onClick: function () { var n = Object.assign({}, open); n[c.id] = !isOpen; setOpen(n); } },
            h('span', { className: 'lb-dot', style: { background: c.color } }), h('span', { className: 'name' }, c.name), c.count != null ? h('span', { className: 'count' }, c.count) : null, Chev(isOpen)),
          isOpen ? (c.lines || []).map(function (l) { var id = c.id + '/' + l; return h('button', { key: id, type: 'button', className: 'lb-side-item', 'aria-current': id === cur ? 'page' : null }, h('span', { className: 'pip' }), l); }) : null);
      }),
      p.cabinet && p.cabinet.length ? h('div', { className: 'lb-side-label gap' }, 'CABINET') : null,
      (p.cabinet || []).map(function (m) { return h('button', { key: m, type: 'button', className: 'lb-side-item cab', 'aria-current': m === cur ? 'page' : null }, m); }));
  }

  function LoadChip(p) {
    return h('span', { className: 'lb-load', title: p.name + ' · ' + p.role }, h('span', { className: 'lb-av' }, p.initial || (p.name || '?')[0]), h('span', { className: 'who' }, p.name),
      h('span', { className: 'role' }, p.role), h('span', { className: 'n' }, '· ' + p.projects + ' · ' + (p.hours || 0) + ' h'));
  }

  function EmptyState(p) {
    return h('div', { className: 'lb-empty' }, h('span', null, h('b', null, p.title || 'Nothing here this month.'), p.hint ? ' ' + p.hint : ''), p.action || null);
  }

  var api = { Button: Button, StatusPill: StatusPill, StatusPop: StatusPop, DataTable: DataTable, KpiStrip: KpiStrip, Segmented: Segmented, Topbar: Topbar, Sidebar: Sidebar, LoadChip: LoadChip, EmptyState: EmptyState,
    status: { PHASES: PHASES, PHASE_LABEL: PHASE_LABEL, CLIENT_LABEL: CLIENT_LABEL, LINES: LINES, phaseOf: phaseOf } };
  window.LB = Object.assign(window.LB || {}, api);
})();
