"""Repositório mínimo em pasta temporária para testar o lint e o build."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
import yaml

import build as build_module

ROADMAP = {
    'modulos': [
        {
            'dir': '01-teste',
            'titulo': 'Teste',
            'escopo': 'Módulo de teste.',
            'cards': [
                {'slug': 'alfa', 'titulo': 'Alfa', 'release': 'R1', 'prerequisitos': [], 'fonte_neutra_extra': False},
                {
                    'slug': 'beta',
                    'titulo': 'Beta',
                    'release': 'R1',
                    'prerequisitos': ['alfa'],
                    'fonte_neutra_extra': False,
                },
            ],
        }
    ],
    'projetos_futuros': [],
}

DOC = """---
status: fontes_ok
etapas_criticas: [texto, contagem]
resumo_modulo: "Resumo curto."
revisar_em: 2999-01-01
---
# Alfa

## Definição

Um **Token** é um pedaço de texto que o modelo lê.

## Exemplo Real

A conta de 1000 chamadas estourou o limite. [[1]](https://example.com/a)

## Como Funciona na Prática

O texto vira um Token e a API conta cada um. [[2]](https://example.com/b)

## Diagrama

_Diagrama pendente._

## Trade-offs e Armadilhas Comuns

Contar errado custa caro.

## Termos Novos

- **Token** — pedaço de texto que o modelo lê.

## Quiz

_Quiz pendente._

## Referências

1. Fonte A. https://example.com/a
2. Fonte B. https://example.com/b
"""

QUIZ_PENDENTE = '_Quiz pendente._'
QUIZ_PRONTO = '\n\n'.join(
    f'{n}. *Pergunta {n}:* Quanto custa o Token?\n\n   *Resposta:* Depende da conta de 1000 chamadas.'
    for n in (1, 2, 3)
)
DIAGRAMA_PENDENTE = '_Diagrama pendente._'
DIAGRAMA_PRONTO = '![Diagrama](diagram.svg)\n\n[Abrir no Excalidraw](diagram.excalidraw)'

SOURCES = {
    'fontes': [
        {
            'id': 'a',
            'titulo': 'Doc A',
            'url': 'https://example.com/a',
            'nivel': 1,
            'acessado_em': '2026-12-12',
            'sustenta': 'limites',
        },
        {
            'id': 'b',
            'titulo': 'Doc B',
            'url': 'https://example.com/b',
            'nivel': 2,
            'acessado_em': '2026-12-12',
            'sustenta': 'contagem',
        },
    ],
    'afirmacoes': [
        {
            'id': 1,
            'fonte': 'a',
            'localizador': 'seção 1',
            'tipo': 'parafrase',
            'trecho': 'limite por chamada',
            'verificado_em': '2026-12-12',
        },
        {
            'id': 2,
            'fonte': 'b',
            'localizador': 'seção 2',
            'tipo': 'citacao',
            'trecho': 'conta cada token',
            'verificado_em': '2026-12-12',
        },
    ],
}

SPEC = {
    'titulo': 'Alfa',
    'nos': [
        {'id': 'texto', 'rotulo': 'Texto', 'tipo': 'entrada'},
        {'id': 'contagem', 'rotulo': 'Contagem', 'tipo': 'processamento'},
    ],
    'arestas': [{'de': 'texto', 'para': 'contagem'}],
    'modulo': {'alimenta': ['beta']},
}

ROADMAP_MD = """# Roadmap

<!-- auto:estado:start -->
<!-- auto:estado:end -->
"""


class Repo:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.doc_dir = root / 'docs/01-teste/alfa'

    def write_doc(self, text: str = DOC) -> None:
        self.doc_dir.mkdir(parents=True, exist_ok=True)
        (self.doc_dir / 'README.md').write_text(text, encoding='utf-8')

    def write_sources(self, data: dict = SOURCES) -> None:
        (self.doc_dir / 'sources.yaml').write_text(yaml.safe_dump(data, allow_unicode=True), encoding='utf-8')

    def write_spec(self, data: dict = SPEC) -> None:
        (self.doc_dir / 'diagram.spec.yaml').write_text(yaml.safe_dump(data, allow_unicode=True), encoding='utf-8')

    def write_roadmap(self, data: dict) -> None:
        (self.root / 'scripts/data/roadmap.yaml').write_text(yaml.safe_dump(data, allow_unicode=True), encoding='utf-8')

    def build(self) -> None:
        build_module.build(self.root, check=False, svg=False)

    def stamp_svg(self, scene: Path) -> None:
        stamp = hashlib.sha256(scene.read_text(encoding='utf-8').encode()).hexdigest()
        scene.with_suffix('.svg').write_text(f'<svg/>\n<!-- genesis:src-sha256={stamp} -->\n', encoding='utf-8')


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    (tmp_path / 'scripts/data').mkdir(parents=True)
    (tmp_path / 'ROADMAP.md').write_text(ROADMAP_MD, encoding='utf-8')
    instance = Repo(tmp_path)
    instance.write_roadmap(ROADMAP)
    instance.write_doc()
    instance.write_sources()
    instance.write_spec()
    return instance
