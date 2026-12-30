const CACHE_VERSION = 'kenya-schools-pwa-release-53-discovery-consistency-20261230';
const SHELL_CACHE = `${CACHE_VERSION}-shell`;
const PAGE_CACHE = `${CACHE_VERSION}-public-pages`;
const MEDIA_CACHE = `${CACHE_VERSION}-school-media`;
// Keep first-install downloads small. Other assets are cached automatically when requested.
const SHELL = [
  '/', '/offline.html', '/manifest.webmanifest?v=ks-brand-original-20261229',
  '/css/site.css?v=ks-release-52-data-seo', '/css/site-premium-dark.css?v=ks-release-52-data-seo',
  '/css/site-consistency.css?v=ks-2026-12-30-discovery-1',
  '/css/assistant.css?v=ks-release-52-data-seo', '/css/evolve-1.css?v=ks-release-52-data-seo',
  '/css/home-ad-layout.css?v=ks-release-52-data-seo', '/js/app.js?v=ks-release-52-data-seo',
  '/js/return-hub.js?v=ks-2026-12-30-discovery-1',
  '/js/workforce.js?v=ks-release-52-data-seo',
  '/images/schools-icon-192.png?v=ks-brand-original-20261229',
  '/images/schools-mark.svg?v=ks-brand-original-20261229',
  '/images/apple-touch-icon.png?v=ks-brand-original-20261229',
  '/images/favicon-48.png?v=ks-brand-original-20261229',
  '/images/favicon-32.png?v=ks-brand-original-20261229',
  '/images/kenyanschools-assistant.svg?v=ks-release-52-data-seo',
  '/images/kenya-schools-profile.jpg?v=ks-brand-original-20261229',
  '/images/kenya-flag.webp?v=ks-brand-original-20261229'
];
const NEVER_CACHE_PREFIXES = ['/admin', '/track-portal', '/conversation', '/jobs/account', '/my-opportunities', '/classroom/', '/invite/dashboard/', '/api', '/payment', '/checkout', '/sponsored'];

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(SHELL_CACHE).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((key) => !key.startsWith(CACHE_VERSION)).map((key) => caches.delete(key)))).then(() => self.clients.claim()));
});

self.addEventListener('message', (event) => {
  if (event.data?.type !== 'CACHE_SCHOOL') return;
  const port = event.ports?.[0];
  const pageUrl = new URL(event.data.url || '/', self.location.origin);
  if (pageUrl.origin !== self.location.origin || !pageUrl.pathname.startsWith('/school/')) {
    port?.postMessage({ ok: false, message: 'Only public school profile pages can be saved.' });
    return;
  }
  event.waitUntil((async () => {
    try {
      const pageResponse = await fetch(pageUrl.pathname, { credentials: 'omit' });
      if (!pageResponse.ok) throw new Error('The school profile could not be downloaded. Check your connection and try again.');
      const pageCache = await caches.open(PAGE_CACHE);
      await pageCache.put(pageUrl.pathname, pageResponse.clone());
      const mediaCache = await caches.open(MEDIA_CACHE);
      const assets = [...new Set((event.data.assets || []).map((value) => new URL(value, self.location.origin)).filter((url) => url.origin === self.location.origin && url.pathname.startsWith('/uploads/') || url.origin === self.location.origin && url.pathname.startsWith('/images/')))].slice(0, 30);
      await Promise.allSettled(assets.map(async (asset) => {
        const response = await fetch(asset.href, { credentials: 'omit' });
        if (response.ok) await mediaCache.put(asset.href, response);
      }));
      port?.postMessage({ ok: true, message: 'Saved for offline viewing on this device.' });
    } catch (error) {
      port?.postMessage({ ok: false, message: error.message || 'The profile could not be saved.' });
    }
  })());
});

self.addEventListener('fetch', (event) => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== 'GET' || url.origin !== self.location.origin) return;
  if (NEVER_CACHE_PREFIXES.some((prefix) => url.pathname.startsWith(prefix))) return;

  if (request.mode === 'navigate') {
    event.respondWith((async () => {
      try {
        const response = await fetch(request);
        const cacheControl = (response.headers.get('Cache-Control') || '').toLowerCase();
        if (response.ok && !cacheControl.includes('no-store') && !cacheControl.includes('private') && !NEVER_CACHE_PREFIXES.some((prefix) => url.pathname.startsWith(prefix))) {
          const cache = await caches.open(PAGE_CACHE);
          await cache.put(request, response.clone());
        }
        return response;
      } catch (_) {
        const cached = await caches.match(request) || await caches.match(url.pathname) || await caches.match('/');
        return cached || caches.match('/offline.html');
      }
    })());
    return;
  }

  if (url.pathname.startsWith('/css/') || url.pathname.startsWith('/js/') || url.pathname.startsWith('/images/')) {
    event.respondWith((async () => {
      const cache = await caches.open(SHELL_CACHE);
      const cached = await cache.match(request) || await caches.match(request);
      const network = fetch(request).then((response) => {
        if (response.ok) cache.put(request, response.clone());
        return response;
      }).catch(() => null);
      return cached || await network || new Response('', { status: 504 });
    })());
    return;
  }

  if (url.pathname.startsWith('/uploads/')) {
    event.respondWith((async () => {
      const cached = await caches.match(request);
      if (cached) return cached;
      const response = await fetch(request);
      const contentType = response.headers.get('content-type') || '';
      const length = Number(response.headers.get('content-length') || 0);
      // Cache public images only; never cache large video files or private uploads.
      if (response.ok && contentType.startsWith('image/') && (!length || length <= 6 * 1024 * 1024)) {
        const cache = await caches.open(MEDIA_CACHE);
        await cache.put(request, response.clone());
      }
      return response;
    })());
  }
});


self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const target = new URL(event.notification.data?.url || '/admin/inbox', self.location.origin).href;
  event.waitUntil((async () => {
    const windows = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    for (const client of windows) {
      if ('focus' in client) {
        await client.navigate(target);
        return client.focus();
      }
    }
    if (self.clients.openWindow) return self.clients.openWindow(target);
  })());
});
