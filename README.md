# DivertIA

DivertIA é um protótipo acadêmico que recebe uma situação em português e apresenta seis perspectivas emocionais independentes: **Alegria, Raiva, Tristeza, Medo, Nojinho e Ansiedade**. O público definido é formado por estudantes interessados em comparar reações a situações cotidianas de estudos e trabalho, relacionamentos e decisões ou mudanças. A equipe de seis integrantes foi autorizada.

O sistema classifica o assunto da mensagem; não infere a emoção real da pessoa, não presta atendimento psicológico e não substitui serviços de emergência.

## Arquitetura e funcionamento

```mermaid
flowchart LR
    U[Mensagem em português] --> F[React e Vite]
    F -->|POST| API[Flask]
    API --> V[Validação e regra de encaminhamento]
    V -->|mensagem de crise| H[Contato humano e serviços oficiais]
    V -->|demais mensagens| P[Tokenização e Bag of Words]
    P --> M[MLP independente por emoção]
    M -->|baixa confiança| R[Fallback cadastrado]
    M -->|intenção de conteúdo| L[LSTM por emoção]
    L --> Q[Filtro de qualidade]
    Q -->|saída inválida| R
    H --> F
    R --> F
    Q --> F
```

`preprocessamento.py` tokeniza a entrada e constrói vetores BoW. `modelo_emocao.py` classifica entre três intenções de conteúdo (`estudos_trabalho`, `relacionamentos`, `decisoes_mudancas`) e três intenções de serviço (`saudacao`, `despedida`, `nao_entendi`). Cada emoção tem um classificador MLP independente. `gerador_lstm.py` gera respostas para intenções de conteúdo; saudações, despedidas e fallbacks usam respostas cadastradas. A saída LSTM é filtrada por comprimento e repetição e, quando reprovada, usa-se a resposta cadastrada. Nenhum LLM ou serviço externo participa da geração.

Uma regra lexical anterior aos modelos encaminha declarações explícitas de risco ao SAMU (192), UPA/pronto-socorro, pessoa de confiança e CVV (188, gratuito e 24 h). Essa regra não identifica todos os casos e não substitui avaliação humana. Fontes: [CVV](https://cvv.org.br/ligue-188-3/) e [Ministério da Saúde](https://www.gov.br/saude/pt-br/assuntos/saude-de-a-a-z/s/suicidio-prevencao).

## Entrada, contexto e saída

`POST /api/pensamento/emocao/<emocao>` recebe `pensamento` e `contexto` opcional, limitado a seis turnos e 2.400 caracteres. `POST /api/pensamento` processa as seis emoções e isola falhas individuais. `GET /api/emocoes` informa quais modelos estão disponíveis. Mensagens têm limite de 2.000 caracteres.

O backend aceita contexto, mas o React atual não envia `historicoChat`. Além disso, o LSTM não foi treinado com exemplos contextuais. Portanto, contexto entre mensagens ainda não está funcional na experiência atual. O frontend foi mantido conforme solicitado; a integração requer incluir os turnos recentes no payload. A tela orbital também exibe fatos pessoais estáticos em `front/src/App.jsx`; sua origem não está documentada e essa revisão visual permanece pendente.

## Dados e estado da validação

**Treino e avaliação estão bloqueados.** Os conjuntos de padrões, conversas e 30 casos anteriores foram escritos para o projeto, sem fonte real verificável. Foram removidos dos caminhos ativos e preservados em `dados_legados_sinteticos/` apenas para rastreabilidade. `treinar.py`, `avaliar.py` e o carregamento de modelos no servidor recusam o estado atual. O manifesto está em `emocoes/ORIGEM_DOS_DADOS.json`.

Fontes reais avaliadas, mas insuficientes para este projeto:

- [BRIGHTER](https://huggingface.co/datasets/brighter-dataset/BRIGHTER-emotion-categories): texto anotado por emoção e licença CC BY 4.0; não inclui Ansiedade nem respostas conversacionais em português para o domínio definido.
- [MAIA-DQE](https://aclanthology.org/2023.gem-1.pdf): contém diálogos de suporte e a categoria ansiedade; o subconjunto PT-BR é pequeno, respostas do agente são em inglês e a licença/restrição declarada não comprova a redistribuição necessária.
- [Portuguese Emotion Recognition — Weak Supervision](https://github.com/diogocortiz/PortugueseEmotionRecognitionWeakSupervision): distribui identificadores de publicações, depende de reobtenção na plataforma e não cobre a taxonomia nem a ansiedade conforme necessária.

Não foi aprovado nenhum corpus para substituir os conjuntos legados. As seis bases ativas, pares de respostas e casos de teste precisam ser reais, rastreáveis, licenciados para o uso pretendido, separados por origem e revisados antes de liberar treino ou avaliação. Não há métricas de modelo disponíveis.

## Execução local

Requisitos: Python 3.10 ou superior, TensorFlow 2.22.x, Flask, Flask-CORS, NumPy, Node.js e npm. TensorFlow 2.22 é necessário para o ambiente Python 3.14 usado nesta auditoria. Instalação:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Verificação de sintaxe e testes unitários:

```bash
python -m unittest discover -s tests -v
```

`python validar_dados.py` termina com erro intencional enquanto não houver fontes reais aprovadas. O treino e a avaliação também permanecem bloqueados nesse estado. Para iniciar a API, depois de instalar as dependências:

```bash
python servidor.py
```

Para iniciar a interface, em outro terminal:

```bash
cd front
npm install
npm run dev
```

## Situação frente aos requisitos A3

| Requisito | Estado verificado |
|---|---|
| R1 — Conversação | Parcial: API e contrato disponíveis; React não transmite contexto e o gerador não foi treinado com contexto. |
| R2 — Domínio e dados | Bloqueado: bases anteriores eram sintéticas e foram arquivadas; não há corpus real aprovado. |
| R3 — IA própria | Código BoW + MLP + LSTM e baseline Multinomial Naive Bayes implementados; treino e comparação dependem de dados válidos. |
| R4 — Fluxo e fallback | Implementados validação, falha isolada, filtro LSTM e encaminhamento; falta smoke test com Flask, TensorFlow e interface. |
| R5 — Testes | Há testes unitários; os 30 casos antigos eram sintéticos e estão arquivados. Falta conjunto de avaliação real e registrar saídas. |
| R6 — Métricas | Avaliador calcula métricas e compara o MLP com Naive Bayes; sem treino válido não há resultados. |
| R7 — Execução | Comandos e dependências documentados; ambiente atual não tem Flask/TensorFlow e pesos válidos não existem. |

O relatório completo, as pendências da equipe e a análise das fontes estão em [RELATORIO_DE_IMPLEMENTACAO_E_DECISOES_A3.md](RELATORIO_DE_IMPLEMENTACAO_E_DECISOES_A3.md) e [PLANO_DE_TRABALHO_A3.md](PLANO_DE_TRABALHO_A3.md).
