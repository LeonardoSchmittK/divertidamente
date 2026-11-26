# Plano de conclusão da A3

## Estado

O protótipo tem backend Flask, interface React, seis pipelines emocionais, classificador BoW + MLP, gerador LSTM, respostas de fallback, filtro de saída, encaminhamento lexical de crise e avaliador com baseline Naive Bayes. Ansiedade está incluída. Os dados anteriores eram sintéticos e foram removidos dos caminhos de treino e avaliação.

O bloqueio atual é a ausência de fontes reais aprovadas. Treino, avaliação e carregamento de modelos permanecem bloqueados pelo manifesto `emocoes/origem_dos_dados.json`. A API e a interface ainda não passaram por teste ponta a ponta; o frontend não transmite contexto.

## 1. Aprovar as fontes

- Selecionar dados reais em português brasileiro, com licença ou consentimento compatível com uso acadêmico e redistribuição.
- Confirmar cobertura de estudos/trabalho, relacionamentos e decisões/mudanças, além das seis emoções: Alegria, Raiva, Tristeza, Medo, Nojinho e Ansiedade.
- Obter pares reais de mensagem e resposta para o LSTM. Dados de classificação, geração e avaliação podem vir de fontes distintas.
- Registrar fonte, licença, autorização, método de coleta, revisão, anonimização e hash por arquivo e por registro.
- Separar treino, validação e teste por conversa, pessoa ou fonte. Manter pelo menos 20 casos de teste reais, revisados e independentes.
- Atualizar `emocoes/origem_dos_dados.json` e confirmar que `python validar_dados.py` termina sem erros.

BRIGHTER, MAIA-DQE e Portuguese Emotion Recognition — Weak Supervision foram avaliados. As limitações de cobertura, idioma, resposta conversacional ou redistribuição estão registradas no manifesto e no README.

## 2. Preparar os conjuntos

- Manter uma taxonomia comum nos seis classificadores: `estudos_trabalho`, `relacionamentos`, `decisoes_mudancas`, `saudacao`, `despedida` e `nao_entendi`.
- Preencher `emocoes/<emocao>/dados_treino.json` e `dados_respostas.json` somente com entradas rastreáveis e aprovadas.
- Garantir pelo menos dez padrões por intenção e cinco pares conversacionais por intenção como piso estrutural; definir suficiência com base na distribuição real.
- Revisar rótulos e respostas com duas pessoas. Registrar divergências e decisões de anotação.
- Remover duplicatas exatas e próximas entre as partições. Não usar paráfrases, ampliações ou respostas geradas como novas amostras.
- Revisar os casos de teste para incluir entradas típicas, paráfrases reais, ambiguidades e mensagens fora de escopo.

## 3. Fixar critérios e comparação

- Definir metas antes do treino para macro-F1 por emoção, recall de `nao_entendi`, qualidade humana das respostas, taxa de fallback do LSTM e latência.
- Comparar BoW + MLP e BoW + Multinomial Naive Bayes nos mesmos dados, classes e partições.
- Registrar a alternativa descartada e a justificativa técnica dos seis classificadores independentes. A divisão por integrante, isoladamente, não justifica o desenho.
- Documentar a apresentação de intenções divergentes entre emoções. A interface atual mostra as respostas independentes.
- Calibrar o fallback só na validação; reservar o teste para a avaliação final.

## 4. Fechar contexto, segurança e qualidade

- Contexto: integrar `historicoChat` ao campo `contexto` no payload React. O backend já aceita até seis turnos e 2.400 caracteres; a mensagem aceita até 2.000 caracteres.
- Contexto: reunir exemplos reais com histórico e resposta correspondente antes de treinar o LSTM para uso contextual.
- Crise: avaliar os gatilhos lexicais com mensagens autorizadas e casos limítrofes; testar as rotas individual e agregada. A resposta fixa encaminha para SAMU 192, UPA/pronto-socorro, pessoa de confiança e CVV 188.
- Gerador: avaliar coerência, adequação emocional, repetição, comprimento e fallback cadastrado. Medir a taxa de rejeição do filtro.
- Limiar: medir falsos aceites e falsos fallbacks na validação, incluindo mensagens fora do escopo.

## 5. Treinar e avaliar as seis emoções

Executar um ciclo independente para cada emoção, com a mesma semente e configuração:

| Emoção | Treino | Avaliação |
|---|---|---|
| Alegria | `python treinar.py alegria 200 --seed 42` | `python avaliar.py --emocao alegria` |
| Raiva | `python treinar.py raiva 200 --seed 42` | `python avaliar.py --emocao raiva` |
| Tristeza | `python treinar.py tristeza 200 --seed 42` | `python avaliar.py --emocao tristeza` |
| Medo | `python treinar.py medo 200 --seed 42` | `python avaliar.py --emocao medo` |
| Nojinho | `python treinar.py nojinho 200 --seed 42` | `python avaliar.py --emocao nojinho` |
| Ansiedade | `python treinar.py ansiedade 200 --seed 42` | `python avaliar.py --emocao ansiedade` |

Arquivar hashes dos dados, configuração, curvas, previsões, métricas dos dois classificadores, limiar, latência, taxa de filtro e avaliação humana. Registrar erros por intenção e pelo menos uma resposta inadequada por emoção. Manter o conjunto de teste congelado.

## 6. Validar a aplicação

- Instalar `requirements.txt` e registrar versões de Python, TensorFlow e Node.js.
- Iniciar Flask com os modelos aprovados; testar `/api/emocoes`, rotas individual e agregada, entrada inválida, modelo ausente, falha isolada, fallback e encaminhamento de crise.
- Iniciar o React contra a API; validar seis respostas, estados parciais e erros. Repetir o teste ponta a ponta após a integração de contexto.
- Executar o build do frontend e confirmar que a inicialização do professor está documentada.
- Incluir pesos reproduzíveis no pacote de entrega ou fornecer instruções reproduzíveis para gerá-los a partir das fontes aprovadas.

Flask, Flask-CORS, TensorFlow e `front/node_modules` não estavam instalados na auditoria atual. Nenhum teste ponta a ponta foi concluído.

## 7. Completar a entrega acadêmica

- **Demanda:** apresentar o problema validado, o público, dez perguntas de investigação e critérios observáveis de sucesso.
- **Etapa 3:** incluir fluxograma, técnica principal, baseline, alternativa descartada e dez decisões ou perguntas do roteiro da disciplina.
- **R5/R6:** apresentar os casos, saídas esperadas e obtidas, matriz de confusão, acurácia, precisão, recall, macro-F1, cobertura de fallback, latência e revisão humana. Descrever pelo menos três erros concretos.
- **Equipe:** conciliar os nomes e atribuições divergentes no checkpoint; registrar seis integrantes e anexar a autorização do professor para a exceção ao limite padrão de quatro pessoas.
- **Relatório e defesa:** produzir relatório com pelo menos seis páginas de conteúdo, contribuições individuais e apresentação com cenário típico, entrada inédita, fallback, crise, estado parcial, métricas e limitações.
- **Privacidade:** revisar dados, metadados, pesos, interface e histórico Git antes da entrega. `base_conhecimento.json` permanece em commits antigos; a interface ainda contém fatos pessoais estáticos.

## Marco de liberação

O treino começa após aprovação das fontes e validação dos conjuntos. A entrega final exige os seis ciclos de treino e avaliação, teste ponta a ponta, evidências acadêmicas, lista conciliada da equipe e autorização arquivada. Até a aprovação das fontes, os scripts bloqueiam treino, avaliação e carregamento de pesos.
