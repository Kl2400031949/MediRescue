from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from engines.stockout import get_stockout_risks
from engines.expiry import get_expiry_risks
from engines.redistribution import get_redistribution_recommendations
from engines.procurement import get_procurement_recommendations

app = FastAPI(
    title="MediRescue AI",
    description="Predictive Medicine Supply Intelligence",
    version="1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {
        "message": "MediRescue AI API is running!",
        "status": "success",
        "engines": 4
    }

@app.get("/api/stockout-risks")
def stockout_risks():
    return get_stockout_risks()

@app.get("/api/expiry-risks")
def expiry_risks():
    return get_expiry_risks()

@app.get("/api/redistribution")
def redistribution():
    return get_redistribution_recommendations()

@app.get("/api/procurement")
def procurement():
    return get_procurement_recommendations()


from auth import router as auth_router
app.include_router(auth_router)

from operations import router as operations_router
app.include_router(operations_router)

