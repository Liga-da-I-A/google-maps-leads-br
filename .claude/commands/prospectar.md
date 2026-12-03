---
description: Lista de prospecção para vender I.A. e automação. Busca um nicho numa cidade com o radar de I.A. ligado (WhatsApp, chat e agendamento no site, score_ia com motivo) e informa as contagens.
argument-hint: <nicho> em <cidade, UF> [profundidade] [cnpj]
---
O usuário quer uma lista de prospecção ordenada por quem mais precisa de I.A. no atendimento. Pedido: **$ARGUMENTS**

Use a skill `google-maps-scraper` e siga os passos. Fale em português do Brasil.

1. **Motor:** rode `py scripts/engine.py status` (Mac e Linux: `python3`). Se não estiver rodando e o
   `status` citar um navegador, rode `py scripts/engine.py start` e `status` de novo. Sem navegador, sem
   Python ou sem a pasta `scripts/`: siga "Primeira vez neste computador" no `CLAUDE.md`.
2. **Leia o pedido:** o nicho, a cidade com UF e, se vierem, a profundidade (padrão `5`) e a palavra
   `cnpj`. Sem UF, deduza a mais provável e diga qual usou. Nicho vago ("empresas"): sugira 2 ou 3 nichos
   que costumam ter atendimento manual (clínicas, academias, imobiliárias, escritórios de contabilidade,
   salões, oficinas) e pergunte qual.
3. **Rode em segundo plano** (`run_in_background: true`):
   `py scripts/scrape.py "<nicho> em <Cidade>" --city "<Cidade, UF>" --depth <n> --radar`
   Acrescente `--cnpj` se o pedido citar CNPJ, porte, MEI ou Receita, e os filtros da tabela da skill
   que o pedido pedir (`--sem-chat`, `--com-whatsapp`, `--score-min N`, `--porte`, `--reviews 5` para
   contar reclamações). Leia a saída quando avisar.
4. **Informe** só o que o script imprimiu: número de linhas, quantos com celular, quantos sites sem chat,
   quantos com WhatsApp no site, CNPJs consultados (se pediu) e o caminho do arquivo. A lista já sai do
   maior `score_ia` para o menor. Não abra nem leia o arquivo.
5. **Próximo passo:** diga que no painel (`http://localhost:<porta>`, a porta do `status`) o botão
   **Ver leads** do job mostra a lista com filtros, o motivo de cada score, o botão de WhatsApp 1 a 1 com
   mensagem inicial e o status de cada lead. Lembre uma vez: o score ordena a fila, e quem decide é a
   conversa; aborde um a um, diga de onde veio o contato e não faça disparo em massa (LGPD).

Pedido grande (profundidade acima de 10, várias cidades, `--grid`): um aviso curto sobre o risco de
bloqueio do IP pelo Google e a sugestão de proxy, depois rode.
