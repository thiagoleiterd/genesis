#!/usr/bin/env python3
"""Gate (beforeShellExecution): histórico do git, remoções perigosas e execução de exemplos fora do Docker.

Os exemplos dos docs só podem rodar por `make example` (scripts/run_example.py), em container com limites de
recursos. Este hook bloqueia o que contorna isso e pede aprovação do usuário para downloads e rede.
"""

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

# Início de comando: começo da linha ou depois de ; & | ( (com sudo opcional).
CMD = r'(?:^|[;&|(]\s*)(?:sudo\s+)?'
USE_RUNNER = 'Rode exemplos só com `make example F=.cache/examples/<script>.py` (Docker, 256 MB, 1 CPU, sem rede).'

# (padrão, mensagem ao usuário, mensagem ao agente): sempre `deny`.
DENY_EXEC: list[tuple[re.Pattern[str], str, str]] = [
    (
        re.compile(r'\buv\s+run\b[^|;&]*--with\b|\buvx\b'),
        'Bloqueado: instalar e rodar pacote direto no host.',
        f'`uv run --with` e `uvx` rodam sem limite de recursos. {USE_RUNNER} '
        'Dependências: `make example-prep PKGS=...`.',
    ),
    (
        re.compile(
            r'\bpip3?\s+install\b|\buv\s+pip\s+install\b|\bpython3?\s+-m\s+pip\b|\bnpm\s+(i|install)\s+(-g|--global)\b'
        ),
        'Bloqueado: instalação de pacote no host.',
        'Instalações globais ou avulsas não são permitidas. Para exemplos use `make example-prep PKGS=...`; para o '
        'projeto, `make setup`.',
    ),
    (
        re.compile(r'\bpython3?\s[^|;&]*(?:\.cache/examples/|\bdocs/|\bexamples/)\S*\.py\b'),
        'Bloqueado: exemplo executado direto no host.',
        f'Código de exemplo nunca roda no host. {USE_RUNNER}',
    ),
    (
        re.compile(CMD + r'(?:ollama|nohup|setsid|disown)\b|\b(?:huggingface-cli|hf)\s+download\b'),
        'Bloqueado: modelo local ou processo em background.',
        'Não baixe nem rode modelos locais e não crie processos em background. Use dados sintéticos pequenos e, '
        'se preciso, a API do fornecedor (rede com justificativa).',
    ),
    (
        re.compile(
            r'(?<!&)&\s*$|\bdocker\s+(?:container\s+)?run\b[^|;&]*\s(?:-d|--detach)\b|\bdocker[- ]compose\s+up\b'
        ),
        'Bloqueado: processo ou serviço persistente em background.',
        'Exemplos terminam sozinhos e nada fica ativo depois. Sem `&`, `docker run -d` nem `docker compose up`.',
    ),
]

DOCKER_RUN = re.compile(r'\bdocker\s+(?:container\s+)?run\b')
UNSAFE_DOCKER = re.compile(
    r'--privileged\b|docker\.sock|--(?:network|net)[= ]host\b|--(?:pid|ipc|uts)[= ]host\b|--cap-add\b'
)
REQUIRED_LIMITS: list[tuple[str, re.Pattern[str]]] = [
    ('--memory', re.compile(r'--memory[= ]|\s-m[= ]?\d')),
    ('--cpus', re.compile(r'--cpus[= ]')),
    ('--pids-limit', re.compile(r'--pids-limit[= ]')),
    ('--network', re.compile(r'--(?:network|net)[= ]')),
]

# (padrão, mensagem ao usuário, mensagem ao agente): sempre `ask`.
ASK_DOWNLOAD: list[tuple[re.Pattern[str], str, str]] = [
    (
        re.compile(r'\bdocker\s+(?:image\s+)?pull\b|\bmake\s+example-pull\b|\bdocker\s+(?:buildx?|compose\s+build)\b'),
        'O agente quer baixar ou construir uma imagem Docker.',
        'Downloads de imagem só com aprovação explícita do usuário.',
    ),
    (
        re.compile(r'\bmake\s+example-prep\b'),
        'O agente quer instalar dependências de exemplo (rede ligada nesta fase).',
        'A instalação usa rede; confirme com o usuário a lista de pacotes (allowlist, só wheels).',
    ),
    (
        re.compile(r'\bmake\s+example\b[^|;&]*\bNET='),
        'O agente quer rodar um exemplo com a rede LIGADA.',
        'Rede só com justificativa (WHY) aprovada pelo usuário; chaves por nome de variável (ENV), nunca por valor.',
    ),
    (
        re.compile(r'\bdocker\s+(?:system|image|container|volume|builder|network)\s+prune\b|\bdocker\s+volume\s+rm\b'),
        'O agente quer limpar recursos do Docker.',
        '`docker system prune` e similares nunca são automáticos: só com aprovação explícita do usuário.',
    ),
]


def check_docker_run(command: str) -> tuple[str, str] | None:
    """Mensagens (usuário, agente) se o `docker run` for inseguro ou não declarar todos os limites."""
    if not DOCKER_RUN.search(command):
        return None
    if UNSAFE_DOCKER.search(command):
        return (
            'Bloqueado: `docker run` com privilégios ou acesso ao host.',
            f'Sem --privileged, --cap-add, docker.sock nem namespaces do host. {USE_RUNNER}',
        )
    missing = [flag for flag, pattern in REQUIRED_LIMITS if not pattern.search(command)]
    if missing:
        return (
            f'Bloqueado: `docker run` sem limites ({", ".join(missing)}).',
            f'Todo container declara --memory, --cpus, --pids-limit e --network. {USE_RUNNER}',
        )
    return None


def decide(command: str) -> dict[str, str]:
    if DENY_RM.search(command):
        return {
            'permission': 'deny',
            'user_message': f'Bloqueado: remoção recursiva perigosa ({command[:80]}).',
            'agent_message': 'Remoção recursiva fora de .cache/ ou de pastas temporárias não é permitida aqui.',
        }
    if GENERATED_WRITE.search(command):
        return {
            'permission': 'deny',
            'user_message': 'Bloqueado: escrita direta em arquivo gerado.',
            'agent_message': 'GLOSSARY.md e diagram.* são gerados. Edite a fonte e rode `make build`.',
        }
    for pattern, user_message, agent_message in DENY_EXEC:
        if pattern.search(command):
            return {'permission': 'deny', 'user_message': user_message, 'agent_message': agent_message}
    unsafe = check_docker_run(command)
    if unsafe:
        return {'permission': 'deny', 'user_message': unsafe[0], 'agent_message': unsafe[1]}
    for pattern, user_message, agent_message in ASK_DOWNLOAD:
        if pattern.search(command):
            return {'permission': 'ask', 'user_message': user_message, 'agent_message': agent_message}
    if ASK_GIT.search(command):
        return {
            'permission': 'ask',
            'user_message': f'O agente quer alterar o histórico do git: {command[:100]}',
            'agent_message': 'Commits, pushes e operações de histórico só com aprovação explícita do usuário.',
        }
    return {'permission': 'allow'}


def main() -> None:
    emit(decide(str(read_payload().get('command') or '')))


if __name__ == '__main__':
    main()
