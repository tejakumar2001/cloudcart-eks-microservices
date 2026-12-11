from fastapi import FastAPI
app=FastAPI(title="Notifications Service", version="1.0.0")
@app.get("/healthz")
def health(): return {"status":"ok","service":"notification-service"}
@app.get("/readyz")
def ready(): return {"status":"ready"}
@app.get("/notifications")
def list_notifications(): return [{"id": 7001, "channel": "email", "status": "SIMULATED_SENT"}]
