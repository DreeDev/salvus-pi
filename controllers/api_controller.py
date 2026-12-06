"""
Controller: API pública (endpoints JSON usados pelo mural via AJAX).
Carinho, alimentar (XP), renomear pet e upload de documentos.
"""

import os

from flask import Blueprint, current_app, jsonify, request
from werkzeug.utils import secure_filename

from controllers.common import guard_lider_geral, require_admin_secret, senha_valida
from models import group_model
from models import pet as pet_model
from models import task_model
from models.gamification import LIDER_PET_ID, XP_GERENCIA_LIDER, XP_UPLOAD_LIDER
from models.pet_model import add_xp

api_bp = Blueprint("api", __name__)


# ─── Organização do Mural (v5 — painel admin, protegido por X-Admin-Secret) ──


@api_bp.route("/api/admin/salvar_mural", methods=["POST"])
def salvar_mural():
    """Recebe o layout pós drag-and-drop e persiste grupo/ordem dos pets."""
    guarda = require_admin_secret()
    if guarda:
        return guarda

    payload = request.get_json(silent=True) or {}
    resultado = group_model.aplicar_layout(payload.get("layout", []))
    return jsonify({"success": resultado.get("ok", False), **resultado})


@api_bp.route("/api/admin/grupos", methods=["POST"])
def criar_editar_grupo():
    """Cria um grupo novo (ou edita nome/cor quando 'id' é informado)."""
    guarda = require_admin_secret()
    if guarda:
        return guarda

    payload = request.get_json(silent=True) or {}
    gid = payload.get("id")
    if gid:
        grupo = group_model.editar(gid, payload.get("nome"), payload.get("cor_aura"))
        if not grupo:
            return jsonify({"success": False, "error": "Grupo não encontrado."}), 404
        return jsonify({"success": True, "grupo": grupo})

    nome = (payload.get("nome") or "").strip()
    if not nome:
        return jsonify({"success": False, "error": "Informe o nome do grupo."}), 400
    if len(group_model.get_grupos()) >= 8:
        return jsonify({"success": False, "error": "Limite de 8 grupos atingido."}), 400

    grupo = group_model.criar(nome, payload.get("cor_aura"))
    return jsonify({"success": True, "grupo": grupo})


@api_bp.route("/api/admin/grupos/<grupo_id>/excluir", methods=["POST"])
def excluir_grupo(grupo_id):
    """Exclui o grupo e devolve os membros para 'Sem Grupo'."""
    guarda = require_admin_secret()
    if guarda:
        return guarda

    if not group_model.excluir(grupo_id):
        return jsonify({"success": False, "error": "Grupo não encontrado."}), 404
    return jsonify({"success": True})


@api_bp.route("/api/admin/lider_grupo", methods=["POST"])
def lider_grupo():
    """Elege/remove o líder de um grupo (coroa 👑). pet_id null remove."""
    guarda = require_admin_secret()
    if guarda:
        return guarda

    payload = request.get_json(silent=True) or {}
    resultado = group_model.definir_lider(
        payload.get("grupo_id", ""),
        payload.get("pet_id"),
    )
    status = 200 if resultado.get("ok") else 400
    return jsonify({"success": resultado.get("ok", False), **resultado}), status


# ─── Tarefas da Equipe (v5 — painel admin, protegido por X-Admin-Secret) ──


@api_bp.route("/api/admin/tag_lider", methods=["POST"])
def tag_lider():
    """
    Define TODAS as tags do Líder Geral (substituição completa; visual — o
    card dele continua fixo, sem virar membro de grupo).
    Body novo: {"grupos": ["grupo_1", ...]} ([]/ausente limpa todas).
    Retrocompat: sem 'grupos', {'grupo_id': X} vira [X] (null → []).
    """
    guarda = require_admin_secret()
    if guarda:
        return guarda

    payload = request.get_json(silent=True) or {}
    if "grupos" in payload:
        grupos = payload.get("grupos") or []
        if not isinstance(grupos, list):
            return jsonify({"success": False, "error": "'grupos' deve ser uma lista."}), 400
        resultado = group_model.definir_tags_lider(grupos)
    else:
        resultado = group_model.definir_tags_lider([payload.get("grupo_id")])
    status = 200 if resultado.get("ok") else 400
    return jsonify({"success": resultado.get("ok", False), **resultado}), status


