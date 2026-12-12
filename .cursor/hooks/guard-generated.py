#!/usr/bin/env python3
"""Gate (preToolUse): impede que o agente edite à mão arquivos gerados por `make build`."""

from __future__ import annotations

import re

from _hook_io import emit, find_paths, read_payload, relative

WRITE_TOOL = re.compile(r'write|edit|replace|delete|patch|notebook', re.IGNORECASE)
GENERATED = [
    re.compile(r'^GLOSSARY\.md$'),
    re.compile(r'^docs/[^/]+/diagram\.(spec\.yaml|excalidraw|svg)$'),
    re.compile(r'^docs/[^/]+/[^/]+/diagram\.(excalidraw|svg)$'),
]


def main() -> None:
    payload = read_payload()
    tool = str(payload.get('tool_name') or payload.get('toolName') or '')
    if not WRITE_TOOL.search(tool):
        emit({'permission': 'allow'})
        return
    for raw in find_paths(payload.get('tool_input') or payload.get('toolInput') or {}):
        path = relative(raw)
        if any(pattern.search(path) for pattern in GENERATED):
            emit(
                {
                    'permission': 'deny',
                    'user_message': f'Bloqueado: {path} é gerado por `make build`.',
                    'agent_message': (
                        f'{path} é um arquivo gerado e não pode ser editado à mão. '
                        'Edite a fonte (README, sources.yaml, diagram.spec.yaml ou roadmap.yaml) e rode `make build`.'
                    ),
                }
            )
            return
    emit({'permission': 'allow'})


if __name__ == '__main__':
    main()
