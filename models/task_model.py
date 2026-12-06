"""
Model: Tarefas da equipe (v5).
Persistidas em tarefas.json — independentes dos pets (nenhuma migração
de pets.json é necessária). Uma tarefa tem alvo GRUPO ou PET individual,
data de entrega (prazo) e um estado POR MEMBRO:

    pendente → aguardando (membro enviou documento) → concluida
                     ↘ rejeitada (se já era concluída: -1 vida)

Regras:
- Só o admin altera status (mural é apenas visual);
- Enviar documento vinculado à tarefa = solicitação do membro;
- Rejeitar algo já CONCLUÍDO custa -1 vida + observação automática;
- Aprovar (concluir) rende +20 XP ao membro; se o prazo já venceu,
  o membro perde -1 vida mesmo assim e o Líder Geral ganha +4 XP;
- Tarefas de grupo guardam snapshot nome→membro (registro permanente,
  sobrevive à dissolução/exclusão do grupo);
- Todos os membros do grupo concluírem → grupo dissolvido automaticamente.
"""

from datetime import date, datetime

from models import storage_json
from models.gamification import (
    LIDER_PET_ID,
    XP_ATRASO_LIDER,
    XP_LIDER_TAREFA_PROPIA,
    XP_TAREFA_MEMBRO,
)

STATUS_VALIDOS = ("pendente", "aguardando", "concluida", "rejeitada")

ORDEM_STATUS = {s: i for i, s in enumerate(STATUS_VALIDOS)}


def get_tarefas() -> dict:
    """Retorna o dict de tarefas (ordem de criação preservada)."""
    return storage_json.read_json(storage_json.TAREFAS_FILE, {}) or {}


def _save_tarefas(tarefas: dict) -> None:
    storage_json.write_json(storage_json.TAREFAS_FILE, tarefas)


def _atualizar_snapshot_membros(tarefa: dict) -> None:
    """
    Registro permanente dos destinatários: guarda {pet_id: nome_real} dos
    membros atuais do grupo-alvo (mescla — não apaga quem já saiu).
    """
    from models import pet as pet_model

    gid = tarefa.get("grupo_id")
    if not gid:
        if tarefa.get("pet_id"):
            pet = pet_model.get_by_id(tarefa["pet_id"])
            if pet:
                tarefa.setdefault("membros_nomes", {})[str(pet["id"])] = pet["nome_integrante"]
        return
    snapshot = tarefa.setdefault("membros_nomes", {})
    for p in pet_model.get_all():
        if p.get("grupo_id") == gid:
            snapshot[str(p["id"])] = p["nome_integrante"]


# ─── Criação / exclusão ───────────────────────────────────────────────────────


