import sqlite3

db_path = __file__.rsplit("/", 1)[0] + "/note.db"

notes_sql = """
    select notes.id, authors.name as author, notes.text, notes.likes
    from notes join authors on notes.author_id = authors.id
"""


def connect():
    db = sqlite3.connect(db_path)
    db.row_factory = sqlite3.Row
    db.execute("pragma foreign_keys = on")
    return db


def init_db():
    db = connect()
    try:
        db.executescript("""
            create table if not exists authors (
                id integer primary key,
                name text not null unique
            );

            create table if not exists users (
                id integer primary key,
                username text not null unique,
                password_hash text not null
            );

            create table if not exists notes (
                id integer primary key,
                author_id integer not null references authors(id),
                user_id integer not null references users(id),
                text text not null,
                likes integer not null default 0
            );
        """)
    finally:
        db.close()


def add_user(username, password_hash):
    db = connect()
    try:
        c = db.execute(
            "insert into users (username, password_hash) values (?, ?) on conflict(username) do nothing",
            (username, password_hash),
        )
        db.commit()
        return c.rowcount == 1
    finally:
        db.close()


def find_user(username):
    db = connect()
    try:
        row = db.execute(
            "select * from users where username = ?", (username,)
        ).fetchone()
        return dict(row) if row is not None else None
    finally:
        db.close()


def get_author_id(db, author):
    db.execute(
        "insert into authors (name) values (?) on conflict(name) do nothing", (author,)
    )
    return db.execute("select id from authors where name = ?", (author,)).fetchone()[
        "id"
    ]


def read_note(db, note_id, user_id):
    row = db.execute(
        notes_sql + "where notes.id = ? and notes.user_id = ?", (note_id, user_id)
    ).fetchone()
    return dict(row) if row is not None else None


def find_note(note_id, user_id):
    db = connect()
    try:
        return read_note(db, note_id, user_id)
    finally:
        db.close()


def list_notes(user_id, author=None, sort="id", order="asc", limit=10, offset=0):
    if sort not in ("id", "likes") or order not in ("asc", "desc"):
        raise ValueError("неверная сортировка")
    if not 1 <= limit <= 100 or offset < 0:
        raise ValueError("неверный limit или offset")

    sql = notes_sql + "where notes.user_id = ?"
    args = [user_id]
    if author is not None:
        sql += " and authors.name = ?"
        args.append(author)
    sql += f" order by notes.{sort} {order}, notes.id limit ? offset ?"
    args.extend((limit, offset))

    db = connect()
    try:
        return [dict(row) for row in db.execute(sql, args)]
    finally:
        db.close()


def add_note(author, txt, user_id):
    db = connect()
    try:
        author_id = get_author_id(db, author)
        c = db.execute(
            "insert into notes (author_id, text, user_id) values (?, ?, ?)",
            (author_id, txt, user_id),
        )
        note = read_note(db, c.lastrowid, user_id)
        db.commit()
        return note
    finally:
        db.close()


def update_note(note_id, user_id, txt, author=None):
    db = connect()
    try:
        if author is None:
            c = db.execute(
                "update notes set text = ? where id = ? and user_id = ?",
                (txt, note_id, user_id),
            )
        else:
            author_id = get_author_id(db, author)
            c = db.execute(
                """
                update notes set author_id = ?, text = ?
                where id = ? and user_id = ?
            """,
                (author_id, txt, note_id, user_id),
            )
        if c.rowcount == 0:
            return None
        note = read_note(db, note_id, user_id)
        db.commit()
        return note
    finally:
        db.close()


def like_note(note_id, user_id):
    db = connect()
    try:
        db.execute(
            "update notes set likes = likes + 1 where id = ? and user_id = ?",
            (note_id, user_id),
        )
        note = read_note(db, note_id, user_id)
        db.commit()
        return note
    finally:
        db.close()


def delete_note(note_id, user_id):
    db = connect()
    try:
        c = db.execute(
            "delete from notes where id = ? and user_id = ?", (note_id, user_id)
        )
        db.commit()
        return c.rowcount == 1
    finally:
        db.close()


def list_authors(user_id):
    db = connect()
    try:
        rows = db.execute(
            """
            select authors.name as author, count(*) as notes, sum(notes.likes) as likes
            from notes join authors on notes.author_id = authors.id
            where notes.user_id = ?
            group by authors.id order by authors.name
        """,
            (user_id,),
        )
        return [dict(row) for row in rows]
    finally:
        db.close()


def delete_author(author, user_id):
    db = connect()
    try:
        c = db.execute(
            """
            delete from notes where user_id = ?
            and author_id = (select id from authors where name = ?)
        """,
            (user_id, author),
        )
        db.commit()
        return c.rowcount
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
