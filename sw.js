/* Network first: always the newest handbook when online, the last copy when offline. */
const CACHE = "mrh-v1";
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", e => {
  const r = e.request;
  if (r.method !== "GET") return;
  const u = new URL(r.url);
  const mine = u.origin === self.location.origin;
  const lib = /(^|\.)cdnjs\.cloudflare\.com$|(^|\.)fonts\.(googleapis|gstatic)\.com$/.test(u.hostname);
  if (!mine && !lib) return;
  e.respondWith(
    fetch(mine ? new Request(r.url, {cache: "no-cache"}) : r)
      .then(res => { if (res.ok || res.type === "opaque") { const c = res.clone(); caches.open(CACHE).then(k => k.put(r, c)); } return res; })
      .catch(() => caches.match(r, {ignoreSearch: true}).then(hit => hit || caches.match("./")))
  );
});
