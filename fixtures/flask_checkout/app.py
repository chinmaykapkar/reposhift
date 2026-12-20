from flask import Flask

app = Flask(__name__)


@app.get("/checkout/<int:cart_id>")
def checkout(cart_id):
    lines = [{"item": "Notebook", "quantity": 2, "unit_price": 15}]
    subtotal = sum(line["quantity"] * line["unit_price"] for line in lines)
    discount = 5 if subtotal >= 30 else 0
    shipping = 4
    quote = {
        "cart_id": cart_id,
        "currency": "USD",
        "lines": lines,
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "total": subtotal - discount + shipping,
    }
    return quote, 200


@app.get("/shipping")
def shipping_options():
    return {"standard": 4, "currency": "USD"}
