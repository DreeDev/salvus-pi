"""
Model: Grupos de trabalho (v5).
Gerencia grupos.json (definição dos grupos) e os campos grupo_id /
ordem_no_grupo dos pets em pets.json. Ausência de grupos = comportamento
legado (mural meritocrático único).
"""

from models import storage_json

# Paleta fixa de auras (Princípio da Semelhança — cor por equipe)
CORES_DISPONIVEIS = ["#9b59b6", "#3498db", "#e74c3c", "#2ecc71", "#f39c12", "#1abc9c"]

# Nomes amigáveis das cores — a UI exibe o nome, nunca o hexadecimal
CORES_NOMES = {
    "#9b59b6": "🟣 Roxo",
    "#3498db": "🔵 Azul",
    "#e74c3c": "🔴 Vermelho",
    "#2ecc71": "🟢 Verde",
    "#f39c12": "🟠 Laranja",
    "#1abc9c": "🩵 Turquesa",
}

ORDEM_SEM_GRUPO = 999


def nome_da_cor(cor: str) -> str:
    """Nome amigável da cor da aura (fallback: o próprio código)."""
    return CORES_NOMES.get(cor, cor or "")


def get_grupos() -> dict:
    """Retorna o dict de grupos (ordem de inserção preservada)."""
    return storage_json.read_json(storage_json.GRUPOS_FILE, {}) or {}


def _save_grupos(grupos: dict) -> None:
    storage_json.write_json(storage_json.GRUPOS_FILE, grupos)


def criar(nome: str, cor_aura: str | None = None) -> dict:
    """Cria um grupo novo com id sequencial (grupo_1, grupo_2, ...)."""
    grupos = get_grupos()
    n = 1
    while f"grupo_{n}" in grupos:
        n += 1
    gid = f"grupo_{n}"
    if cor_aura not in CORES_DISPONIVEIS:
        # Cor automática: escolhe uma cor AINDA NÃO USADA por outro grupo;
        # só retoma o ciclo quando a paleta inteira já está em uso.
        usadas = {g.get("cor_aura") for g in grupos.values()}
        livres = [c for c in CORES_DISPONIVEIS if c not in usadas]
        cor_aura = livres[0] if livres else CORES_DISPONIVEIS[len(grupos) % len(CORES_DISPONIVEIS)]
    grupo = {"id": gid, "nome": nome.strip(), "lider_pet_id": None, "cor_aura": cor_aura}
    grupos[gid] = grupo
    _save_grupos(grupos)
    return grupo


def editar(grupo_id: str, nome: str | None = None, cor_aura: str | None = None) -> dict | None:
    """Renomeia grupo e/ou troca a cor da aura."""
    grupos = get_grupos()
    grupo = grupos.get(grupo_id)
    if not grupo:
        return None
    if nome and nome.strip():
        grupo["nome"] = nome.strip()
    if cor_aura in CORES_DISPONIVEIS:
        grupo["cor_aura"] = cor_aura
    _save_grupos(grupos)
    return grupo


def excluir(grupo_id: str) -> bool:
    """Exclui o grupo e liberta seus membros (grupo_id → None)."""
    from models import pet as pet_model

    grupos = get_grupos()
    if grupo_id not in grupos:
        return False
    del grupos[grupo_id]
    _save_grupos(grupos)

    pets = pet_model.get_all()
    changed = False
    for p in pets:
        if p.get("grupo_id") == grupo_id:
            p["grupo_id"] = None
            p["ordem_no_grupo"] = ORDEM_SEM_GRUPO
            changed = True
        # Tag(s) do Líder Geral apontando para um grupo que não existe mais
        if p.get("tag_grupo_id") == grupo_id:
            p["tag_grupo_id"] = None
            changed = True
        tags = p.get("tag_grupo_ids")
        if isinstance(tags, list) and grupo_id in tags:
            tags.remove(grupo_id)
            changed = True
    if changed:
        pet_model._save(pets)
    return True


def _tags_ids(lider: dict | None) -> list[str]:
    """
    IDs das tags do líder com LEITURA RETROCOMPATÍVEL: dados antigos têm só
    'tag_grupo_id' (string única), interpretada como lista de 1 item.
    """
    if not lider:
        return []
    ids = lider.get("tag_grupo_ids")
    if not isinstance(ids, list):
        legado = lider.get("tag_grupo_id")
        ids = [legado] if isinstance(legado, str) and legado else []
    return [i for i in ids if isinstance(i, str) and i]


def tags_do_lider(pets: list[dict] | None = None) -> list[dict]:
    """
    Tags ATUAIS do Líder Geral na ordem de inserção dos grupos em grupos.json
    (gids extintos são omitidos naturalmente): [{'grupo_id','nome','cor'}, ...].
    pets=None => relê o disco (get_all).
    """
    from models import pet as pet_model
    from models.gamification import LIDER_PET_ID

    if pets is None:
        pets = pet_model.get_all()
    lider = next((p for p in pets if p["id"] == LIDER_PET_ID), None)
    ativos = set(_tags_ids(lider))
    return [
        {"grupo_id": gid, "nome": g.get("nome", "?"), "cor": g.get("cor_aura", "")}
        for gid, g in get_grupos().items()
        if gid in ativos
    ]


