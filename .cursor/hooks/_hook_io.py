"""Entrada e saída JSON compartilhadas pelos hooks do Cursor (apenas biblioteca padrão)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PATH_KEYS = ('path', 'file', 'target')


def read_payload() -> dict[str, Any]:
    try:
        data = json.loads(sys.stdin.read() or '{}')
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def emit(data: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(data, ensure_ascii=False))


def find_paths(value: Any) -> list[str]:
    """Coleta strings de chaves cujo nome sugere caminho de arquivo (path, file_path, target_file...)."""
    found: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            if isinstance(item, str) and any(token in str(key).lower() for token in PATH_KEYS):
                found.append(item)
            else:
                found.extend(find_paths(item))
    elif isinstance(value, list):
        for item in value:
            found.extend(find_paths(item))
    return found


def relative(path: str) -> str:
    """Caminho relativo à raiz do repositório (ou o original, se estiver fora dela)."""
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except (ValueError, OSError):
        return path.replace('\\', '/')
