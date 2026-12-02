from flask import Flask
from app.config import Config
from app.extensions import db, login_manager


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)

    from app.auth.routes import auth
    from app.dashboard.routes import dashboard
    from app.energy.routes import energy

    app.register_blueprint(auth)
    app.register_blueprint(dashboard)
    app.register_blueprint(energy)
    from app.monitoring import register_metrics
    register_metrics(app)

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.route("/health")
    def health():
        return {"status": "healthy"}, 200

    return app
