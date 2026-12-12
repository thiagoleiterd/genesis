#!/usr/bin/env python3
"""Feedback (afterFileEdit): formata e corrige com ruff os arquivos Python editados. Nunca bloqueia a edição."""

from __future__ import annotations

import shutil
import subprocess

from _hook_io import ROOT, emit, find_paths, read_payload, relative


def main() -> None:
    payload = read_payload()
    uv = shutil.which('uv')
    paths = [relative(p) for p in find_paths(payload)]
    targets = [p for p in paths if p.endswith('.py') and (ROOT / p).is_file()]
    if uv and targets:
        for command in (['format', *targets], ['check', '--fix', '--quiet', *targets]):
            subprocess.run([uv, 'run', 'ruff', *command], cwd=ROOT, capture_output=True, timeout=25, check=False)
    emit({})


if __name__ == '__main__':
    main()
