#uvicorn main:app --reload
from pathlib import Path

from fastapi import FastAPI
from fastapi.requests import Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="Древний мир")
app.mount("/static" , StaticFiles(directory=BASE_DIR / 'static') ,name="static")
templates = Jinja2Templates(directory=(BASE_DIR / 'templates'))


@app.get("/")
async def index(request : Request):
    content = [
            {
                "title": "Слово первое — о карте",
                "text": "Пять эпох, от Кира до Августа: кликни по державе — "
                        "и карта расскажет, кого она считала своим миром.",
            },
            {
                "title": "Слово второе — о правилах",
                "text": "Аноним не может ничего. Читатель смотрит. Админ правит. "
                        "Таков закон этого древнего мира.",
            },
        ]
    
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "user": None,
            "content": content,
        },
    )