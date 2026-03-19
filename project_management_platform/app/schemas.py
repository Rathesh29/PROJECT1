from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime

# --- USER SCHEMAS ---
class UserBase(BaseModel):
    username: str
    email: EmailStr

class UserCreate(UserBase):
    password: str

class UserResponse(UserBase):
    id: int
    class Config:
        from_attributes = True

# --- TASK SCHEMAS ---
class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    status: str = "To-Do"

class TaskCreate(TaskBase):
    pass

class TaskResponse(TaskBase):
    id: int
    created_at: datetime
    owner_id: int
    project_id: int
    class Config:
        from_attributes = True

# --- PROJECT SCHEMAS ---
class ProjectBase(BaseModel):
    title: str

class ProjectCreate(ProjectBase):
    pass

class ProjectResponse(ProjectBase):
    id: int
    org_id: int
    tasks: List[TaskResponse] = []
    class Config:
        from_attributes = True


class UserLogin(BaseModel):
    email: EmailStr 
    password: str

class OrganisationBase(BaseModel):
    name: str
    description: Optional[str] = None

class OrganisationCreate(OrganisationBase):
    pass

class OrganisationResponse(OrganisationBase):
    id: int
    class Config:
        from_attributes = True

class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    status: str = "To-Do"

class TaskCreate(TaskBase):
    project_id: int
    owner_id: int  # Yarukku assign panrom-nu ID

class TaskResponse(TaskBase):
    id: int
    project_id: int
    owner_id: int
    created_at: datetime

class Config:
        from_attributes = True

class ProjectBase(BaseModel):
    title: str
    description: Optional[str] = None # IDHA KANDIPPA ADD PANNUNGA

class ProjectCreate(ProjectBase):
    org_id: int  # Project endha organisation-oda serndhadhu-nu sollanum

class ProjectResponse(ProjectBase):
    id: int
    owner_id: int
    org_id: int

class Config:
        from_attributes = True

class ProjectCreate(ProjectBase):
    org_id: int  # Idhu missing-ah nu paarunga
# app/schemas.py
class ProjectResponse(ProjectBase):
    id: int
    owner_id: int
    org_id: Optional[int] = None # Indha 'Optional' sethukonga

    class Config:
        from_attributes = True

class ProjectCreate(BaseModel):
    title: str
    description: str
    owner_id: int  # Idhu 'owner_id'-nu irukka illai 'user_id'-nu irukkannu check pannunga

from pydantic import BaseModel
from typing import List, Optional

# Project Create pannum podhu (Request body)
class ProjectCreate(BaseModel):
    title: str
    description: str
    owner_id: int

# Project-ah return pannum podhu (Response model)
class Project(BaseModel):
    id: int
    title: str
    description: str
    owner_id: int

    class Config:
        from_attributes = True # Idhu SQLAlchemy models-ah Pydantic-ku mathum


from pydantic import BaseModel
from typing import Optional

# ... existing schemas like User, Project ...

# Task creation-ku intha schema venum
class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    status: str = "Pending"
    project_id: int

# Task response-ku intha schema venum
class Task(BaseModel):
    id: int
    title: str
    description: Optional[str]
    status: str
    project_id: int

    class Config:
        from_attributes = True # SQLAlchemy model-ah Pydantic conversion panna idhu mukkiyam