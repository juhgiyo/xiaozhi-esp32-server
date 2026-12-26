/* global self, workbox */

// Custom handling of the Service Worker installation and activation
self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});

// List of CDN resources
const CDN_CSS = [
  'https://unpkg.com/element-ui@2.15.14/lib/theme-chalk/index.css',
  'https://cdnjs.cloudflare.com/ajax/libs/normalize/8.0.1/normalize.min.css'
];

const CDN_JS = [
  'https://unpkg.com/vue@2.6.14/dist/vue.min.js',
  'https://unpkg.com/vue-router@3.6.5/dist/vue-router.min.js',
  'https://unpkg.com/vuex@3.6.2/dist/vuex.min.js',
  'https://unpkg.com/element-ui@2.15.14/lib/index.js',
  'https://unpkg.com/axios@0.27.2/dist/axios.min.js',
  'https://unpkg.com/opus-decoder@0.7.7/dist/opus-decoder.min.js'
];

// Runs automatically after the manifest is injected into the Service Worker
const manifest = self.__WB_MANIFEST || [];

// Check whether the CDN is on
const isCDNEnabled = manifest.some(entry => 
  entry.url === 'cdn-mode' && entry.revision === 'enabled'
);

console.log(`Service Worker initialized, CDN mode: ${isCDNEnabled ? 'on' : 'off'}`);

// Inject the workbox code
importScripts('https://storage.googleapis.com/workbox-cdn/releases/7.0.0/workbox-sw.js');
workbox.setConfig({ debug: false });

// Turn on workbox
workbox.core.skipWaiting();
workbox.core.clientsClaim();

// Precache the offline page
const OFFLINE_URL = '/offline.html';
workbox.precaching.precacheAndRoute([
  { url: OFFLINE_URL, revision: null }
]);

// Handler for the install event, prints a message in the console
self.addEventListener('install', event => {
  if (isCDNEnabled) {
    console.log('Service Worker installed, caching the CDN resources');
  } else {
    console.log('Service Worker installed, CDN mode is off, only caching local resources');
  }
  
  // Make sure the offline page is cached
  event.waitUntil(
    caches.open('offline-cache').then((cache) => {
      return cache.add(OFFLINE_URL);
    })
  );
});

// Handler for the activate event
self.addEventListener('activate', event => {
  console.log('The Service Worker is active and now controls the page');
  
  // Clean up the caches of old versions
  event.waitUntil(
    caches.keys().then(cacheNames => {
      return Promise.all(
        cacheNames.filter(cacheName => {
          // Clean up all caches except the current version
          return cacheName.startsWith('workbox-') && !workbox.core.cacheNames.runtime.includes(cacheName);
        }).map(cacheName => {
          return caches.delete(cacheName);
        })
      );
    })
  );
});

// Intercept fetch events, to see whether CDN resources come from the cache
self.addEventListener('fetch', event => {
  // Only watch the CDN cache if CDN mode is on
  if (isCDNEnabled) {
    const url = new URL(event.request.url);
    
    // For CDN resources, print whether they came from the cache
    if ([...CDN_CSS, ...CDN_JS].includes(url.href)) {
      // Only logs, and does not change the normal fetch process
      console.log(`Requesting the CDN resource: ${url.href}`);
    }
  }
});

// Only cache CDN resources in CDN mode
if (isCDNEnabled) {
  // Cache CSS files from the CDN
  workbox.routing.registerRoute(
    ({ url }) => CDN_CSS.includes(url.href),
    new workbox.strategies.CacheFirst({
      cacheName: 'cdn-stylesheets',
      plugins: [
        new workbox.expiration.ExpirationPlugin({
          maxAgeSeconds: 365 * 24 * 60 * 60, // Cached for 1 year
          maxEntries: 10, // At most 10 CSS files
        }),
        new workbox.cacheableResponse.CacheableResponsePlugin({
          statuses: [0, 200], // Cache successful responses
        }),
      ],
    })
  );

  // Cache JS files from the CDN
  workbox.routing.registerRoute(
    ({ url }) => CDN_JS.includes(url.href),
    new workbox.strategies.CacheFirst({
      cacheName: 'cdn-scripts',
      plugins: [
        new workbox.expiration.ExpirationPlugin({
          maxAgeSeconds: 365 * 24 * 60 * 60, // Cached for 1 year
          maxEntries: 20, // At most 20 JS files
        }),
        new workbox.cacheableResponse.CacheableResponsePlugin({
          statuses: [0, 200], // Cache successful responses
        }),
      ],
    })
  );
}

// Cache local static resources in either mode
workbox.routing.registerRoute(
  /\.(?:js|css|png|jpg|jpeg|svg|gif|ico|woff|woff2|eot|ttf|otf)$/,
  new workbox.strategies.StaleWhileRevalidate({
    cacheName: 'static-resources',
    plugins: [
      new workbox.expiration.ExpirationPlugin({
        maxAgeSeconds: 7 * 24 * 60 * 60, // Cached for 7 days
        maxEntries: 50, // At most 50 files
      }),
    ],
  })
);

// Cache HTML pages
workbox.routing.registerRoute(
  /\.html$/,
  new workbox.strategies.NetworkFirst({
    cacheName: 'html-cache',
    plugins: [
      new workbox.expiration.ExpirationPlugin({
        maxAgeSeconds: 1 * 24 * 60 * 60, // Cached for 1 day
        maxEntries: 10, // At most 10 HTML files
      }),
    ],
  })
);

// Offline page, handled in a more reliable way
workbox.routing.setCatchHandler(async ({ event }) => {
  // Return a default page that fits the request type
  switch (event.request.destination) {
    case 'document':
      // For a page request, return the offline page
      return caches.match(OFFLINE_URL);
    default:
      // All other requests return an error
      return Response.error();
  }
}); 