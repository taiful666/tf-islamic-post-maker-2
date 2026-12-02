/* TF CineMotion service worker: makes the app installable and lets it open offline.
   The page itself is fetched fresh whenever there is internet (so updates arrive at once);
   icons, fonts and the small export library are cached after first use. */
const VERSION = 'tfcm-v25';
const SHELL = ['./', './index.html', './manifest.webmanifest', './icons/icon-192.png', './icons/icon-512.png', './icons/maskable-512.png', './icons/apple-touch-icon.png', './music/sufi-ney-sleep-meditation.js', './library/quran-bn.js', './brand/prosantir-barta-logo.png', './brand/logo.js', './fonts/offline-fonts.css', './vendor/mp4-muxer.js'];
const CACHE_HOSTS = ['fonts.googleapis.com', 'fonts.gstatic.com', 'cdn.jsdelivr.net'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  // the page: network first, cached copy when offline
  if (req.mode === 'navigate') {
    e.respondWith(fetch(req).then(res => { const copy = res.clone(); caches.open(VERSION).then(c => c.put('./index.html', copy)); return res; })
      .catch(() => caches.match('./index.html')));
    return;
  }
  const same = url.origin === self.location.origin && url.pathname.startsWith(new URL('./', self.location).pathname);
  // never cache the big AI models / runtimes (hundreds of MB)
  const big = /huggingface|hf\.co|onnxruntime|transformers/i.test(url.href);
  if (big || !(same || CACHE_HOSTS.includes(url.hostname))) return;
  e.respondWith(caches.open(VERSION).then(async c => {
    const hit = await c.match(req);
    const net = fetch(req).then(res => { if (res && (res.ok || res.type === 'opaque')) c.put(req, res.clone()); return res; }).catch(() => hit);
    return hit || net;
  }));
});
