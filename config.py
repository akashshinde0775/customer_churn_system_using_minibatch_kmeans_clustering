# config.py

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "root",
    "database": "customer_churn_db",
    "port": 3306
}

# Path to raw dataset (for initial seeding, optional after first ingestion)
DATA_FILE_PATH = "datasets/telecom_churn.csv"

# Batch size for incremental ingestion and preprocessing
BATCH_SIZE = 500  # updated from 100 to 500

# Risk score thresholds for categorization
RISK_THRESHOLDS = {
    "stable": (0, 30),
    "at_risk": (30, 70),
    "high_risk": (70, 100)
}