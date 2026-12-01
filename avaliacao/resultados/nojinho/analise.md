# Análise individual — Nojinho

**Responsável:** sabrina aquino

## Objetivo e alterações

Personalizar Nojinho como uma voz crítica e bem-humorada, exigente com estilos, sabores e escolhas, sem humilhar pessoas. Foram reescritas as 19 reações de cenário, seis reações gerais e as quatro falas de continuidade. Foram acrescentados 38 sinais autorais (dois por cenário), ampliando a base de 26 para 64 sinais. As partições compartilhadas, os gabaritos e os arquivos das outras emoções foram preservados. Não foram copiadas frases reservadas para os sinais.

## Treinamento e avaliação

A versão utilizada é a `main` do ZIP fornecido, commit 39b67ef44404d837f470f6d0a4907671138f3fda. O classificador usa regressão logística e TF-IDF; as reações vêm de recuperação de falas, não de geração LSTM. A validação de dados passou para todas as seis emoções. O comando `python treinar.py nojinho --seed 42` gerou `modelo.json`, com C=12, limiar=0,25 e macro-F1 de validação de 0,749. Ambiente do treinamento inicial: Python 3.13.5, scikit-learn 1.8.0, NumPy 2.3.5 e SciPy 1.17.0. A avaliação oficial foi executada no Windows com Python 3.12.2 e scikit-learn 1.8.0, em 30/11/2026.

| Medida | Nojinho | Naive Bayes |
|---|---:|---:|
| Acurácia no teste reservado | 57/66 (86,36%) | 47/66 (71,21%) |
| Macro-F1 no teste | 0,869 | 0,710 |
| Diálogos, avaliação oficial | 13/14 | — |
| Cenas, avaliação oficial | 8/8 | — |

A classificação coincide com a referência Medo, pois usa as mesmas partições e o mesmo método. As novas falas e sinais personalizam a recuperação, não os rótulos do classificador compartilhado.

A avaliação oficial (`avaliar.py --emocao nojinho`) confirmou os resultados preliminares do núcleo. A mediana de latência da classificação foi 1,337 ms e o percentil 95 foi 1,628 ms. A avaliação de cenas confirmou a sequência esperada, inclusive o encaminhamento neutro sem reações humorísticas no caso de risco. A avaliação automática não substitui a revisão humana do humor, da pertinência e do ritmo de leitura. A interface web não foi verificada manualmente. O gabarito compartilhado menciona Medo em alguns registros; a revisão considera a identidade de Nojinho sem alterar esse gabarito.

## Exemplo verificado

**Entrada:** Ganhei a partida no último segundo!

**Resposta:** Vitória no jogo com estilo! Essa merece print sem uma única marca de dedo na tela.

A fala reconhece a vitória e expressa a exigência estética de Nojinho, sem depreciar o jogador. A cena apresentou seis reações e duas réplicas, na ordem esperada, com duração programada de 32,44 segundos. As réplicas desta cena são de Medo e Alegria, conforme o roteiro compartilhado. No caso de comida estranha, Nojinho participa diretamente das réplicas.

**Continuação:** Contem mais!

**Resposta:** E tem mais dessa história? Meu radar de bom gosto continua ligado; quero saber o próximo detalhe.

A avaliação oficial confirmou que o sistema manteve o contexto e o cenário `jogo_vitoria`, embora a fala de continuidade seja genérica, pois o projeto seleciona continuações por intenção, não por cenário. Essa limitação pode ser discutida como melhoria futura do código compartilhado.

## Problema encontrado e investigação proposta

“O exame da faculdade está chegando e eu já tô de olho no calendário.” foi classificado como `cotidiano`, em vez de `estudos_trabalho`, e o teste de reformulação da prova não passou. Como a recuperação funciona dentro da classe reconhecida, novos sinais por si só não resolvem a falha de classificação. Sugere-se investigar o peso das expressões acadêmicas em novas frases de desenvolvimento e discutir com a equipe a ampliação da base de treino, sem alterar os exemplos congelados de teste.

## Cena para demonstração

Entrada: “Pedi pizza e veio com um recheio esquisito.” A reação inicial de Nojinho foi “Comida é assunto sério! Meu comitê de sabor, textura e apresentação já está de prontidão.” Após a reação de Alegria, Nojinho replicou: “Alegria, pra você essa mistura é uma aventura. Pra mim é uma coisa que olha de volta.” A cena registrou seis reações, duas réplicas e duração programada de 32,02 segundos. A réplica é pertinente, embora a reação inicial seja genérica e possa mencionar o recheio estranho de forma mais direta.

## Revisão das respostas

A planilha de revisão devolvida contém 14 casos identificados pela responsável, com notas inicialmente sugeridas por IA. As médias registradas são: pertinência 4,50/5 (14 casos), identidade emocional 4,46/5 (13 casos), entretenimento 3,69/5 (13 casos) e respeito 5,00/5 (14 casos). No encaminhamento de segurança, identidade emocional e entretenimento não se aplicam e permanecem em branco. As justificativas mantêm a identificação de sua origem assistida. A responsável deve confirmar a concordância com as notas e justificativas antes da entrega.

## Próximos passos

Integrar a contribuição na branch combinada com a equipe. A interface web não foi verificada manualmente e nenhuma alteração foi publicada no repositório remoto.
