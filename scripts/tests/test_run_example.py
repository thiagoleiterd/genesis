"""Testes do runner de exemplos: montagem dos comandos e validações (sem precisar do Docker)."""

from __future__ import annotations

from pathlib import Path

import pytest

import run_example as rex

SCRIPT = rex.ROOT / '.cache' / 'examples' / 'x.py'


def opts(**kwargs: object) -> rex.RunOptions:
    return rex.RunOptions(script=SCRIPT, **kwargs)  # type: ignore[arg-type]


def test_comando_padrao_tem_todos_os_limites() -> None:
    cmd = rex.build_run_command(opts(), 'genesis-ex-1', 1000, 1000)
    for flag in (
        '--memory=256m',
        '--memory-swap=256m',
        '--cpus=1',
        '--pids-limit=64',
        '--network=none',
        '--read-only',
        '--cap-drop=ALL',
        '--security-opt=no-new-privileges',
        '--user=1000:1000',
        '--label',
    ):
        assert flag in cmd
    assert '/tmp:rw,noexec,nosuid,size=32m' in cmd
    assert cmd[-3:] == [rex.IMAGE, 'python', '/lab/script.py']
    assert '--privileged' not in cmd
    assert not any('docker.sock' in part for part in cmd)


def test_mounts_somente_leitura() -> None:
    cmd = rex.build_run_command(opts(), 'n', 1, 1)
    mounts = [cmd[i + 1] for i, part in enumerate(cmd) if part == '-v']
    assert len(mounts) == 3
    assert all(mount.endswith(':ro') for mount in mounts)


def test_rede_exige_justificativa_e_liga_bridge() -> None:
    with pytest.raises(rex.UsageError, match='justificativa'):
        opts(network=True)
    cmd = rex.build_run_command(opts(network=True, why='API do fornecedor', env=('OPENAI_API_KEY',)), 'n', 1, 1)
    assert '--network=bridge' in cmd
    assert 'OPENAI_API_KEY' in cmd  # só o nome: o valor vem do ambiente do Docker, nunca do comando
    assert not any('=' in cmd[i + 1] and cmd[i + 1].startswith('OPENAI') for i, p in enumerate(cmd) if p == '-e')


def test_env_sem_rede_e_nome_invalido() -> None:
    with pytest.raises(rex.UsageError, match='NET=1'):
        opts(env=('X',))
    with pytest.raises(rex.UsageError, match='inválido'):
        opts(network=True, why='x', env=('a b',))


@pytest.mark.parametrize('timeout', [0, 121, -5])
def test_timeout_fora_do_intervalo(timeout: int) -> None:
    with pytest.raises(rex.UsageError, match='Timeout'):
        opts(timeout=timeout)


@pytest.mark.parametrize(
    ('value', 'ok'), [('256m', True), ('512m', True), ('513m', False), ('1g', False), ('8m', False)]
)
def test_memoria_tem_teto(value: str, ok: bool) -> None:
    if ok:
        assert rex.parse_memory(value) == int(value[:-1])
    else:
        with pytest.raises(rex.UsageError):
            rex.parse_memory(value)


def test_allowlist_e_denylist() -> None:
    assert rex.validate_packages(['numpy', 'PyYAML', 'tiktoken==0.9.0']) == ['numpy', 'pyyaml', 'tiktoken==0.9.0']
    for pkg in ('torch', 'sentence_transformers', 'Transformers==4.0', 'chromadb'):
        with pytest.raises(rex.UsageError, match='proibido'):
            rex.validate_packages([pkg])
    with pytest.raises(rex.UsageError, match='allowlist'):
        rex.validate_packages(['requests'])
    with pytest.raises(rex.UsageError, match='inválido'):
        rex.validate_packages(['numpy; rm -rf /'])
    with pytest.raises(rex.UsageError):
        rex.validate_packages([])


def test_prep_usa_so_wheels_e_limites() -> None:
    cmd = rex.build_prep_command(['numpy'], 'n', 1, 1)
    assert '--only-binary=:all:' in cmd
    assert '--memory=512m' in cmd
    assert '--pids-limit=64' in cmd
    assert '--cap-drop=ALL' in cmd


def test_script_precisa_estar_no_repositorio(tmp_path: Path) -> None:
    outside = tmp_path / 'x.py'
    outside.write_text('print(1)\n')
    with pytest.raises(rex.UsageError, match='dentro do repositório'):
        rex.resolve_script(str(outside))
    with pytest.raises(rex.UsageError, match='não encontrado'):
        rex.resolve_script('scripts/nao_existe.py')
    with pytest.raises(rex.UsageError, match='não encontrado'):
        rex.resolve_script('Makefile')
    assert rex.resolve_script('scripts/run_example.py') == Path(rex.__file__).resolve()
