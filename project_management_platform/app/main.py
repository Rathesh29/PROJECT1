import asyncio
import json
import redis.asyncio as aioredis
from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
from . import crud, models, schemas, auth, database
import requests
from typing import List

# 1. DATABASE TABLES CREATE
models.Base.metadata.create_all(bind=database.engine)

app = FastAPI(title="Project Management Platform API")

# Redis Client Setup (Decode responses true panna thaan message read panna easy-ah irukkum)
redis_client = aioredis.from_url("redis://localhost", decode_responses=True)

# 2. MIDDLEWARE
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- HELPERS ---

def send_telegram_msg(message: str):
    token = "8702178619:AAE3wO-swCPHWrFYI1FuOJ5cidjESwzA2Jc"
    chat_id = "1214307350"
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": chat_id, "text": message, "parse_mode": "Markdown"}
    try:
        requests.post(url, json=payload, timeout=5)
    except Exception as e:
        print(f"Telegram Error: {e}")

def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- WEBSOCKET & REDIS LOGIC ---

async def redis_listener(websocket: WebSocket):
    pubsub = redis_client.pubsub()
    await pubsub.subscribe("projects_channel")
    try:
        while True:
            # ignore_subscribe_init illama simple-ah get_message kudunga
            message = await pubsub.get_message() 
            if message and message['type'] == 'message': # Message type check pannuvom
                print(f"Redis Broadcast: {message['data']}")
                await websocket.send_text(message['data'])
            await asyncio.sleep(0.1) 
    except Exception as e:
        print(f"WebSocket Logic Error: {e}")
    finally:
        await pubsub.unsubscribe("projects_channel")

@app.websocket("/ws/projects")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("New WebSocket client connected")
    try:
        await redis_listener(websocket)
    except WebSocketDisconnect:
        print("Client disconnected from WebSocket")

# --- ROUTES ---

@app.get("/")
def read_root():
    return {"message": "System is Online with Redis!"}

@app.post("/signup")
def register_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = crud.get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    return crud.create_user(db=db, user=user)

@app.post("/login")
def login(user_credentials: schemas.UserLogin, db: Session = Depends(get_db)):
    user = crud.get_user_by_email(db, email=user_credentials.email)
    if not user or not auth.verify_password(user_credentials.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Invalid Credentials")
    
    access_token = auth.create_access_token(data={"sub": user.email})
    return {"user_id": user.id, "username": user.username, "access_token": access_token, "token_type": "bearer"}

# --- PROJECTS WITH REAL-TIME UPDATE ---

# --- PROJECTS WITH REAL-TIME UPDATE & TELEGRAM ---

# --- PROJECTS SECTION (GET and POST rendu separate-ah irukkanum) ---

# 1. Dashboard data-va load panna GET method
@app.get("/projects", response_model=List[schemas.Project])
def get_all_projects(db: Session = Depends(get_db)):
    return db.query(models.Project).all()

# 2. Puthu project create panna POST method (Telegram & WebSocket trigger-oda)
@app.post("/projects", response_model=schemas.Project)
async def create_project(
    project: schemas.ProjectCreate, 
    db: Session = Depends(get_db),
    background_tasks: BackgroundTasks = None  # <--- Indha error-ah fix pannittaen
):
    # Save to Database
    new_project = models.Project(**project.dict())
    db.add(new_project)
    db.commit()
    db.refresh(new_project)
    
    # WebSocket Real-time update signal
    payload = {"id": new_project.id, "title": new_project.title, "type": "NEW_PROJECT"}
    await redis_client.publish("projects_channel", json.dumps(payload))
    
    # Telegram Notification (Background-la pogum)
    if background_tasks:
        msg = f"🚀 *New Project Created!*\n📌 *Title:* {new_project.title}\n📝 *Desc:* {new_project.description}"
        background_tasks.add_task(send_telegram_msg, msg)
        
    return new_project

# --- TASK CREATE ---
@app.post("/tasks", response_model=schemas.Task)
async def create_task(task: schemas.TaskCreate, db: Session = Depends(get_db), background_tasks: BackgroundTasks = None):
    new_task = models.Task(**task.dict())
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    
    # WebSocket Signal: Ella tab-kum "TASK_UPDATED" message pogum
    await redis_client.publish("projects_channel", json.dumps({"type": "TASK_UPDATED"}))
    
    # Telegram Notification (Optional)
    if background_tasks:
        msg = f"📝 *New Task Assigned!*\n✅ *Task:* {new_task.title}"
        background_tasks.add_task(send_telegram_msg, msg)
        
    return new_task

# --- TASK STATUS UPDATE (DONE kudukkumpothu) ---
@app.put("/tasks/{task_id}/status")
async def update_task_status(task_id: int, status: str, db: Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task: raise HTTPException(status_code=404)
    
    task.status = status
    db.commit()
    
    # IMPORTANT: "Done" click pannathum adutha tab-ku signal anuppuvom
    await redis_client.publish("projects_channel", json.dumps({"type": "TASK_UPDATED"}))
    
    return task

# Dashboard-la task list kaatturathuku indha route mukkiyam
@app.get("/tasks", response_model=List[schemas.Task])
def get_all_tasks(db: Session = Depends(get_db)):
    tasks = db.query(models.Task).all()
    print(f"Total Tasks in DB: {len(tasks)}") # Terminal-la check panna
    return tasks




# --- TASK DELETE ---
@app.delete("/tasks/{task_id}")
async def delete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if task:
        db.delete(task)
        db.commit()
        # Delete aanathum signal anupuroam
        await redis_client.publish("projects_channel", json.dumps({"type": "TASK_UPDATED"}))
    return {"message": "Deleted"}