"""Gera o relatório A3 a partir do manuscrito, do corpus e da avaliação local.

Dependência opcional: python -m pip install reportlab
Uso: python docs/gerar_relatorio.py --emocao medo
"""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import CondPageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


DOCS = Path(__file__).resolve().parent
RAIZ = DOCS.parent
EMOCOES = ('medo', 'alegria', 'raiva', 'tristeza', 'nojinho', 'ansiedade')
ROTULOS = {
    'estudos_trabalho': 'Estudos e trabalho', 'relacionamentos': 'Relacionamentos',
    'decisoes_mudancas': 'Decisões e mudanças', 'cotidiano': 'Cotidiano',
    'saudacao': 'Saudação',
    'despedida': 'Despedida', 'nao_entendi': 'Esclarecimento',
}
AZUL = colors.HexColor('#194967')
TEXTO = colors.HexColor('#19232c')
LINHA = colors.HexColor('#b2c9d4')
FUNDO = colors.HexColor('#edf4f6')
LARGURA = A4[0] - 50 * mm - 12


def estilo(nome, fonte, tamanho, altura, cor=TEXTO, **opcoes):
    return ParagraphStyle(nome, fontName=fonte, fontSize=tamanho, leading=altura,
                          textColor=cor, alignment=TA_LEFT, **opcoes)


CORPO = estilo('Corpo', 'Helvetica', 11, 16.5, spaceAfter=7)
TITULO = estilo('Título', 'Helvetica-Bold', 24, 28, spaceAfter=13, keepWithNext=True)
SUBTITULO = estilo('Subtítulo', 'Helvetica-Bold', 13, 17, AZUL, spaceBefore=5,
                   spaceAfter=5, keepWithNext=True)
ROTULO = estilo('Cabeçalho da tabela', 'Helvetica-Bold', 10, 13, colors.white)
CELULA = estilo('Célula', 'Helvetica', 10, 13)
NOTA = estilo('Nota', 'Helvetica', 9, 12, AZUL, spaceAfter=7)
CODIGO = estilo('Código', 'Courier', 9, 14, backColor=FUNDO, borderPadding=7,
                spaceBefore=7, spaceAfter=15)


def ler_json(caminho):
    return json.loads(caminho.read_text(encoding='utf-8-sig'))


def ler_csv(caminho):
    with caminho.open(encoding='utf-8-sig', newline='') as arquivo:
        amostra = arquivo.read(4096)
        arquivo.seek(0)
        delimitador = ';' if ';' in amostra.splitlines()[0] else ','
        return list(csv.DictReader(arquivo, delimiter=delimitador))


def paragrafo(texto, estilo_texto=CORPO):
    seguro = escape(str(texto))
    seguro = re.sub(r'\[([^\]]+)\]\((https://[^\s)]+)\)',
                    r'<a href="\2" color="#195a81"><u>\1</u></a>', seguro)
    return Paragraph(seguro, estilo_texto)


def tabela(linhas, pesos):
    celulas = [[paragrafo(valor, ROTULO if i == 0 else CELULA) for valor in linha]
               for i, linha in enumerate(linhas)]
    larguras = [p * LARGURA / sum(pesos) for p in pesos]
    item = Table(celulas, colWidths=larguras, hAlign='LEFT', repeatRows=1)
    item.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), AZUL), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, FUNDO]),
        ('LINEBELOW', (0, -1), (-1, -1), 0.5, LINHA),
        ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 7), ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]))
    return [item, Spacer(1, 8)]


def porcento(valor):
    return f'{100 * valor:.1f}%'.replace('.', ',')


def dados(emocao):
    corpus = ler_json(RAIZ / 'dados/intencoes.json')
    cenario = ler_json(RAIZ / 'dados/cenarios.json')
    respostas = ler_json(RAIZ / 'emocoes' / emocao / 'dados_respostas.json')
    contagem = Counter((item['intencao'], item['particao']) for item in corpus)
    tabela_dados = [['Intenção de origem', 'Treino', 'Validação', 'Teste']]
    for chave, rotulo in ROTULOS.items():
        tabela_dados.append([rotulo, *(contagem[chave, p] for p in ('treino', 'validacao', 'teste'))])
    tabela_dados.append(['Total', *(sum(linha[i] for linha in tabela_dados[1:]) for i in (1, 2, 3))])
    fontes = Counter(registro['fonte'] for registro in corpus)
    total_falas = sum(len(respostas[grupo]) for grupo in ('por_intencao', 'por_cenario', 'por_continuacao'))
    resumo = (f"{len(corpus)} entradas, com {fontes['tatoeba']} do Tatoeba e "
              f"{fontes['autoral']} simuladas. A base contém {len(cenario)} cenários "
              f"e {total_falas} falas para {emocao.capitalize()}, somando reações gerais, "
              "reações de cenário e continuações.")
    return [*tabela(tabela_dados, [2.4, 1, 1, 1]), paragrafo(resumo, NOTA)]


