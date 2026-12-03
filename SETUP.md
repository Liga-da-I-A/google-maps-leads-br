# Guia de instalação: google-maps-leads-br

Tradução e adaptação da Liga da I.A (2026-12-03) do guia original de Mahan, em docs/SETUP-kit-original.md.

Este guia leva você de um computador sem nada instalado até uma lista de leads do Google Maps em uns
10 minutos. O motor sobe em segundos. Quase todo o tempo vai no primeiro download do Python, do Chrome
ou do Docker, se você não tiver nenhum deles. O guia é para gente. Um agente segue a skill.

O que a Liga mudou em relação ao kit original está no [LIGA.md](LIGA.md).

---

## 0. Pré-requisitos

Instale uma vez:

| Ferramenta | Para quê | Onde baixar |
|---|---|---|
| **Python 3.9 ou mais novo** | roda o motor e os scripts; a leitura opcional de sites com navegador acrescenta o Playwright | https://www.python.org/downloads |
| **Google Chrome** *(ou Chromium, Edge ou Brave)* | o motor controla o navegador, sem janela | https://www.google.com/chrome |
| **Docker Desktop** *(opcional)* | roda o motor num contêiner, com o próprio Chromium | https://www.docker.com/products/docker-desktop |
| **Claude Code** *(opcional, recomendado)* | deixa o Claude conduzir as buscas por você | https://claude.com/claude-code |
| **git** | clona o kit e roda `scripts/update.sh` depois | https://git-scm.com |

Pelo terminal, o jeito mais rápido:

```bash
# Windows (PowerShell)
winget install -e --id Python.Python.3.12
winget install -e --id Google.Chrome

# Mac (Homebrew)
brew install python@3.12
brew install --cask google-chrome

# Linux (Debian, Ubuntu)
sudo apt install python3
```

Sem Homebrew no Mac, baixe o Python em https://www.python.org/downloads. No Windows, feche e abra o
terminal de novo depois de instalar o Python, senão o comando `py` não aparece.

O kit básico roda só com a biblioteca padrão do Python. Não precisa de `pip install`.

Não tem navegador e não quer instalar um? Pode pular. O primeiro `py scripts/engine.py start` baixa uma
vez o Chrome for Testing do Google, cerca de 100 MB, para a pasta `.engine/` do kit, e só roda o
arquivo se ele bater com o SHA-256 fixado em `engine/browser.py`.

Confira o Python:
```bash
py --version            # Windows
python3 --version       # Mac e Linux. Tem que mostrar 3.9 ou mais novo
```

> **Notas por sistema:**
> - **Windows:** se instalar o Python pelo site, marque **Add python.exe to PATH**. Este guia mostra
>   primeiro o comando com `py` (Windows) e depois com `python3` (Mac e Linux). O script bash
>   `scrape.sh` precisa do **WSL2** ou do **Git Bash**. Windows em processador Arm roda o Chrome for
>   Testing x64 por emulação.
> - **macOS:** o primeiro comando `git` ou `python3` pode pedir para instalar as Command Line Tools.
>   Clique em Instalar, espere e rode o comando de novo. Apple Silicon e Intel rodam nativamente.
> - **Linux:** o Chromium em snap do Ubuntu não pode ser controlado desse jeito, então o motor o ignora
>   e usa o Google Chrome, um Chromium fora do snap ou o Chrome for Testing baixado. Num servidor sem
>   interface, o motor imprime a linha de `apt-get install` com as bibliotecas que o Chrome precisa. O
>   Ubuntu 23.10 em diante bloqueia o sandbox do Chrome para navegador fora de `/opt` (AppArmor); nesse
>   caso o motor roda o Chrome sem sandbox.

---

## 1. Baixar o kit

Clone o repositório da Liga e entre na pasta:
```bash
git clone https://github.com/Liga-da-I-A/google-maps-leads-br.git
cd google-maps-leads-br
```

Se alguém já te passou a pasta, basta entrar nela com `cd`.

Crie a sua configuração local. É opcional, os valores padrão funcionam como estão:
```bash
copy .env.example .env     # Windows (cmd ou PowerShell)
cp .env.example .env       # Mac e Linux
```

---

## 2. Iniciar o motor

Escolha um jeito. Os dois rodam o mesmo motor, na mesma porta, com a mesma API e o mesmo painel.

**A. Sem Docker** (Python e Chrome neste computador):

```bash
py scripts/engine.py start        # Windows
python3 scripts/engine.py start   # Mac e Linux
```

Ele mostra o navegador que encontrou e `✓ Engine running: http://localhost:8080`. O motor guarda os
jobs, os resultados e o log em `.engine/`, dentro da pasta do kit. Os outros comandos:

