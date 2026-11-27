import csv
import hashlib
import hmac
import secrets

from default_content import DEFAULT_CONTENT
from main import CYP_ROUNDS, DATA_CSV, USER_FIELD, USERS_CSV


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

def add_user(login : str , password : str  , avatar : str = ""):
    with open(USERS_CSV , 'a' , newline='' , encoding='utf-8') as f :
        csv.DictWriter(f , fieldnames=USER_FIELD).writerow({
            "login" : login,
            "password" : password,
            "avatar" : avatar,
        })


def ensure_users_csv() -> None:
    """Создаёт users.csv и админа при первом запуске"""
    if not USERS_CSV.exists():
        with open(USERS_CSV, "w", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=USER_FIELD).writeheader()
        add_user("admin", "admin123")                   # логин admin / пароль admin123
        print("!! Создан users.csv. Админ по умолчанию: admin / admin123")




