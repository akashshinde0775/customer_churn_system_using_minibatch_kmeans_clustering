from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import pymysql
from config import DB_CONFIG, RISK_THRESHOLDS
import joblib  
import os
from datetime import datetime

app = FastAPI(title="Customer Churn API")

# Enable CORS for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class DatabaseConnection:
    def __init__(self):
        self.connection = None
        self.connect()

    def connect(self):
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
            print("✅ Connected to MySQL database")
        except Exception as e:
            print(f"❌ Error connecting to MySQL: {e}")
            raise

    def query(self, sql, params=None):
        try:
            with self.connection.cursor() as cursor:
                if params:
                    cursor.execute(sql, params)
                else:
                    cursor.execute(sql)
                return cursor.fetchall()
        except Exception as e:
            print(f"❌ Error executing query: {e}")
            return []

    def execute(self, sql, params=None):
        try:
            with self.connection.cursor() as cursor:
                if params:
                    cursor.execute(sql, params)
                else:
                    cursor.execute(sql)
            return True
        except Exception as e:
            print(f"❌ Error executing: {e}")
            return False

# Initialize database connection
db = DatabaseConnection()

# ============================================================
# CHURN INSIGHTS ENDPOINTS
# ============================================================

@app.get("/api/model-registry")
def get_model_registry():
    """
    Fetch the latest active model information
    """
    try:
        query = """
        SELECT model_id, model_name, model_version, train_date, is_active 
        FROM model_registry 
        WHERE is_active=1 
        ORDER BY train_date DESC 
        LIMIT 1
        """
        result = db.query(query)
        if result:
            model = result[0]
            return {
                "success": True,
                "model_id": model['model_id'],
                "model_name": model['model_name'],
                "model_version": model['model_version'],
                "train_date": model['train_date'].isoformat() if model['train_date'] else None,
                "is_active": model['is_active']
            }
        return {"success": False, "message": "No active model found"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/evaluation-metrics/{model_id}")
def get_evaluation_metrics(model_id: int):
    """
    Fetch evaluation metrics for a specific model
    """
    try:
        query = """
        SELECT metric_id, model_id, total_customers, stable_customers, 
               at_risk_customers, high_risk_customers, silhouette_score, evaluation_date
        FROM evaluation_metrics 
        WHERE model_id = %s 
        ORDER BY evaluation_date DESC 
        LIMIT 1
        """
        result = db.query(query, (model_id,))
        if result:
            metrics = result[0]
            return {
                "success": True,
                "metric_id": metrics['metric_id'],
                "model_id": metrics['model_id'],
                "total_customers": metrics['total_customers'],
                "stable_customers": metrics['stable_customers'],
                "at_risk_customers": metrics['at_risk_customers'],
                "high_risk_customers": metrics['high_risk_customers'],
                "silhouette_score": float(metrics['silhouette_score']) if metrics['silhouette_score'] else 0,
                "evaluation_date": metrics['evaluation_date'].isoformat() if metrics['evaluation_date'] else None
            }
        return {"success": False, "message": "No metrics found for this model"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/dashboard-summary")
def get_dashboard_summary():
    """
    Fetch combined model registry and evaluation metrics for dashboard
    """
    try:
        # Get latest active model
        model_query = """
        SELECT model_id, model_name, model_version, train_date, is_active 
        FROM model_registry 
        WHERE is_active=1 
        ORDER BY train_date DESC 
        LIMIT 1
        """
        model_result = db.query(model_query)
        
        if not model_result:
            return {"success": False, "message": "No active model found"}
        
        model = model_result[0]
        model_id = model['model_id']
        
        # Get evaluation metrics
        metrics_query = """
        SELECT metric_id, model_id, total_customers, stable_customers, 
               at_risk_customers, high_risk_customers, silhouette_score, evaluation_date
        FROM evaluation_metrics 
        WHERE model_id = %s 
        ORDER BY evaluation_date DESC 
        LIMIT 1
        """
        metrics_result = db.query(metrics_query, (model_id,))
        
        if not metrics_result:
            return {
                "success": True,
                "model": {
                    "model_id": model['model_id'],
                    "model_name": model['model_name'],
                    "model_version": model['model_version'],
                    "train_date": model['train_date'].isoformat() if model['train_date'] else None,
                    "is_active": model['is_active']
                },
                "metrics": None
            }
        
        metrics = metrics_result[0]
        
        return {
            "success": True,
            "model": {
                "model_id": model['model_id'],
                "model_name": model['model_name'],
                "model_version": model['model_version'],
                "train_date": model['train_date'].isoformat() if model['train_date'] else None,
                "is_active": model['is_active']
            },
            "metrics": {
                "metric_id": metrics['metric_id'],
                "total_customers": metrics['total_customers'],
                "stable_customers": metrics['stable_customers'],
                "at_risk_customers": metrics['at_risk_customers'],
                "high_risk_customers": metrics['high_risk_customers'],
                "silhouette_score": float(metrics['silhouette_score']) if metrics['silhouette_score'] else 0,
                "evaluation_date": metrics['evaluation_date'].isoformat() if metrics['evaluation_date'] else None
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================
# INFERENCE ENDPOINTS
# ============================================================

@app.get("/api/available-models")
def get_available_models():
    """
    Fetch all available models from local directory
    """
    try:
        model_dir = "models"
        
        print(f"🔍 Looking for models in: {model_dir}")
        print(f"📁 Directory exists: {os.path.exists(model_dir)}")
        
        if not os.path.exists(model_dir):
            print(f"⚠️ Creating models directory...")
            os.makedirs(model_dir)
            return {"success": True, "models": []}
        
        # List all files in models directory
        all_files = os.listdir(model_dir)
        print(f"📂 All files in models/: {all_files}")
        
        # Filter only .pkl files
        models = [f for f in all_files if f.endswith('.pkl')]
        print(f"✅ Found {len(models)} .pkl files: {models}")
        
        return {"success": True, "models": models}
    except Exception as e:
        print(f"❌ Error in get_available_models: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/predict")
def predict(data: dict):
    """
    Perform inference on customer data
    """
    try:
        print(f"\n📥 Prediction Request Received")
        
        model_name = data.get("model_name")
        features = data.get("features")
        
        print(f"📦 Model Name: {model_name}")
        print(f"📊 Features: {features}")
        
        if not model_name or not features:
            print("❌ Missing model_name or features")
            raise HTTPException(status_code=400, detail="Missing model_name or features")
        
        # Load model from local directory
        model_path = f"models/{model_name}"
        
        print(f"🔍 Looking for model at: {model_path}")
        print(f"📁 Model exists: {os.path.exists(model_path)}")
        
        if not os.path.exists(model_path):
            print(f"❌ Model not found at {model_path}")
            print(f"📂 Files in models/: {os.listdir('models') if os.path.exists('models') else 'Directory does not exist'}")
            raise HTTPException(status_code=404, detail=f"Model {model_name} not found at {model_path}")
        
        print(f"✅ Model file found, loading with joblib...")
        
        try:
            # Use joblib instead of pickle
            model = joblib.load(model_path)
            print(f"✅ Model loaded successfully")
        except Exception as e:
            print(f"❌ Error loading model: {e}")
            raise HTTPException(status_code=400, detail=f"Error loading model: {str(e)}")
        
        # Prepare feature vector in correct order
        feature_names = ['AccountWeeks', 'ContractRenewal', 'DataPlan', 'DataUsage', 
                        'CustServCalls', 'DayMins', 'DayCalls', 'MonthlyCharge', 'OverageFee', 'RoamMins']
        
        feature_vector = [[features.get(name, 0) for name in feature_names]]
        
        print(f"🔮 Feature Vector: {feature_vector}")
        print(f"🤖 Running prediction...")
        
        try:
            # Get prediction (cluster assignment)
            cluster = model.predict(feature_vector)[0]
            print(f"✅ Prediction successful - Cluster: {cluster}")
        except Exception as e:
            print(f"❌ Error during prediction: {e}")
            raise HTTPException(status_code=400, detail=f"Error during prediction: {str(e)}")
        
        # Calculate risk score (0-100)
        # Map clusters to risk scores
        cluster_to_risk = {
            0: 25,   # Stable
            1: 50,   # At-risk
            2: 75,   # High-risk
            3: 90    # Critical
        }
        
        risk_score = cluster_to_risk.get(cluster, 50)
        
        # Determine risk category
        risk_category = "stable"
        if risk_score >= 70:
            risk_category = "high_risk"
        elif risk_score >= 30:
            risk_category = "at_risk"
        
        print(f"📈 Risk Score: {risk_score}, Category: {risk_category}")
        print(f"✅ Prediction complete!\n")
        
        return {
            "success": True,
            "cluster": int(cluster),
            "risk_score": float(risk_score),
            "risk_category": risk_category,
            "features": features
        }
    
    except HTTPException as e:
        print(f"❌ HTTP Exception: {e.detail}")
        raise e
    except Exception as e:
        print(f"❌ Unexpected Error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
def health_check():
    """
    Health check endpoint
    """
    return {"status": "ok", "message": "Server is running"}


# ============================================================
# SERVE STATIC FILES (Frontend)
# ============================================================

from fastapi.staticfiles import StaticFiles

# Mount static files directory
if os.path.exists("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")

# Serve index.html as the root
@app.get("/")
async def read_root():
    try:
        with open("index.html", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="index.html not found")

# Catch-all to serve index.html for client-side routing
@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    if full_path.startswith("api/") or full_path.startswith("health"):
        raise HTTPException(status_code=404, detail="Not found")
    try:
        with open("index.html", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Frontend not found")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)