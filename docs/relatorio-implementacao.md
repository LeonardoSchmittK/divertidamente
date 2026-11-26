# DivertIA

Relatório técnico da A3 de Inteligência Artificial. [PDF com os resultados](relatorio-tecnico.pdf) e [roteiro de defesa](plano-a3.md).

## 1. Introdução e problema

Uma pessoa ganha a partida no último segundo e corre para contar. No DivertIA, essa única frase dá a deixa para seis personagens. Alegria já imagina a cerimônia de premiação. Medo desconfia que o placar ainda possa mudar. Raiva continua discutindo o lance anterior. Quando um deles responde diretamente a outro, o usuário acompanha a pequena discussão que seu relato provocou.

O produto é um chatbot de entretenimento em português dirigido ao público jovem. Sua proposta é transformar histórias curtas de jogos, escola, amizades e rolês em cenas cômicas. Uma mesma situação precisa alimentar seis leituras intencionalmente exageradas e contrastantes. A emoção é uma característica da personagem. O usuário pode contar a vitória sem dizer como se sentiu e ainda assim obter reações das seis vozes.

### Demanda de uso

O trabalho parte de um cenário de produto simulado. O público quer contar algo numa frase e ver o que os personagens fazem com aquilo. Se as seis vozes repetem a mesma opinião, há pouco motivo para existir um elenco. Se todas falam ao mesmo tempo ou a réplica antecede a fala que a motivou, perde-se a piada. O problema de projeto inclui, portanto, a interpretação do texto, a variedade da escrita e a ordem de leitura.

O marco inicial reúne dez perguntas simuladas em docs/plano-a3.md. Elas cobrem quatro demandas de conteúdo e uma continuação de conversa. A utilidade pode ser testada observando se o sistema reconhece o acontecimento, se as reações preservam um detalhe dele e se o leitor identifica quem retrucou a quem. A hipótese de que os jovens gostariam dessa experiência requer avaliação humana. O relatório apresenta evidência técnica do protótipo e os critérios para essa escuta.

## 2. Requisitos e experiência do usuário

Na interação principal, a pessoa escreve um acontecimento cotidiano. O sistema interpreta o assunto, busca um cenário e devolve as reações. Alguns ganchos admitem réplicas em que uma personagem interpela outra. A API preserva também as respostas individuais, o que permite inspecionar uma voz ou conferir se a montagem atribuiu cada texto ao personagem certo.

| Entrada simulada | O que a cena precisa preservar |
|---|---|
| “Virei o placar no último segundo!” | A vitória apertada é o assunto comum. A euforia de uma voz pode provocar a desconfiança de outra. |
| “Fui apresentar o seminário e apareceu o slide errado.” | O gancho é a apresentação. O exagero pode transformar a troca de slides em um escândalo imaginário. |
| “Mandei no grupo da família o áudio que era só para a minha amiga.” | As vozes podem discordar sobre a dimensão do constrangimento sem inventar que alguém já ouviu o áudio. |
| “Estou pensando em mudar de cidade. E o meu grupo?” | A mudança e a convivência competem pela atenção. Uma reação pertinente retoma ao menos um dos fatos que a frase oferece. |

### O que muda após a primeira mensagem

“E depois?” funciona de forma diferente depois de uma partida e numa sessão vazia. Na primeira, uma continuação reconhecida resgata a fala recente da pessoa. Na segunda, uma pergunta tão curta pode exigir mais contexto. Se a nova mensagem anuncia que a pizza chegou, o assunto novo deve orientar a próxima cena. A continuidade limitada basta para esse tipo de brincadeira sem transformar a conversa em um perfil permanente da pessoa.

Há ainda um caminho para declarações compreensíveis fora dos cenários conhecidos. O sistema pode produzir uma reação livre e manter o rótulo de assunto desconhecido. Perguntas obscuras ou factuais fora de contexto podem receber um pedido de esclarecimento. Expressões explícitas de risco cobertas pelas regras interrompem a encenação. O produto tem escopo de entretenimento e esse encaminhamento dispensa efeitos cômicos.

## 3. Dados e base de falas

A base de classificação responde a “que tipo de acontecimento foi contado?”. A base de cenários responde a “qual foi o detalhe mais reconhecível?”. As bases de personagens respondem a “o que cada voz diz quando acontece isso?”. Separar esses materiais permite acrescentar outra reação para uma vitória sem alterar o rótulo da declaração que a motivou.

