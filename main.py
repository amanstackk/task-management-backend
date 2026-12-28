from fastapi import FastAPI
from routers import auth, tasks
from exceptions import register_exception_handlers


app = FastAPI(
    title="Task Management API",
    description=(
        "A multi-user REST API with JWT authentication, "
        "PostgreSQL persistence, pagination, filtering, "
        "searching and sorting."
    ),
    version="1.0.0"
)

register_exception_handlers(app)

app.include_router(auth.router)
app.include_router(tasks.router)


@app.get(
    "/",
    tags=["System"],
    summary="API welcome",
    description="Return a welcome message for the Task Management API."
)
def home():
    return {"message": "Task Management Backend"}


@app.get(
    "/health",
    tags=["System"],
    summary="Health check",
    description="Check whether the API is running and responsive."
)
def status():
    return {"status": "healthy"}