@api_bp.route("/api/admin/tarefas", methods=["POST"])
def criar_tarefa():
    """
    Cria uma tarefa com destino (grupo OU membro) e prazo opcional.
    Com 'partes' (lista de pet_id) cria NO MESMO REQUEST a tarefa de grupo
    e uma subtarefa individual para cada membro marcado — evita corrida
    com o auto-refresh do painel. Com 'pai_id' cria uma única parte.
    Regra das partes: membro deve pertencer ao grupo; o Líder Geral pode
    receber partes de QUALQUER grupo (e de vários ao mesmo tempo).
    """
    guarda = require_admin_secret()
    if guarda:
        return guarda

    payload = request.get_json(silent=True) or {}
    resultado = task_model.criar(
        payload.get("titulo", ""),
        grupo_id=payload.get("grupo_id") or None,
        pet_id=payload.get("pet_id"),
        prazo=payload.get("prazo", ""),
        pai_id=payload.get("pai_id") or None,
    )
    if not resultado.get("ok"):
        return jsonify({"success": False, **resultado}), 400

    # ── Partes individuais marcadas no formulário (request único) ──
    criadas, falhas = 0, []
    for pid in payload.get("partes") or []:
        try:
            pet_alvo = int(pid)
        except (TypeError, ValueError):
            continue
        parte = task_model.criar(
            resultado["tarefa"]["titulo"],
            pet_id=pet_alvo,
            prazo=payload.get("prazo", ""),
            pai_id=resultado["tarefa"]["id"],
        )
        if parte.get("ok"):
            criadas += 1
        else:
            falhas.append({"pet_id": pet_alvo, "erro": parte.get("erro", "falha")})

    return jsonify({
        "success": True,
        "tarefa": resultado["tarefa"],
        "partes_criadas": criadas,
        "partes_falhas": falhas,
    })


@api_bp.route("/api/admin/tarefas/<tarefa_id>/parte", methods=["POST"])
def adicionar_parte(tarefa_id):
    """Adiciona uma subtarefa individual a uma tarefa de grupo JÁ EXISTENTE."""
    guarda = require_admin_secret()
    if guarda:
        return guarda

    payload = request.get_json(silent=True) or {}
    try:
        pet_id = int(payload.get("pet_id"))
    except (TypeError, ValueError):
        return jsonify({"success": False, "error": "pet_id inválido."}), 400

    pai = task_model.get_tarefas().get(tarefa_id)
    if not pai:
        return jsonify({"success": False, "error": "Tarefa não encontrada."}), 404

    resultado = task_model.criar(
        pai["titulo"],
        pet_id=pet_id,
        prazo=payload.get("prazo") or pai.get("prazo", ""),
        pai_id=tarefa_id,
    )
    status = 200 if resultado.get("ok") else 400
    return jsonify({"success": resultado.get("ok", False), **resultado}), status


@api_bp.route("/api/admin/tarefas/<tarefa_id>/status", methods=["POST"])
def status_tarefa(tarefa_id):
    """
    Admin define o status de um membro na tarefa.
    concluida → aprova também a entrega vinculada (ração segue manual);
    rejeitar algo concluído → -1 vida; todos concluídos → grupo desfeito.
    """
    guarda = require_admin_secret()
    if guarda:
        return guarda

    payload = request.get_json(silent=True) or {}
    try:
        pet_id = int(payload.get("pet_id"))
    except (TypeError, ValueError):
        return jsonify({"success": False, "error": "pet_id inválido."}), 400

    resultado = task_model.definir_status(tarefa_id, pet_id, payload.get("status", ""))
    if not resultado.get("ok"):
        return jsonify({"success": False, **resultado}), 400

    # Aprovar tarefa aprova também a entrega vinculada (ração segue manual).
    # XP: membro +20 (no task_model); Líder Geral +10 POR MEMBRO concluído.
    if payload.get("status") == "concluida":
        entrega = next(
            (e for e in pet_model.get_by_id(pet_id).get("entregas", [])
             if e.get("tarefa_id") == tarefa_id and not e.get("aprovado")),
            None,
        )
        if entrega:
            pet_model.aprovar_entrega(pet_id, entrega["arquivo"])
        add_xp(LIDER_PET_ID, XP_GERENCIA_LIDER, "gestão de equipe")

    return jsonify({"success": True, **resultado})


