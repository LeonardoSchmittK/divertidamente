# Plano de conclusão A3 — DivertIA

## Estado atual

O backend contém rotas individuais e agregada, classificação BoW + MLP, geração LSTM, respostas de fallback, validação de entrada, falha isolada, filtro de saída, regra de encaminhamento e avaliação com baseline Naive Bayes. Ansiedade está incluída entre as seis emoções. O frontend permaneceu sem alterações.

O treinamento não pode começar: os dados anteriores foram escritos para o projeto, sem fonte real verificável. Foram retirados dos caminhos operacionais e preservados em `dados_legados_sinteticos/`. O manifesto bloqueia treino, avaliação e carregamento de modelos. Não há resultado de modelo nem demonstração ponta a ponta concluída.

## 1. Liberar dados reais e rastreáveis — bloqueio prioritário

1. Selecionar uma fonte pública ou coleta autorizada que contenha texto originalmente produzido por pessoas, em português brasileiro, com licença/consentimento compatível com uso acadêmico e redistribuição.
2. Confirmar que a fonte atende às três intenções do classificador: estudos/trabalho, relacionamentos e decisões/mudanças. A classificação de emoção isolada não substitui esses rótulos.
3. Garantir cobertura das seis personalidades — Alegria, Raiva, Tristeza, Medo, Nojinho e Ansiedade — sem inferir que um rótulo ausente equivale a uma emoção presente.
4. Encontrar pares reais de entrada/resposta em português para o gerador. Os conjuntos de classificação, conversação e avaliação podem ter fontes diferentes, mas cada registro precisa indicar a origem e a permissão correspondentes.
5. Criar identificador por registro, atribuição da intenção, fonte, licença e forma de seleção. Agrupar mensagens de uma mesma conversa/fonte para evitar que trechos relacionados vazem entre treino, validação e teste.
6. Remover ou anonimizar dados pessoais e conteúdo identificável; registrar revisão humana, consentimento e transformações feitas. Não gerar paráfrases, respostas, ampliações ou exemplos de avaliação para preencher lacunas.
7. Registrar as fontes e hashes no manifesto `emocoes/ORIGEM_DOS_DADOS.json`. Cada arquivo ativo deve apontar para fontes aprovadas; então o validador poderá liberar treino e avaliação.

BRIGHTER, MAIA-DQE e o conjunto de emoções em tweets foram investigados, mas nenhum foi aprovado como solução completa. Os motivos e as referências estão no manifesto e no README.

## 2. Construir os conjuntos finais

- Manter a mesma taxonomia nos seis classificadores: três intenções de conteúdo, `saudacao`, `despedida` e `nao_entendi`.
- Usar registros reais e distintamente rastreáveis nos arquivos ativos `emocoes/<emocao>/dados_treino.json` e `dados_respostas.json`.
- Definir antes do treino um mínimo de exemplos por classe e um critério de balanceamento. O mínimo estrutural de dez padrões por tag e cinco conversas por intenção é apenas um piso técnico; não comprova suficiência estatística.
- Criar pelo menos 20 casos de avaliação reais, separados por fonte/conversa do treino, com intenção esperada revisada por duas pessoas e justificativa para itens ambíguos ou fora de escopo.
- Preservar a separação por grupo de conversa, usuário ou origem antes de expandir pares. Variações derivadas e paráfrases sintéticas não entram como novos dados.
- Executar `python validar_dados.py`; exigir saída sem erros e inspecionar duplicatas exatas e próximas antes de liberar os scripts.

## 3. Definir sucesso e explicar as escolhas de IA

1. Fixar critérios observáveis antes de examinar os resultados: macro-F1 por emoção, recall de `nao_entendi` em casos ambíguos/fora de escopo, qualidade humana da resposta, cobertura do filtro LSTM e latência.
2. Justificar limites mínimos com o tamanho e a composição reais da validação; não adotar uma meta como “95%” sem evidência.
3. Comparar o MLP + BoW com o baseline Multinomial Naive Bayes + BoW já implementado, usando exatamente os mesmos dados de treino, validação e teste, as mesmas classes e o conjunto congelado.
4. Registrar a técnica alternativa descartada e a razão da escolha do pipeline próprio. A organização por integrante explica a divisão do trabalho, mas não constitui justificativa técnica suficiente para seis classificadores independentes.
5. Explicar como divergências de intenção entre emoções são apresentadas. A interface atual mostra uma resposta por emoção; a classificação independente pode divergir, e a regra de comparação precisa ser descrita na defesa.

## 4. Fechar contexto, segurança e qualidade

