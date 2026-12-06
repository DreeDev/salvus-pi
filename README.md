# 🐾 Salvus P.I Pets de Produtividade

Sistema de gestão gamificada feita para equipe do Projeto Integrador do meu curso técnico. Cada integrante possui um pet virtual que evolui conforme entregas aprovadas, tarefas concluídas, conquistas e vidas, com mural público atualizado em tempo real e painel administrativo dedicado.

## ✨ O que o projeto faz

- **Pets & Gamificação:** XP, níveis (1 a 10), selos de patente, conquistas únicas, vidas (máx. 5) e Salvus Score.
- **Mural em Tempo Real:** polling automático (`/api/version`), humor dinâmico por hora, carinho, alimentação por ração e envio de documentos (`.md` / `.docx`).
- **Grupos e Tarefas:** organização de equipes via Kanban drag-and-drop com líder de grupo, tarefas vinculadas a entregas e validação pelo admin.
- **Painel Admin Desktop:** janela nativa via `pywebview` protegida por segredo de rota.
- **Modo Teste Isolado:** execução na porta `5001` sem túnel externo (`--teste`).

## 🛠️ Stack

- **Backend:** Python 3.10+ · Flask 3 (MVC)
- **Frontend:** HTML5 (Jinja2), CSS3 responsivo e JavaScript puro
- **Dados:** JSON local com escrita atômica
- **Extras:** `pywebview` (painel desktop) e `pyngrok` (túnel opcional)

## 📁 Estrutura (Arquitetura MVC)

```text
salvus-pi/
├── app.py                     # Ponto de entrada (Flask + modo teste + ngrok)
├── admin_desktop.py           # Painel admin desktop (pywebview)
├── requirements.txt           # Dependências do projeto
├── iniciar.bat                # Inicia servidor e túnel
├── abrir_admin.bat            # Abre painel admin nativo
├── abrir_modo_teste.bat       # Inicia modo teste isolado
├── controllers/               # Camada Controller (Blueprints)
│   ├── admin_controller.py
│   ├── api_controller.py
│   ├── common.py
│   └── mural_controller.py
├── models/                    # Camada Model (regras e persistência JSON)
│   ├── gamification.py
│   ├── group_model.py
│   ├── pet_model.py
│   ├── storage_json.py
│   └── task_model.py
├── templates/                 # Camada View (Jinja2)
│   ├── base.html
│   ├── index.html
│   └── admin.html
├── static/                    # Assets estáticos (CSS, JS e imagens)
│   ├── css/
│   ├── js/
│   └── imagens/selos/
└── docs/                      # Documentação estendida
```

## 🚀 Como executar

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py --teste
```

> No Windows, também é possível iniciar direto por `iniciar.bat`, `abrir_admin.bat` ou `abrir_modo_teste.bat`.

## 📄 Licença

[MIT](LICENSE) · Histórico de versões em [CHANGELOG.md](CHANGELOG.md)
