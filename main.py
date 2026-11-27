#==================================================IMPORTS========================
import csv
import hashlib
import hmac
import secrets
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

#===========================================FILE FOR PROJECT IMPORT==========================
from default_content import DEFAULT_CONTENT
from functions import ensure_users_csv, hash_password, read_content, verify_password

#======================================================CREATE APP================
BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="Древний мир 163")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

#=======================================DIRECTIONS==============================
DATA_CSV = BASE_DIR / 'data.csv'
USERS_CSV = BASE_DIR / 'users.csv'
USER_FIELD = ['login' , 'password' , 'avatar']
CYP_ROUNDS = 100_000
      

ensure_users_csv()
#============================================================================
@app.get("/")
async def index(request: Request):
    content = read_content()          
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"user": None, "content": content},
    )

@app.get("/debug/content")
async def debug_content():
    return read_content()