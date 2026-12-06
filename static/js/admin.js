/* ── Admin: polling de sincronização, toasts, concessão AJAX de conquistas e Organização do Mural (v5) ── */

const ADMIN_BOOTSTRAP = JSON.parse(document.getElementById("salvus-admin-bootstrap").textContent);
const CONQUISTAS = ADMIN_BOOTSTRAP.conquistas;
const ADMIN_SECRET = ADMIN_BOOTSTRAP.secret;

// ─── Admin Sync: reflete em tempo real as mudanças feitas no Mural ──────
// O admin lê o pets.json direto a cada requisição; este polling de versão
// recarrega a tabela automaticamente quando usuários alteram pet_nome/emoji/
// nível, enviam documentos etc. Só NÃO recarrega se o admin digitou algo há
// menos de 8s (antes o reload ficava bloqueado para sempre quando o foco
// parava num input — o painel parecia "não atualizar").
let lastAdminVersion = null;
let ultimaDigitacao = 0;
["input", "keydown", "paste"].forEach((ev) => {
  document.addEventListener(ev, () => { ultimaDigitacao = Date.now(); }, true);
});

function checkDataChanges() {
  fetch("/api/version", { cache: "no-store" })
    .then((res) => res.json())
    .then((data) => {
      if (lastAdminVersion === null) {
        lastAdminVersion = data.version;
        return;
      }
      if (data.version === lastAdminVersion) return;
      // Não interrompe quem está digitando AGORA (evita perda de texto)
      if (Date.now() - ultimaDigitacao < 8000) return;
      lastAdminVersion = data.version; // evita loop se o reload falhar
      location.reload();
    })
    .catch((err) => console.debug("Verificação de dados:", err));
}

setInterval(checkDataChanges, 3000);

function showToast(message, type = "success") {
  const container = document.getElementById("toast-container");
  const toast = document.createElement("div");
  toast.className = `toast toast-${type}`;
  toast.innerText = message;
  container.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = "0";
    setTimeout(() => toast.remove(), 300);
  }, 3000);
}

// ─── Concessão de conquista via AJAX (dropdown) ──────────────────────────
document.querySelectorAll("form.form-conquista").forEach((form) => {
  const select = form.querySelector("select[name='conquista_id']");
  const button = form.querySelector("button[type='submit']");

  select.addEventListener("change", () => {
    button.disabled = !select.value;
  });

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const petId = form.dataset.petId;
    const achId = select.value;
    if (!achId) return;
    const ach = CONQUISTAS[achId] || { nome: achId };
    button.disabled = true;
    button.textContent = "Concedendo...";

    const formData = new FormData(form);
    formData.append("ajax", "1");

    fetch(form.action, { method: "POST", body: formData })
      .then((res) => res.json())
      .then((data) => {
        if (data.success) {
          const option = select.querySelector(`option[value="${achId}"]`);
          if (option) {
            option.disabled = true;
            option.textContent = `${option.textContent} ✅ Concedida`;
          }
          select.value = "";

          const container = document.getElementById(`conquistas-${petId}`);
          const medal = document.createElement("span");
          medal.className = "medal-sm";
          medal.title = `${ach.nome} — ${ach.descricao || ""}`;
          medal.textContent = `🏅 ${ach.nome}`;
          container.appendChild(medal);

          const hasAvailable = [...select.options].some((o) => !o.disabled && o.value);
          button.disabled = !hasAvailable;
          button.textContent = "Conceder";
          const bonus = ach.bonus_xp || 0;
          showToast(`🏅 Conquista "${ach.nome}" concedida!${bonus ? ` +${bonus} XP` : ""}`);
        } else {
          button.disabled = false;
          button.textContent = "Conceder";
          showToast("Erro: " + (data.erro || data.error || "falha"), "error");
        }
      })
      .catch(() => {
        button.disabled = false;
        button.textContent = "Conceder";
        showToast("Erro de conexão.", "error");
      });
  });
});


// ---------------------------------------------------------------
// ---------------------------------------------------------------

const board = document.getElementById("org-board");

function adminFetch(url, payload) {
  return fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Admin-Secret": ADMIN_SECRET,
    },
    body: JSON.stringify(payload),
  })
    .then((res) => res.json().then((d) => ({ ok: res.ok, data: d })))
    .catch(() => ({ ok: false, data: { error: "Erro de conexão." } }));
}

