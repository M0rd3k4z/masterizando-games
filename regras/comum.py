"""O que os outros arquivos de regras usam: versão, limites, opções e pequenas conferências."""
import logging
import re
import shutil
import time
from datetime import date
from pathlib import Path

import catalog

log = logging.getLogger("backlog")
VERSION = "7.1"
MAX_COVER_BYTES = 20 * 1024 * 1024
MAX_SHEET_BYTES = 25 * 1024 * 1024
TEXT_LIMITS = {"console": 60, "genre": 60, "subgenre": 60, "completion": 200,
               "drop_reason": 2000, "review": 10000}
DATE_LABELS = {"started_on": "Data de início", "finished_on": "Data de término", "hundred_on": "Data do 100%"}
TOKEN_RE = re.compile(r"^[0-9a-f]{32}$")
QUEUE = catalog.QUEUE_STATUSES

# Personalização: o que cada ajuste aceita (o primeiro valor é o padrão).
UI_OPTIONS = {
    "theme": ("dark", "light", "auto"),
    "accent": ("azul", "turquesa", "verde", "dourado", "laranja", "vermelho", "rosa", "roxo"),
    "fundo": ("noite", "grafite", "preto"),
    "coverSize": ("m", "p", "g"),
    "start": ("home", "library"),
    "scale": ("1", "1.1", "1.25", "1.5"),
    "view": ("grid", "table"),
}
UI_KEYS = {"theme": "theme", "accent": "ui_accent", "fundo": "ui_fundo", "coverSize": "ui_cover_size",
           "start": "ui_start", "scale": "ui_scale", "view": "ui_view", "hidden": "ui_home_hidden"}
# Seções da página Início que a pessoa pode esconder.
HOME_SECTIONS = {
    "playing": "Jogando agora", "queue": "Próximos", "stalled": "Parados", "favorites": "Favoritos",
    "recent": "Últimos zerados", "hundred": "Vitrine do 100%", "reviews": "Últimas opiniões",
    "year": "O ano e a meta", "scores": "Suas notas", "genres": "Gêneros que você mais zera",
    "medals": "Medalhas", "activity": "Atividade",
}
# O Início começa curto; as outras seções se ligam em Ajustes.
HOME_START = ("playing", "queue", "year", "recent")
BANNER_MODES = ("auto", "game", "image", "none")
AUTO_BACKUP_DAYS = 7
AUTO_BACKUP_KEEP = 5
AUTO_BACKUP_PREFIX = "backlog-copia-automatica-"
PART_SUFFIX = ".parte"      # cópia .zip ainda sendo gravada
RENAME_KINDS = {"console": "console", "genre": "gênero", "subgenre": "subgênero"}


def _flag(value) -> int:
    return 1 if str(value).strip().lower() in ("1", "true", "on", "sim", "yes") else 0


def _text(value, limit):
    text = " ".join(str(value or "").split()) if limit <= 200 else str(value or "").strip()
    return text[:limit] or None


def _date_field(value, label="Data"):
    try:
        return catalog.parse_date(value)
    except ValueError:
        raise ValueError(f"{label} inválida. Use dd/mm/aaaa (por exemplo, 07/11/2026).") from None


def _duration_field(value, what="Tempo"):
    try:
        return catalog.parse_duration(value)
    except ValueError:
        raise ValueError(f"{what} inválido. Use horas, minutos e segundos (12:34:56), com minutos e segundos até 59.") from None


def _days_since(iso_day, today=None):
    try:
        return ((today or date.today()) - date.fromisoformat(str(iso_day)[:10])).days
    except ValueError:
        return None


def image_extension(head: bytes):
    if head.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return ".webp"
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    return None


def _clean_old_files(folder, pattern, max_age=86400, folders=False):
    """Apaga arquivos antigos com esse nome (e pastas, quando `folders`). Atalhos nunca são seguidos."""
    limit = time.time() - max_age
    for old in Path(folder).glob(pattern):
        try:
            if old.lstat().st_mtime >= limit:
                continue
            if old.is_symlink() or old.is_file():
                old.unlink()
            elif folders and old.is_dir():
                shutil.rmtree(old, ignore_errors=True)
        except OSError:
            pass
