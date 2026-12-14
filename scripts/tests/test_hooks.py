"""Testes dos hooks de gate do Cursor (.cursor/hooks), executados como o Cursor os executa: JSON no stdin."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parents[2] / '.cursor' / 'hooks'


def run(script: str, payload: dict | str) -> dict:
    stdin = payload if isinstance(payload, str) else json.dumps(payload)
    result = subprocess.run(
        [sys.executable, str(HOOKS / script)], input=stdin, capture_output=True, text=True, check=True, timeout=20
    )
    return json.loads(result.stdout)


@pytest.mark.parametrize(
    ('command', 'expected'),
    [
        ('git status', 'allow'),
        ('git diff --stat', 'allow'),
        ('make check', 'allow'),
        ('rm -rf .cache', 'allow'),
        ('git add . && git commit -m x', 'ask'),
        ('git push origin master', 'ask'),
        ('git reset --hard HEAD~1', 'ask'),
        ('git tag v1', 'ask'),
        ('rm -rf ~', 'deny'),
        ('rm -rf ../outro', 'deny'),
        ('echo x > GLOSSARY.md', 'deny'),
        ('sed -i s/a/b/ docs/01-fundamentos/diagram.svg', 'deny'),
        # exemplos: só pelo runner
        ('make example F=.cache/examples/tokens.py', 'allow'),
        ('make example F=.cache/examples/x.py TIMEOUT=30 MEMORY=256m', 'allow'),
        ('uv run pytest -q', 'allow'),
        ('uv run python scripts/build.py --check', 'allow'),
        ('uv run ruff check .', 'allow'),
        ('make check && make lint-online', 'allow'),
        ('uv sync', 'allow'),
        ('docker ps -a --filter label=genesis-example', 'allow'),
        ('uv run --no-project --with numpy python x.py', 'deny'),
        ('uvx cowsay', 'deny'),
        ('pip install torch', 'deny'),
        ('uv pip install numpy', 'deny'),
        ('python3 .cache/examples/tokens.py', 'deny'),
        ('uv run python docs/02-rag/chunking/exemplo.py', 'deny'),
        ('ollama run llama3', 'deny'),
        ('cd x && nohup python scripts/build.py', 'deny'),
        ('huggingface-cli download bert-base-uncased', 'deny'),
        ('uv run python scripts/build.py &', 'deny'),
        ('docker compose up', 'deny'),
        ('docker run -d --memory=256m --cpus=1 --pids-limit=64 --network=none img', 'deny'),
        ('docker run --rm python:3.12-slim python x.py', 'deny'),
        ('docker run --rm --memory=256m --cpus=1 --network=none img', 'deny'),
        ('docker run --rm --privileged --memory=256m --cpus=1 --pids-limit=64 --network=none img', 'deny'),
        ('docker run --rm -v /var/run/docker.sock:/s --memory=256m --cpus=1 --pids-limit=64 --network=none i', 'deny'),
        ('docker run --rm --memory=256m --cpus=1 --pids-limit=64 --network=host img', 'deny'),
        ('docker run --rm --memory=256m --cpus=1 --pids-limit=64 --network=none img python x.py', 'allow'),
        ('docker pull python:3.12-slim', 'ask'),
        ('docker build -t x .', 'ask'),
        ('make example-pull', 'ask'),
        ('make example-prep PKGS="numpy"', 'ask'),
        ('make example F=.cache/examples/x.py NET=1 WHY=api', 'ask'),
        ('docker system prune -af', 'ask'),
        ('docker volume rm x', 'ask'),
    ],
)
def test_guard_shell(command: str, expected: str) -> None:
    assert run('guard-shell.py', {'command': command})['permission'] == expected


def test_guard_shell_ignora_payload_invalido() -> None:
    assert run('guard-shell.py', 'lixo')['permission'] == 'allow'


@pytest.mark.parametrize(
    ('tool', 'path', 'expected'),
    [
        ('Write', 'GLOSSARY.md', 'deny'),
        ('StrReplace', 'docs/01-fundamentos/diagram.excalidraw', 'deny'),
        ('Write', 'docs/01-fundamentos/diagram.spec.yaml', 'deny'),
        ('Write', 'docs/01-fundamentos/tokens/diagram.svg', 'deny'),
        ('Delete', 'docs/01-fundamentos/tokens/diagram.excalidraw', 'deny'),
        ('Write', 'docs/01-fundamentos/tokens/diagram.spec.yaml', 'allow'),
        ('Write', 'docs/01-fundamentos/tokens/README.md', 'allow'),
        ('Read', 'GLOSSARY.md', 'allow'),
    ],
)
def test_guard_generated(tool: str, path: str, expected: str) -> None:
    payload = {'tool_name': tool, 'tool_input': {'path': path}}
    assert run('guard-generated.py', payload)['permission'] == expected


def test_guard_generated_resolve_caminho_absoluto() -> None:
    root = HOOKS.parents[1]
    payload = {'tool_name': 'Write', 'tool_input': {'file_path': str(root / 'GLOSSARY.md')}}
    assert run('guard-generated.py', payload)['permission'] == 'deny'
