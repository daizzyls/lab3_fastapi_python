import csv
import hashlib
import hmac
import secrets
import time
from datetime import datetime

from fastapi.requests import Request

from cfg import (
    CYP_ROUNDS,
    DATA_CSV,
    LOG_FILE,
    SESSIONS,
    TIME_TO_LEAVE,
    USER_FIELD,
    USERS_CSV,
)
from default_content import DEFAULT_CONTENT

#=========================LOGING

def write_log(login: str, action: str) -> None:
    """Единственная точка записи в файл logs."""
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as f:   # "a" = дописать в конец
        f.write(f"{stamp} | {login} | {action}\n")


def log_action(request: Request, action: str) -> None:
    """Запись действия от имени текущего пользователя (или anon)."""
    user = current_user(request)
    write_log(user["login"] if user else "anon", action)


def read_content() -> list[dict]:
    if not DATA_CSV.exists():
        with open(DATA_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["title", "text"])
            writer.writeheader()
            writer.writerows(DEFAULT_CONTENT)
    with open(DATA_CSV, "r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))



def hash_password(password: str) -> str:
    """ВЫХОД :'алгоритм$итерации$соль$хеш'."""
    salt = secrets.token_hex(16)                       # 16 случайных байт = 32 hex-символа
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
        algo.removeprefix("pbkdf2_"),                   # 'sha256'
        password.encode("utf-8"),
        bytes.fromhex(salt),
        int(rounds),
    )
    return hmac.compare_digest(digest.hex(), hash_hex)  

def read_users() -> list[dict]:
    """Вернет users.csv списком словарей."""
    with open(USERS_CSV, "r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def get_user(login: str) -> dict | None:
    """Ищет пользователя по логину. Нет = None"""
    for row in read_users():
        if row["login"] == login:
            return row
    return None

def add_user(login : str , password : str  , avatar : str = "" , role : str = "reader"):
    with open(USERS_CSV , 'a' , newline='' , encoding='utf-8') as f :
        csv.DictWriter(f , fieldnames=USER_FIELD).writerow({
            "login" : login,
            "password" : password,
            "avatar" : avatar,
            "role": role,
        })


def ensure_users_csv() -> None:
    """Создаёт users.csv и админа при первом запуске"""
    if not USERS_CSV.exists():
        with open(USERS_CSV, "w", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=USER_FIELD).writeheader()
        add_user("admin", "admin123" , role="admin")                   # логин admin / пароль admin123
        print("!! Создан users.csv. Админ по умолчанию: admin / admin123")


#=======================SESSIONS
def create_session(login: str, role: str, avatar: str = "") -> str:
    """Создаёт сессию и возвращает токен для куки."""
    token = secrets.token_urlsafe(32)          # 256 бит случайности, URL-безопасных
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
    token = request.cookies.get("session")
    if token:
        SESSIONS.pop(token, None)


def current_user(request: Request) -> dict | None:
    """То, что ждут шаблоны: {'login','role','avatar'} или None для анонима."""
    sess = get_session(request)
    if sess is None:
        return None
    return {"login": sess["login"], "role": sess["role"], "avatar": sess["avatar"]}



