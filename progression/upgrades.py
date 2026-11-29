from __future__ import annotations

from dataclasses import dataclass

from game.player import Player
from progression.currency import CurrencyManager


@dataclass(frozen=True)
class ShopOffer:
    upgrade_id: str
    name: str
    description: str
    cost: int
    level: int
    max_level: int


class UpgradeManager:
    """Ассортимент улучшений для магазина между уровнями."""

    CATALOG = (
        {
            "id": "speed",
            "name": "Турбо-ботинки",
            "desc": "+12% к скорости движения",
            "stat": "speed_multiplier",
            "step": 0.12,
            "base_cost": 120,
            "cost_step": 60,
            "max_level": 6,
        },
        {
            "id": "magnet",
            "name": "Магнитное поле",
            "desc": "+1 клетка радиуса сбора точек",
            "stat": "magnet_radius",
            "step": 1,
            "base_cost": 150,
            "cost_step": 80,
            "max_level": 5,
        },
        {
            "id": "power",
            "name": "Конденсатор энергии",
            "desc": "+1.5 сек к длительности бонусов",
            "stat": "power_duration",
            "step": 1.5,
            "base_cost": 130,
            "cost_step": 65,
            "max_level": 6,
        },
        {
            "id": "greed",
            "name": "Золотой множитель",
            "desc": "+15% к получаемым очкам",
            "stat": "points_multiplier",
            "step": 0.15,
            "base_cost": 160,
            "cost_step": 85,
            "max_level": 6,
        },
        {
            "id": "shield",
            "name": "Энергощит",
            "desc": "+1 заряд защиты от призрака",
            "stat": "shield_charges",
            "step": 1,
            "base_cost": 180,
            "cost_step": 70,
            "max_level": 5,
        },
        {
            "id": "freeze",
            "name": "Криозаряд [E]",
            "desc": "+1 заморозка всех призраков",
            "stat": "freeze_bombs",
            "step": 1,
            "base_cost": 170,
            "cost_step": 70,
            "max_level": 5,
        },
        {
            "id": "heart",
            "name": "Доп. жизнь",
            "desc": "+1 макс. жизнь и лечение",
            "stat": "extra_life",
            "step": 1,
            "base_cost": 220,
            "cost_step": 110,
            "max_level": 4,
        },
    )

    def __init__(self) -> None:
        self.levels: dict[str, int] = {}
        self.reset_run()

    def reset_run(self) -> None:
        self.levels = {item["id"]: 0 for item in self.CATALOG}

    def get_shop_offers(self, level_number: int) -> list[ShopOffer]:
        offers: list[ShopOffer] = []
        scale = 1.0 + max(0, level_number - 1) * 0.08
        for item in self.CATALOG:
            uid = item["id"]
            lvl = self.levels.get(uid, 0)
            cost = round((item["base_cost"] + lvl * item["cost_step"]) * scale)
            offers.append(
                ShopOffer(
                    upgrade_id=uid,
                    name=item["name"],
                    description=item["desc"],
                    cost=cost,
                    level=lvl,
                    max_level=item["max_level"],
                )
            )
        return offers

    def buy(self, upgrade_id: str, level_number: int, currency: CurrencyManager, player: Player) -> bool:
        item = next((entry for entry in self.CATALOG if entry["id"] == upgrade_id), None)
        if item is None:
            return False
        lvl = self.levels.get(upgrade_id, 0)
        if lvl >= item["max_level"]:
            return False
        offer = next((o for o in self.get_shop_offers(level_number) if o.upgrade_id == upgrade_id), None)
        if offer is None or not currency.can_afford(offer.cost):
            return False
        if not player.apply_upgrade(item["stat"], item["step"]):
            return False
        currency.spend(offer.cost)
        self.levels[upgrade_id] = lvl + 1
        return True