```bash
py scripts/engine.py status    # está rodando? com qual navegador?
py scripts/engine.py restart   # depois de uma atualização ou de mudar o .env
py scripts/engine.py stop
```

No Mac e no Linux, troque `py` por `python3`.

O motor não volta sozinho depois de reiniciar o computador. Rode `start` quando for buscar.

Um job que estava no meio quando o motor parou (`stop` ou `restart`, `docker compose restart` ou
`stop`, um travamento, o computador reiniciado) continua da última palavra-chave terminada quando o
motor sobe de novo, com o que sobrou do `max_time`. A palavra-chave interrompida é buscada de novo. Se
o motor travar ou for encerrado mais de 3 vezes durante o mesmo job, o job fica como falho e as linhas
encontradas são mantidas. O `scripts/scrape.py` continua acompanhando o job durante um reinício curto
do motor (cerca de 1 minuto).

**B. Com Docker** (Docker Desktop instalado e aberto):

```bash
docker compose up -d
```

A primeira vez monta a imagem do motor a partir do `Dockerfile`: Python mais o Chromium do Debian,
cerca de 300 MB de download e 1,2 GB em disco, mais ou menos um minuto. Depois disso sobe em segundos
e reinicia junto com o Docker. Confira com `docker compose ps`.

Vindo do jeito A? Pare o motor nativo antes (`py scripts/engine.py stop`). Os dois têm listas de jobs
separadas, então um job iniciado num não aparece no outro.

**Depois confira**, nos dois casos:

```bash
py scripts/engine.py status        # Windows. Deve mostrar ✓ Running on http://localhost:8080
python3 scripts/engine.py status   # Mac e Linux
```

Quando sai uma versão nova do google-maps-leads-br, o `status` acrescenta uma linha
(`↑ Saiu a versão v1.1.0 do google-maps-leads-br (esta cópia é a v1.0.0). Atualize: bash scripts/update.sh`)
e o painel mostra o mesmo aviso abaixo do título. Os dois consultam as releases públicas do repositório
da Liga no GitHub uma vez por dia, sem nada sobre você no pedido. `SCRAPER_NO_UPDATE_CHECK=1` no `.env`
desliga a consulta do `status`. A do painel roda no seu navegador e não lê o `.env`. Nada se atualiza
sozinho.

Para atualizar:
```bash
bash scripts/update.sh
```
Ele puxa a branch `main` de https://github.com/Liga-da-I-A/google-maps-leads-br e mantém os seus
próprios commits. No Windows sem Git Bash, faça na mão:
```bash
git pull https://github.com/Liga-da-I-A/google-maps-leads-br.git main
py scripts/engine.py restart
```

O `status` só imprime `✓ Running on http://localhost:<port>` quando quem responde é o motor deste kit
(ele confere o cabeçalho `X-Engine`, então outro programa na mesma porta não engana). O motor também
serve um painel e a documentação da API no navegador:
- Painel: **http://localhost:8080**
- Documentação da API: **http://localhost:8080/api/docs** (uma página simples; o JSON OpenAPI fica em
  http://localhost:8080/api/openapi.json). Nenhum dos dois pede a chave da API.

O painel está em português, com tema claro e escuro. Em **Nova busca** ficam dois campos:
- **O quê:** digite algumas letras e escolha um dos 179 nichos em português (clínica odontológica,
  academia, imobiliária, contabilidade...), ou digite o seu próprio nicho e aperte Enter.
- **Onde:** escolha uma cidade da lista, com cerca de 168 mil cidades do GeoNames e as do Brasil
  primeiro (por exemplo "Campinas, São Paulo, BR"). Este campo só aceita o que está na lista, então a
  busca nunca cita um lugar que não existe.

Dá para escolher quantos de cada quiser. Cada tipo de negócio é buscado em cada cidade, um job por
cidade, com o mapa centralizado nela ("Clínicas odontológicas em Campinas, São Paulo"). Apertar Enter
nos campos adiciona a escolha e nunca dispara a busca.

Abaixo deles, em **Coletar**, há quatro opções:
- **Radar de I.A.** (ligado): abre o site de cada negócio e procura WhatsApp publicado, chat ou CRM
  instalado e agendamento online, e calcula o `score_ia` (0 a 100) com o motivo em texto.
- **E-mails** (ligado) e **Redes sociais** (ligado): leem a página inicial de cada negócio.
- **CNPJ e porte** (desligado): lê o CNPJ no rodapé do site e consulta a BrasilAPI.

O botão **?** ao lado do Radar e do CNPJ explica cada um. Três seções recolhidas guardam o resto:
- **Local e idioma:** zoom, idioma (padrão `pt`) e país (padrão: o da cidade).
- **Opções avançadas:** profundidade, tempo máximo em segundos, avaliações por lugar (0 a 5), a
  conferência do domínio de cada e-mail (registro MX) e a leitura de sites com navegador (Playwright).
