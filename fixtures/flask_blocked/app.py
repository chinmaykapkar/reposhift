from flask import Flask
from helpers import greeting

app = Flask(__name__)


@app.get("/welcome")
def welcome():
    return greeting()


@app.route("/profile", methods=["GET", "POST"])
def profile():
    return {"name": "Ada"}
