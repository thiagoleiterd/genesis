from __future__ import annotations

import itertools

import pytest

import build as build_module
from conftest import DOC
from excalidraw_gen import SpecError, build_scene


def test_build_gera_saidas_e_check_passa(repo):
    repo.build()
    assert (repo.root / 'GLOSSARY.md').exists()
    assert (repo.root / 'docs/01-teste/README.md').exists()
    assert (repo.doc_dir / 'diagram.excalidraw').exists()
    assert build_module.build(repo.root, check=True, svg=False) == []


def test_check_detecta_glossario_defasado(repo):
    repo.build()
    glossary = repo.root / 'GLOSSARY.md'
    glossary.write_text(glossary.read_text(encoding='utf-8') + 'lixo\n', encoding='utf-8')
    problems = build_module.build(repo.root, check=True, svg=False)
    assert any('GLOSSARY.md' in p for p in problems)


def test_check_detecta_readme_de_modulo_defasado(repo):
    repo.build()
    repo.write_doc(DOC.replace('Resumo curto.', 'Outro resumo.'))
    problems = build_module.build(repo.root, check=True, svg=False)
    assert any('docs/01-teste/README.md' in p for p in problems)


def test_glossario_lista_termo_com_link(repo):
    repo.build()
    text = (repo.root / 'GLOSSARY.md').read_text(encoding='utf-8')
    assert '**Token**' in text and 'docs/01-teste/alfa/README.md' in text


def test_conflito_de_definicao_no_glossario(repo):
    repo.build()
    other = repo.root / 'docs/01-teste/beta'
    other.mkdir()
    (other / 'README.md').write_text(DOC.replace('slug: alfa', 'slug: beta'), encoding='utf-8')
    with pytest.raises(build_module.BuildError, match='definido em'):
        build_module.build(repo.root, check=True, svg=False)


def test_plano_do_modulo_marca_pendentes_e_relacoes(repo):
    repo.build()
    import yaml

    plan = yaml.safe_load((repo.root / 'docs/01-teste/diagram.spec.yaml').read_text(encoding='utf-8'))
    estados = {c['id']: c['estado'] for c in plan['conceitos']}
    assert estados == {'alfa': 'escrito', 'beta': 'pendente'}
    assert plan['arestas'] == [{'de': 'alfa', 'para': 'beta'}]


def test_diagrama_do_modulo_contem_todos_os_nos_do_conceito(repo):
    import json

    repo.build()
    concept = json.loads((repo.doc_dir / 'diagram.excalidraw').read_text(encoding='utf-8'))
    module = json.loads((repo.root / 'docs/01-teste/diagram.excalidraw').read_text(encoding='utf-8'))
    concept_texts = sorted(e['text'] for e in concept['elements'] if e['type'] == 'text' and e['id'] != 'titulo')
    inner_texts = sorted(e['text'] for e in module['elements'] if e['type'] == 'text' and e['id'].startswith('alfa--'))
    assert inner_texts == concept_texts
    ids = [e['id'] for e in module['elements']]
    assert len(ids) == len(set(ids))
    assert any(e['id'] == 'quadro-beta' and e['strokeStyle'] == 'dashed' for e in module['elements'])
    arrows = [e for e in module['elements'] if e['id'].startswith('relacao-')]
    assert len(arrows) == 1


def test_diagrama_do_modulo_nao_deixa_setas_orfas(repo):
    import json

    repo.build()
    module = json.loads((repo.root / 'docs/01-teste/diagram.excalidraw').read_text(encoding='utf-8'))
    known = {e['id'] for e in module['elements']}
    for element in module['elements']:
        for key in ('startBinding', 'endBinding'):
            if element.get(key):
                assert element[key]['elementId'] in known
        if element.get('containerId'):
            assert element['containerId'] in known


def test_roadmap_md_recebe_tabela(repo):
    repo.build()
    text = (repo.root / 'ROADMAP.md').read_text(encoding='utf-8')
    assert 'Progresso: **0/2**' in text and '| 01-teste |' in text


def test_gerador_limita_numero_de_nos():
    spec = {'nos': [{'id': f'n{i}', 'rotulo': f'N{i}'} for i in range(13)]}
    with pytest.raises(SpecError, match='máximo'):
        build_scene(spec)


def test_gerador_rejeita_posicao_ocupada():
    spec = {
        'nos': [
            {'id': 'a', 'rotulo': 'A', 'linha': 0, 'coluna': 0},
            {'id': 'b', 'rotulo': 'B', 'linha': 0, 'coluna': 0},
        ]
    }
    with pytest.raises(SpecError, match='ocupada'):
        build_scene(spec)


def test_gerador_rejeita_tipo_invalido():
    with pytest.raises(SpecError, match='tipo inválido'):
        build_scene({'nos': [{'id': 'a', 'rotulo': 'A', 'tipo': 'roxo'}]})


def test_gerador_e_deterministico():
    spec = {'nos': [{'id': 'a', 'rotulo': 'A'}, {'id': 'b', 'rotulo': 'B'}], 'arestas': [{'de': 'a', 'para': 'b'}]}
    assert build_scene(spec) == build_scene(spec)


def _segment_hits(rect, a, b) -> bool:
    x0, y0, x1, y1 = rect
    lo_x, hi_x = sorted((a[0], b[0]))
    lo_y, hi_y = sorted((a[1], b[1]))
    return lo_x < x1 and hi_x > x0 and lo_y < y1 and hi_y > y0


def test_setas_roteadas_nao_atravessam_nos():
    nodes = [{'id': f'n{i}', 'rotulo': f'No {i}'} for i in range(8)]
    edges = [
        {'de': 'n0', 'para': 'n7'},
        {'de': 'n3', 'para': 'n4'},
        {'de': 'n1', 'para': 'n6'},
        {'de': 'n5', 'para': 'n0'},
    ]
    scene = build_scene({'nos': nodes, 'arestas': edges})
    rects = {
        e['id']: (e['x'], e['y'], e['x'] + e['width'], e['y'] + e['height'])
        for e in scene['elements']
        if e['type'] == 'rectangle'
    }
    for arrow in (e for e in scene['elements'] if e['type'] == 'arrow'):
        ends = {arrow['startBinding']['elementId'], arrow['endBinding']['elementId']}
        points = [(arrow['x'] + px, arrow['y'] + py) for px, py in arrow['points']]
        for rect_id, rect in rects.items():
            if rect_id in ends:
                continue
            for a, b in itertools.pairwise(points):
                assert not _segment_hits(rect, a, b), f'{arrow["id"]} cruza {rect_id}'
