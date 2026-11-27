"""Точка входа: создание приложения и все HTTP-маршруты."""
import time

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException

from cfg import BASE_DIR, TIME_TO_LEAVE
from functions import (
    add_user,
    create_session,
    current_user,
    destroy_session,
    ensure_users_csv,
    form_lines,
    form_value,
    get_session,
    get_user,
    log_action,
    need_admin,
    need_user,
    process_avatar,
    read_content,
    read_logs,
    set_session_cookie,
    verify_password,
    write_content,
    write_log,
)

# ============================================================
# ПРИЛОЖЕНИЕ
# ============================================================

app = FastAPI(title="Древний мир 163")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

ensure_users_csv()


# ============================================================
# ГЛАВНАЯ
# ============================================================

@app.get("/")
async def index(request: Request):
    user = current_user(request)
    # Аноним не получает содержимое: данные не доезжают до его браузера
    content = read_content() if user is not None else []
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"user": user, "content": content},
    )


# ============================================================
# ВХОД / РЕГИСТРАЦИЯ
# ============================================================

@app.get("/login")
async def login_page(request: Request):
    if current_user(request):                       # уже вошёл — нечего тут делать
        return RedirectResponse("/", status_code=303)
    return templates.TemplateResponse(
        request=request, name="login.html",
        context={"user": None, "error": None, "ok": None},
    )


@app.get("/register")
async def register_page(request: Request):
    return RedirectResponse("/login", status_code=303)   # формы на одной странице


@app.post("/login")
async def login_submit(request: Request):
    form = await request.form()
    login = form_value(form, "login").strip()       # гарантированно str
    password = form_value(form, "password")         # гарантированно str

    user = get_user(login)
    if user is None or not verify_password(password, user["password"]):
        write_log("anon", f"auth:login:fail:{login}")
        return templates.TemplateResponse(
            request=request, name="login.html",
            context={"user": None, "error": "Неверный логин или пароль", "ok": None},
        )

    token = create_session(user["login"], user["role"], user.get("avatar", ""))
    write_log(user["login"], "auth:login:ok")
    response = RedirectResponse("/", status_code=303)
    set_session_cookie(response, token)
    return response


@app.post("/register")
async def register_submit(request: Request):
    form = await request.form()
    if not form:
        return
        
    login = form_value(form, "login").strip()
    password = form_value(form, "password")

    if len(login) < 3:
        error = "Логин короче трёх символов — так не пойдёт"
    elif get_user(login) is not None:
        error = f"Логин {login} уже занят другой империей"
    elif len(password) < 4:
        error = "Пароль короче четырёх символов — слишком слабо"
    else:
        error = None

    avatar_path = ""
    if error is None:
        avatar_path, error = await process_avatar(form.get("avatar"))

    if error is not None:
        write_log("anon", f"auth:register:fail:{login}")
        return templates.TemplateResponse(
            request=request, name="login.html",
            context={"user": None, "error": error, "ok": None},
        )

    add_user(login, password, avatar_path, role="reader")
    write_log(login, "auth:register:ok")
    token = create_session(login, "reader", avatar_path)
    response = RedirectResponse("/", status_code=303)
    set_session_cookie(response, token)
    return response


# ============================================================
# РЕДАКТОР (только админ)
# ============================================================

@app.get("/edit")
async def edit_page(request: Request):
    user, err = need_admin(request)
    if err is not None:
        return err
    return templates.TemplateResponse(
        request=request, name="edit.html",
        context={"user": user, "content": read_content()},
    )


@app.post("/edit")
async def edit_submit(request: Request):
    user, err = need_admin(request)
    if not user:
        return
        
    if err is not None:
        return err

    form = await request.form()
    titles = form_lines(form, "title")              # list[str]
    texts = form_lines(form, "text")                # list[str]
    deletes = {int(v) for v in form_lines(form, "delete") if v.strip().isdigit()}

    blocks = []
    for i, (title, text) in enumerate(zip(titles, texts)):
        if i in deletes:
            continue
        title, text = title.strip(), text.strip()
        if title or text:
            blocks.append({"title": title or "(без заголовка)", "text": text})

    write_content(blocks)
    write_log(user["login"], f"edit:save blocks={len(blocks)} deleted={sorted(deletes)}")
    return RedirectResponse("/edit", status_code=303)


# ============================================================
# ПРОФИЛЬ / ВЫХОД
# ============================================================

@app.get("/profile")
async def profile_page(request: Request):
    user, err = need_user(request)
    if not user:
        return
    if err is not None:
        return err
    return templates.TemplateResponse(
        request=request, name="profile.html",
        context={"user": user, "logs": read_logs(user["login"])},
    )


@app.post("/logout")
async def logout(request: Request):
    user = current_user(request)                    # запоминаем КТО выходит…
    if user is not None:
        write_log(user["login"], "auth:logout")     # …пока сессия жива
    destroy_session(request)
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie("session")
    return response


# ============================================================
# СЛУЖЕБНЫЕ API
# ============================================================

@app.post("/api/log")
async def api_log(request: Request, payload: dict):
    """Приём действий от фронтенда: {"action": "map:select:ROM@bc200"}."""
    action = str(payload.get("action", ""))[:200]
    if action:
        log_action(request, "action: " + action)
    return {"ok": True}


@app.get("/api/ping")
async def api_ping(request: Request):
    """Пинг продления сессии: фронтенд зовёт каждые 45 секунд."""
    sess = get_session(request)
    if sess is None:
        return JSONResponse({"detail": "session expired"}, status_code=401)
    left = int(TIME_TO_LEAVE - (time.time() - sess["last_seen"]))
    return {"left": max(left, 0)}


# ============================================================
# ЛОГИРОВАНИЕ ПЕРЕХОДОВ (КПП)
# ============================================================

@app.middleware("http")
async def log_transitions(request: Request, call_next):
    """Логирует каждый переход, кроме технического шума."""
    response = await call_next(request)
    path = request.url.path
    if not path.startswith("/static") and path not in ("/favicon.ico", "/api/ping"):
        user = current_user(request)
        login = user["login"] if user else "anon"
        write_log(login, f"{request.method} {path} -> {response.status_code}")
    return response


# ============================================================
# СТРАНИЦА 404
# ============================================================

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 404:
        return templates.TemplateResponse(
            request=request,
            name="404.html",
            context={"user": current_user(request)},
            status_code=404,                        # честный код ответа
        )
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)