- **Proxies:** um por linha. `http://` e `https://` funcionam com ou sem `usuário:senha`; `socks5://`
  funciona sem login.

Clique em **Buscar leads**. A lista **Buscas** mostra o status de cada job (na fila, buscando, pronto,
falhou) com uma barra de progresso, e os botões **Ver leads**, **CSV de leads**, **CSV completo**,
**JSON** e **Apagar**. Os horários aparecem no fuso do seu computador, e a etapa de avaliações aparece
como "lendo avaliações 7 de 20". O erro de um job, se houver, aparece abaixo do nome dele. Enquanto o
job roda, os downloads trazem as linhas encontradas até ali, num arquivo com o nome da busca (por
exemplo `clinicas-odontologicas-em-campinas-sao-paulo-c063a815-leads.csv`).

- **CSV de leads** é a lista de prospecção: os 8 campos de lead com `telefone_tipo` e `whatsapp` logo
  depois do telefone, as colunas de redes sociais e, quando ligados, as do radar e do CNPJ. E-mails
  inválidos saem pelas mesmas regras dos scripts. Com o radar, as linhas vêm do maior `score_ia` para o
  menor.
- **CSV completo** e **JSON** trazem todas as colunas brutas.
- Os scripts também leem as páginas de contato dos sites, então acham mais e-mails que o painel.

**Ver leads** abre o visualizador do job:
- Filtros por texto (nome, categoria ou endereço), nota mínima e status, e os botões Com WhatsApp, Sem
  site, Sem chat no site, Com e-mail e Esconder descartados.
- Ordenação por maior score de I.A., mais avaliações, melhor nota, pior nota ou nome.
- **Mensagem inicial do WhatsApp:** escreva o texto uma vez; `{nome}` vira o nome do negócio. O botão
  **Abrir WhatsApp** de cada lead abre a conversa com o texto pronto e você decide se envia. Uma
  conversa por vez.
- **Status** por lead (novo, contatado, respondeu, descartado), salvo no seu navegador. Abrir o
  WhatsApp de um lead novo marca ele como contatado.
- **Baixar CSV filtrado** salva o que está na tela, com o status de cada lead, pronto para subir no CRM.

