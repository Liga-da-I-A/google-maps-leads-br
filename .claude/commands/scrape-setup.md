---
description: Instala o que faltar (Python, Chrome), inicia o motor local do google-maps-leads-br e confere se está no ar.
---
Prepare o motor do kit neste computador. Fale em português do Brasil e explique cada passo em uma frase,
sem jargão: quem pede isso pode nunca ter usado um terminal.

1. **Python.** Rode `py --version` (Windows) ou `python3 --version` (Mac e Linux). Precisa ser 3.9 ou mais
   novo. Se não tiver, peça autorização e instale como diz "Primeira vez neste computador" no `CLAUDE.md`
   (winget no Windows, Homebrew no Mac, apt no Linux). No Windows, avise que o terminal precisa ser reaberto
   depois da instalação.
2. **Como o motor vai rodar.** Por padrão, sem Docker: na pasta do kit, rode `py scripts/engine.py status`.
   Se disser que o motor está rodando, vá para o passo 4. Ele cita o navegador que o motor vai usar; se não
   achar nenhum, o `start` baixaria o Chrome for Testing uma vez (uns 100 MB, conferido por SHA-256), então
   peça autorização antes, ou sugira instalar o Google Chrome (comando no `CLAUDE.md`) ou usar Docker. Se o
   usuário usa Docker, confira com `docker ps` (se der erro, indique o **Docker Desktop**, link no
   `SETUP.md` §0, e pare aqui) e rode `docker compose up -d`; a primeira vez monta a imagem, uns minutos.
3. Sem Docker, inicie o motor: `py scripts/engine.py start` (Mac e Linux: `python3 scripts/engine.py start`).
4. **Confira se está no ar:** `py scripts/engine.py status` deve imprimir `✓ Running on http://localhost:<porta>`.
   Ele só imprime isso quando quem responde é o motor deste kit, e a URL é a base de tudo depois. Se a porta
   não for 8080, diga ao usuário; os scripts leem do `.env` sozinhos. Porta ocupada por outro programa:
   copie `.env.example` para `.env`, ponha `SCRAPER_PORT=8081` e rode `start` de novo.
5. **Entregue.** Diga que está pronto, passe o endereço do painel e sugira o primeiro pedido: `/prospectar
   clínicas odontológicas em Campinas, SP`, `/scrape academias em Curitiba, PR` ou em linguagem normal
   ("busca imobiliárias em Recife sem chat no site").
6. **Mostre este aviso uma vez, quando a instalação der certo:**
   > **Antes de buscar:** o motor faz pedidos reais ao Google Maps. Uso leve não tem problema. Muitas
   > buscas seguidas, profundidade alta, muitas palavras-chave ou rodadas agendadas sem proxy podem
   > bloquear o seu IP no Google por um tempo, em geral de minutos a horas. A sua conta do Google não é
   > afetada. Rode um job por vez, comece com profundidade 5 e use proxy para rodadas grandes ou
   > repetidas. Raspar o Google Maps vai contra os termos de uso do Google, e telefone e e-mail são dado
   > pessoal (LGPD): aborde um a um, diga de onde veio o contato e não faça disparo em massa.

Se um passo falhar, veja o `SETUP.md` §6 (Solução de problemas).
