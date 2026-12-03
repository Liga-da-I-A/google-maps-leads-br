# AGENTS.md: google-maps-leads-br

Para Codex, Cursor, Copilot, Gemini e outros agentes que leem `AGENTS.md`. Leia o [`CLAUDE.md`](CLAUDE.md)
e siga: as regras, os fatos e os avisos de segurança dele valem para qualquer agente, não só o Claude Code.
Responda em português do Brasil.

- **Instalar ou rodar pela primeira vez:** siga a seção "Primeira vez neste computador" do `CLAUDE.md`.
- **Pedido de negócios, lugares ou leads:** siga a skill em `.claude/skills/google-maps-scraper/SKILL.md`
  e rode `scripts/scrape.py`. Nunca escreva chamadas de API de memória.
- Os comandos com barra (`/prospectar`, `/scrape`...) são do Claude Code. Em outro agente, leia o arquivo
  do comando em `.claude/commands/` e siga os passos dele.
