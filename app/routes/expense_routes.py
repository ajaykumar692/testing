from flask import Blueprint, current_app, jsonify, request

from app.services.expense_service import ExpenseService, NotFoundError
from app.utils.validators import (
    ValidationError,
    validate_category_name,
    validate_date_range,
    validate_expense_payload,
    validate_title_query,
)

expense_bp = Blueprint("expenses", __name__, url_prefix="/api/expenses")


def _service():
    return ExpenseService(current_app.config["DATABASE"])


def _json_body():
    data = request.get_json(silent=True)
    if data is None:
        raise ValidationError({"body": "Request body must be valid JSON"})
    return data


def _list_response(expenses):
    items = [expense.to_dict() for expense in expenses]
    return jsonify({"count": len(items), "expenses": items}), 200


@expense_bp.errorhandler(ValidationError)
def handle_validation_error(exc):
    return jsonify({"error": "Validation failed", "details": exc.errors}), 400


@expense_bp.errorhandler(NotFoundError)
def handle_not_found(exc):
    return jsonify({"error": str(exc)}), 404


@expense_bp.post("")
def create_expense():
    data = validate_expense_payload(_json_body())
    expense = _service().create_expense(data)
    return jsonify(expense.to_dict()), 201


@expense_bp.get("")
def list_expenses():
    return _list_response(_service().get_all_expenses())


@expense_bp.get("/search")
def search_expenses():
    title = validate_title_query(request.args.get("title"))
    return _list_response(_service().search_by_title(title))


@expense_bp.get("/category/<string:category>")
def filter_expenses_by_category(category):
    category = validate_category_name(category)
    return _list_response(_service().filter_by_category(category))


@expense_bp.get("/date-range")
def filter_expenses_by_date_range():
    start_date, end_date = validate_date_range(
        request.args.get("start_date"), request.args.get("end_date"), required=True
    )
    return _list_response(_service().filter_by_date_range(start_date, end_date))


@expense_bp.get("/total")
def total_expenses():
    category = request.args.get("category")
    if category is not None:
        category = validate_category_name(category)
    start_date, end_date = validate_date_range(
        request.args.get("start_date"), request.args.get("end_date")
    )
    total = _service().total_expenses(
        category=category, start_date=start_date, end_date=end_date
    )
    return jsonify({"total": total}), 200


@expense_bp.get("/summary")
def category_summary():
    start_date, end_date = validate_date_range(
        request.args.get("start_date"), request.args.get("end_date")
    )
    categories = _service().category_summary(start_date=start_date, end_date=end_date)
    grand_total = round(sum(item["total_amount"] for item in categories), 2)
    return jsonify({"grand_total": grand_total, "categories": categories}), 200


@expense_bp.get("/<int:expense_id>")
def get_expense(expense_id):
    expense = _service().get_expense(expense_id)
    return jsonify(expense.to_dict()), 200


@expense_bp.route("/<int:expense_id>", methods=["PUT", "PATCH"])
def update_expense(expense_id):
    data = validate_expense_payload(_json_body(), partial=True)
    expense = _service().update_expense(expense_id, data)
    return jsonify(expense.to_dict()), 200


@expense_bp.delete("/<int:expense_id>")
def delete_expense(expense_id):
    _service().delete_expense(expense_id)
    return jsonify({"message": "Expense deleted", "id": expense_id}), 200
