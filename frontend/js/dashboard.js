document.addEventListener("DOMContentLoaded", async () => {
  try {
    const data = await apiFetch("/dashboard");
    const { kpis, top_players, team_comparison, recent_trends } = data;

    document.getElementById("kpiPlayers").textContent = kpis.total_players;
    document.getElementById("kpiMatches").textContent = kpis.total_matches;
    document.getElementById("kpiBestAvg").textContent = kpis.best_batting_avg.value;
    document.getElementById("kpiBestAvgPlayer").textContent = `${kpis.best_batting_avg.player} (${kpis.best_batting_avg.team})`;
    document.getElementById("kpiBestSR").textContent = kpis.highest_strike_rate.value;
    document.getElementById("kpiBestSRPlayer").textContent = `${kpis.highest_strike_rate.player} (${kpis.highest_strike_rate.team})`;

    // Top Players Table
    const tbody = document.getElementById("topPlayersBody");
    tbody.innerHTML = top_players.map(p => `
      <tr>
        <td><strong>${p.name}</strong></td>
        <td><span class="badge badge-blue">${p.team}</span></td>
        <td>${p.role}</td>
        <td>${p.batting_avg}</td>
        <td>${p.strike_rate}</td>
        <td>${p.total_wickets}</td>
        <td><span class="badge badge-green">${p.cluster_label || "N/A"}</span></td>
        <td><strong>${p.impact_score}</strong></td>
      </tr>
    `).join("");

    // Recent Match Trends Chart
    new Chart(document.getElementById("trendsChart"), {
      type: "line",
      data: {
        labels: recent_trends.map(m => `${m.date} (${m.format})`),
        datasets: [
          {
            label: "Team 1 Score",
            data: recent_trends.map(m => m.team1_score),
            borderColor: "#3b82f6",
            backgroundColor: "rgba(59,130,246,0.15)",
            tension: 0.3,
            fill: true,
          },
          {
            label: "Team 2 Score",
            data: recent_trends.map(m => m.team2_score),
            borderColor: "#10b981",
            backgroundColor: "rgba(16,185,129,0.1)",
            tension: 0.3,
            fill: true,
          },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false },
    });

    // Team Win Rate Chart
    new Chart(document.getElementById("teamChart"), {
      type: "bar",
      data: {
        labels: team_comparison.map(t => t.short_name),
        datasets: [
          {
            label: "Win Rate (%)",
            data: team_comparison.map(t => t.win_rate),
            backgroundColor: "#3b82f6",
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: { y: { beginAtZero: true, max: 100 } },
      },
    });
  } catch (err) {
    document.getElementById("topPlayersBody").innerHTML =
      `<tr><td colspan="8" class="error-state">Failed to load dashboard: ${err.message}</td></tr>`;
  }
});
