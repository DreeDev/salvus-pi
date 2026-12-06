"""
Helpers compartilhados entre os controllers:
segredos das rotas secretas, headers no-cache, validação de senha e guards.
"""

import os

from flask import jsonify, redirect, request, url_for

from models.gamification import LIDER_PET_ID

# ─── Chave secreta da rota admin ──────────────────────────────────────────────
ADMIN_SECRET = os.environ.get("ADMIN_SECRET", "painel-admin-demo")

# ─── Guard: o Líder Geral (ID fixo) não usa autogestão ────────────────────────
MSG_LIDER_PROIBIDO = "Ações não permitidas para o perfil de Líder Geral"


def apply_no_cache_headers(response):
    """Evita cache do navegador."""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


def senha_valida(pet: dict | None, senha_informada: str) -> bool:
    """Confere a senha do dono para ações que dão XP."""
    return bool(pet) and pet.get("senha") == senha_informada


def guard_lider_geral(pet_id: int):
    """Early return 403 se o pet for o Líder Geral; senão None."""
    if int(pet_id) == LIDER_PET_ID:
        return jsonify({"success": False, "error": MSG_LIDER_PROIBIDO}), 403
    return None


def require_admin_secret():
    """
    Protege endpoints /api/admin/*: exige o header X-Admin-Secret com o
    mesmo segredo da URL do painel (o segredo nunca fica exposto no mural).
    Early return (jsonify, 403) se inválido; senão None.
    """
    if request.headers.get("X-Admin-Secret", "") != ADMIN_SECRET:
        return jsonify({"success": False, "error": "Acesso negado."}), 403
    return None


def guard_admin_lider(pet_id: int, admin_endpoint: str):
    """
    Admin: impede ações sobre o Líder Geral — a ÚNICA ação permitida é
    "Chocar ovo" (progressão de nível/patente). Demais rotas são bloqueadas.
    """
    if int(pet_id) == LIDER_PET_ID:
        if request.form.get("ajax") == "1":
            return jsonify({"success": False, "erro": MSG_LIDER_PROIBIDO}), 403
        return redirect(url_for(admin_endpoint))
    return None


def log_acao_do_lider(mensagem: str) -> None:
    """
    Ações do Líder Geral no painel admin NÃO poluem mais o histórico oficial
    dele no mural (log desativado para não sujar as observações do pet 01).
    """
    return None
