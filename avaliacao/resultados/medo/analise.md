# Avaliação da referência Medo

O perfil parte de um risco plausível e devolve uma ação proporcional. O Codex treinou e avaliou o modelo de referência a pedido de davidcrech, responsável por Medo. As observações qualitativas abaixo resultam de inspeção das saídas pelo Codex. A planilha de revisão humana está disponível para registrar contribuições reais.

## Resultados

| Medida | Referência Medo | Multinomial Naive Bayes |
| --- | ---: | ---: |
| Classificação no teste reservado | 50/55 (90,9%) | 40/55 (72,7%) |
| Macro-F1 das seis classes | 0,912 | 0,731 |
| Recall em ambiguidade e fora do escopo | 9/10 (90%) | Ver métricas por classe |
| Diálogo na API | 10/11 | Avaliado apenas na classificação |

A grade de validação escolheu `C=32` e limiar de aceitação `0,25`. A validação obteve macro-F1 de 0,804 em 51 entradas. Houve 19 recuperações específicas no teste reservado. A latência de inferência local aparece em [metricas.json](metricas.json). Ela inclui a decisão e a recuperação no núcleo, sem o tempo de transporte HTTP.

Os [55 casos de classificação](casos.csv) e os [11 turnos](dialogos.csv) registram entradas, expectativas, saídas e decisão. A acurácia aponta o rótulo, enquanto a adequação do texto depende da leitura da resposta. O identificador de cada frase pública leva ao crédito no [corpus](../../../dados/intencoes.json).

## Continuação observada

O Medo classificou “Estou com receio da prova de amanhã” como estudos e trabalho, recuperou o cenário `prova` e sugeriu conferir o conteúdo e resolver duas questões. Ao receber “E depois?” na mesma sessão, retomou o assunto e sugeriu escolher um ajuste de menor risco se o plano falhasse. Em outra sessão, “E depois?” pediu esclarecimento. Depois de o assunto mudar para uma discussão com uma amiga, a continuação passou a sugerir uma pausa e um momento para retomar a conversa.

## Falhas observadas

| Caso | O que aconteceu | Hipótese de causa e melhoria |
| --- | --- | --- |
| `tatoeba-7590858` | “Será que eu vou passar na prova?” saiu como decisão e mudança. A resposta falou de testar uma escolha, sem ajudar a preparar a prova. | Uma formulação de incerteza pode pesar mais que o assunto. Incluir novas perguntas de desenvolvimento sobre resultado de prova e medir a confusão com a classe de decisões. |
| `tatoeba-9015650` | “Meu irmão e eu não nos damos bem” saiu como estudos e trabalho. A resposta ignorou o conflito familiar. | A construção coloquial indica conflito sem os verbos mais reconhecíveis de discussão. Ampliar exemplos novos de relações familiares formulados indiretamente. |
| `autoral-informal_minima-1` | “Salve!” acionou fallback com confiança zero. | A palavra isolada ficou sem evidência no vocabulário. Criar um novo grupo de desenvolvimento para saudações informais curtas e comparar com termos igualmente curtos fora do escopo. |
| `reformulacao_prova/1` | A referência a um exame da faculdade saiu como decisão e mudança. | A recuperação procura cenários dentro da categoria aceita, então não consegue reverter uma classificação de tema incorreta. Testar novas expressões de avaliação acadêmica e comparar precisão antes de ajustar o vocabulário. |

Os casos reservados permanecem congelados. O desempenho reflete este corpus e esta taxonomia. As frases do Tatoeba têm concentração de autoria e as entradas simuladas não substituem uma avaliação com o público-alvo.
