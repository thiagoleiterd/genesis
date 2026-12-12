#!/usr/bin/env python3
"""Gera um arquivo .excalidraw a partir de uma spec simples (diagram.spec.yaml).

Spec:
    titulo: Tokens                     # opcional
    colunas: 4                         # opcional (padrão 4), usado no layout automático
    nos:
      - {id: texto, rotulo: Texto, tipo: entrada}          # linha/coluna opcionais
    arestas:
      - {de: texto, para: tokenizador, rotulo: opcional}

Tipos de nó: entrada (azul), processamento (verde), decisao (amarelo),
saida (violeta), risco (vermelho), pendente (cinza tracejado).
"""

from __future__ import annotations

import itertools
import json
import sys
import textwrap
import zlib
from pathlib import Path
from typing import Any

import yaml

NODE_STYLES = {
    'entrada': ('#a5d8ff', 'solid'),
    'processamento': ('#b2f2bb', 'solid'),
    'decisao': ('#ffec99', 'solid'),
    'saida': ('#d0bfff', 'solid'),
    'risco': ('#ffc9c9', 'solid'),
    'pendente': ('#e9ecef', 'dashed'),
}
MAX_NODES = 12
CELL_W = 220
GAP_X = 130
GAP_Y = 90
FONT_FAMILY = 5  # Excalifont
FONT_SIZE = 20
LINE_H = FONT_SIZE * 1.25
WRAP_AT = 18
STROKE = '#1e1e1e'


class SpecError(ValueError):
    pass


def _seed(key: str) -> int:
    return zlib.crc32(key.encode()) % (2**31)


def _base(element_id: str, kind: str, **fields: Any) -> dict:
    element = {
        'id': element_id,
        'type': kind,
        'x': 0,
        'y': 0,
        'width': 0,
        'height': 0,
        'angle': 0,
        'strokeColor': STROKE,
        'backgroundColor': 'transparent',
        'fillStyle': 'solid',
        'strokeWidth': 2,
        'strokeStyle': 'solid',
        'roughness': 1,
        'opacity': 100,
        'groupIds': [],
        'frameId': None,
        'roundness': None,
        'seed': _seed(element_id),
        'version': 1,
        'versionNonce': _seed(element_id + ':n'),
        'isDeleted': False,
        'boundElements': None,
        'updated': 1,
        'link': None,
        'locked': False,
    }
    element.update(fields)
    return element


def _text(
    element_id: str,
    text: str,
    x: float,
    y: float,
    width: float,
    *,
    size: int = FONT_SIZE,
    align: str = 'center',
    container: str | None = None,
    color: str = STROKE,
) -> dict:
    lines = text.count('\n') + 1
    height = lines * size * 1.25
    return _base(
        element_id,
        'text',
        x=x,
        y=y,
        width=width,
        height=height,
        strokeWidth=1,
        strokeColor=color,
        text=text,
        originalText=text,
        fontSize=size,
        fontFamily=FONT_FAMILY,
        textAlign=align,
        verticalAlign='middle' if container else 'top',
        containerId=container,
        autoResize=True,
        lineHeight=1.25,
    )


def _wrap(label: str) -> str:
    parts = []
    for line in str(label).split('\n'):
        parts.extend(textwrap.wrap(line, width=WRAP_AT) or [''])
    return '\n'.join(parts)


def _spread(count: int) -> int:
    """0, +1, -1, +2, -2... para separar setas que dividem o mesmo corredor ou lado de nó."""
    sequence = [0, 1, -1, 2, -2, 3, -3]
    return sequence[min(count, len(sequence) - 1)]


def _grid(rows: list[float], cols: list[float], gap_x: float, gap_y: float) -> dict:
    """Geometria da grade: topo/altura de cada linha e esquerda/largura de cada coluna."""
    tops, lefts = [0.0], [0.0]
    for height in rows[:-1]:
        tops.append(tops[-1] + height + gap_y)
    for width in cols[:-1]:
        lefts.append(lefts[-1] + width + gap_x)
    return {'tops': tops, 'heights': rows, 'lefts': lefts, 'widths': cols, 'gap_x': gap_x, 'gap_y': gap_y}


