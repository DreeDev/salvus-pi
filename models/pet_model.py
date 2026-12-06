"""
Model: Pet (CRUD + motor de progressão)
Responsável pela estrutura de dados dos pets e pelas operações de escrita
em pets.json. As regras puras de gamificação vivem em gamification.py e a
persistência física em storage_json.py.

Schema canônico do pet:
{
  "id": int,
  "nome_integrante": str,        # nome do membro da equipe
  "pet_nome": str,               # apelido/nome do pet
  "pet_base": str,               # emoji do pet
  "vidas": int,
  "chocado": bool,
  "senha": str,
  "xp": int,
  "nivel": int,
  "comida_disponivel": int,
  "selo_patente_nome": str,      # nome da patente (ex.: Recruta)
  "selo_patente_img": str,       # arquivo PNG do selo (ex.: selo1.png)
  "conquistas_unicas": [{"id","nome","descricao","bonus_xp"}],
  "data_ultimo_xp": str,         # ISO timestamp
  "observacoes": [...],
  "entregas": [...]
}
"""

import os
from datetime import datetime

from models import storage_json
from models.gamification import (
    ALIMENTAR_XP,
    CONQUISTAS,
    XP_MORTE,
    _agora,
    compute_level,
    compute_selo,
    compute_selo_imagem,
)

DATA_FILE = storage_json.PETS_FILE


MOCK_DATA = [
    {
        "id": 1,
        "nome_integrante": "Luis Miguel",
        "pet_nome": "",
        "pet_base": "🦁",
        "vidas": 5,
        "chocado": True,
        "senha": "123",
        "xp": 0,
        "nivel": 1,
        "comida_disponivel": 0,
        "selo_patente_nome": "Recruta",
        "selo_patente_img": "selo1.png",
        "conquistas_unicas": [
            {"id": "99", "nome": "Arquiteto Original", "descricao": "Criador da infraestrutura Salvus.", "bonus_xp": 0}
        ],
        "data_ultimo_xp": "",
        "observacoes": [],
        "entregas": [],
    },
    {
        "id": 2,
        "nome_integrante": "William",
        "pet_nome": "",
        "pet_base": "🐶",
        "vidas": 5,
        "chocado": True,
        "senha": "1234",
        "xp": 0,
        "nivel": 1,
        "comida_disponivel": 0,
        "selo_patente_nome": "Recruta",
        "selo_patente_img": "selo1.png",
        "conquistas_unicas": [],
        "data_ultimo_xp": "",
        "observacoes": [],
        "entregas": [],
    },
    {
        "id": 3,
        "nome_integrante": "Arthur",
        "pet_nome": "",
        "pet_base": "🐉",
        "vidas": 2,
        "chocado": False,
        "senha": "1234",
        "xp": 0,
        "nivel": 1,
        "comida_disponivel": 0,
        "selo_patente_nome": "Recruta",
        "selo_patente_img": "selo1.png",
        "conquistas_unicas": [],
        "data_ultimo_xp": "",
        "observacoes": [],
        "entregas": [],
    },
    {
        "id": 4,
        "nome_integrante": "Alaíde",
        "pet_nome": "",
        "pet_base": "🐱",
        "vidas": 3,
        "chocado": False,
        "senha": "1234",
        "xp": 0,
        "nivel": 1,
        "comida_disponivel": 0,
        "selo_patente_nome": "Recruta",
        "selo_patente_img": "selo1.png",
        "conquistas_unicas": [],
        "data_ultimo_xp": "",
        "observacoes": [],
        "entregas": [],
    },
]


# ─── Persistência ─────────────────────────────────────────────────────────────


def _ensure_file() -> None:
    """Cria o pets.json com dados mock caso não exista."""
    if not os.path.exists(DATA_FILE):
        _save(MOCK_DATA)


def _save(data: list[dict]) -> None:
    """Grava a lista de pets no arquivo JSON (escrita atômica)."""
    storage_json.write_json(DATA_FILE, data)


