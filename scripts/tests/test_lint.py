from __future__ import annotations

import copy
import json

from conftest import DOC, ROADMAP, SOURCES
from lint import lint


def errors(repo) -> list[str]:
    return lint(repo.root).errors


def has(items: list[str], fragment: str) -> bool:
    return any(fragment in item for item in items)


def test_repo_valido_passa(repo):
    repo.build()
    assert errors(repo) == []


def test_secao_ausente(repo):
    repo.write_doc(DOC.replace('## Trade-offs e Armadilhas Comuns\n\nContar errado custa caro.\n\n', ''))
    assert has(errors(repo), 'seções (##)')


def test_problema_real_sem_exemplo_concreto(repo):
    repo.write_doc(DOC.replace('A conta de 1000 chamadas estourou o limite.[^1]', 'A conta estourou o limite.[^1]'))
    assert has(errors(repo), 'exemplo concreto')


def test_nota_sem_registro(repo):
    repo.write_doc(DOC.replace('cada um.[^2]', 'cada um.[^2][^3]'))
    assert has(errors(repo), '[^3] sem registro')


def test_nota_sem_definicao(repo):
    repo.write_doc(DOC.replace('[^2]: Fonte B.\n', ''))
    assert has(errors(repo), '[^2] sem definição')


def test_negrito_fora_dos_termos(repo):
    repo.write_doc(DOC.replace('A conta de', 'A **conta** de'))
    assert has(errors(repo), 'negrito')


def test_termo_nunca_introduzido(repo):
    repo.write_doc(DOC.replace('um **Token**', 'um token'))
    assert has(errors(repo), 'nunca é introduzido em negrito')


def test_termo_ausente_da_secao_termos_novos(repo):
    repo.write_doc(DOC.replace('- **Token** — pedaço de texto que o modelo lê.', '- nada'))
    assert has(errors(repo), 'ausente da seção Termos Novos')


def test_poucas_fontes(repo):
    data = copy.deepcopy(SOURCES)
    data['fontes'] = data['fontes'][:1]
    data['afirmacoes'] = [c for c in data['afirmacoes'] if c['fonte'] == 'a']
    repo.write_sources(data)
    assert has(errors(repo), 'mínimo de 2 fontes')


def test_sem_fonte_nivel_1(repo):
    data = copy.deepcopy(SOURCES)
    data['fontes'][0]['nivel'] = 2
    repo.write_sources(data)
    assert has(errors(repo), 'Nível 1')


def test_trecho_longo_demais(repo):
    data = copy.deepcopy(SOURCES)
    data['afirmacoes'][0]['trecho'] = ' '.join(['palavra'] * 40)
    repo.write_sources(data)
    assert has(errors(repo), 'mais de 30 palavras')


def test_slug_diferente_da_pasta(repo):
    repo.write_doc(DOC.replace('slug: alfa', 'slug: outro'))
    assert has(errors(repo), 'slug do front matter')


def test_ciclo_de_prerequisitos(repo):
    data = copy.deepcopy(ROADMAP)
    data['modulos'][0]['cards'][0]['prerequisitos'] = ['beta']
    repo.write_roadmap(data)
    assert has(errors(repo), 'ciclo de pré-requisitos')


def test_prerequisito_de_release_posterior(repo):
    data = copy.deepcopy(ROADMAP)
    data['modulos'][0]['cards'][0]['release'] = 'R2'
    repo.write_roadmap(data)
    assert has(errors(repo), 'depende de')


def test_verificado_exige_prerequisito_verificado(repo):
    beta = repo.root / 'docs/01-teste/beta'
    beta.mkdir()
    text = (
        DOC.replace('slug: alfa', 'slug: beta')
        .replace('status: fontes_ok', 'status: verificado')
        .replace('verificacao: null', 'verificacao: {quiz: "3/3", data: 2026-12-12}')
        .replace('Token', 'Gamma')
    )
    (beta / 'README.md').write_text(text, encoding='utf-8')
    (beta / 'sources.yaml').write_text((repo.doc_dir / 'sources.yaml').read_text(encoding='utf-8'), encoding='utf-8')
    assert has(errors(repo), 'pré-requisito "alfa" ainda não está verificado')


def test_pasta_sem_card(repo):
    (repo.root / 'docs/01-teste/intruso').mkdir()
    assert has(errors(repo), 'nenhum card do roadmap')


def _diagram_ready(repo, etapas: str = '[texto, contagem]'):
    repo.write_doc(
        DOC.replace('status: fontes_ok', 'status: diagrama_ok').replace(
            'etapas_criticas: [texto, contagem]', f'etapas_criticas: {etapas}'
        )
    )
    repo.build()
    repo.stamp_svg(repo.doc_dir / 'diagram.excalidraw')


def test_diagrama_ok_passa(repo):
    _diagram_ready(repo)
    assert errors(repo) == []


def test_etapa_critica_ausente_no_diagrama(repo):
    _diagram_ready(repo, '[texto, contagem, custo]')
    assert has(errors(repo), 'etapa crítica "custo"')


def test_svg_defasado(repo):
    _diagram_ready(repo)
    scene = repo.doc_dir / 'diagram.excalidraw'
    scene.write_text(scene.read_text(encoding='utf-8') + '\n', encoding='utf-8')
    assert has(errors(repo), 'defasado')


def test_excalidraw_com_ids_repetidos(repo):
    _diagram_ready(repo)
    scene = repo.doc_dir / 'diagram.excalidraw'
    data = json.loads(scene.read_text(encoding='utf-8'))
    data['elements'].append(copy.deepcopy(data['elements'][0]))
    scene.write_text(json.dumps(data), encoding='utf-8')
    assert has(errors(repo), 'ids de elementos repetidos')


def test_excalidraw_seta_para_elemento_inexistente(repo):
    _diagram_ready(repo)
    scene = repo.doc_dir / 'diagram.excalidraw'
    data = json.loads(scene.read_text(encoding='utf-8'))
    arrow = next(e for e in data['elements'] if e['type'] == 'arrow')
    arrow['endBinding']['elementId'] = 'fantasma'
    scene.write_text(json.dumps(data), encoding='utf-8')
    assert has(errors(repo), 'inexistente')


def test_diagrama_sem_referencia_no_texto(repo):
    _diagram_ready(repo)
    text = (repo.doc_dir / 'README.md').read_text(encoding='utf-8').replace('![Diagrama](diagram.svg)', '')
    repo.write_doc(text)
    assert has(errors(repo), 'seção Diagrama')


def test_yaml_de_roadmap_carrega():
    # garante que o roadmap real é consistente (releases, ciclos, pré-requisitos)
    from common import ROOT, load_roadmap
    from lint import Report, lint_roadmap

    report = Report()
    lint_roadmap(load_roadmap(ROOT), report)
    assert report.errors == []
    assert len(load_roadmap(ROOT).cards) == 39
