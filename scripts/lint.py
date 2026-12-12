#!/usr/bin/env python3
"""Valida o roadmap, os docs de conceito, as fontes e os diagramas do Genesis.

Uso: lint.py [--online]
  --online  também confere se as URLs respondem e se o trecho citado aparece na página
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import date, datetime
from html import unescape
from pathlib import Path
from typing import Any

import yaml

from build import svg_is_current
from common import ROOT, STATUS_ORDER, ConceptDoc, Roadmap, fold, load_concepts, load_roadmap, parse_terms

SECTIONS = [
    'Definição',
    'Exemplo Real',
    'Como Funciona na Prática',
    'Diagrama',
    'Trade-offs e Armadilhas Comuns',
    'Termos Novos',
    'Quiz',
    'Referências',
]
REQUIRED_META = ['status', 'etapas_criticas', 'resumo_modulo', 'revisar_em']
QUIZ_SIZE = 3
QUIZ_QUESTION = re.compile(r'^\d+\. \*Pergunta', re.M)
QUIZ_ANSWER = re.compile(r'^[ \t]+\*Resposta:\*', re.M)
MAX_QUOTE_WORDS = 30
CITATION = re.compile(r'\[\[(\d+)\]\]\((https?://[^)\s]+)\)')
FOOTNOTE = re.compile(r'\[\^[^\]\s]+\]')
LINK = re.compile(r'!?\[[^\]\n]*\]\(([^)\s]+)\)')
REFERENCE_ITEM = re.compile(r'^(\d+)\. (.+)$')
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, where: str, message: str) -> None:
        self.errors.append(f'{where}: {message}')

    def warn(self, where: str, message: str) -> None:
        self.warnings.append(f'{where}: {message}')


def rank(status: object) -> int:
    return STATUS_ORDER.index(status) if isinstance(status, str) and status in STATUS_ORDER else -1


def as_date(value: Any) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- roadmap


def lint_roadmap(roadmap: Roadmap, report: Report) -> None:
    cards = roadmap.cards
    release_rank = {'R1': 1, 'R2': 2, 'R3': 3}
    for card in cards.values():
        for pre in card.prerequisitos:
            if pre not in cards:
                report.error('roadmap', f'{card.slug}: pré-requisito inexistente "{pre}"')
            elif release_rank[cards[pre].release] > release_rank[card.release]:
                report.error('roadmap', f'{card.slug} ({card.release}) depende de {pre} ({cards[pre].release})')
    state: dict[str, int] = {}

    def visit(slug: str, trail: list[str]) -> None:
        if state.get(slug) == 2:
            return
        if state.get(slug) == 1:
            report.error('roadmap', 'ciclo de pré-requisitos: ' + ' -> '.join([*trail, slug]))
            return
        state[slug] = 1
        for pre in cards[slug].prerequisitos:
            if pre in cards:
                visit(pre, [*trail, slug])
        state[slug] = 2

    for slug in cards:
        visit(slug, [])


def lint_stray_dirs(root: Path, roadmap: Roadmap, report: Report) -> None:
    for modulo in roadmap.modulos:
        folder = root / 'docs' / modulo.dir
        if not folder.exists():
            continue
        known = {card.slug for card in modulo.cards}
        for child in folder.iterdir():
            if child.is_dir() and child.name not in known:
                report.error(str(child.relative_to(root)), 'pasta que não corresponde a nenhum card do roadmap')


# ---------------------------------------------------------------- markdown


def split_sections(body: str) -> tuple[list[str], dict[str, str]]:
    names: list[str] = []
    sections: dict[str, list[str]] = {}
    current = None
    in_fence = False
    for line in body.splitlines():
        if line.lstrip().startswith('```'):
            in_fence = not in_fence
        match = None if in_fence else re.match(r'^## (.+?)\s*$', line)
        if match:
            current = match.group(1).strip()
            names.append(current)
            sections[current] = []
        elif current is not None:
            sections[current].append(line)
    return names, {name: '\n'.join(lines) for name, lines in sections.items()}


def strip_code(text: str) -> str:
    text = re.sub(r'```.*?```', '', text, flags=re.S)
    return re.sub(r'`[^`\n]*`', '', text)


# ---------------------------------------------------------------- excalidraw


def excalidraw_labels(path: Path, report: Report, where: str) -> list[str] | None:
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError) as error:
        report.error(where, f'.excalidraw inválido: {error}')
        return None
    if data.get('type') != 'excalidraw' or not isinstance(data.get('elements'), list):
        report.error(where, 'JSON não é uma cena excalidraw (type/elements)')
        return None
    elements = data['elements']
    ids = [element.get('id') for element in elements]
    if len(set(ids)) != len(ids):
        report.error(where, 'ids de elementos repetidos')
    known = set(ids)
    for element in elements:
        for key in ('startBinding', 'endBinding'):
            binding = element.get(key)
            if binding and binding.get('elementId') not in known:
                report.error(where, f'{element.get("id")}: {key} aponta para elemento inexistente')
        container = element.get('containerId')
        if container and container not in known:
            report.error(where, f'{element.get("id")}: containerId inexistente')
        for bound in element.get('boundElements') or []:
            if bound.get('id') not in known:
                report.error(where, f'{element.get("id")}: boundElements aponta para elemento inexistente')
        if element.get('type') == 'arrow' and element.get('startBinding') is None and element.get('endBinding') is None:
            report.error(where, f'{element.get("id")}: seta sem binding nas duas pontas')
    return [fold(element.get('text', '')) for element in elements if element.get('type') == 'text']


# ---------------------------------------------------------------- online


def fetch_text(url: str) -> tuple[int | None, str]:
    request = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'text/html,*/*'})
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            raw = response.read(3_000_000).decode('utf-8', errors='ignore')
            return response.status, raw
    except urllib.error.HTTPError as error:
        return error.code, ''
    except (urllib.error.URLError, TimeoutError, OSError):
        return None, ''


def page_text(raw: str) -> str:
    raw = re.sub(r'<(script|style).*?</\1>', ' ', raw, flags=re.S | re.I)
    return fold(unescape(re.sub(r'<[^>]+>', ' ', raw)))


def quote_in_page(quote: str, text: str) -> bool:
    """Confere o trecho ignorando espaços: ao remover tags HTML sobram espaços antes de pontuação."""
    squash = lambda value: re.sub(r'\s+', '', fold(value))  # noqa: E731
    return squash(quote) in squash(text)


def lint_online(doc: ConceptDoc, sources: dict, report: Report, where: str) -> None:
    pages: dict[str, tuple[int | None, str]] = {}
    for source in sources.get('fontes') or []:
        url = source.get('url', '')
        status, raw = fetch_text(url)
        pages[source['id']] = (status, page_text(raw))
        if status is None:
            report.error(where, f'fonte {source["id"]}: sem resposta ({url})')
        elif status in (401, 403, 429):
            report.warn(where, f'fonte {source["id"]}: acesso bloqueado ({status}); confira manualmente')
        elif status != 200:
            report.error(where, f'fonte {source["id"]}: HTTP {status} ({url})')
    for claim in sources.get('afirmacoes') or []:
        status, text = pages.get(claim.get('fonte'), (None, ''))
        quote = claim.get('trecho')
        if not quote or status != 200:
            continue
        if not quote_in_page(str(quote), text):
            report.warn(
                where, f'afirmação {claim.get("id")}: trecho não encontrado na página (pode ser conteúdo dinâmico)'
            )


# ---------------------------------------------------------------- doc de conceito


def lint_references(
    body: str, claims: dict[str, dict], fontes: dict[str, dict], used: set[str], report: Report, where: str
) -> None:
    """Referências é uma lista numerada (1., 2., ...), um item por linha, igual aos marcadores usados no texto."""
    _, sections = split_sections(body)
    text = next((sections[name] for name in sections if fold(name) == fold('Referências')), '')
    items: dict[str, str] = {}
    for line in (raw.strip() for raw in text.splitlines()):
        if not line:
            continue
        match = REFERENCE_ITEM.match(line)
        if match is None:
            report.error(where, f'Referências deve ser lista numerada ("1. ..."), um item por linha: "{line[:50]}"')
        else:
            items[match.group(1)] = match.group(2)
    expected = [str(n) for n in range(1, len(used) + 1)]
    if sorted(used, key=int) != expected:
        report.error(where, 'ids das afirmações citadas devem ser inteiros consecutivos a partir de 1')
    for key in sorted(used - set(items), key=int):
        report.error(where, f'[[{key}]] sem item numerado na seção Referências')
    for key in sorted(set(items) - used, key=int):
        report.error(where, f'Referências tem o item {key}, mas o texto não cita [[{key}]]')
    if list(items) != sorted(items, key=int):
        report.error(where, 'itens de Referências fora de ordem')
    for key, item in items.items():
        claim = claims.get(key)
        source_url = str(fontes.get(str(claim.get('fonte')), {}).get('url', '')) if claim else ''
        if source_url and source_url.rstrip('/') not in item:
            report.error(where, f'item {key} de Referências não traz a URL da fonte ({source_url})')


def lint_quiz(body: str, report: Report, where: str) -> None:
    """Card verificado traz o Quiz respondido: 3 itens "N. *Pergunta...*", cada um com "*Resposta:*" indentada."""
    _, sections = split_sections(body)
    text = next((sections[name] for name in sections if fold(name) == fold('Quiz')), '')
    questions, answers = len(QUIZ_QUESTION.findall(text)), len(QUIZ_ANSWER.findall(text))
    if questions != QUIZ_SIZE or answers != QUIZ_SIZE:
        report.error(
            where,
            f'status verificado exige Quiz com {QUIZ_SIZE} perguntas ("1. *Pergunta ...*") e uma "*Resposta:*" '
            f'indentada em cada (encontradas: {questions} perguntas, {answers} respostas)',
        )


def lint_local_links(doc: ConceptDoc, body: str, report: Report, where: str) -> None:
    for target in LINK.findall(strip_code(body)):
        if re.match(r'^([a-z][a-z0-9+.-]*:|#)', target, flags=re.I):
            continue
        if not (doc.dir / target.split('#')[0]).exists():
            report.error(where, f'link ou imagem local inexistente: {target}')


def lint_sources(doc: ConceptDoc, body: str, report: Report, where: str, online: bool) -> None:
    path = doc.dir / 'sources.yaml'
    if not path.exists():
        report.error(where, 'sources.yaml ausente')
        return
    sources = yaml.safe_load(path.read_text(encoding='utf-8')) or {}
    fontes = {str(s.get('id')): s for s in sources.get('fontes') or []}
    claims = {str(c.get('id')): c for c in sources.get('afirmacoes') or []}
    if len(fontes) < 2:
        report.error(where, 'mínimo de 2 fontes por doc')
    if not any(s.get('nivel') == 1 for s in fontes.values()):
        report.error(where, 'ao menos 1 fonte de Nível 1')
    for source in fontes.values():
        for key in ('titulo', 'url', 'nivel', 'acessado_em', 'sustenta'):
            if not source.get(key):
                report.error(where, f'fonte {source.get("id")}: campo "{key}" ausente')
    for key, claim in claims.items():
        if str(claim.get('fonte')) not in fontes:
            report.error(where, f'afirmação {key}: fonte "{claim.get("fonte")}" não existe')
        if not claim.get('localizador'):
            report.error(where, f'afirmação {key}: localizador ausente')
        if claim.get('tipo') not in ('parafrase', 'citacao'):
            report.error(where, f'afirmação {key}: tipo deve ser parafrase ou citacao')
        quote = claim.get('trecho')
        is_video = fontes.get(str(claim.get('fonte')), {}).get('tipo') == 'video'
        if not quote and not is_video:
            report.error(where, f'afirmação {key}: trecho ausente')
        elif quote and len(str(quote).split()) > MAX_QUOTE_WORDS:
            report.error(where, f'afirmação {key}: trecho com mais de {MAX_QUOTE_WORDS} palavras')

    prose = strip_code(body)
    if FOOTNOTE.search(prose):
        report.error(where, 'nota de rodapé [^n] não renderiza em todos os visualizadores; use [[n]](URL da fonte)')
    citations = CITATION.findall(prose)
    used = {key for key, _ in citations}
    for key, url in citations:
        claim = claims.get(key)
        if claim is None:
            report.error(where, f'[[{key}]] sem registro em sources.yaml')
            continue
        source_url = str(fontes.get(str(claim.get('fonte')), {}).get('url', ''))
        if source_url and url.rstrip('/') != source_url.rstrip('/'):
            report.error(where, f'[[{key}]] aponta para {url}, mas a fonte registrada é {source_url}')
    for key in sorted(set(claims) - used):
        report.warn(where, f'afirmação {key} registrada mas não usada no texto')
    if not used:
        report.error(where, 'nenhuma afirmação rastreada ([[n]](URL)) no texto')
    lint_references(body, claims, fontes, used, report, where)
    if online:
        lint_online(doc, sources, report, where)


def lint_concept(
    root: Path, doc: ConceptDoc, roadmap: Roadmap, concepts: dict[str, ConceptDoc], report: Report, online: bool
) -> None:
    where = str((doc.dir / 'README.md').relative_to(root))
    meta, body = doc.meta, doc.body
    status = meta.get('status')
    if rank(status) < 0:
        report.error(where, f'status inválido: {status!r} (use {STATUS_ORDER})')
        return
    if rank(status) == 0:
        return
    for key in REQUIRED_META:
        if key not in meta:
            report.error(where, f'front matter sem "{key}"')
    terms, invalid = parse_terms(body)
    for line in invalid:
        report.error(where, f'item de Termos Novos fora do formato "- **Termo** — definição.": "{line[:50]}"')
    if not isinstance(meta.get('etapas_criticas') or [], list) or not meta.get('etapas_criticas'):
        report.error(where, 'etapas_criticas deve ser uma lista não vazia')
    review = as_date(meta.get('revisar_em'))
    if review is None:
        report.error(where, 'revisar_em deve ser uma data (AAAA-MM-DD)')
    elif review < date.today():
        report.warn(where, f'revisão vencida em {review}')

    names, sections = split_sections(body)
    if [fold(n) for n in names] != [fold(n) for n in SECTIONS]:
        report.error(where, 'seções (##) devem ser, nesta ordem: ' + ' | '.join(SECTIONS))
    else:
        if not re.search(r'\*\*[^*\n]+\*\*', sections[names[0]]):
            report.error(where, 'Definição deve trazer o termo definido em negrito')
        example = CITATION.sub('', sections[names[1]])
        if not (re.search(r'\d', example) or '```' in example):
            report.error(where, 'Exemplo Real precisa de números ou código')
        theory = '\n'.join(sections[n] for n in names[:5])
        bold = {fold(b) for b in re.findall(r'\*\*([^*\n]+)\*\*', strip_code(theory))}
        term_keys = {fold(t) for t in terms}
        for item in sorted(bold - term_keys):
            report.error(
                where, f'"{item}" está em negrito mas não está em Termos Novos (negrito é só para termos novos)'
            )
        for item in sorted(term_keys - bold):
            report.error(where, f'termo "{item}" nunca é introduzido em negrito nas seções 1 a 5')
        if rank(status) >= 3 and (
            '](diagram.svg)' not in sections[names[3]] or 'diagram.excalidraw' not in sections[names[3]]
        ):
            report.error(where, 'seção Diagrama deve exibir diagram.svg e linkar diagram.excalidraw')

    lint_local_links(doc, body, report, where)

    if rank(status) >= 2:
        lint_sources(doc, body, report, where, online)

    if rank(status) >= 3:
        spec, scene = doc.dir / 'diagram.spec.yaml', doc.dir / 'diagram.excalidraw'
        for required in (spec, scene, scene.with_suffix('.svg')):
            if not required.exists():
                report.error(where, f'{required.name} ausente')
        if scene.exists():
            labels = excalidraw_labels(scene, report, where)
            if labels is not None:
                for etapa in meta.get('etapas_criticas') or []:
                    if not any(fold(str(etapa)) in label for label in labels):
                        report.error(where, f'etapa crítica "{etapa}" não aparece no diagrama')
            if scene.with_suffix('.svg').exists() and not svg_is_current(scene):
                report.error(where, 'diagram.svg defasado em relação ao .excalidraw (rode make build)')

    if status == 'verificado':
        lint_quiz(body, report, where)
        card = roadmap.cards[doc.slug]
        for pre in card.prerequisitos:
            other = concepts.get(pre)
            if other is None or other.meta.get('status') != 'verificado':
                report.error(where, f'pré-requisito "{pre}" ainda não está verificado')


def lint(root: Path, online: bool = False) -> Report:
    report = Report()
    roadmap = load_roadmap(root)
    lint_roadmap(roadmap, report)
    lint_stray_dirs(root, roadmap, report)
    concepts = load_concepts(root, roadmap)
    for doc in concepts.values():
        lint_concept(root, doc, roadmap, concepts, report, online)
    for modulo in roadmap.modulos:
        scene = root / 'docs' / modulo.dir / 'diagram.excalidraw'
        if scene.exists():
            excalidraw_labels(scene, report, str(scene.relative_to(root)))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--online', action='store_true')
    args = parser.parse_args()
    report = lint(ROOT, online=args.online)
    for warning in report.warnings:
        print(f'aviso: {warning}')
    for error in report.errors:
        print(f'erro: {error}', file=sys.stderr)
    print(f'{len(report.errors)} erro(s), {len(report.warnings)} aviso(s)')
    return 1 if report.errors else 0


if __name__ == '__main__':
    sys.exit(main())
