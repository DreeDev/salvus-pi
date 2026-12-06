# 📜 Changelog

Resumo das versões do **Salvus P.I — Pets de Produtividade (MVP)**.
Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/). Para o histórico detalhado completo, consulte [docs/CHANGELOG.md](docs/CHANGELOG.md).

## [5.1] - 2026-08
### Adicionado / Melhorado
- Edição inline de nome e cor de aura dos grupos no painel administrativo.
- Exibição do badge **Salvus Score** no mural para membros (excluindo o Líder Geral).

## [5.0] - 2026-08-23
### Adicionado / Alterado
- Refatoração completa para arquitetura **MVC modular** (`controllers/` com blueprints e `models/` separados) e escrita atômica em JSON.
- Grupos de trabalho com Kanban drag-and-drop, coroa de líder e mural agrupado.
- Sistema de tarefas da equipe com prazo, vínculo com uploads, consequência vital e auto-dissolução de grupo ao concluir.
- Modo de teste isolado (`--teste` / `abrir_modo_teste.bat`) na porta `5001` sem ngrok.
- JS extraído para `static/js/` e template base compartilhado (`templates/base.html`).
- Proteção das rotas `/api/admin/*` via header `X-Admin-Secret`.
- Remoção do antigo dashboard de Vanguarda, mantendo o escudo de Vice-Líder.

## [3.0 - 3.12] - 2026-08-15 a 2026-08-17
- Implementação do Salvus Score, progressão visual dos selos em PNG (`selo1` a `selo6`), bônus de XP em conquistas, humor vivo por hora, layout responsivo mobile-first e remoção da mecânica de fome.

## [1.0 - 2.2] - 2026-08-12 a 2026-08-15
- Base inicial em Flask + JSON, integração com ngrok e pywebview, sistema de ovos/vidas/XP, upload de documentos e painel administrativo secreto.
