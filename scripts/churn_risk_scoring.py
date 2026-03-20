import sys
import os
import joblib
import numpy as np
import pandas as pd
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db_connection import MySQLDatabase

# Paths
PROCESSED_DATA_DIR = "datasets/processed"
MODEL_PATH = "models/minibatch_kmeans.pkl"
OUTPUT_PATH = "datasets/processed/customer_churn_risk.csv"


def normalize_risk(distances):
    """Normalize Euclidean distances into 0–100 risk score"""
    min_d = distances.min()
    max_d = distances.max()
    if max_d - min_d == 0:
        return np.zeros_like(distances)
    return ((distances - min_d) / (max_d - min_d)) * 100


def assign_risk_label(score):
    """Assign churn risk category"""
    if score <= 30:
        return "Stable"
    elif score <= 70:
        return "At-Risk"
    else:
        return "High-Risk"


def churn_risk_scoring():
    # Ensure model exists
    if not os.path.exists(MODEL_PATH):
        print("Model not found. Train model first.")
        return

    # Get all processed batch files
    processed_files = sorted(
        [f for f in os.listdir(PROCESSED_DATA_DIR) if f.startswith("processed_customer_data_")],
        key=lambda x: os.path.getmtime(os.path.join(PROCESSED_DATA_DIR, x))
    )

    if not processed_files:
        print("No processed batch files found.")
        return

    db = MySQLDatabase()
    all_customer_ids = []
    all_X = []

    # Load each batch
    for file in processed_files:
        path = os.path.join(PROCESSED_DATA_DIR, file)
        df = pd.read_csv(path)
        if df.empty:
            continue
        all_customer_ids.extend(df["CustomerID"].tolist())
        all_X.append(df.drop(columns=["CustomerID"]).values)

    X = np.vstack(all_X)
    customer_ids = np.array(all_customer_ids)
    print(f"Total customers to score: {len(customer_ids)}")

    # Load model
    model = joblib.load(MODEL_PATH)

    # Predict clusters
    clusters = model.predict(X)

    # Distance from assigned centroid
    distances = np.linalg.norm(X - model.cluster_centers_[clusters], axis=1)

    # Identify stable cluster
    cluster_dist_df = pd.DataFrame({"cluster": clusters, "distance": distances})
    stable_cluster = cluster_dist_df.groupby("cluster")["distance"].mean().idxmin()
    print(f"Stable cluster: {stable_cluster}")

    # Distance from stable centroid
    stable_centroid = model.cluster_centers_[stable_cluster]
    stable_distances = np.linalg.norm(X - stable_centroid, axis=1)

    # Normalize risk
    risk_scores = normalize_risk(stable_distances)

    # Assign risk labels
    risk_labels = [assign_risk_label(score) for score in risk_scores]

    # Create output dataframe
    result_df = pd.DataFrame({
        "CustomerID": customer_ids,
        "Cluster": clusters,
        "DistanceFromStable": stable_distances,
        "RiskScore": risk_scores,
        "RiskCategory": risk_labels
    })

    # Save results
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    result_df.to_csv(OUTPUT_PATH, index=False)
    print(f"Churn risk results saved to {OUTPUT_PATH}")

    # ---- Metrics for Monitoring ----
    total_customers = len(result_df)
    stable_count = (result_df["RiskCategory"] == "Stable").sum()
    at_risk_count = (result_df["RiskCategory"] == "At-Risk").sum()
    high_risk_count = (result_df["RiskCategory"] == "High-Risk").sum()

    # Get latest model_id for logging metrics
    latest_model = db.fetch_latest_active_model()
    if latest_model:
        model_id = latest_model["model_id"]
        db.insert_evaluation_metrics(
            model_id=model_id,
            total_customers=total_customers,
            stable_customers=stable_count,
            at_risk_customers=at_risk_count,
            high_risk_customers=high_risk_count,
            silhouette_score=0.0  # silhouette already logged during training
        )
        print("Risk distribution metrics updated in database.")
    else:
        print("Warning: No active model found in database. Metrics not logged.")


if __name__ == "__main__":
    churn_risk_scoring()