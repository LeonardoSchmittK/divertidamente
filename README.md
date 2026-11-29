# DivertIA

Mande uma situação e veja seis personagens reagirem. Alegria faz festa, Raiva se indigna, Medo ouve sirenes, Nojinho torce o nariz, Tristeza faz drama e Ansiedade já imaginou o próximo episódio.

Em situações como uma vitória no jogo, as emoções também podem responder umas às outras, criando pequenas cenas com diálogos entre os personagens.

O DivertIA é um chatbot de entretenimento em português, desenvolvido para o público jovem. Seu objetivo é transformar situações do cotidiano em reações bem-humoradas, apresentadas por seis perspectivas emocionais fictícias sobre uma mesma mensagem.

## Rodar a primeira cena

No Windows, utilize Python 3.12 de 64 bits. Se a pasta `.venv` já existir, comece pela instalação das dependências.

[Downloads do Python](https://www.python.org/downloads/)

```powershell
py -3.12 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt
& $python chatbot.py
```

Se o ambiente virtual já existir, basta definir o interpretador e executar o chatbot:

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python chatbot.py
```

Experimente:

- `Ganhei a partida no último segundo!`
- `Contem mais!`

O terminal apresenta as falas na ordem da cena e aguarda o tempo recomendado entre elas.

É possível ajustar a velocidade de exibição:

```powershell
& $python chatbot.py --ritmo rapido
& $python chatbot.py --ritmo pausado
& $python chatbot.py --ritmo instantaneo
```

Para visualizar uma emoção isoladamente, utilize:

```powershell
& $python chatbot.py --emocao nojinho --debug
```

Para macOS ou Linux, crie o ambiente com `python3.12 -m venv .venv` e utilize `.venv/bin/python` no lugar do interpretador do Windows.

## Treinamento das emoções

O DivertIA possui uma estrutura que permite desenvolver e treinar as perspectivas de cada emoção individualmente. Cada personagem conta com dados de entrada, sinais de reconhecimento e respostas próprias.

Atualmente, Medo possui pesos próprios treinados e publicados. As demais emoções também possuem suas bases de falas e podem passar pelo processo individual de treinamento e validação. O tutorial do Nojinho documenta esse procedimento na prática.

### Como funciona o treinamento do Nojinho

O processo envolve três arquivos principais:

| Arquivo | Responsabilidade |
| --- | --- |
| `dados/intencoes.json` | Exemplos de frases utilizados pelo classificador para aprender as intenções. |
| `dados/cenarios.json` | Cenários compartilhados e sinais utilizados para reconhecer situações específicas. |
| `emocoes/nojinho/dados_respostas.json` | Falas gerais e específicas que representam a personalidade do Nojinho. |

O desenvolvimento de uma nova situação segue estas etapas:

**1. Adicionar exemplos de entrada**

São incluídas novas frases em `dados/intencoes.json`, identificadas por campos como `id`, `texto`, `intencao`, `particao`, `fonte` e `grupo`.

As frases são separadas em três partições:

- `treino`: exemplos utilizados para ensinar o classificador.
- `validacao`: exemplos utilizados para ajustar o modelo.
- `teste`: exemplos reservados para avaliar o resultado final.

Exemplos de um mesmo grupo não devem ser distribuídos entre partições diferentes.

**2. Criar ou ampliar cenários**

Em `dados/cenarios.json`, cada cenário possui um identificador, uma intenção e pelo menos dois sinais de reconhecimento.

Esses sinais representam diferentes maneiras pelas quais uma situação pode aparecer em uma conversa.

**3. Escrever as respostas do personagem**

O arquivo `emocoes/nojinho/dados_respostas.json` organiza as falas em quatro categorias:

- `por_intencao`: respostas gerais para cada intenção.
- `por_cenario`: respostas específicas para situações reconhecidas.
- `sinais_por_cenario`: expressões utilizadas para recuperar respostas específicas.
- `por_continuacao`: respostas para mensagens como "e depois?" e "conta mais".

As falas devem ter entre 4 e 80 palavras, mantendo a personalidade exagerada do personagem e respeitando as pessoas.

**4. Atualizar os hashes dos dados**

Após modificar `dados/intencoes.json`, é necessário atualizar o SHA-256 correspondente em `dados/fontes.json`.

```powershell
Get-FileHash .\dados\intencoes.json -Algorithm SHA256
```

Esse procedimento permite relacionar os dados utilizados ao identificador de sua versão.

**5. Validar os dados**

```powershell
& $python validar_dados.py
```

A validação verifica campos obrigatórios, intenções, partições, fontes, duplicações, hashes, cenários e respostas.

**6. Treinar o modelo**

```powershell
& $python treinar.py nojinho --seed 42
```

Os pesos e resultados do treinamento são salvos em `emocoes/nojinho/modelo.json`.

A utilização da mesma semente ajuda a reproduzir o treinamento.

**7. Avaliar o resultado**

```powershell
& $python avaliar.py --emocao nojinho
```

Os resultados são gerados em `avaliacao/resultados/nojinho/`, incluindo métricas, matriz de confusão, casos classificados, diálogos, cenas e registros de revisão humana.

O mesmo fluxo pode ser utilizado como referência para o desenvolvimento das demais emoções.

Consulte o [tutorial de treinamento do Nojinho](docs/tutorial-nojinho.md) para obter os exemplos completos e as instruções de cada etapa.

## API e ritmo das cenas

O projeto também disponibiliza uma API para integração com outras aplicações, incluindo uma futura interface em React.

Inicie o servidor:

```powershell
& $python servidor.py
```

A API ficará disponível em:

`http://127.0.0.1:5000`

### Rotas disponíveis

| Rota | Operação |
| --- | --- |
| `GET /api/emocoes` | Informa a disponibilidade e o `modo_modelo` de cada emoção. |
| `POST /api/pensamento` | Recebe uma mensagem e retorna as respostas e a sequência da cena. |
| `POST /api/pensamento/emocao/<emocao>` | Retorna uma reação individual. |
| `POST /api/sessoes` | Cria uma sessão e devolve o UUID `sessao_id`. |
| `DELETE /api/sessoes/<sessao_id>` | Exclui uma sessão e seu contexto. |

O campo `modo_modelo` indica a situação de cada personagem:

- `base`: utiliza a configuração de referência.
- `treinado`: possui pesos próprios treinados.

### Exemplo de utilização da API

Com o servidor em execução, utilize o PowerShell:

```powershell
$api = 'http://127.0.0.1:5000/api'

$sessao = (Invoke-RestMethod "$api/sessoes" -Method Post).sessao_id

$json = @{
    pensamento = 'Ganhei a partida no último segundo!'
    sessao_id = $sessao
} | ConvertTo-Json

$cena = Invoke-RestMethod "$api/pensamento" `
    -Method Post `
    -ContentType 'application/json; charset=utf-8' `
    -Body ([Text.Encoding]::UTF8.GetBytes($json))

$cena.cena.eventos | Format-Table tipo, emocao, alvo, inicio_ms, duracao_ms, texto

Invoke-RestMethod "$api/sessoes/$sessao" -Method Delete
```

### Estrutura dos eventos

A propriedade `cena.eventos` contém a sequência de exibição das falas.

Cada evento apresenta:

| Campo | Descrição |
| --- | --- |
| `tipo` | Identifica uma `reacao` ou `replica`. |
| `emocao` | Personagem responsável pela fala. |
| `texto` | Conteúdo da resposta. |
| `inicio_ms` | Momento de início do evento. |
| `duracao_ms` | Tempo recomendado para exibição. |
| `alvo` | Personagem ao qual uma réplica é direcionada. |

A cena também pode apresentar:

- `cena.gancho`: identifica o cenário que originou o diálogo, quando disponível.
- `cena.duracao_ms`: indica o término do último evento.

O tempo recomendado é proporcional ao tamanho da fala, utilizando 210 ms por palavra, com duração mínima de 1.600 ms.

A API retorna a sequência imediatamente. O terminal aplica os intervalos de exibição, permitindo que uma futura interface utilize o mesmo cronograma.

## Memória e continuidade das conversas

O chatbot permite manter o contexto de uma conversa por meio de sessões identificadas por UUID.

O campo `sessao_id` é opcional. Quando informado, o SQLite armazena:

- Até seis turnos por sessão.
- Até 2.400 caracteres por sessão e emoção.
- Limite de 600 caracteres por turno.

Também é possível enviar o campo `contexto` em chamadas individuais, utilizando itens como:

```json
{
  "papel": "user",
  "texto": "Ganhei a partida no último segundo!"
}
```

Para reutilizar uma sessão entre diferentes execuções do terminal:

```powershell
& $python chatbot.py --sessao nova
& $python chatbot.py --sessao UUID
```

O banco de memória padrão é `var/memoria.sqlite3`, podendo ser alterado pela variável de ambiente `DIVERTIA_MEMORIA_DB`.

A exclusão da sessão é explícita e pode ser realizada pela rota `DELETE /api/sessoes/<sessao_id>`.

## Como funciona o mecanismo de PLN

O DivertIA possui um mecanismo próprio de Processamento de Linguagem Natural (PLN), combinando validação, classificação supervisionada, recuperação por similaridade e montagem de respostas por regras.

O funcionamento é dividido em quatro etapas principais:

**1. Validação da entrada**

A mensagem passa por verificações iniciais. Uma regra prioritária reconhece algumas declarações explícitas de risco e retorna um encaminhamento apropriado, sem gerar uma cena.

**2. Classificação supervisionada**

O sistema utiliza regressão logística com TF-IDF de palavras e caracteres para identificar o assunto da mensagem.

As categorias de conteúdo são:

- Cotidiano.
- Estudos e trabalho.
- Relacionamentos.
- Decisões e mudanças.

Saudações, despedidas e mensagens com informações insuficientes possuem tratamentos específicos.

**3. Recuperação por similaridade**

Após a classificação, o sistema compara a mensagem com sinais previamente cadastrados para recuperar cenários e respostas relacionadas.

Cada emoção possui seus próprios sinais e falas. Quando não existe uma categoria aceita, o sistema pode gerar uma reação livre ou solicitar mais contexto em personagem.

**4. Montagem das cenas**

O motor organiza as seis reações e verifica a possibilidade de criar interações entre os personagens.

Quando existe um cenário com roteiro, podem ser adicionadas até duas réplicas, desde que haja convergência entre as emoções e as falas estejam relacionadas ao mesmo assunto.

## Base de dados e organização

A base utilizada pelo projeto possui 398 entradas versionadas, distribuídas da seguinte maneira:

| Partição | Quantidade |
| --- | ---: |
| Treino | 271 |
| Validação | 61 |
| Teste | 66 |
| **Total** | **398** |

Quanto à origem dos exemplos:

- 125 frases humanas provenientes do Tatoeba.
- 273 exemplos simulados com apoio de inteligência artificial.

As seis emoções abrangem 19 cenários, sendo nove deles com réplicas autorais.

Os dados possuem identificação de origem e organização por partições, permitindo acompanhar sua utilização durante o treinamento e a avaliação.

Consulte [Dados e atribuição](dados/README.md) para mais informações.

## Verificar a entrega A3

Antes de considerar as alterações concluídas, execute as verificações:

```powershell
& $python validar_dados.py
& $python -m unittest discover -s tests -v
& $python avaliar.py --emocao medo
& $python avaliar.py --emocao nojinho
```

Os testes automatizados verificam o funcionamento das diferentes partes do sistema, enquanto a avaliação individual permite observar o desempenho de cada emoção.

Os resultados de treinamento e avaliação ficam organizados em `avaliacao/resultados/`.

Documentos complementares:

- [Resultados de Medo](avaliacao/resultados/medo/analise.md)
- [Tutorial de treinamento do Nojinho](docs/tutorial-nojinho.md)
- [Roteiro de defesa](docs/plano-a3.md)
- [Relatório técnico](docs/relatorio-tecnico.pdf)

A avaliação automática considera intenção, contexto, sequência das cenas e presença de réplicas. Já aspectos como humor, contraste entre personagens, identidade emocional e respeito precisam também passar por revisão humana.

## Próximos passos

Para ampliar o projeto, algumas melhorias podem ser desenvolvidas:

- Treinar e validar as seis emoções com pesos próprios.
- Ampliar os exemplos de linguagem natural e suas reformulações.
- Desenvolver novos cenários e diálogos entre personagens.
- Avaliar o comportamento do chatbot em diferentes sessões.
- Ampliar os testes com usuários do público-alvo.
- Reforçar o monitoramento de respostas que possam fugir do contexto seguro do entretenimento.

O objetivo é tornar as seis personalidades cada vez mais distintas, mantendo a coerência das respostas e a qualidade das interações.

## Contribuição

Para contribuir com o projeto, confira primeiro as alterações realizadas:

```powershell
git status --short
git diff --stat
```

Adicione somente os arquivos relacionados à sua contribuição. Por exemplo, para o treinamento do Nojinho:

```powershell
git add dados/intencoes.json dados/cenarios.json dados/fontes.json
git add emocoes/nojinho/dados_respostas.json
git add emocoes/nojinho/modelo.json
git add avaliacao/resultados/nojinho

git diff --cached --stat
git commit -m "treino: configura a perspectiva nojinho"
git push
```

Não inclua ambientes virtuais, arquivos temporários ou dados locais desnecessários no repositório.
