# google-maps-leads-br

Lista de prospecção do Google Maps para quem vende I.A. e automação para pequenas e médias empresas no
Brasil. Você escolhe o nicho e a cidade e recebe os negócios com telefone, WhatsApp, e-mail, site, redes,
nota e avaliações, ordenados por quem mais ganharia automatizando o atendimento, com o motivo escrito.

Roda no seu computador. Não tem chave de API, crédito nem mensalidade, e os dados ficam com você.

Adaptação da [Liga da I.A](https://ligadaia.com) sobre o
[Google Maps Scraper Kit](https://github.com/Mahanaicoach/google-maps-scraper-kit), de Mahan (AGPL-3.0).
O que mudou em relação ao original está no [LIGA.md](LIGA.md).

## O que ele traz

| Coluna | O que é |
|---|---|
| `title`, `category`, `address` | nome, categoria e endereço no Google Maps |
| `phone`, `telefone_tipo`, `whatsapp` | telefone, tipo (celular, fixo, 0800, número único) e link `wa.me` para celular |
| `emails`, `website` | e-mails achados no site (página inicial, contato e "sobre") e o site |
| `review_rating`, `review_count` | nota e número de avaliações |
| `instagram`, `facebook`, `linkedin`, `tiktok`, `youtube`, `x` | redes publicadas no site |
| `whatsapp_site`, `atendimento_site`, `agendamento_online` | com o **radar**: WhatsApp no site, chat ou CRM instalado, agendamento online |
| `score_ia`, `motivo` | com o **radar**: 0 a 100 e o porquê, ex. `340 avaliações · sem chat no site · WhatsApp no site` |
| `razao_social`, `porte`, `abertura`, `cnae`, `situacao` | com **CNPJ**: dados da Receita pela BrasilAPI |

A tabela de pontos do score está no [LIGA.md](LIGA.md#radar-de-ia---radar-ligado-por-padrão-no-painel).

## Instalar

### Com um agente (Claude Code, Codex, Cursor)
Clone o repositório, abra a pasta no agente e peça:

> instala e inicia o google-maps-leads-br

O agente lê o [`CLAUDE.md`](CLAUDE.md), confere se você tem Python e Chrome, pede autorização para instalar
o que faltar, inicia o motor e devolve o endereço do painel. No Claude Code, `/scrape-setup` faz o mesmo.

### Sem agente

```bash
git clone https://github.com/Liga-da-I-A/google-maps-leads-br.git
cd google-maps-leads-br
py scripts/engine.py start        # Mac e Linux: python3 scripts/engine.py start
```

Precisa de **Python 3.9 ou mais novo** e do **Google Chrome** (ou Edge, Brave, Chromium). Não precisa de
`pip install`. Sem Python no Windows: `winget install -e --id Python.Python.3.12` e reabra o terminal.
Sem Docker, sem conta, sem chave. O passo a passo completo e a solução de problemas estão no
[SETUP.md](SETUP.md).

Prefere Docker? `docker compose up -d`.

## Usar

### Pelo painel
Abra `http://localhost:8080`. Em **O quê**, escolha um dos 179 nichos ou escreva o seu; em **Onde**, a
cidade. Deixe **Radar de I.A.** ligado e clique em **Buscar leads**. Quando o job terminar:

- **Ver leads** abre a lista com filtros (com WhatsApp, sem site, sem chat no site, com e-mail, nota,
  status), ordenada por score, avaliações ou nota.
- O botão de **WhatsApp** abre a conversa de um lead por vez com a sua mensagem inicial
  (`{nome}` vira o nome do negócio). Você decide se envia.
- Cada lead tem **status** (novo, contatado, respondeu, descartado), salvo no navegador.
- **Baixar CSV filtrado** leva a lista com o status para a planilha ou o CRM.

### Pelo agente
Peça em português, do jeito que falaria com alguém da equipe:

- "busca clínicas odontológicas em Campinas com o radar ligado"
- "academias em Curitiba sem chat no site e com WhatsApp"
- "imobiliárias em Recife que reclamam de atendimento, score acima de 60"
- "escritórios de contabilidade em BH, só ME e EPP ativas"

No Claude Code também tem os comandos `/prospectar`, `/scrape`, `/scrape-batch`, `/scrape-setup` e
`/scrape-jobs`. O agente informa as contagens e o caminho do arquivo e **não lê as linhas**: o texto
raspado de sites e fichas fica fora do contexto dele, como proteção contra texto plantado para enganar
agentes. Você lê no painel ou na planilha.

### Pelo terminal

```bash
# radar de I.A.: WhatsApp, chat e agendamento no site, score e motivo
py scripts/scrape.py "clínicas odontológicas em Campinas" --city "Campinas, SP" --radar

# só sites sem chat, com WhatsApp
py scripts/scrape.py "academias em Curitiba" --city "Curitiba, PR" --sem-chat --com-whatsapp

# pequenas e ativas na Receita
py scripts/scrape.py "contabilidade em Belo Horizonte" --city "Belo Horizonte, MG" --porte ME,EPP --ativa

# reclamações de atendimento nas avaliações, score 60 para cima
py scripts/scrape.py "imobiliárias em Recife" --city "Recife, PE" --radar --reviews 5 --score-min 60

# a cidade inteira, passando do limite de ~120 resultados do Google
py scripts/scrape.py "pet shops em Goiânia" --city "Goiânia, GO" --radar --grid 3
```

`py scripts/scrape.py --help` lista todas as opções. As principais:

| Opção | O que faz |
|---|---|
| `--radar` | liga o radar de I.A. e ordena por `score_ia` |
| `--cnpj` | CNPJ do site e dados da BrasilAPI |
| `--sem-chat`, `--score-min N` | só sites sem chat, só score de N para cima (ligam o radar) |
| `--com-whatsapp`, `--so-celular` | só com WhatsApp, só com celular |
| `--porte MEI,ME,EPP`, `--ativa` | porte e situação na Receita (ligam o CNPJ) |
| `--max-rating X`, `--max-reviews N` | nota ou avaliações até um teto |
| `--no-website`, `--min-rating X`, `--min-reviews N`, `--has-email` | filtros do kit original |
| `--reviews N` | lê até N avaliações por lugar (1 a 5) |
| `--tech` | acha pixel do Meta, tag do Google Ads e plataforma do site |
| `--grid 3`, `--deep-scan` | divide a cidade em quadrantes para passar de ~120 resultados |
| `--exclude anterior.csv` | só leads que não vieram numa rodada anterior |
| `--depth N` | lotes de ~20 lugares por busca (padrão 5) |

O padrão é busca em português no Google do Brasil (`--lang pt --country br`).

## Limites honestos
- O Google mostra no máximo uns 120 resultados por busca. `--grid` e `--deep-scan` passam disso, mais devagar.
- E-mail e redes só aparecem quando o negócio publicou no site: a cobertura fica em torno de 40 a 70%.
- O CNPJ só aparece quando está na página inicial em HTML. Site montado só por JavaScript não mostra.
- O score é uma heurística para ordenar a fila. Ele não substitui olhar o negócio antes de abordar.
- O Google muda a página de vez em quando. Se as linhas vierem só com nome e link, o motor precisa de
  atualização: `bash scripts/update.sh`.

## Uso responsável
- Raspar o Google Maps vai contra os termos de uso do Google. Uso pesado sem proxy pode bloquear o seu IP
  por algumas horas (a sua conta do Google não é afetada). Comece com profundidade 5, uma cidade por vez.
- Telefone e e-mail de pessoa são dado pessoal (LGPD). Aborde um a um, diga de onde veio o contato,
  ofereça algo útil para o negócio e tire da lista quem pedir.
- Não faça disparo em massa no WhatsApp. Derruba o número e queima a sua marca.

## Atualizar

```bash
bash scripts/update.sh
```

Puxa a última versão deste repositório e mantém os seus commits. No Windows sem Git Bash:
`git pull https://github.com/Liga-da-I-A/google-maps-leads-br.git main` e `py scripts/engine.py restart`.
O `py scripts/engine.py status` avisa quando sai versão nova.

## Testes

```bash
py engine/test_brasil.py
py engine/test_engine.py
py scripts/test_scrape.py
```

Rodam offline, sem rede e sem Chrome.

## Licença e créditos
Motor, CLI, skill e documentação original: [Mahan](https://github.com/Mahanaicoach), sob
[AGPL-3.0](LICENSE) (até a v2.3.2 era MIT). Veja [CREDITS.md](CREDITS.md) e, para uso comercial fechado,
[COMMERCIAL.md](COMMERCIAL.md). O README original do kit está em
[docs/README-kit-original.md](docs/README-kit-original.md).

Camada brasileira, radar de I.A., integração com a BrasilAPI, painel em português e tradução das
instruções: Liga da I.A. Como a licença é AGPL, esta versão é aberta, e qualquer mudança que você
distribuir ou oferecer como serviço também precisa ser.