> **Limite do Google e a lei.** O motor faz pedidos reais ao Google Maps. Uso leve não tem problema.
> Jobs grandes um atrás do outro, `depth` alta, muitas palavras-chave ou rodadas agendadas sem proxy
> podem fazer o Google limitar o seu IP por minutos ou horas. A sua conta do Google não é afetada. Rode
> um job por vez, comece com `depth 5` e use proxies em rodadas grandes ou repetidas. Raspar o Google
> Maps vai contra os termos de uso do Google. Telefone e e-mail são dado pessoal e, no Brasil, caem na
> **LGPD**: aborde um a um, diga de onde veio o contato, tire da lista quem pedir e não faça disparo em
> massa no WhatsApp. Usando a lista fora do Brasil, valem também as regras locais, como GDPR, CCPA e
> CAN-SPAM. Mais em [Uso responsável](LIGA.md#uso-responsável).

---

## 3. Primeira busca pelo terminal

Use o script em Python, que não precisa de dependência nenhuma:

```bash
py scripts/scrape.py "clínicas odontológicas em Campinas" --city "Campinas, SP" --radar        # Windows
python3 scripts/scrape.py "clínicas odontológicas em Campinas" --city "Campinas, SP" --radar   # Mac e Linux
```

A busca sai em português e no Google do Brasil (`--lang pt --country br` são o padrão). Nos próximos
exemplos aparece só `py`; no Mac e no Linux, troque por `python3`.

Com coordenadas no lugar da cidade, o formato é `"<palavra-chave>" <lat> <lon>`:

```bash
py scripts/scrape.py "academias em Belo Horizonte" -19.9167 -43.9345 --depth 5
```

Ou o script bash, com os argumentos `"<palavra-chave>" <lat> <lon> [depth]`:

```bash
bash scripts/scrape.sh "padarias em Curitiba" -25.4284 -49.2733 5
```

Os dois criam o job, acompanham até terminar, baixam o CSV e mantêm os 8 campos de lead, com
`telefone_tipo` e `whatsapp`. O script bash mostra uma prévia curta. O script Python mostra contagens e
o caminho do arquivo, sem nenhum valor raspado, para que um agente de I.A. que o rode nunca leia texto
de terceiros. No Claude Code, no Codex e no Gemini CLI, o hook do kit (`scripts/preview_hook.py`) mostra
as 10 primeiras linhas para você no chat, e o agente nunca as recebe. O Codex e o Gemini CLI pedem que
você confie no hook do projeto na primeira vez. O `scripts/leads.py` responde perguntas sobre um arquivo
salvo (contagens, filtros, ordenação) do mesmo jeito, e `--open` abre o arquivo.

Enquanto acompanha o job, o script Python mostra o andamento, por exemplo `keyword 2/3, 41 places, 50%`.
Ele também acrescenta as seis colunas de redes sociais (`--no-socials` tira). O resultado completo vai
para um arquivo. Cada nível de `depth` carrega mais um lote de uns 20 lugares, então depth 5 traz até
uns 100, perto do limite do Google, de uns 120 por busca.

**Sem coordenadas.** Passe `--city` e o script descobre a localização da cidade:
```bash
py scripts/scrape.py "escritórios de contabilidade em Goiânia" --city "Goiânia, GO" --depth 5
```

**Várias palavras-chave num job só**, a partir de um arquivo com uma palavra-chave por linha (linhas em
branco e linhas que começam com `#` são ignoradas; o formato está em `examples/queries.example.txt`):
```bash
py scripts/scrape.py --keywords-file minhas-buscas.txt --city "Florianópolis, SC"
```

**Passar do limite de ~120 resultados por busca.** `--grid 3` divide a cidade numa grade 3 x 3 de
pedaços do mapa. São 9 jobs, um de cada vez, com os repetidos removidos:
```bash
py scripts/scrape.py "imobiliárias em Porto Alegre" --city "Porto Alegre, RS" --grid 3
```

`--deep-scan` é a opção marcada com `!` (mais lenta): roda a grade (3 x 3, a não ser que `--grid` diga
outro tamanho) e depois divide em 4 sub-pedaços, um nível de zoom mais perto, cada pedaço que voltou no
limite do Google, uns 120 lugares por palavra-chave. Tudo é deduplicado pelo `place_id`. Chega a 5 vezes
o número de pedaços, uns 25 s cada por palavra-chave; o script mostra a estimativa de tempo antes de
começar.

**Buscando em outro país?** `--lang` define o idioma da interface (nomes de categoria, texto dos
horários), e `--country` o país, em 2 letras, para o qual o Google ordena e formata os resultados
(padrão: `br`). Por exemplo, `--lang en --country us`. Os telefones vêm como o Google mostra naquele
mercado. No Brasil, no formato nacional, como `(11) 98765-4321`; nos Estados Unidos, internacional,
`+1 …`.

### Opções da Liga

| Opção | O que faz |
|---|---|
| `--radar` | lê a página inicial de cada site: WhatsApp publicado, chat ou CRM instalado, agendamento online e CNPJ; calcula `score_ia` (0 a 100) e `motivo` e ordena do maior para o menor. Com `--reviews`, conta reclamações de atendimento nas avaliações |
| `--cnpj` | CNPJ do site (com dígito conferido) e dados públicos da BrasilAPI: razão social, porte, abertura, CNAE e situação, sem o quadro de sócios |
| `--so-celular` | só quem tem celular no Google Maps |
| `--com-whatsapp` | só quem tem WhatsApp (celular no Maps ou no site) |
| `--sem-chat` | só sites sem chat nem CRM instalado (liga o `--radar`) |
| `--score-min N` | só `score_ia` de N para cima (liga o `--radar`) |
| `--max-rating X` | só notas até X (quem tem reputação para melhorar) |
| `--max-reviews N` | só negócios com até N avaliações |
| `--porte LISTA` | só estes portes, por exemplo `MEI,ME,EPP` (liga o `--cnpj`) |
| `--ativa` | só empresas com situação ATIVA na Receita (liga o `--cnpj`) |

```bash
py scripts/scrape.py "academias em Curitiba" --city "Curitiba, PR" --radar --porte ME,EPP --ativa
py scripts/scrape.py "imobiliárias em Recife" --city "Recife, PE" --radar --reviews 5 --score-min 60
```

O `--cnpj` é a única opção que fala com um serviço além do Google e dos sites das empresas
(brasilapi.com.br). A tabela de como o `score_ia` é montado está no [LIGA.md](LIGA.md), na seção
Radar de I.A.
As opções do kit original continuam valendo (`--min-rating`, `--min-reviews`, `--no-website`,
`--has-phone`, `--has-email`, `--exclude`, `--limit`, `--tech`, `--verify-emails`...). A lista
completa sai com `py scripts/scrape.py --help`.

### Avaliações, horários e reviews

Sem login, o Google dá a um navegador cujo user agent diz `HeadlessChrome` a sua "visão limitada": sem
número de avaliações, só o horário de hoje e sem reviews. O motor roda o Chrome sem janela, então envia
o user agent do próprio Chrome com `HeadlessChrome` trocado por `Chrome` (mesmo sistema e mesma versão;
nada mais muda). Com isso o Google devolve (conferido ao vivo no macOS, Linux, Windows e Docker em
2026-10-31, pelo autor do kit original; o Google pode mudar isso a qualquer momento) `review_count`, os
horários da semana em `open_hours` (em JSON, como `{"Monday": ["7 AM–9 PM"], ...}` numa busca em
inglês; os nomes dos dias e os horários vêm no idioma do `--lang`, do jeito que o Google escreve) e
`reviews_link`, com ou sem Docker e também
com o headless shell baixado. `--min-reviews` filtra pelo número de avaliações. O Google ainda pode
deixar algum campo de fora; se faltar o número em todas as linhas, o script avisa e pula esse filtro em
vez de descartar tudo.

O texto das avaliações vem pela API crua: ponha `"reviews_max"` (0 a 5) no corpo do job. O motor abre o
painel de cada lugar, uma página por lugar. Ele preenche `user_reviews` (uma lista JSON de
`{"Rating", "When", "Description"}`, sem nome nem foto de quem avaliou) e `reviews_per_rating`
(`{"1": n, ... "5": n}`). No terminal, `scripts/scrape.py --reviews 3` acrescenta as duas colunas aos 8
campos de lead. Com `--radar`, as avaliações lidas também alimentam a contagem de reclamações de
atendimento.

As URLs das fotos do negócio que vêm na busca entram na coluna `images`, sem carregar páginas a mais.
Use `--full` para manter essa coluna na saída do script. As fotos ficam como link, não são baixadas.

Prefere não mexer no user agent? Ponha `SCRAPER_HEADLESS=0` no `.env` e reinicie com
`py scripts/engine.py restart`. O Chrome passa a rodar como uma janela normal, posicionada fora da tela,
com o user agent original, e recebe os mesmos dados. A janela precisa de uma tela (não serve no Docker
nem em servidor sem interface) e de um Chrome, Chromium, Edge ou Brave instalado (o headless shell
baixado não abre janela). No macOS aparece um segundo ícone do Chrome no Dock, e a janela pode roubar o
foco quando um job começa.

---

### Leitura opcional de sites com navegador (Playwright)

A leitura padrão de e-mails e redes sociais por HTTP não precisa de `pip`. Para sites que dependem de
JavaScript, ou que não mostram e-mail nem rede social por HTTP, instale o leitor opcional num ambiente
virtual. Ele usa o Chrome ou Chromium que o kit já usa, sem baixar outro navegador.

```bash
python3 -m venv .engine/playwright-venv
source .engine/playwright-venv/bin/activate
python -m pip install -r requirements-browser.txt
python scripts/scrape.py "cafeterias em São Paulo" --city "São Paulo, SP" --depth 1 --browser-sites
```

No Windows, crie com `py -m venv .engine/playwright-venv`, ative com
`.engine\playwright-venv\Scripts\Activate.ps1` e use `python` nos comandos seguintes.

- Script: `--browser-sites` tenta de novo as páginas onde os e-mails ou as redes pedidas não
  apareceram. A busca de e-mail também tenta as páginas de contato e "sobre" renderizadas quando
  precisa. As redes sociais são links encontrados nos sites dos negócios; as redes em si não são
  raspadas.
- API: use `"browser_sites": true` junto com `email` e/ou `socials`. Inicie o motor com o Python do
  mesmo ambiente virtual, para ele conseguir importar o Playwright. A leitura de sites pela API lê as
  páginas iniciais.
- Painel: marque **Abrir sites com navegador (Playwright)** em Opções avançadas. Dependência opcional
  faltando é avisada antes de o job começar. A imagem Docker padrão não instala esse pacote.
- As consultas HTTP terminam antes das novas tentativas com navegador, então uma tentativa lenta nunca
  ocupa vaga de leitura HTTP. No máximo duas tentativas com navegador rodam ao mesmo tempo. Cada página
  tem no máximo 20 segundos; o script divide 30 segundos de navegador entre e-mails, páginas de contato
  e redes. A API também limita as tentativas a 30 segundos ou ao tempo que sobra da leitura de sites, o
  que for menor. Cada execução ou job abre um navegador e carrega cada página num contexto novo dentro
  dele; fechar leva no máximo uns 5 segundos. Esgotado o tempo, as tentativas restantes registram
  `budget_exhausted` em vez de esperar mais páginas. As tentativas também são puladas quando sobram
  menos de três segundos para abrir o navegador. Script lento de terceiros não descarta uma página que
  já dá para usar: a renderização tem esperas limitadas pelo DOM e pelo conteúdo de contato. As páginas
  bloqueiam download de imagem, mídia e fonte.
- `website_fetch_status` registra `http`, `rendered`, `blocked`, `timeout`, `budget_exhausted` ou `error`.
  Fica a melhor leitura: `rendered` ganha de `http`, e uma tentativa com navegador que falhou ou foi
  pulada mantém o `http`. `timeout` quer dizer que a própria leitura HTTP estourou o tempo. Uma página
  renderizada pode não ter contato publicado. Login, CAPTCHA e acesso negado podem continuar
  inacessíveis; o leitor não resolve isso.

Testes: `py engine/test_website_browser.py` roda offline. Com o Playwright instalado,
`GMSKIT_BROWSER_LIVE=1 python engine/test_website_browser.py` também renderiza um exemplo local em
JavaScript e confere redirecionamentos bloqueados ou privados. Referência:
https://playwright.dev/python/docs/library .


## 4. Rodar pelo Claude Code ou outro agente

O kit traz uma skill do Claude Code que ensina o agente a rodar `scripts/scrape.py` em toda busca, o que
a saída contém e as regras de segurança. Ela funciona com Claude Code, Codex, Cursor e qualquer outra
ferramenta compatível com [Agent Skills](https://agentskills.io). Nesta pasta (Opção A), dois arquivos
fazem o trabalho; `npx skills add` (Opção B) instala só o segundo:

1. **[CLAUDE.md](CLAUDE.md)** carrega sozinho quando você abre esta pasta no Claude Code. Ele diz ao
   agente o que é o kit, como instalar na primeira vez e as regras principais, em português.
2. **[.claude/skills/google-maps-scraper/SKILL.md](.claude/skills/google-maps-scraper/SKILL.md)** é a
   skill. O agente carrega quando precisa, para ver as opções do script e as boas práticas.

Não há nada para conectar. O motor é uma API HTTP local em `http://localhost:8080`, e o agente usa essa
API pelos scripts do próprio kit, com o acesso normal ao terminal.

**Opção A: abrir a pasta no Claude Code.** A skill e os comandos com barra carregam sozinhos.

```bash
cd google-maps-leads-br
claude            # inicia o Claude Code dentro desta pasta
```

**Opção B: instalar a skill num agente que você já usa.**

```bash
npx skills add Liga-da-I-A/google-maps-leads-br
```

O motor vem com o kit, então na Opção B instale o kit também (passo 1) e inicie o motor (passo 2), ou o
agente vai pedir isso.

Depois peça em português normal:
> "Confere se o coletor está rodando e busca **clínicas odontológicas em Campinas**, profundidade 5,
> com o radar ligado. Depois me diz quantos têm WhatsApp e quantos estão sem chat no site."

O agente confere se o motor está no ar e inicia se não estiver. Depois roda `scripts/scrape.py` em
segundo plano, que cria o job, espera e salva o arquivo, e te entrega as contagens e o caminho. As
linhas aparecem para você pelo hook do kit. Ele segue as regras de segurança da skill em toda execução.

> **MCP é opcional.** Dá para embrulhar a API num servidor Model Context Protocol, mas uma instalação
> local de um usuário só não precisa disso. A skill e a API local fazem o mesmo trabalho com menos
> configuração.

### Comandos com barra

O Claude Code também oferece estes comandos. Digite `/` para ver:

| Comando | O que faz |
|---|---|
| `/prospectar <nicho> em <cidade, UF> [profundidade] [cnpj]` | Lista de prospecção com o radar de I.A. ligado, do maior `score_ia` para o menor |
| `/scrape <tipo de negócio> em <cidade, UF> [profundidade]` | Uma busca, com as contagens no final |
| `/scrape-batch <arquivo-de-palavras> [--city "Cidade, UF"]` | Muitas buscas num job só |
| `/scrape-setup` | Instala e inicia o motor, com checagem de saúde |
| `/scrape-jobs [list \| delete <id>]` | Lista ou apaga jobs |

Pedidos em texto livre também funcionam: *"busca academias em Fortaleza com telefone."* Os scripts do
kit e as formas exatas de `docker compose` que este guia usa já estão liberados em
`.claude/settings.json`; o resto pede permissão como sempre.

---

## 5. Parar e limpar

Sem Docker:
```bash
py scripts/engine.py stop   # os jobs e resultados ficam em .engine/data
```
Para apagar tudo que o motor guardou (jobs, resultados, o log e um Chrome baixado), pare o motor e
apague a pasta `.engine`. Para desinstalar o motor nativo por completo, rode `py scripts/engine.py stop`
e apague a pasta do kit. Os jobs ficam em `.engine/` dentro dela, e o Chrome for Testing baixado também.

Com Docker:
```bash
docker compose stop      # pausa (mantém os dados e a imagem)
docker compose down      # para e remove o contêiner (mantém o volume de dados)
docker compose down -v   # TAMBÉM apaga o volume de jobs e resultados (zera tudo)
docker compose down -v --rmi local   # desinstalação completa: também apaga a imagem do motor, ~1,2 GB
```

O `down -v` deixa a imagem do motor no disco. Para desinstalar tudo, rode
`docker compose down -v --rmi local` e apague a pasta do kit.

Os resultados se acumulam. Apague jobs antigos com o botão **Apagar** do painel (ele pede confirmação),
ou:
```bash
py scripts/engine.py jobs              # ids, do mais novo para o mais antigo
py scripts/engine.py delete <job-id>
```

Os comandos com `py` são do Windows; no Mac e no Linux, use `python3`.

---

## 6. Solução de problemas

Nos comandos abaixo, `py` é o Windows; no Mac e no Linux, use `python3`.

| Sintoma | Solução |
|---|---|
| `curl: connection refused` na :8080, ou `Scraper not reachable` | O motor não está rodando. `py scripts/engine.py start` (ou `docker compose up -d`) e depois `py scripts/engine.py status`. |
| `✗ Port 8080 is in use` no `engine.py start` | Outro programa ocupa a porta. Pare esse programa, ou copie `.env.example` para `.env` (pule se já tiver um `.env`), ponha `SCRAPER_PORT=8081` nele e inicie de novo. |
| `Cannot connect to the Docker daemon` / `docker: command not found` | O Docker Desktop não está aberto (ou não está instalado). Abra o Docker Desktop, espere o ícone da baleia parar de se mexer e rode `docker compose up -d` de novo. Ou use o motor sem Docker (§2 A). |
| `Empty reply from server` ou `Connection reset` logo depois de `docker compose up -d` | O motor ainda está subindo, leva alguns segundos. Os scripts esperam; no navegador, recarregue a página. |
| `Permission denied` ao rodar `./scripts/scrape.sh` | O arquivo perdeu a permissão de execução (download em ZIP faz isso). Rode `bash scripts/scrape.sh …`. |
| `port is already allocated`, ou `ports are not available: ... address already in use` no Docker Desktop, ou outro programa já usa a 8080 | Copie `.env.example` para `.env` (pule se já tiver um `.env`), ponha `SCRAPER_PORT=8081` nele e inicie o motor de novo (`py scripts/engine.py restart` ou `docker compose up -d`). O motor, o Compose e os dois scripts leem o mesmo arquivo, então não precisa editar mais nada. No Docker, a porta dentro do contêiner continua 8080 (não mude o lado direito do mapeamento). Se o seu `.env` ainda tiver uma linha `SCRAPER_BASE_URL`, apague ou atualize a porta dela: ela tem prioridade sobre `SCRAPER_PORT`. Os comandos com barra e a skill mostram `localhost:8080` nos exemplos. O Claude roda antes `py scripts/engine.py status`, que lê a porta do `.env`, já está liberado em qualquer porta e mostra a URL certa. **Uma segunda cópia do kit no mesmo computador** (o kit original ao lado deste, um clone de teste): mude `SCRAPER_PORT` no `.env` dela. Sem Docker, basta isso, porque cada cópia tem a própria pasta `.engine/`. Com Docker, ponha também em `COMPOSE_PROJECT_NAME` um nome que ninguém usa (`docker compose ls` lista os nomes), como o `.env.example` mostra; com o nome padrão, `docker compose up -d` toma o contêiner da outra cópia. |
| `422 missing max time` | O corpo do job precisa de `max_time` (em **segundos**, por exemplo `300`). |
| `422 missing geo coordinates` | Só um de `lat` e `lon` foi enviado. Mande os dois, como **texto** (por exemplo `"-22.9056"`), ou nenhum. Sem nenhum, o Google posiciona a busca pelo lugar citado na palavra-chave ("clínicas odontológicas em Campinas"). |
| `422 missing name` / `422 missing lang` | O corpo do job precisa de `name` (qualquer rótulo) e `lang` (`"pt"`). São quatro campos obrigatórios: `name`, `keywords`, `lang`, `max_time`. Mande `lat` e `lon` juntos ou nenhum dos dois; mandar os dois é o recomendado, porque centraliza o mapa com precisão. |
| `422 invalid proxy: Chrome cannot log in to a SOCKS5 proxy` | O Chrome não aceita usuário e senha em SOCKS5. Use o endereço `http://usuario:senha@host:porta` do fornecedor (com caracteres especiais codificados para URL), ou um proxy SOCKS5 que libere o seu IP. |
| Um job `failed` (no painel, "falhou") | O `Error` dele diz o motivo: o painel mostra abaixo do nome do job, e o `scripts/scrape.py` imprime e tenta de novo uma vez depois de 60 s, a não ser que tentar de novo não adiante. `Chrome cannot start … error while loading shared libraries`: rode a linha de `apt-get install` da mensagem. `No Chrome, Chromium, Edge or Brave found`: rode `py scripts/engine.py start`, que baixa um. `unusual-traffic page`: o Google está limitando o seu IP. O motor já esperou e tentou a palavra-chave de novo (`Waited and retried N time(s)`) e guardou as linhas encontradas antes disso; espere, ou use proxies. Erro com `ERR_PROXY`, `ERR_SOCKS` ou `ERR_TUNNEL`: o proxy está errado ou fora do ar. `proxy login refused: the proxy answered 407 to its username and password`: o usuário ou a senha do proxy estão errados; o `scripts/scrape.py` não tenta de novo. `the engine stopped while this job ran`: o motor travou ou foi encerrado mais de 3 vezes durante este job; as linhas encontradas ficam guardadas. |
| `The engine says: stopped at max_time` | O job ficou sem tempo e guardou as linhas que tinha. Aumente `--max-time` (segundos, padrão 600) ou diminua `--depth`. |
| `website(s) not checked: ran out of time` ou `reviews read for N of M places: ran out of time` | A leitura de sites ou de avaliações de um job da API crua parou no limite de tempo do job; as linhas estão completas, essas colunas não. Aumente `max_time`. |
| `--min-reviews ignored` | O Google não devolveu número de avaliações nesta rodada. O filtro é pulado para não descartar todas as linhas; veja o log do motor e use `--min-rating` se precisar. |
| A busca parece lenta | O Google Maps em si é rápido: uma busca com depth 2 leva uns 5 segundos. Quase todo o tempo vai na leitura de e-mails, que visita o site de cada negócio, 16 por vez. `--no-email` pula essa parte. O `--radar` e o `--cnpj` também leem os sites. A opção de e-mails do painel lê só as páginas iniciais. |
| CSV vazio | Palavra-chave restrita demais ou coordenadas erradas. Confira `lat`/`lon` (latitude primeiro; no Brasil as duas são negativas) e tente uma palavra-chave mais ampla. |
| Colunas do CNPJ vazias | O site não publica o CNPJ no rodapé, o dígito verificador não bateu ou a BrasilAPI não respondeu. A consulta precisa de internet além do Google. |
| A montagem no Docker é lenta | Normal na primeira vez: baixa o Python e o Chromium uma vez e guarda em cache. |
| `docker: 'compose' is not a docker command` / `unknown shorthand flag: 'd'` | Falta o plugin do Compose. Ele vem com o Docker Desktop; desinstalar o Desktop deixa um **link simbólico quebrado** em `~/.docker/cli-plugins/` que parece instalado e não funciona (`ls -l ~/.docker/cli-plugins/docker-compose`). Instale (`brew install docker-compose`), ou deixe o Docker de lado e use §2 A. |
| `no space left on device` na montagem | Quem encheu foi o disco da **máquina virtual**, e o do seu Mac pode estar folgado. Colima, Lima e Docker Desktop rodam um disco virtual de tamanho fixo. Confira com `docker system df`, libere espaço com `docker image prune -a` ou aumente o disco (Colima: `colima stop && colima start --disk 60`). A imagem leva o Chromium, então reserve alguns GB. |

### Atualizando do kit 1.x

Os membros da Liga começaram direto nesta versão, então não há 1.x para migrar. Quem vem de uma cópia
1.x do kit original de Mahan encontra o passo a passo e a lista do que mudou nas colunas em
[docs/SETUP-kit-original.md](docs/SETUP-kit-original.md#upgrading-from-kit-1x). Repare que o
`scripts/update.sh` deste repositório atualiza pela versão da Liga e não faz mais essa migração.

---

## 7. Boas práticas

A skill traz as regras completas. O essencial:
- Rode toda busca pelo `scripts/scrape.py` (`--city` ou `<lat> <lon>`, `--max-time` em segundos).
- Comece com `depth 5` e rode um job por vez. Aumente a profundidade só quando precisar.
- Deixe a busca de e-mails ligada, como vem por padrão, porque o e-mail é um dos campos mais valiosos do
  lead. Use `--no-email` para uma rodada mais rápida sem eles.
- Para prospecção de I.A., ligue o `--radar` e comece pelos leads de maior `score_ia`. O score ordena a
  lista e ajuda a abrir a conversa; ele não decide por você.
- Aborde um lead por vez, diga de onde veio o contato e tire da lista quem pedir (LGPD). Nada de disparo
  em massa no WhatsApp: derruba o número e queima a sua marca.
- Use proxies em jobs grandes. Com vários, as palavras-chave se revezam, e uma que o Google recusar vai
  pelo próximo.
- Nunca faça commit dos arquivos de resultado. Eles já estão no `.gitignore`.
- Mexeu em alguma coisa? `py scripts/test_scrape.py`, `py engine/test_engine.py` e
  `py engine/test_brasil.py` rodam os testes offline, sem motor, sem rede e sem Chrome. O
  `scripts/test_scrape.py` leva segundos, e o `engine/test_engine.py` de um a dois minutos.
