"""Single-club, invitation-only accounts for the loopback dashboard."""

import hashlib, re, secrets, sqlite3, time
from contextlib import contextmanager
from pathlib import Path
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, HTTPException, Request, Response

router = APIRouter(prefix="/api")
DB = Path(".club-auth/accounts.sqlite3")
COOKIE = "clubops_session"
ROLES = {"Officer": 0, "Eboard": 1, "President": 2, "Admin": 2}
hasher = PasswordHasher()
fallback = hasher.hash(secrets.token_urlsafe())
TTL = 12 * 3600


@contextmanager
def database():
    DB.parent.mkdir(mode=0o700, exist_ok=True)
    conn = sqlite3.connect(DB, timeout=8)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            conn.executescript("""
            CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,email TEXT UNIQUE,password TEXT,role TEXT);
            CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,uid INTEGER,expires REAL);
            CREATE TABLE IF NOT EXISTS invites(email TEXT PRIMARY KEY,token TEXT UNIQUE,role TEXT,expires REAL);
            CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY,club TEXT);
            CREATE TABLE IF NOT EXISTS approvals(job TEXT PRIMARY KEY,uid INTEGER);
            CREATE TABLE IF NOT EXISTS failures(at REAL);
            """)
            yield conn
    finally:
        conn.close()


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def identify(req):
    with database() as db:
        row = db.execute(
            "SELECT id,name,email,role FROM users JOIN sessions ON uid=id WHERE token=? AND expires>?",
            (digest(req.cookies.get(COOKIE, "")), time.time()),
        ).fetchone()
        return dict(row) if row else None


def require(req, level=0):
    user = identify(req)
    if not user:
        raise HTTPException(401, "Sign in to continue.")
    if ROLES[user["role"]] < level:
        raise HTTPException(403, "Your role does not allow that action.")
    return user


def email_of(body):
    email = str(body.get("email", "")).strip().lower()
    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(400, "Enter a valid email address.")
    return email


@router.get("/session")
def session(request: Request):
    user = identify(request)
    with database() as db:
        return dict(user=user, setup=not db.execute("SELECT 1 FROM users").fetchone())


@router.post("/login")
def login(request: Request, response: Response, body: dict):
    email = email_of(body)
    password = body.get("password")
    if not isinstance(password, str) or len(password) > 256:
        raise HTTPException(400, "Invalid password.")
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        now = time.time()
        db.execute("DELETE FROM failures WHERE at<?", (now - 60,))
        if db.execute("SELECT count(*) FROM failures").fetchone()[0] >= 10:
            raise HTTPException(429, "Too many attempts. Try again in a minute.")
        mode = body.get("mode")
        if mode in ("setup", "join"):
            name = str(body.get("name", "")).strip()
            if not 1 <= len(name) <= 50 or len(password) < 12:
                raise HTTPException(
                    400, "Enter a name and at least 12 password characters."
                )
            role = "Admin"
            if mode == "setup":
                if db.execute("SELECT 1 FROM users").fetchone():
                    raise HTTPException(
                        409, "Setup has already finished. Sign in instead."
                    )
                club = str(body.get("club", "")).strip()
                if not 1 <= len(club) <= 38:
                    raise HTTPException(400, "Enter your club name.")
                db.execute("INSERT INTO settings VALUES(1,?)", (club,))
            else:
                invite = db.execute(
                    "SELECT role FROM invites WHERE email=? AND token=? AND expires>?",
                    (email, digest(str(body.get("code", "")).strip()), now),
                ).fetchone()
                if not invite:
                    raise HTTPException(
                        400,
                        "Invitation is invalid or expired. Check the email and code.",
                    )
                role = invite["role"]
                db.execute("DELETE FROM invites WHERE email=?", (email,))
            uid = db.execute(
                "INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                (name, email, hasher.hash(password), role),
            ).lastrowid
        else:
            row = db.execute(
                "SELECT id,password FROM users WHERE email=?", (email,)
            ).fetchone()
            try:
                hasher.verify(row["password"] if row else fallback, password)
            except VerifyMismatchError:
                db.execute("INSERT INTO failures VALUES(?)", (now,))
                db.commit()
                raise HTTPException(401, "Email or password is incorrect.")
            uid = row["id"]
        token = secrets.token_urlsafe(32)
        db.execute(
            "DELETE FROM sessions WHERE expires<=? OR token=?",
            (now, digest(request.cookies.get(COOKIE, ""))),
        )
        db.execute(
            "INSERT INTO sessions VALUES(?,?,?)", (digest(token), uid, now + TTL)
        )
    response.set_cookie(
        COOKIE,
        token,
        max_age=TTL,
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https",
    )
    return {"ok": True}


@router.post("/logout")
def logout(request: Request, response: Response):
    with database() as db:
        db.execute(
            "DELETE FROM sessions WHERE token=?",
            (digest(request.cookies.get(COOKIE, "")),),
        )
    response.delete_cookie(COOKIE)
    return {"ok": True}


@router.get("/team")
def team(request: Request):
    require(request, 2)
    with database() as db:
        return {
            "members": [
                dict(r)
                for r in db.execute(
                    "SELECT id,name,email,role FROM users ORDER BY name"
                )
            ],
            "pending": [
                dict(r)
                for r in db.execute(
                    "SELECT email,role FROM invites WHERE expires>?", (time.time(),)
                )
            ],
        }


@router.post("/team")
def team_action(request: Request, body: dict):
    me = require(request, 2)
    role = body.get("role")
    action = body.get("action")
    if action in ("invite", "role") and (
        not isinstance(role, str) or role not in ROLES
    ):
        raise HTTPException(400, "Choose a valid role.")
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        current = db.execute(
            "SELECT role FROM users WHERE id=?", (me["id"],)
        ).fetchone()
        if not current or ROLES[current[0]] != 2:
            raise HTTPException(403, "Manager access required.")
        if action in ("invite", "cancel"):
            email = email_of(body)
            if action == "cancel":
                db.execute("DELETE FROM invites WHERE email=?", (email,))
            else:
                if db.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
                    raise HTTPException(409, "This member has already joined.")
                code = secrets.token_urlsafe(18)
                db.execute(
                    "INSERT OR REPLACE INTO invites VALUES(?,?,?,?)",
                    (email, digest(code), role, time.time() + 86400),
                )
                return {"code": code}
        elif action in ("role", "remove"):
            uid = body.get("id")
            if type(uid) != int or uid == me["id"]:
                raise HTTPException(400, "You cannot change your own access.")
            if action == "remove":
                db.execute("DELETE FROM users WHERE id=?", (uid,))
                db.execute("DELETE FROM sessions WHERE uid=?", (uid,))
            else:
                db.execute("UPDATE users SET role=? WHERE id=?", (role, uid))
        elif action == "rename":
            club = str(body.get("club", "")).strip()
            if not 1 <= len(club) <= 38:
                raise HTTPException(400, "Enter a valid club name.")
            db.execute("UPDATE settings SET club=? WHERE id=1", (club,))
        else:
            raise HTTPException(400, "Unknown action.")
    return {"ok": True}