def _migrate(pets: list[dict]) -> list[dict]:
    """
    Garante o schema canônico:
    - renomeia campos legados (nome→nome_integrante, apelido→pet_nome,
      selo_patente→selo_patente_nome, selo_imagem→selo_patente_img);
    - converte conquistas (strings) para lista de dicts {id, nome, descricao, bonus_xp};
    - recalcula selo para manter consistência com o nível;
    - remove campos legados do arquivo.
    """
    changed = False

    for pet in pets:
        # ── Campos funcionais ──
        for campo, default in (
            ("observacoes", []),
            ("senha", "1234"),
            ("entregas", []),
            ("grupo_id", None),
            ("ordem_no_grupo", 999),
            ("morte_penalizada", False),
        ):
            if campo not in pet:
                pet[campo] = default
                changed = True

        # ── Identidade ──
        if "nome_integrante" not in pet:
            pet["nome_integrante"] = pet.get("nome", "")
            changed = True
        if "pet_nome" not in pet:
            pet["pet_nome"] = pet.get("apelido", "")
            changed = True

        # ── Gamificação ──
        if "xp" not in pet:
            pet["xp"] = 0
            changed = True
        if "nivel" not in pet:
            pet["nivel"] = compute_level(pet.get("xp", 0))
            changed = True
        if "comida_disponivel" not in pet:
            pet["comida_disponivel"] = 0
            changed = True
        if "data_ultimo_xp" not in pet:
            pet["data_ultimo_xp"] = _agora()
            changed = True
        # ── Selo de patente ──
        if "selo_patente_nome" not in pet:
            pet["selo_patente_nome"] = pet.get("selo_patente") or compute_selo(pet["nivel"])
            changed = True
        if "selo_patente_img" not in pet:
            pet["selo_patente_img"] = pet.get("selo_imagem") or compute_selo_imagem(pet["nivel"])
            changed = True

        # Mantém o selo sempre consistente com o nível atual
        nome_esperado = compute_selo(pet["nivel"])
        img_esperada = compute_selo_imagem(pet["nivel"])
        if pet["selo_patente_nome"] != nome_esperado or pet["selo_patente_img"] != img_esperada:
            pet["selo_patente_nome"] = nome_esperado
            pet["selo_patente_img"] = img_esperada
            changed = True

        # ── Conquistas únicas (normalizadas para dicts) ──
        if "conquistas_unicas" not in pet:
            pet["conquistas_unicas"] = []
            changed = True

        novas_conq = []
        for c in pet["conquistas_unicas"]:
            if isinstance(c, str):
                ach = CONQUISTAS.get(c)
                if ach:
                    novas_conq.append({
                        "id": c,
                        "nome": ach["nome"],
                        "descricao": ach["descricao"],
                        "bonus_xp": ach["bonus_xp"],
                    })
                else:
                    novas_conq.append({"id": c, "nome": c, "descricao": "", "bonus_xp": 0})
                changed = True
            else:
                cid = c.get("id")
                ach = CONQUISTAS.get(cid, {})
                completo = {
                    "id": cid,
                    "nome": c.get("nome") or ach.get("nome", cid),
                    "descricao": c.get("descricao") or ach.get("descricao", ""),
                    "bonus_xp": c.get("bonus_xp", ach.get("bonus_xp", 0)),
                }
                if completo != c:
                    changed = True
                novas_conq.append(completo)
        pet["conquistas_unicas"] = novas_conq

        # ── Entregas antigas (strings) → estrutura nova (dict) ──
        if pet.get("entregas"):
            novas = []
            for e in pet["entregas"]:
                if isinstance(e, str):
                    novas.append({"arquivo": e, "data": _agora(), "aprovado": False})
                    changed = True
                else:
                    novas.append(e)
            pet["entregas"] = novas

        # ── Remove campos legados ──
        for campo_legado in ("nome", "apelido", "selo_patente", "selo_imagem", "status_emoji",
                             "contagem_carinho", "ultima_data_carinho", "fome_status"):
            if campo_legado in pet:
                del pet[campo_legado]
                changed = True

    if changed:
        _save(pets)
    return pets


