# 🐾 Salvus P.I — Pets de Produtividade (MVP)

Sistema de gestão minimalista do Projeto Integrador: cada membro da equipe tem um **pet virtual** que ganha, perde vidas e registra a produtividade da turma de forma divertida.

Feito para rodar **localmente** com túnel externo via **ngrok**, permitindo que toda a equipe acesse o mural pelo celular/PC sem hospedar em servidor pago.

---

## ✨ Funcionalidades

### 🎮 Motor de Gamificação (meritocracia)
- **XP e Níveis:** cada nível exige 100 XP, com limite no **Nível 10**.
- **Selos de Patente em imagem (PNG):** selo1 Recruta (N1) · selo2 Estagiário (N2) · selo3 Assistente (N3-4) · selo4 Desenvolvedor (N5-6) · selo5 Engenheiro (N7-9) · selo6 Arquiteto Sênior (N10). Exibidos como **medalha de honra** no canto do card, com **progressão visual de raridade** (`.patente-selo` + `.patente-1..6`): o selo cresce e ganha brilho conforme sobe de patente — do **neutro** (Recruta) ao **ouro radiante com pulsação** (Arquiteto Sênior / Sigma SSS).
- **Alimentar:** consome 1 ração 🍗 e soma **+20 XP** (ração vem de tarefa aprovada). **Conquistas também concedem XP** (bônus próprio de cada uma).
- **Carinho:** microinteração visual de afeto ao clicar no pet — **pulo** + balão **"Olá, [nome_integrante]! ❤️"** + **coração flutuante** (some em 2s) — **não concede XP** e **nunca é bloqueado** (sem mecânica de fome).
- **Conquistas únicas** (🏅) com **Nome e Descrição**, concedidas pelo admin (sistema impede repetição) — **concedem o `bonus_xp` automático da conquista** (ex.: Farmador de Aura +100 XP) e recalculam nível/selo na hora. No desktop, as medalhas do card exibem um **tooltip com nome + descrição** (hover); no mobile, as conquistas completas aparecem no **modal de detalhes** do pet.
- **Vice-Líder (conquista ID 00):** atribuída permanentemente ao pet do Pedro — o card dele exibe o **escudo 🛡️ no topo** (flutuante) e a **aura brilhante em Azul Cobalto pulsante** (`.aura-vanguarda`), espelhando a coroa do Líder Geral; o escudo também aparece no modal de detalhes mobile.
- **Salvus Score:** badge ⚡ no card de cada membro — `(Nível × 25) + (Vidas × 5) + (Entregas × 4) + (Conquistas × 3)` — e banner no topo do mural parabenizando o melhor score ("🏆 Parabéns, [nome]! Sua pontuação é [score]"). O Líder Geral não participa do ranking.
- **Ordenação meritocrática do mural:** nível → XP → nº de conquistas → alfabético.

### 👥 Grupos de Trabalho + Drag-and-Drop (v5)
- O admin organiza a equipe num **board Kanban** ("🗺️ Organização do Mural"): uma coluna por grupo + caixa "📦 Sem Grupo", com chips arrastáveis (**HTML5 drag-and-drop nativo**) para montar equipes e definir a ordem dentro delas.
- Cada grupo tem **nome, cor de aura (paleta fixa) e líder próprio** — coroa 👑 clicável por chip (clique no já coroado remove). O Líder Geral é chip fixo (não é movido nem lidera grupos).
- **Mural agrupado:** blocos por equipe com título na cor da aura, contorno colorido nos cards dos membros, 👑 no card do líder e seção "📦 Membros independentes" para quem não tem grupo. **Sem grupos cadastrados, o mural permanece exatamente como antes** (meritocrático único).

