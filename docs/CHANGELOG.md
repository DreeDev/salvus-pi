# 📜 Changelog

Todas as mudanças relevantes do **🐾 Salvus P.I — Pets de Produtividade (MVP)** serão documentadas neste arquivo.

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/).

---

## [5.0] - 23/08/2026 — Refatoração MVC, Grupos, Tarefas com Consequência Vital e Modo Teste

Refatoração completa executada em 4 sprints (plano `PLAN_ATUALIZACAO_V5.md`), com regressão verificada por bateria de smoke tests a cada etapa (s2: 21 · s3: 32 · s4: 27 checks OK).

### 🏗️ Arquitetura MVC Modular (regressão zero)
- **`models/` dividido:** `gamification.py` (XP/selos/conquistas/humor/ordenação), `storage_json.py` (persistência), `pet_model.py` (CRUD + XP), `group_model.py` (grupos) e `task_model.py` (tarefas) — `models/pet.py` segue funcionando como shim de compatibilidade.
- **Controllers em blueprints:** `mural_controller.py` (`/` + `/api/version`; nome do blueprint mantido como `"pet"` para preservar os `url_for` existentes), `admin_controller.py`, `api_controller.py` e `common.py` (segredos, guards, headers).
- **Escrita ATÔMICA em JSON:** gravação em `.tmp` + `os.replace` — evita corrupção de dados com requisições simultâneas via túnel.
- **No-cache global** via `@app.after_request` no `create_app()`.

### 🧹 Dashboard de Vanguarda REMOVIDO (decisão do projeto)
- Rotas secretas, template, CSS, launcher desktop (`vanguarda_desktop.py`/`abrir_vanguarda.bat`) e integrações no mural foram excluídos integralmente.
- **Título visual do Vice-Líder mantido/restaurado:** o pet detentor da conquista permanente ID 00 (Pedro) volta a exibir o **escudo 🛡️ no topo do card** e a **aura brilhante em Azul Cobalto pulsante** (`.aura-vanguarda`), espelhando o tratamento da coroa 👑 do Líder Geral — inclusive no **modal de detalhes mobile**. A conquista ID 00 segue fora da lista de medalhas (o escudo já a representa).
- O dashboard de auditoria em si (Salvus Score, notas locais, relatório) permanece removido.

### 📦 JS externo + Template Base
- Todo o JavaScript inline foi extraído para `static/js/mural.js` e `static/js/admin.js` — **zero `<script>` executável nos templates**.
- Novo `templates/base.html` (head/fontes/CSS base compartilhados) com herança Jinja2 nos templates.
- Dados servidor → cliente via blocos `<script type="application/json">` (bootstrap), nunca código inline.

### 👥 Grupos + Drag-and-Drop (Organização do Mural)
- Novo `grupos.json`: grupos com nome, cor de aura (paleta fixa) e líder próprio.
- Board Kanban no painel admin: colunas arrastáveis (**HTML5 drag-and-drop nativo**) com chips por membro, caixa "📦 Sem Grupo" e salvamento AJAX (`POST /api/admin/salvar_mural`) que normaliza as ordens.
- **Coroa 👑 por grupo:** eleger/remover líder do grupo (clique no já coroado remove). O Líder Geral (ID 01) é chip fixo — não é movido nem lidera grupos.
- **Mural agrupado (Gestalt/Semelhança):** blocos por equipe com título na cor da aura, contorno `.aura-grupo` nos cards, 👑 no card do líder e seção "Membros independentes". Sem grupos cadastrados, o mural meritocrático fica idêntico ao anterior.
- **Proteção nova:** endpoints `/api/admin/*` exigem o header `X-Admin-Secret` (mesmo segredo da URL do painel) → `403` sem ele.
- `/api/version` agora cobre `pets.json` + `grupos.json` (+ `tarefas.json`).

### 📋 Tarefas da Equipe com Consequência Vital
- Novo `tarefas.json` (independente dos pets — nenhuma migração necessária). Tarefa = título + destino (**grupo OU membro individual**) + prazo opcional (AAAA-MM-DD) + **estado POR MEMBRO**: `pendente → aguardando → concluida | rejeitada`.
- **Upload vinculado = solicitação do membro:** o modal "Enviar Documento" lista as tarefas em aberto; ao enviar vinculado, o estado vai para **📤 aguardando validação** (entrega guarda `tarefa_id`).
- **Admin valida na seção "📋 Tarefas da Equipe":** ✅ concluir (aprova também a entrega vinculada + bônus de XP ao Líder Geral, mesmo fluxo tradicional), ❌ rejeitar ou ↺ resetar.
- **Regra punitiva:** rejeitar uma tarefa que já estava CONCLUÍDA custa **-1 vida** ao membro + observação automática no histórico.
- **Auto-dissolução:** todos os membros do grupo concluírem → **o grupo é desfeito automaticamente** (membros voltam ao "Sem Grupo") com recado no histórico de cada um.
- Prazo vencido sem concluir = badge vermelha **⚠️ atrasada** (apenas visual, sem punição automática).
- No mural: painel expansível **📋 Tarefas** no rodapé do card (some no mobile ≤480px, onde as tarefas aparecem no modal de detalhes).

