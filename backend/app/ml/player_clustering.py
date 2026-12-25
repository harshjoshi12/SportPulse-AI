import json
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
from sqlalchemy.orm import Session

from app.models.sport import Player, ModelMetric


def train_and_assign_clusters(db: Session, n_clusters: int = 5) -> dict:
    players = db.query(Player).all()
    if len(players) < n_clusters:
        return {"status": "skipped", "reason": "Not enough players"}

    X = np.array([
        [p.batting_avg, p.strike_rate, p.total_wickets, p.economy_rate, p.consistency_score]
        for p in players
    ])
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = kmeans.fit_predict(X_scaled)
    sil_score = round(float(silhouette_score(X_scaled, labels)), 4)

    # Map each cluster centroid to a meaningful cricket archetype
    cluster_names = {}
    for cid in range(n_clusters):
        members = [p for p, lbl in zip(players, labels) if lbl == cid]
        avg_bat = np.mean([m.batting_avg for m in members])
        avg_sr = np.mean([m.strike_rate for m in members])
        avg_wkts = np.mean([m.total_wickets for m in members])
        avg_econ = np.mean([m.economy_rate for m in members if m.economy_rate > 0] or [8.0])

        if avg_wkts > 45 and avg_bat < 20:
            cluster_names[cid] = "Wicket-Taking Bowler" if avg_econ >= 7.1 else "Economical Bowler"
        elif avg_wkts > 25 and avg_bat >= 20:
            cluster_names[cid] = "Impact All-Rounder"
        elif avg_sr >= 145:
            cluster_names[cid] = "Aggressive Batsman"
        else:
            cluster_names[cid] = "Consistent Anchor"

    for p, lbl in zip(players, labels):
        p.cluster_label = cluster_names[int(lbl)]

    metrics = {"silhouette_score": sil_score, "n_clusters": n_clusters, "cluster_map": cluster_names}
    existing = db.query(ModelMetric).filter(ModelMetric.model_name == "player_clustering").first()
    if existing:
        existing.metrics_json = json.dumps(metrics)
    else:
        db.add(ModelMetric(
            model_name="player_clustering",
            algorithm="K-Means Clustering",
            task_type="clustering",
            metrics_json=json.dumps(metrics),
        ))
    db.commit()
    return metrics
