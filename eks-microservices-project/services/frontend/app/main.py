from fastapi import FastAPI
from fastapi.responses import HTMLResponse
app=FastAPI(title="EKS Shop Frontend")
@app.get("/healthz")
def health(): return {"status":"ok","service":"frontend"}
@app.get("/")
def home():
 return HTMLResponse("""<!doctype html><html><head><title>EKS Shop</title><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{font:16px Arial;margin:40px;background:#f5f7fb;color:#172033}main{max-width:850px;margin:auto;background:white;padding:28px;border-radius:14px}li{padding:8px}code{background:#eef;padding:3px}</style></head><body><main><h1>CloudCart – EKS Microservices Demo</h1><p>FastAPI microservices running on Amazon EKS.</p><h2>Live service checks</h2><ul id='out'>Loading…</ul><script>const paths=['/users/users','/products/products','/orders/orders','/payments/payments','/notifications/notifications']; Promise.all(paths.map(async p=>{try{let r=await fetch(p);return [p,r.ok?await r.json():'HTTP '+r.status]}catch(e){return [p,String(e)]}})).then(rows=>{document.getElementById('out').innerHTML=rows.map(([p,v])=>'<li><b>'+p+'</b>: <code>'+JSON.stringify(v)+'</code></li>').join('')})</script></main></body></html>""")
