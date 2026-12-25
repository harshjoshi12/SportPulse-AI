let barChart = null;
let radarChart = null;

async function initComparison() {
  const players = await apiFetch("/players");
  const s1 = document.getElementById("player1Select");
  const s2 = document.getElementById("player2Select");

  players.forEach((p, idx) => {
    const label = `${p.name} (${p.team} - ${p.role})`;
    s1.add(new Option(label, p.id));
    s2.add(new Option(label, p.id));
    if (idx === 1) s2.value = p.id;
  });

  document.getElementById("compareBtn").addEventListener("click", runComparison);
  runComparison();
}

async function runComparison() {
  const errEl = document.getElementById("compareError");
  errEl.style.display = "none";
  const p1Id = Number(document.getElementById("player1Select").value);
  const p2Id = Number(document.getElementById("player2Select").value);

  try {
    const { player1: p1, player2: p2 } = await apiFetch("/players/compare", {
      method: "POST",
      body: JSON.stringify({ player1_id: p1Id, player2_id: p2Id }),
    });

    if (barChart) barChart.destroy();
    barChart = new Chart(document.getElementById("compareBarChart"), {
      type: "bar",
      data: {
        labels: ["Batting Avg", "Strike Rate", "Wickets", "Consistency", "Recent Form"],
        datasets: [
          { label: p1.name, data: [p1.batting_avg, p1.strike_rate, p1.total_wickets, p1.consistency_score, p1.recent_form_score], backgroundColor: "#3b82f6" },
          { label: p2.name, data: [p2.batting_avg, p2.strike_rate, p2.total_wickets, p2.consistency_score, p2.recent_form_score], backgroundColor: "#10b981" },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false },
    });

    if (radarChart) radarChart.destroy();
    radarChart = new Chart(document.getElementById("compareRadarChart"), {
      type: "radar",
      data: {
        labels: ["Batting Avg", "Strike Rate/2", "Consistency", "Recent Form", "Impact"],
        datasets: [
          { label: p1.name, data: [p1.batting_avg, p1.strike_rate / 2, p1.consistency_score, p1.recent_form_score, p1.impact_score], borderColor: "#3b82f6", backgroundColor: "rgba(59,130,246,0.2)" },
          { label: p2.name, data: [p2.batting_avg, p2.strike_rate / 2, p2.consistency_score, p2.recent_form_score, p2.impact_score], borderColor: "#10b981", backgroundColor: "rgba(16,185,129,0.2)" },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false },
    });

    document.getElementById("compareTableCard").style.display = "block";
    document.getElementById("p1Header").textContent = p1.name;
    document.getElementById("p2Header").textContent = p2.name;
    document.getElementById("compareTableBody").innerHTML = `
      <tr><td>Team &amp; Role</td><td>${p1.team_short} (${p1.role})</td><td>${p2.team_short} (${p2.role})</td></tr>
      <tr><td>Total Runs</td><td>${p1.total_runs}</td><td>${p2.total_runs}</td></tr>
      <tr><td>Batting Average</td><td>${p1.batting_avg}</td><td>${p2.batting_avg}</td></tr>
      <tr><td>Strike Rate</td><td>${p1.strike_rate}</td><td>${p2.strike_rate}</td></tr>
      <tr><td>Total Wickets</td><td>${p1.total_wickets}</td><td>${p2.total_wickets}</td></tr>
      <tr><td>Economy Rate</td><td>${p1.economy_rate}</td><td>${p2.economy_rate}</td></tr>
      <tr><td>Consistency Score</td><td>${p1.consistency_score}</td><td>${p2.consistency_score}</td></tr>
      <tr><td>Recent Form</td><td>${p1.recent_form_score}</td><td>${p2.recent_form_score}</td></tr>
    `;
  } catch (err) {
    errEl.textContent = err.message;
    errEl.style.display = "block";
  }
}

document.addEventListener("DOMContentLoaded", initComparison);
