import sys
import os
import pandas as pd
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db_connection import MySQLDatabase

PROCESSED_DIR = "datasets/processed"


def evaluate_model():
    # Collect all churn risk batch files
    risk_files = sorted(
        [f for f in os.listdir(PROCESSED_DIR) if f.startswith("customer_churn_risk") and f.endswith(".csv")],
        key=lambda x: os.path.getmtime(os.path.join(PROCESSED_DIR, x))
    )

    if not risk_files:
        print("No churn risk files found. Run churn_risk_scoring.py first.")
        return

    # Load DB
    db = MySQLDatabase()

    all_dfs = []
    for file in risk_files:
        path = os.path.join(PROCESSED_DIR, file)
        df = pd.read_csv(path)
        if not df.empty:
            all_dfs.append(df)

    if not all_dfs:
        print("No valid risk data found in processed batches.")
        return

    # Combine all batches
    df_all = pd.concat(all_dfs, ignore_index=True)

    # Core metrics
    total_customers = len(df_all)
    stable_customers = (df_all["RiskCategory"] == "Stable").sum()
    at_risk_customers = (df_all["RiskCategory"] == "At-Risk").sum()
    high_risk_customers = (df_all["RiskCategory"] == "High-Risk").sum()

    # Risk statistics
    avg_risk_score = df_all["RiskScore"].mean()
    max_risk_score = df_all["RiskScore"].max()

    print("Evaluation Summary")
    print("------------------")
    print(f"Total Customers   : {total_customers}")
    print(f"Stable Customers  : {stable_customers}")
    print(f"At-Risk Customers : {at_risk_customers}")
    print(f"High-Risk Customers: {high_risk_customers}")
    print(f"Average Risk Score: {avg_risk_score:.2f}")
    print(f"Max Risk Score    : {max_risk_score:.2f}")

    # Get latest active model for logging metrics
    latest_model = db.fetch_latest_active_model()
    if latest_model:
        model_id = latest_model["model_id"]
        db.insert_evaluation_metrics(
            model_id=model_id,
            total_customers=total_customers,
            stable_customers=stable_customers,
            at_risk_customers=at_risk_customers,
            high_risk_customers=high_risk_customers,
            silhouette_score=0.0  # silhouette already captured during training
        )
        print("Evaluation metrics successfully stored in database.")
    else:
        print("Warning: No active model found in database. Metrics not logged.")


if __name__ == "__main__":
    evaluate_model()