### 📋 Tarefas da Equipe com Consequência Vital (v5)
- Tarefa = título + destino (**grupo OU membro individual**) + prazo opcional + **estado por membro**: `⏳ pendente → 📤 aguardando → ✅ concluída | ❌ rejeitada`.
- **Solicitação pelo membro:** no modal "📁 Enviar Documento" é possível **vincular o upload a uma tarefa em aberto** → estado vai para "aguardando validação".
- **Tela grande para todos:** clicar na tarefa abre um **modal com todos os detalhes e o progresso de cada membro** — qualquer pessoa da equipe pode ver.
- **Admin valida:** concluir, rejeitar ou resetar por membro.
- **Economia:** concluir rende **+20 XP ao membro** e **+10 XP ao Líder Geral por membro concluído**; cada documento enviado rende **+5 XP ao Líder**; aprovar algo com prazo vencido custa **-1 vida ao membro** (mesmo aprovando) com **+4 XP ao Líder**; rejeitar algo já concluído também custa **-1 vida**.
- **Auto-dissolução:** quando todos os membros do grupo concluem a tarefa, **o grupo é desfeito automaticamente** (membros voltam ao "Sem Grupo") — e a tarefa mantém o **registro dos participantes** mesmo depois.
- Prazo vencido sem concluir = badge vermelha **⚠️ atrasada** (visual).
- No mural, cada card tem o painel expansível **📋 Tarefas** (no mobile ≤480px elas aparecem no modal de detalhes).

### Mural (Dashboard público)
- Cards com o pet de cada membro da equipe (patente em destaque, selo-medalha, nível, barra de XP, comida e medalhas).
- **Responsivo mobile-first:** em telas **≤480px** o card mostra apenas o essencial (selo, avatar+status, nome e barra de XP) e o **clique no card abre um modal de detalhes em tela cheia** com patente em destaque, mascote ampliado, vidas, XP, conquistas completas e as ações (Alimentar, Nome, Enviar). No **desktop (≥481px)** o card completo original é preservado.
- Sistema de **ovo → chocar** (o pet nasce de um ovo 🥚).
- **Vidas** (corações ❤️, máximo de 5) que aumentam/diminuem conforme o desempenho.
- **Status/humor vivo por hora:** o emoji do pet (😊😄😴😠...) **muda sozinho ao longo do dia** (por hora), parecendo um pet de verdade — estável dentro da mesma hora para não "piscar" no auto-refresh. Pet morto (`0 vidas`) fica 💀 e o **Líder Geral mantém 😎 (fixo)**.
- **Nome do pet** (título) definido pelo próprio dono — incluindo o **Líder Geral**, que agora também edita o apelido do **próprio pet** pelo ✏️ no mural (validando com a senha dele) — + **membro da equipe** como subtítulo. Pet morto (`0 vidas`) **não pode ser renomeado** (botão desabilitado no mural e bloqueado no servidor).
- **Upload de documentos** (.md / .docx) pelo dono do pet → vira **entrega pendente** de aprovação — **única interação que permanece ativa** quando o pet morre.
- **Alimentar** direto pelo dono (protegido por senha) e **carinho** ao clicar no pet (sem senha, sem XP).
- **Recados/observações** no mural, com histórico por pet.
- Atualização automática do mural quando o admin faz mudanças.

### 🛡️ Painel Secreto de Administração
- Rota secreta (aplicação desktop ou navegador).
- Exibe o **nome real dos membros** (o apelido do pet aparece como subtítulo).
- **+1 / -1 vida** com campo de justificativa (motivo).
- **Chocar pet** (nascimento do pet).
- **Enviar recado direto ao mural**.
- **🗺️ Organização do Mural:** criação/edição/exclusão de grupos, board Kanban com drag-and-drop e coroa 👑 de líder de grupo.
- **📋 Tarefas da Equipe:** criação com destino (grupo/membro) + prazo, validação por membro (concluir/rejeitar/resetar) e exclusão — rejeitar algo concluído tira -1 vida; todos concluírem dissolve o grupo.
- **Aprovar tarefas:** entrega aprovada → pet ganha **+1 ração** (fonte de XP de 20 pontos).
- **🍗 Dar Comida (+1 ração):** botão manual para conceder ração após validar a qualidade da entrega.
- **Conceder conquistas:** lista com **Nome e Descrição** em um **dropdown fechado** (`<select>`); a opção já concedida fica **desabilitada e cinza (✅ Concedida)** — concessão via AJAX.
- **Coluna de Progresso:** selo, nível, XP, comida e conquistas de cada pet.
- **Sincronização automática:** o painel detecta mudanças no `pets.json` (polling a cada 3 s) e recarrega sozinho — sem refresh manual (pausa enquanto o admin digita).
- **Paleta Dark Mode Profissional:** fundo `#1e1e1e` com detalhes em Azul Salvus `#3498db`.
- Regra especial: pet com `0 vidas` fica 💀 morto (só ressurge ganhando vida) e **todas as interações do dono são desativadas** (alimentar, carinho e renomear) — **exceto o Envio de Documento**, que continua permitido.

