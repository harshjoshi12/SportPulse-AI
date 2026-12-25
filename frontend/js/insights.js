async function loadInsights() {
  const grid = document.getElementById("insightsGrid");
  try {
    const data = await apiFetch("/insights");
    grid.innerHTML = data.insights.map(item => `
      <div class="card">
        <span class="badge badge-blue" style="margin-bottom:0.6rem;">${item.category}</span>
        <h3 class="card-title" style="margin-bottom:0.5rem;">${item.title}</h3>
        <p style="font-size:0.88rem; color:var(--text-secondary); margin-bottom:0.6rem;">${item.summary}</p>
        <div style="font-size:0.75rem; color:var(--accent-secondary);">Source: ${item.source}</div>
      </div>
    `).join("");
  } catch (err) {
    grid.innerHTML = `<div class="error-state">${err.message}</div>`;
  }
}

async function loadRankings() {
  const role = document.getElementById("rankRoleFilter").value;
  const tbody = document.getElementById("rankingsBody");
  try {
    const rows = await apiFetch(`/rankings?role=${encodeURIComponent(role)}&limit=20`);
    tbody.innerHTML = rows.map(r => `
      <tr>
        <td><strong>#${r.rank}</strong></td>
        <td><strong>${r.name}</strong></td>
        <td>${r.team}</td>
        <td>${r.role}</td>
        <td>${r.batting_avg}</td>
        <td>${r.strike_rate}</td>
        <td>${r.total_wickets}</td>
        <td><span class="badge badge-green">${r.cluster_label || "N/A"}</span></td>
        <td><strong>${r.ranking_score}</strong></td>
      </tr>
    `).join("");
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="9" class="error-state">${err.message}</td></tr>`;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  loadInsights();
  loadRankings();
  document.getElementById("rankRoleFilter").addEventListener("change", loadRankings);
});