# ─── Consultas ─────────────────────────────────────────────────────────────────


def get_all() -> list[dict]:
    """Retorna todos os pets do arquivo JSON."""
    _ensure_file()
    pets = storage_json.read_json(DATA_FILE, [])
    pets = _migrate(pets)
    return pets


def get_by_id(pet_id: int) -> dict | None:
    """Retorna um pet pelo ID, ou None se não encontrado."""
    pets = get_all()
    return next((p for p in pets if p["id"] == pet_id), None)


def create(pet_data: dict) -> dict:
    """Adiciona um novo pet e retorna o registro criado."""
    pets = get_all()
    new_id = max((p["id"] for p in pets), default=0) + 1
    pet_data["id"] = new_id
    pet_data.setdefault("observacoes", [])
    pet_data.setdefault("senha", "1234")
    pet_data.setdefault("entregas", [])
    pet_data.setdefault("nome_integrante", pet_data.get("nome", ""))
    pet_data.setdefault("pet_nome", pet_data.get("apelido", ""))
    pet_data.setdefault("pet_base", "🐾")
    pet_data.setdefault("vidas", 3)
    pet_data.setdefault("chocado", False)
    pet_data.setdefault("xp", 0)
    pet_data.setdefault("nivel", compute_level(pet_data.get("xp", 0)))
    pet_data.setdefault("comida_disponivel", 0)
    pet_data.setdefault("data_ultimo_xp", _agora())
    pet_data.setdefault("selo_patente_nome", compute_selo(pet_data["nivel"]))
    pet_data.setdefault("selo_patente_img", compute_selo_imagem(pet_data["nivel"]))
    pet_data.setdefault("conquistas_unicas", [])
    pets.append(pet_data)
    _save(pets)
    return pet_data


def update(pet_id: int, updates: dict) -> dict | None:
    """Atualiza campos de um pet existente. Retorna o pet atualizado ou None."""
    pets = get_all()
    for pet in pets:
        if pet["id"] == pet_id:
            pet.update(updates)
            _save(pets)
            return pet
    return None


def delete(pet_id: int) -> bool:
    """Remove um pet pelo ID. Retorna True se removeu, False caso contrário."""
    pets = get_all()
    filtered = [p for p in pets if p["id"] != pet_id]
    if len(filtered) == len(pets):
        return False
    _save(filtered)
    return True


# ─── Motor de Progressão ──────────────────────────────────────────────────────


def _apply_xp(pet: dict, qtd: int, origem: str) -> tuple[int, bool]:
    """
    Aplica XP, recalcula nível e selo e atualiza data_ultimo_xp.
    Retorna (xp_ganho, subiu_de_nivel).
    """
    nivel_antes = pet["nivel"]
    pet["xp"] = pet.get("xp", 0) + qtd
    pet["nivel"] = compute_level(pet["xp"])
    pet["selo_patente_nome"] = compute_selo(pet["nivel"])
    pet["selo_patente_img"] = compute_selo_imagem(pet["nivel"])
    pet["data_ultimo_xp"] = _agora()
    return qtd, pet["nivel"] > nivel_antes


def carinho(pet_id: int) -> dict:
    """
    Interação puramente visual de afeto. NÃO concede XP e NÃO grava no JSON
    (a animação é feita no cliente; evita recargas desnecessárias do mural).
    """
    pets = get_all()
    pet = next((p for p in pets if p["id"] == pet_id), None)
    if not pet:
        return {"ok": False, "erro": "Pet não encontrado."}
    return {"ok": True}


