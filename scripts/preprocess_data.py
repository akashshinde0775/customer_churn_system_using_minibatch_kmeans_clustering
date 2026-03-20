import pandas as pd
import os
from sklearn.preprocessing import StandardScaler
from datetime import datetime

RAW_DATA_PATH = "datasets/raw/raw_customer_data.csv"
PROCESSED_DATA_DIR = "datasets/processed"
PROCESSED_DATA_FILE = "processed_customer_data.csv"


def preprocess_customer_data():
    """
    Preprocess raw customer data in batch:
    - Handle missing values
    - Scale numerical features
    - Save ML-ready processed dataset
    """

    if not os.path.exists(RAW_DATA_PATH):
        print("Raw data file not found. Run ingest_data.py first.")
        return None

    # Ensure processed directory exists
    os.makedirs(PROCESSED_DATA_DIR, exist_ok=True)

    # Load raw batch
    df = pd.read_csv(RAW_DATA_PATH)
    print(f"Loaded raw data with shape: {df.shape}")

    if df.empty:
        print("No data to preprocess.")
        return None

    # Preserve CustomerID for mapping
    customer_ids = df["CustomerID"]

    # Drop non-feature columns
    drop_cols = ["CustomerID", "processed_flag", "ingestion_date"]
    df_features = df.drop(columns=drop_cols, errors="ignore")

    # Convert all columns to numeric safely
    df_features = df_features.apply(pd.to_numeric, errors="coerce")

    # Fill missing values using median
    df_features = df_features.fillna(df_features.median())

    # Scale features
    scaler = StandardScaler()
    scaled_features = scaler.fit_transform(df_features)

    # Build processed DataFrame
    processed_df = pd.DataFrame(scaled_features, columns=df_features.columns)
    processed_df.insert(0, "CustomerID", customer_ids.values)

    # Save processed batch with timestamp to avoid overwrite
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    processed_file_name = f"processed_customer_data_{timestamp}.csv"
    processed_file_path = os.path.join(PROCESSED_DATA_DIR, processed_file_name)
    processed_df.to_csv(processed_file_path, index=False)

    print(f"Processed batch saved to: {processed_file_path}")
    print(f"Processed data shape: {processed_df.shape}")

    return processed_df


if __name__ == "__main__":
    preprocess_customer_data()