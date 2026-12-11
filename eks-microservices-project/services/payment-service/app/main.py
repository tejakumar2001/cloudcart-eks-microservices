from fastapi import FastAPI
app=FastAPI(title="Payments Service", version="1.0.0")
@app.get("/healthz")
def health(): return {"status":"ok","service":"payment-service"}
@app.get("/readyz")
def ready(): return {"status":"ready"}
@app.get("/payments")
def list_payments(): return [{"id": 9001, "order_id": 5001, "status": "SIMULATED_APPROVED", "amount": 2499}]
