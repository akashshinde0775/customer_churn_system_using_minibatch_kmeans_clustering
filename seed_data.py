# seed_data.py
import pandas as pd
from db_connection import MySQLDatabase
from config import DATA_FILE_PATH

def seed_customer_data():
    db = MySQLDatabase()

    # Load CSV
    df = pd.read_csv(DATA_FILE_PATH)

    # Select required columns
    df = df[["AccountWeeks", "ContractRenewal", "DataPlan", "DataUsage",
             "CustServCalls", "DayMins", "DayCalls", "MonthlyCharge", "OverageFee", "RoamMins"]]

    # Convert DataFrame to list of tuples for insertion
    data_tuples = [tuple(x) for x in df.to_numpy()]

    # Insert into database
    db.insert_customer_data(data_tuples)

if __name__ == "__main__":
    seed_customer_data()