#!/usr/bin/env python3
"""Runner dos exemplos dos docs: executa código de exemplo só em Docker, com limites duros de recursos.

Subcomandos:
  pull   baixa a imagem base pinada (único download de imagem; nunca é feito sozinho);
  prep   instala pacotes da allowlist (só wheels) em .cache/lab/site, a única fase com rede;
  run    executa um script em container efêmero: 256 MB, 1 CPU, 64 PIDs, sem rede, filesystem somente leitura.

Regras completas em .cursor/rules/exemplos-seguros.mdc. Só biblioteca padrão.
"""

from __future__ import annotations

import argparse
import fcntl
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / '.cache' / 'lab'
SITE = LAB / 'site'
DATA = LAB / 'data'
LOCK = LAB / 'lock'

IMAGE = 'python:3.12-slim'
LABEL = 'genesis-example=1'

DEFAULT_MEMORY_MB = 256
MAX_MEMORY_MB = 512
DEFAULT_TIMEOUT_S = 60
MAX_TIMEOUT_S = 120
PREP_TIMEOUT_S = 120
PREP_MEMORY_MB = 512
MAX_SITE_MB = 150
MAX_OUTPUT_LINES = 2000
MAX_OUTPUT_BYTES = 100_000

ALLOWLIST = frozenset(
    {'numpy', 'pyyaml', 'tiktoken', 'pydantic', 'jsonschema', 'httpx', 'rank-bm25', 'openai', 'anthropic'}
)
DENYLIST = frozenset(
    {
        'torch',
        'torchvision',
        'torchaudio',
        'transformers',
        'sentence-transformers',
        'tensorflow',
        'keras',
        'jax',
        'jaxlib',
        'faiss-cpu',
        'faiss-gpu',
        'chromadb',
        'llama-cpp-python',
        'ollama',
        'langchain',
        'llama-index',
        'scikit-learn',
        'scipy',
        'pandas',
        'datasets',
        'onnxruntime',
        'vllm',
    }
)

PACKAGE_RE = re.compile(r'^([A-Za-z0-9][A-Za-z0-9._-]*)(==[A-Za-z0-9.]+)?$')
ENV_NAME_RE = re.compile(r'^[A-Z_][A-Z0-9_]*$')
MEMORY_RE = re.compile(r'^(\d+)m$')


class UsageError(Exception):
    """Pedido fora das regras de exemplos seguros (mensagem pensada para o usuário)."""


def normalize(name: str) -> str:
    return re.sub(r'[-_.]+', '-', name).lower()


def validate_packages(packages: list[str]) -> list[str]:
    """Aceita só pacotes da allowlist (opcionalmente com `==versão`); devolve a lista normalizada para o pip."""
    if not packages:
        raise UsageError('Informe ao menos um pacote em PKGS.')
    result: list[str] = []
    for spec in packages:
        match = PACKAGE_RE.match(spec)
        if not match:
            raise UsageError(f'Pacote inválido: {spec!r}. Use `nome` ou `nome==versão`.')
        name = normalize(match.group(1))
        if name in DENYLIST:
            raise UsageError(f'Pacote proibido (pesado para este laboratório): {name}. Use uma implementação simples.')
        if name not in ALLOWLIST:
            allowed = ', '.join(sorted(ALLOWLIST))
            raise UsageError(f'Pacote fora da allowlist: {name}. Permitidos: {allowed}. Peça autorização ao usuário.')
        result.append(name + (match.group(2) or ''))
    return result


def parse_memory(value: str) -> int:
    match = MEMORY_RE.match(value)
    if not match:
        raise UsageError(f'Memória inválida: {value!r}. Use o formato 256m.')
    megabytes = int(match.group(1))
    if not 32 <= megabytes <= MAX_MEMORY_MB:
        raise UsageError(f'Memória fora do intervalo 32m a {MAX_MEMORY_MB}m: {value}.')
    return megabytes


