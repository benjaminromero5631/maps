import logging
import os
from dotenv import load_dotenv

load_dotenv()


def get_logger(name: str) -> logging.Logger:
    level = os.getenv("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
        level=getattr(logging, level, logging.INFO),
    )
    return logging.getLogger(name)


def get_env(key: str, default: str = "") -> str:
    value = os.getenv(key, default)
    if not value:
        raise ValueError(f"Variable de entorno requerida no encontrada: {key}")
    return value


def get_env_int(key: str, default: int) -> int:
    return int(os.getenv(key, str(default)))


def get_env_float(key: str, default: float) -> float:
    return float(os.getenv(key, str(default)))