### 🧪 Modo de Teste Isolado (dados reais intocados)
- `python app.py --teste` (ou `abrir_modo_teste.bat`): roda na **porta 5001**, **sem túnel ngrok**, usando datasets espelhados (`pets_teste.json`, `grupos_teste.json`, `tarefas_teste.json`) e pasta `uploads_teste/`.
- Na primeira execução cria o membro de teste **"Cobaia 🧪" (ID 99, senha `teste`)** para experimentar todas as mecânicas sem poluir a equipe real.

### 🔄 Migrações aditivas (retrocompatíveis)
- Campos novos por pet: `grupo_id` (null) e `ordem_no_grupo` (999) — aplicados automaticamente na leitura.
- Entregas antigas continuam válidas; `tarefa_id` é opcional e adicionado apenas em uploads vinculados.

### 🎨 Correções de UX (feedback da equipe)
- **Nomes reais em toda a gerência:** painel admin (board Kanban e colunas) e cabeçalho dos grupos no mural exibem o **nome do membro**, não o apelido do pet (o apelido aparece como subtítulo 🐾 nos chips).
- **Salvus Score de volta:** badge ⚡ **no card de cada membro** — `(Nível × 25) + (Vidas × 5) + (Entregas × 4) + (Conquistas × 3)` — e **banner elegante no topo do mural**: "🏆 Parabéns, [nome]! Sua pontuação é [score]". O Líder Geral **não participa** do ranking (sem badge, sem banner).
- **Economia de XP revisada:** aprovar tarefa → **+20 XP ao membro**; tarefa concluída → **+10 XP ao Líder Geral por membro** (corrigido: antes rendia uma única vez por tarefa); cada documento enviado por um membro → **+5 XP ao Líder Geral**; aprovar entrega com prazo vencido → membro perde **-1 vida mesmo assim** e o líder ganha **+4 XP**.
- **Tarefas em tela grande:** clicar em qualquer tarefa (card ou modal mobile) abre um **modal com todos os detalhes** — título completo, destino, prazo, criação e **progresso por membro** — visível para toda a equipe.
- **Registro permanente:** tarefas de grupo guardam snapshot `membros_nomes`; mesmo após a dissolução/exclusão do grupo, o painel continua listando quem participava e o status de cada um.
- **Contraste corrigido** na caixa "Vincular a uma tarefa" do modal de upload.
- **Persistência mais robusta:** escrita atômica com retry — evita falha quando o OneDrive trava `pets.json` durante a sincronização.

---

## [3.12] - 17/08/2026 — Salvus Score com Entregas e Conquistas

### 📊 Salvus Score Atualizado
- Nova fórmula: **`(Nível × 25) + (Vidas × 5) + (Entregas × 4) + (Conquistas × 3)`** — o score agora reflete produtividade real (entregas aprovadas) e marcos de progressão (conquistas desbloqueadas).
- Barra de progresso **normalizada** para o novo teto teórico (**~385 pts**), mantendo as categorias semânticas (Verde > 70 · Amarelo 50–70 · Vermelho < 50).
- **Hint do gráfico** atualizado com a nova fórmula.

### 🛡️ Entregas ocultas do Líder na Vanguarda
- Bloco de **📦 Entregas Realizadas** agora é exibido **apenas para membros** (não para o Líder Geral), evitando "Nenhuma entrega registrada" no dashboard.
- **Contador geral** de entregas no topo da Vanguarda também exclui o Líder.
- **Relatório Tático (PDF)** não inclui seção de entregas para o Líder.

### 📋 Planos Futuros Documentados
- `docs/PLAN_CONQUISTAS_LENDARIAS.md` — Plano de implementação de conquistas lendárias e secretas (sistema detecta + admin aprova).
- `docs/PLAN_DATA_ENTREGA.md` — Plano de implementação de tarefas com prazo (CRUD completo + badge de notificação no mural).

---

## [3.11] - 15/08/2026 — Selos com Progressão de Raridade e Limpeza de Dados

### 🎖️ Progressão visual de patentes (estilo Solo Leveling)
- Novo sistema de 6 níveis de raridade em `static/css/selos.css`, aplicado por classes dinâmicas (**`.patente-selo`** base + **`.patente-1` a `.patente-6`**) no mural, no modal de detalhes e no painel admin.
- Escala, brilho e cores progressivas: **Recruta** (neutro) → **Despertado** (escala leve + brilho branco sutil) → **Caçador Ativo** (azul `#0099ff`) → **Elite da Vanguarda** (neon verde `#00ff80`) → **Monarca de Área** (roxo místico `#aa00ff` + pulsação) → **Sigma SSS** (ouro lendário `#ffd700` + `brightness` + pulsação imponente).
- Animações `@keyframes` leves (**transform/filter** apenas, aceleração por GPU) e `prefers-reduced-motion` respeitado.
- **Círculo claro removido** de trás dos selos (`.selo-medalha` e `.details-medalha` ficaram transparentes) — agora o brilho/corte acompanha o desenho do próprio selo.
- **Fundo claro removido dos PNGs selo1–4** (key de luminância com rampa suave): só o emblema/patente permanece. Os selos **5 e 6 (dourados) foram preservados** — já não tinham fundo branco. Backup dos originais mantido fora da pasta do app.

### 🧹 Limpeza de dados e logs
- **Removido o pet de teste ID 11 (Larissa)** e todo o registro dela do `pets.json` (histórico, entregas, conquistas, XP).
- **Logs de alterações do Líder** (`tipo: "lider"`) removidos das observações do pet 01; a função `_log_acao_do_lider` foi **desativada** (não volta a poluir o histórico do mural).

---

