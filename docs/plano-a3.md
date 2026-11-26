# DivertIA e a entrega da A3

O DivertIA atende estudantes que querem conversar, em português, sobre estudo e trabalho, relacionamentos e escolhas cotidianas. Medo é a perspectiva de referência, com [avaliação registrada](../avaliacao/resultados/medo/metricas.json). Alegria, Raiva, Tristeza, Nojinho e Ansiedade ficam a cargo dos outros cinco integrantes. Cada pessoa entrega a base da sua perspectiva, executa o treino e explica pelo menos uma decisão e um erro observado. A autorização do professor para a equipe de seis foi informada pelo grupo.

## Demanda, escopo e dez perguntas do público

O cenário é um projeto educacional simulado para um público concreto. Um estudante pode abrir o chat quando tem dificuldade em organizar uma tarefa, preparar uma conversa ou comparar caminhos. A perspectiva de Medo deve reconhecer uma preocupação plausível e propor um próximo passo proporcional, sem presumir que a pessoa está com medo. O escopo exclui diagnóstico, terapia, decisão pelo usuário e ações externas. A meta observável é reconhecer o assunto, responder de forma pertinente e pedir esclarecimento quando faltar informação.

As perguntas abaixo são exemplos simulados de levantamento para o marco 1 (§6 do enunciado). Servem para definir o produto. A avaliação usa casos reservados separadamente.

| Demanda | Perguntas do público |
|---|---|
| Organizar uma situação de estudos ou trabalho | 1. Tenho duas entregas na sexta. Como decido qual começar? <br>2. Travei na hora de apresentar meu seminário. Como me preparo para a próxima vez? <br>3. Meu estágio e meu curso marcaram atividades para o mesmo horário. Por onde começo? |
| Preparar uma conversa | 4. Minha amiga parou de falar comigo depois de uma discussão. Como puxo assunto? <br>5. Como digo ao meu colega que preciso de mais espaço? <br>6. Meus amigos combinaram um passeio e eu fiquei de fora. O que posso perguntar? |
| Comparar escolhas e mudanças | 7. Recebi uma proposta em outra cidade. O que devo considerar antes de aceitar? <br>8. Como escolho entre continuar no curso e tentar outra área? <br>9. Tenho duas opções que parecem boas. Como comparo o que posso perder em cada uma? |
| Retomar o tema na mesma conversa | 10. Depois de falar do seminário, o estudante pergunta “E se eu travar de novo?”. A resposta deve retomar a apresentação ou pedir o detalhe que está faltando. |

## Critérios de avaliação e evidências da entrega

| Critério do enunciado (§10) | Pontos | Evidência a apresentar |
|---|---:|---|
| Problema, contexto e requisitos | 5 | Público, situação de uso, três demandas, limites e dez perguntas reais ou simuladas. Explicitar a origem dessa caracterização. |
| Dados e preparação | 5 | Versão dos dados, fontes, licença ou permissão, composição das partições, limpeza, privacidade e exemplos de entradas e respostas. |
| Arquitetura e fundamentos de IA | 8 | Fluxo, algoritmo, alternativa considerada e motivo para a escolha. Apontar onde ocorre a decisão de responder ou pedir esclarecimento. |
| Protótipo funcional e autoria técnica | 9 | Executar pela interface escolhida, demonstrar classificação e recuperação próprias, seguir com uma segunda pergunta e mostrar uma falha tratada. |
| Testes, resultados e reflexão crítica | 6 | Tabela com 20+ perguntas, resultados medidos e três falhas observadas com causa, impacto e melhoria possível. |
| Relatório técnico | 4 | PDF ou DOCX com seis páginas mínimas de conteúdo efetivo, referências, declaração do uso de IA e contribuições verificáveis. |
| Apresentação e defesa | 3 | Demonstração ao vivo, participação dos integrantes e resposta a uma pergunta reformulada ou mudança de requisito. |
| **Total** | **40** | A pontuação é atribuída pelo professor. |