def _overlap_mid(a_start: float, a_end: float, b_start: float, b_end: float, fallback: float) -> float:
    lo, hi = max(a_start, b_start), min(a_end, b_end)
    return (lo + hi) / 2 if hi > lo else fallback


def _route(src: dict, dst: dict, usage: dict, grid: dict) -> list[tuple[float, float]]:
    """Caminho entre dois nós: reta se adjacentes na mesma linha/coluna, senão pelos corredores livres.

    Cada nó tem x, y, w, h, cx, cy, row, col. `grid` descreve as linhas e colunas (veja `_grid`).
    `usage` conta quantas setas já usam cada corredor/lado, para deslocar as novas e evitar sobreposição.
    """
    sr, sc, dr, dc = src['row'], src['col'], dst['row'], dst['col']
    if sr == dr and abs(sc - dc) == 1:
        y = _overlap_mid(src['y'], src['y'] + src['h'], dst['y'], dst['y'] + dst['h'], src['cy'])
        sx = src['x'] + (src['w'] if dc > sc else 0)
        dx = dst['x'] + (0 if dc > sc else dst['w'])
        return [(sx, y), (dx, y)]
    if sc == dc and abs(sr - dr) == 1:
        x = _overlap_mid(src['x'], src['x'] + src['w'], dst['x'], dst['x'] + dst['w'], src['cx'])
        sy = src['y'] + (src['h'] if dr > sr else 0)
        dy = dst['y'] + (0 if dr > sr else dst['h'])
        return [(x, sy), (x, dy)]

    gap_x, gap_y = grid['gap_x'], grid['gap_y']
    best: tuple[float, list[tuple[float, float]], list[tuple]] | None = None
    for exit_top in (True, False):
        top = grid['tops'][sr]
        lane_y = top - gap_y / 2 if exit_top else top + grid['heights'][sr] + gap_y / 2
        exit_y = src['y'] if exit_top else src['y'] + src['h']
        for enter_left in (True, False):
            left = grid['lefts'][dc]
            lane_x = left - gap_x / 2 if enter_left else left + grid['widths'][dc] + gap_x / 2
            enter_x = dst['x'] if enter_left else dst['x'] + dst['w']
            keys = [('ly', lane_y), ('lx', lane_x), ('exit', src['id'], exit_top), ('enter', dst['id'], enter_left)]
            n_ly, n_lx, n_exit, n_enter = (usage.get(key, 0) for key in keys)
            ly = lane_y + _spread(n_ly) * 12
            lx = lane_x + _spread(n_lx) * 12
            ex = src['cx'] + _spread(n_exit) * 24
            ey = dst['cy'] + _spread(n_enter) * 14
            points = [(ex, exit_y), (ex, ly), (lx, ly), (lx, ey), (enter_x, ey)]
            length = sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in itertools.pairwise(points))
            length += 40 * (n_ly + n_lx + n_exit + n_enter)  # prefere corredores livres
            if best is None or length < best[0]:
                best = (length, points, keys)
    assert best is not None
    for key in best[2]:
        usage[key] = usage.get(key, 0) + 1
    return _dedupe(best[1])


def _dedupe(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    cleaned = [points[0]]
    for point in points[1:]:
        if point != cleaned[-1]:
            cleaned.append(point)
    return cleaned


def _label_position(points: list[tuple[float, float]], label: str) -> tuple[float, float, float]:
    segments = list(itertools.pairwise(points))
    a, b = max(segments, key=lambda s: abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1]))
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    width = max(40, len(label) * 8.5 + 8)
    if abs(a[1] - b[1]) < 1:  # horizontal: texto acima da linha
        return mx - width / 2, my - 26, width
    return mx + 8, my - 10, width


