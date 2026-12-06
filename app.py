"""
Pets de Produtividade — MVP
Ponto de entrada da aplicação Flask (MVC) com integração portátil e suporte a domínio estático no pyngrok.
"""

import os
import shutil
import sys

# ── Modo de teste isolado (--teste) ────────────────────────────────────────
# Deve rodar ANTES dos imports de controllers/models: faz TODA a aplicação
# ler/escrever em pets_teste.json / grupos_teste.json / tarefas_teste.json,
# na porta 5001 e sem túnel ngrok. Dados reais ficam intocados.
MODO_TESTE = "--teste" in sys.argv or os.environ.get("SALVUS_TESTE") == "1"
if MODO_TESTE:
    os.environ["SALVUS_DADOS"] = "_teste"

from flask import Flask
from controllers import register_blueprints
from controllers.common import apply_no_cache_headers

try:
    from pyngrok import conf, ngrok
except ImportError:
    ngrok = None

# Domínio estático opcional via variável de ambiente (NGROK_DOMAIN)
DEFAULT_STATIC_DOMAIN = ""


def find_system_ngrok_token() -> str | None:
    """Procura por um authtoken salvo no arquivo de configuração global do ngrok na máquina."""
    possible_paths = [
        os.path.expanduser("~/.config/ngrok/ngrok.yml"),
        os.path.expanduser("~/.ngrok2/ngrok.yml"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "ngrok", "ngrok.yml"),
        os.path.join(os.environ.get("APPDATA", ""), "ngrok", "ngrok.yml"),
    ]
    for path in possible_paths:
        if path and os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    for line in f:
                        if "authtoken:" in line:
                            token = line.split("authtoken:")[1].strip().strip('"').strip("'")
                            if token:
                                return token
            except Exception:
                pass
    return None


def setup_ngrok(port: int = 5000) -> str | None:
    """
    Configura o pyngrok vinculando o domínio estático reservado (evita erro 502 / ERR_NGROK_334):
    - Se houver token/domínio estático reservado, conecta diretamente a ele.
    - Se falhar por conta diferente (ex: máquina pública), faz fallback automático para túnel padrão.
    """
    if not ngrok:
        print("\n[!] pyngrok não está instalado no ambiente Python.")
        print("    Para instalar, execute: pip install pyngrok\n")
        return None

    # 1. Executável local na raiz do projeto (se existir)
    base_dir = os.path.dirname(os.path.abspath(__file__))
    local_ngrok = os.path.join(base_dir, "ngrok.exe")
    if os.path.exists(local_ngrok):
        conf.get_default().ngrok_path = local_ngrok
        print(f"[*] Executável ngrok local detectado: {local_ngrok}")

    # 2. Resolução do AuthToken (Memória / Env / Config do Sistema)
    token = os.environ.get("NGROK_AUTHTOKEN")
    if not token:
        token = find_system_ngrok_token()
        if token:
            print("[*] AuthToken global detectado no sistema do seu computador.")

    if token:
        conf.get_default().auth_token = token
    else:
        print("[!] Nenhum AuthToken fornecido ou encontrado no sistema.")

    # 3. Domínio Estático Reservado
    domain = os.environ.get("NGROK_DOMAIN", DEFAULT_STATIC_DOMAIN)

    # 4. Conexão inteligente vinculando o domínio reservado
    try:
        # Verifica se já existe um túnel ativo para evitar reconexão desnecessária
        active_tunnels = ngrok.get_tunnels()
        for t in active_tunnels:
            if str(port) in t.config.get("addr", "") or (domain and domain in t.public_url):
                print("\n" + "=" * 60)
                print(" TUNEL NGROK JA ATIVO E VINCULADO!")
                print(f" URL Publica da Equipe: {t.public_url}")
                print("=" * 60 + "\n")
                return t.public_url

        # Tenta conectar explicitamente no seu domínio estático reservado
        if domain:
            try:
                public_url = ngrok.connect(port, domain=domain).public_url
            except Exception:
                # Fallback para túnel padrão sem domínio fixo caso use outra conta
                public_url = ngrok.connect(port).public_url
        else:
            public_url = ngrok.connect(port).public_url

        print("\n" + "=" * 60)
        print(" TUNEL NGROK ATIVO COM SUCESSO!")
        print(f" URL Publica da Equipe: {public_url}")
        print("=" * 60 + "\n")
        return public_url
    except Exception as e:
        # Tenta resetar instâncias presas e reconectar
        try:
            ngrok.kill()
            if domain:
                try:
                    public_url = ngrok.connect(port, domain=domain).public_url
                except Exception:
                    public_url = ngrok.connect(port).public_url
            else:
                public_url = ngrok.connect(port).public_url

            print("\n" + "=" * 60)
            print(" TUNEL NGROK RECONECTADO COM SUCESSO!")
            print(f" URL Publica da Equipe: {public_url}")
            print("=" * 60 + "\n")
            return public_url
        except Exception as err:
            print("\n" + "=" * 60)
            print(" [!] AVISO NGROK: Nao foi possivel abrir o tunel externo.")
            print(f" Detalhe: {err}")
            print(" A aplicacao continuara rodando LOCALMENTE em http://127.0.0.1:5000")
            print("=" * 60 + "\n")
            return None


