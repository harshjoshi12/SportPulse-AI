import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from app.database import Base, engine, SessionLocal
from app.services.data_pipeline import clean_and_load_database
from app.ml.match_prediction import train_match_model
from app.ml.player_prediction import train_player_models
from app.ml.player_clustering import train_and_assign_clusters


def run_training_pipeline():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        print("1. Running data pipeline & populating SQLite...")
        summary = clean_and_load_database(db)
        print("   Loaded:", summary)

        print("2. Training & evaluating Match Outcome Prediction (XGBoost)...")
        match_metrics = train_match_model(db)
        print("   Match Model Metrics:", match_metrics)

        print("3. Training & evaluating Player Performance Prediction (Random Forest)...")
        player_metrics = train_player_models(db)
        print("   Player Model Metrics:", player_metrics)

        print("4. Training & assigning Player Clusters (K-Means)...")
        cluster_metrics = train_and_assign_clusters(db)
        print("   Clustering Metrics:", cluster_metrics)
    finally:
        db.close()


if __name__ == "__main__":
    run_training_pipeline()