@api_bp.route("/api/admin/tarefas/<tarefa_id>/excluir", methods=["POST"])
def excluir_tarefa(tarefa_id):
    """Exclui a tarefa inteira (estados incluídos)."""
    guarda = require_admin_secret()
    if guarda:
        return guarda

    if not task_model.excluir(tarefa_id):
        return jsonify({"success": False, "error": "Tarefa não encontrada."}), 404
    return jsonify({"success": True})


@api_bp.route("/api/pet/carinho/<int:pet_id>", methods=["POST"])
def carinho(pet_id):
    """Carinho: interação visual de afeto. NÃO concede XP."""
    resultado = pet_model.carinho(pet_id)
    if not resultado.get("ok"):
        return jsonify({"success": False, "error": resultado.get("erro", "Erro desconhecido")}), 400
    return jsonify({"success": True, "carinhos": resultado.get("carinhos", 0)})


@api_bp.route("/api/pet/alimentar/<int:pet_id>", methods=["POST"])
def alimentar(pet_id):
    """Alimenta o pet: consome 1 ração e soma +20 XP."""
    guarda = guard_lider_geral(pet_id)
    if guarda:
        return guarda

    pet = pet_model.get_by_id(pet_id)
    if not senha_valida(pet, request.form.get("senha", "")):
        return jsonify({"success": False, "error": "Senha incorreta"}), 403

    resultado = pet_model.alimentar(pet_id)
    if not resultado.get("ok"):
        return jsonify({"success": False, "error": resultado.get("erro", "Erro desconhecido")}), 400
    return jsonify({"success": True, **resultado})


@api_bp.route("/api/pet_nome/<int:pet_id>", methods=["POST"])
def alterar_pet_nome(pet_id):
    """Altera o nome/apelido do pet caso a senha do dono seja correta."""
    senha_informada = request.form.get("senha", "")
    novo_pet_nome = request.form.get("pet_nome", "").strip()
    pet = pet_model.get_by_id(pet_id)

    if pet and pet.get("vidas") == 0:
        return jsonify({"success": False, "error": "Pet morto não pode ser renomeado"}), 400

    if pet and pet.get("senha") == senha_informada:
        pet_model.update(pet_id, {"pet_nome": novo_pet_nome})
        return jsonify({"success": True})
    return jsonify({"success": False, "error": "Senha incorreta"}), 403


@api_bp.route("/api/upload/<int:pet_id>", methods=["POST"])
def upload_documento(pet_id):
    """Faz o upload de documentos para o pet caso a senha do dono seja correta."""
    senha_informada = request.form.get("senha", "")
    pet = pet_model.get_by_id(pet_id)

    if not pet or pet.get("senha") != senha_informada:
        return jsonify({"success": False, "error": "Senha incorreta"}), 403

    if "arquivo" not in request.files:
        return jsonify({"success": False, "error": "Nenhum arquivo enviado"}), 400

    arquivo = request.files["arquivo"]
    if arquivo.filename == "":
        return jsonify({"success": False, "error": "Nenhum arquivo selecionado"}), 400

    extensoes_permitidas = {".docx", ".md"}
    ext = os.path.splitext(arquivo.filename)[1].lower()

    if ext not in extensoes_permitidas:
        return jsonify({"success": False, "error": "Apenas .docx e .md são permitidos"}), 400

    nome_seguro = secure_filename(arquivo.filename)
    caminho = os.path.join(current_app.config["UPLOAD_FOLDER"], nome_seguro)
    arquivo.save(caminho)

    # Upload vinculado a uma tarefa = solicitação do membro (estado 'aguardando')
    tarefa_id = request.form.get("tarefa_id", "").strip()

    # Registra entrega (aguardando aprovação do admin) e concede Gênese se for a primeira do sistema
    resultado = pet_model.registrar_entrega(pet_id, nome_seguro, tarefa_id=tarefa_id or None)

    if not resultado.get("ok"):
        return jsonify({"success": False, "error": resultado.get("erro", "Erro ao registrar entrega")}), 400

    # Cada documento enviado por um membro rende +5 XP ao Líder Geral.
    add_xp(LIDER_PET_ID, XP_UPLOAD_LIDER, "upload de membro")

    if tarefa_id:
        vinculo = task_model.enviar_para_tarefa(pet_id, tarefa_id)
        if not vinculo.get("ok"):
            return jsonify({"success": False, "error": vinculo.get("erro", "Erro ao vincular tarefa")}), 400
        return jsonify({"success": True, "tarefa": True})

    return jsonify({"success": True})