def alimentar(pet_id: int) -> dict:
    """
    Consome 1 ração da comida_disponivel e soma +20 XP.
    Só funciona se comida_disponivel > 0.
    """
    pets = get_all()
    pet = next((p for p in pets if p["id"] == pet_id), None)
    if not pet:
        return {"ok": False, "erro": "Pet não encontrado."}
    if pet["vidas"] == 0:
        return {"ok": False, "erro": "Pet morto não pode ser alimentado."}
    if pet.get("comida_disponivel", 0) <= 0:
        return {"ok": False, "erro": "Sem comida. Peça ao admin para aprovar uma tarefa 🍗."}

    pet["comida_disponivel"] -= 1
    qtd, subiu = _apply_xp(pet, ALIMENTAR_XP, "alimentar")
    _save(pets)
    add_observacao(pet_id, "alimentar", f"🍗 Comida consumida! +{qtd} XP", is_custom=False)
    return {
        "ok": True,
        "xp_ganho": qtd,
        "xp": pet["xp"],
        "nivel": pet["nivel"],
        "subiu": subiu,
        "comida": pet["comida_disponivel"],
    }


def ganhar_comida(pet_id: int, origem: str = "tarefa aprovada") -> bool:
    """Soma +1 em comida_disponivel (via aprovação de tarefa ou botão do admin)."""
    pets = get_all()
    pet = next((p for p in pets if p["id"] == pet_id), None)
    if not pet:
        return False
    pet["comida_disponivel"] = pet.get("comida_disponivel", 0) + 1
    _save(pets)
    add_observacao(pet_id, "comida", f"🍗 +1 ração ({origem})", is_custom=False)
    return True


def add_xp(pet_id: int, qtd: int, origem: str = "gerência") -> bool:
    """
    Soma XP a um pet sem consumir comida.
    Usado no XP de gestão do Líder Geral: evolui conforme administra a equipe,
    sem precisar entregar documentos para si mesmo.
    """
    pets = get_all()
    pet = next((p for p in pets if p["id"] == pet_id), None)
    if not pet:
        return False
    qtd_ganho, subiu = _apply_xp(pet, qtd, origem)
    _save(pets)
    add_observacao(pet_id, "lideranca", f"👑 +{qtd_ganho} XP por gestão de equipe", is_custom=False)
    return True


# ─── Morte (penalidade automática) ────────────────────────────────────────────


def aplicar_penalidade_morte(pet_id: int) -> dict | None:
    """
    Penalidade quando o pet MORRE (vidas == 0): perde XP_MORTE (20) XP,
    com piso em 0 — o nível/patente é recalculado na sequência.
    Aplicada UMA vez por morte (marcador `morte_penalizada`), evitando
    penalizar de novo enquanto o pet permanece morto.
    Retorna {'xp_perdido', 'nivel'} ou None se não houver penalização.
    """
    pets = get_all()
    pet = next((p for p in pets if p["id"] == pet_id), None)
    if not pet or pet.get("vidas", 0) != 0 or pet.get("morte_penalizada", False):
        return None

    perda = min(XP_MORTE, max(0, int(pet.get("xp", 0))))
    if perda > 0:
        _apply_xp(pet, -perda, "morte")
        texto = f"💀 O pet morreu! Penalidade: -{perda} XP"
    else:
        texto = "💀 O pet morreu! (sem XP para perder)"
    pet["morte_penalizada"] = True
    _save(pets)

    add_observacao(pet_id, "morte", texto, is_custom=False)
    return {"ok": True, "xp_perdido": perda, "nivel": pet["nivel"]}


def limpar_marcador_morte(pet_id: int) -> None:
    """Ao ressuscitar (vidas > 0), libera o pet para nova penalidade caso volte a morrer."""
    pets = get_all()
    pet = next((p for p in pets if p["id"] == pet_id), None)
    if pet and pet.get("morte_penalizada", False):
        pet["morte_penalizada"] = False
        _save(pets)


# ─── Entregas (aprovação de tarefas) ──────────────────────────────────────────


