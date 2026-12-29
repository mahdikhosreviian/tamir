/* Tamir PWA service worker.
   - Navigations: network-first (fresh index.html after each deploy), offline fallback.
   - Hashed static assets: stale-while-revalidate.
   - API/media/admin: network-only (never cached) => no stale or sensitive data.
   Bump CACHE_VERSION when changing caching behavior. */
const CACHE_VERSION = "mobinmotor-static-v5";
const CORE = ["/offline.html", "/manifest.webmanifest", "/favicon.png?v=5"];
const MAX_STATIC_ENTRIES = 80;

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(CACHE_VERSION)
      .then((cache) => cache.addAll(CORE))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE_VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

function isCacheableStatic(url, request) {
  if (url.origin !== self.location.origin) return false;
  if (request.destination === "document") return false;
  if (
    url.pathname.startsWith("/api/") ||
    url.pathname.startsWith("/media/") ||
    url.pathname.startsWith("/admin/") ||
    url.pathname.startsWith("/static/") ||
    url.pathname === "/sw.js"
  ) {
    return false;
  }
  return true;
}

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;

  const url = new URL(request.url);

  // SPA navigation: always try network so a new deploy is picked up; fall
  // back to the offline page only when the network is unavailable.
  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request).catch(() =>
        caches.match("/offline.html").then((hit) => hit || Response.error())
      )
    );
    return;
  }

  if (!isCacheableStatic(url, request)) return;

  event.respondWith(
    caches.match(request).then((hit) => {
      const network = fetch(request)
        .then((res) => {
          if (res && res.ok) {
            const copy = res.clone();
            caches.open(CACHE_VERSION).then((cache) =>
              cache.put(request, copy).then(() =>
                cache.keys().then((keys) => {
                  if (keys.length > MAX_STATIC_ENTRIES) cache.delete(keys[0]);
                })
              )
            );
          }
          return res;
        })
        .catch(() => hit || Response.error());
      return hit || network;
    })
  );
});
