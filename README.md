# DivertIA

Protótipo acadêmico de chatbot em português para estudantes. O projeto prevê seis respostas independentes a cada mensagem: **Alegria, Raiva, Tristeza, Medo, Nojinho e Ansiedade**. Os temas são estudos e trabalho, relacionamentos e decisões.

O classificador identifica o tema da mensagem. Não identifica a emoção real da pessoa nem substitui atendimento profissional.

## Estado atual

Treino e avaliação estão bloqueados. As bases e os 30 casos anteriores foram escritos para o projeto e não têm origem real verificável. Foram arquivados em `dados_legados_sinteticos/`; não há dados ativos nem pesos válidos.

A autorização do professor para uma equipe de seis pessoas foi informada; o comprovante não está no repositório. Os arquivos de referência estão em `docs/referencias/`.

## Arquitetura

```mermaid
flowchart LR
    U[Mensagem] --> F[React e Vite]
    F --> A[API Flask]
    A --> V[Validação e encaminhamento de crise]
    V -->|Risco explícito| H[Recursos humanos]
    V -->|Demais mensagens| B[Tokenização e Bag of Words]
    B --> M[MLP por emoção]
    M -->|Baixa confiança| R[Fallback cadastrado]
    M -->|Intenção de conteúdo| L[LSTM por emoção]
    L --> Q[Filtro de saída]
    Q -->|Reprovada| R
```

`modelo_emocao.py` classifica três intenções de conteúdo e três intenções de serviço. `gerador_lstm.py` gera respostas para conteúdo; respostas cadastradas atendem saudações, despedidas e fallbacks. O filtro rejeita saídas curtas ou repetitivas. O avaliador compara o MLP com Multinomial Naive Bayes + BoW. O sistema não usa LLM externo.

## API e contexto

- `POST /api/pensamento/emocao/<emocao>`: uma emoção.
- `POST /api/pensamento`: seis emoções, com falhas isoladas.
- `GET /api/emocoes`: disponibilidade dos modelos.
- Entrada: `pensamento` e `contexto` opcional, com até seis turnos e 2.400 caracteres no total. A mensagem aceita até 2.000 caracteres.

O backend aceita contexto; o React não envia `historicoChat` e o LSTM não foi treinado com exemplos contextuais. A interface atual não mantém contexto funcional. O React também exibe fatos estáticos sem origem documentada em `front/src/App.jsx`. O frontend permaneceu inalterado.

Mensagens com algumas declarações explícitas de risco recebem um encaminhamento fixo para SAMU 192, UPA/pronto-socorro, pessoa de confiança e CVV 188. O detector é lexical e não identifica todos os casos. Referências: [CVV](https://cvv.org.br/ligue-188-3/) e [Ministério da Saúde](https://www.gov.br/saude/pt-br/assuntos/saude-de-a-a-z/s/suicidio-prevencao).

## Dados

O manifesto `emocoes/origem_dos_dados.json` exige fonte real, licença, permissão e rastreio por arquivo. `validar_dados.py`, `treinar.py`, `avaliar.py` e o carregamento de modelos no servidor bloqueiam a execução sem esses registros.

Fontes avaliadas:

- [BRIGHTER](https://huggingface.co/datasets/brighter-dataset/BRIGHTER-emotion-categories): licença CC BY 4.0 e rótulos de emoção; sem Ansiedade e sem pares de respostas para o domínio.
- [MAIA-DQE](https://aclanthology.org/2023.gem-1.pdf): contém diálogos e o rótulo ansiedade; tem pouca cobertura em português brasileiro, respostas de agente em inglês e restrições de licença e redistribuição.
- [Portuguese Emotion Recognition — Weak Supervision](https://github.com/diogocortiz/PortugueseEmotionRecognitionWeakSupervision): fornece IDs de publicações, não textos redistribuíveis; não cobre o domínio nem as seis emoções.

Nenhuma fonte cobre os requisitos completos. `python validar_dados.py` termina com erro até a entrada de dados reais aprovados. Não há métricas de modelo.

## Instalação e execução

Requer Python 3.10+, TensorFlow 2.22.x, Flask, Flask-CORS, NumPy, Node.js e npm. TensorFlow 2.22.x atende ao Python 3.14 usado na auditoria ([notas oficiais](https://github.com/tensorflow/tensorflow/releases)).

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Inicie a API:

```bash
python servidor.py
```

Em outro terminal, inicie a interface:

```bash
cd front
npm install
npm run dev
```

O servidor inicia sem modelos, mas treino e avaliação continuam bloqueados até a aprovação das fontes. Flask, Flask-CORS, TensorFlow e `front/node_modules` não estavam instalados durante esta auditoria; o teste integrado React/API não foi executado.

## Requisitos A3

| Requisito | Estado |
|---|---|
| R1 — Conversação | Parcial: API implementada; contexto ausente na interface e no treino do LSTM. |
| R2 — Dados | Bloqueado: não há fontes reais aprovadas. |
| R3 — IA própria | Código BoW, MLP, LSTM e baseline implementados; comparação sem resultados. |
| R4 — Fluxo e fallback | Código implementado; teste integrado pendente. |
| R5 — Testes | Testes unitários presentes; casos antigos arquivados por serem sintéticos. |
| R6 — Métricas | Avaliador implementado; nenhum resultado de modelo. |
| R7 — Execução e autoria | Dependências, pesos válidos, teste integrado, lista de integrantes conciliada e comprovante da equipe pendentes. |

Plano: [docs/plano-a3.md](docs/plano-a3.md). Relatório: [docs/relatorio-implementacao.md](docs/relatorio-implementacao.md).
