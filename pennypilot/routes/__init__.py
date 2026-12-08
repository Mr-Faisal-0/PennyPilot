"""Flask API blueprints for PennyPilot."""

from pennypilot.routes.analytics import analytics_bp
from pennypilot.routes.auth import auth_bp
from pennypilot.routes.budgets import budgets_bp
from pennypilot.routes.dsa_routes import dsa_bp
from pennypilot.routes.notifications import notifications_bp
from pennypilot.routes.transactions import transactions_bp

ALL_BLUEPRINTS = (
    auth_bp,
    transactions_bp,
    analytics_bp,
    budgets_bp,
    notifications_bp,
    dsa_bp,
)

__all__ = ["ALL_BLUEPRINTS"]
