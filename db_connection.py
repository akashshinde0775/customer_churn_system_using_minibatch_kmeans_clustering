import pymysql
from config import DB_CONFIG

class MySQLDatabase:
    def __init__(self):
        self.connection = None
        self.connect()

    def connect(self):
        """Connect to MySQL using PyMySQL."""
        try:
            self.connection = pymysql.connect(
                host=DB_CONFIG['host'],
                user=DB_CONFIG['user'],
                password=DB_CONFIG['password'],
                database=DB_CONFIG['database'],
                port=DB_CONFIG['port'],
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=True
            )
            print("Successfully connected to MySQL via PyMySQL")
        except Exception as e:
            print(f"Error connecting to MySQL: {e}")

    # ----------------------------------------------------
    # CUSTOMER DATA
    # ----------------------------------------------------
    def insert_customer_data(self, data):
        """
        Insert multiple customer records into customer_data table.
        """
        query = """
        INSERT INTO customer_data
        (AccountWeeks, ContractRenewal, DataPlan, DataUsage, CustServCalls,
         DayMins, DayCalls, MonthlyCharge, OverageFee, RoamMins)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        try:
            with self.connection.cursor() as cursor:
                cursor.executemany(query, data)
            print(f"{len(data)} customer records inserted successfully.")
        except Exception as e:
            print(f"Error inserting customer data: {e}")

    def fetch_unprocessed_customers_batch(self, batch_size):
        """
        Fetch unprocessed customers (processed_flag=0) in batches.
        """
        query = f"SELECT * FROM customer_data WHERE processed_flag = 0 LIMIT {batch_size}"
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query)
                return cursor.fetchall()
        except Exception as e:
            print(f"Error fetching unprocessed customers: {e}")
            return []

    def mark_customers_processed(self, customer_ids):
        """
        Set processed_flag = 1 for processed customers
        """
        query = "UPDATE customer_data SET processed_flag = 1 WHERE CustomerID = %s"
        try:
            with self.connection.cursor() as cursor:
                for cid in customer_ids:
                    cursor.execute(query, (cid,))
        except Exception as e:
            print(f"Error updating processed flag: {e}")

    # ----------------------------------------------------
    # MODEL REGISTRY
    # ----------------------------------------------------
    def insert_model_registry(self, model_name, model_version, is_active=1):
        query = """
        INSERT INTO model_registry (model_name, model_version, is_active)
        VALUES (%s, %s, %s)
        """
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query, (model_name, model_version, is_active))
                return cursor.lastrowid  # <-- returns the inserted model_id
        except Exception as e:
            print(f"Error inserting model registry: {e}")
            return None

    def fetch_latest_active_model(self):
        """
        Fetch the latest active model info from model_registry
        """
        query = "SELECT * FROM model_registry WHERE is_active=1 ORDER BY train_date DESC LIMIT 1"
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query)
                return cursor.fetchone()
        except Exception as e:
            print(f"Error fetching latest active model: {e}")
            return None

    # ----------------------------------------------------
    # EVALUATION METRICS
    # ----------------------------------------------------
    def insert_evaluation_metrics(self, model_id, total_customers, stable_customers,
                                  at_risk_customers, high_risk_customers, silhouette_score):
        """
        Insert evaluation metrics for monitoring
        """
        query = """
        INSERT INTO evaluation_metrics
        (model_id, total_customers, stable_customers,
         at_risk_customers, high_risk_customers, silhouette_score)
        VALUES (%s, %s, %s, %s, %s, %s)
        """
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(
                    query,
                    (model_id, total_customers, stable_customers,
                     at_risk_customers, high_risk_customers, silhouette_score)
                )
        except Exception as e:
            print(f"Error inserting evaluation metrics: {e}")