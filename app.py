from secrets import token_hex

from cachelib.file import FileSystemCache
from flask import (
    Flask,
    abort,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_session import Session
from flask_session.base import ServerSideSession, ServerSideSessionInterface
from werkzeug.security import check_password_hash, generate_password_hash

import db

app = Flask(__name__)
app.config.update(
    SECRET_KEY=token_hex(32),
    SESSION_TYPE="cachelib",
    SESSION_CACHELIB=FileSystemCache(app.instance_path + "/sessions"),
    SESSION_PERMANENT=False,
    SESSION_COOKIE_SAMESITE="Lax",
)
Session(app)
db.init_db()

max_id = 2**63 - 1


@app.before_request
def check_request():
    page = request.endpoint
    if page is None:
        return
    if page not in ("login", "register") and "user_id" not in session:
        if page in ("index", "note_page", "remove_note"):
            return redirect(url_for("login"))
        abort(401)
    api_like = page == "like_note" and not request.mimetype and not request.headers.get("Origin")
    if request.method == "POST" and not request.is_json and not api_like:
        token = session.get("token")
        if token is None or request.form.get("token") != token:
            abort(400)
    if (request.view_args or {}).get("note_id", 0) > max_id:
        abort(404)


@app.context_processor
def form_token():
    if "token" not in session:
        session["token"] = token_hex(16)
    return {"token": session["token"]}


def field(data, key):
    val = data.get(key) if isinstance(data, dict) else None
    return val if isinstance(val, str) else ""


def auth_error(msg, code, reg=False):
    if request.is_json:
        return jsonify(error=msg), code
    return render_template("login.html", reg=reg, error=msg), code


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("login.html", reg=True)
    data = request.get_json(silent=True) if request.is_json else request.form
    name = field(data, "username").strip()
    pw = field(data, "password")
    if not name or not pw.strip():
        return auth_error("Введи логин и пароль", 400, reg=True)
    if not db.add_user(name, generate_password_hash(pw)):
        return auth_error("Логин уже занят", 409, reg=True)
    if request.is_json:
        return jsonify(username=name), 201
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html", reg=False)
    data = request.get_json(silent=True) if request.is_json else request.form
    name = field(data, "username").strip()
    pw = field(data, "password")
    user = db.find_user(name)
    if user is None or not check_password_hash(user["password_hash"], pw):
        return auth_error("Неверный логин или пароль", 401)
    session.clear()
    session["user_id"] = user["id"]
    if isinstance(session, ServerSideSession) and isinstance(app.session_interface, ServerSideSessionInterface):
        app.session_interface.regenerate(session)
    if request.is_json:
        return jsonify(username=name)
    return redirect(url_for("index"))


@app.post("/logout")
def logout():
    session.clear()
    if request.is_json:
        return "", 204
    return redirect(url_for("login"))


@app.get("/")
def index(error=None):
    page = max(1, request.args.get("page", 1, type=int))
    offset = min((page - 1) * 10, max_id)
    notes = db.list_notes(session["user_id"], limit=11, offset=offset)
    return render_template("index.html", notes=notes[:10], page=page, more=len(notes) > 10, error=error)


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
    return jsonify(db.list_notes(session["user_id"], author, sort, order, limit, min(offset, max_id)))


@app.post("/notes")
def create_note():
    data = request.get_json(silent=True) if request.is_json else request.form
    author = field(data, "author").strip()
    txt = field(data, "text").strip()
    if not author or not txt:
        msg = "Нужны непустые author и text"
        if request.is_json:
            return jsonify(error=msg), 400
        return index(msg), 400
    note = db.add_note(author, txt, session["user_id"])
    if request.is_json:
        return jsonify(note), 201
    return redirect(url_for("index"))


@app.get("/notes/<int:note_id>")
def get_note(note_id):
    note = db.find_note(note_id, session["user_id"])
    if note is None:
        abort(404)
    return jsonify(note)


@app.route("/notes/<int:note_id>/edit", methods=["GET", "POST"])
def note_page(note_id):
    uid = session["user_id"]
    note = db.find_note(note_id, uid)
    if note is None:
        abort(404)
    if request.method == "GET":
        return render_template("note.html", note=note)
    author = request.form.get("author", "").strip()
    txt = request.form.get("text", "").strip()
    if not author or not txt:
        return render_template("note.html", note=note, error="Заполни имя и текст"), 400
    if db.update_note(note_id, uid, txt, author) is None:
        abort(404)
    return redirect(url_for("index"))


@app.route("/notes/<int:note_id>", methods=["PUT", "PATCH"])
def update_note(note_id):
    uid = session["user_id"]
    if db.find_note(note_id, uid) is None:
        abort(404)
    data = request.get_json(silent=True)
    txt = field(data, "text").strip()
    author = field(data, "author").strip()
    if request.method == "PATCH":
        if not isinstance(data, dict) or set(data) != {"text"} or not txt:
            return jsonify(error="нужен только непустой text"), 400
        note = db.update_note(note_id, uid, txt)
    else:
        if not author or not txt:
            return jsonify(error="нужны непустые author и text"), 400
        note = db.update_note(note_id, uid, txt, author)
    if note is None:
        abort(404)
    return jsonify(note)


@app.post("/notes/<int:note_id>/like")
def like_note(note_id):
    note = db.like_note(note_id, session["user_id"])
    if note is None:
        abort(404)
    if not request.form:
        return jsonify(note)
    return redirect(url_for("note_page", note_id=note_id))


@app.get("/authors")
def authors():
    return jsonify(db.list_authors(session["user_id"]))


@app.delete("/notes")
def delete_author():
    author = request.args.get("author", "").strip()
    if not author:
        return jsonify(error="нужен author"), 400
    return jsonify(deleted=db.delete_author(author, session["user_id"]))


@app.delete("/notes/<int:note_id>")
def delete_note(note_id):
    if not db.delete_note(note_id, session["user_id"]):
        abort(404)
    return "", 204


@app.post("/notes/<int:note_id>/delete")
def remove_note(note_id):
    if not db.delete_note(note_id, session["user_id"]):
        abort(404)
    return redirect(url_for("index"))


@app.errorhandler(401)
def unauthorized(error):
    return jsonify(error="сначала войди"), 401


@app.errorhandler(404)
def not_found(error):
    return jsonify(error="not found"), 404


@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify(error="method not allowed"), 405


if __name__ == "__main__":
    app.run()
