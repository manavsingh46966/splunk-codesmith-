// CodeSmith — Settings Panel

function loadSettings() {
  const saved = JSON.parse(localStorage.getItem('codesmith_settings') || '{}');
  if (saved.near_endpoint) document.getElementById('near-endpoint').value = saved.near_endpoint;
  if (saved.near_model) document.getElementById('near-model').value = saved.near_model;
  if (saved.mcp_endpoint) document.getElementById('mcp-endpoint').value = saved.mcp_endpoint;
  if (saved.slack_webhook) document.getElementById('slack-webhook').value = saved.slack_webhook;
  if (saved.jira_url) document.getElementById('jira-url').value = saved.jira_url;
  if (typeof saved.private_mode !== 'undefined') document.getElementById('toggle-private').checked = saved.private_mode;
  if (typeof saved.contribute_mode !== 'undefined') document.getElementById('toggle-contribute').checked = saved.contribute_mode;
}

function saveSettings() {
  const settings = {
    near_endpoint: document.getElementById('near-endpoint').value,
    near_model: document.getElementById('near-model').value,
    mcp_endpoint: document.getElementById('mcp-endpoint').value,
    slack_webhook: document.getElementById('slack-webhook').value,
    jira_url: document.getElementById('jira-url').value,
    private_mode: document.getElementById('toggle-private').checked,
    contribute_mode: document.getElementById('toggle-contribute').checked
  };

  localStorage.setItem('codesmith_settings', JSON.stringify(settings));

  // Also save to Splunk backend
  fetch('/en-US/splunkd/__raw/services/codesmith/settings', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(settings)
  });

  document.getElementById('cs-status').textContent = 'Settings saved — ' + new Date().toLocaleTimeString();
}

loadSettings();