## [3.10] - 15/08/2026 — Conquistas Concedem Bônus de XP

### 🏅 Bônus de XP das conquistas agora é aplicado de verdade
- **Correção:** o campo `bonus_xp` da tabela `CONQUISTAS` era salvo apenas como **metadado/exibição** — a função `grant_achievement` concedia a medalha mas **nunca somava o XP** (regra antiga de "XP só via Alimentação").
- Agora, ao conceder uma conquista no painel admin, o pet recebe **automaticamente o `bonus_xp` dela** (ex.: Farmador de Aura +100 · Cérebro Próprio +50 · Sentinela +30 · Voz Ativa +20), com **nível e selo recalculados** no momento (`_apply_xp`).
- A observação no histórico registra o bônus (**"🏅 Conquista X concedida! +50 XP"**) e o toast do admin confirma o valor ganho.
- Conquistas com `bonus_xp: 0` (ex.: Vice-Líder, Arquiteto Original) seguem apenas como reconhecimento, sem XP.
- A conquista **Gênese** (primeira entrega do sistema) também passa a conceder **+100 XP** automaticamente ao autor.

---

## [3.9] - 15/08/2026 — Humor Vivo por Hora e Correção do Relatório em PDF

### 😊 Humor dos pets agora é "vivo" (muda por hora)
- O humor/status do pet deixou de ser um emoji **fixo por pet** e passa a **variar ao longo do dia** (por hora), dando a impressão de pet de verdade.
- Regras: `vidas == 0` → 💀 (fixo); **Líder Geral (ID 01)** → 😎 (fixo, não muda); demais pets → emoji derivado de `(id × 2654435761 + hora_atual) % 12` — **estável dentro da mesma hora** para não "piscar" no polling de 1,5 s do mural.
- Fórmula replicada em `models/pet.py`, `templates/index.html` e `templates/vanguarda.html` (mesma semente de hora no servidor e no cliente, sem divergências).

### 👑 Líder Geral pode renomear o próprio pet
- O botão **✏️** (alterar nome/apelido do pet) agora aparece também no card do pet do Líder no mural.
- A rota `POST /api/pet_nome/<id>` deixou de bloquear o perfil do Líder (ID 01): ele define o apelido do **próprio pet** validando com a senha dele, assim como os demais donos.
- O campo "Mudar Apelido" **não foi adicionado ao painel admin** — o líder não altera apelidos dos outros membros.

### 📄 Relatório Tático: PDF em branco corrigido
- **Bugfix:** o Relatório Tático gerava um **PDF vazio/branco** porque o `html2canvas` não renderiza elementos com `position: fixed`/`absolute` deslocados para fora da tela (`left: -9999px`).
- O relatório agora vive em **fluxo normal** (escondido via `height`/`visibility`) e recebe a classe **`.capturing`** apenas durante a geração — fica visível por instantes para a captura e volta a se esconder logo em seguida.
- Ajustes em `static/css/vanguarda.css` e `templates/vanguarda.html` (função `baixarRelatorio`), mantendo o salvamento via diálogo nativo (pywebview) e via Blob no navegador.

---

## [3.8] - 15/08/2026 — Downsizing: Remoção da Fome e Simplificação do Salvus Score

### 🍽️ Remoção da Lógica de Fome
- **Backend:** removida a verificação de **48 horas** baseada em `data_ultimo_xp` (função `check_hunger` e constante `FOME_LIMITE_HORAS` excluídas do `models/pet.py`).
- O campo **`fome_status`** deixou de ser escrito e agora é **removido automaticamente** de qualquer `pets.json` na próxima leitura (migração `_migrate` passa a tratá-lo como campo legado). O arquivo atual já foi higienizado.
- `_apply_xp` não grava mais `fome_status` nem força a troca do emoji para 🤤 ao alimentar.
- **Carinho:** a animação (pulo + balão + coração) **nunca mais é bloqueada** — removida a checagem de `.hungry` no mural.

### 🎯 Recalibração do Salvus Score (Rota /vanguarda)
- Nova fórmula de rendimento: **`(Nível × 25) + (Vidas × 5)`** (sem redutores por inatividade/fome).
- Removidas as referências visuais de fome no painel do Pedro: badge "🤤 Fome/Saciado", tooltip do gráfico e hint do Chart.js.
- Barra de progresso **normalizada** para o novo teto teórico (**275 pts** = nível 10 + 5 vidas), mantendo as categorias semânticas (Verde > 70 · Amarelo 50–70 · Vermelho < 50).

### 🧹 Limpeza de UI (IHC)
- Emoji **🤤 removido** de todas as condições automáticas de renderização (mural, admin e vanguarda), junto com as classes CSS órfãs (`.hungry`, `.fome-shake`, `.badge-fome`, `.vg-meta-fome`).
- **Relatório Tático (.txt):** removido o campo de **status de alimentação** (Comida/Fome) — o documento agora é conciso e focado em entregas reais.
- Descrição da conquista **Sentinela** atualizada (não referencia mais a mecânica de fome).

---

## [3.7] - 15/08/2026 — Imutabilidade do Pet Morto (Renomeação Bloqueada)

