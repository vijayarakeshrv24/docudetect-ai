
from fastapi import FastAPI

from app.routes import (
    documents,
    search,
    ask,
    evaluation
)


app = FastAPI(
    title="DocuDetect AI",
    description="AI Technical Documentation Detective",
    version="1.0.0"
)


# Register API routers

app.include_router(documents.router)

app.include_router(search.router)

app.include_router(ask.router)

app.include_router(evaluation.router)


@app.get("/")
def home():

    return {
        "message": "Welcome to DocuDetect AI",
        "status": "running"
    }


@app.get("/health")
def health():

    return {
        "status": "healthy"
    }
