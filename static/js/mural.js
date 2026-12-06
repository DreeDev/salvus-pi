/* ── Mural: carinho, tooltips, polling, modais e detalhes ───────────────── */

const BOOTSTRAP = JSON.parse(document.getElementById("salvus-bootstrap").textContent);
const LIDER_GERAL_ID = BOOTSTRAP.liderPetId;
const LIDER_GERAL_NOME = "Luis Miguel";
const VICE_PET_IDS = Array.isArray(BOOTSTRAP.vicePetIds) ? BOOTSTRAP.vicePetIds : [];

// Tarefas globais (visão pública): modal grande acessível a todos
const TASKS_GLOBAIS = {};
(Array.isArray(BOOTSTRAP.tarefasGlobais) ? BOOTSTRAP.tarefasGlobais : []).forEach((t) => {
  TASKS_GLOBAIS[t.id] = t;
});

// Dados dos pets para o modal de detalhes (visão expandida)
const PETS_DATA = BOOTSTRAP.pets;

// Humor orgânico: visual gerado em tempo real (mesma regra do servidor)
const HUMORES = [
  "😊", "😄", "😴", "😠", "😭", "🥱", "😌", "😎",
  "🤯", "😰", "🥰", "😤", "😏", "😒", "😞", "😔",
  "😟", "😕", "🙁", "😫", "😩", "🥺", "😣", "😖",
];

function definirHumorOrganico(pet) {
  if ((pet.vidas || 0) === 0) return "💀";
  if (pet.id === 1) return "😎"; // Líder Geral mantém o padrão
  // id + hora atual como "semente": muda por hora (parece vivo), mas é
  // estável dentro da mesma hora — não pisca a cada polling/recarga.
  return HUMORES[(pet.id * 2654435761 + new Date().getHours()) % HUMORES.length];
}

// Monitoramento inteligente: só recarrega a página QUANDO O ADMIN REALIZAR UMA MUDANÇA
let lastVersion = null;

function checkAdminChanges() {
  fetch("/api/version", { cache: "no-store" })
    .then((res) => res.json())
    .then((data) => {
      if (lastVersion === null) {
        lastVersion = data.version;
      } else if (data.version !== lastVersion) {
        location.reload();
      }
    })
    .catch((err) => console.debug("Verificação de versão:", err));
}

setInterval(checkAdminChanges, 1500);

// ─── Conquistas do card (Desktop): medalhas + tooltip com nome e descrição ──
const tooltip = document.getElementById("conquista-tooltip");
let tooltipTrigger = null;

function posicionarTooltip(trigger) {
  if (!trigger) return;
  tooltip.style.maxWidth = Math.min(240, window.innerWidth - 24) + "px";
  const rect = trigger.getBoundingClientRect();
  const tw = tooltip.offsetWidth;
  const th = tooltip.offsetHeight;
  let left = rect.left + rect.width / 2 - tw / 2;
  left = Math.max(8, Math.min(left, window.innerWidth - tw - 8));
  let top = rect.top - th - 10;
  if (top < 8) top = rect.bottom + 10;
  tooltip.style.left = left + "px";
  tooltip.style.top = top + "px";
}

function mostrarTooltip(trigger, ach) {
  tooltipTrigger = trigger;
  tooltip.innerHTML = "";
  const nome = document.createElement("span");
  nome.className = "tt-nome";
  nome.textContent = "🏅 " + ach.nome;
  const desc = document.createElement("span");
  desc.className = "tt-desc";
  desc.textContent = ach.descricao;
  tooltip.appendChild(nome);
  tooltip.appendChild(desc);
  tooltip.classList.remove("visible");
  requestAnimationFrame(() => {
    posicionarTooltip(trigger);
    tooltip.classList.add("visible");
  });
}

function esconderTooltip() {
  tooltip.classList.remove("visible");
  tooltipTrigger = null;
}

function alternarTooltip(trigger, ach) {
  if (tooltip.classList.contains("visible") && tooltipTrigger === trigger) {
    esconderTooltip();
  } else {
    mostrarTooltip(trigger, ach);
  }
}

