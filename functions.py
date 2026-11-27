"""Вся бизнес-логика: логи, данные, пароли, пользователи, сессии, охранники, аватары."""
import csv
import hashlib
import hmac
import secrets
import time
from datetime import datetime
from pathlib import PurePath

from fastapi import Request, Response
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.datastructures import FormData, UploadFile

from cfg import (
    ALLOWED_AVATAR_EXT,
    AVATARS_DIR,
    COOKIE_SECURE,
    CYP_ROUNDS,
    DATA_CSV,
    LOG_FILE,
    MAX_AVATAR_BYTES,
    SESSIONS,
    TIME_TO_LEAVE,
    USER_FIELD,
    USERS_CSV,
)
from default_content import DEFAULT_CONTENT

# ============================================================
# ФОРМЫ: безопасное извлечение полей
# ============================================================

def form_value(form: FormData, key: str) -> str:
    """Достаёт ТЕКСТОВОЕ поле формы. FormData может содержать и файлы
    (UploadFile) — их считаем пустотой, чтобы тайп-чекер и рантайм были спокойны."""
    value = form.get(key)
    return value if isinstance(value, str) else ""


def form_lines(form: FormData, key: str) -> list[str]:
    """Все текстовые значения повторяющегося поля (для редактора).
    Всё, что не str (теоретические файлы), отбрасываем."""
    return [v for v in form.getlist(key) if isinstance(v, str)]


# ============================================================
# ЛОГИРОВАНИЕ
# ============================================================

def write_log(login: str, action: str) -> None:
    """Единственная точка записи в файл logs."""
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as f:   # "a" = дописать в конец
        f.write(f"{stamp} | {login} | {action}\n")


def log_action(request: Request, action: str) -> None:
    """Запись действия от имени текущего пользователя (или anon)."""
    user = current_user(request)
    write_log(user["login"] if user else "anon", action)


def read_logs(login: str | None = None, limit: int = 50) -> list[str]:
    """Строки лога (свежие сверху). login=None — все, иначе — только его."""
    if not LOG_FILE.exists():
        return []
    picked = []
    for line in reversed(LOG_FILE.read_text(encoding="utf-8").splitlines()):
        parts = line.split(" | ", 2)          # действие может содержать " | "
        if len(parts) != 3:
            continue
        stamp, who, action = parts
        if login is not None and who != login:
            continue
        picked.append(f"{stamp} · {action}")
        if len(picked) >= limit:
            break
    return picked


# ============================================================
# ДАННЫЕ ГЛАВНОЙ (data.csv)
# ============================================================

