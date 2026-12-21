import store
from flask import Flask, request

app = Flask(__name__)


@app.get("/health")
def health():
    return {"ready": True}, 200


@app.get("/items")
def listing():
    return store.listing()


@app.get("/items/<int:item>")
def detail(item):
    return store.detail(item)


@app.post("/items")
def create():
    return store.create(request.get_json())


@app.put("/items/<int:item>")
def update(item):
    return store.update(item, request.get_json())


@app.post("/items/<int:item>/reserve")
def reserve(item):
    return store.reserve(item, request.get_json())


@app.delete("/items/<int:item>")
def remove(item):
    return store.remove(item)


@app.get("/stock")
def stock():
    return store.stock()
