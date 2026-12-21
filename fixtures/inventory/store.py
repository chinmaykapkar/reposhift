"""Synthetic stock ledger. Each sandbox gets an empty SQLite database."""

import sqlite3

db = sqlite3.connect("/tmp/stock.db", isolation_level=None, check_same_thread=False)
db.execute("CREATE TABLE items(id INTEGER PRIMARY KEY, qty INTEGER NOT NULL)")
missing = {"error": "unknown item"}, 404
invalid = {"error": "invalid quantity"}, 400


def quantity(data):
    value = data.get("qty") if isinstance(data, dict) else None
    return value if type(value) is int and 0 <= value <= 1000 else None


def listing():
    return {
        "items": [row[0] for row in db.execute("SELECT id FROM items ORDER BY id")]
    }, 200


def detail(item):
    row = db.execute("SELECT qty FROM items WHERE id=?", (item,)).fetchone()
    return ({"id": item, "qty": row[0]}, 200) if row else missing


def create(data):
    qty = quantity(data)
    if qty is None:
        return invalid
    item = db.execute("INSERT INTO items(qty) VALUES (?)", (qty,)).lastrowid
    return {"id": item, "qty": qty}, 201


def update(item, data):
    qty = quantity(data)
    if qty is None:
        return invalid
    db.execute("UPDATE items SET qty=? WHERE id=?", (qty, item))
    return detail(item)


def reserve(item, data):
    qty = quantity(data)
    if not qty:
        return invalid
    changed = db.execute(
        "UPDATE items SET qty=qty-? WHERE id=? AND qty>=?", (qty, item, qty)
    )
    if not changed.rowcount and detail(item)[1] == 200:
        return {"error": "insufficient stock"}, 409
    return detail(item)


def remove(item):
    deleted = db.execute("DELETE FROM items WHERE id=?", (item,))
    return ({"deleted": item}, 200) if deleted.rowcount else missing


def stock():
    return {
        "units": db.execute("SELECT COALESCE(SUM(qty),0) FROM items").fetchone()[0]
    }, 200
