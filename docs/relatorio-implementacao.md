# DivertIA

Relatório técnico de Inteligência Artificial • Avaliação A3

[Ler o relatório completo em PDF](relatorio-tecnico.pdf) · [Consultar o roteiro de defesa](plano-a3.md). O PDF incorpora automaticamente as distribuições do corpus, o diagrama, as métricas e três casos reprovados quando disponíveis.

## 1. Introdução e problema

O DivertIA é um protótipo educacional para estudantes que querem refletir sobre situações de estudo, convivência e escolha. Uma pessoa pode relatar que está receosa com uma prova, por exemplo, e receber uma sugestão concreta para se preparar. O mesmo relato pode ser apresentado a seis perspectivas. Medo procura identificar um risco que a pessoa pode reduzir. Alegria procura um recurso ou uma oportunidade. O assunto da conversa permanece o mesmo, embora a linguagem e a sugestão possam mudar.

### Necessidade e público

Um estudante que precisa negociar um prazo ou se preparar para uma conversa difícil pode ter dificuldade para formular o primeiro passo. O protótipo oferece uma maneira de explorar a situação em português, sem exigir que o usuário conheça os nomes das categorias. A demanda é uma hipótese de produto para um cenário educacional simulado, acompanhada por dez perguntas exemplificativas no plano da A3. Ainda falta ouvir estudantes fora da equipe para verificar com que frequência enfrentam essas situações e se consideram as respostas úteis.

### Objetivos verificáveis

O primeiro objetivo é reconhecer o assunto de uma mensagem inédita. Uma prova, uma dificuldade com um amigo e uma mudança de curso devem receber rótulos distintos. O segundo é selecionar uma resposta compatível com a situação e com a perspectiva escolhida. O terceiro é permitir que uma continuação curta recupere um assunto recente. Cada objetivo pede uma evidência diferente. Comparam-se rótulos com o gabarito, leem-se as respostas efetivas e executam-se diálogos de mais de um turno.

Medo é a referência de implementação. As perspectivas Alegria, Raiva, Tristeza, Nojinho e Ansiedade usam a mesma estrutura, com respostas próprias. O desempenho de uma execução individual se refere à versão dos dados e ao modelo que a produziram. Para usar o resultado na defesa das seis emoções, cada integrante precisa mostrar a execução da sua perspectiva e explicar uma decisão ou limitação encontrada.

## 2. Requisitos e casos de uso

O usuário escreve uma situação em linguagem livre. Pode escolher uma perspectiva ou solicitar as disponíveis. A equipe definiu três demandas de conteúdo e três categorias auxiliares para abrir ou encerrar a conversa e pedir mais detalhes. A intenção classificada expressa o tema do relato. Nenhum rótulo representa uma conclusão sobre a saúde ou o estado emocional da pessoa.

| Entrada simulada | Resultado que o usuário deveria receber |
|---|---|
| “Tenho duas entregas e só uma tarde. Por onde começo?” | Em estudos e trabalho, identificar a pressão de prazo e propor uma ação que ajude a reduzir o risco de atraso. |
| “Como dizer ao meu colega que preciso de mais espaço?” | Em relacionamentos, ajudar a preparar uma conversa sobre limites, respeitando a decisão do usuário. |
| “Recebi uma proposta em outra cidade. O que devo considerar?” | Em decisões e mudanças, indicar um critério para comparar condições e riscos antes de escolher. |
| “E depois?” | Se a pessoa acabou de falar de uma situação, retomar o assunto. Sem antecedente suficiente, pedir esclarecimento. |

### Continuação, mudança de assunto e encaminhamento

Na continuação, o mecanismo considera a fala anterior do usuário quando a nova mensagem é compatível com uma expressão curta reconhecida. Se a pessoa passa da prova para uma discussão com um colega, a nova mensagem deve determinar a intenção. Isolar o histórico por sessão e perspectiva evita que uma fala feita em outra conversa seja tratada como antecedente desta.

