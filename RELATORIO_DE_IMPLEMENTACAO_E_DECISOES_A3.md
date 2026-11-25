# Relatório de implementação e decisões do projeto A3

**Projeto:** DivertIA

**Repositório:** `divertimente`

**Branch local:** `base-para-treinamento`

**Data deste registro:** 25 de novembro de 2026

## 1. Síntese e reauditoria de 25/11/2026

A revisão atual corrige uma conclusão anterior deste relatório: o projeto **não está pronto para os seis treinos**. Os padrões, conversas e casos de avaliação disponíveis foram elaborados para o projeto e não têm origem real verificável. Eles foram movidos para `dados_legados_sinteticos/`, retirados dos caminhos ativos e bloqueados pelos validadores. Nenhuma fonte real avaliada cobre integralmente português brasileiro, as três intenções, os pares conversacionais e as seis emoções, incluindo Ansiedade. Não foram inventados dados substitutos. Portanto, aquisição e curadoria de dados reais tornaram-se pré-requisito antes do treino de qualquer emoção.

O backend possui seis rotas/modelos previstos, fluxo individual e agregado, isolamento de falhas, limite de entrada, contexto opcional, filtro de saída LSTM, baseline Naive Bayes, rejeição por proveniência e regra lexical de encaminhamento. Esses elementos foram verificados no código e em testes unitários. O smoke test de API/React e o treino real ainda não foram executados: o ambiente atual não tem Flask, Flask-CORS, TensorFlow ou `node_modules`. Nenhuma métrica de modelo é válida ou declarada.

O React não envia `historicoChat` como `contexto`, e o LSTM não possui exemplos contextuais de treino. A experiência atual não tem memória conversacional funcional. O frontend foi mantido por instrução anterior; o plano registra a mudança pequena necessária e os fatos pessoais estáticos existentes na tela orbital.

As instruções de trabalho seguem vigentes: seis emoções com Ansiedade, equipe de seis informada como autorizada, branch local `base-para-treinamento`, frontend mantido e nenhuma publicação remota sem autorização explícita. O enunciado padrão limita a equipe a quatro; a evidência escrita da exceção precisa acompanhar a entrega. O checkpoint contém divergência entre cadastro de cinco pessoas e seis atribuições nominais.

As anotações das seções seguintes registram o trabalho e as decisões anteriores. Quando contradisserem esta reauditoria — em especial qualquer trecho que afirme que dados e treino estão prontos — prevalece o estado descrito aqui e na tabela R1–R7 atualizada.

As alterações anteriores foram feitas localmente na branch `base-para-treinamento`; commits de referência: `dd2b823`, `61fd23a` e `9d92063`. As alterações desta auditoria continuam locais. Não foi feito `push`, publicação de release ou alteração no GitHub.

## 2. Contexto recebido e interpretação do pedido

O pedido inicial foi avaliar o projeto disponível no repositório em relação ao enunciado A3, refazer o README e preparar um plano de execução. Em seguida, foi solicitado que o README fosse reduzido e escrito em voz impessoal, sem instruções editoriais como “deve ser debatido” ou afirmações em primeira pessoa. A orientação posterior ampliou o escopo: trabalhar em uma branch separada e deixar implementado o que fosse necessário para que restassem principalmente a documentação, o relatório e o treinamento individual das emoções.

As condições que orientaram a implementação foram:

- considerar seis emoções, com Ansiedade obrigatória;
- considerar autorizada a equipe de seis integrantes, embora o enunciado padrão da A3 indique equipes de duas a quatro pessoas;
- trabalhar localmente na branch solicitada, `base-para-treinamento`;
- não publicar ou enviar commits ao repositório remoto sem autorização explícita;
- manter o frontend como está; se fosse necessária uma mudança pequena para integração, registrá-la sem aplicá-la;
- deixar para os integrantes o treinamento e a caracterização final de cada emoção.

