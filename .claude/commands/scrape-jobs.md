---
description: Lista ou apaga jobs de busca do Google Maps no motor local.
argument-hint: "[listar | apagar <id-do-job>]"
---
Gerencie os jobs do motor com o script do próprio kit. Pedido: **$ARGUMENTS** (se vazio, "listar").
Fale em português do Brasil.

- **listar** (ou `list`): rode `py scripts/engine.py jobs` (Mac e Linux: `python3`). Ele imprime o id, o
  status, a hora de criação e o nome de cada job, do mais novo para o mais antigo. Mostre numa tabela
  arrumada. O nome do job é a palavra-chave que ele rodou.
- **apagar <id-do-job>** (ou `delete`): rode `py scripts/engine.py delete <id-do-job>` para apagar o job e
  os resultados dele e liberar disco, e informe a linha `✓ Deleted`.
- As linhas de um job: o painel no endereço do motor (`py scripts/engine.py status` mostra) tem, em cada
  job, os botões **Ver leads**, **CSV de leads**, **CSV completo** e **JSON**; o `scripts/scrape.py`
  também grava o próprio arquivo a cada busca.

Se o script disser que o motor não responde, inicie como no `/scrape-setup`. Kit sem `scripts/` (só a
skill instalada): peça para instalar o kit.