### 🔒 Pet morto não pode ser renomeado
- **Backend:** a rota `POST /api/pet_nome/<id>` agora **rejeita a renomeação de pets com `0 vidas`** (resposta `400` — *"Pet morto não pode ser renomeado"*) antes de qualquer escrita no `pets.json`.
- **Frontend:** os botões **"✏️ Alterar nome do pet"** / **"✨ Dar um nome ao pet"** ficam **desabilitados** (`disabled`) quando `vidas == 0`, tanto no card do mural quanto no modal de detalhes (mobile).
- Com isso, quando o pet morre, **todas as interações do dono ficam desativadas** — alimentar, carinho, status e nome — com a **única exceção do Envio de Documento** (📁), que continua permitido para garantir a entrega de tarefas mesmo com o pet morto.

---

## [3.6] - 15/08/2026 — Motor de Notas Avançado, Score Semântico e Imutabilidade do Vice-Líder

### 🧠 Motor de Notas (LocalStorage Avançado)
- Cada membro agora guarda um **array de notas** na chave `vanguard_notes_<pet_id>`: `[{ id, date, text }, ...]` (JSON), com **migração automática** do formato antigo (string única `vanguarda_note_`/`vanguarda_nota_`) — nenhuma nota se perde.
- **Botão "➕ Adicionar Registro"** persistente (Azul Cobalto sólido): ao clicar, o texto é salvo com data/hora e o `<textarea>` é **limpo** para o próximo registro.
- **Lista estilizada de registros** abaixo de cada membro, com contador; cada item exibe data/hora e um botão **"🗑️ Remover" individual** que exclui **apenas aquela nota** após `window.confirm`.
- Badge **"📝 Nota Salva"** ao lado do nome quando houver ao menos um registro salvo.
- **Mobile:** a lista de registros fica **recolhida** ("🗒️ Registros (N)") e abre via clique; no desktop fica sempre visível. O gráfico de equipe é ocultado em telas pequenas (detalhe secundário).

### 🎨 Salvus Score Visual (IHC/Gestalt)
- Cores semânticas de **alto contraste**: **Verde `#2ecc71`** (> 70 · Operacional), **Amarelo `#f1c40f`** (50–70 · Alerta), **Vermelho `#e74c3c`** (< 50 · Crítico).
- **Barra de progresso espessa (16px)** com **glow colorido** (`box-shadow` da cor da categoria) e **rótulo de status** textual ao lado do score (🟢 Operacional / 🟡 Alerta / 🔴 Crítico), aplicado também ao número e ao gráfico de barras.
- **Proximidade (Gestalt):** XP/Vidas/Comida/Fome agora ficam **agrupados em um bloco visual** com a barra de Salvus Score (`.vg-score-block`).

### 🔒 Imutabilidade do Vice-Líder (ID 00)
- O perfil do Pedro (conquista ID 00, fornecido pelo servidor via `vice_ids`) fica **bloqueado**: `<textarea>` desabilitado, sem botão de adicionar e **sem botões Remover** nos registros.
- **Log de Ações:** ao adicionar um registro em qualquer membro, uma nota **não-editável** é gravada automaticamente no perfil do Pedro: **"Registro de auditoria realizado no membro X"** (com data/hora).
- Destaque visual do perfil imutável (borda/aura amarela, selo "🛡️ Imutável · Log de Auditoria" e aviso no card).

### 📄 Relatório Tático
- Cada parecer salvo é incluído no `.txt` como **`PARECER DO VICE-LÍDER: [texto] (📅 data)`**; o score ganha o rótulo de status semântico.

---

## [3.5] - 15/08/2026 — Controles de Auditoria Local e Acesso Desktop da Vanguarda

### 📝 Interface de Gestão de Notas (Persistência explícita)
- **Botões "💾 Salvar Nota"** (sólido Azul Cobalto) e **"🗑️ Limpar"** (outline Vermelho) colados ao `<textarea>` de cada membro (**Princípio da Proximidade/Gestalt** — a função fica óbvia junto ao campo).
- **Badge "📝 Nota Salva"** ao lado do nome do integrante: exibido quando existe conteúdo no `localStorage` para aquele ID (desaparece ao limpar).
- **Salvar:** persiste o texto na chave `vanguarda_note_<pet_id>` e dispara o toast **"💾 Registro tático salvo no PC"**.
- **Limpar:** `window.confirm` antes de apagar (evita perda de dados) + toast de confirmação.
- **Migração automática:** notas salvas com a chave antiga `vanguarda_nota_<id>` são convertidas para a nova chave na primeira carga (nenhuma nota se perde).
- **Sync:** ao abrir a página o texto salvo é restaurado automaticamente; o **reload do polling (3 s) é bloqueado enquanto houver texto não salvo** nos campos (proteção contra perda de digitação).
- **Relatório Tático:** a nota salva é incluída no `.txt` formatada como **`PARECER DO VICE-LÍDER: [Texto Salvo]`**.

### 🔐 Acesso exclusivo via Desktop (janela nativa + senha)
- Botão **"🛡️ Vanguarda" removido do Mural** — a rota deixou de ser acessível pela tela principal.
- Novo **`abrir_vanguarda.bat`** + **`vanguarda_desktop.py`** (espelho do `abrir_admin.bat`): abre o Dashboard de Vanguarda em **janela nativa `pywebview`** (sem barra de endereços/histórico), **solicitando a senha do Vice-Líder antes de carregar** — validação **no servidor** (`POST /api/vanguarda/check`, máx. 3 tentativas) e aviso claro se o servidor não estiver rodando.

---

## [3.4] - 15/08/2026 — Dashboard de Vanguarda (Auditoria do Vice-Líder)

