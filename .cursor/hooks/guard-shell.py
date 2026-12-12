#!/usr/bin/env python3
"""Gate (beforeShellExecution): histórico do git e remoções perigosas exigem decisão explícita do usuário."""

from __future__ import annotations

import re

from _hook_io import emit, read_payload

ASK_GIT = re.compile(
    r'\bgit\s+(commit|push|tag|merge|rebase|cherry-pick|am|revert)\b'
    r'|\bgit\s+reset\s+--hard\b'
    r'|\bgit\s+clean\b[^|;&]*\s-[a-z]*f'
    r'|\bgit\s+branch\s+-D\b',
)
DENY_RM = re.compile(r'\brm\s+-[a-z]*r[a-z]*f?[a-z]*\s+(/|~|\.\.|\$HOME|\.git)(\s|$|/)')
GENERATED_WRITE = re.compile(
    r'(>>?\s*|\btee\s+(-a\s+)?|\bsed\s+-i[^|;&]*\s)\S*(GLOSSARY\.md|docs/[^\s]*diagram\.(excalidraw|svg|spec\.yaml))'
)


def main() -> None:
    command = str(read_payload().get('command') or '')
    if DENY_RM.search(command):
        emit(
            {
                'permission': 'deny',
                'user_message': f'Bloqueado: remoção recursiva perigosa ({command[:80]}).',
                'agent_message': 'Remoção recursiva fora de .cache/ ou de pastas temporárias não é permitida aqui.',
            }
        )
    elif GENERATED_WRITE.search(command):
        emit(
            {
                'permission': 'deny',
                'user_message': 'Bloqueado: escrita direta em arquivo gerado.',
                'agent_message': 'GLOSSARY.md e diagram.* são gerados. Edite a fonte e rode `make build`.',
            }
        )
    elif ASK_GIT.search(command):
        emit(
            {
                'permission': 'ask',
                'user_message': f'O agente quer alterar o histórico do git: {command[:100]}',
                'agent_message': 'Commits, pushes e operações de histórico só com aprovação explícita do usuário.',
            }
        )
    else:
        emit({'permission': 'allow'})


if __name__ == '__main__':
    main()