def criar(titulo: str, grupo_id: str | None = None, pet_id: int | None = None,
          prazo: str = "", pai_id: str | None = None) -> dict:
    """
    Cria uma tarefa nova (id sequencial tarefa_1, tarefa_2, ...).
    Alvo exclusivo: grupo OU membro individual. Prazo opcional (AAAA-MM-DD).
    Com pai_id: cria SUBTAREFA (parte individual) vinculada a uma tarefa de
    grupo — o membro deve pertencer ao grupo.
    EXCEÇÃO DO LÍDER GERAL (LIDER_PET_ID): ele NÃO recebe tarefas de entrega
    — nem destino individual direto, nem parte de grupo — pois gerencia pela
    equipe pelo painel; qualquer tentativa retorna ok=False. Como todas as
    criações (diretas e 'partes' via API) passam por aqui, um único ponto
    de validação cobre todos os caminhos.
    """
    from models import group_model
    from models import pet as pet_model

    titulo = (titulo or "").strip()
    if not titulo:
        return {"ok": False, "erro": "Informe o título da tarefa."}

    pai = None
    if pai_id:
        pai = get_tarefas().get(pai_id)
        if not pai:
            return {"ok": False, "erro": "Tarefa principal não encontrada."}
        if not pai.get("grupo_id"):
            return {"ok": False, "erro": "Só tarefas de grupo recebem partes."}
        if pet_id is None or grupo_id:
            return {"ok": False, "erro": "Parte deve ser individual (um membro)."}

    if bool(grupo_id) == bool(pet_id):
        return {"ok": False, "erro": "Escolha UM destino: grupo ou membro."}

    if grupo_id and grupo_id not in group_model.get_grupos():
        return {"ok": False, "erro": "Grupo não encontrado."}
    if pet_id and not pet_model.get_by_id(int(pet_id)):
        return {"ok": False, "erro": "Membro não encontrado."}
    if pet_id and pai:
        alvo = pet_model.get_by_id(int(pet_id))
        gid_pai = pai["grupo_id"]
        no_grupo = alvo.get("grupo_id") == gid_pai
        # LEGADO: o Líder Geral podia ficar com uma parte de QUALQUER grupo
        # (consolidação de entregas). Hoje o bloqueio acima impede
        # pet_id == LIDER_PET_ID em qualquer criação nova; este ramo
        # defensivo permanece para robustez (dados antigos/futuro uso).
        eh_lider_geral = alvo["id"] == LIDER_PET_ID
        if not no_grupo and not eh_lider_geral:
            return {"ok": False, "erro": "Membro não pertence ao grupo da tarefa principal."}

    prazo = (prazo or "").strip()
    if prazo:
        try:
            datetime.strptime(prazo, "%Y-%m-%d")
        except ValueError:
            return {"ok": False, "erro": "Prazo inválido (use AAAA-MM-DD)."}

    tarefas = get_tarefas()
    n = 1
    while f"tarefa_{n}" in tarefas:
        n += 1
    tarefa = {
        "id": f"tarefa_{n}",
        "titulo": titulo,
        "grupo_id": grupo_id,
        "pet_id": int(pet_id) if pet_id else None,
        "prazo": prazo,
        "criada_em": datetime.now().isoformat(timespec="seconds"),
        "estados": {},
        "membros_nomes": {},
    }
    if pai_id:
        tarefa["pai_id"] = pai_id
        # Parte herda o prazo da tarefa principal quando não informado
        if not tarefa["prazo"]:
            tarefa["prazo"] = pai.get("prazo", "")
    _atualizar_snapshot_membros(tarefa)
    tarefas[tarefa["id"]] = tarefa
    _save_tarefas(tarefas)
    return {"ok": True, "tarefa": tarefa}


def excluir(tarefa_id: str) -> bool:
    tarefas = get_tarefas()
    if tarefa_id not in tarefas:
        return False
    del tarefas[tarefa_id]
    _save_tarefas(tarefas)
    return True


# ─── Estados por membro ───────────────────────────────────────────────────────


def _estado(tarefa: dict, pet_id: int) -> str:
    """Status vigente do membro na tarefa ('pendente' quando sem registro)."""
    reg = tarefa["estados"].get(str(pet_id)) or {}
    return reg.get("status", "pendente")


def _pertence(pet: dict, tarefa: dict) -> bool:
    """O pet é destinatário da tarefa? (alvo direto ou via grupo atual)"""
    if tarefa.get("pet_id") == pet["id"]:
        return True
    gid = tarefa.get("grupo_id")
    return bool(gid) and pet.get("grupo_id") == gid


def enviar_para_tarefa(pet_id: int, tarefa_id: str) -> dict:
    """
    Solicitação do membro: o upload do documento marca o estado como
    'aguardando' validação do admin.
    """
    from models import pet as pet_model

    tarefas = get_tarefas()
    tarefa = tarefas.get(tarefa_id)
    if not tarefa:
        return {"ok": False, "erro": "Tarefa não encontrada."}
    pet = pet_model.get_by_id(pet_id)
    if not pet:
        return {"ok": False, "erro": "Pet não encontrado."}
    if not _pertence(pet, tarefa):
        return {"ok": False, "erro": "Esta tarefa não é para este membro."}

    atual = _estado(tarefa, pet_id)
    if atual == "concluida":
        return {"ok": False, "erro": "Tarefa já concluída para este membro."}

    tarefa["estados"][str(pet_id)] = {
        "status": "aguardando",
        "desde": datetime.now().isoformat(timespec="seconds"),
    }
    _atualizar_snapshot_membros(tarefa)
    _save_tarefas(tarefas)
    return {"ok": True}


