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
