"""Shim de compatibilidade: a implementação vive em models/pet_model.py."""

from models.pet_model import *  # noqa: F401,F403
from models.pet_model import (  # noqa: F401
    DATA_FILE,
    MOCK_DATA,
    _apply_xp,
    _ensure_file,
    _migrate,
    _save,
    add_observacao,
    add_xp,
    alimentar,
    aplicar_penalidade_morte,
    aprovar_entrega,
    carinho,
    create,
    delete,
    ganhar_comida,
    get_all,
    get_by_id,
    grant_achievement,
    limpar_marcador_morte,
    registrar_entrega,
    update,
)