// Renderiza as medalhas de conquistas no card (contêiner existe apenas no desktop)
Object.entries(PETS_DATA).forEach(([petId, pet]) => {
  const container = document.getElementById("achievements-" + petId);
  if (!container || !Array.isArray(pet.conquistas_unicas)) return;
  pet.conquistas_unicas.forEach((ach) => {
    if (String(ach.id) === "00") return; // conquista legada ID 00 não é exibida como medalha
    const medal = document.createElement("button");
    medal.type = "button";
    medal.className = "medal";
    medal.setAttribute("aria-label", ach.nome + " — " + ach.descricao);
    medal.textContent = "🏅 " + ach.nome;
    medal.addEventListener("mouseenter", () => mostrarTooltip(medal, ach));
    medal.addEventListener("mouseleave", esconderTooltip);
    medal.addEventListener("focus", () => mostrarTooltip(medal, ach));
    medal.addEventListener("blur", esconderTooltip);
    medal.addEventListener("click", (e) => {
      e.stopPropagation();
      alternarTooltip(medal, ach);
    });
    container.appendChild(medal);
  });
});

document.addEventListener("click", (e) => {
  if (!e.target.closest(".medal")) esconderTooltip();
});

// ─── Painel de tarefas do card: expandir/recolher (v5) ───────────────────
document.addEventListener("click", (e) => {
  const btn = e.target.closest(".task-toggle");
  if (!btn) return;
  e.stopPropagation();
  const lista = btn.parentElement.querySelector(".task-list");
  const aberto = !lista.classList.contains("hidden");
  lista.classList.toggle("hidden");
  btn.setAttribute("aria-expanded", String(!aberto));
  const chev = btn.querySelector(".task-chev");
  if (chev) chev.textContent = aberto ? "▾" : "▴";
});

// ─── Tarefa em tela grande (todos podem ver) ─────────────────────────────
function abrirTarefa(event, taskId) {
  if (event) event.stopPropagation();
  openTaskModal(taskId);
}

function openTaskModal(taskId) {
  const t = TASKS_GLOBAIS[taskId];
  if (!t) return;
  const icones = { concluida: "✅", aguardando: "📤", rejeitada: "❌", pendente: "⏳" };
  const rotulos = { concluida: "Concluída", aguardando: "Aguardando validação", rejeitada: "Rejeitada", pendente: "Pendente" };

  const membrosHtml = (t.membros || []).map((m) => `
    <li class="tm st-${esc(m.status)}">
      <span class="tm-avatar">${esc(m.avatar)}</span>
      <span class="tm-nome">${esc(m.nome)}</span>
      <span class="tm-status">${icones[m.status] || "⏳"} ${rotulos[m.status] || m.status}</span>
    </li>`).join("") || '<p class="detail-empty">Nenhum membro registrado.</p>';

  const progressoHtml = t.progresso
    ? (t.concluida_todos
      ? '<div class="tarefa-progresso-linha completa">✅ <strong>Tarefa concluída — todos entregaram!</strong></div>'
      : `<div class="tarefa-progresso-linha">📦 Progresso do grupo: <strong>${t.progresso.concluidos}/${t.progresso.total}</strong> entregues${t.progresso.total ? ` (${Math.round((t.progresso.concluidos / t.progresso.total) * 100)}%)` : ""}</div>`)
    : "";

  document.getElementById("tarefa-modal-conteudo").innerHTML = `
    <h3 class="tarefa-modal-titulo">${esc(t.titulo)}</h3>
    <div class="tarefa-modal-meta">
      ${t.pai_id ? '<span class="tarefa-alvo-badge tarefa-parte-badge" title="Parte individual de uma tarefa de grupo">↳ parte</span>' : ""}
      <span class="tarefa-alvo-badge">${t.alvo_tipo === "grupo" ? "👥" : "👤"} ${esc(t.alvo_nome)}</span>
      ${t.prazo ? `<span class="tarefa-prazo-badge${t.atrasada ? " atrasada" : ""}">📅 ${esc(t.prazo)}${t.atrasada ? " ⚠️ atrasada" : ""}</span>` : '<span class="tarefa-prazo-badge">Sem prazo</span>'}
      ${t.criada_em ? `<span class="tarefa-criada">Criada em ${esc(t.criada_em.replace("T", " às "))}</span>` : ""}
    </div>
    ${progressoHtml}
    <p class="tarefa-modal-sub">Progresso por membro:</p>
    <ul class="tarefa-modal-membros">${membrosHtml}</ul>`;

  closeDetailsModal();
  document.getElementById("modal-tarefa").classList.add("active");
  document.body.style.overflow = "hidden";
}

document.getElementById("modal-tarefa").addEventListener("click", (e) => {
  if (e.target === e.currentTarget) closeModals();
});

window.addEventListener("resize", () => {
  if (tooltip.classList.contains("visible") && tooltipTrigger) posicionarTooltip(tooltipTrigger);
});