function salvarLayout() {
  if (!board) return;
  const layout = [];
  board.querySelectorAll(".org-coluna").forEach((coluna) => {
    const grupoId = coluna.dataset.grupoId || null;
    coluna.querySelectorAll(".org-chips .chip").forEach((chip, i) => {
      layout.push({ pet_id: parseInt(chip.dataset.petId, 10), grupo_id: grupoId, ordem: i });
    });
  });

  adminFetch("/api/admin/salvar_mural", { layout }).then(({ ok, data }) => {
    if (ok && data.success) {
      showToast("??? Mural atualizado!");
      setTimeout(() => location.reload(), 600);
    } else {
      showToast("Erro: " + (data.erro || data.error || "falha ao salvar"), "error");
    }
  });
}

if (board) {
  let chipArrastado = null;

  // Arrastar (HTML5 nativo)
  board.addEventListener("dragstart", (e) => {
    const chip = e.target.closest(".chip");
    if (!chip || chip.classList.contains("chip-fixo")) {
      e.preventDefault();
      return;
    }
    chipArrastado = chip;
    chip.classList.add("arrastando");
    e.dataTransfer.effectAllowed = "move";
    try { e.dataTransfer.setData("text/plain", chip.dataset.petId); } catch (_) {}
  });

  board.addEventListener("dragend", () => {
    if (chipArrastado) chipArrastado.classList.remove("arrastando");
    chipArrastado = null;
    board.querySelectorAll(".org-chips.drag-over").forEach((z) => z.classList.remove("drag-over"));
  });

  board.addEventListener("dragover", (e) => {
    const zona = e.target.closest(".org-chips");
    if (!zona || !chipArrastado) return;
    e.preventDefault();
    e.dataTransfer.dropEffect = "move";
    zona.classList.add("drag-over");

    const depois = getChipAposCursor(zona, e.clientY);
    if (depois == null) zona.appendChild(chipArrastado);
    else zona.insertBefore(chipArrastado, depois);
  });

  board.addEventListener("drop", (e) => {
    const zona = e.target.closest(".org-chips");
    if (!zona || !chipArrastado) return;
    e.preventDefault();
    zona.classList.remove("drag-over");
    salvarLayout();
  });

  function getChipAposCursor(zona, y) {
    const chips = [...zona.querySelectorAll(".chip:not(.arrastando)")];
    return chips.reduce(
      (maisProximo, chip) => {
        const box = chip.getBoundingClientRect();
        const offset = y - box.top - box.height / 2;
        if (offset < 0 && offset > maisProximo.offset) {
          return { offset, elemento: chip };
        }
        return maisProximo;
      },
      { offset: Number.NEGATIVE_INFINITY, elemento: null }
    ).elemento;
  }

  board.addEventListener("click", (e) => {
    const coroa = e.target.closest(".chip-coroa");
    if (!coroa) return;
    const jaLider = coroa.classList.contains("ativo");

    adminFetch("/api/admin/lider_grupo", {
      grupo_id: coroa.dataset.grupoId,
      pet_id: jaLider ? null : parseInt(coroa.dataset.petId, 10),
    }).then(({ ok, data }) => {
      if (ok && data.success) {
        showToast(jaLider ? "👑 Coroa removida." : "👑 Líder do grupo definido!");
        setTimeout(() => location.reload(), 600);
      } else {
        showToast("Erro: " + (data.erro || data.error || "falha"), "error");
      }
    });
  });

  // --- Excluir grupo ----------------------------------------------
  board.addEventListener("click", (e) => {
    const btn = e.target.closest(".btn-org-excluir");
    if (!btn) return;
    if (!confirm("Excluir este grupo? Os membros voltam para 'Sem Grupo'.")) return;

    adminFetch(`/api/admin/grupos/${encodeURIComponent(btn.dataset.grupoId)}/excluir`, {}).then(({ ok, data }) => {
      if (ok && data.success) {
        showToast("🗑️ Grupo excluído.");
        setTimeout(() => location.reload(), 600);
      } else {
        showToast("Erro: " + (data.erro || data.error || "falha"), "error");
      }
    });
  });
}

