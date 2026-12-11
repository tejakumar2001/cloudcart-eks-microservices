from fastapi import FastAPI
app=FastAPI(title="Users Service", version="1.0.0")
@app.get("/healthz")
def health(): return {"status":"ok","service":"user-service"}
@app.get("/readyz")
def ready(): return {"status":"ready"}
@app.get("/users")
def list_users(): return [{"id": 1, "name": "Asha", "email": "asha@example.com"}]

@app.get("/users/{user_id}")
def get_user(user_id: int): return {"id": user_id, "name": "Demo User", "email": "demo@example.com"}
