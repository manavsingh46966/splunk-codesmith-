// CodeSmith — SPL Shield Panel

async function scanQuery() {
  const query = document.getElementById('shield-query-input').value.trim();
  if (!query) { updateStatus('Paste a query first.'); return; }

  const resultsDiv = document.getElementById('shield-scan-results');
  resultsDiv.classList.remove('hidden');

  ['data', 'resource', 'rbac', 'syntax'].forEach(type => {
    document.getElementById('sc-' + type + '-status').textContent = 'Scanning...';
    document.getElementById('sc-' + type + '-detail').textContent = '';
    document.getElementById('sc-' + type).className = 'cs-shield-card';
  });

  updateStatus('Running 4 shield agents in parallel...');

  try {
    const resp = await fetch('/en-US/splunkd/__raw/services/codesmith/shield_single', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query })
    });

    const data = await resp.json();

    ['data', 'resource', 'rbac', 'syntax'].forEach(type => {
      const result = data[type] || {};
      const card = document.getElementById('sc-' + type);
      const statusEl = document.getElementById('sc-' + type + '-status');
      const detailEl = document.getElementById('sc-' + type + '-detail');

      if (result.pass) {
        card.classList.add('shield-pass');
        statusEl.textContent = '✓ Pass';
      } else if (result.warn) {
        card.classList.add('shield-warn');
        statusEl.textContent = '⚠ Warning';
      } else {
        card.classList.add('shield-fail');
        statusEl.textContent = '✗ Failed';
      }

      detailEl.textContent = result.detail || '';
    });

    updateStatus('Scan complete — ' + new Date().toLocaleTimeString());

  } catch (err) {
    updateStatus('Error: ' + err.message);
  }
}

function updateStatus(msg) {
  const el = document.getElementById('cs-status');
  if (el) el.textContent = msg;
}