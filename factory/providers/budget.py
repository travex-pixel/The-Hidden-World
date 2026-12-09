"""Durable reservations. A failed call keeps its reservation until reconciled."""

import sqlite3
import uuid
from datetime import datetime, timezone
from decimal import Decimal


def micros(amount):
    value = Decimal(str(amount)) * 1_000_000
    if not value.is_finite() or value < 0 or value != value.to_integral_value():
        raise ValueError("Cost must be a non-negative whole number of microdollars")
    return int(value)


class Ledger:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with sqlite3.connect(path) as db:
            db.execute(
                "create table if not exists calls(id text primary key, provider text, run text, month text, reserved integer, actual integer)"
            )

    def reserve(self, name, run, maximum, config):
        if not config["enabled"]:
            raise ValueError(f"{name} is disabled")
        month = datetime.now(timezone.utc).strftime("%Y-%m")
        charge = micros(maximum)
        with sqlite3.connect(self.path) as db:
            db.execute("begin immediate")
            for column, key, cap in (
                ("run", run, "run_budget"),
                ("month", month, "monthly_budget"),
            ):
                (used,) = db.execute(
                    f"select coalesce(sum(coalesce(actual,reserved)),0) from calls where provider=? and {column}=?",
                    (name, key),
                ).fetchone()
                if used + charge > micros(config[cap]):
                    raise ValueError(f"{name}: {cap} exceeded")
            token = uuid.uuid4().hex
            db.execute(
                "insert into calls values(?,?,?,?,?,null)",
                (token, name, run, month, charge),
            )
        return token

    def settle(self, token, actual):
        cost = micros(actual)
        with sqlite3.connect(self.path) as db:
            if (
                db.execute(
                    "update calls set actual=? where id=? and actual is null and reserved>=?",
                    (cost, token, cost),
                ).rowcount
                != 1
            ):
                raise ValueError(
                    "Provider violated its reserved maximum or call already settled"
                )