def definir_tags_lider(grupo_ids: list | None) -> dict:
    """
    SUBSTITUIÇÃO COMPLETA das tags do Líder Geral (None/[] limpa todas).
    Normaliza: descarta não-strings/vazios, dedupe preservando ordem e ignora
    silenciosamente gids inexistentes. Grava sempre 'tag_grupo_ids' e remove a
    chave legada 'tag_grupo_id' para não deixar fonte dupla de verdade.
    O card do líder permanece FIXO (visual — tarefas/dissolução o ignoram).
    """
    from models import pet as pet_model
    from models.gamification import LIDER_PET_ID

    grupos = get_grupos()
    vistos = set()
    gids = []
    for gid in grupo_ids or []:
        gid = gid.strip() if isinstance(gid, str) else ""
        if not gid or gid in vistos or gid not in grupos:
            continue
        vistos.add(gid)
        gids.append(gid)

    pets = pet_model.get_all()
    lider = next((p for p in pets if p["id"] == LIDER_PET_ID), None)
    if not lider:
        return {"ok": False, "erro": "Líder Geral não encontrado."}

    lider["tag_grupo_ids"] = gids
    lider.pop("tag_grupo_id", None)
    pet_model._save(pets)
    return {"ok": True}


def definir_tag_lider(grupo_id: str | None) -> dict:
    """RETROCOMPAT: wrapper fino da API antiga de tag única."""
    return definir_tags_lider([grupo_id])


def definir_lider(grupo_id: str, pet_id: int | None) -> dict:
    """
    Elege/remove o líder do grupo (coroa 👑).
    Regras: grupo deve existir; pet deve pertencer ao grupo;
    Líder Geral (ID 01) nunca é líder de grupo.
    """
    from models import pet as pet_model
    from models.gamification import LIDER_PET_ID

    grupos = get_grupos()
    grupo = grupos.get(grupo_id)
    if not grupo:
        return {"ok": False, "erro": "Grupo não encontrado."}

    if pet_id is None:
        grupo["lider_pet_id"] = None
        _save_grupos(grupos)
        return {"ok": True}

    pet = next((p for p in pet_model.get_all() if p["id"] == pet_id), None)
    if not pet:
        return {"ok": False, "erro": "Pet não encontrado."}
    if pet_id == LIDER_PET_ID:
        return {"ok": False, "erro": "O Líder Geral não pode liderar grupos."}
    if pet.get("grupo_id") != grupo_id:
        return {"ok": False, "erro": "Pet não pertence a este grupo."}

    # Clique no já coroado remove a liderança
    grupo["lider_pet_id"] = None if grupo.get("lider_pet_id") == pet_id else pet_id
    _save_grupos(grupos)
    return {"ok": True}


def aplicar_layout(layout: list[dict]) -> dict:
    """
    Persiste o resultado do drag-and-drop.
    layout: [{"pet_id": 2, "grupo_id": "grupo_1", "ordem": 0}, ...]
    - Líder Geral (ID 01) nunca é movido;
    - grupo inexistente vira None (sem grupo);
    - ordens são normalizadas por grupo após a aplicação.
    """
    from models import pet as pet_model
    from models.gamification import LIDER_PET_ID

    grupos = get_grupos()
    pets = pet_model.get_all()
    by_id = {p["id"]: p for p in pets}

    for item in layout or []:
        try:
            pid = int(item.get("pet_id"))
        except (TypeError, ValueError):
            continue
        pet = by_id.get(pid)
        if not pet or pid == LIDER_PET_ID:
            continue

        gid = item.get("grupo_id") or None
        if gid is not None and gid not in grupos:
            gid = None
        try:
            ordem = int(item.get("ordem", ORDEM_SEM_GRUPO))
        except (TypeError, ValueError):
            ordem = ORDEM_SEM_GRUPO

        pet["grupo_id"] = gid
        pet["ordem_no_grupo"] = ordem if gid else ORDEM_SEM_GRUPO

    # Normaliza ordens dentro de cada grupo (0..n-1 pela ordem recebida)
    for gid in grupos:
        membros = sorted(
            (p for p in pets if p.get("grupo_id") == gid),
            key=lambda p: p.get("ordem_no_grupo", ORDEM_SEM_GRUPO),
        )
        for i, p in enumerate(membros):
            p["ordem_no_grupo"] = i

    pet_model._save(pets)

    # Se um líder saiu do grupo dele, perde a coroa
    changed_grupos = False
    for gid, g in grupos.items():
        lid = g.get("lider_pet_id")
        if lid is not None:
            pet = by_id.get(lid)
            if not pet or pet.get("grupo_id") != gid:
                g["lider_pet_id"] = None
                changed_grupos = True
    if changed_grupos:
        _save_grupos(grupos)

    return {"ok": True}