A ideia foi interpretada como um chatbot que recebe uma situação em português e apresenta seis perspectivas emocionais independentes. Assim, em “tenho uma prova amanhã”, o sistema não tenta determinar qual emoção o usuário está sentindo. Cada pipeline identifica a intenção da mensagem e responde no estilo de sua emoção. Essa distinção evita apresentar o classificador de assunto como um detector clínico ou como leitura do estado emocional da pessoa.

O exemplo original do Medo (“e se você reprovar... melhor não ir”) foi tratado como uma descrição de tom a ser desenvolvido, não como uma saída obrigatória. A rubrica atual pede uma reação cautelosa e proporcional e rejeita catastrofização ou incentivo automático à evitação. A mesma lógica foi explicitada nas rubricas de Ansiedade, Raiva, Tristeza, Alegria e Nojinho para evitar diagnóstico, hostilidade, humilhação ou positividade que minimize a dificuldade.

O chatbot foi enquadrado como protótipo educacional e lúdico para estudantes e pessoas interessadas em comparar perspectivas sobre estudos e trabalho, relacionamentos e decisões ou mudanças. O material disponível não comprova pesquisa de mercado ou validação com usuários externos; por isso, o projeto não é descrito como solução de atendimento comercial já validada.

## 3. Requisitos consultados e diagnóstico inicial

Foram considerados o enunciado “A3 — Projeto Integrador de Inteligência Artificial”, o formulário preenchido “DOCUMENTOIA.docx” e o roteiro de checkpoint técnico. O enunciado define sete grupos de evidências para a avaliação de 40 pontos: problema e requisitos (5), dados e preparação (5), arquitetura e fundamentos de IA (8), protótipo e autoria técnica (9), testes e reflexão crítica (6), relatório (4) e apresentação/defesa (3).

O checkpoint de 11 de novembro registrava um frontend React, uma técnica própria baseada em tokenização, Bag of Words e MLP, um limiar de fallback de 25% e dados separados por emoção. Também apontava que a rastreabilidade dos dados, o fluxo/fallback e os resultados ainda estavam em andamento. Apesar de marcar sete dos dez itens como concluídos, o próprio registro dizia que apenas o setup havia sido feito e que cada integrante ainda precisava desenvolver sua emoção. Por isso, os itens foram tratados como concluídos apenas quando havia evidência atual em código, dados ou documentação, e não apenas por causa das marcações do formulário.

O checkpoint contém uma inconsistência de cadastro relevante para o relatório final: a identificação da equipe enumera cinco pessoas, enquanto a lista de responsáveis por emoção traz seis nomes e alguns nomes diferentes. A autorização posterior para seis integrantes resolve a condição de tamanho da equipe, mas não reconcilia esses registros. Os nomes oficiais, a responsabilidade final por emoção e as evidências individuais ainda precisam coincidir no relatório entregue à disciplina.

### Ponto de partida no repositório

O código já possuía uma interface React/Vite, servidor Flask, seis pastas de emoções, pré-processamento BoW, classificador e gerador LSTM. Portanto, o trabalho não começou do zero. A revisão encontrou lacunas de integração e comprovação: o endpoint agregado antigo devolvia erro para toda a chamada quando uma emoção não estava treinada; o status de disponibilidade não tinha uma rota GET ativa; a API não limitava de forma comum mensagem e contexto; a taxonomia de categorias variava entre os dados; os exemplos de dados e sua origem ainda estavam em evolução; e havia testes direcionados sobretudo ao Medo e ao gerador, sem um conjunto transversal de avaliação e métricas para as seis emoções.

O README anterior funcionava principalmente como checklist de etapas, com três intenções descritas como modos de perspectiva/debate, em vez de categorias de domínio que o classificador pudesse medir de forma compartilhada. O checkpoint marcava vários itens como concluídos, mas a própria seção de dados dizia que a origem e a preparação continuavam em andamento. Essa diferença motivou separar requisitos declarados, artefatos existentes e resultados ainda não produzidos.

## 4. Requisitos A3 e situação registrada

