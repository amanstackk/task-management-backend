from pydantic import BaseModel, EmailStr, Field
from datetime import datetime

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
    
    
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    
    
class UserResponse(BaseModel):
    id: int
    email: EmailStr
    created_at: datetime
    
    
class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TasksResponse(BaseModel):
    tasks: list[TaskResponse]
    total: int
    limit: int
    offset: int
    has_more: bool


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
   
   
class ErrorDetail(BaseModel):
    field: str
    message: str
    type: str


class ErrorInfo(BaseModel):
    code: int
    message: str
    details: list[ErrorDetail] | None = None


class ErrorResponse(BaseModel):
    error: ErrorInfo