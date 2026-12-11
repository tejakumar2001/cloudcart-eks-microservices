from fastapi import FastAPI
app=FastAPI(title="Products Service", version="1.0.0")
@app.get("/healthz")
def health(): return {"status":"ok","service":"product-service"}
@app.get("/readyz")
def ready(): return {"status":"ready"}
@app.get("/products")
def list_products(): return [{"id": 101, "name": "Mechanical Keyboard", "price": 2499}, {"id": 102, "name": "Wireless Mouse", "price": 999}]
