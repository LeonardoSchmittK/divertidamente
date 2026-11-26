# Relatório de implementação e auditoria A3

- **Projeto:** DivertIA
- **Repositório:** `divertimente`
- **Branch:** `base-para-treinamento`
- **Data:** 25 de novembro de 2026

## Resumo

O projeto implementa a estrutura de um chatbot que recebe uma mensagem e produz seis respostas independentes, uma por emoção: Alegria, Raiva, Tristeza, Medo, Nojinho e Ansiedade. O classificador identifica a intenção de conteúdo; não identifica o estado emocional real da pessoa.

O backend e o avaliador estão implementados, mas o produto não está pronto para treino ou demonstração ponta a ponta. As bases anteriores foram escritas para o projeto, não têm origem real verificável e estão fora dos caminhos ativos. O manifesto bloqueia treino, avaliação e carregamento de modelos até a aprovação de fontes válidas. Nenhuma métrica de modelo foi produzida.

O projeto está na branch local `base-para-treinamento`. O frontend foi mantido sem alterações. Nenhum conteúdo foi enviado ao repositório remoto.

## Escopo e condições

A proposta recebida foi um chatbot em português para estudantes, com respostas de seis perspectivas emocionais a situações de estudo e trabalho, relacionamentos e decisões. Ansiedade integra obrigatoriamente as seis emoções. A autorização do professor para uma equipe de seis pessoas foi informada; o comprovante escrito e uma lista reconciliada dos integrantes não estão nos arquivos de referência.

A implementação foi conduzida sob estas condições:

- manter o trabalho na branch `base-para-treinamento`;
- trabalhar localmente e não publicar sem autorização explícita;
- manter o frontend existente e registrar as mudanças pequenas necessárias à integração;
- não usar dados sintéticos como fonte de treino ou avaliação;
- manter a técnica própria de IA, sem serviço externo de geração.

O exemplo “tenho uma prova amanhã” representa seis respostas estilizadas à mesma situação. A intenção classificada descreve o assunto da mensagem; não representa diagnóstico nem leitura da emoção do usuário. Cada modelo classifica separadamente, então as intenções atribuídas podem divergir.

## Implementação

| Área | Implementação | Motivo |
|---|---|---|
| API (`servidor.py`) | Flask com rotas de estado, resposta por emoção e resposta agregada. Entradas são validadas; erros ficam isolados por emoção. | Permitir integração gradual dos seis modelos e informar disponibilidade à interface. |
| Fluxo (`nucleo_chatbot.py`) | Normalização da mensagem e do contexto, encaminhamento lexical de crise, classificação, geração, fallback e filtro de saída. | Manter o contrato de entrada previsível e oferecer fallback quando o modelo ou a saída falham. |
| Classificador (`modelo_emocao.py`, `preprocessamento.py`) | Bag of Words + MLP por emoção, com validação de classes, metadados e limiar de fallback. | Implementar um classificador próprio, reprodutível e inspecionável. |
| Gerador (`gerador_lstm.py`) | LSTM condicionado à intenção, com validação de comprimento e repetição e fallback cadastrado. | Gerar respostas para as intenções de conteúdo sem depender de LLM externo. |
| Avaliação (`avaliar.py`) | Métricas de classificação e comparação com Multinomial Naive Bayes + BoW. | Comparar uma alternativa técnica no mesmo conjunto de dados. |
| Dados (`validar_dados.py`, `emocoes/origem_dos_dados.json`) | Exigência de origem, licença, autorização e registro por arquivo; bloqueio de execução sem fontes aprovadas. | Impedir que amostras sem proveniência sejam tratadas como evidência. |
| Segurança | Regra lexical encaminha declarações explícitas identificadas para SAMU 192, UPA/pronto-socorro, pessoa de confiança e CVV 188. | Dar acesso rápido a recursos humanos antes da classificação. |
| Histórico de dados | 12 arquivos distribuídos entre as seis emoções e 30 casos antigos foram movidos para `dados_legados_sinteticos/`. As ampliações artificiais do gerador foram removidas. | Preservar rastreabilidade histórica sem usar esses textos no treino nem no teste. |
| Documentação | README, plano e relatório foram organizados em `docs/` com nomes descritivos; arquivos de referência da A3 também estão em `docs/referencias/`. | Separar instruções operacionais, plano de conclusão, auditoria e material recebido. |