def definir_status(tarefa_id: str, pet_id: int, status: str) -> dict:
    """
    Ação exclusiva do admin sobre um membro.
    Economia v5.2 (líder acompanha o nível do time):
    - concluida → membro ganha +20 XP; o Líder Geral na PRÓPRIA tarefa
      ganha +10 XP (metade do membro — ele também acumula os bônus
      passivos de gestão, então acompanha o ritmo de nível do time);
    - se o prazo já venceu: membro perde -1 vida (mesmo aprovando)
      e o Líder Geral ganha +4 XP de compensação (nunca perde XP);
    - rejeitada sobre algo concluído → -1 vida (mínimo 0) + observação;
    - vidas chegando a 0 (morte) → penalidade automática de -20 XP.
    Auto-dissolução: se a tarefa é de grupo e TODOS os membros atuais
    estão concluídos, o grupo é desfeito (membros voltam a 'Sem Grupo').
    """
    from models import group_model
    from models import pet as pet_model

    if status not in STATUS_VALIDOS:
        return {"ok": False, "erro": "Status inválido."}

    tarefas = get_tarefas()
    tarefa = tarefas.get(tarefa_id)
    if not tarefa:
        return {"ok": False, "erro": "Tarefa não encontrada."}
    pet = pet_model.get_by_id(int(pet_id))
    if not pet:
        return {"ok": False, "erro": "Pet não encontrado."}

    anterior = _estado(tarefa, pet_id)
    tarefa["estados"][str(pet_id)] = {
        "status": status,
        "desde": datetime.now().isoformat(timespec="seconds"),
    }
    _atualizar_snapshot_membros(tarefa)
    _save_tarefas(tarefas)

    hoje = date.today().isoformat()
    atrasada = bool(tarefa.get("prazo")) and tarefa["prazo"] < hoje
    puniu = False
    xp_ganho = 0

    # ── Recompensa: concluir rende XP (+20 membro; Líder Geral na própria: +10) ──
    if status == "concluida":
        recompensa = XP_LIDER_TAREFA_PROPIA if pet["id"] == LIDER_PET_ID else XP_TAREFA_MEMBRO
        pet_model.add_xp(pet["id"], recompensa, "tarefa concluída")
        xp_ganho = recompensa

        # ── Entrega atrasada: -1 vida do membro; +4 XP de compensação ao Líder ──
        if atrasada and pet["id"] != LIDER_PET_ID:
            novas_vidas = max(0, pet.get("vidas", 0) - 1)
            pet_model.update(pet["id"], {"vidas": novas_vidas})
            pet_model.add_observacao(
                pet["id"], "tarefas",
                f"⏰ Entrega atrasada: {tarefa['titulo']} (-1 vida)",
                is_custom=True,
            )
            puniu = True
            if LIDER_PET_ID != pet["id"]:
                pet_model.add_xp(LIDER_PET_ID, XP_ATRASO_LIDER, "entrega atrasada")
            # 💀 Morte por atraso: penalidade automática de -20 XP
            if novas_vidas == 0:
                pet_model.aplicar_penalidade_morte(pet["id"])

    # ── Punição: rejeitar algo que estava concluído ──
    if anterior == "concluida" and status == "rejeitada":
        novas_vidas = max(0, pet.get("vidas", 0) - 1)
        pet_model.update(pet["id"], {"vidas": novas_vidas})
        pet_model.add_observacao(
            pet["id"], "tarefas",
            f"📋 Tarefa rejeitada: {tarefa['titulo']} (-1 vida)",
            is_custom=True,
        )
        puniu = True
        # 💀 Morte por rejeição: penalidade automática de -20 XP
        if novas_vidas == 0:
            pet_model.aplicar_penalidade_morte(pet["id"])

    # ── Auto-dissolução do grupo ao concluir tudo ──
    desfez_grupo = False
    gid = tarefa.get("grupo_id")
    grupos = group_model.get_grupos()
    if status == "concluida" and gid:
        desfez_grupo = _dissolver_se_todos_concluidos(tarefa, grupos)

    # ── Parte individual: espelha o estado na TAREFA-PAI ────────────────
    # A entrega (ou rejeição) da parte vale como o estado do membro na
    # tarefa de grupo — assim a pai só fica ✅ quando TODOS entregarem.
    pai_id = tarefa.get("pai_id")
    if pai_id:
        tarefas = get_tarefas()
        pai = tarefas.get(pai_id)
        if pai and pai.get("grupo_id"):
            pai["estados"][str(pet_id)] = {
                "status": status,
                "desde": datetime.now().isoformat(timespec="seconds"),
            }
            _save_tarefas(tarefas)
            if status == "concluida":
                grupos = group_model.get_grupos()
                desfez_grupo = _dissolver_se_todos_concluidos(pai, grupos) or desfez_grupo

    return {"ok": True, "puniu": puniu, "desfez_grupo": desfez_grupo, "anterior": anterior,
            "xp_ganho": xp_ganho, "atrasada": atrasada}


