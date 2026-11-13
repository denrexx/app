import itertools
import json
from pathlib import Path
from flask import Flask, jsonify, request, abort

app = Flask(__name__)

file = Path(__file__).with_name("notes.json")
notes = json.loads(file.read_text(encoding="utf-8")) if file.exists() else []
note_ids = itertools.count(max((n["id"] for n in notes), default=0) + 1)

def save():
    file.write_text(json.dumps(notes, ensure_ascii=False, indent=2), encoding="utf-8")

def find_note(note_id):
    return next((n for n in notes if n["id"] == note_id), None)

@app.get("/")
def index():
    return "<h1>Гостевая книга</h1>"

@app.get("/notes")
def list_notes():
    try:
        limit = int(request.args.get("limit", 10))
        offset = int(request.args.get("offset", 0))
    except ValueError:
        return jsonify(error="limit и offset должны быть числами"), 400
    if not 1 <= limit <= 100 or offset < 0:
        return jsonify(error="limit от 1 до 100, offset от 0"), 400
    sort = request.args.get("sort", "id")
    order = request.args.get("order", "asc")
    if sort not in ("id", "likes") or order not in ("asc", "desc"):
        return jsonify(error="неверная сортировка"), 400
    author = request.args.get("author")
    res = [n for n in notes if author is None or n["author"] == author]
    res = sorted(res, key=lambda n: n[sort], reverse=order == "desc")
    return jsonify(res[offset:offset + limit])

@app.post("/notes")
def create_note():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("text"), str) or not data["text"].strip():
        return jsonify(error="field 'text' (non-empty string) is required"), 400
    if not isinstance(data.get("author"), str) or not data["author"].strip():
        return jsonify(error="нужен непустой author"), 400
    note = {"id": next(note_ids), "author": data["author"].strip(), "text": data["text"].strip(), "likes": 0}
    notes.append(note)
    save()
    return jsonify(note), 201

@app.put("/notes/<int:note_id>")
def update_note(note_id):
    note = find_note(note_id)
    if note is None:
        abort(404)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="нужны author и text"), 400
    for k in ("author", "text"):
        if not isinstance(data.get(k), str) or not data[k].strip():
            return jsonify(error="нужны непустые author и text"), 400
    note["author"] = data["author"].strip()
    note["text"] = data["text"].strip()
    save()
    return jsonify(note)

@app.patch("/notes/<int:note_id>")
def edit_note(note_id):
    note = find_note(note_id)
    if note is None:
        abort(404)
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or set(data) != {"text"}:
        return jsonify(error="можно передать только text"), 400
    if not isinstance(data["text"], str) or not data["text"].strip():
        return jsonify(error="нужен непустой text"), 400
    note["text"] = data["text"].strip()
    save()
    return jsonify(note)

@app.post("/notes/<int:note_id>/like")
def like_note(note_id):
    note = find_note(note_id)
    if note is None:
        abort(404)
    note["likes"] += 1
    save()
    return jsonify(note)

@app.get("/authors")
def authors():
    res = {}
    for n in notes:
        a = n["author"]
        if a not in res:
            res[a] = {"author": a, "notes": 0, "likes": 0}
        res[a]["notes"] += 1
        res[a]["likes"] += n["likes"]
    return jsonify([res[a] for a in sorted(res)])

@app.delete("/notes")
def delete_author():
    author = request.args.get("author")
    if author is None or not author.strip():
        return jsonify(error="нужен author"), 400
    count = len(notes)
    notes[:] = [n for n in notes if n["author"] != author]
    count -= len(notes)
    save()
    return jsonify(deleted=count)

@app.get("/notes/<int:note_id>")
def get_note(note_id):
    note = find_note(note_id)
    if note is None:
        abort(404)
    return jsonify(note)

@app.delete("/notes/<int:note_id>")
def delete_note(note_id):
    note = find_note(note_id)
    if note is None:
        abort(404)
    notes.remove(note)
    save()
    return "", 204

@app.errorhandler(404)
def not_found(error):
    return jsonify(error="not found"), 404

@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify(error="method not allowed"), 405

if __name__ == "__main__":
    app.run(debug=True)