def build_scene(spec: dict) -> dict:
    nodes = spec.get('nos') or []
    edges = spec.get('arestas') or []
    if not nodes:
        raise SpecError('spec sem nós')
    if len(nodes) > MAX_NODES:
        raise SpecError(f'{len(nodes)} nós; o máximo é {MAX_NODES}. Divida o diagrama.')
    ids = [n['id'] for n in nodes]
    if len(set(ids)) != len(ids):
        raise SpecError('ids de nós repetidos')

    columns = int(spec.get('colunas') or 4)
    placed: dict[str, dict] = {}
    taken: set[tuple[int, int]] = set()
    for index, node in enumerate(nodes):
        tipo = node.get('tipo', 'processamento')
        if tipo not in NODE_STYLES:
            raise SpecError(f"tipo inválido '{tipo}' no nó {node['id']}; use {sorted(NODE_STYLES)}")
        row = int(node['linha']) if 'linha' in node else index // columns
        col = int(node['coluna']) if 'coluna' in node else index % columns
        if (row, col) in taken:
            raise SpecError(f'posição ({row},{col}) ocupada por mais de um nó ({node["id"]})')
        taken.add((row, col))
        label = _wrap(node['rotulo'])
        placed[node['id']] = {'id': node['id'], 'node': node, 'row': row, 'col': col, 'label': label, 'tipo': tipo}

    cell_h = max(56 + (v['label'].count('\n')) * LINE_H for v in placed.values())
    for info in placed.values():
        info['x'] = info['col'] * (CELL_W + GAP_X)
        info['y'] = info['row'] * (cell_h + GAP_Y)
        info['w'], info['h'] = CELL_W, cell_h
        info['cx'] = info['x'] + CELL_W / 2
        info['cy'] = info['y'] + cell_h / 2
    n_rows = max(v['row'] for v in placed.values()) + 1
    n_cols = max(v['col'] for v in placed.values()) + 1
    grid = _grid([cell_h] * n_rows, [CELL_W] * n_cols, GAP_X, GAP_Y)

    elements: list[dict] = []
    if spec.get('titulo'):
        min_y = min(v['y'] for v in placed.values())
        elements.append(
            _text(
                'titulo',
                str(spec['titulo']),
                min(v['x'] for v in placed.values()),
                min_y - GAP_Y / 2 - 62,
                600,
                size=28,
                align='left',
            )
        )

    rect_bound: dict[str, list[dict]] = {key: [] for key in placed}
    for key, info in placed.items():
        fill, stroke_style = NODE_STYLES[info['tipo']]
        rect_id, text_id = f'no-{key}', f'no-{key}-texto'
        rect = _base(
            rect_id,
            'rectangle',
            x=info['x'],
            y=info['y'],
            width=CELL_W,
            height=cell_h,
            backgroundColor=fill,
            strokeStyle=stroke_style,
            roundness={'type': 3},
        )
        lines = info['label'].count('\n') + 1
        text_h = lines * LINE_H
        text = _text(
            text_id, info['label'], info['x'] + 10, info['y'] + (cell_h - text_h) / 2, CELL_W - 20, container=rect_id
        )
        rect['boundElements'] = rect_bound[key]
        rect_bound[key].append({'id': text_id, 'type': 'text'})
        elements.extend([rect, text])

    arrows: list[dict] = []
    labels: list[dict] = []
    usage: dict = {}
    for index, edge in enumerate(edges):
        src_key, dst_key = edge['de'], edge['para']
        if src_key not in placed or dst_key not in placed:
            raise SpecError(f'aresta {src_key}->{dst_key} referencia nó inexistente')
        if src_key == dst_key:
            raise SpecError(f'aresta de {src_key} para ele mesmo')
        points = _route(placed[src_key], placed[dst_key], usage, grid)
        arrow_id = f'seta-{index}-{src_key}-{dst_key}'
        x0, y0 = points[0]
        rel = [[px - x0, py - y0] for px, py in points]
        arrow = _base(
            arrow_id,
            'arrow',
            x=x0,
            y=y0,
            width=max(abs(p[0]) for p in rel),
            height=max(abs(p[1]) for p in rel),
            points=rel,
            lastCommittedPoint=None,
            startArrowhead=None,
            endArrowhead='arrow',
            elbowed=False,
            roundness={'type': 2} if len(points) == 2 else None,
            startBinding={'elementId': f'no-{src_key}', 'focus': 0, 'gap': 1},
            endBinding={'elementId': f'no-{dst_key}', 'focus': 0, 'gap': 1},
        )
        arrows.append(arrow)
        rect_bound[src_key].append({'id': arrow_id, 'type': 'arrow'})
        rect_bound[dst_key].append({'id': arrow_id, 'type': 'arrow'})
        if edge.get('rotulo'):
            lx, ly, lw = _label_position(points, str(edge['rotulo']))
            labels.append(
                _text(f'{arrow_id}-rotulo', str(edge['rotulo']), lx, ly, lw, size=16, align='center', color='#495057')
            )
    elements.extend(arrows)
    elements.extend(labels)

    return {
        'type': 'excalidraw',
        'version': 2,
        'source': 'genesis',
        'elements': elements,
        'appState': {'viewBackgroundColor': '#ffffff', 'gridSize': None},
        'files': {},
    }


