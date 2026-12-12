from __future__ import annotations

import copy
import json

from conftest import DIAGRAMA_PENDENTE, DIAGRAMA_PRONTO, DOC, QUIZ_PENDENTE, QUIZ_PRONTO, ROADMAP, SOURCES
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


def test_exemplo_real_sem_numero_ou_codigo(repo):
    repo.write_doc(DOC.replace('A conta de 1000 chamadas estourou o limite.', 'A conta estourou o limite.'))
    assert has(errors(repo), 'Exemplo Real precisa')


def test_definicao_sem_termo_em_negrito(repo):
    repo.write_doc(DOC.replace('Um **Token** é', 'Um Token é'))
    assert has(errors(repo), 'Definição deve trazer')


def test_citacao_sem_registro(repo):
    repo.write_doc(DOC.replace('cada um. [[2]]', 'cada um. [[2]](https://example.com/b) [[3]](https://example.com/c)'))
    assert has(errors(repo), '[[3]] sem registro')


def test_citacao_com_url_diferente_da_fonte(repo):
    repo.write_doc(DOC.replace('cada um. [[2]](https://example.com/b)', 'cada um. [[2]](https://example.com/zzz)'))
    assert has(errors(repo), 'aponta para')


def test_referencia_sem_item(repo):
    repo.write_doc(DOC.replace('2. Fonte B. https://example.com/b\n', ''))
    assert has(errors(repo), '[[2]] sem item numerado')


def test_referencias_fora_de_lista_numerada(repo):
    repo.write_doc(DOC.replace('1. Fonte A.', '[^1]: Fonte A.'))
    assert has(errors(repo), 'lista numerada')


def test_nota_de_rodape_proibida(repo):
    repo.write_doc(DOC.replace('Contar errado custa caro.', 'Contar errado custa caro.[^9]'))
    assert has(errors(repo), 'nota de rodapé')


def test_ids_de_citacao_precisam_ser_consecutivos(repo):
    text = DOC.replace('[[2]]', '[[5]]').replace('2. Fonte B.', '5. Fonte B.')
    data = copy.deepcopy(SOURCES)
    data['afirmacoes'][1]['id'] = 5
    repo.write_sources(data)
    repo.write_doc(text)
    assert has(errors(repo), 'consecutivos')


def test_link_local_inexistente(repo):
    repo.write_doc(DOC.replace(DIAGRAMA_PENDENTE, '![Diagrama](diagram.svg)'))
    assert has(errors(repo), 'link ou imagem local inexistente')


def test_negrito_fora_dos_termos(repo):
    repo.write_doc(DOC.replace('A conta de', 'A **conta** de'))
    assert has(errors(repo), 'negrito')


def test_termo_nunca_introduzido(repo):
    repo.write_doc(DOC.replace('Um **Token**', 'Um token'))
    assert has(errors(repo), 'nunca é introduzido em negrito')


def test_termo_ausente_da_secao_termos_novos(repo):
    repo.write_doc(DOC.replace('- **Token** — pedaço de texto que o modelo lê.', ''))
    assert has(errors(repo), 'não está em Termos Novos')


def test_item_de_termos_novos_fora_do_formato(repo):
    repo.write_doc(DOC.replace('- **Token** — pedaço de texto que o modelo lê.', '- Token: pedaço de texto.'))
    assert has(errors(repo), 'fora do formato')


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
        DOC.replace('status: fontes_ok', 'status: verificado')
        .replace(QUIZ_PENDENTE, QUIZ_PRONTO)
        .replace('Token', 'Gamma')
    )
    (beta / 'README.md').write_text(text, encoding='utf-8')
    (beta / 'sources.yaml').write_text((repo.doc_dir / 'sources.yaml').read_text(encoding='utf-8'), encoding='utf-8')
    assert has(errors(repo), 'pré-requisito "alfa" ainda não está verificado')


def test_verificado_exige_quiz_respondido(repo):
    repo.write_doc(DOC.replace('status: fontes_ok', 'status: verificado'))
    assert has(errors(repo), 'exige Quiz com 3 perguntas')


def test_verificado_com_quiz_incompleto(repo):
    quiz = QUIZ_PRONTO.rsplit('\n\n', 1)[0]
    repo.write_doc(DOC.replace('status: fontes_ok', 'status: verificado').replace(QUIZ_PENDENTE, quiz))
    assert has(errors(repo), 'encontradas: 3 perguntas, 2 respostas')


def test_verificado_com_quiz_completo_passa_no_quiz(repo):
    repo.write_doc(DOC.replace('status: fontes_ok', 'status: verificado').replace(QUIZ_PENDENTE, QUIZ_PRONTO))
    assert not has(errors(repo), 'Quiz')


def test_secao_quiz_ausente(repo):
    repo.write_doc(DOC.replace('## Quiz\n\n_Quiz pendente._\n\n', ''))
    assert has(errors(repo), 'seções (##)')


def test_pasta_sem_card(repo):
    (repo.root / 'docs/01-teste/intruso').mkdir()
    assert has(errors(repo), 'nenhum card do roadmap')


def _diagram_ready(repo, etapas: str = '[texto, contagem]'):
    repo.write_doc(
        DOC.replace('status: fontes_ok', 'status: diagrama_ok')
        .replace('etapas_criticas: [texto, contagem]', f'etapas_criticas: {etapas}')
        .replace(DIAGRAMA_PENDENTE, DIAGRAMA_PRONTO)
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
    repo.stamp_svg(repo.doc_dir / 'diagram.excalidraw')
    assert has(errors(repo), 'seção Diagrama')


def test_yaml_de_roadmap_carrega():
    # garante que o roadmap real é consistente (releases, ciclos, pré-requisitos)
    from common import ROOT, load_roadmap
    from lint import Report, lint_roadmap

    report = Report()
    lint_roadmap(load_roadmap(ROOT), report)
    assert report.errors == []
    assert len(load_roadmap(ROOT).cards) == 39


def test_trecho_ignora_espacos_deixados_por_tags_html():
    from lint import page_text, quote_in_page

    page = page_text('<p>The token count is an <b>estimate</b>.</p>')
    assert quote_in_page('The token count is an estimate.', page)
    assert not quote_in_page('The token count is exact.', page)
