import os
import webview
import sys

ADMIN_SECRET = os.environ.get("ADMIN_SECRET", "painel-admin-demo")
ADMIN_URL = f"http://127.0.0.1:5000/{ADMIN_SECRET}"

if __name__ == '__main__':
    # Cria uma janela que carrega o painel de administração local.
    # Isso esconde a barra de endereços, histórico e não deixa rastros visíveis.
    webview.create_window(
        title='🔒 Painel Secreto de Administração',
        url=ADMIN_URL,
        width=1200,
        height=800,
        resizable=True,
        text_select=True,
        confirm_close=False
    )
    webview.start()
