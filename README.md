# DivertIA

Mande uma situação e veja seis personagens reagirem. Alegria faz festa, Raiva se indigna, Medo ouve sirenes, Nojinho torce o nariz, Tristeza faz drama e Ansiedade já imaginou o próximo episódio. Em cenas como uma vitória no jogo, as emoções também respondem umas às outras. É um chatbot de entretenimento para público jovem, com humor e perspectivas ficcionais sobre a mesma mensagem.

## Rodar a primeira cena

No Windows, use Python 3.12 de 64 bits. Se a pasta `.venv` já existir, comece pela instalação das dependências. [Downloads do Python](https://www.python.org/downloads/)

~~~powershell
py -3.12 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt
& $python chatbot.py
~~~

Experimente **Ganhei a partida no último segundo!** e em seguida **Contem mais!**. O terminal mostra as falas na ordem e aguarda entre elas. Use `--ritmo rapido`, `--ritmo pausado` ou `--ritmo instantaneo` para ajustar a leitura. `--emocao medo --debug` mostra a voz de referência isoladamente. Para macOS ou Linux, crie o ambiente com `python3.12 -m venv .venv` e use `.venv/bin/python`.

Medo tem pesos próprios treinados e publicados. As outras cinco vozes funcionam na demonstração com suas bases de falas e a classificação de Medo. Cada integrante ainda treina e valida sua perspectiva. O [passo a passo individual](docs/treinamento.md) começa pela base pronta e indica os arquivos que cada pessoa deve entregar.

## API e ritmo da cena

Execute `& $python servidor.py` para abrir a API em `http://127.0.0.1:5000`.

| Rota | Operação |
| --- | --- |
| `GET /api/emocoes` | Mostra disponibilidade e `modo_modelo` de cada voz. `base` usa a referência e `treinado` indica pesos próprios. |
| `POST /api/pensamento` | Recebe uma mensagem e devolve `respostas` por emoção e a sequência em `cena`. |
| `POST /api/pensamento/emocao/<emocao>` | Retorna uma reação individual. |
| `POST /api/sessoes` | Cria uma sessão e devolve o UUID `sessao_id`. |
| `DELETE /api/sessoes/<sessao_id>` | Apaga a sessão e seu contexto. |

~~~powershell
$api = 'http://127.0.0.1:5000/api'
$sessao = (Invoke-RestMethod "$api/sessoes" -Method Post).sessao_id
$json = @{ pensamento = 'Ganhei a partida no último segundo!'; sessao_id = $sessao } | ConvertTo-Json
$cena = Invoke-RestMethod "$api/pensamento" -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($json))
$cena.cena.eventos | Format-Table tipo, emocao, alvo, inicio_ms, duracao_ms, texto
Invoke-RestMethod "$api/sessoes/$sessao" -Method Delete
~~~

`cena.eventos` é a lista em ordem de exibição. Cada elemento inclui `tipo` (`reacao` ou `replica`), `emocao`, `texto`, `inicio_ms` e `duracao_ms`. A réplica indica também `alvo`. `cena.gancho` identifica o cenário que disparou o diálogo, quando houver. `cena.duracao_ms` é o fim do último evento. O tempo recomendado é proporcional à fala, com 210 ms por palavra e mínimo de 1.600 ms. A API devolve a sequência imediatamente. O terminal aplica os tempos e a futura interface pode usar o mesmo cronograma.

`pensamento` aceita até 2.000 caracteres. O `sessao_id` é opcional. Com ele, o SQLite guarda até seis turnos e 2.400 caracteres por sessão e emoção, até 600 por turno. `contexto` continua aceitando itens como `{"papel":"user","texto":"..."}` em chamadas avulsas. Rode o terminal com `--sessao nova` e depois `--sessao UUID` para reaproveitar uma conversa entre processos. O arquivo padrão é `var/memoria.sqlite3` e pode ser escolhido via `DIVERTIA_MEMORIA_DB`. A exclusão de sessão é explícita.

O React pode integrar o agregado para exibir a cena inteira e enviar o UUID da sessão a cada mensagem. A rota individual continua atendendo o contrato atual.

## Como o chatbot decide

1. A validação confere a entrada. Uma regra prioritária reconhece algumas declarações explícitas de risco e devolve encaminhamento, com a cena vazia.
2. A regressão logística classifica o assunto a partir de TF-IDF de palavras e caracteres. As quatro categorias de conteúdo são cotidiano, estudos e trabalho, relações e decisões. Saudações, despedidas e mensagens com informação insuficiente têm rotas próprias.
3. A recuperação por similaridade compara a entrada a sinais de cenários. Cada emoção tem seus próprios sinais e falas. Afirmações sem categoria aceita podem produzir uma reação livre, e entradas curtas ou perguntas incompreendidas pedem contexto em personagem.
4. O motor encadeia as seis reações. Um cenário com roteiro recebe até duas réplicas se houver convergência entre as vozes e as falas envolvidas forem do mesmo assunto.

A base tem **398 entradas versionadas**, entre 271 de treino, 61 de validação e 66 de teste. Há 125 frases humanas do Tatoeba e 273 exemplos simulados com apoio de IA. As seis vozes cobrem 19 cenários. Nove deles têm réplicas autorais. [Dados e atribuição](dados/README.md)

## Verificar a entrega A3

~~~powershell
& $python validar_dados.py
& $python -m unittest discover -s tests -v
& $python avaliar.py --emocao medo
~~~

Consulte os [resultados de Medo](avaliacao/resultados/medo/analise.md), o [roteiro de defesa](docs/plano-a3.md) e o [relatório técnico](docs/relatorio-tecnico.pdf). A avaliação automática mede intenção, contexto, sequência da cena e presença de réplicas. A graça, o contraste das vozes e o tempo percebido fazem parte da revisão humana.
