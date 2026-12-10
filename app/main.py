from fastapi import FastAPI, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.middleware import log_requests

from app.database import get_db
from app.routers import auth, leaves, wfh, manager, reports


# Create FastAPI application
app = FastAPI(
    title="LeaveDesk API",
    description="Employee Leave and Work From Home Management System",
    version="1.0.0"
)


# Register application routes
app.middleware("http")(log_requests)
app.include_router(auth.router)
app.include_router(leaves.router)
app.include_router(wfh.router)
app.include_router(manager.router)
app.include_router(reports.router)


# Health check endpoint
@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))

    return {
        "status": "ok"
    }