| Requisito (§4) | Verificação que pode ser repetida |
|---|---|
| R1. Conversação | Usar o terminal ou a API para enviar uma mensagem e continuar a conversa. O terminal é uma interface válida. A integração visual pode ser feita depois. |
| R2. Domínio e conhecimento | Mostrar os exemplos rotulados nas três categorias de conteúdo e as respostas próprias de cada perspectiva. Explicar o que acontece em saudações, despedidas e mensagens fora do domínio. |
| R3. IA própria | Abrir a rotina de treino e a de decisão. Seguir uma frase desde os atributos textuais até a intenção e a seleção da resposta. Cada integrante explica o que foi ajustado com dados e o que foi escrito como regra. |
| R4. Fluxo completo | Demonstrar o caminho normal, uma ambiguidade e um pedido alheio ao domínio. Explicar a prioridade do encaminhamento humano e as limitações das regras que o acionam. |
| R5. Validação | Reservar ao menos 20 perguntas distintas do treino. Cobrir casos típicos, reformulados, ambíguos e fora do escopo. Para cada entrada, registrar resposta ou comportamento esperado, saída efetiva e julgamento. Testes unitários complementam a tabela. |
| R6. Análise | Calcular acertos divididos pelo total de casos com critério definido. Separar classificação, rota e pertinência da resposta. Apresentar matriz de confusão e taxa de fallback com seus denominadores. |
| R7. Autoria e execução | Entregar código ou ZIP, instruções de instalação, treino, execução e avaliação, dados autorizados ou instruções para recriá-los, resultados e contribuições reais por integrante. |

## Desenho técnico e decisões

A arquitetura escolhida é híbrida. As regras tratam situações que pedem uma resposta previsível. Para as mensagens restantes, a classificação identifica o assunto e a recuperação procura uma resposta na base daquela perspectiva. A emoção determina **como o bot responde**. O rótulo de intenção indica **sobre o que a pessoa falou**. Na mesma situação de prova, o Medo pode preparar um plano caso algo dê errado, enquanto a Alegria pode chamar atenção para algo que o estudante já conseguiu fazer.

~~~mermaid
flowchart TD
    A["Mensagem pelo terminal ou pela API"] --> B["Validar a entrada e verificar regras prioritárias"]
    B -->|Encaminhamento| C["Resposta de encaminhamento"]
    B -->|Mensagem comum| D["Consultar contexto da sessão e da emoção"]
    D --> E["Interpretar a intenção com o classificador"]
    E -->|Informação insuficiente| F["Pedir esclarecimento ou explicar o escopo"]
    E -->|Intenção aceita| G["Buscar resposta da emoção por similaridade TF-IDF"]
    G --> H["Resposta selecionada ou fallback"]
    H --> I["Manter o contexto da conversa em SQLite"]
~~~

- **Classificação.** Treinar um classificador por emoção sobre as mesmas categorias. O modelo usa evidências das palavras e de partes das palavras para decidir entre intenções. A equipe pode treinar e entregar cada perspectiva independentemente. O custo desse desenho é que classificadores treinados separadamente podem divergir sobre a mesma frase. Usar os mesmos casos de teste permite descobrir onde isso ocorre.
- **Resposta.** Recuperar texto de uma base própria de exemplos e respostas usando TF-IDF e similaridade. Os pesos destacam termos informativos. A comparação entre vetores mede sobreposição de vocabulário e pode perder sinônimos. A alternativa anterior era um gerador LSTM. Com poucas respostas por emoção, seria difícil atribuir uma frase inadequada a um exemplo específico. Recuperar uma resposta identificável permite auditar sua origem e corrigir o conteúdo.
- **Comparação.** Usar Naive Bayes como referência de classificação e comparar no mesmo teste reservado. Ajustar o limiar de aceitação na validação. Um acerto de intenção pode ainda produzir uma resposta vaga. Por isso a avaliação deve também examinar o texto devolvido.
- **Memória.** Guardar localmente em SQLite o contexto necessário por sessão e emoção. Uma continuação curta, como “e se der errado?”, precisa de um assunto anterior para ganhar sentido. Uma mudança explícita de assunto deve prevalecer. A janela e a retenção realmente implementadas devem ser descritas no README. O histórico local deve ficar fora dos arquivos enviados ao professor.

