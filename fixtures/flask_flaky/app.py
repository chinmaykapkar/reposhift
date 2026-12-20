from uuid import uuid4

from flask import Flask

app = Flask(__name__)


@app.get("/nonce")
def nonce():
    return {"nonce": str(uuid4())}
