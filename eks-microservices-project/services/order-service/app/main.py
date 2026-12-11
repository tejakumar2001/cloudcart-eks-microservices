from fastapi import FastAPI
app=FastAPI(title="Orders Service", version="1.0.0")
@app.get("/healthz")
def health(): return {"status":"ok","service":"order-service"}
@app.get("/readyz")
def ready(): return {"status":"ready"}
@app.get("/orders")
def list_orders(): return [{"id": 5001, "user_id": 1, "product_id": 101, "status": "CREATED"}]
