# DivertIA

DivertIA é um chatbot acadêmico que apresenta seis reações a uma situação escrita em português: Alegria, Raiva, Tristeza, Medo, Nojinho e Ansiedade. O público definido é formado por estudantes e pessoas interessadas em comparar perspectivas sobre estudos e trabalho, relacionamentos e decisões ou mudanças. A equipe de seis integrantes foi autorizada.

## Problema e escopo

O projeto oferece uma forma lúdica de observar diferentes reações a situações cotidianas. A mensagem é encaminhada aos seis modelos de forma independente. O chatbot classifica a intenção da mensagem; ele não identifica o estado emocional real da pessoa nem substitui aconselhamento profissional.

As três categorias de conteúdo são `estudos_trabalho`, `relacionamentos` e `decisoes_mudancas`. `saudacao`, `despedida` e `nao_entendi` cobrem interações de serviço e fallback. A taxonomia e as fontes dos exemplos estão registradas em `emocoes/ORIGEM_DOS_DADOS.json`.

## Arquitetura

```mermaid
flowchart LR
    U[Mensagem] --> F[React e Vite]
    F -->|POST por emoção| API[Flask]
    API --> V[Validação e contexto opcional]
    V --> P[Tokenização e BoW]
    P --> M[MLP de intenção da emoção]
    M -->|Baixa confiança ou não_entendi| R[Resposta de fallback]
    M -->|Intenção de conteúdo| L[Gerador encoder-decoder LSTM]
    R --> F
    L --> F
```

`preprocessamento.py` limpa e tokeniza o texto e cria um vetor Bag of Words. `modelo_emocao.py` contém um classificador MLP independente por emoção, com camadas densas de 128 e 64 unidades e saída softmax. O limiar de fallback é calibrado na partição de validação durante o treino; se não houver erros suficientes para calibrá-lo, o limiar padrão de 25% fica marcado como provisório. Entradas sem cobertura lexical também acionam `nao_entendi`.

`gerador_lstm.py` contém o gerador de respostas encoder-decoder LSTM por emoção. Saudações, despedidas e fallbacks usam respostas cadastradas. Se o classificador estiver treinado e o gerador não estiver disponível, uma resposta cadastrada da intenção mantém o fluxo funcional. Não há chamada a LLM nem a serviço externo de geração.

## Entrada, contexto e saída

`POST /api/pensamento/emocao/<emocao>` recebe `pensamento` e, opcionalmente, `contexto`, uma lista de até seis turnos com `role` (`user` ou `assistant`) e `content`. A mensagem aceita até 2.000 caracteres; o contexto é limitado a 2.400 caracteres. O contexto só é enviado ao gerador e não altera a classificação da mensagem atual.

Uma resposta bem-sucedida contém `emocao`, `texto`, `tag`, `confianca`, `tipo_resposta` e `status`. `GET /api/emocoes` informa a disponibilidade de cada classificador e gerador. A rota agregada `POST /api/pensamento` retorna o estado das seis emoções, incluindo falhas parciais; a ausência de um modelo não cancela as demais respostas.

A interface atual já envia uma requisição independente por emoção e continua compatível com a resposta da API. Ela não envia o histórico como `contexto`, então as conversas pelo React ainda são sem memória no backend. A camada orbital também contém fatos estáticos em `front/src/App.jsx`; esses fatos não são enviados ao servidor, e a origem/caráter demonstrativo ainda precisa ser descrito na documentação final.

## Dados e avaliação

Os padrões de classificação ficam em `emocoes/<emoção>/dados_treino.json`; os pares de resposta ficam em `dados_respostas.json`. Os exemplos de origem existente foram reorganizados na taxonomia comum e complementados com exemplos sintéticos em português, sem corpus externo identificado. A autoria e a revisão humana finais estão discriminadas no manifesto de origem.

| Emoção | Tags | Padrões de classificação | Conversas | Entradas com variações |
|---|---:|---:|---:|---:|
| Alegria | 6 | 61 | 21 | 25 |
| Raiva | 6 | 121 | 22 | 26 |
| Tristeza | 6 | 61 | 22 | 26 |
| Medo | 6 | 137 | 37 | 181 |
| Nojinho | 6 | 61 | 21 | 25 |
| Ansiedade | 6 | 101 | 26 | 79 |

`avaliacao/casos_teste.json` contém 30 entradas reservadas: 18 típicas, seis paráfrases, três ambíguas e três fora de escopo. `avaliacao/criterios_resposta.json` define a rubrica de pertinência, identidade emocional, utilidade e segurança. `avaliar.py` grava respostas, acurácia, matriz de confusão, precisão, recall, macro-F1, cobertura do fallback, tempo e campos para avaliação humana. Nenhum resultado de modelo é presumido antes do treino.

## Execução local

Pré-requisitos: Python 3.10–3.13 com as dependências listadas em `requirements.txt`, Node.js e npm. A faixa acompanha as versões do TensorFlow publicadas para instalação por pip ([documentação oficial](https://www.tensorflow.org/install/pip)). Os artefatos treinados são locais e não são incluídos no Git.

```bash
python -m venv .venv
```

Ativação e instalação das dependências Python:

```bash
# Linux/macOS
source .venv/bin/activate
pip install -r requirements.txt
```

Validação dos dados e testes:

```bash
python validar_dados.py
python -m unittest discover -s tests
```

Inicialização do backend e do frontend em terminais separados:

```bash
python servidor.py
```

```bash
cd front
npm install
npm run dev
```

O Vite atende em `http://localhost:5173` e encaminha `/api` para `http://127.0.0.1:5000`. Os pesos atuais de classificação e geração precisam ser produzidos localmente para que cada emoção apareça como disponível na API.

## Treino e avaliação por emoção

Cada responsável treina sua emoção com o mesmo pipeline de classificação e geração. O treino grava o modelo, o pré-processamento, os parâmetros usados e o limiar de fallback na pasta da emoção.

```bash
python treinar.py ansiedade 200 --seed 42
python avaliar.py --emocao ansiedade
```

Os nomes aceitos são `alegria`, `raiva`, `tristeza`, `medo`, `nojinho` e `ansiedade`. A avaliação grava os CSVs e JSONs em `avaliacao/resultados/`, inclusive `resultados_consolidados.csv` e `metricas_consolidadas.json` ao avaliar todas as emoções.

## Componentes e situação A3

| Parte | Implementação |
|---|---|
| Frontend | React/Vite, seis personagens, modo orbital e modo chat. |
| API | Flask, rotas individuais e agregada, status por emoção e falha isolada. |
| IA/PLN própria | Bag of Words, MLP de intenção e gerador LSTM. |
| Contexto | Contrato opcional no backend; a interface atual não o envia. |
| Dados e testes | Seis datasets na taxonomia comum, validador e 30 casos congelados. |
| Métricas | Avaliador reproduzível; resultados e revisão textual aguardam o treino. |
| Equipe | Seis integrantes autorizados; atribuições individuais e evidências ficam no relatório. |
| Relatório | A entrega A3 requer relatório técnico com pelo menos seis páginas e análise dos resultados treinados. |

Os arquivos locais `.keras` e `.pkl` não são versionados. Artefatos sem metadados ou treinados com dados anteriores são recusados por verificações de tags e hashes e precisam ser refeitos. O código, o contrato de API, os dados preparados, o validador e o avaliador estão versionados; os resultados finais, o relatório e as evidências de contribuição são produzidos após os seis treinos.
