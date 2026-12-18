import db


def test_login(client, uid):
    res = client.post("/login", json={"username": "ivan", "password": "1234"})
    assert res.status_code == 200
    assert res.json["username"] == "ivan"
    assert client.get("/notes").status_code == 200


def test_bad_pw(client, uid):
    res = client.post("/login", json={"username": "ivan", "password": "123"})
    assert res.status_code == 401
    assert res.json["error"] == "Неверный логин или пароль"
    assert client.get("/notes").status_code == 401


def test_guest(client):
    res = client.get("/notes")
    assert res.status_code == 401
    assert res.json["error"] == "сначала войди"


def test_get_note(auth, uid):
    note = db.add_note("Иван", "Хлеб", uid)
    res = auth.get(f"/notes/{note['id']}")
    assert res.status_code == 200
    assert res.json == note


def test_no_note(auth):
    res = auth.get("/notes/999")
    assert res.status_code == 404
    assert res.json["error"] == "not found"


def test_add_note(auth, uid):
    res = auth.post("/notes", json={"author": "Аня", "text": "  Привет  "})
    assert res.status_code == 201
    row = db.find_note(res.json["id"], uid)
    assert row["author"] == "Аня"
    assert row["text"] == "Привет"


def test_bad_note(auth, uid):
    res = auth.post("/notes", json={"author": "Иван", "text": " "})
    assert res.status_code == 400
    assert res.json["error"] == "Нужны непустые author и text"
    assert db.list_notes(uid) == []


def test_del_other_note(auth):
    db.add_user("anna", "hash")
    aid = db.find_user("anna")["id"]
    note = db.add_note("Аня", "Хлеб", aid)
    res = auth.delete(f"/notes/{note['id']}")
    assert res.status_code == 404
    assert db.find_note(note["id"], aid) == note
