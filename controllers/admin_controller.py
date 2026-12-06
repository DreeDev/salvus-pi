"""
Controller: Painel Secreto de Administração (rota ADMIN_SECRET).
Ações de gerência: vidas, chocar, recados, aprovação de entregas,
concessão de ração e de conquistas únicas.
"""

from flask import Blueprint, jsonify, redirect, render_template, request, url_for

from controllers.common import (
    ADMIN_SECRET,
    guard_admin_lider,
    log_acao_do_lider,
)
from models import group_model
from models import pet as pet_model
from models import task_model
from models.gamification import (
    CONQUISTAS,
    LIDER_PET_ID,
    XP_GERENCIA_LIDER,
    definir_humor_organico,
    sorted_pets,
)
from models.group_model import CORES_DISPONIVEIS
from models.pet_model import add_xp

admin_bp = Blueprint("admin", __name__)

ENDPOINT_PAINEL = "admin.panel"


def _montar_org():
    """
    Dados do quadro 'Organização do Mural':
    membros por grupo (ordenados), pets sem grupo, nomes de exibição
    (COMPLETO — alimenta a coroa 👑 do líder no org-board) e
    nomes_destino (sem o Líder Geral — destino de tarefas individuais).
    """
    grupos = group_model.get_grupos()
    pets_all = pet_model.get_all()
    by_id = {p["id"]: p for p in pets_all}

    membros_por_grupo = {gid: [] for gid in grupos}
    sem_grupo_pets = []
    for p in sorted(pets_all, key=lambda x: x.get("ordem_no_grupo", 999)):
        gid = p.get("grupo_id")
        if gid in membros_por_grupo:
            membros_por_grupo[gid].append(p)
        else:
            sem_grupo_pets.append(p)

    nomes = {
        pid: pet["nome_integrante"]  # painel exibe o nome real do membro
        for pid, pet in by_id.items()
    }
    # Destino de tarefas inclui TODOS os membros, incluindo o Líder Geral
    # (ele pode receber e aprovar suas próprias tarefas via painel admin).
    nomes_destino = dict(nomes)
    return grupos, membros_por_grupo, sem_grupo_pets, nomes, nomes_destino


@admin_bp.route(f"/{ADMIN_SECRET}")
def panel():
    """
    Painel admin secreto — tabela com ações de gerenciamento, tarefas e conquistas.
    Sync: get_all() relê o pets.json do disco a CADA requisição (pet_nome,
    nivel, conquistas), garantindo dados sempre frescos a cada refresh.
    O polling de versão em admin.html recarrega a tabela sozinho quando
    usuários alteram dados no Mural.
    """
    pets = sorted_pets(pet_model.get_all())
    grupos, membros_por_grupo, sem_grupo_pets, nomes, nomes_destino = _montar_org()

    # Versão leve do quadro de membros para o formulário de tarefas:
    # ao criar tarefa de grupo, o admin pode marcar partes individuais.
    membros_por_grupo_json = {
        gid: [
            {"id": p["id"], "nome": p["nome_integrante"], "avatar": p.get("pet_base", "🐾")}
            for p in membros
        ]
        for gid, membros in membros_por_grupo.items()
    }

    # Reaproveita a lista já lida (sem nova ida ao disco) — o model trata
    # retrocompatibilidade e descarte de grupos extintos.
    tags_lider = group_model.tags_do_lider(pets)

    return render_template(
        "admin.html",
        pets=pets,
        secret=ADMIN_SECRET,
        conquistas=CONQUISTAS,
        lider_pet_id=LIDER_PET_ID,
        definir_humor_organico=definir_humor_organico,
        grupos=grupos,
        membros_por_grupo=membros_por_grupo,
        sem_grupo_pets=sem_grupo_pets,
        nomes=nomes,
        nomes_destino=nomes_destino,
        cores=CORES_DISPONIVEIS,
        nomes_cores=group_model.CORES_NOMES,
        membros_por_grupo_json=membros_por_grupo_json,
        tags_lider=tags_lider,
        tags_lider_ids=[t["grupo_id"] for t in tags_lider],
        # Transição: template ainda consome a tag única até o front ser ajustado
        tag_lider=(tags_lider[0] if tags_lider else None),
        tarefas=task_model.para_admin(),
    )


@admin_bp.route(f"/{ADMIN_SECRET}/chocar/<int:pet_id>", methods=["POST"])
def chocar(pet_id):
    """Marca o pet como chocado (True)."""
    pet = pet_model.get_by_id(pet_id)
    if pet and pet["vidas"] == 0:
        return redirect(url_for(ENDPOINT_PAINEL))

    justificativa = request.form.get("justificativa", "").strip()
    pet_model.update(pet_id, {"chocado": True})

    texto = justificativa if justificativa else "Pet chocado - primeira tarefa entregue!"
    pet_model.add_observacao(pet_id, "chocar", texto, is_custom=bool(justificativa))
    log_acao_do_lider(f"🐣 Chocou o ovo do pet de {pet['nome_integrante']}")

    return redirect(url_for(ENDPOINT_PAINEL))


