async function initPredictions() {
  const [teams, players, metrics] = await Promise.all([
    apiFetch("/teams"),
    apiFetch("/players"),
    apiFetch("/models/metrics"),
  ]);

  const mT1 = document.getElementById("mTeam1");
  const mT2 = document.getElementById("mTeam2");
  const mToss = document.getElementById("mTossWinner");
  const pOpp = document.getElementById("pOpponent");

  teams.forEach((t, i) => {
    mT1.add(new Option(`${t.name} (${t.short_name})`, t.id));
    mT2.add(new Option(`${t.name} (${t.short_name})`, t.id));
    mToss.add(new Option(`${t.name} (${t.short_name})`, t.id));
    pOpp.add(new Option(`${t.name} (${t.short_name})`, t.id));
    if (i === 1) mT2.value = t.id;
  });

  const pSelect = document.getElementById("pPlayer");
  players.forEach(p => pSelect.add(new Option(`${p.name} (${p.team} - ${p.role})`, p.id)));

  document.getElementById("predictMatchBtn").addEventListener("click", runMatchPrediction);
  document.getElementById("predictPlayerBtn").addEventListener("click", runPlayerPrediction);

  const metricsBox = document.getElementById("modelMetricsBox");
  metricsBox.className = "kpi-grid";
  metricsBox.innerHTML = metrics.map(m => `
    <div class="kpi-card">
      <div class="kpi-label">${m.model_name.replace(/_/g, " ").toUpperCase()}</div>
      <div style="font-size:0.85rem; color:var(--accent-primary); margin-bottom:0.4rem;">${m.algorithm}</div>
      <pre style="font-size:0.78rem; color:var(--text-secondary); white-space:pre-wrap;">${JSON.stringify(m.metrics, null, 2)}</pre>
    </div>
  `).join("");
}

async function runMatchPrediction() {
  const out = document.getElementById("matchResult");
  out.innerHTML = `<div class="loading-state">Running XGBoost inference...</div>`;
  try {
    const res = await apiFetch("/predict/match", {
      method: "POST",
      body: JSON.stringify({
        team1_id: Number(document.getElementById("mTeam1").value),
        team2_id: Number(document.getElementById("mTeam2").value),
        venue: document.getElementById("mVenue").value,
        match_format: document.getElementById("mFormat").value,
        toss_winner_id: Number(document.getElementById("mTossWinner").value),
        toss_decision: document.getElementById("mTossDecision").value,
      }),
    });

    out.innerHTML = `
      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label">Predicted Winner</div><div class="kpi-value">${res.predicted_winner.name}</div><div class="kpi-sub">Confidence: ${res.confidence}%</div></div>
        <div class="kpi-card"><div class="kpi-label">${res.team1.name} Win Prob</div><div class="kpi-value">${res.team1.win_probability}%</div></div>
        <div class="kpi-card"><div class="kpi-label">${res.team2.name} Win Prob</div><div class="kpi-value">${res.team2.win_probability}%</div></div>
      </div>
      <div style="font-size:0.88rem; color:var(--text-secondary);">
        <strong>Key Influencing Factors:</strong>
        <ul style="margin-left:1.2rem; margin-top:0.35rem;">${res.influencing_factors.map(f => `<li>${f}</li>`).join("")}</ul>
        <p style="margin-top:0.6rem; color:#fbbf24;">Note: ${res.model_explanation}</p>
      </div>
    `;
  } catch (err) {
    out.innerHTML = `<div class="error-state">${err.message}</div>`;
  }
}

async function runPlayerPrediction() {
  const out = document.getElementById("playerResult");
  out.innerHTML = `<div class="loading-state">Running Random Forest inference...</div>`;
  try {
    const res = await apiFetch("/predict/player", {
      method: "POST",
      body: JSON.stringify({
        player_id: Number(document.getElementById("pPlayer").value),
        opponent_team_id: Number(document.getElementById("pOpponent").value),
        venue: document.getElementById("pVenue").value,
        match_format: document.getElementById("pFormat").value,
        batting_position: Number(document.getElementById("pBatPos").value),
      }),
    });

    out.innerHTML = `
      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label">Expected Runs</div><div class="kpi-value">${res.prediction.expected_runs}</div><div class="kpi-sub">Hist Avg: ${res.player.historical_avg}</div></div>
        <div class="kpi-card"><div class="kpi-label">Expected Wickets</div><div class="kpi-value">${res.prediction.expected_wickets ?? "N/A"}</div></div>
        <div class="kpi-card"><div class="kpi-label">Performance Category</div><div class="kpi-value">${res.prediction.expected_category}</div><div class="kpi-sub">Form: ${res.player.recent_form_score}/100</div></div>
      </div>
      <p style="font-size:0.85rem; color:#fbbf24;">${res.disclaimer}</p>
    `;
  } catch (err) {
    out.innerHTML = `<div class="error-state">${err.message}</div>`;
  }
}

document.addEventListener("DOMContentLoaded", initPredictions);