FRAME_PAD = 40
FRAME_HEADER = 64
FRAME_GAP_X = 160
FRAME_GAP_Y = 140
FRAME_MIN = (520.0, 200.0)
FRAME_STROKE = '#868e96'


def _bounds(elements: list[dict]) -> tuple[float, float, float, float]:
    xs: list[float] = []
    ys: list[float] = []
    for element in elements:
        x, y = element['x'], element['y']
        if element['type'] == 'arrow':
            for px, py in element['points']:
                xs.append(x + px)
                ys.append(y + py)
        else:
            xs.extend([x, x + element['width']])
            ys.extend([y, y + element['height']])
    return min(xs), min(ys), max(xs), max(ys)


def _embed(elements: list[dict], prefix: str, dx: float, dy: float) -> list[dict]:
    """Copia elementos de uma cena para outra: prefixa ids (e referências) e desloca as posições."""
    out = []
    for source in elements:
        element = json.loads(json.dumps(source))
        element['id'] = prefix + element['id']
        element['x'] += dx
        element['y'] += dy
        element['seed'] = _seed(element['id'])
        element['versionNonce'] = _seed(element['id'] + ':n')
        if element.get('containerId'):
            element['containerId'] = prefix + element['containerId']
        for bound in element.get('boundElements') or []:
            bound['id'] = prefix + bound['id']
        for key in ('startBinding', 'endBinding'):
            if element.get(key):
                element[key]['elementId'] = prefix + element[key]['elementId']
        out.append(element)
    return out


