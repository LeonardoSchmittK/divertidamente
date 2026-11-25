# Relatório de implementação e decisões do projeto A3

**Projeto:** DivertIA

**Repositório:** `divertimente`

**Branch local:** `base-para-treinamento`

**Data deste registro:** 25 de novembro de 2026

## 1. Síntese do estado atual

Foi preparada a base funcional para o chatbot acadêmico DivertIA, com seis emoções, uma API Flask, dados normalizados, rotinas de treinamento e avaliação e documentação de execução. A ansiedade foi incluída como uma das seis emoções, em igualdade com Alegria, Raiva, Tristeza, Medo e Nojinho. A equipe de seis integrantes foi autorizada, conforme informado para esta implementação.

O trabalho está pronto para iniciar os seis treinamentos individuais. Isso não significa que as seis IAs já estejam treinadas ou que a experiência completa já tenha sido validada: os pesos treinados não estão no repositório. Sem esses arquivos locais, a API identifica as emoções como `nao_treinado` e não produz as seis respostas reais. Ainda faltam resultados de avaliação, análise dos erros observados após o treino, revisão humana final dos dados e as entregas documentais e de defesa da A3.

O histórico do React também ainda não é enviado no campo `contexto`. O backend aceita e limita esse contexto, mas a interface atual chama uma emoção por vez sem encaminhar as mensagens anteriores. A interface foi mantida porque essa foi a instrução recebida; o ponto e a alteração pequena necessária estão descritos neste relatório e no plano de conclusão.

As alterações foram feitas localmente na branch `base-para-treinamento`. O histórico inclui `dd2b823` (`feat: prepara backend e datasets para os seis modelos`), `61fd23a` (`docs: registra arquitetura e pendencias finais da A3`) e `9d92063` (`chore: remove base pessoal sem uso`). Nenhuma alteração foi enviada ao repositório remoto. Este relatório é um registro adicional do trabalho e das decisões.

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
| R1 — Conversação | Frontend React/Vite e API Flask com respostas individuais e agregadas. O backend aceita contexto opcional. | O frontend não encaminha `historicoChat` como contexto. O modo atual funciona sem memória entre mensagens; para contexto ativo, é necessária uma alteração pequena no payload do React. A resposta integral das seis emoções depende dos seis classificadores treinados. |
| R2 — Domínio, categorias e dados | Três intenções de conteúdo comuns: estudos/trabalho, relacionamentos e decisões/mudanças. Existem também saudação, despedida e fallback de não compreensão. Há seis bases por emoção. | O manifesto registra exemplos sintéticos e reorganizados, sem corpus externo identificado. A revisão humana, a confirmação de autoria e a checagem final de licença dos assets devem ser registradas. |
| R3 — IA/PLN própria | Pré-processamento Bag of Words, classificador MLP independente por emoção e gerador encoder-decoder LSTM. Não há dependência de API de LLM para cumprir o mecanismo principal. | É preciso treinar e explicar os modelos. O código de treinamento está pronto, mas os pesos finais não foram gerados nesta etapa. |
| R4 — Fluxo completo e fallback | Validação da entrada, classificação da intenção, respostas simples cadastradas, geração para intenções de conteúdo e fallback; falhas de uma emoção são isoladas. | O fluxo de produção só pode ser demonstrado com pesos treinados. A integração de histórico do frontend permanece sem ativação. |
| R5 — Casos de teste | Arquivo congelado com 30 casos: 18 típicos, seis paráfrases, três ambíguos e três fora do escopo. | Registrar as saídas obtidas depois de cada treino e conferir se os rótulos esperados continuam apropriados. |
| R6 — Métricas e reflexão | Avaliador calcula acurácia, matriz de confusão, precisão, recall, macro-F1, cobertura e taxa de fallback, além de tempo de execução; há campos para notas humanas. | Nenhuma métrica de modelo treinado foi presumida. A avaliação numérica, a revisão textual e a análise de pelo menos três erros dependem dos treinos. |
| R7 — Autoria e execução | Código, instruções no README, validador de dados, comandos por emoção e testes automatizados estão versionados. | O relatório final deve atribuir contribuições verificáveis e declarar fontes, licenças e uso de IA generativa. A execução final deve ser repetida em ambiente com dependências compatíveis e pesos produzidos. |

O enunciado também exige ao menos dez perguntas levantadas no estudo do problema, 20 ou mais entradas de teste, apresentação/demonstração ao vivo e relatório com pelo menos seis páginas efetivas de conteúdo, sem contar capa, referências e anexos. A base congelada excede o mínimo de testes; ela não substitui a planilha com respostas obtidas e análise após o treinamento.

## 5. Decisões de arquitetura e motivos

### Seis pipelines independentes

Cada emoção possui seu próprio classificador, arquivo de dados, respostas e artefatos de modelo. A organização permite atribuir o treino e a revisão a um integrante por emoção e apresentar seis saídas para a mesma situação. Ansiedade está incluída na constante central de emoções, no status da API, no treinamento, nos dados e na avaliação.

