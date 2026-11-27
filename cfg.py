"""Все пути и константы проекта. Живут отдельно, чтобы не было циклических импортов."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# ── файлы-хранилища (требование задания) ──
DATA_CSV = BASE_DIR / "data.csv"
USERS_CSV = BASE_DIR / "users.csv"
LOG_FILE = BASE_DIR / "logs"

# ── аватары отдаёт тот же /static ──
AVATARS_DIR = BASE_DIR / "static" / "avatars"
AVATARS_DIR.mkdir(parents=True, exist_ok=True)

# ── схема users.csv ──
USER_FIELD = ["login", "password", "avatar", "role"]

# ── пароли ──
CYP_ROUNDS = 100_000

# ── сессии ──
TIME_TO_LEAVE = 5 * 60                 # 5 минут тишины — сессия умирает
SESSIONS: dict[str, dict] = {}         # токен → {login, role, avatar, last_seen}
COOKIE_SECURE = True                   # кука только по HTTPS. Запускаешь БЕЗ ssl — поставь False

# ── аватары: белый список и лимит ──
ALLOWED_AVATAR_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
MAX_AVATAR_BYTES = 2_000_000