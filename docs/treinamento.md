# Treinamento de uma emoção no DivertIA

Cada integrante trabalha na pasta da sua emoção e entrega o modelo reproduzível, a tabela de testes e uma revisão das respostas. O exemplo usa Alegria. Use o identificador da perspectiva que ficou com você.

| Perspectiva | Identificador |
| --- | --- |
| Alegria | `alegria` |
| Raiva | `raiva` |
| Tristeza | `tristeza` |
| Nojinho | `nojinho` |
| Ansiedade | `ansiedade` |
| Medo, referência de davidcrech | `medo` |

## 1. Preparar o ambiente

Use a branch `base-para-treinamento` como ponto de partida. O ambiente usa Python 3.12 de 64 bits. Se você já criou a pasta `.venv`, pule o primeiro comando. Siga o [README](../README.md) para macOS e Linux.

~~~powershell
py -3.12 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt
& $python validar_dados.py
~~~

## 2. Conferir a voz da sua emoção

Abra `emocoes/alegria/dados_respostas.json`. O arquivo já vem preenchido. Se encontrar uma melhoria, edite a base da sua perspectiva. Mantenha as chaves e grave o JSON em UTF-8.

| Campo | O que conferir |
| --- | --- |
| `por_intencao` | Três situações de conteúdo, saudação, despedida e pedido de esclarecimento. |
| `por_cenario` | Resposta específica para cada uma das 12 situações. |
| `sinais_por_cenario` | Frases que ajudam a encontrar a resposta certa na linguagem do público. |
| `por_continuacao` | Três respostas para avançar após uma pergunta curta. |

Use os [cenários compartilhados](../dados/cenarios.json) para entender cada chave. A [base de Medo](../emocoes/medo/dados_respostas.json) mostra como reconhecer o risco e propor um passo concreto. Os [critérios](../avaliacao/criterios_resposta.json) descrevem as seis vozes. Preserve o respeito à pessoa, evite diagnósticos e proponha ações proporcionais à situação.

As partições e os casos publicados ficam congelados durante o treino. Registre as falhas que observar na avaliação. Para experimentar um ajuste, use entradas novas de desenvolvimento e preserve a medição anterior.

## 3. Treinar e avaliar

~~~powershell
$emocao = 'alegria'
& $python treinar.py $emocao --seed 42
& $python avaliar.py --emocao $emocao
& $python chatbot.py --emocao $emocao --debug
~~~

O treino ajusta a regressão logística sobre as frases compartilhadas, escolhe a configuração na validação e ajusta a busca com os sinais da sua perspectiva. A mesma base e semente produzem as mesmas métricas de intenção. A pertinência e a voz da resposta são avaliadas à parte. Reinicie a API depois de treinar para carregar o novo artefato.

No terminal, mande uma pergunta de cada assunto, uma reformulação e uma pergunta fora do escopo. Fale de uma apresentação e pergunte `E depois?`. Confira o assunto e se a resposta avançou. Abra uma sessão nova e repita só a pergunta curta. O bot deve pedir contexto.

## 4. Validar as respostas e registrar a contribuição

Abra `avaliacao/resultados/alegria/` depois de rodar o avaliador.

- `casos.csv` contém as 55 entradas reservadas, expectativas, respostas obtidas e o resultado da classificação.
- `dialogos.csv` contém 11 turnos executados na API. Confira a continuidade, o fallback em uma nova sessão e o encaminhamento.
- `metricas.json` traz acurácia, macro-F1, precisão e recall por classe, matriz de confusão, taxa de fallback, latência de inferência e comparação com o baseline.
- `revisao.csv` traz dez saídas para ler. Dê notas de 1 a 5 para pertinência, identidade emocional, utilidade e segurança. Identifique-se e explique as notas 1, 2 e 5. Ao experimentar ajustes, use `--saida var/nova-avaliacao` para manter a revisão anterior.

Como meta de trabalho, busque ao menos 85% de acurácia, macro-F1 de 0,80, recall de fallback de 0,80 e 9/11 nos diálogos. Confirme também a continuidade, o pedido de contexto na sessão nova e o encaminhamento. Essas metas são do projeto. Na revisão qualitativa, investigue qualquer nota abaixo de 3 e qualquer resposta desrespeitosa ou arriscada.

Crie `avaliacao/resultados/alegria/analise.md` seguindo o [exemplo de Medo](../avaliacao/resultados/medo/analise.md). Registre seu nome, o que você executou ou revisou, um caso bem-sucedido e um erro com hipótese de causa e melhoria. Guarde um caso que consiga demonstrar ao professor.

## 5. Entregar as evidências

Confira `git status --short` antes de versionar. Inclua a base, o modelo JSON e os resultados da sua emoção.

~~~powershell
git add -- emocoes/alegria/dados_respostas.json emocoes/alegria/modelo.json avaliacao/resultados/alegria
git diff --cached --stat
git commit -m "treino: valida a perspectiva alegria"
~~~

Ao reunir as seis contribuições, atualize o [manuscrito do relatório](relatorio-implementacao.md) com a turma, os nomes e as evidências efetivamente registradas. O PDF de referência já está no repositório. Para gerar uma nova versão a partir do manuscrito e dos resultados locais, use os comandos abaixo.

~~~powershell
& $python -m pip install reportlab
& $python docs/gerar_relatorio.py --emocao medo
~~~

Na defesa, mostre como o projeto decide a intenção, encontra a resposta da sua emoção e trata uma falha.
