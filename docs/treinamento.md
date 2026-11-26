# Treinamento individual das emoções

Medo é a referência e já está treinado. Os outros cinco integrantes usam este roteiro para preparar, treinar e validar **somente a própria emoção**. O exemplo usa Alegria.

| Voz | Identificador | O que aparece na reação |
| --- | --- | --- |
| Alegria | `alegria` | Comemoração exagerada e energia de grande final. |
| Raiva | `raiva` | Indignação teatral com a situação. |
| Tristeza | `tristeza` | Melancolia dramática por pequenos acontecimentos. |
| Nojinho | `nojinho` | Crítica exagerada ao absurdo, ao gosto ou ao estilo. |
| Ansiedade | `ansiedade` | Uma sequência acelerada de possibilidades e detalhes. |
| Medo | `medo` | Alarme imediato e susto de desenho. Referência de davidcrech. |

## 1. Preparar a base pronta

Se esta é sua primeira cópia do repositório, clone a branch da entrega.

~~~powershell
git clone --branch base-para-treinamento https://github.com/davidcrech/BASE-A3-IA.git
Set-Location BASE-A3-IA
~~~

Se já tem uma cópia, atualize `base-para-treinamento` antes de editar. No Windows, crie o ambiente com Python 3.12. Se `.venv` já existir, pule o primeiro comando abaixo.

~~~powershell
py -3.12 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt
& $python validar_dados.py
$emocao = 'alegria'
~~~

Rode `& $python chatbot.py --emocao $emocao --debug` para experimentar sua voz. Antes do treino ela aparece como `base`.

## 2. Revisar as falas da sua voz

Abra `emocoes/alegria/dados_respostas.json` com a perspectiva que ficou com você. A base está preenchida. Quando encontrar algo que queira melhorar, edite o arquivo da sua emoção em UTF-8.

| Campo | Como usar |
| --- | --- |
| `por_intencao` | Reações gerais para cada assunto e falas de saudação, despedida e falta de contexto. |
| `por_cenario` | Uma fala específica para cada um dos 19 cenários. |
| `sinais_por_cenario` | Maneiras de o público mencionar aquele acontecimento. |
| `por_continuacao` | Falas para dar continuidade ao assunto quando o usuário disser “E depois?” ou “Contem mais!”. |

Falas curtas e reconhecíveis são melhores para a cena. Escreva a reação do personagem à situação. Um susto pode virar sirene de desenho. Uma vitória pode virar desfile. Preserve o respeito às pessoas e evite citar personagens ou falas de outras obras. Consulte a [base de Medo](../emocoes/medo/dados_respostas.json), os [cenários](../dados/cenarios.json) e os [critérios de revisão](../avaliacao/criterios_resposta.json).

A equipe compartilha as partições de treino, validação e teste. Mantenha as frases reservadas e os gabaritos das cenas congelados ao experimentar melhorias.

## 3. Treinar sua emoção

~~~powershell
& $python validar_dados.py
& $python treinar.py $emocao --seed 42
& $python avaliar.py --emocao $emocao
& $python chatbot.py --emocao $emocao --debug
~~~

O treino grava `emocoes/alegria/modelo.json`. O terminal passa a exibir `treinado` para essa voz. Se a API estiver aberta, reinicie o servidor e consulte `GET /api/emocoes`. As vozes com a mesma partição de treino reproduzem o classificador de assuntos. O índice de busca usa os sinais da sua emoção. As falas dão humor e personalidade à reação.

## 4. Validar sua voz e assistir a uma cena

Reproduza uma cena completa com `& $python chatbot.py --ritmo normal`. Use **Ganhei a partida no último segundo!** e depois **Contem mais!**. Veja se sua voz fica reconhecível, se as réplicas respondem de fato à fala anterior e se dá tempo de acompanhar.

Você encontrará os resultados em `avaliacao/resultados/alegria/`.

- `casos.csv` mostra as 66 entradas reservadas, rótulos e falas obtidas.
- `dialogos.csv` mostra a continuidade, o fallback e os demais casos da sua voz.
- `cenas.csv` mede a cena coletiva, com quantidade de reações, réplicas e tempo. `cenas.json` guarda as sequências completas.
- `metricas.json` reúne acurácia, macro-F1, matriz de confusão e comparação com Naive Bayes.
- `revisao.csv` é a sua leitura humana. Registre nome e notas de 1 a 5 em pertinência, identidade emocional, entretenimento e respeito. Dê exemplos para notas 1, 2 e 5. Se repetir a avaliação durante ajustes, use `--saida var/nova-avaliacao` para preservar os registros anteriores.

Como meta inicial da equipe, compare seu resultado com a [referência de Medo](../avaliacao/resultados/medo/analise.md). Confirme as seis falas, a réplica encadeada em uma vitória, o pedido de contexto quando falta assunto e a continuidade na mesma sessão. Anote qualquer fala que pareça genérica, lenta ou desrespeitosa.

## 5. Entregar o que você fez

Crie `avaliacao/resultados/alegria/analise.md` com seu nome, os ajustes que realmente fez, um exemplo de reação que funciona, um problema encontrado e como você o investigaria. Guarde uma cena que consiga demonstrar.

~~~powershell
git status --short
git add -- emocoes/alegria/dados_respostas.json emocoes/alegria/modelo.json avaliacao/resultados/alegria
git diff --cached --stat
git commit -m "treino: valida a perspectiva alegria"
~~~

A equipe atualiza o [manuscrito](relatorio-implementacao.md) com a turma e as contribuições de fato registradas. Para regenerar o PDF, use `& $python -m pip install reportlab` e `& $python docs/gerar_relatorio.py --emocao medo`. Na defesa, cada pessoa mostra sua voz em uma cena e explica o critério que usou para avaliar a reação.