// ─── Carinho: interação visual (sem XP, sem recarga) ─────────────────────
function fazerCarinho(event, petId) {
  event.stopPropagation();
  const avatar = event.currentTarget;
  const card = avatar.closest(".card");
  const pet = PETS_DATA[petId] || {};
  const nomeIntegrante = pet.nome_integrante || "";

  if (!card || card.classList.contains("dead")) return;

  // Pulo/balanço do pet
  avatar.classList.remove("pet-bounce");
  void avatar.offsetWidth; // reinicia a animação
  avatar.classList.add("pet-bounce");

  // Balão de saudação + coração flutuante
  showBalloon(avatar, `Olá, ${nomeIntegrante}! ❤️`);
  spawnHeart(avatar);

  // Ping leve ao servidor (apenas validação, sem XP e sem salvar)
  fetch(`/api/pet/carinho/${petId}`, { method: "POST" }).catch(() => {});
}

function showBalloon(avatar, texto) {
  document.querySelectorAll(".pet-balloon").forEach((b) => b.remove());
  const balloon = document.createElement("span");
  balloon.className = "pet-balloon";
  balloon.textContent = texto;
  avatar.appendChild(balloon);
  setTimeout(() => balloon.remove(), 2200);
}

function spawnHeart(avatar) {
  const rect = avatar.getBoundingClientRect();
  const heart = document.createElement("span");
  heart.className = "float-heart";
  heart.textContent = "❤️";
  heart.style.left = rect.left + rect.width / 2 - 12 + "px";
  heart.style.top = rect.top + rect.height / 2 - 12 + "px";
  document.body.appendChild(heart);
  setTimeout(() => heart.remove(), 2000);
}

// ─── Modal de Detalhes (visão expandida) ─────────────────────────────────
let currentPetId = null;