def fluxo():
    desenho = Drawing(LARGURA, 176)
    rotas = [
        ('Entrada e triagem', 'Risco explícito', 'Encaminhar para apoio humano'),
        ('Contexto e classificação', 'Tema desconhecido', 'Reação livre ou esclarecimento'),
        ('Busca por cenário', 'Sem cenário', 'Reação geral da personagem'),
        ('Reações das personagens', 'Sem gancho comum', 'Apresentar elenco sem réplicas'),
        ('Cena com troca entre vozes', '', ''),
    ]
    for i, (etapa, decisao, saida) in enumerate(rotas):
        y = 150 - i * 35
        desenho.add(Rect(0, y, 159, 23, fillColor=FUNDO, strokeColor=LINHA))
        desenho.add(String(79, y+8, etapa, fontName='Helvetica-Bold', fontSize=9.4,
                           fillColor=AZUL, textAnchor='middle'))
        if saida:
            desenho.add(Line(79, y, 79, y-9, strokeColor=AZUL))
            desenho.add(Polygon([76, y-7, 82, y-7, 79, y-12], fillColor=AZUL, strokeColor=None))
            desenho.add(Line(159, y+11, 256, y+11, strokeColor=LINHA))
            desenho.add(Polygon([254, y+14, 254, y+8, 259, y+11], fillColor=AZUL, strokeColor=None))
            desenho.add(String(207, y+14, decisao, textAnchor='middle', fontName='Helvetica',
                               fontSize=8, fillColor=AZUL))
            desenho.add(String(265, y+8, saida, fontName='Helvetica', fontSize=9, fillColor=TEXTO))
    return [desenho, paragrafo('Figura 1. Caminho principal da mensagem e saídas alternativas.', NOTA)]


def vozes(cenas):
    cena = next(c for c in cenas if c['caso'] == 'vitoria_no_jogo')
    linhas = [['Início', 'Personagem', 'Fala obtida na API']]
    for evento in cena['eventos']:
        personagem = evento['emocao'].capitalize()
        if evento['tipo'] == 'replica':
            personagem += ' para ' + evento['alvo'].capitalize()
        segundos = f"{evento['inicio_ms'] / 1000:.1f} s".replace('.', ',')
        linhas.append([segundos, personagem, evento['texto']])
    duracao = f"{cena['duracao_ms'] / 1000:.1f}".replace('.', ',')
    return [paragrafo(f"“{cena['mensagem']}”"),
            paragrafo(f"Gancho {cena['gancho'] or 'ausente'}. A sequência dura {duracao} s.", NOTA),
            *tabela(linhas, [0.7, 1.2, 4.3])]


def exemplo_codigo():
    fonte = (RAIZ / 'nucleo_chatbot.py').read_text(encoding='utf-8')
    partes = ('consulta = pensamento_para_classificacao(', 'resposta, tag, confianca = modelo.prever(')
    trecho = [next(linha.strip() for linha in fonte.splitlines() if linha.strip().startswith(parte))
              for parte in partes]
    return [Paragraph('<br/>'.join(escape(linha) for linha in trecho), CODIGO)]


def metricas(resultado):
    modelo, referencia = resultado['classificacao'], resultado['baseline']
    linhas = [['Medida no teste', 'Regressão logística', 'Naive Bayes']]
    linhas.append(['Acertos / casos', *[f"{r['acertos']} / {r['total_casos']}" for r in (modelo, referencia)]])
    for chave, rotulo in [('acuracia', 'Acurácia'), ('macro_f1', 'Macro-F1'),
                          ('taxa_fallback', 'Rótulo de esclarecimento')]:
        linhas.append([rotulo, porcento(modelo[chave]), porcento(referencia[chave])])
    dialogos = resultado['dialogos']
    cenas = resultado['cenas']
    config = resultado['modelo']
    texto = (f"A perspectiva {resultado['emocao'].capitalize()} usou C = {config['C']} e "
             f"limiar {config['limiar']:.2f}. O macro-F1 na validação foi "
             f"{porcento(config['macro_f1_validacao'])}. Para "
             f"{resultado['recuperadas']} das {modelo['total_casos']} entradas, a resposta veio "
             f"de um cenário específico. Nos diálogos, {dialogos['acertos']} de {dialogos['total']} "
             "turnos atenderam aos critérios de intenção, contexto e cenário solicitado. "
             f"Na rota agregada, {cenas['acertos']} de {cenas['total']} cenas atenderam "
             "às expectativas de gancho, vozes, réplicas e sequência.")
    return [*tabela(linhas, [1.7, 1.3, 1]), paragrafo(texto)]


