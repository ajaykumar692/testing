from dataclasses import asdict, dataclass


@dataclass
class Expense:
    """Represents a single stored expense record."""

    id: int
    title: str
    amount: float
    category: str
    date: str
    description: str
    created_at: str
    updated_at: str

    @classmethod
    def from_row(cls, row):
        return cls(
            id=row["id"],
            title=row["title"],
            amount=row["amount"],
            category=row["category"],
            date=row["date"],
            description=row["description"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def to_dict(self):
        return asdict(self)
