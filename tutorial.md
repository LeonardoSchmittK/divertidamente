# Tutorial: como treinar uma emoção

Cada emoção usa dois modelos feitos no próprio projeto:

1. Um classificador de intenções, treinado com Bag of Words e uma rede neural densa.
2. Um gerador de texto seq2seq com encoder/decoder LSTM, treinado com exemplos de conversas escritos para o projeto.

O gerador monta a resposta palavra por palavra. A amostragem introduz variação, e o código evita repetir literalmente as últimas respostas daquela emoção durante a execução. A qualidade depende da quantidade e variedade dos exemplos de treinamento.

## 1. Prepare o ambiente

Abra a pasta do projeto no VS Code e escolha **Terminal → Novo Terminal**. Confira se o terminal está na pasta onde ficam `treinar.py` e `chatbot.py`.

Instale as dependências do projeto:

```bash
python -m pip install -r requirements.txt
```

## 2. Escreva exemplos de conversas

Abra `emocoes/<emoção>/dados_respostas.json`. Por exemplo:

- Raiva: `emocoes/raiva/dados_respostas.json`
- Alegria: `emocoes/alegria/dados_respostas.json`
- Medo: `emocoes/medo/dados_respostas.json`
- Tristeza: `emocoes/tristeza/dados_respostas.json`
- Nojinho: `emocoes/nojinho/dados_respostas.json`
- Ansiedade: `emocoes/ansiedade/dados_respostas.json`

Cada item em `conversas` tem:

- **`entrada`**: uma frase que alguém poderia escrever.
- **`resposta`**: uma resposta no estilo daquela emoção.
- **`variacoes`** (opcional): outras formas de escrever a mesma entrada, associadas à mesma resposta.

Exemplo:

```json
{
  "conversas": [
    {
      "entrada": "Estou nervoso para começar um curso.",
      "variacoes": [
        "Tenho receio de iniciar um curso novo.",
        "Como faço para lidar com o nervosismo de começar a estudar?"
      ],
      "resposta": "É normal sentir um frio na barriga. Você pode descobrir o caminho aos poucos, sem precisar saber tudo no primeiro dia."
    }
  ]
}
```

Inclua exemplos de assuntos e jeitos de falar diferentes. Revise aspas, vírgulas e colchetes: o arquivo precisa continuar sendo um JSON válido. 

O classificador continua usando `emocoes/<emoção>/dados_treino.json`; esse arquivo contém as intenções (`tag`) e os exemplos de frases (`padroes`). O gerador usa o arquivo `dados_respostas.json`.

O campo `intencao` é opcional. Para usar essa informação no gerador, o valor deve corresponder a uma `tag` de `dados_treino.json` e os exemplos de conversa com essa intenção precisam conter `"intencao": "nome_da_tag"`. Assim, quando o classificador reconhecer uma intenção com exemplos rotulados, ela também será passada ao gerador. Intenções sem exemplos rotulados usam o contexto geral.

Para saudações e outras intenções simples, cadastre exemplos em `padroes` e respostas naturais em `respostas` no arquivo `dados_treino.json`. Quando o classificador reconhecer uma saudação, o chatbot usa uma dessas respostas em vez de pedir à LSTM para inventar um cumprimento. Teste o reconhecimento com `--debug`.

## 3. Treine os modelos

Na pasta principal do projeto, rode:

```bash
python treinar.py raiva
```

Troque `raiva` por `alegria`, `medo`, `tristeza` ou `nojinho` para treinar outra emoção. O comando treina e salva tanto o classificador quanto o gerador LSTM. Por padrão, usa 200 épocas.

Para ajustar o número de épocas:

```bash
python treinar.py alegria 300
```

Para treinar todas as emoções configuradas no script:

```bash
python treinar.py todas
```

O comando avisa e ignora emoções que ainda não tenham os dois arquivos de dados de treino.

O treinamento precisa de pelo menos oito pares válidos em `dados_respostas.json`. Cada entrada também recebe variações automáticas de abertura, mas elas não substituem exemplos diferentes e naturais escritos por vocês. Em geral, mais exemplos variados ajudam o gerador a produzir respostas melhores.

## 4. Teste pelo terminal

Rode:

```bash
python chatbot.py --emocao raiva --debug
```

Digite pensamentos com palavras e temas presentes nos exemplos e teste também outras formas de escrever. O modo `--debug` mostra a intenção que o classificador reconheceu e sua confiança. Para sair, pressione **Ctrl+C**.

## 5. Teste pelo site

Inicie o projeto com `iniciar.bat` e abra `http://localhost:5173`. O servidor precisa estar rodando, e os modelos da emoção precisam ter sido treinados.

## Arquivos gerados e retreinamento

O treinamento salva os modelos `.keras` e o vocabulário de geração dentro da pasta da emoção. Esses arquivos são gerados pelo projeto; não os edite manualmente.

- Alterou `dados_treino.json`? Rode o treinamento da emoção novamente para atualizar o classificador e o gerador.
- Alterou `dados_respostas.json`? Rode o treinamento novamente para atualizar o gerador.
- O treinamento substitui os modelos anteriores. Faça uma cópia antes se quiser guardá-los.

Uma LSTM treinada com poucos exemplos pode produzir frases curtas, estranhas ou repetir ideias. Isso é esperado em um modelo pequeno construído do zero; para melhorar, acrescente exemplos próprios variados, treine novamente e avalie as respostas antes de compartilhar o chatbot.

Os arquivos principais são `treinar.py`, `modelo_emocao.py`, `gerador_lstm.py`, `chatbot.py` e `servidor.py`.
