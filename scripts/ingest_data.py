import sys
import os
import pandas as pd
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import BATCH_SIZE
from db_connection import MySQLDatabase

RAW_DATA_DIR = "datasets/raw"
RAW_DATA_FILE = "raw_customer_data.csv"


def ingest_unprocessed_customer_data():
    """
    Fetch unprocessed customer records from MySQL in batches,
    mark them as processed, and store them as raw data for preprocessing.
    """

    # Ensure raw data directory exists
    os.makedirs(RAW_DATA_DIR, exist_ok=True)

    # Initialize DB connection
    db = MySQLDatabase()

    # Fetch unprocessed customers in batch
    records = db.fetch_unprocessed_customers_batch(BATCH_SIZE)

    if not records:
        print("No new unprocessed customer data found.")
        return None

    # Extract customer IDs to mark as processed
    customer_ids = [r["CustomerID"] for r in records]

    # Mark these customers as processed in DB
    db.mark_customers_processed(customer_ids)

    # Convert batch to DataFrame
    df = pd.DataFrame(records)

    # Save raw snapshot
    raw_file_path = os.path.join(RAW_DATA_DIR, RAW_DATA_FILE)
    df.to_csv(raw_file_path, index=False)

    print(f"Ingested {len(df)} records in this batch.")
    print(f"Raw data saved to: {raw_file_path}")

    return df


if __name__ == "__main__":
    ingest_unprocessed_customer_data()