| Requisito | Implementação preparada | Condição ou evidência ainda pendente |
|---|---|---|
| R1 — Conversação | API individual/agregada, limites e contexto opcional implementados. | Parcial: React não envia o histórico; LSTM não foi treinado com exemplos contextuais; falta smoke test ponta a ponta. |
| R2 — Domínio, categorias e dados | Taxonomia comum e manifesto de proveniência existem; Ansiedade é uma das seis emoções. | Bloqueado: dados ativos e casos antigos eram sintéticos e foram arquivados. Nenhuma fonte real adequada foi aprovada; faltam dados licenciados, autoria/revisão, entrevistas ou evidência do problema de mercado e validação do público. |
| R3 — IA/PLN própria | BoW + MLP por emoção e LSTM são implementados; baseline Multinomial Naive Bayes + BoW foi acrescentado ao avaliador. | Código não equivale a evidência: treino e comparação estão bloqueados pela fonte de dados; faltam justificativa técnica, resultados, curva/hiperparâmetros e análise da alternativa descartada. |
| R4 — Fluxo completo e fallback | Código inclui validação, falhas isoladas, limite calibrável, filtro de saída e encaminhamento lexical para crise. | Implementação não verificada em execução completa: Flask e TensorFlow não estão instalados; o limiar de 25% segue provisório; regex de crise não cobre todos os casos; faltam testes de rota e interface. |
| R5 — Casos de teste | A infraestrutura de testes unitários e rubrica textual existe. | Os 30 casos anteriores eram sintéticos e foram arquivados; não há conjunto de avaliação válido ativo, resposta obtida, resultado nem registro dos três erros requeridos. |
| R6 — Métricas e reflexão | Avaliador produz matriz, acurácia, precisão, recall, macro-F1, cobertura/fallback, latência e comparação de baseline. | Cálculos ainda não executados em dados aprovados; faltam valores por emoção, filtro LSTM, avaliação humana e análise de pelo menos três erros. |
| R7 — Autoria e execução | README, plano, manifesto e testes atualizados; regra de equipe de seis considerada conforme orientação recebida. | Python atual é 3.14.6, mas Flask/TensorFlow não estão instalados; pesos locais de Medo são antigos e sem configuração válida; falta smoke test/build frontend, pacote de pesos reprodutível, atribuições de seis integrantes e evidência escrita da autorização. |

O enunciado também exige pelo menos dez perguntas no estudo do problema, 20 ou mais entradas de teste, apresentação/demonstração ao vivo e relatório com pelo menos seis páginas efetivas de conteúdo, sem capa, referências e anexos. Os 30 casos antigos não contam como conjunto válido porque foram criados para o projeto e estão arquivados. Ainda não há evidência de pesquisa de demanda, respostas obtidas, apresentação ou defesa.

## 5. Decisões de arquitetura e motivos

### Seis pipelines independentes

O desenho contém um classificador por emoção, para atribuir treino/revisão e gerar seis saídas. Essa separação é principalmente organizacional/pedagógica; não há necessidade técnica estabelecida para seis classificadores quando a tarefa de classificação de assunto é a mesma. Por serem independentes, os modelos podem atribuir intenções diferentes à mesma mensagem. O front atual mostra respostas por emoção, mas o relatório final precisa justificar essa escolha frente a uma classificação compartilhada e apresentar o tratamento da divergência. Ansiedade consta na lista central de seis emoções.

### Taxonomia comum

As seis bases foram alinhadas a uma taxonomia compartilhada: três categorias de conteúdo (`estudos_trabalho`, `relacionamentos`, `decisoes_mudancas`) e três intenções de serviço (`saudacao`, `despedida`, `nao_entendi`). Isso permite comparar as emoções sobre a mesma entrada sem alterar o objetivo do classificador para cada integrante. A taxonomia também dá ao projeto um recorte explícito e uma forma uniforme de medir intenção.

### Classificação e geração em etapas