def _dissolver_se_todos_concluidos(tarefa: dict, grupos: dict) -> bool:
    """
    Se TODOS os membros atuais do grupo-alvo estão ✅ na tarefa,
    o grupo é dissolvido automaticamente. Retorna True se dissolveu.
    """
    from models import group_model
    from models import pet as pet_model

    gid = tarefa.get("grupo_id")
    if not gid or gid not in grupos:
        return False

    pets = pet_model.get_all()
    membros = [p for p in pets if p.get("grupo_id") == gid]
    if membros and all(_estado(tarefa, m["id"]) == "concluida" for m in membros):
        nome_grupo = grupos[gid].get("nome", "?")
        group_model.excluir(gid)
        for m in membros:
            if m["id"] != LIDER_PET_ID:
                pet_model.add_observacao(
                    m["id"], "nota",
                    f"🎉 Grupo '{nome_grupo}' concluiu '{tarefa['titulo']}' e foi dissolvido.",
                    is_custom=False,
                )
        return True
    return False


# ─── Leitura para as telas ────────────────────────────────────────────────────


def tarefas_do_pet(pet: dict) -> list[dict]:
    """
    Tarefas aplicáveis ao pet, com o estado dele mesclado e flag de atraso.
    Formato leve — usado no painel do card e no bootstrap do mural.
    Parte individual NÃO repete quando a tarefa-pai também se aplica ao
    pet (o status é espelhado entre as duas — uma linha basta).
    """
    hoje = date.today().isoformat()
    todas = get_tarefas()
    saida = []
    for t in todas.values():
        pai_id = t.get("pai_id")
        if pai_id:
            pai = todas.get(pai_id)
            if pai and _pertence(pet, pai):
                continue
        if not _pertence(pet, t):
            continue
        status = _estado(t, pet["id"])
        prazo = t.get("prazo", "")
        saida.append({
            "id": t["id"],
            "titulo": t["titulo"],
            "prazo": prazo,
            "status": status,
            "atrasada": bool(prazo) and prazo < hoje and status != "concluida",
        })
    saida.sort(key=lambda x: (x["prazo"] == "", x["prazo"], x["titulo"]))
    return saida


def tarefas_por_pet(pets: list[dict]) -> dict[int, list[dict]]:
    """Mapa {pet_id: [tarefas]} para o template/bootstrap do mural."""
    return {p["id"]: tarefas_do_pet(p) for p in pets}


