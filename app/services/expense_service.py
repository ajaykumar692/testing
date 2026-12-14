from app.database.connection import db_cursor
from app.models.expense import Expense

UPDATABLE_COLUMNS = frozenset({"title", "amount", "category", "date", "description"})


class NotFoundError(Exception):
    """Raised when a requested expense does not exist."""


def _escape_like(value):
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _build_filters(title=None, category=None, start_date=None, end_date=None):
    """Build a parameterized WHERE clause from the supplied optional filters."""
    clauses = []
    params = []
    if title is not None:
        clauses.append("title LIKE ? ESCAPE '\\'")
        params.append(f"%{_escape_like(title)}%")
    if category is not None:
        clauses.append("category = ? COLLATE NOCASE")
        params.append(category)
    if start_date is not None:
        clauses.append("date >= ?")
        params.append(start_date)
    if end_date is not None:
        clauses.append("date <= ?")
        params.append(end_date)

    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    return where, params


class ExpenseService:
    """Business logic and data access for expenses."""

    def __init__(self, db_path):
        self.db_path = db_path

    def create_expense(self, data):
        with db_cursor(self.db_path) as conn:
            cursor = conn.execute(
                "INSERT INTO expenses (title, amount, category, date, description) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    data["title"],
                    data["amount"],
                    data["category"],
                    data["date"],
                    data.get("description", ""),
                ),
            )
            expense_id = cursor.lastrowid
        return self.get_expense(expense_id)

    def get_expense(self, expense_id):
        with db_cursor(self.db_path) as conn:
            row = conn.execute(
                "SELECT * FROM expenses WHERE id = ?", (expense_id,)
            ).fetchone()
        if row is None:
            raise NotFoundError(f"Expense with id {expense_id} not found")
        return Expense.from_row(row)

    def get_all_expenses(self):
        return self._query_expenses()

    def update_expense(self, expense_id, fields):
        columns = [column for column in fields if column in UPDATABLE_COLUMNS]
        if not columns:
            raise ValueError("No updatable fields provided")

        assignments = ", ".join(f"{column} = ?" for column in columns)
        sql = (
            f"UPDATE expenses SET {assignments}, updated_at = datetime('now') "
            "WHERE id = ?"
        )
        params = [fields[column] for column in columns] + [expense_id]

        with db_cursor(self.db_path) as conn:
            cursor = conn.execute(sql, params)
            if cursor.rowcount == 0:
                raise NotFoundError(f"Expense with id {expense_id} not found")
        return self.get_expense(expense_id)

    def delete_expense(self, expense_id):
        with db_cursor(self.db_path) as conn:
            cursor = conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
            if cursor.rowcount == 0:
                raise NotFoundError(f"Expense with id {expense_id} not found")

    def search_by_title(self, title):
        return self._query_expenses(title=title)

    def filter_by_category(self, category):
        return self._query_expenses(category=category)

    def filter_by_date_range(self, start_date, end_date):
        return self._query_expenses(start_date=start_date, end_date=end_date)

    def total_expenses(self, category=None, start_date=None, end_date=None):
        where, params = _build_filters(
            category=category, start_date=start_date, end_date=end_date
        )
        sql = f"SELECT COALESCE(SUM(amount), 0) AS total FROM expenses{where}"
        with db_cursor(self.db_path) as conn:
            row = conn.execute(sql, params).fetchone()
        return round(float(row["total"]), 2)

    def category_summary(self, start_date=None, end_date=None):
        where, params = _build_filters(start_date=start_date, end_date=end_date)
        sql = (
            "SELECT category, COUNT(*) AS expense_count, "
            "COALESCE(SUM(amount), 0) AS total_amount "
            f"FROM expenses{where} "
            "GROUP BY category ORDER BY total_amount DESC, category ASC"
        )
        with db_cursor(self.db_path) as conn:
            rows = conn.execute(sql, params).fetchall()
        return [
            {
                "category": row["category"],
                "expense_count": row["expense_count"],
                "total_amount": round(float(row["total_amount"]), 2),
            }
            for row in rows
        ]

    def _query_expenses(self, **filters):
        where, params = _build_filters(**filters)
        sql = f"SELECT * FROM expenses{where} ORDER BY date DESC, id DESC"
        with db_cursor(self.db_path) as conn:
            rows = conn.execute(sql, params).fetchall()
        return [Expense.from_row(row) for row in rows]