def build_module_scene(plan: dict, specs: dict[str, dict]) -> dict:
    """Agrupa, numa só cena, os diagramas de todos os conceitos do módulo.

    plan: {titulo, colunas, conceitos: [{id, rotulo, estado}], arestas: [{de, para}]}
    specs: spec de cada conceito escrito (slug -> spec), copiada por inteiro para dentro de uma moldura.
    """
    frames = plan.get('conceitos') or []
    if not frames:
        raise SpecError('módulo sem conceitos')
    columns = int(plan.get('colunas') or 2)
    inner: dict[str, tuple[list[dict], tuple[float, float, float, float]]] = {}
    for frame in frames:
        spec = specs.get(frame['id'])
        if frame.get('estado') == 'escrito' and spec:
            scene = build_scene({k: v for k, v in spec.items() if k not in ('titulo', 'modulo')})
            inner[frame['id']] = (scene['elements'], _bounds(scene['elements']))
    sizes: dict[str, tuple[float, float]] = {}
    for frame in frames:
        if frame['id'] in inner:
            _, (x0, y0, x1, y1) = inner[frame['id']]
            sizes[frame['id']] = (x1 - x0 + 2 * FRAME_PAD, y1 - y0 + FRAME_HEADER + 2 * FRAME_PAD)
        else:
            sizes[frame['id']] = FRAME_MIN
    n_rows = (len(frames) + columns - 1) // columns
    n_cols = min(columns, len(frames))
    row_h = [max(sizes[f['id']][1] for f in frames[r * columns : (r + 1) * columns]) for r in range(n_rows)]
    col_w = [max(sizes[f['id']][0] for f in frames[c::columns]) for c in range(n_cols)]
    grid = _grid(row_h, col_w, FRAME_GAP_X, FRAME_GAP_Y)

    placed: dict[str, dict] = {}
    for index, frame in enumerate(frames):
        row, col = index // columns, index % columns
        w, h = sizes[frame['id']]
        x, y = grid['lefts'][col], grid['tops'][row]
        placed[frame['id']] = {
            'id': frame['id'], 'row': row, 'col': col, 'x': x, 'y': y, 'w': w, 'h': h, 'cx': x + w / 2, 'cy': y + h / 2,
        }  # fmt: skip

    elements: list[dict] = []
    if plan.get('titulo'):
        elements.append(_text('titulo', str(plan['titulo']), 0, -FRAME_GAP_Y / 2 - 50, 800, size=32, align='left'))
    frame_bound: dict[str, list[dict]] = {frame['id']: [] for frame in frames}
    for frame in frames:
        key, info = frame['id'], placed[frame['id']]
        pending = key not in inner
        rect = _base(
            f'quadro-{key}',
            'rectangle',
            x=info['x'],
            y=info['y'],
            width=info['w'],
            height=info['h'],
            strokeColor=FRAME_STROKE,
            backgroundColor='#f1f3f5' if pending else '#f8f9fa',
            strokeStyle='dashed' if pending else 'solid',
            roundness={'type': 3},
        )
        rect['boundElements'] = frame_bound[key]
        elements.append(rect)
        elements.append(
            _text(
                f'quadro-{key}-titulo',
                str(frame['rotulo']),
                info['x'] + FRAME_PAD,
                info['y'] + 20,
                info['w'] - 2 * FRAME_PAD,
                size=26,
                align='left',
            )
        )
        if pending:
            elements.append(
                _text(
                    f'quadro-{key}-pendente',
                    'a fazer',
                    info['x'] + FRAME_PAD,
                    info['y'] + info['h'] / 2,
                    info['w'] - 2 * FRAME_PAD,
                    color='#868e96',
                )
            )
        else:
            inner_elements, (min_x, min_y, _, _) = inner[key]
            dx = info['x'] + FRAME_PAD - min_x
            dy = info['y'] + FRAME_HEADER + FRAME_PAD - min_y
            elements.extend(_embed(inner_elements, f'{key}--', dx, dy))

    usage: dict = {}
    for index, edge in enumerate(plan.get('arestas') or []):
        src_key, dst_key = edge['de'], edge['para']
        if src_key not in placed or dst_key not in placed:
            raise SpecError(f'aresta {src_key}->{dst_key} referencia conceito inexistente')
        points = _route(placed[src_key], placed[dst_key], usage, grid)
        arrow_id = f'relacao-{index}-{src_key}-{dst_key}'
        x0, y0 = points[0]
        rel = [[px - x0, py - y0] for px, py in points]
        arrow = _base(
            arrow_id,
            'arrow',
            x=x0,
            y=y0,
            width=max(abs(p[0]) for p in rel),
            height=max(abs(p[1]) for p in rel),
            points=rel,
            lastCommittedPoint=None,
            startArrowhead=None,
            endArrowhead='arrow',
            elbowed=False,
            strokeWidth=3,
            strokeColor='#495057',
            roundness={'type': 2} if len(points) == 2 else None,
            startBinding={'elementId': f'quadro-{src_key}', 'focus': 0, 'gap': 1},
            endBinding={'elementId': f'quadro-{dst_key}', 'focus': 0, 'gap': 1},
        )
        elements.append(arrow)
        frame_bound[src_key].append({'id': arrow_id, 'type': 'arrow'})
        frame_bound[dst_key].append({'id': arrow_id, 'type': 'arrow'})

    return {
        'type': 'excalidraw',
        'version': 2,
        'source': 'genesis',
        'elements': elements,
        'appState': {'viewBackgroundColor': '#ffffff', 'gridSize': None},
        'files': {},
    }


def dumps_scene(scene: dict) -> str:
    return json.dumps(scene, indent=2, ensure_ascii=False) + '\n'


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print('Uso: excalidraw_gen.py <diagram.spec.yaml> [saida.excalidraw]', file=sys.stderr)
        return 2
    spec_path = Path(argv[1])
    out_path = Path(argv[2]) if len(argv) > 2 else spec_path.with_name('diagram.excalidraw')
    try:
        scene = build_scene(yaml.safe_load(spec_path.read_text(encoding='utf-8')))
    except (SpecError, yaml.YAMLError, KeyError, TypeError) as error:
        print(f'erro na spec {spec_path}: {error}', file=sys.stderr)
        return 1
    out_path.write_text(dumps_scene(scene), encoding='utf-8')
    print(f'gerado {out_path}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
