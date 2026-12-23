(function () {
  const capacitor = window.Capacitor;
  const isNative = capacitor && typeof capacitor.isNativePlatform === 'function' && capacitor.isNativePlatform();
  window.CIVICSYNC_API_BASE = isNative ? 'http://127.0.0.1:8000' : '';
})();