def registrar_entrega(pet_id: int, arquivo: str, tarefa_id: str | None = None) -> dict:
    """
    Registra uma entrega pendente de aprovação.
    Se for a PRIMEIRA entrega de todo o sistema, concede automaticamente
    a conquista Gênese ao autor. Quando o upload é vinculado a uma tarefa
    (v5), a entrega guarda o `tarefa_id` para aprovação em conjunto.
    """
    pets = get_all()
    pet = next((p for p in pets if p["id"] == pet_id), None)
    if not pet:
        return {"ok": False, "erro": "Pet não encontrado."}

    eh_primeira = all(len(p.get("entregas", [])) == 0 for p in pets)

    entrega = {"arquivo": arquivo, "data": _agora(), "aprovado": False}
    if tarefa_id:
        entrega["tarefa_id"] = tarefa_id
    pet.setdefault("entregas", []).append(entrega)
    _save(pets)
    add_observacao(pet_id, "nota", f"📁 Novo documento enviado: {arquivo}", is_custom=False)

    if eh_primeira:
        grant_achievement(pet_id, "01")  # 🏅 Gênese

    return {"ok": True}


def aprovar_entrega(pet_id: int, arquivo: str) -> dict:
    """
    Admin aprova uma entrega pendente: apenas marca como aprovada.
    NÃO concede ração automaticamente — a comida é dada manualmente
    pelo admin (botão "Dar Comida") após validar a qualidade da entrega.
    """
    pets = get_all()
    pet = next((p for p in pets if p["id"] == pet_id), None)
    if not pet:
        return {"ok": False, "erro": "Pet não encontrado."}

    for entrega in pet.get("entregas", []):
        if entrega.get("arquivo") == arquivo and not entrega.get("aprovado"):
            entrega["aprovado"] = True
            _save(pets)
            add_observacao(pet_id, "comida", f"✅ Entrega aprovada: {arquivo} (ração pendente de concessão manual)", is_custom=False)
            return {"ok": True, "comida": pet["comida_disponivel"]}

    return {"ok": False, "erro": "Entrega não encontrada ou já aprovada."}


# ─── Conquistas ───────────────────────────────────────────────────────────────


def grant_achievement(pet_id: int, conquista_id: str) -> dict:
    """
    Concede uma conquista única ao pet (impede repetição).
    Aplica automaticamente o `bonus_xp` da conquista ao pet (nível e selo
    recalculados via _apply_xp). Conquistas com bonus_xp = 0 seguem apenas
    como reconhecimento, sem XP.
    """
    ach = CONQUISTAS.get(conquista_id)
    if not ach:
        return {"ok": False, "erro": "Conquista inválida."}

    pets = get_all()
    pet = next((p for p in pets if p["id"] == pet_id), None)
    if not pet:
        return {"ok": False, "erro": "Pet não encontrado."}

    conquistas = pet.get("conquistas_unicas", [])
    if any(c.get("id") == conquista_id for c in conquistas):
        return {"ok": False, "erro": "Conquista já concedida para este pet."}

    conquistas.append({
        "id": conquista_id,
        "nome": ach["nome"],
        "descricao": ach["descricao"],
        "bonus_xp": ach["bonus_xp"],
    })

    # 🏅 Bônus de XP da conquista (0 = só reconhecimento, sem XP)
    bonus = ach.get("bonus_xp", 0)
    subiu = False
    if bonus > 0:
        _, subiu = _apply_xp(pet, bonus, f"conquista {ach['nome']}")

    _save(pets)
    texto = f"🏅 Conquista {ach['nome']} concedida!"
    if bonus > 0:
        texto += f" +{bonus} XP"
    add_observacao(pet_id, "conquista", texto, is_custom=False)
    return {
        "ok": True,
        "conquista": ach["nome"],
        "bonus_xp": bonus,
        "xp": pet["xp"],
        "nivel": pet["nivel"],
        "subiu": subiu,
    }


# ─── Observações / histórico ──────────────────────────────────────────────────


def add_observacao(pet_id: int, tipo: str, texto: str, is_custom: bool = True) -> dict | None:
    """Adiciona uma observação ao histórico do pet."""
    if not texto or not texto.strip():
        return None
    pets = get_all()
    for pet in pets:
        if pet["id"] == pet_id:
            obs = {
                "data": datetime.now().strftime("%d/%m/%Y %H:%M"),
                "tipo": tipo,
                "texto": texto.strip(),
                "is_custom": is_custom,
            }
            pet["observacoes"].append(obs)
            _save(pets)
            return pet
    return None