### Integração ngrok
- Túnel automático para acesso externo.
- Usa **domínio estático reservado** da conta do projeto (evita erro 502 / ERR_NGROK_334).
- Lê o **AuthToken** do ambiente, do arquivo de config global do sistema ou de digitação manual no terminal.
- Fallback automático para túnel padrão caso a conta ngrok seja diferente.

### Segurança básica
- Senha individual por pet (definida no `pets.json`) para ações do dono (alimentar/nome do pet/upload).
- **Senhas nunca são expostas ao cliente:** os dados JS do mural não incluem o campo `senha`.
- **Endpoints administrativos `/api/admin/*` protegidos pelo header `X-Admin-Secret`** (mesmo segredo da URL do painel) — `403` sem ele.
- Cabeçalhos `no-cache` em todas as respostas.
- Painel admin acessível apenas pela URL secreta + janela desktop nativa (sem barra de endereços).
- **Escrita atômica** dos JSONs (`.tmp` + `os.replace`) contra corrupção em requisições simultâneas.

### 🧪 Modo de Teste Isolado
- `abrir_modo_teste.bat` (ou `python app.py --teste`): servidor na **porta 5001, sem ngrok**, usando datasets espelhados (`pets_teste.json`, `grupos_teste.json`, `tarefas_teste.json`) — os dados reais ficam intocados.
- Na primeira execução é criado o membro de teste **"Cobaia 🧪" (senha `teste`)** para experimentar carinho, alimentar, upload, tarefas e grupos livremente.

---

## 🚀 Como rodar

### Pré-requisitos
- **Python 3.10+** instalado no computador que vai hospedar (o que roda o `iniciar.bat`).
- **Conta ngrok** (grátis) com o domínio estático reservado (opcional, só se quiser link fixo).

### Passo a passo

1. **Abra o servidor** — dê dois cliques em `iniciar.bat`

   O script automaticamente:
   - Cria o ambiente virtual `venv` (se não existir);
   - Instala as dependências do `requirements.txt`;
   - Inicia o Flask (porta `5000`);
   - Abre o túnel ngrok e imprime a **URL pública** da equipe.