// --- Criar grupo novo --------------------------------------------
const formNovoGrupo = document.getElementById("form-novo-grupo");
if (formNovoGrupo) {
  formNovoGrupo.addEventListener("submit", (e) => {
    e.preventDefault();
    const nome = document.getElementById("novo-grupo-nome").value.trim();
    if (!nome) return;
    const cor = document.getElementById("novo-grupo-cor").value;

    adminFetch("/api/admin/grupos", { nome, cor_aura: cor || undefined }).then(({ ok, data }) => {
      if (ok && data.success) {
        showToast(`? Grupo "${data.grupo.nome}" criado!`);
        setTimeout(() => location.reload(), 600);
      } else {
        showToast("Erro: " + (data.erro || data.error || "falha"), "error");
      }
    });
  });
}

// --- Editar grupo existente (nome + cor) — v5.1 -------------------
if (board) {
  board.addEventListener("click", (e) => {
    const btnEditar = e.target.closest(".btn-org-editar");
    const btnCancelar = e.target.closest(".org-editar-cancelar");
    if (btnEditar) {
      // Fecha qualquer outro formulário de edição aberto
      board.querySelectorAll(".org-editar-form:not(.hidden)").forEach((f) => f.classList.add("hidden"));
      const coluna = btnEditar.closest(".org-coluna");
      coluna.querySelector(".org-editar-form").classList.remove("hidden");
      coluna.querySelector(".org-editar-form input[name='nome']").focus();
    } else if (btnCancelar) {
      btnCancelar.closest(".org-editar-form").classList.add("hidden");
    }
  });

  board.addEventListener("submit", (e) => {
    const form = e.target.closest(".org-editar-form");
    if (!form) return;
    e.preventDefault();

    const gid = form.dataset.grupoId;
    const nome = form.querySelector("input[name='nome']").value.trim();
    const cor = form.querySelector("select[name='cor_aura']").value;
    if (!nome) return;

    adminFetch("/api/admin/grupos", { id: gid, nome, cor_aura: cor }).then(({ ok, data }) => {
      if (ok && data.success) {
        showToast(`💾 Grupo "${data.grupo.nome}" atualizado!`);
        setTimeout(() => location.reload(), 600);
      } else {
        showToast("Erro: " + (data.erro || data.error || "falha"), "error");
      }
    });
  });
}


// ---------------------------------------------------------------
// ---------------------------------------------------------------

const secaoTarefas = document.getElementById("tarefas-admin");

function recarregarApos(ms) {
  setTimeout(() => location.reload(), ms || 600);
}

// --- Criar tarefa ------------------------------------------------
const MEMBROS_POR_GRUPO = ADMIN_BOOTSTRAP.membrosPorGrupo || {};
const formNovaTarefa = document.getElementById("form-nova-tarefa");

function atualizarPartesIndividuais() {
  const wrap = document.getElementById("tarefa-partes");
  const lista = document.getElementById("tarefa-partes-lista");
  if (!wrap || !lista) return;

  const alvo = document.getElementById("tarefa-alvo").value;
  lista.innerHTML = "";

  // Partes só fazem sentido para tarefas de grupo
  if (!alvo.startsWith("g:") || !MEMBROS_POR_GRUPO[alvo.slice(2)]?.length) {
    wrap.classList.add("hidden");
    return;
  }

  MEMBROS_POR_GRUPO[alvo.slice(2)].forEach((m) => {
    const chip = document.createElement("label");
    chip.className = "tarefa-parte-chip";
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.value = m.id;
    chip.appendChild(cb);
    const span = document.createElement("span");
    span.textContent = `${m.avatar} ${m.nome}`;
    chip.appendChild(span);
    lista.appendChild(chip);
  });
  wrap.classList.remove("hidden");
}

