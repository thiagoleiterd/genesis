#!/usr/bin/env python3
"""Feedback (postToolUse): após editar um doc, devolve ao agente os erros do `make lint` daquele doc."""

from __future__ import annotations

import re
import shutil
import subprocess

from _hook_io import ROOT, emit, find_paths, read_payload, relative

WRITE_TOOL = re.compile(r'write|edit|replace|patch', re.IGNORECASE)
DOC_FILE = re.compile(r'^docs/[^/]+/[^/]+/(README\.md|sources\.yaml|diagram\.spec\.yaml)$')
ROADMAP = 'scripts/data/roadmap.yaml'
MAX_LINES = 15


def main() -> None:
    payload = read_payload()
    tool = str(payload.get('tool_name') or payload.get('toolName') or '')
    uv = shutil.which('uv')
    if not uv or not WRITE_TOOL.search(tool):
        emit({})
        return
    scopes: set[str] = set()
    for raw in find_paths(payload.get('tool_input') or payload.get('toolInput') or {}):
        path = relative(raw)
        if DOC_FILE.match(path):
            scopes.add(path.rsplit('/', 1)[0])
        elif path == ROADMAP:
            scopes.add('roadmap')
    if not scopes:
        emit({})
        return
    result = subprocess.run(
        [uv, 'run', 'python', 'scripts/lint.py'], cwd=ROOT, capture_output=True, text=True, timeout=25, check=False
    )
    lines = [line for line in result.stderr.splitlines() if line.startswith('erro:')]
    relevant = [line for line in lines if any(scope in line for scope in scopes)]
    if not relevant:
        emit({})
        return
    shown = '\n'.join(f'- {line}' for line in relevant[:MAX_LINES])
    extra = len(relevant) - MAX_LINES
    suffix = f'\n(+{extra} erros)' if extra > 0 else ''
    emit(
        {
            'additional_context': (
                f'make lint encontrou {len(relevant)} erro(s) em {", ".join(sorted(scopes))}:\n{shown}{suffix}\n'
                'Erros de seções e fontes são esperados com o doc em rascunho; corrija antes de avançar o status.'
            )
        }
    )


if __name__ == '__main__':
    main()
