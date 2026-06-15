// ============================================
// CodeSmith — Investigate Panel
// All agent calls go through orchestrator.py
// ============================================

const CS = {
  sessionId: null,
  question: null,
  answers: [],
  queries: [],
  results: null,

  status(msg) {
    document.getElementById('cs-status').textContent = msg;
  },

  show(id) {
    document.getElementById(id).classList.remove('hidden');
  },

  agentState(agentId, state) {
    // state: idle | active | done | error
    const el = document.getElementById('agent-' + agentId);
    if (!el) return;
    el.className = 'cs-agent ' + state;
  },

  async post(endpoint, data) {
    const resp = await fetch('/en-US/splunkd/__raw/services/codesmith/' + endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });
    if (!resp.ok) throw new Error('API error: ' + resp.status);
    return resp.json();
  }
};

async function startInvestigation() {
  const question = document.getElementById('cs-question').value.trim();
  if (!question) { CS.status('Please enter a question.'); return; }

  CS.question = question;
  CS.sessionId = 'cs_' + Date.now();
  CS.status('Starting investigation... session ' + CS.sessionId);

  document.getElementById('cs-investigate-btn').disabled = true;

  // Show pipeline
  CS.show('cs-pipeline');
  CS.agentState('domain', 'active');

  try {
    // Step 1: Domain detection + Interview
    CS.status('Domain Detector running...');
    const interviewResp = await CS.post('interview', {
      session_id: CS.sessionId,
      question: question
    });

    CS.agentState('domain', 'done');
    CS.agentState('decomposer', 'active');

    // Show interview questions
    const interviewDiv = document.getElementById('cs-interview');
    const questionsList = document.getElementById('cs-questions-list');
    questionsList.innerHTML = '';

    interviewResp.questions.forEach((q, i) => {
      questionsList.innerHTML += `
        <div class="cs-question-item">
          <div class="cs-question-text">${i + 1}. ${q}</div>
          <input class="cs-question-input" id="answer-${i}" placeholder="Your answer..." />
        </div>
      `;
    });

    CS.show('cs-interview');
    CS.status('Answer the 3 questions then click Submit.');

  } catch (err) {
    CS.status('Error: ' + err.message);
    CS.agentState('domain', 'error');
  }
}

async function submitAnswers() {
  const answers = [];
  for (let i = 0; i < 3; i++) {
    const el = document.getElementById('answer-' + i);
    answers.push(el ? el.value.trim() : '');
  }
  CS.answers = answers;

  CS.agentState('decomposer', 'active');
  CS.status('Decomposer breaking investigation into 6 queries...');

  try {
    const decompResp = await CS.post('decompose', {
      session_id: CS.sessionId,
      question: CS.question,
      answers: CS.answers
    });

    CS.agentState('decomposer', 'done');
    CS.agentState('spl', 'active');
    CS.queries = decompResp.queries;

    // Show queries for approval
    const queriesList = document.getElementById('cs-queries-list');
    queriesList.innerHTML = '';

    decompResp.queries.forEach((q, i) => {
      queriesList.innerHTML += `
        <div class="cs-query-card">
          <div class="cs-query-title">Query ${i + 1} — ${q.purpose}</div>
          <div class="cs-query-spl">${escapeHtml(q.spl)}</div>
        </div>
      `;
    });

    CS.agentState('spl', 'done');
    CS.show('cs-queries');
    CS.status('Review queries then click Approve to run SPL Shield + Execute.');

  } catch (err) {
    CS.status('Error in decompose: ' + err.message);
    CS.agentState('decomposer', 'error');
  }
}

async function approveAndExecute() {
  CS.agentState('shield', 'active');
  CS.show('cs-shield-results');
  CS.status('SPL Shield scanning all 6 queries in parallel...');

  try {
    // SPL Shield scan
    const shieldResp = await CS.post('shield', {
      session_id: CS.sessionId,
      queries: CS.queries
    });

    CS.agentState('shield', 'done');

    // Update shield UI
    ['data', 'resource', 'rbac', 'syntax'].forEach(type => {
      const result = shieldResp[type];
      const card = document.getElementById('shield-' + type);
      if (!card) return;
      card.className = 'cs-shield-item ' + (result.pass ? 'shield-pass' : result.warn ? 'shield-warn' : 'shield-fail');
      card.textContent = type.toUpperCase() + ': ' + (result.pass ? '✓ Pass' : result.warn ? '⚠ Warn' : '✗ Fail');
    });

    // MCP execution
    CS.agentState('mcp', 'active');
    CS.status('Executing all 6 queries via Splunk MCP Server...');

    const execResp = await CS.post('execute', {
      session_id: CS.sessionId,
      queries: CS.queries,
      shield_results: shieldResp
    });

    CS.agentState('mcp', 'done');

    // Correlation
    CS.agentState('correlation', 'active');
    CS.status('Correlation Agent reading all results...');

    const correlResp = await CS.post('correlate', {
      session_id: CS.sessionId,
      results: execResp.results
    });

    CS.agentState('correlation', 'done');
    CS.agentState('plainenglish', 'active');
    CS.agentState('timeline', 'active');
    CS.agentState('fix', 'active');

    // Results
    CS.show('cs-results');

    document.getElementById('cs-root-cause').textContent =
      correlResp.root_cause || 'Analysis complete. See details below.';

    // Timeline
    const timelineEl = document.getElementById('cs-timeline');
    timelineEl.innerHTML = '';
    (correlResp.timeline || []).forEach(item => {
      timelineEl.innerHTML += `
        <div class="cs-timeline-item">
          <div class="cs-timeline-time">${item.time}</div>
          <div class="cs-timeline-event">${item.event}</div>
        </div>
      `;
    });

    // Fixes
    const fixesEl = document.getElementById('cs-fixes');
    fixesEl.innerHTML = '';
    (correlResp.fixes || []).forEach(fix => {
      fixesEl.innerHTML += `<div class="cs-fix-item">${fix}</div>`;
    });

    CS.agentState('plainenglish', 'done');
    CS.agentState('timeline', 'done');
    CS.agentState('fix', 'done');
    CS.status('Investigation complete. ' + new Date().toLocaleTimeString());

  } catch (err) {
    CS.status('Error: ' + err.message);
    CS.agentState('shield', 'error');
  }
}

function exportPDF() { CS.status('Generating PDF report...'); CS.post('export_pdf', { session_id: CS.sessionId }); }
function sendSlack() { CS.status('Sending to Slack...'); CS.post('export_slack', { session_id: CS.sessionId }); }
function createJira() { CS.status('Creating Jira ticket...'); CS.post('export_jira', { session_id: CS.sessionId }); }

function escapeHtml(str) {
  return String(str).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}