<!-- dados -->

### Origem e preparação

As entradas públicas são frases originais do Tatoeba selecionadas em português, com referência à publicação e atribuição por registro. O catálogo registra as exportações utilizadas, a licença CC BY 2.0 FR e os hashes. Os grupos, as partições e os rótulos pertencem ao projeto. O Tatoeba fornece material linguístico de um corpus de aprendizagem de idiomas. Sua origem não comprova que um jovem disse a frase numa conversa de entretenimento. [Downloads do Tatoeba](https://tatoeba.org/pt-br/downloads)

Outras entradas foram elaboradas com apoio de IA em cenários fictícios. Os 72 registros de cotidiano são simulados e 109 das 125 frases públicas vieram de um só perfil. Isso limita a variedade de vocabulário que o teste representa. As partições separam famílias de formulações. A curadoria verifica duplicações e semelhança de grafias para reduzir o risco de ensinar uma frase no treino e pontuar por uma versão quase igual no teste.

### Cobertura do cotidiano

Vitória e derrota num jogo são ganchos diferentes mesmo quando compartilham palavras como “placar”, “partida” e “fase”. O recuperador também pode procurar rolê, comida, imprevisto, conquista e susto. Nas outras classes, a base conserva situações como prova, conflito e mudança de curso. O rótulo de assunto é mais amplo que o gancho. Uma previsão correta de “cotidiano” pode ainda produzir a cena errada se a busca confundir uma derrota com uma vitória.

## 4. Arquitetura e montagem da cena

O protótipo usa uma arquitetura híbrida. Regras explícitas tratam risco e continuação. Um classificador supervisionado interpreta a intenção. Uma busca por similaridade seleciona o cenário entre os compatíveis. A montagem organiza as falas e decide quando uma réplica cabe no roteiro. É possível examinar a primeira decisão que divergiu da expectativa, mesmo quando o texto final parece natural.

<!-- fluxo -->

### Classificação e recuperação

O treino transforma palavras, pares de palavras e fragmentos de três a cinco caracteres em vetores TF-IDF. A ponderação distingue termos frequentes em todo o corpus de termos mais informativos para um assunto. A regressão logística aprende pesos para separar as sete classes. A validação escolhe a regularização e o limiar de aceitação. O classificador estima o tema do relato. A voz do Nojinho ou da Tristeza vem da base de falas associada à personagem.

Dentro de uma intenção aceita, a busca compara a consulta com expressões que sinalizam cada cenário. Se o cenário tem evidência suficiente, seleciona-se a fala específica. Se apenas a intenção está clara, a base também contém uma reação mais geral. A técnica anterior, um gerador LSTM, exigiria exemplos suficientes para aprender a redigir seis vozes. Com recuperação, quem escreve o roteiro controla vocabulário e duração de cada fala. O custo é repetir textos quando diferentes relatos acionam o mesmo gancho.

### Referência e treinos individuais

A referência entregue é o modelo próprio de Medo. As cinco outras vozes podem aparecer na demonstração usando esse mesmo classificador para interpretar a entrada. Cada qual recupera sua fala na própria base. A saída distingue o modo com peso próprio do modo com peso de referência. Treinar outras cópias sobre os mesmos dados, parâmetros e semente pode reproduzir a mesma classificação. A contribuição específica de cada integrante pode estar na escrita, na seleção de cenários e na avaliação da sua voz, além do seu treino verificável.

## 5. Implementação e reprodução

O aplicativo usa Python no backend, Flask na API, scikit-learn na vetorização e classificação e SQLite para a memória local. O terminal percorre a mesma rota de processamento da API. É possível demonstrar a aplicação, inspecionar a saída e repetir o experimento pelo terminal. A instalação, a escolha de versão e os comandos para executar e testar estão no README. O guia docs/treinamento.md orienta a preparação e o treino de cada personagem.

| Componente | Decisão que pode ser inspecionada |
|---|---|
| modelo_emocao.py | Aprende a distinguir intenções e recupera uma fala pelo cenário. O modelo salvo fica associado à versão dos dados do treino. |
| nucleo_chatbot.py | Aplica as regras prioritárias, monta a consulta com contexto e determina o tipo de resposta da personagem. |
| memoria_conversa.py | Usa uma chave composta de sessão e emoção para guardar uma janela recente em SQLite. |
| servidor.py e chatbot.py | Expõem a resposta individual e a cena do elenco. O terminal controla a cadência de exibição. |
| cena_emocoes.py | Escolhe o roteiro compatível, identifica o destinatário de cada réplica e calcula os tempos dos eventos. |
| treinar.py e avaliar.py | Ajustam o modelo e, em etapa separada, aplicam a versão resultante aos casos reservados. |

### De uma previsão a uma fala

<!-- codigo -->

O trecho mostra onde uma continuação pode recuperar o assunto anterior e onde esse texto entra no classificador. Em uma sessão persistente, a janela considera até seis mensagens, com até 600 caracteres por mensagem e 2.400 no total. O identificador da sessão permite retomá-la após reiniciar o processo. A interação temporária e a exclusão da sessão atendem a usos em que o histórico pode ser descartado.

### Tempo e destinatário

A resposta agregada contém a cena completa, com gancho, eventos e duração em milissegundos. Cada evento identifica quem fala, o texto, o início e a duração. Uma réplica também identifica o alvo. O motor prevê 210 ms por palavra, com mínimo de 1.600 ms por fala. Reserva 420 ms entre reações e 260 ms antes de cada réplica. A API devolve tudo na mesma requisição. O terminal oferece ritmo normal, rápido, pausado ou instantâneo. O tempo cênico e a latência da requisição são medidas distintas.

## 5.1 Seis vozes para uma vitória

O quadro reproduz a cena obtida pela rota agregada no caso de teste de vitória. A ordem, o texto, o alvo das réplicas e os tempos vêm dos eventos registrados na avaliação, que podem ser consultados integralmente em cenas.json. Os instantes são relativos ao início da cena.

<!-- vozes -->

Para avaliar o contraste, cubra os nomes e leia as falas em sequência. O leitor pode atribuir a comemoração, o protesto ou a suspeita à personagem que melhor corresponde à fala. Duas frases que poderiam ser trocadas sem alterar o efeito são candidatas a reescrita. Em seguida, leia a cena montada com seus nomes e intervalos. Uma réplica deve fazer referência ao ponto que o outro acabou de levantar. O limite de duas réplicas preserva espaço para as seis reações principais.

O julgamento depende do contexto. Repetir uma frase curta pode funcionar como bordão numa cena e cansar em três partidas consecutivas. Uma reação exagerada pode ser pertinente mesmo quando a personagem tira uma conclusão absurda, desde que continue claro qual acontecimento provocou o exagero. São critérios de leitura humana. A comparação automática entre rótulos avalia outra parte da experiência.

## 6. Experimentos e avaliação

O experimento separa o ajuste do classificador, a escolha dos parâmetros e o teste. O vocabulário e os pesos usam a partição de treino. Os parâmetros de regularização e o limiar são selecionados na validação. O conjunto reservado é usado para comparar a regressão logística com Naive Bayes multinomial sobre contagens de palavras. As duas versões recebem as mesmas entradas. Uma diferença de desempenho mede a combinação da representação e do algoritmo.

<!-- metricas -->

### Como interpretar os números

A acurácia é a fração de previsões de intenção iguais ao gabarito. O macro-F1 atribui o mesmo peso a cada classe, combinando a precisão e a cobertura de seus exemplos. A taxa calculada pelo rótulo de esclarecimento abrange entradas que podem seguir rotas de saída diferentes, inclusive reação livre. Para saber o que o usuário recebeu é preciso abrir a linha correspondente e conferir o tipo e o texto obtido.

A tabela de casos guarda entrada, expectativa, resposta efetiva e julgamento de intenção. A tabela de diálogos permite verificar persistência de sessão, mudança de assunto e acerto de cenário em vários turnos. A evidência de cena deve conferir quantidade e ordem das reações, associação de cada réplica ao alvo e progressão dos tempos. Esses critérios medem propriedades observáveis. O humor, a legibilidade percebida e a distinção entre as seis vozes exigem leitura das respostas e registro das observações.

## 6.1 Falhas observadas

<!-- falhas -->

### Como testar uma correção

Uma intenção errada pode encaminhar toda a cena ao conjunto errado de ganchos. Se o assunto estiver correto, mas as seis personagens comemorarem uma derrota, o primeiro suspeito é a recuperação do cenário. Se apenas uma voz parecer deslocada, vale conferir o texto daquela personagem e sua relação com o gancho. Se o problema só surgir durante a leitura em conjunto, inspecionar o destinatário, a posição da réplica e os tempos dos eventos.

Preservar o ID e a saída anterior permite verificar se um caso específico foi corrigido. Esse reteste por si só não demonstra que o produto generaliza melhor. Para avaliar ganho, elaborar grupos independentes com expressões diferentes, congelar as novas expectativas antes do treino e comparar as versões também nesses exemplos. Na etapa de revisão humana, registrar se a mudança melhorou a cena quando as falas são lidas em sequência.

## 7. Discussão e conclusão

O DivertIA tem dois compromissos com o jovem que conta a história. As seis vozes devem reconhecer em que confusão ele se meteu e cada uma precisa encontrar uma reação própria. Um pedido de esclarecimento é adequado quando falta informação para uma cena. Em um relato aberto, uma reação livre pode dar continuidade à brincadeira sem inventar um acontecimento específico que a pessoa não mencionou.

A arquitetura local permite verificar qual modelo interpretou a frase, qual cenário venceu a busca e de onde veio a fala. Ela também explicita a diferença entre seis personagens em cena e seis pesos treinados separadamente. Para apresentar o elenco completo, basta que as bases estejam disponíveis e que a origem do classificador fique visível. Para afirmar que um integrante treinou e avaliou a sua versão, é preciso apresentar o registro dessa execução e a contribuição que ele consegue explicar.

### O que falta para avaliar o entretenimento

Uma leitura com jovens pode usar situações fictícias propostas pelos participantes. Depois de mostrar a cena, pedir que apontem qual fala recordam, se perceberam quem recebeu cada réplica e se alguma voz poderia ser confundida com outra. Repetir com um assunto desconhecido ajuda a avaliar quando a reação livre mantém a brincadeira e quando a pessoa preferiria reformular o relato. A amostra e as respostas efetivamente obtidas devem acompanhar qualquer conclusão sobre o público.

O vocabulário do corpus pode envelhecer e gírias locais podem selecionar um gancho impreciso. Novos exemplos de recuperação ampliam a cobertura. Testar partidas consecutivas revela repetições que uma avaliação mensagem a mensagem deixaria passar.

## Referências e contribuições

### Materiais da disciplina

Professor Marcelo da Silva. Projeto integrador de Inteligência Artificial, A3 de 40 pontos, §§3–10. Aula “Tecnologias possíveis e conceitos essenciais”, slides 6–7, 14–15 e 18–20. Checkpoint técnico de 11/11/2026, seções 1–5. O enunciado e o checkpoint da equipe estão em docs/referencias. O plano apresenta a rubrica, as dez perguntas simuladas e o roteiro da demonstração.

### Fontes e bibliotecas

Tatoeba. Frases originais, crédito por sentença e versões das exportações em dados/fontes.json e dados/intencoes.json. [Arquivos do corpus](https://tatoeba.org/pt-br/downloads) e [licença CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/).

Scikit-learn. [Extração de atributos](https://scikit-learn.org/stable/modules/feature_extraction.html), [regressão logística](https://scikit-learn.org/stable/modules/linear_model.html) e [Naive Bayes multinomial](https://scikit-learn.org/stable/modules/naive_bayes.html). SQLite. [Documentação de transações](https://sqlite.org/lang_transaction.html).

### Autoria e uso de IA generativa

O responsável por Medo definiu a proposta de entretenimento, as seis reações exageradas, as interações entre personagens e a separação dos treinos da equipe. O professor autorizou a composição de seis integrantes, conforme informado pelo grupo. A identificação da turma, a lista reconciliada de nomes e as contribuições individuais ainda devem ser preenchidas pela equipe com evidências reais.

O Codex auxiliou na seleção e organização dos exemplos, redação de entradas simuladas e falas, implementação, execução dos testes e preparação deste relatório. Os campos de fonte distinguem as entradas públicas dos exemplos elaborados com apoio de IA. O repositório permite inspecionar dados, código e medições. A confirmação humana da qualidade das cenas, a identificação de quem fez cada parte e a explicação durante a defesa cabem à equipe.