O domínio abrange reflexão sobre dificuldades cotidianas. Perguntas alheias ao escopo ou sem contexto suficiente devem levar a um pedido de reformulação. Uma regra prioritária cobre algumas expressões explícitas de risco e devolve um encaminhamento fixo para apoio humano. O protótipo não oferece diagnóstico nem contata um serviço por conta própria. Uma lista de expressões pode perder uma menção indireta ou interpretar uma citação como fala do usuário. Essa limitação também precisa aparecer na demonstração.

## 3. Dados e conhecimento

O modelo aprende a intenção a partir de mensagens rotuladas. Um segundo arquivo descreve situações como prova, conflito ou mudança de cidade com expressões que as caracterizam. Cada emoção possui sua própria resposta para cada situação e uma resposta geral por intenção. Essa separação permite que os integrantes discutam se a classificação está correta mesmo quando discordam do texto que uma perspectiva deveria devolver.

<!-- dados -->

### Origem e preparação

O recorte público reúne frases originais do Tatoeba em português. A seleção usou frases com o indicador de originalidade no corpus e perfis que declaram português brasileiro. O catálogo registra as exportações consultadas e seus hashes. Os campos de cada frase preservam ID, crédito e referência para verificação. A licença é CC BY 2.0 FR. Intenção, grupo e partição são anotações do DivertIA. O corpus de aprendizagem de idiomas fornece exemplos linguísticos e não documenta atendimentos a estudantes. [Tatoeba](https://tatoeba.org/pt-br/downloads)

As demais entradas são situações simuladas preparadas com apoio de IA. Elas cobrem lacunas no vocabulário e na taxonomia. A curadoria separou famílias de formulações entre partições e comparou caixa, pontuação, acentos, caracteres e palavras para investigar possíveis duplicatas. O agrupamento reduz o risco de medir a memória de uma paráfrase. Verbos, construções e escolhas de registro dos mesmos autores ainda podem ocorrer em várias partições.

### Limites de representatividade

A proporção de fontes varia entre as intenções. Um aluno que usa abreviações, troca de assunto no meio da frase ou escreve com vocabulário regional pode produzir mensagens pouco representadas. Os resultados medem generalização dentro deste recorte. O teste com participantes voluntários, situações não sensíveis e consentimento adequado é uma etapa futura de validação do produto.

## 4. Arquitetura e técnica de IA

O DivertIA combina regras, classificação supervisionada e recuperação de respostas. Cada etapa responde a uma pergunta diferente. O classificador escolhe um assunto. O recuperador procura, dentro dele, um cenário com vocabulário semelhante. A resposta pertence à base da perspectiva selecionada. Essa composição permite investigar separadamente um erro de intenção e uma resposta genérica para uma intenção correta.

<!-- fluxo -->

### Como os modelos decidem

O treino transforma palavras isoladas, pares de palavras e fragmentos de três a cinco caracteres em vetores TF-IDF. A ponderação dá peso a termos informativos dentro do corpus. Os fragmentos permitem compartilhar parte da evidência entre grafias próximas. A regressão logística aprende pesos por classe com as entradas de treino. A validação seleciona a regularização e o limiar mínimo de aceitação. Uma pontuação inferior ao limiar pode direcionar o fluxo para esclarecimento.

O recuperador compara a consulta com sinais cadastrados para os cenários da intenção aceita. Uma correspondência suficiente seleciona a resposta específica da emoção. Quando o assunto foi reconhecido, mas falta evidência para um cenário, existe uma resposta geral de conteúdo. Esse resultado tem significado diferente de uma mensagem completamente incompreendida.

### Alternativas consideradas

O protótipo anterior propunha um gerador LSTM. Um conjunto pequeno de respostas torna custoso ensinar o modelo a formular novas frases e a manter o tom de cada voz. A recuperação restringe a saída a textos inspecionáveis e permite localizar a decisão que precisa de revisão. Sua limitação é a repetição. Para comparar técnicas de classificação, o experimento também executa Naive Bayes multinomial com contagens nas mesmas partições. As bibliotecas oferecem os algoritmos. A taxonomia, a combinação das rotas, o conjunto de dados e as verificações pertencem ao projeto.

## 5. Implementação e reprodução

O backend em Python concentra o processamento usado pelo terminal e pela API Flask. O terminal envia a mensagem à mesma rota empregada pelos clientes. Isso permite demonstrar contexto e fallback de ponta a ponta sem introduzir diferenças entre a versão apresentada e a versão medida. Os modelos são carregados por emoção. A indisponibilidade de uma perspectiva pode ser informada sem descartar a resposta de outra já treinada.

| Arquivo | Decisão da implementação |
|---|---|
| modelo_emocao.py | Ajusta o classificador e carrega o artefato treinado. A inferência usa o vocabulário aprendido no treino. |
| nucleo_chatbot.py | Decide quando retomar a fala anterior, classifica a entrada e resolve a rota de resposta ou encaminhamento. |
| memoria_conversa.py | Associa uma janela de histórico à chave composta de sessão e emoção no banco SQLite. |
| servidor.py e chatbot.py | Validam a entrada e expõem o fluxo pela API local e pelo terminal. |
| treinar.py e avaliar.py | Separam o ajuste do modelo, a aplicação aos casos de avaliação e o registro dos resultados. |

### Exemplo de código do fluxo

<!-- codigo -->

O núcleo usa a consulta construída com a mensagem e, quando aplicável, seu contexto. A primeira saída da previsão é o texto geral cadastrado. A recuperação pode substituí-lo por uma resposta mais específica da mesma intenção. É possível observar intenção, confiança, cenário e uso de contexto durante uma demonstração pelo terminal com a opção de depuração.

### Memória e execução

Uma sessão persistente recebe um identificador e pode ser retomada após reiniciar o processo. A janela usa até seis mensagens, com até 600 caracteres por mensagem e 2.400 no total. O terminal pode usar uma sessão temporária por padrão. Na API, apagar a sessão remove os registros associados. O arquivo SQLite é local e o identificador permite acesso ao histórico correspondente. O README descreve a instalação, os testes e os comandos para criar e retomar sessões. Para reproduzir a medição, execute o treino e a avaliação da mesma emoção na mesma versão dos dados.

## 6. Experimentos e avaliação

O experimento separa treino, seleção de configuração e avaliação final. O vocabulário e os pesos são aprendidos no treino. A partição de validação permite escolher os parâmetros antes de abrir os resultados reservados do teste. Comparar modelos com os mesmos casos controla uma diferença importante entre experimentos. A comparação combina mudanças de representação e de algoritmo, portanto uma diferença de desempenho não permite atribuir o ganho apenas aos fragmentos de caracteres ou apenas à regressão logística.

<!-- metricas -->

### Leitura dos resultados

A acurácia mede a fração de intenções corretas. O macro-F1 calcula a média do F1 das classes com o mesmo peso, o que ajuda a identificar desempenhos desiguais mesmo quando a acurácia é aceitável. A taxa de fallback mede a fração de entradas encaminhadas à categoria de esclarecimento. É desejável esclarecer uma pergunta genuinamente ambígua, mas pedir detalhes desnecessários sobre uma prova é um erro para o usuário. É preciso ler o rótulo esperado para interpretar esse indicador.

Os casos registram entrada, expectativa, saída e resultado. A tabela de diálogos verifica a memória. A ficha de revisão humana avalia pertinência, voz, utilidade e segurança. Só um leitor pode dizer se a sugestão atendeu à necessidade expressa.

## 6.1 Análise de falhas observadas

<!-- falhas -->

### Como testar uma melhoria

Guardar o ID do caso e identificar o componente em que houve a primeira divergência. Se a intenção saiu errada, comparar as palavras da frase com as da classe prevista, verificar a confiança e rodar um teste controlado com uma reformulação independente. Se a classe estava correta, inspecionar os sinais dos cenários e o conteúdo da resposta geral. Esse procedimento separa hipóteses sobre o erro de evidências que de fato as sustentam.

Reaplicar o mesmo caso depois de uma correção verifica regressão naquele exemplo. Para demonstrar ganho de generalização, reservar novos grupos antes do próximo treino e apresentar o desempenho em uma avaliação independente. A planilha completa permite ao leitor verificar tanto os erros aqui comentados quanto os acertos que não apareceram nesta seleção.

## 7. Discussão e conclusão

O valor do DivertIA depende de a perspectiva acrescentar algo concreto à situação. Em uma apresentação acadêmica, uma sugestão do Medo pode ajudar o aluno a preparar uma forma de retomar a fala se esquecer o próximo trecho. Uma frase genérica sobre preocupação, mesmo com o rótulo correto, oferece menos ajuda. Por isso o resultado registrado na tabela de classificação deve ser lido junto com a resposta obtida e a situação que motivou a mensagem.

### O que o protótipo permite explicar

A combinação de regras, modelo linear e recuperação torna possível seguir uma decisão até seu ponto de origem. Uma fala curta pode falhar porque não há histórico, porque não corresponde a uma forma de continuação reconhecida ou porque o contexto anterior perdeu espaço na janela. Uma resposta vaga pode ser a escolha intencional da resposta geral ou o resultado de selecionar sinais excessivamente genéricos. Guardar a rota e o cenário permite investigar essas possibilidades sem expor uma conversa real.

O desenho por emoção permite trabalho independente e facilita a distribuição do treinamento entre os integrantes. Com o mesmo corpus, mesma semente e mesmos parâmetros, treinar seis cópias pode produzir o mesmo classificador. O principal diferencial entre vozes fica então nas respostas de cada perspectiva. Se a equipe adotar um único classificador compartilhado no futuro, poderá reduzir custo e manter a separação das bases. Essa mudança deve preservar o isolamento do contexto e a capacidade de comparar as vozes em uma mesma situação.

### Próxima validação com o público

A próxima etapa é verificar, com consentimento, se estudantes conseguem retomar o assunto e identificar qual ação a resposta sugere. Registrar situações fictícias propostas pelos participantes é uma forma de ampliar o vocabulário sem pedir histórias pessoais. Um leitor externo pode anotar se pedir esclarecimento foi adequado, se a resposta específica acrescentou algo e se o tom respeitou a situação. As contribuições e as revisões humanas devem ser registradas com a evidência correspondente antes da entrega coletiva.

## Referências e contribuições

### Materiais da disciplina

Professor Marcelo da Silva. Projeto integrador de Inteligência Artificial, A3 de 40 pontos, §§ 3–10. Aula “Tecnologias possíveis e conceitos essenciais”, slides 6–7, 14–15 e 18–20. Checkpoint técnico de 11/11/2026, seções 1–5. O enunciado e a cópia do checkpoint da equipe estão em docs/referencias. O roteiro de defesa e os critérios de entrega estão em docs/plano-a3.md.

### Dados e bibliotecas

Tatoeba. Exportações de sentenças em português e atribuição por registro. O catálogo dados/fontes.json identifica a versão utilizada, as licenças e os autores. [Arquivos do corpus](https://tatoeba.org/pt-br/downloads) e [licença CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/).

Scikit-learn. Vetorização, modelos lineares e classificação por Naive Bayes. [Extração de atributos](https://scikit-learn.org/stable/modules/feature_extraction.html), [regressão logística](https://scikit-learn.org/stable/modules/linear_model.html) e [Naive Bayes multinomial](https://scikit-learn.org/stable/modules/naive_bayes.html).

SQLite. Transações no banco de dados local de sessões. [Documentação de transações](https://sqlite.org/lang_transaction.html).

### Autoria e uso de IA generativa

O responsável pelo Medo definiu a divisão do trabalho por perspectiva e pediu a preparação da base de referência e do fluxo de treino. A equipe informou a autorização do professor para seis integrantes. A identificação completa da turma, a lista reconciliada dos seis nomes e a vinculação das contribuições individuais aos arquivos ou commits ainda dependem de confirmação da equipe.

O Codex auxiliou na seleção e organização de exemplos, elaboração de situações simuladas e respostas, implementação de código, execução de verificações e elaboração deste relatório. Os campos de fonte distinguem o material público das entradas simuladas. Os dados, os scripts, os resultados e o histórico do projeto permitem conferir as afirmações técnicas. O treino individual, a avaliação humana das respostas e a defesa cabem aos respectivos responsáveis. Nenhuma nota de revisão humana é atribuída aqui sem registro.
