document.querySelector('[data-refresh-preview]')?.addEventListener('click', () => {
  const frame = document.querySelector('.preview-panel iframe');
  if (!frame) return;
  const url = new URL(frame.src, window.location.href);
  url.searchParams.set('t', Date.now().toString());
  frame.src = url.toString();
});