def explicar_falha(caso):
    esperado, observado = caso['intencao_esperada'], caso['intencao_obtida']
    exemplos = {
        ('autoral-cotidiano_vitoria_chefao-1', 'estudos_trabalho'): (
            'A expressão “passei do chefão” descreve uma vitória em jogo. “Passei” também aparece '
            'em contextos de prova. Verificar a cobertura de chefes e fases no treino e testar novas '
            'frases que usem o mesmo verbo em jogos e em avaliações.'),
        ('autoral-prova_nervosismo-3', 'cotidiano'): (
            'A frase nomeia a avaliação e a matéria, mas a classificação genérica perde a prova. '
            'Testar variações de “deu branco” nos dois domínios ajuda a verificar se a confusão vem '
            'da expressão compartilhada ou da cobertura insuficiente do vocabulário escolar.'),
        ('tatoeba-7590858', 'decisoes_mudancas'): (
            'A palavra “prova” indicava o domínio de estudo. A pergunta sobre a possibilidade de passar '
            'acabou na classe de decisão. A busca passou a procurar ganchos de escolha e mudança. '
            'Para investigar o peso da formulação, comparar na validação outras perguntas que comecem '
            'com “será que” e mantenham um assunto explícito.'),
        ('tatoeba-9015650', 'estudos_trabalho'): (
            'A relação entre irmãos é central, mas o modelo aceitou a classe de trabalho e estudo. '
            'A personagem reage ao assunto de escola ou trabalho e perde a relação familiar. '
            'Preparar novos cenários com parentesco e convivência para verificar se há cobertura '
            'de conflitos expressos sem palavras como “briga”.'),
        ('autoral-informal_minima-1', 'nao_entendi'): (
            'O cumprimento informal de uma palavra recebeu um pedido de explicação. '
            'Verificar se a vetorização produziu sinal para essa grafia. Incluir saudações curtas '
            'e testar separadamente usos de “salve” como verbo ajuda a evitar uma regra ambígua.'),
    }
    analise = exemplos.get((caso['id'], observado))
    if analise:
        return analise
    if observado == 'nao_entendi':
        return ('O sistema perde uma oportunidade de usar o gancho específico. Verificar a pontuação '
                'e o vocabulário de treino antes de mudar o limiar. Um limiar menor também pode aceitar '
                'perguntas que deveriam ser esclarecidas.')
    if esperado == 'nao_entendi':
        return ('O usuário recebe uma resposta específica quando o gabarito pede esclarecimento. '
                'Investigar a palavra que aproxima a fala de uma classe de conteúdo. Testar exemplos '
                'negativos que compartilhem esse vocabulário com a classe aceita.')
    if esperado in ('despedida', 'saudacao') or observado in ('despedida', 'saudacao'):
        return ('A troca de categoria muda a função conversacional da resposta. Examinar a saudação '
                'ou expressão de encerramento em combinação com o restante da mensagem e testar '
                'variações em que a mesma expressão aparece em posições diferentes.')
    return ('A busca passa a usar os cenários de outro assunto, mesmo que a resposta pareça fluente. '
            'Comparar os termos em comum entre as duas intenções e preparar exemplos contrastantes '
            'com a mesma palavra e objetivos diferentes.')


def falhas(casos, origens):
    erros = [c for c in casos if c['intencao_esperada'] != c['intencao_obtida']]
    escolhidos, pares = [], set()
    # Mostra uma falha sobre jogos quando há uma, junto de outros tipos de confusão.
    for caso in sorted(erros, key=lambda item: item['intencao_esperada'] != 'cotidiano'):
        par = (caso['intencao_esperada'], caso['intencao_obtida'])
        if par not in pares:
            escolhidos.append(caso)
            pares.add(par)
    escolhidos += [c for c in erros if c not in escolhidos]
    secao = []
    if not erros:
        return [paragrafo('As intenções desta execução coincidiram com todos os rótulos. '
                          'Inspecionar as respostas e os diálogos para identificar falhas qualitativas reais.')]
    for caso in escolhidos[:3]:
        esperada = ROTULOS.get(caso['intencao_esperada'], caso['intencao_esperada'])
        obtida = ROTULOS.get(caso['intencao_obtida'], caso['intencao_obtida'])
        origem = origens[caso['id']]
        credito = ''
        if origem['fonte'] == 'tatoeba':
            credito = f" [{origem['autor']}, Tatoeba]({origem['referencia']})"
        secao += [paragrafo(f"{caso['id']}  |  De {esperada.lower()} para {obtida.lower()}", SUBTITULO),
                  paragrafo(f"Usuário — “{caso['mensagem']}”{credito}"),
                  paragrafo(f"Fala obtida — “{caso['texto_obtido']}”", NOTA),
                  paragrafo(explicar_falha(caso))]
    return secao


