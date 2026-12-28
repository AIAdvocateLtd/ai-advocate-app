/*
 * AI Advocate — Service Worker
 *
 * Minimal PWA-compliant service worker required by Google Play / PWABuilder.
 *
 * Strategy:
 *   - Network-first for HTML navigations (so the user always gets fresh React bundles).
 *   - Cache-first for hashed JS/CSS/static assets (instant repeat loads).
 *   - Bypass everything API-related (/api/*) — the app must never serve stale legal data.
 *
 * Versioning: bump CACHE_VERSION when shipping breaking changes to force clients to
 * drop the old cache on activate.
 */

const CACHE_VERSION = "aa-v4";  // v4: drops caches that pinned an old unhashed bundle / images
const STATIC_CACHE = `${CACHE_VERSION}-static`;

const PRECACHE_URLS = [
  "/",
  "/manifest.json",
  "/assets/icon-192.png",
  "/assets/icon-512.png",
  "/assets/apple-touch-icon.png",
  "/assets/splash-midframe.jpg",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(STATIC_CACHE)
      .then((cache) => cache.addAll(PRECACHE_URLS).catch(() => null))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((k) => k.startsWith("aa-") && !k.startsWith(CACHE_VERSION))
            .map((k) => caches.delete(k))
        )
      )
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;

  const url = new URL(req.url);

  // Never cache API calls — legal data must always be live.
  if (url.pathname.startsWith("/api/")) return;

  // Skip cross-origin (analytics, Stripe, etc.).
  if (url.origin !== self.location.origin) return;

  // Network-first for navigations / HTML.
  if (req.mode === "navigate" || (req.headers.get("accept") || "").includes("text/html")) {
    event.respondWith(
      fetch(req, { cache: "no-store" })
        .then((res) => {
          const copy = res.clone();
          caches.open(STATIC_CACHE).then((c) => c.put(req, copy)).catch(() => null);
          return res;
        })
        .catch(() => caches.match(req).then((r) => r || caches.match("/")))
    );
    return;
  }

  // Never store the app shell (HTML) in place of a missing image/video, which would break it until caches are cleared
  const store = (res) => {
    if (res && res.status === 200 && res.type === "basic" && !(res.headers.get("content-type") || "").includes("text/html")) {
      const copy = res.clone();
      caches.open(STATIC_CACHE).then((c) => c.put(req, copy)).catch(() => null);
    }
    return res;
  };

  // Cache-first only for content-hashed build files (a new release always has new names).
  if (/\/static\/.+\.[0-9a-f]{8,}\.(chunk\.)?(js|css)$/.test(url.pathname)) {
    event.respondWith(caches.match(req).then((cached) => cached || fetch(req).then(store)));
    return;
  }

  // Everything else (images, icons, unhashed files): network-first so updates always show; cache only when offline.
  event.respondWith(fetch(req).then(store).catch(() => caches.match(req)));
});

// Allow the page to trigger an immediate update.
self.addEventListener("message", (event) => {
  if (event.data === "SKIP_WAITING") self.skipWaiting();
});