function esc(s) {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function openDetailsModal(petId) {
  // Modal de detalhes é recurso mobile: no desktop o card permanece como antes
  if (!window.matchMedia("(max-width: 480px)").matches) return;
  const pet = PETS_DATA[petId];
  if (!pet) return;
  currentPetId = petId;

  const xpResto = (pet.xp || 0) % 100;
  const xpHue = 220 - ((pet.nivel || 1) - 1) * 12;
  const mascote = pet.chocado ? pet.pet_base : "🥚";
  const nomeExibido = pet.pet_nome || pet.nome_integrante;
  const mostraMembro = pet.pet_nome && pet.pet_nome !== pet.nome_integrante;

  let hearts = "";
  for (let i = 0; i < 5; i++) {
    hearts += i < (pet.vidas || 0)
      ? '<span class="heart full">❤️</span>'
      : '<span class="heart empty">🖤</span>';
  }

  const conquistas = (Array.isArray(pet.conquistas_unicas) && pet.conquistas_unicas.length)
    ? pet.conquistas_unicas.map(a => `
        <div class="detail-conquista">
          <span class="detail-medal">🏅</span>
          <div class="detail-conquista-info">
            <span class="detail-conquista-nome">${esc(a.nome)}</span>
            <span class="detail-conquista-desc">${esc(a.descricao)}</span>
          </div>
        </div>`).join("")
    : '<p class="detail-empty">Sem conquistas concedidas ainda.</p>';

  const label = pet.vidas === 0
    ? "💀 Morto"
    : pet.chocado
      ? "Ativo"
      : "Chocando…";

  const tarefas = Array.isArray(pet.tarefas) ? pet.tarefas : [];
  const icones = { concluida: "✅", aguardando: "📤", rejeitada: "❌", pendente: "⏳" };
  const tarefasHtml = tarefas.length
    ? tarefas.map((t) => `
        <div class="detail-tarefa st-${esc(t.status)}${t.atrasada ? " atrasada" : ""}" onclick="abrirTarefa(event, '${esc(t.id)}')" title="Ver detalhes da tarefa">
          <span class="task-icon">${icones[t.status] || "⏳"}</span>
          <span class="task-titulo">${esc(t.titulo)}</span>
          ${t.prazo ? `<span class="task-prazo">📅 ${esc(t.prazo)}${t.atrasada ? " ⚠️" : ""}</span>` : ""}
        </div>`).join("")
    : '<p class="detail-empty">Sem tarefas atribuídas.</p>';

  // Líder Geral: perfil "Norte" — sem botões de autogestão no modal
  const ehLiderGeral = pet.id === LIDER_GERAL_ID || pet.nome_integrante === LIDER_GERAL_NOME;
  const acoesHtml = ehLiderGeral ? "" : `
    <div class="details-actions">
      <button type="button" class="btn-action" onclick="openAlimentarModal(${pet.id})"
        ${(pet.comida_disponivel <= 0 || pet.vidas === 0) ? "disabled" : ""}>🍗 Alimentar (+20 XP)</button>
      <button type="button" class="btn-action" onclick="openUploadModal(${pet.id})">📁 Enviar Documento</button>
    </div>`;

  document.getElementById("details-content").innerHTML = `
    <div class="details-hero">
      <div class="details-selo">
        <span class="details-patente-nome">${esc(pet.selo_patente_nome)}</span>
        <span class="details-medalha">
          <img class="patente-selo details-selo-img patente-${pet.selo_patente_img.replace("selo", "").replace(".png", "")}" src="/static/imagens/selos/${encodeURIComponent(pet.selo_patente_img)}" alt="${esc(pet.selo_patente_nome)}" />
        </span>
      </div>
      <h2 class="details-pet-nome">${esc(nomeExibido)} ${pet.id === 1 ? '<span class="details-coroa" title="👑 Líder — Luis Miguel">👑</span>' : ""}${VICE_PET_IDS.includes(pet.id) ? '<span class="details-vice" title="🛡️ Vice-Líder — Detentor da autoridade delegada para auditoria técnica.">🛡️</span>' : ""}</h2>
      ${mostraMembro ? `<span class="details-membro">👤 ${esc(pet.nome_integrante)}</span>` : ""}
      <div class="details-mascote ${pet.chocado ? "" : "egg"}">
        ${mascote}
        <span class="details-status">${definirHumorOrganico(pet)}</span>
      </div>
      <span class="details-label">${label}</span>
      <div class="details-hearts" title="${pet.vidas} vidas restantes">${hearts}</div>
      ${(pet.score !== null && pet.score !== undefined) ? `<div class="details-score" title="(Nível × 25) + (Vidas × 5) + (Entregas × 4) + (Conquistas × 3)">⚡ Salvus Score: <strong>${pet.score}</strong></div>` : ""}
      <div class="details-xp">
        <div class="xp-info">
          <span class="xp-nivel">Nível ${pet.nivel}</span>
          <span class="xp-valor">${xpResto}/100 · 🍗 ${pet.comida_disponivel}</span>
        </div>
        <div class="xp-bar"><div class="xp-fill" style="width:${xpResto}%; background: linear-gradient(90deg, hsl(${xpHue}, 80%, 62%), hsl(${xpHue - 20}, 85%, 50%));"></div></div>
      </div>
    </div>
    <div class="details-section">
      <h3 class="details-title">📋 Minhas Tarefas</h3>
      <div class="details-tarefas">${tarefasHtml}</div>
    </div>
    <div class="details-section">
      <h3 class="details-title">🏅 Conquistas</h3>
      <div class="details-conquistas">${conquistas}</div>
    </div>
    ${acoesHtml}
  `;

  document.getElementById("modal-detalhes").classList.add("active");
  document.body.style.overflow = "hidden";
}

function closeDetailsModal() {
  document.getElementById("modal-detalhes").classList.remove("active");
  document.body.style.overflow = "";
  currentPetId = null;
}

// Fecha pelo fundo escuro (backdrop)
document.getElementById("modal-detalhes").addEventListener("click", (e) => {
  if (e.target === e.currentTarget) closeDetailsModal();
});

document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  if (document.getElementById("modal-detalhes").classList.contains("active")) {
    closeDetailsModal();
  } else {
    closeModals();
  }
});

// ─── Modais de ação ───────────────────────────────────────────────────────
function closeModals() {
  document.getElementById("modal-alimentar").classList.remove("active");
  document.getElementById("modal-pet-nome").classList.remove("active");
  document.getElementById("modal-upload").classList.remove("active");
  document.getElementById("modal-tarefa").classList.remove("active");
  // Devolve o scroll da página (o bug: overflow ficava 'hidden' após
  // abrir/fechar o modal de tarefa, travando o scroll até recarregar)
  document.body.style.overflow = "";
  currentPetId = null;
}

function openAlimentarModal(petId) {
  closeDetailsModal();
  currentPetId = petId;
  document.getElementById("input-senha-alimentar").value = "";
  document.getElementById("modal-alimentar").classList.add("active");
}

function openPetNomeModal(petId, event) {
  if (event) event.stopPropagation(); // não dispara o modal de detalhes do card
  closeDetailsModal();
  currentPetId = petId;
  const pet = PETS_DATA[petId] || {};
  document.getElementById("input-pet-nome").value = pet.pet_nome || "";
  document.getElementById("input-senha-pet-nome").value = "";
  document.getElementById("modal-pet-nome").classList.add("active");
}

