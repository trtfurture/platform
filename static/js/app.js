(() => {
  const toggle = document.querySelector('.nav-toggle');
  const nav = document.querySelector('.main-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', () => {
      const open = nav.classList.toggle('is-open');
      toggle.setAttribute('aria-expanded', String(open));
      toggle.textContent = open ? 'Close' : 'Menu';
    });
  }
  const banner = document.getElementById('cookie-banner');
  const customPanel = document.getElementById('cookie-custom-panel');
  const cookie = (name) => document.cookie.split('; ').find((item) => item.startsWith(name + '='))?.split('=').slice(1).join('=') || '';
  const saveCookie = (name, value) => {
    const secure = location.protocol === 'https:' ? '; Secure' : '';
    document.cookie = `${name}=${encodeURIComponent(value)}; Max-Age=31536000; Path=/; SameSite=Lax${secure}`;
  };
  const analytics = document.getElementById('cookie-analytics');
  const hideCookiePanel = () => { if (banner) banner.hidden = true; if (customPanel) customPanel.hidden = true; };
  const setChoices = (allowAnalytics, mode) => {
    saveCookie('schools_analytics', allowAnalytics ? '1' : '0');
    saveCookie('schools_cookie_consent', mode);
    hideCookiePanel();
    window.location.reload();
  };
  if (banner) {
    if (!cookie('schools_cookie_consent')) banner.hidden = false;
    if (analytics) analytics.checked = cookie('schools_analytics') === '1';
    document.querySelectorAll('[data-cookie-all]').forEach((button) => button.addEventListener('click', () => setChoices(true, 'all')));
    document.querySelectorAll('[data-cookie-essential]').forEach((button) => button.addEventListener('click', () => setChoices(false, 'essential')));
    document.querySelectorAll('[data-cookie-customize]').forEach((button) => button.addEventListener('click', () => { if (customPanel) customPanel.hidden = false; }));
    document.querySelectorAll('[data-cookie-save]').forEach((button) => button.addEventListener('click', () => setChoices(Boolean(analytics?.checked), 'custom')));
    document.querySelectorAll('[data-cookie-cancel]').forEach((button) => button.addEventListener('click', () => { if (customPanel) customPanel.hidden = true; }));
    document.querySelectorAll('[data-open-cookie-settings]').forEach((button) => button.addEventListener('click', () => {
      banner.hidden = false;
      if (customPanel) customPanel.hidden = false;
      if (analytics) analytics.checked = cookie('schools_analytics') === '1';
      banner.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }));
  }
  // Send a prepared copy of directory-support enquiries to the configured WhatsApp inbox.
  // The ordinary POST still saves the message in the website inbox; WhatsApp requires the
  // visitor to tap Send inside WhatsApp, so the site never claims a message was sent for them.
  document.querySelectorAll('[data-whatsapp-support-form]').forEach((form) => {
    form.addEventListener('submit', () => {
      const raw = form.getAttribute('data-whatsapp-phone') || '';
      let digits = raw.replace(/\D/g, '');
      if (digits.startsWith('2540') && digits.length === 13) digits = '254' + digits.slice(4);
      else if (digits.length === 10 && digits.startsWith('0')) digits = '254' + digits.slice(1);
      else if (digits.length === 9 && /^[17]/.test(digits)) digits = '254' + digits;
      else if (digits.startsWith('00')) digits = digits.slice(2);
      if (digits.length < 10 || digits.length > 15) return;
      const value = (name) => form.querySelector(`[name="${name}"]`)?.value?.trim() || '';
      const message = [
        'Hello Kenya Schools team. I am contacting you through kenyanschools.co.ke.',
        `Name: ${value('name')}`,
        `Email: ${value('email')}`,
        `Phone: ${value('phone')}`,
        `Subject: ${value('subject')}`,
        `Message: ${value('message')}`
      ].filter((line) => !line.endsWith(': ')).join('\n');
      const url = `https://wa.me/${digits}?text=${encodeURIComponent(message)}`;
      window.open(url, '_blank', 'noopener,noreferrer');
    });
  });
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => navigator.serviceWorker.register('/service-worker.js').catch(() => {}));
  }
})();
