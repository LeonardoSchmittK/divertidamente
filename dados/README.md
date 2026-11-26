# Base de intenções do DivertIA

`intencoes.json` registra 326 entradas de classificação, com 125 frases originais publicadas no Tatoeba e 201 exemplos simulados elaborados com apoio de IA generativa. O Tatoeba reúne frases de exemplo contribuídas por pessoas, em um contexto de aprendizagem de idiomas. As frases escolhidas representam formas plausíveis de expressão e carregam os vieses desse contexto. A base concentra 109 das 125 frases públicas em um único perfil. A distribuição das duas origens varia entre intenções e partições.

## Partições

| Intenção | Treino | Validação | Teste |
| --- | ---: | ---: | ---: |
| Estudos e trabalho | 41 | 9 | 11 |
| Relacionamentos | 40 | 8 | 10 |
| Decisões e mudanças | 35 | 9 | 8 |
| Saudação | 34 | 8 | 8 |
| Despedida | 33 | 8 | 8 |
| Fora do escopo ou insuficiente | 37 | 9 | 10 |
| **Total** | **220** | **51** | **55** |

As anotações `intencao`, `particao` e `grupo` pertencem ao projeto. Cada `grupo` identifica uma família de exemplos e pertence a uma única partição. A curadoria comparou textos entre partições após remover acentos, pontuação e diferenças de caixa. Comparou também semelhança de caracteres e sobreposição de palavras para revisar possíveis duplicatas. A classificação trata o assunto central da mensagem. Uma decisão de trocar de trabalho pertence a decisões e mudanças, enquanto dificuldades durante o expediente pertencem a estudos e trabalho.

## Proveniência e atribuição

O [catálogo](fontes.json) registra URLs dos arquivos de origem, data de publicação e SHA-256 das exportações usadas. Para conferir uma entrada pública, siga `referencia` ou procure o ID numérico no TSV de frases detalhadas de português. Compare texto, perfil e datas e confira o valor `0` do campo-base no arquivo de originais. A exportação de línguas dos perfis sustenta a seleção de falantes autodeclarados de português brasileiro.

As frases do Tatoeba estão disponíveis sob [CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/). A atribuição por frase está em `autor` e `referencia`. Preserve esses campos e o aviso de licença ao redistribuir o conteúdo. O texto das frases foi preservado. O DivertIA acrescentou os rótulos, partições e famílias de exemplos. As exportações do Tatoeba mudam semanalmente. O arquivo de entradas deste repositório mantém o recorte congelado, com sua soma de verificação no catálogo. [Downloads oficiais](https://tatoeba.org/pt-br/downloads) · [Orientações de atribuição](https://en.wiki.tatoeba.org/articles/show/using-the-tatoeba-corpus)