// ─── Tags do Líder Geral: grupos com os quais ele está atuando (múltiplas) ──
// Salva via AJAX SEM recarregar o painel: o reload antigo cancelava o POST
// seguinte quando o admin marcava vários grupos rápido (a 2ª escolha se perdia).
const listaTagsLider = document.getElementById("tags-lider-lista");
if (listaTagsLider) {
  const inputsTag = [...listaTagsLider.querySelectorAll(".chk-tag-lider")];
  let tagsSalvas = new Set(inputsTag.filter((c) => c.checked).map((c) => c.value));

  // Nome/cor de cada grupo vêm do próprio label (data-attrs do template)
  const infoGrupos = {};
  inputsTag.forEach((c) => {
    const lbl = c.closest(".tag-lider-opcao");
    if (lbl) infoGrupos[c.value] = { nome: lbl.dataset.nome || "", cor: lbl.dataset.cor || "" };
  });

  const sincronizarTags = () =>
    inputsTag.forEach((c) => { c.checked = tagsSalvas.has(c.value); });

  // Reflete os chips do Líder na coluna "Sem Grupo" sem reload da página
  function atualizarChipsTags(gids) {
    const chip = document.querySelector(".org-sem-grupo .chip-fixo");
    if (!chip) return;
    const alvo = chip.querySelector("span");
    if (!alvo) return;
    alvo.querySelectorAll(".chip-tag").forEach((t) => t.remove());
    gids.forEach((gid) => {
      const info = infoGrupos[gid];
      if (!info) return;
      const tag = document.createElement("small");
      tag.className = "chip-tag";
      tag.style.setProperty("--aura", info.cor);
      tag.title = "Tag: grupo com o qual o Líder está atuando";
      tag.textContent = `👥 ${info.nome}`;
      alvo.appendChild(tag);
    });
  }

  // Debounce: cliques rápidos em vários checkboxes viram UM único envio
  let temporizadorEnvio = null;
  listaTagsLider.addEventListener("change", () => {
    clearTimeout(temporizadorEnvio);
    temporizadorEnvio = setTimeout(enviarTags, 350);
  });

  function enviarTags() {
    const grupos = inputsTag.filter((c) => c.checked).map((c) => c.value);
    inputsTag.forEach((c) => { c.disabled = true; });
    adminFetch("/api/admin/tag_lider", { grupos }).then(({ ok, data }) => {
      inputsTag.forEach((c) => { c.disabled = false; });
      if (ok && data.success) {
        tagsSalvas = new Set(grupos);
        atualizarChipsTags(grupos);
        showToast(grupos.length ? "🏷️ Tags do Líder atualizadas!" : "🏷️ Tags do Líder removidas.");
        // Sincroniza o polling com NOSSA própria gravação para ele não
        // interpretar o novo data_version como mudança externa e dar reload.
        fetch("/api/version", { cache: "no-store" })
          .then((r) => r.json())
          .then((v) => { lastAdminVersion = v.version; })
          .catch(() => {});
      } else {
        sincronizarTags(); // devolve checkboxes E chips ao estado salvo
        atualizarChipsTags([...tagsSalvas]);
        showToast("Erro: " + (data.erro || data.error || "falha"), "error");
      }
    });
  }
}

if (formNovaTarefa) {
  document.getElementById("tarefa-alvo").addEventListener("change", atualizarPartesIndividuais);

  formNovaTarefa.addEventListener("submit", (e) => {
    e.preventDefault();
    const titulo = document.getElementById("tarefa-titulo").value.trim();
    const alvo = document.getElementById("tarefa-alvo").value;
    const prazo = document.getElementById("tarefa-prazo").value;

    if (!titulo || !alvo) return;

    const payload = { titulo, prazo };
    const [tipo, id] = alvo.split(":");
    if (tipo === "g") {
      payload.grupo_id = id;
      // Partes individuais marcadas → criadas NO MESMO REQUEST (sem corrida
      // com o auto-refresh do painel, que recarregava antes delas terminarem)
      payload.partes = [...formNovaTarefa.querySelectorAll("#tarefa-partes-lista input:checked")]
        .map((cb) => parseInt(cb.value, 10));
    } else {
      payload.pet_id = parseInt(id, 10);
    }

    adminFetch("/api/admin/tarefas", payload).then(({ ok, data }) => {
      if (!ok || !data.success) {
        showToast("Erro: " + (data.erro || data.error || "falha"), "error");
        return;
      }
      if (payload.partes && payload.partes.length) {
        if (data.partes_falhas && data.partes_falhas.length) {
          showToast(`Tarefa criada, mas ${data.partes_falhas.length} parte(s) falharam.`, "error");
        } else {
          showToast(`🧩 Tarefa "${data.tarefa.titulo}" criada com ${data.partes_criadas} parte(s)!`);
        }
      } else {
        showToast(`📋 Tarefa "${data.tarefa.titulo}" criada!`);
      }
      recarregarApos();
    });
  });
}