As respostas do gerador e do fallback dependem de dados reais aprovados e de revisão humana. O código estar disponível não comprova qualidade de modelo.

## Dados e proveniência

As fontes são requisito bloqueador. Os arquivos anteriores continham padrões de intenção, pares de mensagem/resposta e casos de avaliação redigidos para completar a estrutura do protótipo. Não há registro que comprove origem em mensagens reais nem permissão para uso e redistribuição. Eles foram arquivados, não reaproveitados como exemplos.

Foram avaliadas três fontes candidatas:

| Fonte | Cobertura | Decisão |
|---|---|---|
| [BRIGHTER](https://huggingface.co/datasets/brighter-dataset/BRIGHTER-emotion-categories) | Corpus rotulado por emoção e licença CC BY 4.0. Não cobre Ansiedade nem pares de resposta para o domínio do projeto. | Não atende ao conjunto completo de classificadores e ao LSTM. |
| [MAIA-DQE](https://aclanthology.org/2023.gem-1.pdf) | Diálogos de atendimento, rótulo de ansiedade e uma parcela pequena em português brasileiro. Respostas de agente em inglês. | Escopo linguístico e de domínio limitado; CC BY-ND 4.0 e indicação de pesquisa não comprovam permissão para transformação e redistribuição pretendidas. |
| [Portuguese Emotion Recognition — Weak Supervision](https://github.com/diogocortiz/PortugueseEmotionRecognitionWeakSupervision) | Publicações em português com rótulos de emoção. | O repositório fornece identificadores, não texto redistribuível; não oferece respostas conversacionais nem cobre as seis emoções e as intenções do projeto. |

Nenhuma fonte foi aprovada. O manifesto está bloqueado, e `python validar_dados.py`, `python treinar.py ...` e `python avaliar.py ...` terminam com erro até existirem dados reais rastreáveis e autorizados. Os 30 casos antigos não atendem ao mínimo de 20 casos reais independentes.

## Estado por requisito

| Requisito | Estado | Evidência e pendência |
|---|---|---|
| R1 — Conversação | Parcial | API individual e agregada implementada. O backend aceita até seis turnos, mas o React não envia o histórico e o LSTM não tem exemplos contextuais de treino. |
| R2 — Domínio e dados | Bloqueado | Intenções de conteúdo definidas. Nenhuma fonte real foi aprovada para as seis emoções, o domínio, as respostas e o conjunto de avaliação. |
| R3 — IA própria | Código implementado | BoW + MLP e LSTM são próprios; baseline Naive Bayes está disponível. Treino e comparação com dados reais não foram executados. |
| R4 — Fluxo e fallback | Código implementado; integração pendente | Validação, falhas parciais, fallback, filtro e encaminhamento estão no código. Flask e TensorFlow não estavam instalados para o teste ponta a ponta. O limiar padrão de 25% ainda precisa de calibração baseada em dados válidos. |
| R5 — Testes | Parcial | Há 20+ testes de software. Os casos de chatbot anteriores são sintéticos e foram arquivados; faltam pelo menos 20 casos reais e resultados obtidos. |
| R6 — Métricas | Código implementado | O avaliador calcula métricas e baseline. Não há resultados de modelo nem avaliação humana. |
| R7 — Execução e autoria | Parcial | Instruções e dependências registradas. Faltam teste ponta a ponta, pesos válidos, ambiente verificado, integrantes conciliados e comprovante da autorização para seis pessoas. |

## Limitações técnicas e acadêmicas

### Contexto e interface

O backend aceita `contexto` com até seis turnos e 2.400 caracteres, e mensagens com até 2.000 caracteres. O React mantém `historicoChat`, mas não o envia à API. O gerador aceita contexto na inferência, porém o corpus anterior não continha exemplos contextuais válidos. Assim, o chatbot não possui memória conversacional funcional na interface atual. A integração requer uma alteração pequena no payload do React e dados reais contextuais; a interface permaneceu sem alterações conforme a condição do projeto.

O React contém fatos pessoais estáticos na tela de apresentação, sem proveniência documentada. `base_conhecimento.json` foi removido da árvore atual, mas seu conteúdo permanece em commits históricos. A revisão da interface e do histórico está pendente.

### Classificação, geração e fallback

Os seis classificadores independentes podem atribuir intenções diferentes à mesma mensagem. O desenho segue a divisão por emoção do projeto, mas ainda falta uma justificativa técnica comparada com um classificador comum e seis geradores.

O corpus anterior tinha cerca de 21–37 pares por emoção; Medo também usava expansões artificiais. Esses volumes não sustentavam conclusões sobre qualidade do LSTM e foram arquivados. O filtro implementado rejeita saídas curtas ou repetitivas e usa resposta cadastrada; não avalia sozinho coerência, segurança nem adequação emocional. A taxa de acionamento só pode ser medida depois de treino e avaliação válidos.

O classificador usa 25% como limiar padrão quando a calibração não produz um valor válido. Com seis classes, a referência nominal uniforme é 16,7%, mas esse cálculo não calibra confiança. O limiar requer validação com mensagens reais fora do escopo e análise de falsos aceites e falsos fallbacks.

O encaminhamento de crise é baseado em palavras e expressões explícitas. Pode falhar em mensagens indiretas ou acionar fora de contexto; não é detector completo. A resposta de encaminhamento referencia [CVV 188](https://cvv.org.br/ligue-188-3/) e as [orientações do Ministério da Saúde](https://www.gov.br/saude/pt-br/assuntos/saude-de-a-a-z/s/suicidio-prevencao).

### Entrega acadêmica e equipe

O material de referência aponta entregas de demanda real, roteiro de investigação, fluxograma, comparação de técnica, relatório de pelo menos seis páginas e apresentação. Não foram localizadas entrevistas, dez perguntas validadas ou critérios de sucesso observáveis. Os resultados do classificador, revisão humana e três erros concretos ainda dependem dos dados e dos seis ciclos de avaliação.

O checkpoint apresenta divergências entre o cadastro da equipe e as atribuições por emoção. A equipe de seis foi informada como autorizada, mas a autorização escrita não está nos documentos recebidos. A entrega final requer a lista oficial de seis nomes, responsabilidades conciliadas e comprovante do professor.

## Verificações

Na auditoria local, Python 3.14.6 estava disponível; Flask, Flask-CORS, TensorFlow e `front/node_modules` não estavam instalados. A suíte contém 23 testes: 21 aprovados e dois grupos de integração não executados pela ausência dessas dependências. Nenhum treino, carregamento real de pesos ou teste React/API foi executado.

Quatro artefatos locais de pesos e vocabulário, sem configuração de treino, foram removidos. Eles dependiam dos dados arquivados e não eram carregados com o manifesto bloqueado. Uma varredura textual do estado versionado não encontrou credenciais aparentes. Ela não cobre credenciais em histórico ou segredos codificados de outra forma.

As versões estão declaradas em `requirements.txt` e `front/package.json`. TensorFlow está fixado no intervalo 2.22.x. A instalação e o build ainda precisam ser verificados no ambiente de entrega.

## Arquivos de documentação

- [README e execução](../README.md)
- [Plano de conclusão da A3](plano-a3.md)
- [Enunciado da A3](referencias/enunciado-a3.docx)
- [Checkpoint da equipe](referencias/checkpoint-equipe.docx)

O plano detalha os critérios de aceite, os seis comandos de treino e as ações restantes. A documentação descreve o estado verificado do repositório; não há resultados de modelo, pesos válidos ou aprovação de fontes a declarar.
