import csv
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="Древний мир 163")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


DATA_CSV = BASE_DIR / "data.csv"


DEFAULT_CONTENT = [
    {
        "title": "Первое слово — о карте",
        "text": "Пять эпох, от Кира до Августа: кликни по державе — откроется "
                "карточка, а известный ей мир подсветится золотом. Кликни ещё "
                "раз — и снова вся карта твоя.",
    },
    {
        "title": "Второе слово — о законе",
        "text": "Три роли правят этим миром: аноним не может ничего, читатель "
                "смотрит и молчит, админ переписывает летопись, как продюсер "
                "треклист.",
    },
    {
        "title": "Третье слово — о звуке",
        "text": "Летопись ведётся так, как 163ONMYMIND ведёт флоу, а GONEFLUDD — "
                "громкость: без лишних слов, только смысл и бас.",
    },
]


def read_content() -> list[dict]:
    """Читает блоки летописи из data.csv.
    Если файла ещё нет — создаёт его со стартовым содержимым."""

    
    if not DATA_CSV.exists():
        with open(DATA_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["title", "text"])
            writer.writeheader()          
            writer.writerows(DEFAULT_CONTENT)  


    with open(DATA_CSV, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)        
        return list(reader)               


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