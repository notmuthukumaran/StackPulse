try {
  const saved = localStorage.getItem('stackpulse-theme');
  document.documentElement.dataset.theme = saved === 'light' ? 'light' : 'dark';
} catch (_) {}
