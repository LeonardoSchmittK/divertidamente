# DivertIA e a entrega da A3

O DivertIA é um chatbot de entretenimento em português para o público jovem. A pessoa conta algo que aconteceu e assiste à versão dramatizada do episódio por Alegria, Raiva, Tristeza, Nojinho, Medo e Ansiedade. Uma vitória num jogo pode render uma comemoração desproporcional da Alegria e um pedido de verificação do placar pelo Medo. A graça depende de as duas falas partirem do mesmo fato e soarem como personagens diferentes.

## Público, demandas e dez perguntas simuladas

A hipótese do projeto é que jovens gostam de transformar situações banais em pequenas cenas de comédia. O usuário escolhe o assunto ao contar o episódio. O sistema precisa reconhecer o gancho, dar espaço às seis vozes e, quando houver uma troca apropriada, tornar claro quem responde a quem. O escopo exclui adivinhar o estado emocional da pessoa, fazer diagnóstico e tomar decisões por ela.

O quadro reúne dez perguntas simuladas para o marco 1. São exemplos para especificar o produto. O teste usa entradas reservadas e resultados registrados separadamente.

| Situação de uso | Perguntas do público |
|---|---|
| Contar uma história da escola ou do trabalho | 1. Fui apresentar meu seminário e o primeiro slide era um meme. O que a turma das emoções diria? <br>2. Marcaram duas entregas para a mesma sexta. Quem entra em pânico primeiro? |
| Reencenar uma troca entre amigos | 3. Mandei um áudio no grupo errado. Como cada personagem reagiria? <br>4. Meu amigo sumiu na hora de dividir a conta. Vai ter discussão entre eles? |
| Dramatizar uma decisão ou mudança | 5. Recebi uma proposta em outra cidade. O que Alegria e Medo diriam um ao outro? <br>6. Vou trocar de curso. Qual dos seis já imaginou o primeiro dia inteiro? |
| Reagir a jogos, rolês e pequenos acontecimentos | 7. Ganhei a partida virando no último segundo. Como vocês comemoram? <br>8. Derrubei molho no tênis cinco minutos antes do rolê. Quem faz mais drama? <br>9. Pedi pizza com uma cobertura que ninguém esperava. O que o Nojinho tem a dizer? |
| Continuar a cena | 10. Depois de contar que perdi o jogo, posso perguntar “E depois?” e continuar no mesmo lance? |

## O que a A3 exige

| Critério (§10 do enunciado) | Pontos | Evidência para a defesa |
|---|---:|---|
| Problema, contexto e requisitos | 5 | Público jovem, proposta de entretenimento, demandas acima e limites. Distinguir a hipótese de público de uma pesquisa de campo. |
| Dados e preparação | 5 | Versão do corpus, fontes, permissões, distribuição por classe e separação entre treino, validação e teste. |
| Arquitetura e fundamentos de IA | 8 | Mostrar vetorização, classificação, limiar, recuperação e regra de montagem da cena. Comparar a técnica com Naive Bayes. |
| Protótipo funcional e autoria técnica | 9 | Executar uma cena, seguir uma fala até o código e mostrar em qual ponto o sistema pede contexto. |
| Testes, resultados e reflexão crítica | 6 | Apresentar 20+ perguntas com expectativa, saída e julgamento, as métricas e três falhas observadas com propostas de correção. |
| Relatório técnico | 4 | Entregar PDF ou DOCX com pelo menos seis páginas efetivas, referências, declaração de IA e contribuições verificáveis. |
| Apresentação e defesa | 3 | Demonstração em grupo, participação dos integrantes e resposta ao desafio inédito. |
| **Total** | **40** | O professor atribui a nota. |

| Requisito (§4) | Como demonstrar |
|---|---|
| R1. Conversação | Enviar uma história, ler a cena e perguntar “E depois?”. Repetir a pergunta curta numa sessão nova. O terminal atende ao requisito de interface utilizável. |
| R2. Domínio e conhecimento | Mostrar as quatro categorias de conteúdo, seus cenários e as seis bases de falas. A troca de personagem deve alterar a reação preservando o fato narrado. |
| R3. IA própria | Seguir uma frase da representação TF-IDF até a previsão da regressão logística e a busca dos sinais de um cenário. Mostrar como a equipe combina essas decisões com regras do roteiro. |
| R4. Fluxo completo | Demonstrar entrada, interpretação, resposta e cena. Uma pergunta sem gancho pede esclarecimento. Uma expressão de risco coberta pelas regras interrompe a encenação. |
| R5. Validação | Usar 20+ entradas inéditas típicas, reformuladas, ambíguas e fora do escopo. Preservar o texto obtido, inclusive nas falhas. Testar separadamente memória, ordem das reações e réplicas. |
| R6. Resultados | Calcular acurácia, macro-F1, matriz de confusão e taxa de fallback. Avaliar separadamente pertinência da reação, distinção das vozes e legibilidade da troca. |
| R7. Execução e autoria | Entregar código, instalação, dados autorizados, reprodução dos testes e contribuição demonstrável de cada integrante. Identificar a origem do classificador utilizado por cada voz. |

## Da mensagem à cena

~~~mermaid
flowchart TD
    A["Relato pelo terminal ou pela API"] --> B["Validar entrada e verificar regras prioritárias"]
    B -->|Risco explícito| C["Interromper a cena e encaminhar"]
    B -->|Relato comum| D["Retomar o assunto quando houver uma continuação"]
    D --> E["Classificar a intenção com regressão logística sobre TF-IDF"]
    E -->|Sem intenção reconhecida| F["Declaração compreensível recebe reação livre; pergunta obscura pede esclarecimento"]
    E -->|Conteúdo| G["Recuperar cenário e reação de cada personagem"]
    G --> H["Ordenar reações e até duas réplicas com destinatário e tempos de leitura"]
