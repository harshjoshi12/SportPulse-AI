async function loadTeams() {
  const tbody = document.getElementById("teamsTableBody");
  try {
    const teams = await apiFetch("/teams");
    tbody.innerHTML = teams.map(t => `
      <tr style="cursor:pointer;" onclick="loadTeamDetail(${t.id})">
        <td><strong>${t.name}</strong> (${t.short_name})</td>
        <td>${t.matches_played}</td>
        <td>${t.wins}</td>
        <td>${t.losses}</td>
        <td><span class="badge badge-blue">${t.win_rate}%</span></td>
        <td>${t.batting_strength}</td>
        <td>${t.bowling_strength}</td>
      </tr>
    `).join("");

    new Chart(document.getElementById("teamStrengthChart"), {
      type: "bar",
      data: {
        labels: teams.map(t => t.short_name),
        datasets: [
          { label: "Batting Strength", data: teams.map(t => t.batting_strength), backgroundColor: "#3b82f6" },
          { label: "Bowling Strength", data: teams.map(t => t.bowling_strength), backgroundColor: "#10b981" },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, max: 100 } } },
    });
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="7" class="error-state">${err.message}</td></tr>`;
  }
}

async function loadTeamDetail(teamId) {
  const title = document.getElementById("teamDetailTitle");
  const body = document.getElementById("teamDetailBody");
  title.textContent = "Loading team history...";
  try {
    const t = await apiFetch(`/teams/${teamId}`);
    title.textContent = `${t.name} (${t.short_name}) — Recent Matches`;
    body.className = "table-wrapper";
    body.innerHTML = `
      <table>
        <thead><tr><th>Date</th><th>Format</th><th>Opponent</th><th>Result</th><th>Margin</th></tr></thead>
        <tbody>
          ${t.recent_history.map(m => `
            <tr>
              <td>${m.date}</td>
              <td>${m.format}</td>
              <td>${m.opponent}</td>
              <td><span class="badge ${m.result === "Won" ? "badge-green" : "badge-red"}">${m.result}</span></td>
              <td>${m.margin}</td>
            </tr>
          `).join("")}
        </tbody>
      </table>
    `;
  } catch (err) {
    body.className = "error-state";
    body.textContent = err.message;
  }
}

document.addEventListener("DOMContentLoaded", loadTeams);
