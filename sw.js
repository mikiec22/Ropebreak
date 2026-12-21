// Ropebreak service worker: lets the site be added to the Home Screen and shows the daily reminder.
// It does not cache pages, so players always get the latest card.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', () => {});

self.addEventListener('push', e => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (err) { d = { body: e.data ? e.data.text() : '' }; }
  e.waitUntil(self.registration.showNotification(d.title || "🔔 Today's Ropebreak card is live", {
    body: d.body || '7 new questions. Keep your streak alive!',
    icon: '/icon-192.png',
    badge: '/favicon-32.png',
    tag: 'ropebreak-daily',
    data: { url: d.url || '/?source=push' }
  }));
});

self.addEventListener('notificationclick', e => {
  e.notification.close();
  const url = (e.notification.data && e.notification.data.url) || '/';
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(list => {
    for (const c of list) { if ('focus' in c) { c.navigate(url).catch(() => {}); return c.focus(); } }
    return self.clients.openWindow(url);
  }));
});
