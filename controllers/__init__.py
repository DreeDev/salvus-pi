"""
Pacote de controllers.
Registro central dos Blueprints Flask.
"""


def register_blueprints(app) -> None:
    from .admin_controller import admin_bp
    from .api_controller import api_bp
    from .mural_controller import mural_bp

    app.register_blueprint(mural_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)