O MLP classifica a intenção usando o vetor BoW. Para saudações, despedidas e falhas, são usadas respostas cadastradas; para as três intenções de conteúdo, o LSTM pode gerar a resposta no estilo da emoção. Se o gerador não estiver disponível ou falhar, há resposta cadastrada para manter o fluxo. Isso separa a decisão de domínio da formulação da reação e impede que o LSTM seja usado para responder a uma entrada já encaminhada ao fallback.

### Fallback, limites de entrada e contexto

O limiar de fallback é calibrado com a partição de validação do classificador. O valor padrão de 25% permanece provisório quando não há erros suficientes para calibrar; com seis classes, o acaso uniforme é 16,7%, então a calibração deve ser verificada em dados fora de escopo reais que não pertençam ao conjunto congelado. A mensagem tem limite de 2.000 caracteres; o contexto do backend aceita até seis turnos e 2.400 caracteres. O React não envia o contexto e o LSTM não foi treinado com mensagens contextuais, logo a presença do contrato não demonstra memória funcional.

Uma regra lexical anterior aos classificadores encaminha algumas frases explícitas de crise para recurso humano. A resposta aponta SAMU 192, UPA/pronto-socorro, pessoa de confiança e CVV 188. Esse gatilho tem risco de falso positivo e falso negativo; precisa de avaliação humana e não pode ser descrito como detector confiável de crise. As fontes oficiais de contato estão ligadas no README.

### Erros isolados por emoção

O servidor informa o estado de cada classificador e gerador. Na rota agregada, uma emoção sem pesos ou com erro não impede que as demais sejam processadas; a resposta indica estado parcial. A rota individual diferencia entrada inválida, modelo ainda não treinado e erro interno. Esse desenho facilita treinamento progressivo e deixa explícito para a interface qual emoção ainda está indisponível.

### Sem serviço externo de geração

O fluxo principal usa técnica implementada no projeto. Não foi introduzida uma chamada a LLM ou API externa, pois o enunciado exige um mecanismo próprio de IA/PLN identificável e avaliável. A escolha também mantém os dados de mensagens no processamento local do protótipo e evita dependência de credenciais ou custos para a demonstração.

## 6. O que foi alterado

| Arquivos ou área | O que foi preparado | Por que foi preparado |
|---|---|---|
| `servidor.py`, `nucleo_chatbot.py` | Rotas individuais e agregada, validação do contrato, status de disponibilidade, contexto opcional, falhas parciais e respostas estruturadas. | Consolidar um contrato entre frontend e seis modelos, com erros previsíveis e sem interromper as demais emoções. |
| `modelo_emocao.py`, `preprocessamento.py` | Classificador por emoção, validação de rótulos e metadados, tratamento de cobertura lexical e calibração/fallback. | Tornar o mecanismo próprio explícito, permitir treinamento reproduzível e detectar artefatos incompatíveis com os dados atuais. |
| `gerador_lstm.py`, `nucleo_chatbot.py` | Geração condicionada à intenção, suporte de entrada para contexto, validação de comprimento/repetição e fallback cadastrado. Na auditoria, foram removidos aumentos artificiais de entrada e apêndices artificiais de resposta. | Manter a saída sob filtro e impedir que a saída de gerador fraca seja exibida. Contexto permanece sem aprendizado até existirem exemplos reais desse tipo. |
| `treinar.py`, `chatbot.py` | Comandos comuns para treinar uma emoção ou as seis, além de uso consistente do conjunto de emoções e do classificador na interface de terminal. | Permitir que cada responsável execute o mesmo pipeline e que o grupo repita os treinos com sementes registradas. |
| `dados_legados_sinteticos/` | 12 arquivos de dados e respostas por emoção e os 30 casos anteriores preservados com identificação de legado sintético. Não há arquivos ativos nos caminhos de treino/avaliação. | Evitar que textos sem fonte sejam confundidos com dados reais e manter rastreabilidade de decisões anteriores. |
| `emocoes/ORIGEM_DOS_DADOS.json`, `validar_dados.py`, `treinar.py`, `servidor.py` | Manifesto passa a exigir fonte real, URL/licença/permissão, rastreio por arquivo e liberação explícita. Validador, treino, avaliação e carregamento de pesos falham fechados. | Nenhum modelo antigo ou dado não aprovado deve chegar à inferência ou à avaliação. |
| `avaliacao/criterios_resposta.json`, `avaliar.py` | Rubrica textual e avaliador com métricas e baseline Multinomial Naive Bayes calibrado na partição de validação. | Permitir comparação técnica reproduzível; os resultados só existirão quando houver corpus real aprovado e modelo treinado. |
| `README.md`, `PLANO_DE_TRABALHO_A3.md` | README mais curto e direto, arquitetura, execução, dados e comandos; plano com critérios, treino individual, avaliação e entregas finais. | Explicar o projeto ao professor e à equipe e separar o que está implementado do que só poderá ser produzido depois do treino. |
| `base_conhecimento.json` | Arquivo legado removido da branch local; continha atributos pessoais aparentes, inclusive localização, instituição de ensino e um campo de trauma, sem proveniência ou autorização registradas. | O arquivo não era referenciado pelo fluxo atual. A remoção reduz a exposição de dados não necessários ao chatbot e atende à cautela da A3 sobre dados pessoais. |
| Frontend em `front/src/App.jsx` | Nenhuma alteração realizada. O comportamento e a necessidade de integração de contexto foram registrados. | Foi solicitado manter a interface e apenas apontar mudanças pequenas necessárias. |

