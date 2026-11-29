from __future__ import annotations


class CurrencyManager:
    """Управляет очками (валютой) игрока в рамках одного забега."""

    def __init__(self) -> None:
        self.balance = 0
        self.net_score = 0

    def reset_run(self) -> None:
        self.balance = 0
        self.net_score = 0

    def add_points(self, amount: int) -> None:
        value = max(0, int(amount))
        self.balance += value
        self.net_score += value

    def can_afford(self, cost: int) -> bool:
        return self.balance >= max(0, int(cost))

    def spend(self, cost: int) -> bool:
        price = max(0, int(cost))
        if not self.can_afford(price):
            return False
        self.balance -= price
        return True