def preparar_dados_teste() -> None:
    """
    Cria o dataset espelho de teste (pets_teste.json) na primeira execução:
    cópia fiel dos dados reais + membro de teste (ID 11, senha 'teste')
    para experimentar todas as mecânicas sem poluir os dados da equipe.
    """
    import copy
    import json

    from models import storage_json

    if not os.path.exists(storage_json.PETS_FILE):
        origem = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pets.json")
        shutil.copy2(origem, storage_json.PETS_FILE)

    with open(storage_json.PETS_FILE, "r", encoding="utf-8") as f:
        pets = json.load(f)

    ID_TESTE = 99
    if not any(p.get("id") == ID_TESTE for p in pets):
        base = copy.deepcopy(pets[0])
        base.update({
            "id": ID_TESTE,
            "nome_integrante": "Membro Teste",
            "pet_nome": "Cobaia 🧪",
            "pet_base": "🐹",
            "senha": "teste",
            "chocado": True,
            "vidas": 3,
            "comida_disponivel": 2,
            "xp": 0,
            "nivel": 1,
            "observacoes": [],
            "entregas": [],
            "conquistas_unicas": [],
            "grupo_id": None,
            "ordem_no_grupo": 999,
        })
        pets.append(base)
        storage_json.write_json(storage_json.PETS_FILE, pets)
        print("[🧪] Membro de teste criado: 'Cobaia' (senha: teste)")


def create_app() -> Flask:
    app = Flask(__name__)
    register_blueprints(app)

    # Cabeçalhos anti-cache em TODAS as respostas (antes ficavam no blueprint único)
    @app.after_request
    def _no_cache(response):
        return apply_no_cache_headers(response)

    # Cria pasta de uploads caso não exista (separada no modo de teste)
    base_dir = os.path.dirname(os.path.abspath(__file__))
    uploads_dir = os.path.join(base_dir, "uploads_teste" if MODO_TESTE else "uploads")
    os.makedirs(uploads_dir, exist_ok=True)
    app.config["UPLOAD_FOLDER"] = uploads_dir

    return app


if __name__ == "__main__":
    if MODO_TESTE:
        # ── Modo teste: sem ngrok, porta própria, dados espelhados ──
        preparar_dados_teste()
        app = create_app()
        from controllers.common import ADMIN_SECRET
        print("\n" + "=" * 60)
        print(" 🧪 MODO DE TESTE ISOLADO (dados reais intocados)")
        print("    Local:   http://127.0.0.1:5001")
        print(f"    Painel:  http://127.0.0.1:5001/{ADMIN_SECRET}")
        print("    Membro:  Cobaia — senha 'teste'")
        print("=" * 60 + "\n")
        app.run(debug=True, port=5001)
    else:
        # Solicita o token no terminal (processo pai) se não definido em ambiente
        if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
            if not os.environ.get("NGROK_AUTHTOKEN"):
                print("\n" + "=" * 60)
                print(" AUTENTICACAO NGROK")
                print(" Digite seu AuthToken (ou aperte ENTER para usar o do seu PC)")
                print("=" * 60)
                try:
                    user_token = input("AuthToken ngrok: ").strip()
                    if user_token:
                        os.environ["NGROK_AUTHTOKEN"] = user_token
                except (EOFError, KeyboardInterrupt):
                    pass

        app = create_app()

        # Inicia o túnel apenas no processo ativo do Flask
        if os.environ.get("WERKZEUG_RUN_MAIN") == "true" or not app.debug:
            setup_ngrok(5000)

        app.run(debug=True, port=5000)
