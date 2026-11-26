# DivertIA

Chatbot acadêmico em português para estudantes que querem organizar uma tarefa de estudo ou trabalho, preparar uma conversa ou pensar em uma decisão. A mesma mensagem pode receber seis perspectivas. A intenção descreve o assunto da conversa. Medo, Alegria, Raiva, Tristeza, Nojinho e Ansiedade são vozes do chatbot.

**Medo** tem um modelo treinado e pronto para executar após a instalação. As outras cinco emoções já têm respostas, sinais de recuperação e critérios de validação. Cada responsável segue o [guia de treino](docs/treinamento.md).

## Executar no Windows

Instale Python 3.12 de 64 bits. Se o ambiente virtual já existir, use a partir do segundo comando. [Downloads do Python](https://www.python.org/downloads/)

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe validar_dados.py
.\.venv\Scripts\python.exe chatbot.py --emocao medo --debug
~~~

Em macOS ou Linux, crie o ambiente com `python3.12 -m venv .venv` e use `.venv/bin/python` nos demais comandos.

Digite `Estou com receio da prova de amanhã.` e depois `E depois?`. A segunda resposta retoma o assunto e sugere o próximo passo. Use `chatbot.py --emocao medo --sessao nova` para salvar a conversa entre execuções e `--sessao <UUID>` para retomá-la.

## API e memória

Inicie `.\.venv\Scripts\python.exe servidor.py`. A API atende em `http://127.0.0.1:5000` e carrega as emoções treinadas na inicialização.

| Rota | Operação |
| --- | --- |
| `GET /api/emocoes` | Estado e disponibilidade das seis emoções. |
| `POST /api/sessoes` | Cria uma sessão persistente e devolve `sessao_id`, com HTTP 201. |
| `POST /api/pensamento/emocao/<emocao>` | Responde por uma emoção. HTTP 503 indica que o treino está pendente. |
| `POST /api/pensamento` | Retorna seis perspectivas e marca `parcial` quando uma está indisponível. |
| `DELETE /api/sessoes/<sessao_id>` | Apaga a sessão e seu conteúdo, com HTTP 204. |

~~~powershell
$api = 'http://127.0.0.1:5000/api'
$sessao = (Invoke-RestMethod "$api/sessoes" -Method Post).sessao_id
foreach ($mensagem in @('Estou com receio da prova de amanhã.', 'E depois?')) {
    $json = @{ pensamento = $mensagem; sessao_id = $sessao } | ConvertTo-Json
    Invoke-RestMethod "$api/pensamento/emocao/medo" -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($json))
}
Invoke-RestMethod "$api/sessoes/$sessao" -Method Delete
~~~

O corpo aceita `pensamento` de até 2.000 caracteres, `sessao_id` e uma lista opcional `contexto` com itens `{"papel":"user","texto":"..."}` ou `assistant`. Sem UUID, a requisição é avulsa. O SQLite mantém até seis turnos, com 600 caracteres por turno e 2.400 no total, por par sessão e emoção. O banco padrão é `var/memoria.sqlite3` e `DIVERTIA_MEMORIA_DB` permite escolher outro caminho. A exclusão é explícita. Trate o UUID como dado privado e use falas fictícias na demonstração.

As respostas trazem `tag`, `confianca` e `tipo_resposta`. Uma recuperação pode informar `cenario` e `similaridade`. Uma continuação indica `contexto_usado`. Mensagens que acionam a regra lexical de risco recebem um encaminhamento fixo antes da classificação e ficam fora do histórico. A regra cobre um conjunto limitado de expressões explícitas.

## Arquitetura e dados

1. Flask valida a entrada. O terminal usa o mesmo fluxo. Quando uma pergunta curta pede continuação, o núcleo recupera o último assunto da sessão e emoção.
2. TF-IDF representa palavras e partes de palavras. A regressão logística decide entre três intenções de conteúdo e três de serviço. A validação define regularização e limiar de confiança.
3. A recuperação mede similaridade dentro da intenção aceita. Cada emoção tem sinais, respostas e continuações próprios. Com baixa similaridade, o chatbot usa a resposta geral do assunto. Com baixa confiança ou sem contexto para continuar, pede esclarecimento.
4. A avaliação compara a classificação com Multinomial Naive Bayes. A mesma partição reservada vale para as seis emoções e o teste de diálogo mede o fluxo real com SQLite.

O corpus tem **326 entradas**. São 220 de treino, 51 de validação e 55 de teste. Inclui 125 frases de exemplo humanas do Tatoeba e 201 simulações identificadas, elaboradas com apoio de IA. Cada emoção tem 12 respostas específicas, seis gerais e três continuações. O [catálogo de fontes e licenças](dados/README.md) descreve a seleção e seus limites.

## Validar e consultar evidências

~~~powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe avaliar.py --emocao medo
~~~

Medo obteve **50/55** nas intenções reservadas, **macro-F1 0,912** ante **0,731** do baseline, e **10/11** nos turnos de diálogo. São medidas automáticas da versão de referência. Veja os [casos e resultados](avaliacao/resultados/medo), a [análise de erros](avaliacao/resultados/medo/analise.md), o [plano da A3](docs/plano-a3.md) e o [relatório técnico](docs/relatorio-tecnico.pdf).

O contrato aceita as chamadas existentes do React. Para usar a memória persistente na interface visual, mantenha o UUID da sessão e envie-o junto ao pensamento. O terminal já demonstra o requisito de conversação do enunciado.
