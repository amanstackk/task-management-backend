from fastapi import FastAPI
from pydantic import BaseModel
from fastapi import HTTPException

class TaskCreate(BaseModel):
    title: str
    description: str
    
class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    completed: bool | None = None
    
class TaskResponse(BaseModel):
    id: int
    title: str
    description: str
    completed: bool
    
class TasksResponse(BaseModel):
    tasks: list[TaskResponse]



app = FastAPI()

tasks = []
next_task_id = 1

@app.get("/")
def home():
    return {"message": "Task Management Backend"}

@app.get("/health")
def status():
    return {"status": "healthy"}

@app.get("/tasks", response_model=TasksResponse)
def get_tasks():
    return {"tasks": tasks}

@app.post("/tasks", response_model=TaskResponse, status_code=201)
def post_tasks(data: TaskCreate):
    global next_task_id
    
    d = {
        "id": next_task_id,
        "title": data.title,
        "description": data.description,
        "completed": False
    }
    
    tasks.append(d)
    next_task_id += 1
    
    return d

@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: int):
    for task in tasks:
        if task["id"] == task_id:
            return task
        
    raise HTTPException(
        status_code=404,
        detail="Task not found"
    )

@app.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, data: TaskUpdate):
    changes = data.model_dump(exclude_unset=True)

    if None in changes.values():
        raise HTTPException(422, "Fields cannot be null")

    for task in tasks:
        if task["id"] == task_id:
            task.update(changes)
            return task

    raise HTTPException(
        status_code=404,
        detail="Task not found"
    )
    
@app.delete("/tasks/{task_id}")
def delete_task(task_id: int):
    for i, task in enumerate(tasks):
        if task["id"] == task_id:
            del tasks[i]
            return {"message": "Task deleted successfully"}

    raise HTTPException(
        status_code=404,
        detail="Task not found"
    )
    