### 🛡️ Identidade do Vice-Líder
- Conquista permanente **ID 00 "Vice-Líder"** atribuída ao pet do Pedro no `pets.json`: *"Detentor da autoridade delegada para auditoria técnica."* (campo `bonus_xp: 0`, sem XP). **Não** está no dropdown de concessão do admin, portanto não pode ser concedida a outros membros.
- **Mural com renderização condicional:** o pet que possui a conquista ID 00 exibe o ícone **🛡️ no topo do card** (canto superior esquerdo, com `drop-shadow` azul e animação) e recebe a classe **`.aura-vanguarda`** — borda e `box-shadow` em **Azul Cobalto** (mantidos no hover).
- A conquista ID 00 é **excluída da lista de medalhas** do card (o escudo já a representa) e preservada pela migração (`_migrate`) em qualquer leitura.

### 🔐 Rota Secreta de Vanguarda
- Nova constante **`VANGUARD_SECRET`** em `controllers/pet_controller.py` (independente do `ADMIN_SECRET`).
- Nova rota **`/<VANGUARD_SECRET>/vanguarda`** que renderiza o dashboard de auditoria.
- **Acesso via Mural:** botão **🛡️ Vanguarda** no header → `prompt()` solicita a **senha do Vice-Líder** → validação **no servidor** (`POST /api/vanguarda/check`, `403` em senha incorreta) → redirecionamento para a rota secreta.
- **Segurança:** as senhas nunca são expostas ao cliente — `PETS_DATA` (mural) e `VANGUARD_DATA` (vanguarda) não incluem o campo `senha`.

### 📊 Dashboard de Vanguarda (frontend)
- **Sincronização em tempo real:** polling de **3 s** via `/api/version` recarrega o painel sozinho, **pausando enquanto o vice-líder digita** (preserva o texto do textarea).
- **Salvus Score** (índice de rendimento individual): `(XP ÷ 10) + (Vidas × 5) − (fome_status ? 20 : 0)`, exibido em **barra de progresso colorida** — **Verde > 70**, **Amarelo 50–70**, **Vermelho < 50**.
- **Resumo da equipe:** nº de membros, média do Salvus Score e melhor score.
- **Gráfico de barras** com **Chart.js via CDN** (`cdn.jsdelivr.net/npm/chart.js`) comparando o rendimento da equipe (barras coloridas por categoria).

### 📝 Ferramenta de Auditoria Privada
- **`<textarea>` "Notas do Vice-Líder"** abaixo de cada membro.
- Persistência automática no **localStorage** do navegador (chave `vanguarda_nota_<id>`) conforme o usuário digita — **nunca enviada ao servidor** (indicador "Salvo ✓").
- Botão **"Baixar Relatório Tático"** gera um **.txt via Blob API** unindo os **dados oficiais do sistema** (nível, XP, vidas, selo, status, comida, conquistas, Salvus Score) com as **notas locais** do vice-líder.

### 🎨 IHC e Design
- Paleta **Dark Mode `#1e1e1e`** com acentos em **Azul Cobalto `#3b82f6`**, diferenciando visualmente este painel do Admin Geral (Azul Salvus `#3498db`).

---

## [3.2] - 15/08/2026 — Refatoração Responsiva Mobile-first e Status pelo Dono

### 📱 Mural Responsivo (mobile-only)
- **Card resumido no mobile (≤480px):** exibe apenas selo de patente, avatar + balão de status, nome (linha única com reticências) e barra de XP. Conteúdo extra (corações, label, observação, ações e medalhas) é **escondido por CSS** (`.card-extras { display: none }`), mas **mantido intacto no desktop**.
- **Modal de detalhes em tela cheia (mobile):** clicar no card abre `#modal-detalhes` com patente em destaque acima do badge, mascote ampliado, status, vidas, XP, **conquistas com nome + descrição completas** e as ações (Alimentar, Nome, Enviar). Fechamento por botão **X**, tecla **Escape** ou clique no backdrop. No desktop o clique no card não abre o modal (guard `matchMedia`).
- **Desktop preservado (≥481px):** card completo original com medalhas de conquista e tooltip (nome + descrição) — mudanças foram aplicadas **somente no mobile**.
- **Grid 1 coluna** e modal fullscreen em telas ≤480px; nome do pet com `text-overflow: ellipsis` apenas no mobile.
- **Selo de patente centralizado:** `display: flex; flex-direction: column` com `position: absolute` (card e modal), sem empurrar o nome do pet.
- **Correção de balão de saudação:** o balão **"Olá, [nome]! ❤️"** (carinho) não é mais cortado no topo do card no mobile — `padding-top` do card ajustado (mín. 41px) para o balão ficar totalmente visível.

### 🎮 Status/humor pelo próprio dono (Mural)
- **Troca de status migrada do admin para o mural:** clicar no **balão de status** do pet abre modal com grade de emojis + campo de senha; a senha é **validada no servidor antes de qualquer escrita** (`POST /api/pet/status/<pet_id>`), com retorno `403` em caso de senha errada.
- Pet morto (`0 vidas`) **não pode** alterar status (`400`); emoji vazio bloqueado.
- Balão e `PETS_DATA` atualizados na hora, sem recarregar a página (com sincronização de `lastVersion` via `/api/version`).
- **UI de emoji removida do painel admin** (o botão "Mudar Emoji", o modal emoji-picker e as funções JS foram retirados); a rota antiga `/status/<id>` virou **stub deprecated** que apenas redireciona.

