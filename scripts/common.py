"""Utilitários compartilhados por build.py, lint.py e excalidraw_gen.py."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent

STATUS_ORDER = ['todo', 'rascunho', 'fontes_ok', 'diagrama_ok', 'verificado']
STATUS_LABEL = {
    'todo': 'a fazer',
    'rascunho': 'rascunho',
    'fontes_ok': 'fontes ok',
    'diagrama_ok': 'diagrama ok',
    'verificado': 'verificado',
}


@dataclass
class Card:
    slug: str
    titulo: str
    modulo: str
    release: str
    prerequisitos: list[str]
    fonte_neutra_extra: bool


@dataclass
class Modulo:
    dir: str
    titulo: str
    escopo: str
    cards: list[Card] = field(default_factory=list)


@dataclass
class Roadmap:
    modulos: list[Modulo]
    projetos_futuros: list[str]

    @property
    def cards(self) -> dict[str, Card]:
        return {card.slug: card for modulo in self.modulos for card in modulo.cards}


def load_roadmap(root: Path = ROOT) -> Roadmap:
    data = yaml.safe_load((root / 'scripts/data/roadmap.yaml').read_text(encoding='utf-8'))
    modulos = []
    for item in data['modulos']:
        modulo = Modulo(item['dir'], item['titulo'], item['escopo'])
        for card in item['cards']:
            modulo.cards.append(
                Card(
                    slug=card['slug'],
                    titulo=card['titulo'],
                    modulo=item['dir'],
                    release=card['release'],
                    prerequisitos=list(card.get('prerequisitos') or []),
                    fonte_neutra_extra=bool(card.get('fonte_neutra_extra')),
                )
            )
        modulos.append(modulo)
    return Roadmap(modulos, list(data.get('projetos_futuros') or []))


FRONT_MATTER = re.compile(r'\A---\n(.*?)\n---\n?(.*)\Z', re.S)


def parse_front_matter(text: str) -> tuple[dict, str]:
    match = FRONT_MATTER.match(text)
    if not match:
        return {}, text
    meta = yaml.safe_load(match.group(1)) or {}
    return meta, match.group(2)


def dump_yaml(data: Any) -> str:
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=100)


def fold(text: str) -> str:
    """Minúsculas, sem acentos e com espaços normalizados (para comparações tolerantes)."""
    decomposed = unicodedata.normalize('NFKD', text)
    stripped = ''.join(ch for ch in decomposed if not unicodedata.combining(ch))
    return re.sub(r'\s+', ' ', stripped).strip().casefold()


@dataclass
class ConceptDoc:
    slug: str
    modulo: str
    dir: Path
    meta: dict
    body: str


def load_concepts(root: Path, roadmap: Roadmap) -> dict[str, ConceptDoc]:
    """Docs de conceito existentes (docs/<modulo>/<slug>/README.md)."""
    found: dict[str, ConceptDoc] = {}
    for modulo in roadmap.modulos:
        for card in modulo.cards:
            folder = root / 'docs' / modulo.dir / card.slug
            readme = folder / 'README.md'
            if readme.exists():
                meta, body = parse_front_matter(readme.read_text(encoding='utf-8'))
                found[card.slug] = ConceptDoc(card.slug, modulo.dir, folder, meta, body)
    return found


TERMS_SECTION = re.compile(r'^## Termos Novos[ \t]*\n(.*?)(?=^## |\Z)', re.S | re.M)
TERM_ITEM = re.compile(r'^- \*\*([^*\n]+)\*\* — (\S.*)$')


def parse_terms(body: str) -> tuple[dict[str, str], list[str]]:
    """Termos definidos na seção "Termos Novos" (`- **Termo** — definição.`) e as linhas fora do formato."""
    match = TERMS_SECTION.search(body)
    terms: dict[str, str] = {}
    invalid: list[str] = []
    if match is None:
        return terms, invalid
    for raw in match.group(1).splitlines():
        line = raw.strip()
        if not line:
            continue
        item = TERM_ITEM.match(line)
        if item is None:
            invalid.append(line)
        else:
            terms[item.group(1).strip()] = item.group(2).strip()
    return terms, invalid


def replace_block(text: str, name: str, content: str) -> str:
    """Substitui o conteúdo entre <!-- auto:NAME:start --> e <!-- auto:NAME:end -->."""
    start, end = f'<!-- auto:{name}:start -->', f'<!-- auto:{name}:end -->'
    pattern = re.compile(re.escape(start) + r'.*?' + re.escape(end), re.S)
    if not pattern.search(text):
        raise ValueError(f'marcadores {start} / {end} não encontrados')
    return pattern.sub(lambda _: f'{start}\n{content.rstrip()}\n{end}', text, count=1)
