"""
Pacote de modelos.
Reexporta as APIs públicas para manter compatibilidade com imports antigos:
    from models import pet            → alias de pet_model
    from models.pet import CONQUISTAS → também funciona via pet.py shim
"""

from . import gamification
from . import storage_json
from . import pet_model

# Compatibilidade: código antigo usa `from models import pet`
pet = pet_model