2. **Autentique o ngrok (primeira vez)**
   - Se não houver token salvo no PC, o terminal pergunta o **AuthToken ngrok**.
   - Cole o token (encontre em [dashboard.ngrok.com](https://dashboard.ngrok.com/get-started/your-authtoken)) e aperte Enter.
   - O token também pode ser salvo como variável de ambiente `NGROK_AUTHTOKEN`.

3. **Compartilhe a URL** — envie a URL pública impressa no terminal para a equipe. Ela pode acessar de qualquer dispositivo.

4. **Acessos locais**
   - Mural: `http://127.0.0.1:5000`
   - Painel admin (desktop nativo): dê dois cliques em `abrir_admin.bat`
   - Painel admin (navegador): abra a rota secreta (veja abaixo)

> 💡 O `ngrok.exe` na raiz do projeto é o executável local usado pelo pyngrok. A versão dentro de `venv\Scripts` também existe e pode ser usada automaticamente.

### Modo de teste (sem poluir os dados reais)

- Dê dois cliques em **`abrir_modo_teste.bat`** (ou rode `venv\Scripts\python.exe app.py --teste`).
- O servidor sobe em `http://127.0.0.1:5001`, **sem túnel ngrok**, e usa datasets espelhados — nada do que você fizer afeta `pets.json` real.
- Membro de teste criado automaticamente: **"Cobaia 🧪"**, senha **`teste`**.

---

## 🔐 Painel Secreto de Administração

A rota secreta está definida como constante `ADMIN_SECRET` em `controllers/common.py`.

Por padrão, o painel fica em:

```
http://127.0.0.1:5000/....
```

> ⚠️ **Importante:** a URL acima é um segredo compartilhado — qualquer pessoa com ela acessa o painel. Se precisar, **troque a string** no código antes de expor o link publicamente.

O `abrir_admin.bat` abre essa mesma URL em uma **janela desktop nativa** (via `pywebview`), que esconde barra de endereços e histórico — ideal para usar no PC que hospeda o sistema.

> Os endpoints administrativos (`/api/admin/*` — salvar mural, grupos, tarefas) também exigem esse segredo via header `X-Admin-Secret`, enviado automaticamente pelo JavaScript do painel.

---

## 🐾 Senhas dos pets

Cada pet tem uma senha (campo `senha` no `pets.json`) usada pelo **dono** para:
- Alterar o apelido do pet;
- Enviar documentos.

O painel admin não precisa de senha (protegido pela URL secreta).

---

## 📁 Estrutura do projeto

```
├── app.py                      # Ponto de entrada (Flask + ngrok + modo --teste)
├── iniciar.bat                 # Inicia servidor + túnel ngrok
├── abrir_admin.bat             # Abre o painel admin em janela desktop
├── abrir_modo_teste.bat        # Servidor de teste isolado (porta 5001)
├── admin_desktop.py            # Painel admin via pywebview (janela nativa)
├── ngrok.exe                   # Executável ngrok local
├── requirements.txt            # flask, pyngrok, pywebview
├── pets.json                   # Dados dos pets (persistência em JSON)
├── grupos.json                 # Grupos de trabalho (criado ao usar a função)
├── tarefas.json                # Tarefas da equipe (criado ao usar a função)
├── uploads/                    # Documentos enviados pela equipe
├── controllers/
│   ├── common.py               # Segredos, guards e headers compartilhados
│   ├── mural_controller.py     # Mural público + /api/version (blueprint "pet")
│   ├── admin_controller.py     # Painel secreto (vidas, chocar, grupos, tarefas...)
│   └── api_controller.py       # API do mural (carinho, upload) + /api/admin/*
├── models/
│   ├── gamification.py         # XP, selos, conquistas, humor, ordenação
│   ├── storage_json.py         # Leitura/escrita ATÔMICA dos JSONs
│   ├── pet_model.py            # CRUD de pets + entregas + conquistas
│   ├── group_model.py          # Grupos de trabalho (v5)
│   ├── task_model.py           # Tarefas com consequência vital (v5)
│   └── pet.py                  # Shim de compatibilidade (→ pet_model)
├── static/
│   ├── css/                    # base.css · index.css · admin.css · selos.css
│   └── js/
│       ├── mural.js            # JS do mural (polling, modais, tarefas)
│       └── admin.js            # JS do admin (DnD, coroa, tarefas)
├── templates/
│   ├── base.html               # Template base (head/fontes/CSS comum)
│   ├── index.html              # Mural público (herda base.html)
│   └── admin.html              # Painel secreto (herda base.html)
└── senhas/                     # Anotações internas da equipe (regras, versão)
```

---

## 🔄 Como o mural se atualiza sozinho

- O modelo grava tudo em `pets.json`.
- A API `/api/version` retorna a data de modificação do arquivo.
- O dashboard faz polling a cada **1,5 s** e **recarrega sozinho** quando detecta mudança feita pelo admin.
- O painel admin faz polling a cada **3 s** e também **recarrega sozinho** quando o `pets.json` muda (pausa enquanto o admin digita em campos/selects para não atrapalhar).

---

## 🛠️ Tecnologias

| Camada  | Tecnologia |
|---------|------------|
| Backend | Python + Flask 3 (arquitetura MVC) |
| Frontend| HTML, CSS, JavaScript puro (mobile-first) |
| Túnel   | pyngrok + ngrok (domínio estático) |
| Dados   | JSON (`pets.json`) |
| Desktop | pywebview (painel admin nativo) |

---

## 🧪 Estado do projeto

**MVP em fase de teste** (versão 3.12 — Salvus Score com Entregas e Conquistas). Veja o histórico completo em [CHANGELOG.md](CHANGELOG.md).

Ideias para próximas versões:
- Banco de dados real (SQLite) no lugar do JSON;
- Autenticação de verdade no painel admin (login/senha);
- Sistema de ranking e placar automático da equipe;
- Notificações push.
