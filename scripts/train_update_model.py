import sys
import os
import joblib
import pandas as pd
import numpy as np
from datetime import datetime
from sklearn.cluster import MiniBatchKMeans
from sklearn.metrics import silhouette_score
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from db_connection import MySQLDatabase

# Paths
PROCESSED_DATA_DIR = "datasets/processed"
MODEL_DIR = "models"
MODEL_PATH = os.path.join(MODEL_DIR, "minibatch_kmeans.pkl")

# Model parameters
N_CLUSTERS = 4
BATCH_SIZE = 256
RANDOM_STATE = 42


def train_or_update_model():
    # Get all processed batch files
    processed_files = sorted(
        [f for f in os.listdir(PROCESSED_DATA_DIR) if f.startswith("processed_customer_data_")],
        key=lambda x: os.path.getmtime(os.path.join(PROCESSED_DATA_DIR, x))
    )

    if not processed_files:
        print("No processed batch files found. Run preprocess_data.py first.")
        return

    os.makedirs(MODEL_DIR, exist_ok=True)
    db = MySQLDatabase()

    all_customers_X = []
    all_customer_ids = []

    # Load each processed batch
    for file in processed_files:
        path = os.path.join(PROCESSED_DATA_DIR, file)
        df = pd.read_csv(path)
        if df.empty:
            continue
        all_customer_ids.extend(df["CustomerID"].tolist())
        all_customers_X.append(df.drop(columns=["CustomerID"]).values)

    X = np.vstack(all_customers_X)
    print(f"Total training data shape: {X.shape}")

    # Load existing model or train new
    if os.path.exists(MODEL_PATH):
        model = joblib.load(MODEL_PATH)
        print("Existing model loaded. Updating with partial_fit() for incremental learning.")
        model.partial_fit(X)
        model_version = "incremental"
    else:
        print("No existing model found. Training new MiniBatch K-Means model.")
        model = MiniBatchKMeans(
            n_clusters=N_CLUSTERS,
            batch_size=BATCH_SIZE,
            random_state=RANDOM_STATE
        )
        model.fit(X)
        model_version = "initial"

    # Save updated model
    joblib.dump(model, MODEL_PATH)
    print("Model saved successfully.")

    # Predict clusters
    cluster_labels = model.predict(X)

    # Distance from assigned centroid
    distances = np.linalg.norm(X - model.cluster_centers_[cluster_labels], axis=1)

    # Identify stable cluster (minimum average distance)
    df_analysis = pd.DataFrame({
        "CustomerID": all_customer_ids,
        "cluster": cluster_labels,
        "distance": distances
    })
    stable_cluster = df_analysis.groupby("cluster")["distance"].mean().idxmin()
    print(f"Stable cluster identified: {stable_cluster}")

    # Silhouette score
    sil_score = silhouette_score(X, cluster_labels)

    # ---- DATABASE UPDATES ----

    # Save model registry info and get inserted model_id
    model_id = db.insert_model_registry(
        model_name="MiniBatchKMeans",
        model_version=model_version,
        is_active=1
    )

    # Save evaluation metrics using model_id
    db.insert_evaluation_metrics(
        model_id=model_id,
        total_customers=len(X),
        stable_customers=(df_analysis["cluster"] == stable_cluster).sum(),
        at_risk_customers=0,
        high_risk_customers=0,
        silhouette_score=float(sil_score)
    )

    # Mark all processed customers in DB
    db.mark_customers_processed(all_customer_ids)

    print("Model registry & evaluation metrics saved.")
    print(f"Silhouette Score: {sil_score:.4f}")


if __name__ == "__main__":
    train_or_update_model()