"""
Controller: Mural público.
Rotas "/" (dashboard) e "/api/version" (polling de sincronização).

Nota: o Blueprint mantém o nome "pet" para preservar os endpoints
`url_for('pet.dashboard')` usados nos templates sem alterá-los.
"""

import os

from flask import Blueprint, jsonify, render_template

from models import pet as pet_model
from models import group_model
from models import task_model
from models.gamification import (
    CONQUISTAS,
    LIDER_PET_ID,
    definir_humor_organico,
    salvus_score,
    sorted_pets,
)
from models import storage_json

mural_bp = Blueprint("pet", __name__)


def _montar_blocos(pets_ordenados: list):
    """
    Agrupa os pets por grupo (ordem definida no painel admin).
    Retorna (blocos, sem_grupo) — blocos vazio = modo legado
    (mural meritocrático único, sem grupos cadastrados).
    """
    grupos = group_model.get_grupos()
    if not grupos:
        return [], pets_ordenados

    by_id = {p["id"]: p for p in pets_ordenados}
    usados = set()
    blocos = []
    for gid, g in grupos.items():
        membros = [p for p in pets_ordenados if p.get("grupo_id") == gid]
        membros.sort(key=lambda p: p.get("ordem_no_grupo", 999))
        lider_nome = None
        lid = g.get("lider_pet_id")
        if lid and lid in by_id:
            lider_nome = by_id[lid]["nome_integrante"]  # nome real, não o do pet
        blocos.append({"grupo": g, "pets": membros, "lider_nome": lider_nome})
        usados.update(p["id"] for p in membros)

    sem_grupo = [p for p in pets_ordenados if p["id"] not in usados]
    return blocos, sem_grupo


def _vice_ids(pets: list) -> set:
    """IDs dos pets detentores da conquista permanente ID 00 (Vice-Líder)."""
    return {
        p["id"]
        for p in pets
        if any(str(c.get("id")) == "00" for c in p.get("conquistas_unicas", []))
    }


def _calcular_scores(pets: list) -> dict:
    """Salvus Score por pet — o Líder Geral não participa do ranking."""
    return {p["id"]: salvus_score(p) for p in pets if p["id"] != LIDER_PET_ID}


def _eleger_mvp(pets_ordenados: list, scores: dict):
    """
    Destaque do topo do mural: maior SALVUS SCORE entre os membros VIVOS
    (pet morto 💀 não disputa o MVP; empate = ordem meritocrática).
    {'primeiro_nome', 'nome', 'score'} ou None.
    """
    vivos = [p for p in pets_ordenados if p["id"] in scores and p.get("vidas", 0) > 0]
    if not vivos:
        return None
    melhor = max(vivos, key=lambda p: scores[p["id"]])
    return {
        "primeiro_nome": melhor["nome_integrante"].split()[0],
        "nome": melhor["nome_integrante"],
        "score": scores[melhor["id"]],
    }


def _tags_do_lider(pets: list) -> list[dict]:
    """
    Tags visuais do Líder Geral (delegação no group_model, que já trata a
    leitura retrocompatível do campo legado e omite grupos extintos).
    """
    return group_model.tags_do_lider(pets)


@mural_bp.route("/")
def dashboard():
    """Rota principal — renderiza o dashboard (agrupado quando existem grupos; senão meritocrático)."""
    pets = sorted_pets(pet_model.get_all())
    blocos, sem_grupo = _montar_blocos(pets)
    scores = _calcular_scores(pets)
    tags_lider = _tags_do_lider(pets)
    return render_template(
        "index.html",
        pets=pets,
        blocos=blocos,
        sem_grupo=sem_grupo,
        conquistas=CONQUISTAS,
        lider_pet_id=LIDER_PET_ID,
        vice_ids=_vice_ids(pets),
        definir_humor_organico=definir_humor_organico,
        tarefas_por_pet=task_model.tarefas_por_pet(pets),
        salvus_scores=scores,
        mvp=_eleger_mvp(pets, scores),
        tarefas_globais=task_model.para_mural(),
        tags_lider=tags_lider,
        # Transição: template ainda consome a tag única até o front ser ajustado
        tag_lider=(tags_lider[0] if tags_lider else None),
    )


@mural_bp.route("/api/version")
def api_version():
    """Retorna o timestamp da última alteração nos arquivos de dados (pets.json/grupos.json)."""
    return jsonify({"version": storage_json.data_version()})