def resolve_script(path: str) -> Path:
    script = Path(path)
    script = (ROOT / script if not script.is_absolute() else script).resolve()
    if not script.is_relative_to(ROOT):
        raise UsageError(f'O script precisa estar dentro do repositório: {script}')
    if script.suffix != '.py' or not script.is_file():
        raise UsageError(f'Script .py não encontrado: {script}')
    return script


@dataclass(frozen=True)
class RunOptions:
    script: Path
    timeout: int = DEFAULT_TIMEOUT_S
    memory_mb: int = DEFAULT_MEMORY_MB
    network: bool = False
    why: str = ''
    env: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not 1 <= self.timeout <= MAX_TIMEOUT_S:
            raise UsageError(f'Timeout fora do intervalo 1 a {MAX_TIMEOUT_S} s: {self.timeout}.')
        if not 32 <= self.memory_mb <= MAX_MEMORY_MB:
            raise UsageError(f'Memória fora do intervalo 32 a {MAX_MEMORY_MB} MB: {self.memory_mb}.')
        if self.network and not self.why.strip():
            raise UsageError('Rede exige justificativa: passe WHY="motivo".')
        if self.env and not self.network:
            raise UsageError('Variáveis de ambiente (chaves de API) só fazem sentido com NET=1.')
        for name in self.env:
            if not ENV_NAME_RE.match(name):
                raise UsageError(f'Nome de variável inválido: {name!r}.')


def _hardening(name: str, memory_mb: int, uid: int, gid: int) -> list[str]:
    """Flags comuns a todo container do laboratório (limites duros, sem privilégios)."""
    return [
        'docker',
        'run',
        '--name',
        name,
        '--label',
        LABEL,
        f'--memory={memory_mb}m',
        f'--memory-swap={memory_mb}m',
        '--cpus=1',
        '--pids-limit=64',
        '--read-only',
        '--cap-drop=ALL',
        '--security-opt=no-new-privileges',
        f'--user={uid}:{gid}',
    ]


def build_run_command(opts: RunOptions, name: str, uid: int, gid: int) -> list[str]:
    """Comando `docker run` de um exemplo (função pura: sem efeitos, testável sem Docker)."""
    command = _hardening(name, opts.memory_mb, uid, gid)
    command += [f'--network={"bridge" if opts.network else "none"}', '--tmpfs', '/tmp:rw,noexec,nosuid,size=32m']
    command += ['-v', f'{opts.script}:/lab/script.py:ro', '-v', f'{SITE}:/lab/site:ro', '-v', f'{DATA}:/lab/data:ro']
    command += ['-e', 'PYTHONPATH=/lab/site', '-e', 'PYTHONDONTWRITEBYTECODE=1', '-e', 'PYTHONHASHSEED=0']
    command += ['-e', 'TIKTOKEN_CACHE_DIR=/lab/data/tiktoken', '-e', 'HOME=/tmp']
    for var in opts.env:
        command += ['-e', var]
    return [*command, IMAGE, 'python', '/lab/script.py']


def build_prep_command(packages: list[str], name: str, uid: int, gid: int) -> list[str]:
    """Comando `docker run` da instalação: rede ligada, só wheels, destino em .cache/lab/site."""
    command = _hardening(name, PREP_MEMORY_MB, uid, gid)
    command += ['--network=bridge', '--tmpfs', '/tmp:rw,noexec,nosuid,size=256m', '-v', f'{SITE}:/lab/site:rw']
    command += ['-e', 'HOME=/tmp', '-e', 'PIP_NO_CACHE_DIR=1', '-e', 'PIP_DISABLE_PIP_VERSION_CHECK=1']
    return [
        *command,
        IMAGE,
        'pip',
        'install',
        '--only-binary=:all:',
        '--no-input',
        '--upgrade',
        '--target',
        '/lab/site',
        *packages,
    ]


