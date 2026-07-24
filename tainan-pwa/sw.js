/* ============================================================
 * sw.js - 府城饕客地圖 Service Worker
 * 提供離線快取、PWA 安裝支援與資源更新機制
 * ============================================================ */

const CACHE_VERSION = 'v1.0.0';
const APP_SHELL_CACHE = `tainan-food-shell-${CACHE_VERSION}`;
const RUNTIME_CACHE = `tainan-food-runtime-${CACHE_VERSION}`;
const IMAGE_CACHE = `tainan-food-images-${CACHE_VERSION}`;

// 需要在安裝階段預先快取的核心檔案（App Shell）
const APP_SHELL_FILES = [
  './',
  './index.html',
  './manifest.json',
  './icons/icon-192.png',
  './icons/icon-512.png',
];

const ALL_CACHES = [APP_SHELL_CACHE, RUNTIME_CACHE, IMAGE_CACHE];

/* ---------------- install：預先快取 App Shell ---------------- */
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches
      .open(APP_SHELL_CACHE)
      .then((cache) => cache.addAll(APP_SHELL_FILES))
      .then(() => self.skipWaiting())
  );
});

/* ---------------- activate：清除舊版快取 ---------------- */
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((key) => !ALL_CACHES.includes(key))
            .map((key) => caches.delete(key))
        )
      )
      .then(() => self.clients.claim())
  );
});

/* ---------------- fetch：依資源類型採不同快取策略 ---------------- */
self.addEventListener('fetch', (event) => {
  const { request } = event;

  // 只處理 GET 請求
  if (request.method !== 'GET') return;

  const url = new URL(request.url);

  // 1) 導覽請求（HTML）：Network First，離線時回退快取的 index.html
  if (request.mode === 'navigate') {
    event.respondWith(networkFirst(request, APP_SHELL_CACHE, './index.html'));
    return;
  }

  // 2) 圖片資源（含 Unsplash 等外部圖床）：Cache First + 背景更新
  if (
    request.destination === 'image' ||
    /\.(png|jpg|jpeg|webp|gif|svg)$/i.test(url.pathname)
  ) {
    event.respondWith(staleWhileRevalidate(request, IMAGE_CACHE));
    return;
  }

  // 3) 同網域的靜態資源（manifest、icons）：Cache First
  if (url.origin === self.location.origin) {
    event.respondWith(cacheFirst(request, APP_SHELL_CACHE));
    return;
  }

  // 4) 第三方資源（Tailwind CDN、Google Fonts、FontAwesome、GA）：
  //    Stale While Revalidate，離線也能使用先前快取的版本
  event.respondWith(staleWhileRevalidate(request, RUNTIME_CACHE));
});

/* ---------------- 快取策略函式 ---------------- */

// Cache First：先查快取，沒有才發網路請求並存入快取
async function cacheFirst(request, cacheName) {
  const cached = await caches.match(request);
  if (cached) return cached;

  try {
    const response = await fetch(request);
    if (response && response.status === 200) {
      const cache = await caches.open(cacheName);
      cache.put(request, response.clone());
    }
    return response;
  } catch (err) {
    return cached || Response.error();
  }
}

// Network First：優先嘗試網路，失敗才使用快取（適合 HTML 導覽）
async function networkFirst(request, cacheName, fallbackUrl) {
  try {
    const response = await fetch(request);
    if (response && response.status === 200) {
      const cache = await caches.open(cacheName);
      cache.put(request, response.clone());
    }
    return response;
  } catch (err) {
    const cached = await caches.match(request);
    if (cached) return cached;
    if (fallbackUrl) {
      const fallback = await caches.match(fallbackUrl);
      if (fallback) return fallback;
    }
    return Response.error();
  }
}

// Stale While Revalidate：立即回傳快取，同時背景更新快取
async function staleWhileRevalidate(request, cacheName) {
  const cache = await caches.open(cacheName);
  const cached = await cache.match(request);

  const fetchPromise = fetch(request)
    .then((response) => {
      if (response && response.status === 200) {
        cache.put(request, response.clone());
      }
      return response;
    })
    .catch(() => cached);

  return cached || fetchPromise;
}

/* ---------------- message：支援前端觸發立即更新 ---------------- */
self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});