### ⚙️ Concessão de conquista no admin (dropdown)
- "Conceder Conquista" virou um **dropdown fechado** (`<select>`): as opções **já concedidas** ficam **desabilitadas e cinza (✅ Concedida)**; concessão via AJAX com feedback imediato.

### 🔄 Sincronização automática do admin
- Polling `checkDataChanges` a cada **3 s**: o painel admin **recarrega sozinho** quando o `pets.json` muda, **pausando enquanto o admin digita** em inputs/selects/textareas (evita recarga atrapalhando o preenchimento).

---

## [3.1] - 15/08/2026 — Ajuste Final de IHC no Mural

### 🗑️ Limpeza de dados
- **Removido o pet de teste** (`id: 11`, "Luís/Apollo") do `pets.json` — criação de teste do autor. Total atual: **9 pets** (ids 1, 2, 3, 5, 6, 7, 8, 9, 10).

### 💬 Descrições das conquistas acessíveis (Tooltip IHC)
- As medalhas de conquista agora são **renderizadas via JavaScript**: o mural expõe `conquistas_unicas` de cada pet (campos `nome` e `descricao`) e o JS monta os badges no card.
- **Sistema de Tooltip profissional** (CSS + JS, leve e sem bibliotecas):
  - **Desktop:** passar o mouse sobre a medalha exibe o balão estilizado com **nome + descrição** (ex.: *"🏅 Gênese — Primeiro a subir um documento no sistema."*).
  - **Mobile/toque:** tocar na medalha **alterna** o balão flutuante perto dela; tocar fora fecha.
  - Foco via teclado também dispara o tooltip (acessibilidade, `aria-label` + `role="tooltip"`).
- **Contraste alto:** nome em dourado `#fbbf24` e descrição em `#f1f1f6` sobre fundo escuro, atendendo usabilidade.
- **Gestalt:** conquistas continuam **agrupadas na base do card** (Princípio da Unificação), porém com **espaçamento entre elas** (`gap: 8px`) para clique/toque individual.
- **Muitas conquistas:** a linha usa `flex-wrap`, quebrando para novas linhas sem estourar o card.

---

## [3.0] - 15/08/2026 — Implementação Mestre (Versão Final)

### 🗄️ Nova Estrutura de Dados (pets.json)

- **Schema canônico do pet** refatorado: `nome_integrante`, `pet_nome` (nome/apelido do pet), `selo_patente_nome`, `selo_patente_img`, `conquistas_unicas` agora são **lista de dicts** `{id, nome, descricao, bonus_xp}` e `data_ultimo_xp` (ISO timestamp).
- **Migração automática** (`_migrate`): renomeia campos legados (`nome→nome_integrante`, `apelido→pet_nome`, `selo_patente→selo_patente_nome`, `selo_imagem→selo_patente_img`), converte conquistas (strings→dicts) e entregas (strings→dicts), **recalcula o selo para manter consistência com o nível** e remove os campos legados do arquivo.

### 🎖️ Patentes e Progressão

- **Patente sempre consistente com o nível:** `selo_patente_nome`/`selo_patente_img` são recalculados automaticamente a cada mudança de nível (Recruta → Estagiário → Assistente → Desenvolvedor → Engenheiro → Arquiteto Sênior). Dados antigos inconsistentes (ex.: nível 10 com selo "Recruta") foram corrigidos na migração.
- **Carinho (microinteração):** ao clicar no pet, ele **pula** (CSS animation), exibe o balão **"Olá, [nome_integrante]! ❤️"** e dispara um **coração flutuante que some em 2s**. Sem registro de XP ou data (nenhuma escrita no JSON).

### 🔒 Painel Administrativo (Controle do Líder)

- **Novo botão "🍗 Dar Comida (+1 ração)"** por usuário — rota `/<SECRET>/comida/<id>` — para uso após validar a qualidade de uma entrega (Docx/MD).
- **Concessão de Conquista redesenhada:** lista de conquistas com **Nome e Descrição**; o botão "Conceder" de cada item fica **desabilitado e cinza (✅ Concedida)** quando o pet já possui a conquista no JSON (feedback de status), com concessão via AJAX.
- **Paleta Dark Mode Profissional:** fundo `#1e1e1e` com detalhes em **Azul Salvus `#3498db`** em todo o painel.

### 🍗 Alimentação e Fome

- `/api/pet/alimentar` mantém a regra: só funciona com `comida_disponivel > 0`, soma **+20 XP** e subtrai 1 ração.
- Pet sem XP há mais de **48h** fica 🤤 (fome) e **bloqueia a animação de carinho** no mural — o clique mostra o balão "🤤 Com fome!" até receber comida (tarefa aprovada).

### 🖥️ Mural de Gestalt e UI

- **Ordenação prioritária:** nível ↓ → XP ↓ → nº de conquistas ↓ → ordem alfabética (já consolidada e mantida).
- **Destaque de Patente:** nome da patente em **negrito, destacado e imediatamente acima** do badge (selo) de imagem.
- **Badges como medalhas de honra:** imagens dos selos pequenas (máx. 45px) embutidas no canto do card.
- Cards agora exibem o **nome do pet** como título e o **membro da equipe** como subtítulo.

### 🔄 Renomeações

- Rota `/api/apelido/<id>` → `/api/pet_nome/<id>` (campo `pet_nome`).

---

## [2.2] - 15/08/2026

### 🎨 Refatoração Senior de UI/UX e Balanceamento de Progressão

