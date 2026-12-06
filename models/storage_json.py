"""
Camada de persistência física em JSON.
Leitura tolerante e escrita ATÔMICA (tempfile + os.replace) para evitar
corrupção do arquivo se requisições simultâneas chegarem pelo túnel ngrok.
Gerencia pets.json e grupos.json (v5).
"""

import json
import os
import time

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Modo de teste isolado: SALVUS_DADOS="_teste" faz TODA a aplicação ler/escrever
# em pets_teste.json / grupos_teste.json / tarefas_teste.json (dados reais intocados).
_SUFIXO = os.environ.get("SALVUS_DADOS", "")

PETS_FILE = os.path.join(BASE_DIR, f"pets{_SUFIXO}.json")
GRUPOS_FILE = os.path.join(BASE_DIR, f"grupos{_SUFIXO}.json")
TAREFAS_FILE = os.path.join(BASE_DIR, f"tarefas{_SUFIXO}.json")

# Alias de compatibilidade com o antigo models.pet.DATA_FILE
DATA_FILE = PETS_FILE


def read_json(path: str, default):
    """Lê um arquivo JSON; retorna `default` se ausente ou corrompido."""
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return default


def write_json(path: str, data) -> None:
    """
    Grava JSON de forma atômica: escreve em `.tmp` e faz os.replace.
    No Windows, os.replace sobrescreve atomicamente o destino.
    O destino pode estar numa pasta sincronizada (OneDrive): se o sync
    travar o arquivo por um instante, tentamos de novo com backoff.
    """
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    for tentativa in range(6):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.12 * (tentativa + 1))
    os.replace(tmp, path)  # última tentativa: deixa a exceção subir


def data_version() -> float:
    """
    Timestamp combinado (maior mtime entre pets.json, grupos.json e tarefas.json).
    Usado por /api/version para o polling detectar mudanças em qualquer
    um dos arquivos de dados.
    """
    mtimes = [
        os.path.getmtime(p)
        for p in (PETS_FILE, GRUPOS_FILE, TAREFAS_FILE)
        if os.path.exists(p)
    ]
    return max(mtimes) if mtimes else 0.0