Para demonstrar memória, usar duas sessões e a mesma pergunta curta. Na primeira, mencionar uma prova e perguntar “e depois?”. Na segunda, começar diretamente por “e depois?”. Registrar as duas saídas. Em seguida, retomar a primeira sessão após reiniciar o processo e testar uma mudança explícita para um conflito com um amigo. Quando duas emoções estiverem disponíveis, repetir a leitura de histórico para verificar o isolamento das respostas entre elas.

## Fontes, seleção e partições

O §3 permite cenários e bases fictícios coerentes e documentados. O §6 permite perguntas simuladas, e o §10 pede declaração do apoio de IA generativa. A antiga exigência de usar exclusivamente falas reais era uma escolha registrada no projeto. A equipe pode elaborar exemplos, registrar a autoria ou o apoio de IA e revisar seu conteúdo. Só identificar um texto como entrevista, fala espontânea, material revisado ou avaliação humana quando houver registro desse trabalho.

| Material | Como usar | O que permite verificar |
|---|---|---|
| Frases e cenários elaborados para o projeto | Descrever situações fictícias em português, aplicar uma intenção e identificar origem e grupo de cenário. Variar a formulação para representar o público. | A equipe consegue explicar o rótulo escolhido. A cobertura de linguagem espontânea permanece uma questão a medir com dados independentes. |
| Frases públicas do Tatoeba | O recorte contém 125 frases originais em português, com ID, URL, crédito por frase e licença CC BY 2.0 FR. As exportações e seus hashes estão no [catálogo de fontes](../dados/fontes.json). [Download e licenças](https://tatoeba.org/en/downloads) | A origem de cada frase é consultável. O Tatoeba fornece frases de exemplo e traduções. As anotações de intenção e as respostas pertencem ao projeto. |
| Base de respostas por emoção | Associar exemplos de situação a uma resposta na voz da perspectiva. Incluir identificação da fonte, intenção e versão. Medo deve identificar uma preocupação concreta e uma reação proporcional. | É possível inspecionar qual resposta foi selecionada, revisar afirmações indevidas e alterar um exemplo sem reescrever todas as perspectivas. |
| Teste e validação | Definir resultados esperados antes de rodar o sistema. Manter a mesma situação e suas variantes em uma única partição. Reservar casos próprios para ambiguidades, fora de escopo e continuação. | O limiar depende da validação. O teste reservado estima o desempenho da versão congelada no conjunto documentado. |

## Da referência Medo à entrega dos seis integrantes

1. **Preparar a referência.** Validar origem, licença, rótulos, duplicatas e separação dos dados. Treinar Medo, avaliar e preservar a configuração, identificadores dos casos e saídas obtidas. Registrar separadamente qual revisão humana ocorreu.
2. **Repetir em cada perspectiva.** Cada responsável revisa sua base, treina a emoção, reproduz a avaliação e explica um caso que deu certo e um que precisa melhorar. Cada execução deve identificar a versão dos dados e do código. O [README](../README.md) indica o ponto de partida para a execução.
3. **Reunir as evidências.** Comparar as perspectivas para uma mesma entrada, rever no mínimo três falhas efetivamente observadas, calcular as métricas e preencher as contribuições com nomes e referências a arquivos, testes ou commits. Conciliar o cabeçalho do checkpoint preenchido com a equipe de seis autorizada.

Para a defesa, reservar uma pergunta de cada uma das três intenções, uma reformulação e uma ambígua ou fora do escopo. Esses são os cinco desafios A–E do checkpoint. Repetir um caso em tempo real e explicar a resposta. O professor sugere oito minutos, dos quais cinco para apresentação e demonstração e três para perguntas.

O relatório final (§7) tem sete seções de conteúdo. Deve tratar do problema, requisitos e casos de uso, dados, arquitetura, implementação, experimentos e discussão final. Acrescentar fontes, contribuições, identificação da turma e dos integrantes. O mínimo de seis páginas exclui capa, sumário, referências, anexos, telas isoladas, listagens extensas e páginas em branco. A equipe pode usar a formatação sugerida de A4, Arial/Aptos 11–12, espaçamento 1,5 e margens de 2,5 cm.

## Roteiro da defesa em oito minutos

| Tempo | O que mostrar à turma |
|---|---|
| 0:00–0:45 | Apresentar o público, uma situação cotidiana e o objetivo da perspectiva Medo. Explicar por que o tema da frase e a voz da resposta são decisões diferentes. |
| 0:45–1:40 | Mostrar o diagrama no relatório. Usar uma linha do corpus para explicar treino, validação e teste. Mostrar o crédito se a frase veio do Tatoeba. |
| 1:40–3:15 | Abrir `python chatbot.py --emocao medo --debug --sessao nova`. Enviar “Estou com receio da prova de amanhã.”, depois “E depois?”. Mostrar intenção, cenário e indicador de contexto. Abrir outra sessão e enviar só “E depois?” para comparar as saídas. |
| 3:15–4:15 | Abrir a avaliação de Medo e comparar o classificador com o Naive Bayes nos mesmos casos. Ler uma linha reprovada, mostrar o que a pessoa recebeu e indicar a hipótese de correção. |
| 4:15–5:00 | Mostrar como as perspectivas disponíveis responderiam à mesma situação e explicar uma limitação. Cada integrante aponta seu arquivo, teste ou decisão. Quem não falou na demonstração participa das perguntas. |
| 5:00–8:00 | Receber a pergunta inédita do professor. Usar o modo de depuração para explicar o resultado. Se houver falha, identificar o componente a investigar e propor um exemplo novo para testar a correção. |

O [relatório em PDF](relatorio-tecnico.pdf) reúne os dados do experimento selecionado. O [manuscrito](relatorio-implementacao.md) contém o texto editável. Depois de treinar e avaliar outra emoção, instale a dependência opcional com `python -m pip install reportlab` e execute, por exemplo, `python docs/gerar_relatorio.py --emocao alegria --saida docs/relatorio-alegria.pdf`. A configuração padrão produz o relatório de Medo.

## Como conferir os materiais do professor

- O [enunciado arquivado](referencias/enunciado-a3.docx) é idêntico ao DOCX de Downloads. As seções 3–4 estabelecem o escopo e R1–R7, as seções 6–9 detalham marcos e entregas e a seção 10 contém a rubrica.
- A aula *Tecnologias possíveis e conceitos essenciais* tem 23 slides nas versões PDF e PPTX recebidas. Os slides 6–7 tratam de contexto e dados, 14–15 de arquitetura híbrida e fallback, 18–20 de validação e defesa. O slide 22 pede três intenções, duas frases por intenção, escolha da arquitetura, justificativa, exemplo de fallback e critério de teste. O marco 3 pede fluxo, justificativa, comparação com uma alternativa e critérios de fallback. O número dez refere-se às perguntas do público no marco 1.
- O modelo de checkpoint de 11/11/2026 recebido em Downloads é um formulário em branco. A [cópia da equipe](referencias/checkpoint-equipe.docx) contém uma autoavaliação anterior de sete itens concluídos e três em andamento. A ficha é diagnóstica. Para o estado atual, conferir as evidências executáveis, os arquivos de avaliação e as contribuições registradas.
