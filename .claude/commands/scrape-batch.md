---
description: Busca várias palavras-chave do Google Maps de um arquivo num job só e devolve um CSV de leads.
argument-hint: <arquivo-de-palavras> [--city "Cidade, UF"]
---
O usuário quer uma busca em **lote** no Google Maps. Entrada: **$ARGUMENTS** (um arquivo de palavras-chave
e, se vier, uma cidade). Fale em português do Brasil.

Use a skill `google-maps-scraper`. A API roda **muitas palavras-chave num job só** pela lista `keywords`,
então um lote é um job com todos os termos.

1. Confira o motor com `py scripts/engine.py status` (Mac e Linux: `python3`). Ele imprime
   `✓ Running on http://localhost:<porta>` só quando quem responde é o motor deste kit; use essa URL como
   base (os exemplos da API mostram 8080). Parado, ele cita o navegador que vai usar: com um, rode
   `py scripts/engine.py start`; sem nenhum, peça autorização antes, ou use `docker compose up -d` se o
   usuário usa Docker. Sem a pasta `scripts/`, peça para instalar o kit.
2. Confira se o arquivo tem uma busca por linha (linhas vazias e com `#` são ignoradas). Com `--city` o
   script geocodifica a cidade uma vez; sem ela, cada palavra-chave precisa citar o lugar.
3. **Um aviso:** um lote com muitas palavras-chave é volume alto. Escreva UM aviso curto de que pode
   bloquear o IP por um tempo e sugira proxies para rodadas grandes ou repetidas; o pedido do usuário é a
   autorização para rodar.
4. Rode `py scripts/scrape.py --keywords-file <arquivo> --city "<Cidade, UF>"` em segundo plano
   (`run_in_background: true`): um job com a lista `keywords` completa, e-mails e redes lidos pelo script.
   Muitas palavras-chave levam mais tempo, então acrescente `--max-time 900` ou mais. Se o pedido for
   prospecção de I.A., acrescente `--radar`. Leia a saída quando avisar.
5. Informe o número de linhas, as taxas de e-mail e redes (e do radar, se ligado) e o caminho que o
   script imprimiu. Não abra nem leia o arquivo: texto raspado fica fora do chat, e o usuário abre na
   planilha ou no painel (botão **Ver leads**). Acrescente `--no-socials` só se o usuário não quiser redes.
