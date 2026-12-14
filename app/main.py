import os

from flask import Flask, jsonify

from app.database.connection import DEFAULT_DB_PATH, init_db
from app.routes.expense_routes import expense_bp


def create_app(db_path=None):
    """Application factory. Uses EXPENSE_DB_PATH or the default database file when db_path is not given."""
    app = Flask(__name__)
    app.config["DATABASE"] = (
        db_path or os.environ.get("EXPENSE_DB_PATH") or DEFAULT_DB_PATH
    )
    init_db(app.config["DATABASE"])

    app.register_blueprint(expense_bp)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"}), 200

    @app.errorhandler(404)
    def handle_404(_exc):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(405)
    def handle_405(_exc):
        return jsonify({"error": "Method not allowed"}), 405

    @app.errorhandler(500)
    def handle_500(_exc):
        return jsonify({"error": "Internal server error"}), 500

    return app


if __name__ == "__main__":
    create_app().run(debug=False)
