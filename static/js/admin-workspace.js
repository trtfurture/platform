(() => {
  const root = document.querySelector('[data-admin-inbox],[data-admin-site]');
  if (root) {
    if ('serviceWorker' in navigator) navigator.serviceWorker.register('/service-worker.js?v=ks-release-52-data-seo', { updateViaCache: 'none' }).then((registration) => registration.update()).catch(() => {});
    const endpoint = root.dataset.notificationEndpoint || '/admin/notifications';
    const toast = root.querySelector('[data-admin-toast]');
    const countNodes = [...document.querySelectorAll('[data-notification-count]')];
    const known = new Set();
    let first = true;
    const show = (item) => {
      const message = `New message from ${item.name || 'a visitor'}: ${item.snippet || item.subject || 'Open inbox to reply'}`;
      if (toast) {
        toast.textContent = message;
        toast.classList.add('show');
        window.setTimeout(() => toast.classList.remove('show'), 6500);
      }
      if ('Notification' in window && Notification.permission === 'granted') {
        try {
          navigator.serviceWorker?.ready.then((registration) => registration.showNotification('New Kenya Schools message', {
            body: `${item.name || 'Visitor'}: ${item.snippet || 'Open inbox to reply'}`,
            icon: '/images/schools-icon-192.png?v=ks-brand-original-20261229',
            data: { url: item.url || '/admin/inbox' }
          })).catch(() => {});
        } catch (_) {}
      }
    };
    const poll = async () => {
      try {
        const response = await fetch(endpoint, { credentials: 'same-origin', cache: 'no-store' });
        if (!response.ok) return;
        const data = await response.json();
        countNodes.forEach((node) => {
          node.textContent = data.count || 0;
          node.hidden = !(data.count > 0);
        });
        for (const item of (data.items || [])) {
          if (!known.has(item.key)) {
            if (!first || data.count > 0) show(item);
            known.add(item.key);
          }
        }
        first = false;
      } catch (_) {}
    };
    poll();
    window.setInterval(poll, 18000);
    root.querySelector('[data-enable-notifications]')?.addEventListener('click', async () => {
      const target = toast;
      if (!('Notification' in window)) {
        if (target) { target.textContent = 'This browser does not support notifications.'; target.classList.add('show'); }
        return;
      }
      const permission = await Notification.requestPermission();
      if (target) {
        target.textContent = permission === 'granted' ? 'App notifications enabled while the admin workspace is active.' : 'Notifications were not enabled.';
        target.classList.add('show');
        window.setTimeout(() => target.classList.remove('show'), 4000);
      }
    });
    root.querySelector('[data-chat-search]')?.addEventListener('input', (event) => {
      const query = event.target.value.toLowerCase();
      root.querySelectorAll('[data-chat-item]').forEach((item) => { item.hidden = !item.dataset.search.includes(query); });
    });
    const layout = root.querySelector('.ks-chat-layout');
    if (location.search.includes('id=') && layout && window.matchMedia('(max-width:620px)').matches) layout.classList.add('chat-open');
    const back = root.querySelector('.ks-chat-main-head');
    root.querySelector('.ks-chat-back')?.addEventListener('click', () => layout?.classList.remove('chat-open'));
  }
})();

(() => {
  const key = 'ks_device_conversation_v1';
  if (location.pathname.startsWith('/conversation/')) {
    try { localStorage.setItem(key, location.pathname); } catch (_) {}
  }
  const resume = document.querySelector('[data-device-chat-resume]');
  if (resume) {
    try {
      const path = localStorage.getItem(key);
      if (path && /^\/conversation\/[A-Za-z0-9_-]+$/.test(path)) {
        resume.hidden = false;
        const link = resume.querySelector('[data-resume-link]');
        if (link) link.href = path;
        resume.querySelector('[data-start-new-chat]')?.addEventListener('click', () => {
          resume.hidden = true;
          try { localStorage.removeItem(key); } catch (_) {}
          document.querySelector('form[action="/contact"]')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
        });
      }
    } catch (_) {}
  }
})();


(() => {
  const root = document.querySelector('main.admin-shell[data-admin-site]');
  if (!root) return;
  const content = root.querySelector('.admin-content');
  const welcome = content?.querySelector('#overview');
  if (!content || !welcome || welcome.dataset.disclosuresReady === '1') return;
  welcome.dataset.disclosuresReady = '1';

  const panels = [...content.querySelectorAll(':scope > section.admin-panel')];
  if (!panels.length) return;
  const activeSection = (document.body.dataset.adminPage || '').trim();
  const isOverview = !activeSection || activeSection === 'overview';

  const setExpanded = (panel, expanded) => {
    panel.classList.toggle('is-expanded', expanded);
    panel.classList.toggle('is-collapsed', !expanded);
    const toggle = panel.querySelector(':scope > .admin-panel-heading .admin-panel-disclosure-toggle');
    const region = panel.querySelector(':scope > .admin-panel-disclosure-content');
    if (toggle) {
      toggle.setAttribute('aria-expanded', String(expanded));
      toggle.textContent = expanded ? 'Collapse' : 'Expand';
    }
    if (region) region.hidden = !expanded;
  };

  panels.forEach((panel, index) => {
    const heading = panel.querySelector(':scope > .admin-panel-heading');
    if (!heading) return;
    if (!panel.id) panel.id = `admin-panel-${index + 1}`;

    const region = document.createElement('div');
    region.className = 'admin-panel-disclosure-content';
    region.id = `${panel.id}-content`;
    let afterHeading = false;
    [...panel.childNodes].forEach((node) => {
      if (node === heading) { afterHeading = true; return; }
      if (afterHeading) region.appendChild(node);
    });
    panel.appendChild(region);

    // A fresh admin landing view starts tidy; nested open editors and histories
    // are also closed until an administrator chooses to inspect that section.
    region.querySelectorAll('details[open]').forEach((details) => details.removeAttribute('open'));

    const toggle = document.createElement('button');
    toggle.type = 'button';
    toggle.className = 'admin-panel-disclosure-toggle';
    toggle.setAttribute('aria-controls', region.id);
    toggle.addEventListener('click', () => setExpanded(panel, !panel.classList.contains('is-expanded')));
    heading.appendChild(toggle);

    setExpanded(panel, !isOverview && panel.id === activeSection);
  });

  const toolbar = document.createElement('div');
  toolbar.className = 'admin-disclosure-toolbar';
  toolbar.setAttribute('aria-label', 'Dashboard section controls');
  const label = document.createElement('span');
  label.textContent = 'Dashboard sections';
  const expandAll = document.createElement('button');
  expandAll.type = 'button';
  expandAll.textContent = 'Expand all';
  const collapseAll = document.createElement('button');
  collapseAll.type = 'button';
  collapseAll.textContent = 'Collapse sections';
  expandAll.addEventListener('click', () => panels.forEach((panel) => setExpanded(panel, true)));
  collapseAll.addEventListener('click', () => panels.forEach((panel) => setExpanded(panel, false)));
  toolbar.append(label, expandAll, collapseAll);
  welcome.appendChild(toolbar);

  const openHashPanel = () => {
    const id = decodeURIComponent((location.hash || '').slice(1));
    const panel = panels.find((item) => item.id === id);
    if (panel) setExpanded(panel, true);
  };
  window.addEventListener('hashchange', openHashPanel);
  if (location.hash) window.setTimeout(openHashPanel, 0);
})();
