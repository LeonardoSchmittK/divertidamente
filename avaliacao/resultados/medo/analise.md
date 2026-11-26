# Avaliação da referência Medo

Medo transforma situações cotidianas em sustos teatrais. O Codex treinou e avaliou esse modelo a pedido de davidcrech. Nesta versão, Medo tem pesos próprios. Alegria, Raiva, Tristeza, Nojinho e Ansiedade usam sua própria base de falas e a classificação de referência durante a demonstração. As notas de revisão humana serão registradas pelos integrantes.

## Resultados da versão de entretenimento

| Medida | Referência Medo | Multinomial Naive Bayes |
| --- | ---: | ---: |
| Classificação no teste reservado | 57/66 (86,4%) | 47/66 (71,2%) |
| Macro-F1 das sete classes | 0,869 | 0,710 |
| Recall em ambiguidade e fora do escopo | 9/10 (90%) | Ver métricas por classe |
| Diálogo na API | 13/14 | Avaliado na classificação |
| Cenas coletivas | 8/8 | Avaliado na classificação |

A grade de validação escolheu `C=12` e limiar de aceitação `0,25`. A validação obteve macro-F1 de 0,749 em 61 entradas. O teste reservado tem 28 recuperações específicas e uma reação livre. A [avaliação de classificação](casos.csv) registra rótulos, reações e julgamentos. Os [diálogos](dialogos.csv) incluem retomada de contexto, mudança de assunto e esclarecimento. As [cenas](cenas.csv) medem número de falas, réplicas e ordem. O [JSON](cenas.json) contém os textos e os tempos de exibição. [Métricas completas](metricas.json)

## Reações verificadas

Para “tenho uma prova amanha”, as seis vozes reagiram. Medo recuperou o cenário `prova` e disse “PROVA?! E se der branco logo na primeira questão? E se cair justo o que a gente pulou?! Meu coração já pediu segunda chamada!”. A fala dramatiza um risco imaginado com susto, perguntas rápidas e exagero cômico.

Em “Ganhei a partida no último segundo!”, Alegria pediu confete, Raiva comemorou reclamando do placar, e Medo achou que a tela brilhante anunciava outra fase. Depois das seis reações, Medo pediu a Alegria para deixar o placar salvar. Alegria respondeu com uma dancinha. A API devolveu a sequência completa em uma chamada. O cronograma deu aproximadamente 30 segundos para ler as oito falas no ritmo normal, com ajuste no terminal.

## Falhas observadas

| Caso | O que aconteceu | Hipótese a testar |
| --- | --- | --- |
| `tatoeba-7590858` | “Será que eu vou passar na prova?” caiu em decisões e mudanças. A fala perdeu a referência à prova. | Verificar se expressões de incerteza pesam mais que o tema. Comparar novas perguntas sobre resultado de prova com perguntas sobre escolha. |
| `autoral-cotidiano_vitoria_chefao-1` | “Passei do chefão final depois de uma semana tentando.” caiu em estudos e trabalho. O gancho de jogo ficou indisponível. | Conferir a cobertura de palavras de jogo e comparar sentidos de “passei” em exemplos inéditos de provas e jogos. |
| `tatoeba-9015650` | “Meu irmão e eu não nos damos bem.” caiu em estudos e trabalho. | Testar construções indiretas de conflito familiar com exemplos de desenvolvimento novos. |
| `reformulacao_prova/1` | “O exame da faculdade está chegando e eu já tô de olho no calendário.” saiu como cotidiano e recebeu uma fala geral. | A busca funciona dentro do assunto previsto. Testar novas reformulações acadêmicas na classe de estudos e trabalho. |

Os casos reservados são preservados. A avaliação automática verifica assunto e montagem. A identificação das vozes e o efeito cômico também pedem leitura das saídas, com o registro disponível em [revisao.csv](revisao.csv).
