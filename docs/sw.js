// Offline support: the app shell is refreshed from the network when online; surah text is cached once used. Audio is left to the browser.
const SHELL = 'hifz-shell-v19';
const DATA = 'hifz-data';
const SHELL_FILES = ['./', 'index.html', 'config.js', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/icon-512.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(SHELL).then(c => c.addAll(SHELL_FILES)));
  self.skipWaiting();
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== SHELL && k !== DATA).map(k => caches.delete(k)))));
  self.clients.claim();
});
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin) return;
  if (/\/audio\//.test(url.pathname)) return;          // audio is streamed in ranges by the browser: leave it to the network and HTTP cache
  if (/\/s\//.test(url.pathname)) {                    // Quran text never changes: cache first
    e.respondWith(caches.open(DATA).then(async c => {
      const hit = await c.match(e.request);
      if (hit) return hit;
      const res = await fetch(e.request);
      if (res.ok) c.put(e.request, res.clone());
      return res;
    }));
    return;
  }
  e.respondWith(                                       // everything else: newest from the network, saved copy when offline
    fetch(e.request.url, {cache: 'no-cache', credentials: 'same-origin'}).then(res => {   // always ask GitHub for the newest version
      const copy = res.clone();
      caches.open(SHELL).then(c => c.put(e.request, copy));
      return res;
    }).catch(() => caches.match(e.request))
  );
});
