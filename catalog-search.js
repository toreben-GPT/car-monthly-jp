const lookup = document.querySelector('#lookup');
lookup.hidden = false;
const input = lookup.querySelector('input');
const rows = Array.from(lookup.querySelectorAll('[data-key]'));
function normalized(value) {
  return value.normalize('NFKC').toLowerCase().replace(/[ァ-ヶ]/g, c => String.fromCharCode(c.charCodeAt(0)-96)).replace(/[\s・‐‑–—-]/g, '');
}
input.addEventListener('input', () => {
  const query = normalized(input.value);
  let count = 0;
  for (const row of rows) {
    row.hidden = !query || !normalized(row.dataset.key).includes(query);
    if (!row.hidden) count++;
  }
  document.querySelector('#matches').textContent = query ? count + '件の車種' : '';
});