- **Selos de patente redesenhados:** medalha discreta de **44px** posicionada de forma absoluta no canto superior direito do card (sombras metálicas e borda circular). O nome da patente agora aparece apenas como tooltip (removido o texto fixo do card).
- **Carinho virou microinteração (sem XP):**
  - Clicar na **imagem do pet** agora dá carinho com animação de **pulo** do pet e **coração flutuante ❤️**.
  - Botão "💗 Carinho (+2 XP)" e seu modal foram **removidos**.
  - Rota `/api/pet/carinho/<id>` simplificada: **sem senha, sem XP e sem gravar no JSON** (evita recargas desnecessárias do mural).
- **Balanceamento de XP:** agora o XP só é incrementado via **Alimentação** (tarefa aprovada → +1 ração → +20 XP). Conquistas e carinho **não concedem mais XP** (`grant_achievement` e `carinho` sem `_apply_xp`; constantes `CARINHO_XP`/`CARINHO_LIMITE_DIARIO` removidas).
- **Barra de progresso redesenhada:** barra fina (6px) na **base do card** (largura total), com **gradiente azul → verde** que evolui a cada nível (matiz calculado inline via `hsl`), mantendo o texto compacto "Nível X · Y/100 · 🍗 Z".
- **Painel admin:** concessão de conquista agora é **AJAX** — a opção já concedida é **desabilitada imediatamente** no select, a medalha aparece na hora na coluna Progresso e um toast confirma (sem duplicidade no JSON). Select sem o sufixo "+XP".

---

## [2.1] - 15/08/2026

### 🎖️ Selos de Patente em imagem (PNG)

- Selos agora são **imagens PNG** (`assets/imagens/selos/`), servidas pela pasta `static/imagens/selos/` e exibidas no mural e no painel admin.
- Mapa dos selos por nível: **selo1** Nível 1 (Recruta) · **selo2** Nível 2 (Estagiário) · **selo3** Níveis 3-4 (Assistente) · **selo4** Níveis 5-6 (Desenvolvedor) · **selo5** Níveis 7-9 (Engenheiro) · **selo6** Nível 10 (Arquiteto Sênior).
- Nomes intermediários de patente adicionados para os níveis 3, 4, 6, 8 e 9 (⚙️ Assistente, 🔧 Assistente Pleno, 🚀 Desenvolvedor Pleno, 🏗️ Engenheiro Pleno, 🏆 Engenheiro Sênior).
- Novo campo `selo_imagem` persistido no `pets.json` (atualizado junto com `selo_patente` em toda mudança de nível).

### 🔄 Dados atualizados

- `pets.json` substituído pelos dados do **`pets atualizado.json`** (fonte mais recente), mantendo os novos campos de gamificação.
- Atualizações refletidas: Emilli (apelido "Pitoco", status 💤) e Luís Carlos (apelido "Apollo", status 💤), incluindo as novas observações de 14/08.
- `pets atualizado.json` sincronizado com a nova estrutura para manter os dois arquivos consistentes.

---

## [2.0] - 15/08/2026

### 🚀 Motor de Gamificação (meritocracia)

- **Sistema de XP e Níveis:** cada nível exige **100 XP** e o limite máximo é o **Nível 10** (`compute_level`).
- **Selos de Patente fixos por nível:** Nível 2 🌱 Estagiário · Nível 5 💻 Desenvolvedor · Nível 7 🛡️ Engenheiro · Nível 10 👑 Arquiteto Sênior (base: Recruta).
- **Rota `POST /api/pet/carinho/<id>`:** +2 XP por carinho, com **limite de 5 por dia** (contador resetado via `ultima_data_carinho`).
- **Rota `POST /api/pet/alimentar/<id>`:** +20 XP por ração consumida; só funciona com `comida_disponivel > 0` (subtrai 1 ração por uso).
- **Lógica de Fome resiliente ao ngrok:** se `data_ultimo_xp` for mais antiga que **48 horas**, o pet entra em `fome_status = true`, muda o emoji para 🤤 e **bloqueia o carinho** até ser alimentado. Recalculada a cada leitura dos dados (não depende de agendador).
- **Ordenação de Gestalt do Mural:** Nível ↓ → XP ↓ → nº de conquistas ↓ → ordem alfabética.

### 🍗 Ciclo de Tarefas (aprovação do líder)

- Upload de documento agora cria uma **entrega pendente** (estrutura com `arquivo`, `data` e `aprovado`).
- **Rota `POST /<SECRET>/aprovar/<id>`:** o admin aprova a entrega → o pet ganha **+1 ração** (única forma de ganhar XP de 20 pontos).
- **Conquista Gênese (+100 XP)** concedida automaticamente ao autor da **primeira entrega** de todo o sistema.

### 🏅 Conquistas Únicas

- **Rota `POST /<SECRET>/conquista/<id>`:** o admin concede conquistas da tabela (Gênese +100, Cérebro Próprio +50, Sentinela +30, Voz Ativa +20).
- **Regra de unicidade:** o sistema impede conceder a mesma conquista duas vezes ao mesmo pet (backend e select desabilitado no painel).
- Conquistas exibidas como medalhas na base dos cards do mural.

### 📊 Interface