@admin_bp.route(f"/{ADMIN_SECRET}/vidas/<int:pet_id>", methods=["POST"])
def alterar_vidas(pet_id):
    """Aumenta ou diminui vidas conforme o parâmetro 'acao'."""
    guarda = guard_admin_lider(pet_id, ENDPOINT_PAINEL)
    if guarda:
        return guarda

    acao = request.form.get("acao", "")
    justificativa = request.form.get("justificativa", "").strip()
    pet = pet_model.get_by_id(pet_id)

    if pet:
        vidas_atuais = pet["vidas"]

        # Pet morto: só permite adicionar vidas (ressurreição)
        if vidas_atuais == 0 and acao != "mais":
            return redirect(url_for(ENDPOINT_PAINEL))

        if acao == "mais" and vidas_atuais < 5:
            novas_vidas = vidas_atuais + 1
            pet_model.update(pet_id, {"vidas": novas_vidas})
            if novas_vidas > 0:
                pet_model.limpar_marcador_morte(pet_id)

            is_custom = bool(justificativa)
            texto = justificativa if is_custom else f"Vida adicionada ({vidas_atuais} → {novas_vidas})"
            pet_model.add_observacao(pet_id, "vidas", texto, is_custom=is_custom)
            log_acao_do_lider(f"+1 ❤️ para {pet['nome_integrante']}")

        elif acao == "menos" and vidas_atuais > 0:
            novas_vidas = vidas_atuais - 1
            pet_model.update(pet_id, {"vidas": novas_vidas})

            is_custom = bool(justificativa)
            texto = justificativa if is_custom else f"Vida removida ({vidas_atuais} → {novas_vidas})"
            pet_model.add_observacao(pet_id, "vidas", texto, is_custom=is_custom)
            log_acao_do_lider(f"-1 ❤️ para {pet['nome_integrante']}")

            # 💀 Morte: pet perde 20 XP (penalidade automática, uma vez por morte)
            if novas_vidas == 0:
                pet_model.aplicar_penalidade_morte(pet_id)

    return redirect(url_for(ENDPOINT_PAINEL))


@admin_bp.route(f"/{ADMIN_SECRET}/observacao/<int:pet_id>", methods=["POST"])
def adicionar_observacao(pet_id):
    """Adiciona apenas uma nota/observação direta ao pet sem mudar vidas/status."""
    guarda = guard_admin_lider(pet_id, ENDPOINT_PAINEL)
    if guarda:
        return guarda

    texto = request.form.get("texto", "").strip()
    if texto:
        pet_model.add_observacao(pet_id, "nota", texto, is_custom=True)
        pet = pet_model.get_by_id(pet_id)
        log_acao_do_lider(f"📝 Enviou recado para {pet['nome_integrante']}")
    return redirect(url_for(ENDPOINT_PAINEL))


@admin_bp.route(f"/{ADMIN_SECRET}/aprovar/<int:pet_id>", methods=["POST"])
def aprovar_entrega(pet_id):
    """
    Aprova uma entrega do pet (marca como aprovada). A ração é concedida
    manualmente via /comida.
    Regra do Líder Geral: toda aprovação bem-sucedida rende automaticamente
    +10 XP ao pet do ID 01 (Luis Miguel) por gestão de equipe.
    """
    arquivo = request.form.get("arquivo", "")
    resultado = pet_model.aprovar_entrega(pet_id, arquivo)
    if resultado.get("ok"):
        add_xp(LIDER_PET_ID, XP_GERENCIA_LIDER, "aprovação de tarefa")
        pet = pet_model.get_by_id(pet_id)
        log_acao_do_lider(f"✅ Aprovou tarefa de {pet['nome_integrante']}: {arquivo}")
    return redirect(url_for(ENDPOINT_PAINEL))


@admin_bp.route(f"/{ADMIN_SECRET}/comida/<int:pet_id>", methods=["POST"])
def dar_comida(pet_id):
    """Admin concede +1 ração manualmente — usado após validar a qualidade de uma entrega (Docx/MD)."""
    guarda = guard_admin_lider(pet_id, ENDPOINT_PAINEL)
    if guarda:
        return guarda

    pet = pet_model.get_by_id(pet_id)
    pet_model.ganhar_comida(pet_id, origem="concedida pelo admin")
    log_acao_do_lider(f"🍗 Concedeu +1 ração a {pet['nome_integrante']}")
    return redirect(url_for(ENDPOINT_PAINEL))


@admin_bp.route(f"/{ADMIN_SECRET}/conquista/<int:pet_id>", methods=["POST"])
def conceder_conquista(pet_id):
    """Concede uma conquista única ao pet (o sistema impede repetição). Com ajax=1 responde JSON."""
    guarda = guard_admin_lider(pet_id, ENDPOINT_PAINEL)
    if guarda:
        return guarda

    conquista_id = request.form.get("conquista_id", "")
    resultado = pet_model.grant_achievement(pet_id, conquista_id)

    if request.form.get("ajax") == "1":
        if resultado["ok"]:
            pet = pet_model.get_by_id(pet_id)
            log_acao_do_lider(f"🏅 Concedeu '{resultado['conquista']}' a {pet['nome_integrante']}")
        return jsonify({"success": resultado["ok"], **resultado})

    if resultado["ok"]:
        pet = pet_model.get_by_id(pet_id)
        log_acao_do_lider(f"🏅 Concedeu '{resultado['conquista']}' a {pet['nome_integrante']}")
    return redirect(url_for(ENDPOINT_PAINEL))