def rodape(canvas, documento):
    largura, altura = A4
    canvas.saveState()
    canvas.setFillColor(AZUL)
    canvas.setFont('Helvetica-Bold', 10)
    canvas.drawString(25*mm, altura - 17*mm, 'DivertIA')
    canvas.setFont('Helvetica', 9)
    canvas.drawRightString(largura - 25*mm, altura - 17*mm, 'Inteligência Artificial  /  Projeto A3')
    canvas.setStrokeColor(LINHA)
    canvas.line(25*mm, altura - 20*mm, largura - 25*mm, altura - 20*mm)
    canvas.line(25*mm, 20*mm, largura - 25*mm, 20*mm)
    canvas.setFont('Helvetica', 9)
    canvas.drawString(25*mm, 15*mm, 'Relatório técnico')
    canvas.drawRightString(largura - 25*mm, 15*mm, str(documento.page))
    canvas.restoreState()


def gerar(emocao, saida):
    pasta = RAIZ / 'avaliacao/resultados' / emocao
    try:
        resultado = ler_json(pasta / 'metricas.json')
        casos = ler_csv(pasta / 'casos.csv')
        cenas = ler_json(pasta / 'cenas.json')
    except FileNotFoundError as erro:
        raise SystemExit(f'Execute antes: python avaliar.py --emocao {emocao}\nArquivo ausente: {erro.filename}') from erro
    if resultado['emocao'] != emocao or len(casos) != resultado['classificacao']['total_casos']:
        raise ValueError('A emoção ou o total de casos difere entre os arquivos de avaliação.')
    corpus_hash = hashlib.sha256((RAIZ / 'dados/intencoes.json').read_bytes()).hexdigest()
    if resultado['modelo']['hash_intencoes'] != corpus_hash:
        raise ValueError('O corpus foi alterado depois desta avaliação. Refaça o treino e a avaliação.')
    origens = {item['id']: item for item in ler_json(RAIZ / 'dados/intencoes.json')}
    blocos = {'dados': dados(emocao), 'fluxo': fluxo(), 'codigo': exemplo_codigo(),
              'metricas': metricas(resultado), 'falhas': falhas(casos, origens), 'vozes': vozes(cenas)}
    conteudo = (DOCS / 'relatorio-implementacao.md').read_text(encoding='utf-8').splitlines()
    itens = []
    linhas_tabela = []
    for linha in [*conteudo, '']:
        if linha.startswith('|'):
            if not linha.startswith('|---'):
                linhas_tabela.append([c.strip() for c in linha.strip('|').split('|')])
            continue
        if linhas_tabela:
            itens.extend(tabela(linhas_tabela, [1.3, 2.5]))
            linhas_tabela.clear()
        if linha.startswith('## '):
            if itens:
                itens.append(CondPageBreak(465 if linha.startswith('## Referências') else 225))
                itens.append(Spacer(1, 8))
            else:
                itens.append(paragrafo('DivertIA', estilo('Projeto', 'Helvetica-Bold', 34, 40, AZUL)))
                itens.append(paragrafo(f'Relatório técnico  /  Referência experimental de {emocao.capitalize()}', NOTA))
                itens.append(Spacer(1, 8))
            itens.append(paragrafo(linha[3:], TITULO))
        elif not itens or not linha.strip():
            continue
        elif linha.startswith('### '):
            itens.append(paragrafo(linha[4:], SUBTITULO))
        elif linha.startswith('<!-- '):
            itens.extend(blocos[linha[5:-4].strip()])
        else:
            itens.append(paragrafo(linha))
    saida.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(saida), pagesize=A4, leftMargin=25*mm,
                            rightMargin=25*mm, topMargin=26*mm, bottomMargin=25*mm,
                            title='DivertIA | Relatório técnico de Inteligência Artificial',
                            author='Projeto DivertIA')
    doc.build(itens, onFirstPage=rodape, onLaterPages=rodape)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--emocao', choices=EMOCOES, default='medo')
    parser.add_argument('--saida', type=Path, default=DOCS / 'relatorio-tecnico.pdf')
    args = parser.parse_args()
    gerar(args.emocao, args.saida)
    print(args.saida.resolve())
