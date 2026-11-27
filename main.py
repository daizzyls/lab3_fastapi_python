#==================================================IMPORTS========================
import csv
import hashlib
import hmac
import secrets
import time
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

#===========================================FILE FOR PROJECT IMPORT==========================
from default_content import DEFAULT_CONTENT
from functions import (
    create_session,
    current_user,
    ensure_users_csv,
    get_session,
    hash_password,
    log_action,
    read_content,
    verify_password,
    write_log,
)

#======================================================CREATE APP================
from cfg import BASE_DIR


app = FastAPI(title="Древний мир 163")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

#=======================================DIRECTIONS==============================
DATA_CSV = BASE_DIR / 'data.csv'
USERS_CSV = BASE_DIR / 'users.csv'
USER_FIELD = ['login' , 'password' , 'avatar' , 'role']
CYP_ROUNDS = 100_000
LOG_FILE = BASE_DIR / "logs"
#=================SETTINGS
TIME_TO_LEAVE = 5 * 60
SESSIONS : dict[str,dict] = {}

ensure_users_csv()
#============================================================================
@app.get("/")
async def index(request: Request):
    user = current_user(request)               
    content = read_content()
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"user": user, "content": content},
    )

@app.post("/api/log")
async def api_log(request: Request, payload: dict):
    """Приём действий от фронтенда: {\"action\": \"map:select:ROM@bc200\"}."""
    
    action = str(payload.get("action", ""))[:200]    
    if action:
        log_action(request, "action: " + action)
    return {"ok": True}

@app.middleware("http")
async def log_transitions(request: Request, call_next):
    """КПП: логирует каждый переход, кроме технического шума."""
    response = await call_next(request)        # сначала маршрут отработает
    path = request.url.path
    if not path.startswith("/static") and path not in ("/favicon.ico", "/api/ping"):
        user = current_user(request)
        login = user["login"] if user else "anon"
        write_log(login, f"{request.method} {path} -> {response.status_code}")
    return response                            # и только потом ответ уйдёт браузеру


@app.get("/api/ping")
async def api_ping(request: Request):
    sess = get_session(request)
    if sess is None:
        return JSONResponse({"detail": "session expired"}, status_code=401)
    left = int(TIME_TO_LEAVE - (time.time() - sess["last_seen"]))
    return {"left": max(left, 0)}

# ────────────────────────────────────────────────────────────────────

@app.get("/debug/content")
async def debug_content():
    return read_content()


@app.get("/debug/mksession")
async def debug_mksession(response: Response):
    """Разовый костыль: сесть в админа ДО готовности /login. """
    
    token = create_session("admin", "admin")
    response.set_cookie("session", token, httponly=True, samesite="lax")
    return {"ok": True}