~~~

**Classificação.** O modelo distingue estudos e trabalho, relacionamentos, decisões e mudanças e cotidiano. Saudação, despedida e esclarecimento completam as sete classes. Palavras e fragmentos de palavras fornecem os atributos. A validação seleciona os parâmetros antes da avaliação no teste.

**Vozes.** As seis bases contêm falas próprias. A mesma intenção e o mesmo cenário podem produzir seis reações exageradas e incompatíveis entre si. O classificador identifica o assunto, e a busca restringe a escolha de falas. A alternativa anterior era um gerador LSTM. A recuperação torna viável controlar o tamanho da fala, seu gancho e o tom sem depender de um corpus volumoso de diálogos.

**Cena.** A via agregada preserva as respostas por personagem e acrescenta `cena`, com `gancho`, `eventos` e `duracao_ms`. Cada evento informa tipo, emoção, texto, início e duração. Nas réplicas, `alvo` identifica o personagem interpelado. A API devolve a cena de uma vez e o terminal usa os tempos para espaçar a leitura. Um encaminhamento de risco produz cena vazia.

**Reação livre.** Um relato compreensível que não se encaixe em cenário conhecido pode manter a intenção `nao_entendi` e receber `tipo_resposta: reacao_livre`. Uma pergunta obscura ou factual sem contexto pode pedir esclarecimento. Verificar o tipo de saída além do rótulo é essencial para avaliar essas duas situações.

**Treino e demonstração.** Medo é o modelo de referência entregue. Em `modo_modelo: treinado`, a voz usa pesos próprios. Em `modo_modelo: base`, os pesos de referência identificam o assunto e a base da própria personagem fornece a fala. Isso permite apresentar a comédia de conjunto antes dos cinco treinos individuais. O [guia de treino](treinamento.md) orienta cada responsável a preparar, treinar e avaliar a sua versão.

**Memória.** A sessão mantém uma janela recente em SQLite por emoção. Testar uma continuação depois de uma vitória, uma mudança de assunto para comida e a retomada após reiniciar o processo. Comparar também o resultado de “E depois?” numa sessão nova para mostrar o efeito da memória.

## Dados e revisão

O enunciado (§§3 e 6) admite cenários, bases e perguntas simulados quando coerentes e documentados. A fonte pública é o Tatoeba, com identificação e atribuição por frase. Os demais exemplos foram elaborados para o projeto com apoio de IA. A partição por família de exemplos reduz a chance de uma reformulação próxima cair tanto no treino quanto no teste. O corpus, a licença e as versões das fontes podem ser conferidos no [catálogo](../dados/fontes.json) e na [documentação dos dados](../dados/README.md).

A resposta deve usar um detalhe do acontecimento, permitir reconhecer a voz e manter a brincadeira compreensível. Na revisão de uma cena, ler as falas em ordem, observar se a réplica faz sentido depois de sua destinatária e se há tempo de leitura. Uma fala tecnicamente bem classificada ainda pode ser repetitiva ou sem graça. Registrar quem leu, qual cena viu e sua justificativa. O julgamento do público depende dessa escuta.

## Defesa em oito minutos

| Tempo | Ação |
|---|---|
| 0:00–0:45 | Apresentar o público e contar uma situação de jogo. Mostrar primeiro a experiência pretendida: seis personagens que fazem drama em cima do mesmo acontecimento. |
| 0:45–2:00 | Executar a cena agregada. Ler duas reações contrastantes e uma réplica quando estiver presente. Apontar a quem ela se dirige e como se lê a ordem. |
| 2:00–3:00 | Mostrar o fluxo da consulta, a intenção, o cenário e qual peso foi usado pelas vozes. Comparar com “E depois?” na mesma sessão e numa nova. |
| 3:00–4:15 | Abrir a avaliação da referência. Comparar regressão logística e Naive Bayes no mesmo teste. Ler um erro real e o efeito dele na cena. |
| 4:15–5:00 | Cada responsável identifica sua contribuição ou a evidencia durante as perguntas. Explicar quais avaliações são automáticas e onde está o registro de revisão humana. |
| 5:00–8:00 | Aceitar a pergunta inédita do professor. Se uma fala cair no cenário errado, localizar a primeira decisão incorreta e descrever como testar a correção. |

## Entrega acadêmica

O professor autorizou uma equipe de seis, conforme informado pelo grupo. Para entrega nominal, a equipe precisa conciliar os nomes e a turma, associar cada pessoa a uma contribuição que efetivamente fez e registrar a leitura humana das respostas. As seis falas da demonstração, por si, não comprovam seis treinos distintos.

O [relatório](relatorio-tecnico.pdf) reúne o experimento e a análise. O [manuscrito](relatorio-implementacao.md) contém o texto editável. Depois de treinar e avaliar outra emoção, instalar a dependência opcional com `python -m pip install reportlab` e emitir sua versão com `python docs/gerar_relatorio.py --emocao alegria --saida docs/relatorio-alegria.pdf`. O comando sem argumentos gera a referência de Medo.

O [enunciado](referencias/enunciado-a3.docx) define 20+ testes, três falhas analisadas e seis páginas efetivas de relatório, excluindo capa, sumário, referências, anexos, telas isoladas, listagens extensas e páginas em branco. A aula de 23 slides trata de contexto e partições nos slides 6–7 e de validação nos slides 18–20. O [checkpoint da equipe](referencias/checkpoint-equipe.docx) é diagnóstico e a cópia recebida em Downloads é o formulário em branco. Os cinco desafios do checkpoint são três entradas de intenções distintas, uma reformulação e uma pergunta ambígua ou fora do escopo.
