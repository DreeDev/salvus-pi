"""
Camada de regras puras de gamificação (sem acesso a disco).
Constantes de XP/níveis, tabela de conquistas, selos de patente,
humor orgânico por hora e ordenação meritocrática do mural.
"""

from datetime import datetime

# ─── Constantes de gamificação ────────────────────────────────────────────────
NIVEL_MAX = 10
XP_POR_NIVEL = 100
ALIMENTAR_XP = 20

# Economia v5.2 (líder acompanha o nível do time):
XP_TAREFA_MEMBRO = 20       # admin aprova tarefa → membro ganha +20 XP
XP_UPLOAD_LIDER = 5         # membro envia documento → Líder Geral +5 XP
XP_ATRASO_LIDER = 4         # entrega atrasada aprovada → Líder Geral +4 XP
                            # (compensação pela gestão do atraso — o líder
                            # NUNCA perde XP por atraso de membro)
XP_GERENCIA_LIDER = 10      # tarefa concluída → Líder Geral +10 POR MEMBRO
XP_LIDER_TAREFA_PROPIA = 10 # Líder Geral na PRÓPRIA tarefa → +10 XP
                            # (era +2: com os bônus passivos de gestão, +10
                            # mantém seu ritmo de nível junto com o time)
XP_MORTE = 20               # pet morreu → perde 20 XP

# Pet do Líder Geral (ID 01 — Luis Miguel): hierarquia de comando
LIDER_PET_ID = 1


def salvus_score(pet: dict) -> int:
    """
    Salvus Score (fórmula da v3.12): (Nível × 25) + (Vidas × 5)
    + (Entregas aprovadas × 4) + (Conquistas × 3).
    O Líder Geral não participa do ranking (score não exibido).
    """
    entregas_aprovadas = sum(1 for e in pet.get("entregas", []) if e.get("aprovado"))
    return int(
        pet.get("nivel", 0) * 25
        + pet.get("vidas", 0) * 5
        + entregas_aprovadas * 4
        + len(pet.get("conquistas_unicas", [])) * 3
    )

SELOS_PATENTE = {
    1: ("Recruta", "selo1.png"),
    2: ("🌱 Estagiário", "selo2.png"),
    3: ("⚙️ Assistente", "selo3.png"),
    4: ("🔧 Assistente Pleno", "selo3.png"),
    5: ("💻 Desenvolvedor", "selo4.png"),
    6: ("🚀 Desenvolvedor Pleno", "selo4.png"),
    7: ("🛡️ Engenheiro", "selo5.png"),
    8: ("🏗️ Engenheiro Pleno", "selo5.png"),
    9: ("🏆 Engenheiro Sênior", "selo5.png"),
    10: ("👑 Arquiteto Sênior", "selo6.png"),
}

CONQUISTAS = {
    "01": {"nome": "Farmador de Aura", "bonus_xp": 80, "descricao": "Primeiro a subir um documento no sistema."},
    "02": {"nome": "Cérebro Próprio", "bonus_xp": 50, "descricao": "Fez sem IA."},
    "03": {"nome": "Sentinela", "bonus_xp": 30, "descricao": "Entrega 3 tarefas de forma consistente."},
    "04": {"nome": "Voz Ativa", "bonus_xp": 20, "descricao": "Primeira interação no mural."},
    "05": {"nome": "Gigachad do Prazo","bonus_xp": 90,"descricao":" Entregou antes do prazo e ainda tirou um cochilo de cria."},
    "06": {"nome": "Chad do Conhecimento","bonus_xp": 83,"descricao": "[Transparência] Explicou perfeitamente os fundamentos da sua entrega, provando autonomia total."
    },
    "07": {"nome": "Auto Capacidade","bonus_xp": 35,"descricao": "[Despertamento de Coragem] Não teve medo de dar suas opiniões mesmo achando que era uma 'ideia pequena'."
    },

}

# ─── Humor orgânico (puramente visual, gerado em tempo real) ──────────────────

HUMORES = [
    "😊", "😄", "😴", "😠", "😭", "🥱", "😌", "😎",
    "🤯", "😰", "🥰", "😤", "😏", "😒", "😞", "😔",
    "😟", "😕", "🙁", "😫", "😩", "🥺", "😣", "😖",
]


def _agora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def definir_humor_organico(pet: dict) -> str:
    """
    Gera o humor do pet de forma orgânica "viva":
    - vidas == 0 → 💀 (fixo, pet morto);
    - ID do Líder Geral → 😎 (o líder mantém o padrão, não muda);
    - vivo → muda de humor POR HORA usando o id como 'semente' junto com a
      hora atual: o pet parece vivo (troca de humor ao longo do dia), mas é
      estável dentro da mesma hora — não pisca a cada polling/recarga.
    """
    if pet.get("vidas", 0) == 0:
        return "💀"
    if pet.get("id") == LIDER_PET_ID:
        return "😎"
    hora_atual = datetime.now().hour
    indice = (pet["id"] * 2654435761 + hora_atual) % len(HUMORES)
    return HUMORES[indice]


def compute_level(xp: int) -> int:
    """Cada nível exige 100 XP. Limite máximo: Nível 10."""
    return min(1 + int(xp) // XP_POR_NIVEL, NIVEL_MAX)


def compute_selo(nivel: int) -> str:
    """Nome da patente (texto) por nível."""
    return SELOS_PATENTE[max(1, min(nivel, NIVEL_MAX))][0]


def compute_selo_imagem(nivel: int) -> str:
    """Arquivo PNG do selo de patente por nível."""
    return SELOS_PATENTE[max(1, min(nivel, NIVEL_MAX))][1]


def sorted_pets(pets: list[dict]) -> list[dict]:
    """
    Ordenação de Gestalt do Mural: o Líder Geral (ID 01) sempre em 1º lugar
    (hierarquia de comando) e depois nível > XP > nº de conquistas > alfabético.
    """
    return sorted(
        pets,
        key=lambda p: (
            p.get("id") != LIDER_PET_ID,
            -p.get("nivel", 1),
            -p.get("xp", 0),
            -len(p.get("conquistas_unicas", [])),
            str(p.get("nome_integrante", "")).lower(),
        ),
    )