- **Mural:** selo de patente no topo do card, barra de progresso de XP, nível, XP atual, badge de comida (🍗), estado de fome (animação de tremer) e medalhas de conquistas.
- **Novos botões no mural:** "💗 Carinho (+2 XP)" e "🍗 Alimentar (+20 XP)", protegidos por senha do dono e desabilitados quando bloqueados.
- **Painel admin:** nova coluna **Progresso** (selo, nível, XP, barra, comida, conquistas), **aprovação de tarefas** com botão "+1 ração" e **concessão de conquistas** via dropdown.

### 🐛 Correções

- **`UPLOAD_FOLDER` não configurado via `create_app()`:** o upload de documentos falhava com `KeyError` em qualquer execução fora do bloco `__main__` — configurado agora dentro de `create_app()`.

### 🔄 Migração de dados

- `_migrate()` adiciona automaticamente todos os novos campos de gamificação (`nome_integrante`, `pet_nome`, `xp`, `nivel`, `comida_disponivel`, `data_ultimo_xp`, `contagem_carinho`, `ultima_data_carinho`, `selo_patente`, `conquistas_unicas`, `fome_status`) e converte entregas antigas (strings) para a nova estrutura (dicts) sem perda de dados.

---

## [1.1] - 12/08/2026

### 🚀 Novas funcionalidades

- **Apelido do pet:** cada dono pode dar um apelido ao seu pet pelo mural, protegido por senha individual (`/api/apelido/<id>`).
- **Upload de documentos:** membros enviam entregas em `.md` e `.docx` pela própria interface, com validação de senha e extensão permitida (`/api/upload/<id>`).
- **Notificação visual (toast):** feedback de sucesso/erro em todas as ações do mural.
- **Monitoramento inteligente do mural:** o dashboard consulta `/api/version` a cada 1,5 s e recarrega a tela **somente quando** há alteração no `pets.json` (feita pelo admin), eliminando refresh manual e F5.
- **Painel admin em janela desktop nativa** (`admin_desktop.py` + `abrir_admin.bat`): abre a rota secreta via `pywebview`, escondendo barra de endereços e histórico do navegador.

### 🔒 Melhorias de segurança

- Cabeçalhos anti-cache (`Cache-Control: no-cache`, `Pragma`, `Expires`) aplicados em **todas** as respostas via `after_request`, evitando que dados sensíveis fiquem em cache.
- Endpoints públicos de apelido/upload passaram a **validar a senha do dono** antes de executar (retorno `403` em caso de erro).
- Restrição de tipos de arquivo no upload apenas para `.docx` e `.md`.
- Uso de `secure_filename` do Werkzeug no nome dos arquivos enviados.

### 🧠 Melhorias de robustez (ngrok)

- `setup_ngrok()` agora **detecta e reutiliza túnel já ativo** vinculado ao projeto, evitando reconexões desnecessárias.
- Fallback automático para túnel padrão quando o domínio estático reservado não pode ser usado (ex.: outra conta ngrok).
- Tenta **resetar instâncias presas** (`ngrok.kill()`) e reconectar antes de desistir do túnel externo.
- Se o túnel falhar, a aplicação continua rodando localmente em `http://127.0.0.1:5000` com aviso claro no terminal.
- Resolução automática do AuthToken: variável de ambiente `NGROK_AUTHTOKEN` → config global do sistema (`ngrok.yml`) → digitação manual no terminal.

### ✨ Experiência do admin

- Campo de **justificativa** em ações de vidas (+1/-1) e mudança de emoji — todo log fica registrado no histórico.
- Botão **Chocar Pet** com confirmação visual de estado (ovo/ativo/morto).
- Bloqueio lógico: pet morto (`0 vidas`) só pode receber vida (ressurreição); ações de status/chocar ficam desabilitadas.
- Emoji picker com 24 opções de humor.

### 🐛 Correções

- Bug em que pet com `0 vidas` podia ter status alterado — agora bloqueado na rota e na interface.
- Atribuição forçada de `status_emoji = 💀` quando o pet atinge 0 vidas.

### 🔄 Migração de dados

- `_migrate()` adiciona automaticamente campos novos (`observacoes`, `apelido`, `senha`, `entregas`) em pets antigos sem quebra da aplicação.

---

## [1.0] - 12/08/2026

### 🚀 Funcionalidades iniciais

- **Mural público** (`/`): cards com avatar, nome, status/humor, vidas e última observação de cada pet.
- **Sistema de vidas:** cada membro começa com 4 vidas (máx. 5 corações ❤️), controlado pelo admin.
- **Ovo → Chocar:** pet nasce de um ovo 🥚 quando chocado pelo admin (`/chocar/<id>`).
- **Status por emoji:** painel admin permite trocar o humor do pet (😊, 💤, 🔥, 💀, etc.).
- **Observações/recados:** histórico por pet com data, tipo e texto (`chocar`, `vidas`, `status`, `nota`).
- **Painel Secreto de Administração** (`/<ADMIN_SECRET>`): tabela com ações + motivos e última observação de cada membro.
- **Persistência em JSON** (`pets.json`) com dados mock iniciais e CRUD no modelo (`models/pet.py`).
- **Túnel ngrok** via `pyngrok` com domínio estático reservado e uso do executável `ngrok.exe` local.
- **Scripts de inicialização** (`iniciar.bat`): criação automática do `venv`, instalação de dependências e subida do servidor Flask.
- **Interface mobile-first** com tema dark, gradientes animados e animações nos cards (CSS puro).

### 📦 Arquitetura

- Reorganização em **MVC**: `models/` (persistência) e `controllers/` (rotas via Blueprint Flask).
- Criação automática da pasta `uploads/` na inicialização.
