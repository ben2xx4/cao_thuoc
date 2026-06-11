from __future__ import annotations

from contextlib import contextmanager
import logging
import os
import re
import signal
import threading
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


class HardTimeoutError(TimeoutError):
    pass


def slugify_vietnamese(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value)
    without_accents = "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")
    without_accents = without_accents.replace("đ", "d").replace("Đ", "D")
    collapsed = re.sub(r"[^A-Za-z0-9]+", "_", without_accents).strip("_")
    return collapsed or "unknown"


def build_folder_name(class_id: str, ten_viet: str) -> str:
    return f"{class_id}_{slugify_vietnamese(ten_viet)}"


def normalize_text(value: str | None) -> str:
    if value is None:
        return ""
    text = value.replace("\xa0", " ").replace("\u200b", " ")
    return re.sub(r"\s+", " ", text).strip()


def split_aliases(value: str | None) -> list[str]:
    text = normalize_text(value)
    if not text:
        return []
    parts = re.split(r"\s*;\s*|\s*,\s*", text)
    cleaned: list[str] = []
    for part in parts:
        if not part:
            continue
        stripped = re.sub(r"\s*\([^)]*\)", "", part).strip()
        if stripped and stripped not in cleaned:
            cleaned.append(stripped)
    return cleaned


def scientific_binomial(scientific_name: str | None) -> str:
    text = normalize_text(scientific_name)
    if not text:
        return ""
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s*\(([^)]*)\)\s*", " ", text)
    tokens = text.split()
    if len(tokens) < 2:
        return text
    if tokens[0][0].isupper() and tokens[1].islower():
        return f"{tokens[0]} {tokens[1]}"
    return " ".join(tokens[:2])


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def configure_logging(log_dir: Path, name: str, level: int = logging.INFO) -> logging.Logger:
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.propagate = False
    if logger.handlers:
        return logger

    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    file_handler = logging.FileHandler(log_dir / f"{name}.log", encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    return logger


@contextmanager
def hard_timeout(seconds: float, message: str = "operation timed out"):
    if seconds <= 0 or os.name == "nt" or threading.current_thread() is not threading.main_thread():
        yield
        return

    def _handle_timeout(signum, frame):  # type: ignore[unused-argument]
        raise HardTimeoutError(message)

    previous_handler = signal.getsignal(signal.SIGALRM)
    previous_timer = signal.setitimer(signal.ITIMER_REAL, seconds)
    signal.signal(signal.SIGALRM, _handle_timeout)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous_handler)
        if previous_timer != (0.0, 0.0):
            signal.setitimer(signal.ITIMER_REAL, *previous_timer)


def markdown_table(rows: Iterable[dict[str, object]], columns: list[str]) -> str:
    header = "| " + " | ".join(columns) + " |"
    divider = "| " + " | ".join(["---"] * len(columns)) + " |"
    body = []
    for row in rows:
        body.append("| " + " | ".join(str(row.get(col, "")) for col in columns) + " |")
    return "\n".join([header, divider, *body]) if body else "\n".join([header, divider])