- R1: mapear `historicoChat` para os últimos seis turnos `role`/`content` no payload do React. Essa alteração não foi aplicada porque a instrução anterior foi manter o frontend. Sem dados contextuais reais de treino, o LSTM não aprenderá a usar esse campo.
- Segurança: revisar os gatilhos lexicais de crise com mensagens consentidas/reais e cenários limítrofes. A resposta deve permanecer fixa, acolhedora, não diagnóstica e apresentar opção humana; testar rotas individual e agregada. A regra atual não detecta todos os casos.
- Gerador: avaliar coerência, repetição, respostas curtas, tokens especiais, adequação emocional e fallback cadastrado. Medir a taxa real de acionamento do filtro após treino.
- Limiar de rejeição: calibrar apenas na validação, comparar com resultados fora de escopo e registrar o custo de falso aceite versus falso fallback. Não usar os casos reservados de teste na calibração.

## 5. Executar e avaliar cada emoção

Após liberação dos dados e ambiente com dependências instaladas, cada integrante executa um ciclo separado:

| Emoção | Treino | Avaliação |
|---|---|---|
| Alegria | `python treinar.py alegria 200 --seed 42` | `python avaliar.py --emocao alegria` |
| Raiva | `python treinar.py raiva 200 --seed 42` | `python avaliar.py --emocao raiva` |
| Tristeza | `python treinar.py tristeza 200 --seed 42` | `python avaliar.py --emocao tristeza` |
| Medo | `python treinar.py medo 200 --seed 42` | `python avaliar.py --emocao medo` |
| Nojinho | `python treinar.py nojinho 200 --seed 42` | `python avaliar.py --emocao nojinho` |
| Ansiedade | `python treinar.py ansiedade 200 --seed 42` | `python avaliar.py --emocao ansiedade` |

Para cada ciclo, conservar configuração e hashes dos dados, curvas de treino/validação, CSV de previsões, métricas do MLP e do Naive Bayes, limiar de fallback, tempo, filtro LSTM e revisão humana. Analisar falsos positivos, falsos fallbacks, erros por intenção e pelo menos uma saída textual problemática. Não trocar o conjunto de teste para melhorar uma métrica.

## 6. Validar o produto de ponta a ponta

1. Instalar as dependências listadas em `requirements.txt` e confirmar a versão efetivamente instalada de Python/TensorFlow.
2. Treinar um modelo de desenvolvimento com a base real; subir Flask; validar `/api/emocoes`, rota individual, rota agregada, entrada inválida, ausência de modelo, falha isolada, fallback e encaminhamento de crise.
3. Rodar o React contra a API e conferir que as seis respostas, estados parciais e erros aparecem corretamente. Esse smoke test não foi executado neste ambiente: Flask, Flask-CORS, TensorFlow e `node_modules` não estão instalados.
4. Se contexto for requisito demonstrável, aplicar a pequena mudança do payload no React e executar novo smoke test. Se a interface não for alterada, declarar com precisão que o backend aceita contexto, mas a experiência atual não o transmite.
5. Confirmar a inicialização do professor sem treino: incluir pesos produzidos a partir das fontes aprovadas no pacote de entrega, ou fornecer um processo reprodutível para gerá-los antes da demonstração.

## 7. Completar evidências da disciplina e limpar a entrega

- **Etapa 1:** documentar o problema real, o público e pelo menos dez perguntas levantadas com pessoas ou fontes válidas; definir como o sucesso será observado.
- **Etapa 3:** registrar fluxograma, técnica principal, baseline, alternativa descartada e os dez itens de investigação/decisão requeridos no enunciado.
- **R5/R6:** entregar casos, saídas esperadas e obtidas, acerto/erro, matriz de confusão, acurácia, precisão, recall, macro-F1, cobertura/fallback, latência e análise humana; descrever pelo menos três erros concretos.
- **R7 e equipe:** conciliar os nomes divergentes do checkpoint e das atribuições, registrar contribuição verificável de cada integrante e guardar a autorização escrita do professor para seis pessoas.
- **Relatório:** produzir ao menos seis páginas efetivas de conteúdo, separando método, evidências e limitações; não declarar resultados que não foram obtidos.
- **Apresentação:** demonstrar cenário típico, paráfrase real, fallback, crise e estado parcial; apresentar métricas e limitações observadas.
- **Privacidade e reprodutibilidade:** revisar assets, segredos, pesos e metadados; remover artefatos locais antigos sem proveniência do pacote final; fornecer ambiente e pesos que o professor consiga carregar.
- **Histórico:** `base_conhecimento.json` foi removido da árvore atual, mas permanece em commits antigos. A remoção de um arquivo do histórico exigiria reescrita do Git e não foi feita. A interface ainda contém fatos pessoais estáticos; a revisão visual segue pendente pela restrição de não alterar o frontend.

## Marco de liberação

O primeiro marco é aceitar uma fonte real licenciada e suficiente para as seis emoções, intenções, pares de resposta e casos de avaliação. Até isso acontecer, a validação deve continuar falhando e nenhum peso ou resultado deve ser tratado como entrega válida. Depois desse marco, os seis treinos e avaliações podem ser distribuídos; documentação final e defesa vêm após a consolidação dos resultados.