function openUploadModal(petId) {
  closeDetailsModal();
  currentPetId = petId;
  document.getElementById("input-file").value = "";
  document.getElementById("input-senha-upload").value = "";

  // Tarefas em aberto do pet: permitem vincular o upload à solicitação (v5)
  const wrap = document.getElementById("upload-task-wrap");
  const select = document.getElementById("input-task-upload");
  select.innerHTML = '<option value="">— Sem tarefa vinculada —</option>';
  const tarefas = (PETS_DATA[petId] && PETS_DATA[petId].tarefas) || [];
  const abertas = tarefas.filter((t) => t.status !== "concluida");
  if (abertas.length) {
    abertas.forEach((t) => {
      const opt = document.createElement("option");
      opt.value = t.id;
      const prazo = t.atrasada ? " ⚠️ atrasada" : t.prazo ? ` (${t.prazo})` : "";
      opt.textContent = `📋 ${t.titulo}${prazo}`;
      select.appendChild(opt);
    });
    wrap.classList.remove("hidden");
  } else {
    wrap.classList.add("hidden");
  }

  document.getElementById("modal-upload").classList.add("active");
}

function showToast(message, type = "success") {
  const container = document.getElementById("toast-container");
  const toast = document.createElement("div");
  toast.className = `toast toast-${type}`;
  toast.innerText = message;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transform = "translateX(100%)";
    setTimeout(() => toast.remove(), 300);
  }, 3500);
}

function submitAlimentar() {
  if (!currentPetId) return;
  const senha = document.getElementById("input-senha-alimentar").value;
  if (!senha) {
    showToast("Digite sua senha para confirmar.", "error");
    return;
  }

  const formData = new FormData();
  formData.append("senha", senha);

  fetch(`/api/pet/alimentar/${currentPetId}`, { method: "POST", body: formData })
    .then((res) => res.json())
    .then((data) => {
      if (data.success) {
        closeModals();
        showToast(`🍗 +${data.xp_ganho} XP!${data.subiu ? " 🎉 Subiu para o nível " + data.nivel + "!" : ""}`);
        // A página recarregará sozinha em breve pelo checkAdminChanges
      } else {
        showToast("Erro: " + data.error, "error");
      }
    })
    .catch(() => showToast("Erro de conexão.", "error"));
}

function submitPetNome() {
  if (!currentPetId) return;
  const petNome = document.getElementById("input-pet-nome").value.trim();
  const senha = document.getElementById("input-senha-pet-nome").value;

  if (!petNome) {
    showToast("Digite um nome para o pet.", "error");
    return;
  }
  if (!senha) {
    showToast("Digite sua senha para confirmar.", "error");
    return;
  }

  const formData = new FormData();
  formData.append("pet_nome", petNome);
  formData.append("senha", senha);

  fetch(`/api/pet_nome/${currentPetId}`, { method: "POST", body: formData })
    .then((res) => res.json())
    .then((data) => {
      if (data.success) {
        if (PETS_DATA[currentPetId]) PETS_DATA[currentPetId].pet_nome = petNome;
        closeModals();
        showToast("Nome do pet atualizado! Atualizando tela...", "success");
      } else {
        showToast("Erro: " + data.error, "error");
      }
    })
    .catch(() => showToast("Erro de conexão.", "error"));
}

function submitUpload() {
  if (!currentPetId) return;
  const fileInput = document.getElementById("input-file");
  const senha = document.getElementById("input-senha-upload").value;

  if (fileInput.files.length === 0) {
    showToast("Selecione um documento (.md ou .docx).", "error");
    return;
  }
  if (!senha) {
    showToast("Digite sua senha para confirmar.", "error");
    return;
  }

  const formData = new FormData();
  formData.append("arquivo", fileInput.files[0]);
  formData.append("senha", senha);
  const tarefaSel = document.getElementById("input-task-upload").value;
  if (tarefaSel) formData.append("tarefa_id", tarefaSel);

  showToast(tarefaSel ? "Enviando documento para validação da tarefa..." : "Enviando documento...", "success");

  fetch(`/api/upload/${currentPetId}`, { method: "POST", body: formData })
    .then((res) => res.json())
    .then((data) => {
      if (data.success) {
        closeModals();
        showToast(
          data.tarefa
            ? "📤 Documento enviado! Tarefa aguardando validação do admin..."
            : "Documento enviado! O admin precisa validar para ganhar ração. Atualizando mural...",
          "success"
        );
      } else {
        showToast("Erro: " + data.error, "error");
      }
    })
    .catch(() => showToast("Erro de conexão.", "error"));
}
