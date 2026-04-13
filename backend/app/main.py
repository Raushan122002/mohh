from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import engine, Base
from app.routes import auth, admin, drawings, boms, upload, process
import logging
import os

logging.basicConfig(level=logging.INFO)

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(drawings.router)
app.include_router(boms.router)
app.include_router(upload.router)
app.include_router(process.router)


@app.get("/")
def root():
    return {"message": "AI Drawing Validation & BOM System API", "status": "running"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/test")
def test_endpoint():
    return {"message": "Server is working!"}