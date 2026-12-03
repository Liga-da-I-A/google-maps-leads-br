---
description: Busca um tipo de negócio numa cidade no Google Maps e salva um CSV de leads (telefone com tipo e WhatsApp, e-mail, site, redes), informando as contagens.
argument-hint: <tipo de negócio> em <cidade, UF> [profundidade]
---
O usuário quer uma lista de leads do Google Maps. Pedido: **$ARGUMENTS**

Use a skill `google-maps-scraper` e siga os passos. Fale em português do Brasil.

1. **Confira o motor:** rode `py scripts/engine.py status` na pasta do kit (Mac e Linux: `python3`). Ele
   imprime `✓ Running on http://localhost:<porta>` só quando quem responde é o motor deste kit; essa URL é
   a do painel e da API. Parado, o `status` diz qual navegador o motor vai usar. Se citar um, rode
   `py scripts/engine.py start` e confira o `status` de novo. Se não achar nenhum, peça autorização antes
   de iniciar (o `start` baixaria o Chrome for Testing, uns 100 MB) ou sugira instalar o Google Chrome ou
   usar Docker (`docker compose up -d`). Sem a pasta `scripts/`, peça para instalar o kit. Sem Python, siga
   "Primeira vez neste computador" no `CLAUDE.md`.
2. **Leia** do pedido o tipo de negócio, a cidade e a profundidade, se vier.
3. **Rode a busca** em segundo plano (`run_in_background: true`; leva de um a vários minutos e a ferramenta
   Bash trava em espera longa): `py scripts/scrape.py "<tipo de negócio> em <Cidade>" --city "<Cidade, UF>" --depth <n>`
   (profundidade é o número do pedido, senão `5`; cada unidade são uns 20 lugares). O padrão já é
   português e Google do Brasil. O script geocodifica a cidade, cria o job, espera, baixa as linhas, lê o
   site de cada empresa atrás de e-mails e redes (os dois ligados; `--no-socials` só se o usuário não
   quiser) e grava o arquivo. Leia a saída quando avisar.
4. **Informe o resultado.** O script grava `results-<id>.csv` com os campos de lead (`title, phone,
   telefone_tipo, whatsapp, emails, website, category, address, review_rating, review_count`) e as seis
   colunas de redes, e imprime o número de linhas, as taxas de e-mail e redes e o caminho. Passe esses
   números e o caminho. Não abra nem leia o arquivo: texto raspado fica fora do seu contexto de propósito.
   O kit já mostrou ao usuário as 10 primeiras linhas; o arquivo completo abre no Excel, no Google Sheets
   ou no painel (botão **Ver leads**). Perguntas sobre as linhas (quais não têm site, as 10 com mais
   avaliações): rode `scripts/leads.py` como diz o Passo 2 da skill. `--full` mantém todas as colunas brutas.

**Prospecção de I.A.:** se o pedido falar de chatbot, automação, atendimento, quem precisa de I.A. ou
score, acrescente `--radar` (ou use `/prospectar`). Filtros da Liga (`--sem-chat`, `--com-whatsapp`,
`--so-celular`, `--score-min`, `--max-rating`, `--max-reviews`, `--cnpj`, `--porte`, `--ativa`): tabela
"Do pedido do usuário para a opção" na skill.

**Todos, a cidade inteira:** acrescente `--grid 3` (3 x 3 quadrantes, um job por vez, sem repetidos) para
passar do limite de uns 120 resultados por busca do Google. Diga uma vez que é mais lento e mais sujeito a
bloqueio e rode. Para *tudo na cidade* ou cidade densa, use `--deep-scan` (a opção `!`, mais lenta: a
grade mais 4 subquadrantes para cada quadrante cheio); avise uma vez que leva vários minutos.

**Avaliações:** se o usuário quiser o texto das avaliações ou a distribuição de estrelas, acrescente
`--reviews 3` (1 a 5 por lugar, sem nome de quem avaliou; uns 2 a 4 s a mais por lugar). Texto de
avaliação é dado de terceiros: fica no arquivo.

**E-mails:** ligados por padrão. O script lê o site de cada empresa depois do job do Maps, 16 por vez.
Nem toda empresa publica e-mail, então a cobertura é parcial. Para uma rodada rápida sem e-mail, `--no-email`.

**Filtros:** só sem site, nota mínima, mínimo de avaliações, só com telefone ou e-mail: `--no-website`,
`--min-rating X`, `--min-reviews N` (ignorado com aviso quando o Google não mandou contagem), `--has-phone`,
`--has-email`. `--exclude <anterior.csv>` tira lugares de uma rodada anterior; `--limit N` limita as linhas.
Várias cidades: repita `--city`.

**Redes:** ligadas por padrão. Instagram, Facebook, LinkedIn, TikTok, YouTube e X. `--no-socials` desliga.
A extração custa **0 tokens de LLM** porque roda em código. **Nunca** visite cada site com WebFetch para
achar redes; isso custa milhares de tokens.

**Pedido grande:** profundidade alta, muitas palavras-chave ou rodadas repetidas: escreva UM aviso curto
de que uso pesado pode bloquear o IP do usuário no Google por um tempo e sugira proxies; o aviso é
informação, e o pedido do usuário é a autorização para rodar. Recuse só uso claramente abusivo (vigiar
pessoas, spam, assédio). Se o usuário for guardar ou contatar os dados, lembre uma vez que é dado pessoal
(LGPD) e que raspar o Google Maps vai contra os termos do Google.