def build_warmup_command(name: str, uid: int, gid: int) -> list[str]:
    """Pré-carrega os vocabulários do tiktoken (que ele baixa em tempo de execução) em .cache/lab/data."""
    command = _hardening(name, PREP_MEMORY_MB, uid, gid)
    command += ['--network=bridge', '--tmpfs', '/tmp:rw,noexec,nosuid,size=32m']
    command += ['-v', f'{SITE}:/lab/site:ro', '-v', f'{DATA}:/lab/data:rw']
    command += ['-e', 'HOME=/tmp', '-e', 'PYTHONPATH=/lab/site', '-e', 'TIKTOKEN_CACHE_DIR=/lab/data/tiktoken']
    code = "import tiktoken; [tiktoken.get_encoding(n) for n in ('cl100k_base', 'o200k_base')]"
    return [*command, IMAGE, 'python', '-c', code]


def _docker(*args: str, check: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(['docker', *args], capture_output=True, text=True, check=check, timeout=30)


def _require_image() -> None:
    if _docker('image', 'inspect', IMAGE).returncode != 0:
        raise UsageError(f'Imagem {IMAGE} ausente. Rode `make example-pull` (download único, ~45 MB).')


def _remove_leftovers() -> list[str]:
    """Remove containers do laboratório que sobraram (o lock garante que nenhum é de outra execução)."""
    ids = _docker('ps', '-aq', '--filter', f'label={LABEL}').stdout.split()
    if ids:
        _docker('rm', '-f', *ids)
    return ids


class Lock:
    """Lock exclusivo e sem espera: só um exemplo (ou instalação) por vez."""

    def __enter__(self) -> Lock:
        LAB.mkdir(parents=True, exist_ok=True)
        self._file = LOCK.open('w')
        try:
            fcntl.flock(self._file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            self._file.close()
            raise UsageError(
                'Já existe um exemplo em execução. Aguarde; execuções simultâneas não são permitidas.'
            ) from None
        return self

    def __exit__(self, *_: object) -> None:
        self._file.close()


def _stream(command: list[str], name: str, timeout: int) -> tuple[int, str]:
    """Executa o container com timeout duro e teto de saída; devolve (código, motivo da interrupção)."""
    reason = ''

    def kill(why: str) -> None:
        nonlocal reason
        if not reason:
            reason = why
            _docker('kill', name)

    proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    timer = threading.Timer(timeout, kill, args=(f'timeout de {timeout} s',))
    timer.start()
    lines = size = 0
    try:
        assert proc.stdout is not None
        for line in proc.stdout:
            lines += 1
            size += len(line)
            if lines <= MAX_OUTPUT_LINES and size <= MAX_OUTPUT_BYTES:
                sys.stdout.write(line)
            elif not reason:
                kill('saída acima do limite (2000 linhas ou 100 KB)')
        proc.wait()
    finally:
        timer.cancel()
        if proc.poll() is None:
            proc.kill()
    return proc.returncode, reason


def _inspect_oom(name: str) -> bool:
    result = _docker('inspect', '-f', '{{.State.OOMKilled}}', name)
    return result.stdout.strip() == 'true'


def _container_name(prefix: str) -> str:
    return f'genesis-{prefix}-{int(time.time())}-{os.getpid()}'


def cmd_pull() -> int:
    print(f'Baixando {IMAGE} (uma vez).')
    return subprocess.run(['docker', 'pull', IMAGE], check=False).returncode


def cmd_prep(packages: list[str]) -> int:
    specs = validate_packages(packages)
    _require_image()
    uid, gid = os.getuid(), os.getgid()
    with Lock():
        SITE.mkdir(parents=True, exist_ok=True)
        DATA.mkdir(parents=True, exist_ok=True)
        print(f'Instalando (rede ligada só nesta fase): {" ".join(specs)}')
        name = _container_name('prep')
        try:
            code, reason = _stream(build_prep_command(specs, name, uid, gid), name, PREP_TIMEOUT_S)
        finally:
            _docker('rm', '-f', name)
        if code != 0:
            print(f'Falha na instalação (código {code}{", " + reason if reason else ""}).', file=sys.stderr)
            return code or 1
        error = audit_site()
        if error:
            shutil.rmtree(SITE, ignore_errors=True)
            print(f'{error} A pasta {SITE.relative_to(ROOT)} foi apagada.', file=sys.stderr)
            return 1
        if any(spec.split('==')[0] == 'tiktoken' for spec in specs):
            warm = _container_name('warm')
            try:
                code, _ = _stream(build_warmup_command(warm, uid, gid), warm, PREP_TIMEOUT_S)
            finally:
                _docker('rm', '-f', warm)
            if code != 0:
                print('Falha ao pré-carregar os vocabulários do tiktoken.', file=sys.stderr)
                return code or 1
        left = _remove_leftovers()
        print(
            f'Pronto. Tamanho de {SITE.relative_to(ROOT)}: {_size_mb(SITE):.1f} MB. Containers restantes: {len(left)}.'
        )
    return 0


def _size_mb(path: Path) -> float:
    total = sum(item.stat().st_size for item in path.rglob('*') if item.is_file())
    return total / 1_000_000


def audit_site() -> str:
    """Confere o resultado da instalação: tamanho e ausência de pacotes proibidos (vindos por dependência)."""
    for entry in SITE.iterdir():
        stem = normalize(entry.name.split('-')[0] if entry.name.endswith('.dist-info') else entry.name)
        if stem in DENYLIST:
            return f'Pacote proibido instalado por dependência: {stem}.'
    size = _size_mb(SITE)
    if size > MAX_SITE_MB:
        return f'As dependências somam {size:.0f} MB (limite {MAX_SITE_MB} MB).'
    return ''


def cmd_run(opts: RunOptions) -> int:
    _require_image()
    for var in opts.env:
        if var not in os.environ:
            raise UsageError(f'A variável {var} não está definida no ambiente do host.')
    uid, gid = os.getuid(), os.getgid()
    with Lock():
        SITE.mkdir(parents=True, exist_ok=True)
        DATA.mkdir(parents=True, exist_ok=True)
        name = _container_name('ex')
        net = f'rede LIGADA ({opts.why})' if opts.network else 'sem rede'
        print(
            f'[exemplo] {opts.script.relative_to(ROOT)} | {opts.memory_mb} MB, 1 CPU, 64 PIDs, '
            f'timeout {opts.timeout} s, {net}'
        )
        started = time.monotonic()
        try:
            code, reason = _stream(build_run_command(opts, name, uid, gid), name, opts.timeout)
            oom = _inspect_oom(name)
        finally:
            _docker('rm', '-f', name)
        elapsed = time.monotonic() - started
        left = _remove_leftovers()
        status = f'código {code}, {elapsed:.1f} s, OOM: {"sim" if oom else "não"}'
        if reason:
            status += f', interrompido: {reason}'
        print(f'[exemplo] fim: {status}; containers restantes: {len(left)}')
        if oom:
            print('O exemplo estourou a memória. Reduza o exemplo; não aumente o limite sem decisão do usuário.')
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('pull')
    prep = sub.add_parser('prep')
    prep.add_argument('packages', nargs='*')
    run = sub.add_parser('run')
    run.add_argument('script')
    run.add_argument('--timeout', type=int, default=DEFAULT_TIMEOUT_S)
    run.add_argument('--memory', default=f'{DEFAULT_MEMORY_MB}m')
    run.add_argument('--net', action='store_true')
    run.add_argument('--why', default='')
    run.add_argument('--env', action='append', default=[])
    args = parser.parse_args(argv)
    try:
        if args.command == 'pull':
            return cmd_pull()
        if args.command == 'prep':
            return cmd_prep(args.packages)
        opts = RunOptions(
            script=resolve_script(args.script),
            timeout=args.timeout,
            memory_mb=parse_memory(args.memory),
            network=args.net,
            why=args.why,
            env=tuple(args.env),
        )
        return cmd_run(opts)
    except UsageError as error:
        print(f'Bloqueado: {error}', file=sys.stderr)
        return 2
    except subprocess.TimeoutExpired:
        print('O Docker não respondeu em 30 s. Verifique o daemon.', file=sys.stderr)
        return 3


if __name__ == '__main__':
    sys.exit(main())
