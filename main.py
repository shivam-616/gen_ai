from fastapi import FastAPI
from .routers import proxy, analytics, limits

app = FastAPI(title="LLM Gateway")

app.include_router(proxy.router, prefix="/proxy", tags=["Proxy"])
app.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
app.include_router(limits.router, prefix="/limits", tags=["Limits"])

@app.get("/")
async def root():
    return {"message": "LLM Gateway is running"}
