# Plano de conclusão A3 — DivertIA

## Escopo congelado

DivertIA recebe uma situação em português e apresenta seis respostas independentes: **Alegria, Raiva, Tristeza, Medo, Nojinho e Ansiedade**. A equipe de seis integrantes foi autorizada. O público são estudantes e pessoas interessadas em comparar perspectivas lúdicas sobre situações cotidianas.

As três categorias de conteúdo são `estudos_trabalho`, `relacionamentos` e `decisoes_mudancas`. `saudacao`, `despedida` e `nao_entendi` atendem às interações de serviço e ao fallback. A IA é implementada no próprio projeto como classificação BoW + MLP e geração seq2seq LSTM, com um conjunto de pesos separado para cada emoção.

## Estado da implementação

| Requisito A3 | Estado no repositório |
|---|---|
| Seis participantes e seis emoções | Seis emoções integradas; autorização de equipe de seis recebida. As evidências da autorização e da contribuição de cada integrante entram no relatório. |
| Problema, público e categorias | Escopo e público registrados no README; três categorias compartilhadas nos seis datasets. |
| Dados e origem | Seis datasets normalizados; manifesto registra método, ausência de corpus externo identificado e revisão humana pendente. |
| Mecanismo próprio de IA/PLN | Pré-processamento, BoW, MLP, treinamento, persistência e gerador LSTM implementados. |
| Contexto, fluxo e fallback | API valida entrada, aceita contexto opcional, aplica fallback e isola falhas por emoção. O frontend ainda não encaminha o histórico. |
| Execução | README traz pré-requisitos, comandos para backend, frontend, validação, treinamento e avaliação. |
| Casos de teste | 30 casos congelados com típicas, paráfrases, ambiguidades e itens fora do escopo; saídas obtidas aguardam os pesos novos. |
| Métricas | Avaliador grava acurácia, matriz de confusão, precisão, recall, macro-F1, fallback e tempo; avaliação textual humana fica em colunas próprias. |
| Relatório e apresentação | Não produzidos nesta etapa, pois resultados de treino ainda não existem. Permanecem como entregas documentais. |

Alegria, Raiva, Tristeza, Nojinho, Medo e Ansiedade usam a mesma taxonomia de seis tags. Cada conjunto tem no mínimo dez padrões por tag, pelo menos cinco conversas por categoria de conteúdo e respostas de fallback sem placeholders. `python validar_dados.py` confere o esquema, as duplicatas, a cobertura e a separação dos casos de avaliação.

## Treinamento individual

O comando por emoção treina o classificador e o gerador com a mesma semente e partição de validação. A calibração do limiar de fallback usa a validação do classificador; conversas inteiras são reservadas para validação do LSTM. Os resultados e pesos permanecem locais e são ignorados pelo Git.

| Responsável | Emoção | Comando de treino | Comando de avaliação |
|---|---|---|---|
| Integrante responsável | Alegria | `python treinar.py alegria 200 --seed 42` | `python avaliar.py --emocao alegria` |
| Integrante responsável | Raiva | `python treinar.py raiva 200 --seed 42` | `python avaliar.py --emocao raiva` |
| Integrante responsável | Tristeza | `python treinar.py tristeza 200 --seed 42` | `python avaliar.py --emocao tristeza` |
| Integrante responsável | Medo | `python treinar.py medo 200 --seed 42` | `python avaliar.py --emocao medo` |
| Integrante responsável | Nojinho | `python treinar.py nojinho 200 --seed 42` | `python avaliar.py --emocao nojinho` |
| Integrante responsável | Ansiedade | `python treinar.py ansiedade 200 --seed 42` | `python avaliar.py --emocao ansiedade` |

O comando `python treinar.py todas 200 --seed 42` executa os seis pipelines em sequência. Depois que os seis treinos terminarem, `python avaliar.py` gera `avaliacao/resultados/resultados_consolidados.csv` e `metricas_consolidadas.json`, além dos arquivos individuais por emoção.

### Verificação de cada resultado

1. Confirmar que o status do classificador e do gerador aparece como disponível em `GET /api/emocoes`.
2. Conferir o CSV de 30 casos para a emoção, incluindo intenção esperada/obtida, confiança, fallback, resposta, resultado e tempo.
3. Analisar falsos positivos e falsos fallbacks, com atenção às paráfrases, ambiguidades e entradas fora do escopo.
4. Aplicar `avaliacao/criterios_resposta.json` às respostas: pertinência, identidade emocional, utilidade e segurança, em escala de 1 a 5, com justificativa para notas extremas.
5. Registrar pelo menos três erros representativos no relatório com mensagem, saída, causa provável e ajuste efetuado.

Nenhuma acurácia ou qualidade textual é declarada antes dessas execuções. A rubrica do Medo exige cautela proporcional sem incentivar evitação automática; Ansiedade reconhece incerteza e sugere passos concretos sem diagnóstico ou catastrofização.

## Entregas documentais após o treino

### Relatório técnico

O relatório A3 tem pelo menos seis páginas efetivas e descreve a implementação e os resultados executados. A organização cobre:

1. Problema, justificativa, público e escopo do chatbot.
2. Requisitos atendidos, categorias, seis emoções e contrato de entrada e saída.
3. Origem, método, quantidade e limites dos dados; revisão humana e autoria.
4. Arquitetura React/Vite, Flask, preprocessamento BoW, MLP e gerador LSTM.
5. Treinamento, separação treino/validação, sementes, fallback e limitações.
6. Os 30 casos de avaliação, métricas consolidadas e rubrica textual.
7. Pelo menos três erros observados e os ajustes associados.
8. Contribuição verificável dos seis integrantes, evidência da autorização da equipe e referências/licenças dos assets.

Os resultados numéricos e textuais vêm dos arquivos produzidos pelo avaliador e da revisão humana; valores não treinados não entram como resultados. A origem dos dados de conversa e a revisão da equipe ficam explícitas, sem atribuir autoria ou licença externa que não esteja comprovada.

### Apresentação e demonstração

A demonstração percorre uma entrada típica, uma paráfrase e um fallback; exibe as seis reações, o estado de disponibilidade e os resultados consolidados. A apresentação resume o problema, a arquitetura, o método, as métricas, as limitações e os três erros analisados. O desafio ao vivo usa uma mensagem inédita dentro das três categorias.

## Integração frontend registrada

O frontend foi mantido sem alterações. As chamadas individuais existentes são compatíveis com o contrato atualizado: o campo `texto` continua presente e erros de modelo não treinado retornam uma mensagem por emoção.

Para ativar contexto no modo de chat, a alteração necessária é pequena: incluir no corpo do `fetch` um `contexto` com os últimos turnos de `historicoChat`, mapeados para `role` e `content`. Sem isso, o backend recebe cada mensagem sem histórico. A interface também mantém fatos de memória estáticos em `front/src/App.jsx`; eles não chegam ao servidor, e a descrição de sua origem ou caráter demonstrativo fica registrada no relatório.

## Marco de encerramento

Depois dos seis treinos e avaliações individuais, a conclusão depende da revisão conjunta dos resultados, da consolidação do relatório, do registro das contribuições e da demonstração. Os fluxos de backend, contexto opcional, dados, validação, treino e cálculo de métricas já estão preparados; não há feature de backend pendente para começar os treinamentos.
