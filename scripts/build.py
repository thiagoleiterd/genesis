#!/usr/bin/env python3
"""Gera as saídas derivadas do Genesis a partir das fontes de verdade.

Gera: GLOSSARY.md, README e diagrama de cada módulo, diagramas dos conceitos
(.excalidraw e .svg) e a tabela de estado do ROADMAP.md.

Uso: build.py [--check] [--no-svg]
  --check   não escreve nada; falha se alguma saída estiver defasada
  --no-svg  ignora a renderização dos SVGs (sem Chrome)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

from common import (
    ROOT,
    STATUS_LABEL,
    ConceptDoc,
    Modulo,
    Roadmap,
    dump_yaml,
    fold,
    load_concepts,
    load_roadmap,
    replace_block,
)
from excalidraw_gen import SpecError, build_module_scene, build_scene, dumps_scene

SVG_STAMP = re.compile(r'<!-- genesis:src-sha256=([0-9a-f]{64}) -->\s*\Z')


class BuildError(Exception):
    pass


# ---------------------------------------------------------------- glossário


def glossary_entries(root: Path, concepts: dict[str, ConceptDoc]) -> list[tuple[str, str, ConceptDoc]]:
    seen: dict[str, str] = {}
    entries = []
    for slug in sorted(concepts):
        doc = concepts[slug]
        terms = doc.meta.get('termos_novos') or {}
        if not isinstance(terms, dict):
            raise BuildError(f'{slug}: termos_novos deve ser um mapa termo -> definição')
        for term, definition in terms.items():
            key = fold(term)
            if key in seen:
                raise BuildError(f"termo '{term}' definido em '{seen[key]}' e em '{slug}'")
            seen[key] = slug
            entries.append((term, str(definition).strip(), doc))
    return sorted(entries, key=lambda item: fold(item[0]))


def render_glossary(root: Path, concepts: dict[str, ConceptDoc]) -> str:
    entries = glossary_entries(root, concepts)
    lines = [
        '# Glossário',
        '',
        '> Arquivo gerado por `make build` a partir do campo `termos_novos` de cada doc. Não edite à mão.',
        '',
    ]
    if not entries:
        lines.append('_Nenhum termo ainda._')
    letter = None
    for term, definition, doc in entries:
        initial = fold(term)[:1].upper()
        if initial != letter:
            letter = initial
            lines += ['', f'## {letter}', '']
        rel = (doc.dir / 'README.md').relative_to(root).as_posix()
        lines.append(f'- **{term}** — {definition} [{doc.slug}]({rel})')
    return '\n'.join(lines).rstrip() + '\n'


# ---------------------------------------------------------------- módulos


def concept_spec(doc: ConceptDoc) -> dict | None:
    path = doc.dir / 'diagram.spec.yaml'
    if not path.exists():
        return None
    spec: dict | None = yaml.safe_load(path.read_text(encoding='utf-8'))
    return spec


def module_spec(modulo: Modulo, concepts: dict[str, ConceptDoc]) -> dict:
    """Plano do diagrama do módulo: um quadro por card (escrito ou pendente) e as relações `alimenta`."""
    frames, edges = [], []
    slugs = {card.slug for card in modulo.cards}
    for card in modulo.cards:
        doc = concepts.get(card.slug)
        spec = concept_spec(doc) if doc is not None and doc.meta.get('status', 'todo') != 'todo' else None
        if spec is None:
            frames.append({'id': card.slug, 'rotulo': card.titulo, 'estado': 'pendente'})
            continue
        frames.append({'id': card.slug, 'rotulo': card.titulo, 'estado': 'escrito'})
        for target in (spec.get('modulo') or {}).get('alimenta') or []:
            if target in slugs:
                edges.append({'de': card.slug, 'para': target})
    return {'titulo': modulo.titulo, 'colunas': 2, 'conceitos': frames, 'arestas': edges}


def module_scene(plan: dict, concepts: dict[str, ConceptDoc]) -> dict:
    specs = {slug: spec for slug, doc in concepts.items() if (spec := concept_spec(doc)) is not None}
    return build_module_scene(plan, specs)


MODULE_README = """# {numero} · {titulo}