Os números publicados antes eram volumes de dados preparados, não amostras reais verificadas. Foram retirados do README operacional e seus arquivos estão arquivados. Não devem ser reutilizados como volume de corpus, qualidade de modelo ou evidência de atendimento ao requisito de dados.

## 7. Treinamento e avaliação ainda necessários

Treino e avaliação não são o próximo passo enquanto as fontes não forem aprovadas. A barreira está no manifesto e nos scripts. Depois da liberação de um corpus real e de pelo menos 20 casos de avaliação separados por origem, cada integrante pode executar o ciclo descrito no plano. Os seis modelos e o avaliador continuam configurados por emoção; nenhuma acurácia ou comparação foi produzida nesta auditoria.

O ciclo pendente por integrante é:

1. Aprovar fonte real, licença, uso/redistribuição, escopo, anonimização e separação por registro/conversa para todas as emoções e tipos de amostra.
2. Construir e validar os conjuntos ativos de classificação, respostas/contexto e teste sem geração nem paráfrase sintética.
3. Fixar os critérios de sucesso e os limites de rejeição antes dos resultados.
4. Executar `python treinar.py <emocao> 200 --seed 42` e `python avaliar.py --emocao <emocao>` em ambiente com dependências instaladas; o código atual retorna erro antes do treino.
5. Guardar previsões, métricas do MLP e baseline, filtro acionado, avaliação humana e exemplos de erro; não trocar o conjunto de teste para melhorar o resultado.

Após os seis ciclos, ainda será necessário avaliar em conjunto os resultados consolidados, selecionar pelo menos três erros representativos e explicar mensagem, saída, causa provável e ação corretiva. O relatório técnico mínimo de seis páginas, a apresentação, a demonstração com entrada inédita, as contribuições individuais, a lista oficial de integrantes e a evidência da autorização para a equipe de seis também pertencem à entrega final. Esses artefatos dependem dos resultados e informações que os integrantes produzirão.

## 8. Verificações realizadas e limites

Na implementação anterior, `python validar_dados.py` havia passado porque o validador antigo aceitava um campo de método sem uma fonte real comprovada. Essa aprovação estrutural foi insuficiente e não é uma validação de proveniência. O estado atual corrige essa brecha: os JSONs sintéticos foram removidos dos caminhos operacionais e o validador falha até existir fonte aprovada por arquivo.