### Taxonomia comum

As seis bases foram alinhadas a uma taxonomia compartilhada: três categorias de conteúdo (`estudos_trabalho`, `relacionamentos`, `decisoes_mudancas`) e três intenções de serviço (`saudacao`, `despedida`, `nao_entendi`). Isso permite comparar as emoções sobre a mesma entrada sem alterar o objetivo do classificador para cada integrante. A taxonomia também dá ao projeto um recorte explícito e uma forma uniforme de medir intenção.

### Classificação e geração em etapas

O MLP classifica a intenção usando o vetor BoW. Para saudações, despedidas e falhas, são usadas respostas cadastradas; para as três intenções de conteúdo, o LSTM pode gerar a resposta no estilo da emoção. Se o gerador não estiver disponível ou falhar, há resposta cadastrada para manter o fluxo. Isso separa a decisão de domínio da formulação da reação e impede que o LSTM seja usado para responder a uma entrada já encaminhada ao fallback.

### Fallback, limites de entrada e contexto

O limiar de fallback é calibrado com a partição de validação do classificador. O valor de 25% permanece como provisório quando não há casos suficientes para calibrar, e essa condição é registrada nos metadados. Entradas sem cobertura lexical também podem cair em `nao_entendi`. A mensagem tem limite de 2.000 caracteres; o contexto opcional aceita até seis turnos e 2.400 caracteres no total. O contexto chega ao gerador, mas não muda a classificação da mensagem atual e não é salvo como estado persistente entre usuários.

### Erros isolados por emoção

O servidor informa o estado de cada classificador e gerador. Na rota agregada, uma emoção sem pesos ou com erro não impede que as demais sejam processadas; a resposta indica estado parcial. A rota individual diferencia entrada inválida, modelo ainda não treinado e erro interno. Esse desenho facilita treinamento progressivo e deixa explícito para a interface qual emoção ainda está indisponível.

### Sem serviço externo de geração

O fluxo principal usa técnica implementada no projeto. Não foi introduzida uma chamada a LLM ou API externa, pois o enunciado exige um mecanismo próprio de IA/PLN identificável e avaliável. A escolha também mantém os dados de mensagens no processamento local do protótipo e evita dependência de credenciais ou custos para a demonstração.

## 6. O que foi alterado

| Arquivos ou área | O que foi preparado | Por que foi preparado |
|---|---|---|
| `servidor.py`, `nucleo_chatbot.py` | Rotas individuais e agregada, validação do contrato, status de disponibilidade, contexto opcional, falhas parciais e respostas estruturadas. | Consolidar um contrato entre frontend e seis modelos, com erros previsíveis e sem interromper as demais emoções. |
| `modelo_emocao.py`, `preprocessamento.py` | Classificador por emoção, validação de rótulos e metadados, tratamento de cobertura lexical e calibração/fallback. | Tornar o mecanismo próprio explícito, permitir treinamento reproduzível e detectar artefatos incompatíveis com os dados atuais. |
| `gerador_lstm.py` | Geração condicionada à intenção, suporte opcional a contexto e separação da validação por conversas completas. | Evitar vazamento de turnos da mesma conversa entre treino e validação e impedir que o gerador trate intenções de serviço/fallback como geração livre. |
| `treinar.py`, `chatbot.py` | Comandos comuns para treinar uma emoção ou as seis, além de uso consistente do conjunto de emoções e do classificador na interface de terminal. | Permitir que cada responsável execute o mesmo pipeline e que o grupo repita os treinos com sementes registradas. |
| `emocoes/*/dados_treino.json`, `dados_respostas.json` | Dados reorganizados na taxonomia comum e complementados em português. Foram mantidos arquivos separados por emoção. | Corrigir a incompatibilidade de rótulos entre modelos e formar uma base comum para avaliação comparável. |
| `emocoes/ORIGEM_DOS_DADOS.json`, `validar_dados.py` | Manifesto de origem e ferramenta para conferir estrutura, classes, duplicatas, cobertura e separação dos casos de avaliação. | Tornar visíveis a origem declarada e os problemas de dados antes do treino; interromper o treinamento quando a validação falhar. |
| `avaliacao/casos_teste.json`, `criterios_resposta.json`, `avaliar.py` | 30 casos congelados, rubrica textual por emoção e geração de CSV/JSON com métricas e campos para revisão humana. | Satisfazer os requisitos de teste e medição sem inventar desempenho antes de haver modelos treinados. |
| `README.md`, `PLANO_DE_TRABALHO_A3.md` | README mais curto e direto, arquitetura, execução, dados e comandos; plano com critérios, treino individual, avaliação e entregas finais. | Explicar o projeto ao professor e à equipe e separar o que está implementado do que só poderá ser produzido depois do treino. |
| `base_conhecimento.json` | Arquivo legado removido da branch local; continha atributos pessoais aparentes, inclusive localização, instituição de ensino e um campo de trauma, sem proveniência ou autorização registradas. | O arquivo não era referenciado pelo fluxo atual. A remoção reduz a exposição de dados não necessários ao chatbot e atende à cautela da A3 sobre dados pessoais. |
| Frontend em `front/src/App.jsx` | Nenhuma alteração realizada. O comportamento e a necessidade de integração de contexto foram registrados. | Foi solicitado manter a interface e apenas apontar mudanças pequenas necessárias. |

