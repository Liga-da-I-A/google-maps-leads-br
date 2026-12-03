# google-maps-leads-br: o que a Liga da I.A mudou

Adaptação do [Google Maps Scraper Kit](https://github.com/Mahanaicoach/google-maps-scraper-kit), de Mahan,
para quem vende I.A. e automação para PME brasileira. Baseada na v2.5.2 do motor do kit. Mesma licença
(AGPL-3.0): o código desta versão é aberto e qualquer mudança que você distribuir também precisa ser.

Tudo continua rodando no seu computador, sem chave de API e sem crédito.

## Em 3 comandos

```bash
git clone https://github.com/Liga-da-I-A/google-maps-leads-br.git
cd google-maps-leads-br
python3 scripts/engine.py start      # no Windows: py scripts/engine.py start
```

Abra http://localhost:8080, escolha o nicho e a cidade e clique em **Buscar leads**. Precisa de Python 3.9+
e do Google Chrome instalado. Com um agente (Claude Code, Codex, Cursor), basta abrir a pasta e pedir
"instala e inicia o google-maps-leads-br": as instruções dele estão em português e cobrem a instalação.

## O que tem de novo

### Brasil por padrão
- Busca em português e no Google do Brasil (`--lang pt --country br`).
- Campo "O quê" com 179 nichos em PT (clínica odontológica, academia, imobiliária, contabilidade...) e
  aceita qualquer texto. O campo "Onde" mostra as cidades do Brasil primeiro.
- **Telefone lido do jeito brasileiro.** Coluna `telefone_tipo` (celular, fixo, 0800, número único) e
  `whatsapp` com o link `wa.me` pronto para quem tem celular.

### Radar de I.A. (`--radar`, ligado por padrão no painel)
Lê a página inicial de cada site e responde:
- `whatsapp_site`: o WhatsApp que o próprio negócio publicou no site
- `atendimento_site`: chat, chatbot ou CRM já instalado (JivoChat, Tawk, Zendesk, Intercom, HubSpot, Blip,
  Kommo, RD Station, Octadesk, Huggy, Zenvia, ManyChat, Leadster, Chatwoot e outros) ou `nenhum`
- `agendamento_online`: Doctoralia, Calendly, Trinks, Booksy, Feegow, iClinic e outros, ou `nenhum`
- `cnpj`: o CNPJ do rodapé, com dígito verificador conferido (aceita o CNPJ alfanumérico novo)
- `reclamacoes_atendimento`: com `--reviews 3` a `5`, quantas avaliações reclamam de demora ou de
  ninguém responder (contagem por palavra, sem LLM)
- **`score_ia` (0 a 100)** e **`motivo`**: quanto o negócio ganharia automatizando o atendimento, com o
  porquê em texto, por exemplo `340 avaliações · sem chat no site · sem agendamento online · WhatsApp no site`

Como o score é montado:

| Sinal | Pontos |
|---|---|
| Procura: 300+ avaliações / 100+ / 30+ / 10+ | 30 / 22 / 14 / 6 |
| Site abriu e não tem chat nem CRM | 20 |
| Sem site | 15 |
| Sem agendamento online (nem pelo Google) | 10 |
| WhatsApp no site ou celular no Maps | 15 |
| Reclamações de atendimento nas avaliações: 3+ / 1+ | 20 / 10 |
| Nota abaixo de 4,3 com 20+ avaliações | 5 |

É uma heurística para ordenar a lista e abrir a conversa, não um veredito. Site que não abriu não conta
como "sem chat".

### CNPJ e porte (`--cnpj`)
Consulta a [BrasilAPI](https://brasilapi.com.br) (pública, gratuita, sem chave) e traz `razao_social`,
`porte` (MEI, ME, EPP, DEMAIS), `abertura`, `cnae` e `situacao`. O quadro de sócios, o e-mail e o telefone
da Receita ficam de fora. É a única opção que fala com um serviço além do Google e dos sites das empresas.

### Painel novo
- Em português, com a marca da Liga, tema claro e escuro.
- **Visualizador de leads**: clique em "Ver leads" num job e filtre por texto, nota, status, com WhatsApp,
  sem site, sem chat no site e com e-mail. Ordene por score, avaliações ou nota.
- **Botão de WhatsApp 1 a 1** com mensagem inicial sua (`{nome}` vira o nome do negócio). Abre a conversa,
  você decide se envia.
- **Status por lead** (novo, contatado, respondeu, descartado), salvo no navegador.
- **CSV filtrado** com o status de cada lead, pronto para subir no CRM.
- **Busca feita pelo terminal ou pelo agente também aparece completa.** Ao terminar, o `scripts/scrape.py`
  entrega ao motor a mesma lista do arquivo (com radar, CNPJ e e-mails), e o "Ver leads" do job mostra ela.

### Filtros novos no terminal

```bash
# clínicas sem chat no site, com WhatsApp, do maior score para o menor
py scripts/scrape.py "clínicas odontológicas em Campinas" --city "Campinas, SP" --sem-chat --com-whatsapp

# academias pequenas e ativas na Receita
py scripts/scrape.py "academias em Curitiba" --city "Curitiba, PR" --radar --porte ME,EPP --ativa

# imobiliárias que recebem reclamação de atendimento
py scripts/scrape.py "imobiliárias em Recife" --city "Recife, PE" --radar --reviews 5 --score-min 60
```

| Opção | O que faz |
|---|---|
| `--radar` | liga o radar de I.A. e ordena por `score_ia` |
| `--cnpj` | CNPJ do site e dados da BrasilAPI |
| `--so-celular` | só quem tem celular no Google Maps |
| `--com-whatsapp` | só quem tem WhatsApp (celular no Maps ou no site) |
| `--sem-chat` | só sites sem chat nem CRM (liga o `--radar`) |
| `--score-min N` | só `score_ia` de N para cima (liga o `--radar`) |
| `--max-rating X`, `--max-reviews N` | nota ou avaliações até um teto (reputação para melhorar) |
| `--porte MEI,ME,EPP`, `--ativa` | porte e situação na Receita (ligam o `--cnpj`) |

Todas as opções do kit original continuam valendo (`--grid`, `--deep-scan`, `--tech`, `--exclude`...).
Veja o [README](README.md) e o [SETUP.md](SETUP.md).

### Instruções do agente em português
`CLAUDE.md`, `AGENTS.md`, a skill (`.claude/skills/google-maps-scraper/SKILL.md`), os comandos, o README e o
SETUP estão em português, com as opções da Liga, o padrão pt/br e uma seção "Primeira vez neste
computador" que leva o agente a conferir e instalar Python e Chrome (com autorização) e iniciar o motor.
Comando novo: `/prospectar <nicho> em <cidade, UF>`, que roda com o radar ligado. Os originais em inglês
estão em `docs/README-kit-original.md` e `docs/SETUP-kit-original.md`.

### Atualizações pela Liga
`bash scripts/update.sh` puxa deste repositório (branch `main`), e o aviso de versão nova do
`py scripts/engine.py status` lê as releases daqui.

## Uso responsável

- Raspar o Google Maps vai contra os termos de uso do Google. Uso pesado sem proxy pode bloquear o seu IP
  por algumas horas. Comece com profundidade 5 e uma cidade por vez.
- Telefone e e-mail de pessoa são dado pessoal (LGPD). Trate a lista como ponto de partida: aborde um a
  um, diga de onde veio o contato, ofereça algo útil para o negócio e tire da lista quem pedir.
- Não faça disparo em massa no WhatsApp. Derruba o número e queima a sua marca.

## Arquivos que mudaram

Novos: `engine/brasil.py`, `engine/test_brasil.py`, `engine/painel.html`, `engine/presets/nichos-br.json`,
`.claude/commands/prospectar.md`, este `LIGA.md`. Alterados: `engine/jobs.py`, `engine/serve.py`,
`scripts/scrape.py`, `scripts/engine.py` (aviso de versão), `scripts/update.sh`, os testes
`engine/test_engine.py`, `scripts/test_scrape.py` e `scripts/test_update.sh` (o `scrape.py` também entrega a lista ao painel e imprime a contagem de celulares). Cada arquivo de código
alterado diz no topo o que mudou e quando. Traduzidos e adaptados: `README.md`, `SETUP.md`, `CLAUDE.md`,
`AGENTS.md`, a skill e os comandos em `.claude/commands/`.

Testes offline: `py engine/test_brasil.py`, `py engine/test_engine.py`, `py scripts/test_scrape.py`.

## Créditos

Motor, CLI, skill e documentação original: [Mahan](https://github.com/Mahanaicoach), AGPL-3.0
([LICENSE](LICENSE), [CREDITS.md](CREDITS.md)). Camada brasileira, radar e painel: Liga da I.A.
