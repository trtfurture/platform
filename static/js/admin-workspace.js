
(() => {
  const shell = document.querySelector('.admin-shell');
  const sidebar = document.getElementById('admin-sidebar');
  if (!shell || !sidebar) return;
  const toggle = shell.querySelector('[data-admin-nav-toggle]');
  const close = shell.querySelector('[data-admin-nav-close]');
  const mobile = () => window.matchMedia('(max-width: 900px)').matches;
  const setOpen = (open) => {
    shell.classList.toggle('admin-nav-open', open);
    if (toggle) {
      toggle.setAttribute('aria-expanded', String(open));
      toggle.setAttribute('aria-label', open ? 'Close navigation' : (mobile() ? 'Open navigation' : 'Collapse navigation'));
    }
  };
  const setCollapsed = (collapsed) => {
    shell.classList.toggle('admin-sidebar-collapsed', collapsed);
    try { localStorage.setItem('ks_admin_sidebar_collapsed', collapsed ? '1' : '0'); } catch (_) {}
    if (toggle) {
      toggle.setAttribute('aria-expanded', String(!collapsed));
      toggle.setAttribute('aria-label', collapsed ? 'Expand navigation' : 'Collapse navigation');
    }
  };
  let saved = false;
  try { saved = localStorage.getItem('ks_admin_sidebar_collapsed') === '1'; } catch (_) {}
  if (!mobile()) setCollapsed(saved);
  else setOpen(false);
  toggle?.addEventListener('click', () => {
    if (mobile()) setOpen(!shell.classList.contains('admin-nav-open'));
    else setCollapsed(!shell.classList.contains('admin-sidebar-collapsed'));
  });
  close?.addEventListener('click', () => setOpen(false));
  sidebar.querySelectorAll('a').forEach((link) => link.addEventListener('click', () => { if (mobile()) setOpen(false); }));
  document.addEventListener('keydown', (event) => { if (event.key === 'Escape' && shell.classList.contains('admin-nav-open')) setOpen(false); });
  window.addEventListener('resize', () => { if (!mobile()) setOpen(false); });
})();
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