{escopo}

![Mapa do módulo {titulo}](diagram.svg)

## Conceitos

<!-- auto:conceitos:start -->
<!-- auto:conceitos:end -->

## Como os conceitos se conectam

_A preencher quando o módulo tiver ao menos dois conceitos escritos._
"""


def module_table(modulo: Modulo, concepts: dict[str, ConceptDoc]) -> str:
    rows = ['| Conceito | Release | Estado | Resumo |', '| --- | --- | --- | --- |']
    for card in modulo.cards:
        doc = concepts.get(card.slug)
        status = (doc.meta.get('status') if doc else None) or 'todo'
        if doc is None or status == 'todo':
            rows.append(f'| {card.titulo} | {card.release} | {STATUS_LABEL["todo"]} | — |')
        else:
            summary = str(doc.meta.get('resumo_modulo') or '—').strip()
            rows.append(
                f'| [{card.titulo}]({card.slug}/README.md) | {card.release} | {STATUS_LABEL[status]} | {summary} |'
            )
    return '\n'.join(rows)


def module_readme(root: Path, modulo: Modulo, concepts: dict[str, ConceptDoc]) -> str:
    path = root / 'docs' / modulo.dir / 'README.md'
    if path.exists():
        text = path.read_text(encoding='utf-8')
    else:
        text = MODULE_README.format(numero=modulo.dir.split('-')[0], titulo=modulo.titulo, escopo=modulo.escopo)
    return replace_block(text, 'conceitos', module_table(modulo, concepts))


# ---------------------------------------------------------------- roadmap


def seeds_summary(root: Path, slug: str) -> str:
    path = root / 'scripts/data/seeds-health.json'
    if not path.exists():
        return '—'
    card = json.loads(path.read_text(encoding='utf-8'))['cards'].get(slug)
    if not card:
        return '—'
    refs = card['refs']
    ok = sum(1 for r in refs if r['classe'] == 'ok')
    others: dict[str, int] = {}
    for ref in refs:
        if ref['classe'] != 'ok':
            others[ref['classe']] = others.get(ref['classe'], 0) + 1
    extra = ', '.join(f'{count} {name}' for name, count in sorted(others.items()))
    return f'{ok}/{len(refs)} ok' + (f' ({extra})' if extra else '')


def roadmap_table(root: Path, roadmap: Roadmap, concepts: dict[str, ConceptDoc]) -> str:
    total = len(roadmap.cards)
    done = sum(1 for d in concepts.values() if d.meta.get('status') == 'verificado')
    rows = [
        f'Progresso: **{done}/{total}** cards verificados.',
        '',
        '| Módulo | Card | Release | Pré-requisitos | Estado | Fontes-semente | Fonte neutra extra |',
        '| --- | --- | --- | --- | --- | --- | --- |',
    ]
    for modulo in roadmap.modulos:
        for card in modulo.cards:
            doc = concepts.get(card.slug)
            status = (doc.meta.get('status') if doc else None) or 'todo'
            title = card.titulo if doc is None else f'[{card.titulo}](docs/{modulo.dir}/{card.slug}/README.md)'
            pre = ', '.join(card.prerequisitos) or '—'
            neutral = 'sim' if card.fonte_neutra_extra else '—'
            rows.append(
                f'| {modulo.dir} | {title} | {card.release} | {pre} | {STATUS_LABEL[status]} | '
                f'{seeds_summary(root, card.slug)} | {neutral} |'
            )
    return '\n'.join(rows)


# ---------------------------------------------------------------- orquestração


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def plan_outputs(root: Path) -> tuple[dict[Path, str], list[Path]]:
    """Retorna (arquivos de texto esperados, .excalidraw que precisam de SVG)."""
    roadmap = load_roadmap(root)
    concepts = load_concepts(root, roadmap)
    outputs: dict[Path, str] = {}
    diagrams: list[Path] = []

    outputs[root / 'GLOSSARY.md'] = render_glossary(root, concepts)

    for slug, doc in concepts.items():
        spec = concept_spec(doc)
        if spec is None:
            continue
        spec_block = {k: v for k, v in spec.items() if k != 'modulo'}
        try:
            scene = build_scene(spec_block)
        except SpecError as error:
            raise BuildError(f'{slug}: {error}') from error
        target = doc.dir / 'diagram.excalidraw'
        outputs[target] = dumps_scene(scene)
        diagrams.append(target)

    for modulo in roadmap.modulos:
        folder = root / 'docs' / modulo.dir
        spec = module_spec(modulo, concepts)
        outputs[folder / 'diagram.spec.yaml'] = dump_yaml(spec)
        try:
            outputs[folder / 'diagram.excalidraw'] = dumps_scene(module_scene(spec, concepts))
        except SpecError as error:
            raise BuildError(f'módulo {modulo.dir}: {error}') from error
        diagrams.append(folder / 'diagram.excalidraw')
        outputs[folder / 'README.md'] = module_readme(root, modulo, concepts)

    roadmap_path = root / 'ROADMAP.md'
    if not roadmap_path.exists():
        raise BuildError('ROADMAP.md não existe')
    outputs[roadmap_path] = replace_block(
        roadmap_path.read_text(encoding='utf-8'), 'estado', roadmap_table(root, roadmap, concepts)
    )
    return outputs, diagrams


def svg_is_current(excalidraw: Path) -> bool:
    svg = excalidraw.with_suffix('.svg')
    if not svg.exists() or not excalidraw.exists():
        return False
    match = SVG_STAMP.search(svg.read_text(encoding='utf-8'))
    return match is not None and match.group(1) == sha256(excalidraw.read_text(encoding='utf-8'))


def render_svg(root: Path, excalidraw: Path) -> None:
    svg = excalidraw.with_suffix('.svg')
    command = ['node', str(root / 'scripts/render_diagram.mjs'), str(excalidraw), '--svg', str(svg)]
    result = subprocess.run(command, capture_output=True, text=True, cwd=root)
    if result.returncode != 0:
        raise BuildError(f'falha ao renderizar {excalidraw}:\n{result.stderr}')
    stamp = sha256(excalidraw.read_text(encoding='utf-8'))
    svg.write_text(
        svg.read_text(encoding='utf-8').rstrip() + f'\n<!-- genesis:src-sha256={stamp} -->\n', encoding='utf-8'
    )


def build(root: Path, *, check: bool = False, svg: bool = True) -> list[str]:
    """Executa o build; retorna a lista de problemas (vazia quando tudo está em dia)."""
    outputs, diagrams = plan_outputs(root)
    problems: list[str] = []
    for path, content in outputs.items():
        current = path.read_text(encoding='utf-8') if path.exists() else None
        if current == content:
            continue
        rel = path.relative_to(root)
        if check:
            problems.append(f'defasado: {rel} (rode make build)')
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding='utf-8')
            print(f'atualizado: {rel}')
    if svg:
        for excalidraw in diagrams:
            if svg_is_current(excalidraw):
                continue
            rel = excalidraw.with_suffix('.svg').relative_to(root)
            if check:
                problems.append(f'defasado: {rel} (rode make build)')
            else:
                render_svg(root, excalidraw)
                print(f'renderizado: {rel}')
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--no-svg', action='store_true')
    args = parser.parse_args()
    try:
        problems = build(ROOT, check=args.check, svg=not args.no_svg)
    except (BuildError, ValueError) as error:
        print(f'erro: {error}', file=sys.stderr)
        return 1
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        return 1
    print('build ok' if not args.check else 'saídas em dia')
    return 0


if __name__ == '__main__':
    sys.exit(main())
