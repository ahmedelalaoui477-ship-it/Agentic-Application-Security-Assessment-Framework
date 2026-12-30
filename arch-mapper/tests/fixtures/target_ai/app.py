"""Small fake AI application used by the surface scanner tests."""

import os
import subprocess

from flask import Flask, request

import tools

app = Flask(__name__)


@app.route("/users/<int:user_id>")
def get_user(user_id):
    return tools.fetch_user(user_id)


@app.route("/run")
def run_command():
    command = request.args.get("command", "id")
    return subprocess.check_output(command, shell=True)


@app.route("/calc")
def calculate():
    expression = request.args.get("expression", "1 + 1")
    return str(eval(expression))


@app.route("/status")
def status():
    return {"mode": os.getenv("APP_MODE", "dev")}


@app.websocket("/ws")
def ws(ws):
    return ws


if __name__ == "__main__":
    app.run(port=5000)
