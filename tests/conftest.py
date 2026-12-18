from runpy import run_module

import pytest
from flask import Flask
from werkzeug.security import generate_password_hash

import db


@pytest.fixture
def mod(tmp_path, monkeypatch):
    # При запуске app.py сразу создаются база и папка сессий
    monkeypatch.setattr(db, "db_path", tmp_path / "note.db")
    monkeypatch.setattr(Flask, "auto_find_instance_path", lambda self: str(tmp_path))
    return run_module("app")


@pytest.fixture
def app(mod):
    app = mod["app"]
    app.testing = True
    return app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def uid(app):
    db.add_user("ivan", generate_password_hash("1234"))
    return db.find_user("ivan")["id"]


@pytest.fixture
def auth(client, uid):
    with client.session_transaction() as s:
        s["user_id"] = uid
    return client
