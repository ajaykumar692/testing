# Personal Expense Tracker API

A REST backend for tracking daily expenses, built with Flask and SQLite (Python's built-in `sqlite3` module).

## Project Structure

```
├── app/
│   ├── routes/expense_routes.py     HTTP endpoints (Flask blueprint)
│   ├── services/expense_service.py  Business logic and parameterized SQL
│   ├── database/connection.py       SQLite connection helpers and schema
│   ├── models/expense.py            Expense data model
│   ├── utils/validators.py          Input validation
│   └── main.py                      Application factory and entry point
├── tests/test_expenses.py
├── requirements.txt
└── README.md
```

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Running

From the project root:

```powershell
python -m app.main
```

The server listens on `http://127.0.0.1:5000`. The database file defaults to `expenses.db` in the working directory. Override it with the `EXPENSE_DB_PATH` environment variable:

```powershell
$env:EXPENSE_DB_PATH = "C:\data\expenses.db"
python -m app.main
```

## Running Tests

```powershell
python -m pytest tests/test_expenses.py
```

## Expense Fields

| Field       | Type   | Required | Rules                                   |
|-------------|--------|----------|-----------------------------------------|
| title       | string | yes      | non-empty, max 200 characters           |
| amount      | number | yes      | positive, finite                        |
| category    | string | yes      | non-empty, max 100 characters           |
| date        | string | yes      | `YYYY-MM-DD`                            |
| description | string | no       | max 1000 characters, defaults to `""`   |

## Endpoints

| Method         | Path                                             | Description                                  |
|----------------|--------------------------------------------------|----------------------------------------------|
| POST           | `/api/expenses`                                  | Create an expense (201)                      |
| GET            | `/api/expenses`                                  | List all expenses                            |
| GET            | `/api/expenses/<id>`                             | Get one expense (404 if missing)             |
| PUT / PATCH    | `/api/expenses/<id>`                             | Update any subset of fields (404 if missing) |
| DELETE         | `/api/expenses/<id>`                             | Delete an expense (404 if missing)           |
| GET            | `/api/expenses/search?title=<text>`              | Case-insensitive title search                |
| GET            | `/api/expenses/category/<category>`              | Filter by category (case-insensitive)        |
| GET            | `/api/expenses/date-range?start_date=&end_date=` | Filter by inclusive date range (both required) |
| GET            | `/api/expenses/total`                            | Total amount; optional `category`, `start_date`, `end_date` |
| GET            | `/api/expenses/summary`                          | Per-category count and totals; optional date range |
| GET            | `/health`                                        | Health check                                 |

### Example

```bash
curl -X POST http://127.0.0.1:5000/api/expenses \
  -H "Content-Type: application/json" \
  -d '{"title": "Coffee", "amount": 4.5, "category": "Food", "date": "2026-03-10", "description": "Morning latte"}'
```

### Error Responses

- `400 Bad Request` with `{"error": "Validation failed", "details": {...}}` for invalid or missing fields, malformed JSON, or invalid query parameters.
- `404 Not Found` with `{"error": "..."}` for unknown expense IDs or routes.
- `405 Method Not Allowed` for unsupported methods.