if (secaoTarefas) {
  // --- Adicionar parte individual a uma tarefa de grupo existente ------
  secaoTarefas.addEventListener("submit", (e) => {
    const form = e.target.closest(".tarefa-add-parte");
    if (!form) return;
    e.preventDefault();

    const select = form.querySelector(".select-parte");
    const petId = parseInt(select.value, 10);
    if (!petId) return;
    const nomeEscolhido = select.options[select.selectedIndex].textContent.replace(/^[^\w]+/, "").trim();

    adminFetch(`/api/admin/tarefas/${encodeURIComponent(form.dataset.id)}/parte`, { pet_id: petId })
      .then(({ ok, data }) => {
        if (ok && data.success) {
          showToast(`🧩 Parte de "${nomeEscolhido}" criada!`);
          recarregarApos();
        } else {
          showToast("Erro: " + (data.erro || data.error || "falha"), "error");
        }
      });
  });

  // --- Excluir uma parte individual ------------------------------------
  secaoTarefas.addEventListener("click", (e) => {
    const btn = e.target.closest(".btn-parte-excluir");
    if (!btn) return;
    if (!confirm("Excluir esta parte individual?")) return;

    adminFetch(`/api/admin/tarefas/${encodeURIComponent(btn.dataset.id)}/excluir`, {}).then(({ ok, data }) => {
      if (ok && data.success) {
        showToast("Parte excluída.");
        recarregarApos();
      } else {
        showToast("Erro: " + (data.erro || data.error || "falha"), "error");
      }
    });
  });

  // --- Status de um membro na tarefa -----------------------------
  secaoTarefas.addEventListener("click", (e) => {
    const btn = e.target.closest(".btn-t-status");
    if (!btn || btn.disabled) return;
    const novoStatus = btn.dataset.status;
    const membroChip = btn.closest(".tarefa-membro") || btn.closest(".tp-item");
    const nomeMembro = membroChip ? membroChip.querySelector(".tm-nome").textContent : "";

    if (novoStatus === "rejeitada" && membroChip && membroChip.classList.contains("st-concluida")) {
      if (!confirm(`Rejeitar a tarefa de ${nomeMembro} que estava CONCLUÍDA?\n\n⚠️ Isso custará -1 vida ao membro.`)) return;
    } else if (novoStatus === "rejeitada") {
      if (!confirm(`Rejeitar o envio de ${nomeMembro}? Ele volta para pendente (sem punição).`)) return;
    }


    adminFetch(`/api/admin/tarefas/${encodeURIComponent(btn.dataset.id)}/status`, {
      pet_id: parseInt(btn.dataset.petId, 10),
      status: novoStatus,
    }).then(({ ok, data }) => {
      if (ok && data.success) {
        if (data.puniu) showToast(`?? -1 vida de ${nomeMembro} (tarefa rejeitada).`, "error");
        else if (data.desfez_grupo) showToast("🎉 Todos concluíram — grupo dissolvido!");
        else showToast(novoStatus === "concluida" ? "✅ Concluída!" : "Status atualizado.");
        recarregarApos();
      } else {
        showToast("Erro: " + (data.erro || data.error || "falha"), "error");
      }
    });
  });

  // --- Excluir tarefa inteira ------------------------------------
  secaoTarefas.addEventListener("click", (e) => {
    const btn = e.target.closest(".btn-tarefa-excluir");
    if (!btn) return;
    if (!confirm("Excluir esta tarefa? O histórico de estados será apagado.")) return;

    adminFetch(`/api/admin/tarefas/${encodeURIComponent(btn.dataset.id)}/excluir`, {}).then(({ ok, data }) => {
      if (ok && data.success) {
        showToast("🗑️ Tarefa excluída.");
        recarregarApos();
      } else {
        showToast("Erro: " + (data.erro || data.error || "falha"), "error");
      }
    });
  });
}