def _enriquecidas(resolver_membros: bool, aninhar_partes: bool = False) -> list[dict]:
    """
    Tarefas enriquecidas para as telas. Com resolver_membros=True usa a
    composição ATUAL do grupo; quando o grupo não existe mais (dissolvido/
    excluído), cai para o snapshot membros_nomes — o registro histórico
    permanece com o nome de cada participante.

    aninhar_partes=True (painel admin): subtarefas (pai_id) NÃO aparecem
    soltas na lista — ficam dentro da tarefa-pai, junto do progresso do
    grupo e da lista de quem ainda pode receber uma parte.
    Tarefas de grupo ganham sempre: progresso {concluidos,total},
    concluida_todos (pai só está concluída quando TODOS entregarem) e,
    no admin, a lista de partes individuais existentes.
    """
    from models import group_model
    from models import pet as pet_model

    pets_all = pet_model.get_all()
    by_id = {p["id"]: p for p in pets_all}
    grupos = group_model.get_grupos()
    hoje = date.today().isoformat()

    todas = list(get_tarefas().values())
    partes_por_pai: dict[str, list[dict]] = {}
    for t in todas:
        if t.get("pai_id"):
            partes_por_pai.setdefault(t["pai_id"], []).append(t)

    saida = []
    for t in todas:
        if aninhar_partes and t.get("pai_id"):
            continue  # parte é renderizada DENTRO da tarefa-pai no painel
        snapshot_nomes = t.get("membros_nomes", {})
        membros_atuais: list[dict] = []

        if t.get("grupo_id"):
            gid = t["grupo_id"]
            alvo_nome = grupos.get(gid, {}).get("nome", "?")
            alvo_tipo = "grupo"
            membros_atuais = [p for p in pets_all if p.get("grupo_id") == gid] if resolver_membros else []
            if not membros_atuais and snapshot_nomes:
                # Grupo dissolvido/excluído: reconstrói pelo snapshot
                lista_membros = [{
                    "pet_id": int(pid),
                    "nome": nome,
                    "avatar": (by_id[int(pid)].get("pet_base", "🐾") if int(pid) in by_id else "🐾"),
                    "status": _estado(t, int(pid)),
                } for pid, nome in sorted(snapshot_nomes.items(), key=lambda kv: int(kv[0]))]
                saida.append(_card_tarefa(t, alvo_tipo, alvo_nome, lista_membros, hoje))
                continue
        else:
            m = by_id.get(t.get("pet_id"))
            membros_atuais = [m] if m else []
            alvo_nome = m["nome_integrante"] if m else snapshot_nomes.get(str(t.get("pet_id")), "?")
            alvo_tipo = "membro"

        lista_membros = [{
            "pet_id": mb["id"],
            "nome": mb["nome_integrante"],
            "avatar": mb.get("pet_base", "🐾"),
            "status": _estado(t, mb["id"]),
        } for mb in sorted(membros_atuais, key=lambda x: x.get("ordem_no_grupo", 999))]

        # Quem já tem parte individual NÃO repete nos chips da tarefa-pai
        # (aparece uma única vez, na seção de partes aninhadas).
        ids_com_parte = {pt.get("pet_id") for pt in partes_por_pai.get(t["id"], [])}
        chips_membros = [
            mb for mb in lista_membros
            if not (aninhar_partes and mb["pet_id"] in ids_com_parte)
        ] if alvo_tipo == "grupo" else lista_membros

        card = _card_tarefa(t, alvo_tipo, alvo_nome, chips_membros, hoje)
        if alvo_tipo == "grupo":
            # ── Entrega em grupo: pai só conclui quando TODOS entregarem ──
            concluidos = sum(1 for mb in lista_membros if mb["status"] == "concluida")
            card["progresso"] = {"concluidos": concluidos, "total": len(lista_membros)}
            card["concluida_todos"] = bool(lista_membros) and concluidos == len(lista_membros)

            if aninhar_partes:
                # Partes individuais já criadas (ordem de criação)
                partes = []
                ids_com_parte = set()
                for pt in sorted(partes_por_pai.get(t["id"], []), key=lambda x: x["criada_em"]):
                    pid_alvo = pt.get("pet_id")
                    ids_com_parte.add(pid_alvo)
                    mb = by_id.get(pid_alvo)
                    partes.append({
                        "id": pt["id"],
                        "pet_id": pid_alvo,
                        "nome": (mb or {}).get("nome_integrante")
                                or pt.get("membros_nomes", {}).get(str(pid_alvo), "?"),
                        "avatar": (mb or {}).get("pet_base", "🐾"),
                        "status": _estado(pt, pid_alvo) if pid_alvo else "pendente",
                    })
                card["partes"] = partes

                # Quem ainda pode receber uma parte desta tarefa: membros
                # atuais do grupo sem parte.
                elegiveis = [
                    {"id": mb["id"], "nome": mb["nome_integrante"], "avatar": mb.get("pet_base", "🐾")}
                    for mb in sorted(membros_atuais, key=lambda x: x.get("ordem_no_grupo", 999))
                    if mb["id"] not in ids_com_parte
                ]
                card["elegiveis_parte"] = elegiveis

        saida.append(card)

    saida.sort(key=lambda x: (x["prazo"] == "", x["prazo"], x["criada_em"]))
    return saida


def _card_tarefa(t: dict, alvo_tipo: str, alvo_nome: str, lista_membros: list[dict], hoje: str) -> dict:
    """Formato comum enriquecido de uma tarefa (admin e mural)."""
    prazo = t.get("prazo", "")
    return {
        "id": t["id"],
        "titulo": t["titulo"],
        "alvo_tipo": alvo_tipo,
        "alvo_id": t.get("grupo_id") or t.get("pet_id"),
        "alvo_nome": alvo_nome,
        "prazo": prazo,
        "atrasada": bool(prazo) and prazo < hoje,
        "criada_em": t.get("criada_em", ""),
        "pai_id": t.get("pai_id"),
        "membros": lista_membros,
    }


def para_admin() -> list[dict]:
    """
    Tarefas para o painel admin: subtarefas aninhadas na tarefa-pai,
    progresso do grupo e elegíveis para receber novas partes.
    """
    return _enriquecidas(resolver_membros=True, aninhar_partes=True)


def para_mural() -> list[dict]:
    """
    Visão pública para o modal grande do mural (todos podem ver):
    lista plana (partes clicáveis a partir do card do membro) com
    progresso/conclusão do grupo nas tarefas de grupo.
    """
    return _enriquecidas(resolver_membros=True)
