from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
from . import crud, models, schemas, auth, database
import requests
from typing import List

# 1. Database tables create panrom
models.Base.metadata.create_all(bind=database.engine)

app = FastAPI(title="Project Management Platform API")

# 2. MIDDLEWARE
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 3. HELPER FUNCTION (With Timeout & Background Logic)
def send_telegram_msg(message: str):
    token = "8702178619:AAE3wO-swCPHWrFYI1FuOJ5cidjESwzA2Jc" # <--- UNGA BOT TOKEN
    chat_id = "1214307350"               # <--- UNGA CHAT ID
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": chat_id, "text": message, "parse_mode": "Markdown"}
    try:
        # timeout=5 kuduthurukkom, so UI hang aagaadhu
        requests.post(url, json=payload, timeout=5)
    except Exception as e:
        print(f"Telegram Error: {e}")

def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- ROUTES ---

@app.get("/")
def read_root():
    return {"message": "System is Online!"}

@app.post("/signup", response_model=schemas.UserResponse)
def register_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = crud.get_user_by_email(db, email=user.email)
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    return crud.create_user(db=db, user=user)

@app.post("/login")
def login(user_credentials: schemas.UserLogin, db: Session = Depends(get_db)):
    user = crud.get_user_by_email(db, email=user_credentials.email)
    if not user or not auth.verify_password(user_credentials.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Invalid Credentials")
    
    access_token = auth.create_access_token(data={"sub": user.email})
    return {
        "user_id": user.id,
        "username": user.username,
        "access_token": access_token,
        "token_type": "bearer"
    }

# --- PROJECTS ---
@app.get("/projects", response_model=List[schemas.Project])
def get_all_projects(db: Session = Depends(get_db)):
    return db.query(models.Project).all()

@app.post("/projects", response_model=schemas.Project)
def create_project(project: schemas.ProjectCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    new_project = models.Project(**project.dict())
    db.add(new_project)
    db.commit()
    db.refresh(new_project)
    
    msg = f"🚀 *New Project Created!*\n📌 *Title:* {new_project.title}"
    background_tasks.add_task(send_telegram_msg, msg)
    return new_project

# --- TASKS ---
@app.get("/projects/{project_id}/tasks", response_model=List[schemas.TaskResponse])
def get_project_tasks(project_id: int, db: Session = Depends(get_db)):
    return db.query(models.Task).filter(models.Task.project_id == project_id).all()

@app.post("/projects/{project_id}/tasks", response_model=schemas.TaskResponse)
def create_new_task(project_id: int, task: schemas.TaskCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    task_data = task.dict()
    task_data["project_id"] = project_id
    new_task = models.Task(**task_data)
    
    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    msg = f"📝 *New Task Assigned!*\n📌 *Task:* {new_task.title}\n📝 *Status:* {new_task.status}"
    background_tasks.add_task(send_telegram_msg, msg)
    return new_task

@app.put("/tasks/{task_id}/status", response_model=schemas.TaskResponse)
def update_task_progress(task_id: int, status: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task.status = status
    db.commit()
    db.refresh(task)
    
    msg = f"🔄 *Task Updated!*\n📌 *Task:* {task.title}\n⚙️ *New Status:* `{status}`"
    background_tasks.add_task(send_telegram_msg, msg)
    
    return task

@app.post("/tasks", response_model=schemas.TaskResponse)
def create_task_with_id(
    task: schemas.TaskCreate, 
    background_tasks: BackgroundTasks, 
    db: Session = Depends(get_db)
):
    # 1. Check if Project exists
    project = db.query(models.Project).filter(models.Project.id == task.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project ID not found")

    # 2. Create Task
    new_task = models.Task(**task.dict())
    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    # 3. Fast Telegram Notification
    msg = f"📝 *New Task Assigned!*\n\n📂 *Project:* {project.title} (ID: {project.id})\n📌 *Task:* {new_task.title}\n📝 *Status:* {new_task.status}"
    background_tasks.add_task(send_telegram_msg, msg)

    return new_task

@app.get("/tasks", response_model=List[schemas.TaskResponse])
def get_all_tasks(db: Session = Depends(get_db)):
    return db.query(models.Task).all()

@app.delete("/tasks/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    db.delete(task)
    db.commit()
    return {"message": "Task deleted successfully"}