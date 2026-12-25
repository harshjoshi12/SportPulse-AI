let playerChart = null;

async function loadTeamsFilter() {
  const teams = await apiFetch("/teams");
  const select = document.getElementById("teamFilter");
  teams.forEach(t => {
    const opt = document.createElement("option");
    opt.value = t.id;
    opt.textContent = `${t.name} (${t.short_name})`;
    select.appendChild(opt);
  });
}

async function loadPlayers() {
  const search = document.getElementById("searchInput").value.trim();
  const teamId = document.getElementById("teamFilter").value;
  const role = document.getElementById("roleFilter").value;

  const params = new URLSearchParams();
  if (search) params.append("search", search);
  if (teamId) params.append("team_id", teamId);
  if (role && role !== "All") params.append("role", role);

  const tbody = document.getElementById("playersTableBody");
  try {
    const players = await apiFetch(`/players?${params.toString()}`);
    if (!players.length) {
      tbody.innerHTML = `<tr><td colspan="6" class="empty-state">No players match your filters.</td></tr>`;
      return;
    }
    tbody.innerHTML = players.map(p => `
      <tr style="cursor: pointer;" onclick="selectPlayer(${p.id})">
        <td><strong>${p.name}</strong> ${p.is_emerging ? '<span class="badge badge-amber">Emerging</span>' : ''}</td>
        <td>${p.team}</td>
        <td>${p.role}</td>
        <td>${p.batting_avg}</td>
        <td>${p.strike_rate}</td>
        <td>${p.total_wickets}</td>
      </tr>
    `).join("");
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="6" class="error-state">${err.message}</td></tr>`;
  }
}

async function selectPlayer(playerId) {
  const nameEl = document.getElementById("profileName");
  const contentEl = document.getElementById("profileContent");
  const chartWrap = document.getElementById("profileChartWrap");

  nameEl.textContent = "Loading profile...";
  try {
    const [profile, stats] = await Promise.all([
      apiFetch(`/players/${playerId}`),
      apiFetch(`/players/${playerId}/statistics`),
    ]);

    nameEl.innerHTML = `${profile.name} <span class="badge badge-blue">${profile.team_short}</span> <span class="badge badge-green">${profile.cluster_label || profile.role}</span>`;
    contentEl.className = "";
    contentEl.innerHTML = `
      <div class="kpi-grid" style="margin-bottom: 1rem;">
        <div class="kpi-card"><div class="kpi-label">Runs (Avg / SR)</div><div class="kpi-value" style="font-size:1.25rem;">${profile.total_runs}</div><div class="kpi-sub">${profile.batting_avg} / ${profile.strike_rate}</div></div>
        <div class="kpi-card"><div class="kpi-label">Wickets (Econ)</div><div class="kpi-value" style="font-size:1.25rem;">${profile.total_wickets}</div><div class="kpi-sub">Econ: ${profile.economy_rate}</div></div>
        <div class="kpi-card"><div class="kpi-label">Consistency / Form</div><div class="kpi-value" style="font-size:1.25rem;">${profile.consistency_score}</div><div class="kpi-sub">Form: ${profile.recent_form_score}/100</div></div>
      </div>
      <div style="display:grid; grid-template-columns: 1fr 1fr; gap: 1rem; font-size: 0.88rem;">
        <div>
          <strong style="color:#34d399;">Strengths</strong>
          <ul style="margin-left:1rem; margin-top:0.35rem; color:var(--text-secondary);">
            ${profile.strengths.map(s => `<li>${s}</li>`).join("")}
          </ul>
        </div>
        <div>
          <strong style="color:#f87171;">Weaknesses</strong>
          <ul style="margin-left:1rem; margin-top:0.35rem; color:var(--text-secondary);">
            ${profile.weaknesses.map(w => `<li>${w}</li>`).join("")}
          </ul>
        </div>
      </div>
    `;

    chartWrap.style.display = "block";
    if (playerChart) playerChart.destroy();
    playerChart = new Chart(document.getElementById("playerTrendChart"), {
      type: "line",
      data: {
        labels: stats.recent_matches.map(m => `${m.opponent} (${m.format})`),
        datasets: [
          {
            label: "Runs Scored",
            data: stats.recent_matches.map(m => m.runs),
            borderColor: "#3b82f6",
            tension: 0.3,
          },
          {
            label: "Wickets Taken",
            data: stats.recent_matches.map(m => m.wickets * 15),
            borderColor: "#10b981",
            tension: 0.3,
          },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false },
    });
  } catch (err) {
    contentEl.className = "error-state";
    contentEl.textContent = err.message;
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  await loadTeamsFilter();
  await loadPlayers();
  document.getElementById("searchInput").addEventListener("input", loadPlayers);
  document.getElementById("teamFilter").addEventListener("change", loadPlayers);
  document.getElementById("roleFilter").addEventListener("change", loadPlayers);
});
