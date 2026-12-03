// app/static/js/home.js

// ── STATE ──────────────────────────────────────────────
let allFaqs = [];
let currentCat = '';
let searchTimeout = null;

// ── INIT ───────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  // Seed FAQs if empty, then load them
  fetch('/faq/seed').finally(() => {
    fetch('/faq/all')
      .then(r => r.json())
      .then(data => {
        allFaqs = data;
        renderFaqs(allFaqs);
      });
  });
});

// ── TAB SWITCHING ───────────────────────────────────────
function switchTab(tab, el) {
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
  el.classList.add('active');
  document.getElementById('panel-' + tab).classList.add('active');
}

// ── FAQ SEARCH ──────────────────────────────────────────
function faqSearch(query) {
  clearTimeout(searchTimeout);
  searchTimeout = setTimeout(() => {
    const q = query.trim().toLowerCase();
    let results = allFaqs;

    if (currentCat) {
      results = results.filter(f => f.category === currentCat);
    }

    if (q) {
      results = results.filter(f =>
        f.question.toLowerCase().includes(q) ||
        f.answer.toLowerCase().includes(q)
      );
    }

    renderFaqs(results, q);
  }, 250);
}

function faqCat(cat, el) {
  currentCat = cat;
  document.querySelectorAll('.cat').forEach(c => c.classList.remove('active'));
  el.classList.add('active');
  faqSearch(document.getElementById('faq-input').value);
}

function renderFaqs(faqs, highlight) {
  const container = document.getElementById('faq-results');
  if (!faqs.length) {
    container.innerHTML = `
      <div class="no-results">
        No FAQs found for that search.<br>
        <small>Try different keywords or <a href="/login">raise a ticket</a> for personalised help.</small>
      </div>`;
    return;
  }

  container.innerHTML = faqs.map(f => `
    <div class="faq-card" onclick="openSol('${f.id}')">
      <div style="flex:1">
        <div class="faq-q">${f.question}</div>
        <div class="faq-preview">${f.answer.substring(0, 120)}…</div>
      </div>
      <div style="display:flex;flex-direction:column;align-items:flex-end;gap:6px;flex-shrink:0">
        <span class="faq-cat">${f.category || 'general'}</span>
        <span class="faq-arrow">›</span>
      </div>
    </div>`).join('');
}

// ── RAG SEARCH ──────────────────────────────────────────
function ragSearch() {
  const input = document.getElementById('rag-input');
  const query = input.value.trim();
  if (!query) {
    input.focus();
    return;
  }

  const resultArea = document.getElementById('rag-result');
  resultArea.style.display = 'block';
  resultArea.innerHTML = `
    <div class="rag-loading">
      <div class="rag-loading-dots">
        <span></span><span></span><span></span>
      </div>
      <p style="margin-top:12px;font-size:13px;color:#6b7280">Searching knowledge base with AI…</p>
    </div>`;

  fetch('/rag/search', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question: query })
  })
    .then(r => r.json())
    .then(data => {
      if (!data.found || !data.answer) {
        resultArea.innerHTML = `
          <div class="rag-no-result">
            ⚠️ No relevant solution found in the vector knowledge base for:<br>
            <em>"${query}"</em><br><br>
            Try rephrasing, or <a href="/login">raise a support ticket</a> for human help.
          </div>`;
        return;
      }

      const sourcesHtml = data.sources && data.sources.length
        ? `<div class="rag-sources">
            <div class="rag-sources-label">Source Chunks Retrieved (${data.sources.length})</div>
            ${data.sources.map(s => `<span class="rag-source-chip">${s}</span>`).join('')}
           </div>`
        : '';

      resultArea.innerHTML = `
        <div class="rag-answer-label">🤖 AI Answer</div>
        <div class="rag-answer-text">${data.answer}</div>
        ${sourcesHtml}
        <div style="margin-top:16px;display:flex;gap:10px;flex-wrap:wrap">
          <button class="btn-solved" onclick="clearRag()">✓ This solved it</button>
          <a href="/login" class="btn-ticket">Still not fixed — Raise Ticket</a>
        </div>`;
    })
    .catch(() => {
      resultArea.innerHTML = `
        <div class="rag-no-result">
          ❌ Could not reach the AI search service. Please check the RAG backend is running,
          or <a href="/login">raise a ticket</a> instead.
        </div>`;
    });
}

function clearRag() {
  document.getElementById('rag-result').style.display = 'none';
  document.getElementById('rag-input').value = '';
}

// ── SOLUTION MODAL (for FAQ) ────────────────────────────
function openSol(id) {
  const faq = allFaqs.find(f => String(f.id) === String(id));
  if (!faq) return;

  document.getElementById('sol-cat').textContent = faq.category || 'General';
  document.getElementById('sol-question').textContent = faq.question;
  document.getElementById('sol-answer').textContent = faq.answer;

  document.getElementById('sol-overlay').classList.add('open');
  document.body.style.overflow = 'hidden';
}

function closeSol(event) {
  // Only close if clicking the overlay backdrop itself
  if (event && event.target !== document.getElementById('sol-overlay')) return;
  closeSolBtn();
}

function closeSolBtn() {
  document.getElementById('sol-overlay').classList.remove('open');
  document.body.style.overflow = '';
}

// Close modal on Escape
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') closeSolBtn();
});
