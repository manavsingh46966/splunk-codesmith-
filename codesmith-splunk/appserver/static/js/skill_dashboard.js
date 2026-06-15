// CodeSmith — Skill Dashboard

async function loadSkills() {
  try {
    const resp = await fetch('/en-US/splunkd/__raw/services/codesmith/skills');
    const data = await resp.json();

    document.getElementById('skill-indexes').textContent = data.indexes_count || '0';
    document.getElementById('skill-sourcetypes').textContent = data.sourcetypes_count || '0';
    document.getElementById('skill-fields').textContent = data.fields_count || '0';
    document.getElementById('skill-queries').textContent = data.queries_run || '0';
    document.getElementById('skill-investigations').textContent = data.investigations || '0';
    document.getElementById('skill-patterns').textContent = data.patterns || '0';

    const cardsList = document.getElementById('skill-cards-list');
    cardsList.innerHTML = '';

    (data.skill_cards || []).forEach(card => {
      cardsList.innerHTML += `
        <div class="cs-skill-card" style="text-align:left;margin-bottom:10px;">
          <div class="cs-skill-title">${card.category}</div>
          <div style="font-size:13px;color:var(--cs-text)">${card.summary}</div>
        </div>
      `;
    });

  } catch (err) {
    console.error('Skill load error:', err);
  }
}

function exportOnboardingGuide() {
  fetch('/en-US/splunkd/__raw/services/codesmith/onboarding_guide')
    .then(r => r.blob())
    .then(blob => {
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'codesmith-onboarding.pdf';
      a.click();
    });
}

loadSkills();