Os conjuntos atuais registrados no README têm seis tags cada. A quantidade de padrões de classificação, conversas de treinamento e entradas com variações é: Alegria 61/21/25; Raiva 121/22/26; Tristeza 61/22/26; Medo 137/37/181; Nojinho 61/21/25; Ansiedade 101/26/79. O validador exige cobertura mínima por tag e pelo menos cinco conversas em cada categoria de conteúdo. Esses volumes descrevem os dados preparados; não demonstram qualidade do modelo nem substituem a revisão dos integrantes.

## 7. Treinamento e avaliação ainda necessários

Os modelos permanecem individuais e locais. Para cada emoção, o comando preparado treina classificador e gerador com a mesma semente e grava os artefatos e metadados. A avaliação correspondente executa os 30 casos reservados. O comando `todas` executa os seis pipelines em sequência; `avaliar.py` consolida as saídas quando todas as emoções estiverem disponíveis.

O ciclo pendente por integrante é:

1. Revisar a origem, intenção e qualidade dos exemplos da emoção atribuída; corrigir o manifesto com autoria e revisão efetivamente realizadas.
2. Executar `python treinar.py <emocao> 200 --seed 42` no ambiente documentado.
3. Executar `python avaliar.py --emocao <emocao>` e guardar os arquivos produzidos.
4. Inspecionar erros de intenção, fallbacks indevidos e respostas textuais, anotando pertinência, identidade emocional, utilidade e segurança na rubrica.
5. Registrar ajustes feitos e repetir a avaliação com o mesmo conjunto de teste, preservando o resultado anterior para comparação.

Após os seis ciclos, ainda será necessário avaliar em conjunto os resultados consolidados, selecionar pelo menos três erros representativos e explicar mensagem, saída, causa provável e ação corretiva. O relatório técnico mínimo de seis páginas, a apresentação, a demonstração com entrada inédita, as contribuições individuais, a lista oficial de integrantes e a evidência da autorização para a equipe de seis também pertencem à entrega final. Esses artefatos dependem dos resultados e informações que os integrantes produzirão.

## 8. Verificações realizadas e limites

Na etapa de implementação registrada antes deste relatório:

- `python validar_dados.py` foi executado e passou;
- a compilação sintática dos módulos Python listados no trabalho passou;
- `git diff --check` passou;
- a descoberta de testes reportou 15 testes, com dois testes de integração ignorados porque TensorFlow e Flask não estavam disponíveis naquele runtime.

Essas verificações confirmam estrutura e testes cobertos no ambiente disponível; não confirmam treinamento, disponibilidade das dependências no computador de apresentação, desempenho dos modelos ou funcionamento visual do site com os pesos finais. Não foi feita nesta etapa uma execução de treinamento completa nem avaliação de modelos treinados.

O README registra Python 3.10–3.13 para a instalação descrita do TensorFlow. O runtime usado na implementação era Python 3.14.6, fora dessa faixa documentada; portanto, o treino final precisa ocorrer em ambiente compatível. Os dois testes ignorados também precisam ser executados após instalar as dependências indicadas.

## 9. Estado de versionamento e condições de publicação

O trabalho está na branch local `base-para-treinamento`. Os commits locais anteriores ao registro deste relatório são `dd2b823`, `61fd23a` e `9d92063`. Não foi realizado `push`, publicação de release ou alteração no GitHub. A condição original continua valendo: qualquer envio remoto depende de autorização explícita.

## 10. Referências de contexto

- Enunciado **A3 — Projeto Integrador de Inteligência Artificial: Desenvolvimento de um chatbot para uma demanda real de mercado**. Usado para requisitos, entregas, relatório mínimo e critérios de 40 pontos.
- **CHECKPOINT TÉCNICO — PROJETO A3**, atividade de 11/11/2026. Usado para o roteiro de progresso e evidências previstas.
- **DOCUMENTOIA.docx**, checkpoint preenchido pela equipe. Usado para o estado declarado do projeto, a descrição inicial do BoW/MLP, o plano de divisão das emoções e as inconsistências de cadastro registradas.
- Arquivos atuais do repositório: `README.md`, `PLANO_DE_TRABALHO_A3.md`, `servidor.py`, `nucleo_chatbot.py`, `modelo_emocao.py`, `gerador_lstm.py`, `treinar.py`, `validar_dados.py`, `avaliar.py`, datasets em `emocoes/` e casos em `avaliacao/`.