Na reauditoria, foram executados 23 testes unitários em Python 3.14.6: 21 passaram e dois foram skipados por dependências ausentes (TensorFlow no teste do gerador; Flask/Flask-CORS nos testes de rota). O primeiro ciclo encontrou uma expectativa de resposta desatualizada no teste de contexto; a expectativa foi ajustada ao texto válido aceito pelo filtro. `python validar_dados.py`, `treinar.py` e `avaliar.py` retornam erro intencional porque não há corpus ativo aprovado.

Flask, Flask-CORS e TensorFlow não estão instalados; `front/node_modules` também não existe. Por isso, rotas Flask, carregamento real dos modelos, smoke test React/API e build do frontend não foram verificados nesta auditoria. O teste de rota e o teste do LSTM permanecem skipados, não aprovados. Nenhum treinamento ou cálculo de métrica foi executado.

A versão de TensorFlow foi atualizada para o intervalo 2.22.x, que é o mínimo documentado para Python 3.14. A instalação e compatibilidade do código com essa versão ainda precisam ser verificadas localmente. Os pesos locais em `emocoes/medo` estão ignorados pelo Git, vieram de um treino anterior e não têm `configuracao_modelo.json`; o carregador os rejeita, e o servidor agora impede carregamento quando o manifesto não libera as fontes.

## 9. Estado de versionamento e condições de publicação

O trabalho está na branch local `base-para-treinamento`. Os commits anteriores incluem `dd2b823`, `61fd23a` e `9d92063`; a auditoria foi separada em `7670fbc` (`fix: bloqueia treino sem fontes reais`) e um segundo commit documental. Foi necessária permissão de escrita local no índice Git, concedida para concluir os commits. Nenhum `push`, publicação ou alteração remota foi feito. Qualquer envio remoto continua condicionado à autorização explícita do usuário.

## 10. Reauditoria detalhada: fontes, riscos e condições

### Proveniência de dados

O requisito de dados não é atendido por um campo descritivo de “método”. Cada texto ativo precisa ter uma fonte verificável, permissão de uso/redistribuição e vínculo rastreável por registro. Os anteriores eram padrões, pares conversacionais, variações e casos escritos para completar a estrutura do projeto. Foram retirados de `emocoes/<emoção>/` e `avaliacao/`, preservados em `dados_legados_sinteticos/` e identificados no manifesto como indisponíveis para treino e teste. Foram removidas também as ampliações de entrada e os apêndices de resposta artificiais do gerador. O treino, o avaliador e o processo de carregamento do servidor conferem o manifesto antes de permitir modelos.

As fontes avaliadas não se encaixam no conjunto completo:

| Fonte | Evidência favorável | Motivo para não aprovar como fonte de entrada do projeto |
|---|---|---|
| [BRIGHTER — categorias emocionais](https://huggingface.co/datasets/brighter-dataset/BRIGHTER-emotion-categories) | Dados anotados por humanos e licença CC BY 4.0; contém categorias anger, disgust, fear, joy, sadness e surprise. | Não fornece a classe Ansiedade nem exemplos emparelhados de entrada/resposta para as três intenções de domínio; portanto, não cobre os seis classificadores e o LSTM. |
| [MAIA-DQE](https://aclanthology.org/2023.gem-1.pdf) | Corpus de diálogo real em atendimento ao consumidor, com categoria anxiety; o artigo descreve 612 diálogos no total e 113 em português brasileiro. | Respostas de agentes em inglês e domínio estreito de suporte ao consumidor; licença CC BY-ND 4.0 e indicação de uso em pesquisa não demonstram que a redistribuição e transformação pretendidas sejam permitidas. |
| [Portuguese Emotion Recognition — Weak Supervision](https://github.com/diogocortiz/PortugueseEmotionRecognitionWeakSupervision) | Experimentos com posts em português e rótulo de nervosismo. | Repositório fornece IDs de posts, depende de reobtenção na plataforma, não traz respostas conversacionais e não resolve Ansiedade/domínio/licença/redistribuição. |

Por esses motivos não foi carregado nenhum deles no repositório. Combinar rótulos, traduzir respostas, produzir variações ou escrever diálogos artificiais não resolveria a exigência de dados reais. O bloqueio permanece até existir uma fonte ou coleta autorizada que atenda à classificação, ao gerador e ao teste. A proveniência não pode ser inferida de um conjunto pronto nem reconstruída retroativamente.

### Conversação, modelo e comparação

- O React faz chamadas separadas por emoção e mantém o histórico em estado local, mas não passa esse histórico para o endpoint. O backend aceita uma lista limitada a seis turnos; contudo, os exemplos de treino do gerador não têm campos contextuais. Enviar esse campo no frontend por si só não ensinaria contexto ao LSTM.
- Os seis MLPs usam a mesma taxonomia de intenção. Modelos independentes podem divergir na intenção atribuída à mesma frase; essa possibilidade é mostrada como escolha de desenho, sem justificativa técnica suficiente além da divisão de equipe. Uma alternativa é um classificador comum e seis geradores/respostas, a ser defendida com comparação.
- O código do avaliador agora calcula o baseline Multinomial Naive Bayes com BoW, calibra o fallback na partição de validação e registra delta de macro-F1. Isso supre a comparação técnica de Etapa 3 como código, mas não como evidência: os dois métodos precisam ser executados com dados reais e splits equivalentes.
- As antigas bases tinham aproximadamente 21–37 conversas por emoção, com expansão por até 181 variações em Medo. Esse volume seria insuficiente para sustentar conclusão de qualidade de linguagem do LSTM e favoreceria repetição/memorização. Esses números são histórico, não recomendação, e os arquivos estão fora dos caminhos de treino.
- O filtro do gerador exige 4–70 palavras, taxa mínima de tokens distintos e ausência de trigramas repetidos; se reprovar ou o gerador falhar, usa resposta cadastrada. Isso pega saídas curtas/repetitivas, mas não mede coerência semântica, adequação da emoção, segurança ou tokens desconhecidos. A taxa de acionamento só pode ser medida após avaliação válida.
- O baseline e a MLP classificam intenção, não estado emocional. A avaliação textual de cada resposta requer anotação humana; acurácia de intenção não substitui julgamento de utilidade e segurança.

### Fallback, crise e smoke test

O threshold anterior de 25% não foi calibrado com mensagens fora do escopo reais. Com seis classes igualmente prováveis, o acaso nominal é 16,7%; esse cálculo, por si só, não determina um bom limiar, porque as classes podem ser desbalanceadas e a softmax não é calibração confiável. O limiar deve ser comparado na validação com falsos aceites e falsos fallbacks, sem usar casos de teste congelados.

A rota de crise foi acrescentada antes da inferência. Frases explícitas acionam uma mensagem fixa com serviços de contato: [CVV 188](https://cvv.org.br/ligue-188-3/) e [Ministério da Saúde — prevenção do suicídio](https://www.gov.br/saude/pt-br/assuntos/saude-de-a-a-z/s/suicidio-prevencao), incluindo SAMU 192 e UPA/pronto-socorro. Como o detector é lexical, pode não reconhecer eufemismos, ironia ou uma situação implícita; pode também acionar para frases fora de risco. O encaminhamento não é uma política completa de segurança e não deve ser apresentado como garantia de detecção.

Os testes unitários cobrem validação do payload, filtros, fallbacks, bloqueio por fonte e baseline. A integração de Flask foi adicionada aos testes, mas é skipada quando as dependências não existem. O runtime desta auditoria tem Python 3.14.6, sem Flask, Flask-CORS e TensorFlow; `front/node_modules` está ausente. Logo, ainda não há evidência de que API, pesos, rotas de crise ou React funcionem juntos. O smoke test solicitado no diagnóstico continua pendente por ambiente, não por declaração de aprovação.

### Requisitos e entrega acadêmica

- **Demanda real (R1 / etapa inicial):** não foi localizada evidência de entrevistas, consulta a usuários ou levantamento de dez perguntas. O público está descrito como estudantes, mas é uma definição do projeto, não validação de demanda. Metas mensuráveis devem ser fixadas antes dos treinos.
- **Etapa 3:** o código apresenta a técnica principal e baseline, mas o relatório final ainda precisa explicar fluxograma, alternativa descartada e as dez perguntas/decisões do roteiro. Não se deve declarar que o pipeline supera a alternativa sem valores obtidos.
- **R5/R6:** a suite de software não substitui os 20 casos exigidos para avaliar o chatbot. Os antigos 30 casos foram arquivados por serem sintéticos. O relatório ainda precisa de resultado esperado/obtido, notas humanas e pelo menos três erros concretos.
- **R7/equipe:** a pessoa usuária declarou que o professor autorizou seis pessoas. O documento de checkpoint lista cinco nomes e atribuições emocionais diferentes, enquanto o repositório/formulário também varia entre “divertidamente” e “divertimente”. Falta guardar a autorização e reconciliar os seis nomes e responsabilidades oficiais.
- **Pesos de modelos:** artefatos locais ignorados pelo Git foram encontrados na pasta Medo. Eles não têm configuração de treino atual e dependem de dados agora arquivados; não são evidência válida e não devem ser distribuídos. O README precisa orientar o professor com pesos reprodutíveis depois que fontes e treino forem aprovados.
- **Privacidade e limpeza:** `base_conhecimento.json` foi removido da árvore atual, mas permanece no histórico Git antigo. Não foi feita reescrita destrutiva do histórico. `front/src/App.jsx` continua exibindo fatos estáticos como nome, data de nascimento, cidade, instituição, medos, preferências e experiência de quase afogamento. Eles não são enviados à API, porém sua origem/autorização não está documentada. A interface foi mantida conforme a instrução recebida.
- **Segredos:** a varredura do estado versionado anterior não encontrou credenciais aparentes; isso é apenas uma checagem textual, não atestado criptográfico. Antes do pacote final, é necessária nova revisão do estado e do histórico que será entregue.

### Efeito das decisões e o que impede afirmar conclusão

A prioridade mudou de “cada integrante treinar sua emoção” para “aprovar fontes reais, então construir conjuntos rastreáveis, executar comparação e só então treinar”. Essa mudança decorre da condição explícita de não usar dados sintéticos e da falta de corpus adequado. Executar treino com os arquivos anteriores teria produzido resultados numéricos, mas não resultados válidos para a entrega solicitada. O sistema agora falha fechado em vez de converter texto sem proveniência em evidência experimental.

O código de backend e a documentação avançaram, mas não é correto afirmar que apenas o treino emocional e a redação final ainda faltam. Primeiro há dependência externa de dados adequados e autorização/licença; depois faltam smoke test, contexto na interface, resultados, avaliação humana e evidências acadêmicas da equipe e da demanda. O checklist com cada ação e critério de aceite está em `PLANO_DE_TRABALHO_A3.md`.

## 11. Referências de contexto

- Enunciado **A3 — Projeto Integrador de Inteligência Artificial: Desenvolvimento de um chatbot para uma demanda real de mercado**. Usado para requisitos, entregas, relatório mínimo e critérios de 40 pontos.
- **CHECKPOINT TÉCNICO — PROJETO A3**, atividade de 11/11/2026. Usado para o roteiro de progresso e evidências previstas.
- **DOCUMENTOIA.docx**, checkpoint preenchido pela equipe. Usado para o estado declarado do projeto, a descrição inicial do BoW/MLP, o plano de divisão das emoções e as inconsistências de cadastro registradas.
- Arquivos atuais do repositório: `README.md`, `PLANO_DE_TRABALHO_A3.md`, `servidor.py`, `nucleo_chatbot.py`, `modelo_emocao.py`, `gerador_lstm.py`, `treinar.py`, `validar_dados.py`, `avaliar.py`, manifesto em `emocoes/ORIGEM_DOS_DADOS.json` e arquivos legados arquivados em `dados_legados_sinteticos/`.