def read_content() -> list[dict]:
    """Блоки летописи; создаёт data.csv при первом обращении."""
    if not DATA_CSV.exists():
        with open(DATA_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["title", "text"])
            writer.writeheader()
            writer.writerows(DEFAULT_CONTENT)
    with open(DATA_CSV, "r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_content(blocks: list[dict]) -> None:
    """Полностью перезаписывает data.csv новым списком блоков."""
    with open(DATA_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["title", "text"])
        writer.writeheader()
        writer.writerows(blocks)


# ============================================================
# ПАРОЛИ
# ============================================================

def hash_password(password: str) -> str:
    """Выход: 'алгоритм$итерации$соль$хеш'."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        CYP_ROUNDS,
    )
    return f"pbkdf2_sha256${CYP_ROUNDS}${salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Проверяет введённый пароль против сохранённой строки-хеша."""
    try:
        algo, rounds, salt, hash_hex = stored.split("$")
    except ValueError:
        return False
    digest = hashlib.pbkdf2_hmac(
        algo.removeprefix("pbkdf2_"),
        password.encode("utf-8"),
        bytes.fromhex(salt),
        int(rounds),
    )
    return hmac.compare_digest(digest.hex(), hash_hex)


# ============================================================
# ПОЛЬЗОВАТЕЛИ (users.csv)
# ============================================================

def read_users() -> list[dict]:
    """Все строки users.csv списком словарей."""
    with open(USERS_CSV, "r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def get_user(login: str) -> dict | None:
    """Ищет пользователя по логину. Нет — None."""
    for row in read_users():
        if row["login"] == login:
            return row
    return None


def add_user(login: str, password: str, avatar: str = "", role: str = "reader") -> None:
    """Добавляет пользователя: в файл уходит ТОЛЬКО хеш пароля."""
    with open(USERS_CSV, "a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=USER_FIELD).writerow({
            "login": login,
            "password": hash_password(password),
            "avatar": avatar,
            "role": role,
        })


def ensure_users_csv() -> None:
    """Создаёт users.csv и сеет админа при первом запуске."""
    if not USERS_CSV.exists():
        with open(USERS_CSV, "w", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=USER_FIELD).writeheader()
        add_user("admin", "admin123", role="admin")
        print("!! Создан users.csv. Админ по умолчанию: admin / admin123")


# ============================================================
# СЕССИИ
# ============================================================

def create_session(login: str, role: str, avatar: str = "") -> str:
    """Создаёт сессию и возвращает токен для куки."""
    token = secrets.token_urlsafe(32)
    SESSIONS[token] = {
        "login": login,
        "role": role,
        "avatar": avatar,
        "last_seen": time.time(),
    }
    return token


def get_session(request: Request) -> dict | None:
    """Достаёт сессию из куки. Протухшую — уничтожает. Свежую — продлевает."""
    token = request.cookies.get("session")
    if not token:
        return None
    sess = SESSIONS.get(token)
    if sess is None:
        return None
    if time.time() - sess["last_seen"] > TIME_TO_LEAVE:
        SESSIONS.pop(token, None)
        return None
    sess["last_seen"] = time.time()
    return sess


def destroy_session(request: Request) -> None:
    """Убивает сессию на сервере."""
    token = request.cookies.get("session")
    if token:
        SESSIONS.pop(token, None)


def current_user(request: Request) -> dict | None:
    """То, что ждут шаблоны: {'login','role','avatar'} или None для анонима."""
    sess = get_session(request)
    if sess is None:
        return None
    return {"login": sess["login"], "role": sess["role"], "avatar": sess["avatar"]}


def set_session_cookie(response: Response, token: str) -> None:
    """Кука сессии: не читается JS, не уходит на чужие сайты, только по HTTPS."""
    response.set_cookie(
        "session", token,
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
    )


# ============================================================
# ОХРАННИКИ ДОСТУПА
# ============================================================

def need_user(request: Request) -> tuple[dict[str, str], None] | tuple[None, RedirectResponse]:
    """Только для вошедших: (user, None) либо (None, редирект на логин)."""
    user = current_user(request)
    if user is None:
        return None, RedirectResponse("/login", status_code=303)
    return user, None


def need_admin(request: Request) -> tuple[dict[str, str], None] | tuple[None, Response]:
    """Только для админа: (user, None) либо (None, редирект / 403)."""
    user, err = need_user(request)

    if user is None:
            return (None, RedirectResponse("/login", status_code=303))
    
    if err is not None:
        return None, err
    if user and user["role"] != "admin":
        return None, JSONResponse({"detail": "forbidden"}, status_code=403)
    return user, None


# ============================================================
# АВАТАРЫ
# ============================================================

async def process_avatar(avatar_file: UploadFile | str | None) -> tuple[str, str | None]:
    """Сохраняет загруженную картинку под случайным именем.
    Возвращает (путь для csv, текст ошибки). Нет файла — ("", None)."""
    
    if not isinstance(avatar_file, UploadFile) or not avatar_file.filename:
        return "", None
        
    suffix = PurePath(avatar_file.filename).suffix.lower()
    
    if suffix not in ALLOWED_AVATAR_EXT:
        return "", f"Аватар должен быть картинкой: {', '.join(sorted(ALLOWED_AVATAR_EXT))}"
    data = await avatar_file.read()
    
    if len(data) > MAX_AVATAR_BYTES:
        return "", "Аватар тяжелее 2 МБ — империя не потянет"
    name = f"{secrets.token_hex(8)}{suffix}"
    
    (AVATARS_DIR / name).write_bytes(data)
    return f"/static/avatars/{name}", None