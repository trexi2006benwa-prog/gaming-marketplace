"""
ZedGames Flask backend (single file). Keep this file beside pages.py.

Render environment variables
  Required : DATABASE_URL, SECRET_KEY, ADMIN_PASSWORD,
             B2_KEY_ID, B2_APPLICATION_KEY, B2_BUCKET, B2_ENDPOINT
  Admin    : ADMIN_USERNAME (optional; if empty, ADMIN_PHONE is used as the
             admin username). The admin panel has its OWN login at /admin/login
             and is completely separate from normal user accounts.
  Optional : COOKIE_SECURE (default "true"), B2_REGION

Install: Flask gunicorn psycopg2-binary boto3
Start command: gunicorn app:app
"""

import hashlib
import hmac
import math
import os
import re
import secrets
import time
import uuid
from datetime import datetime, timezone
from functools import wraps
from urllib.parse import urlencode, urlparse

import boto3
import psycopg2
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from flask import (
    Flask, abort, flash, g, redirect, render_template_string, request,
    session, url_for,
)
from jinja2 import DictLoader
from markupsafe import escape
from psycopg2.extras import RealDictCursor
from werkzeug.security import check_password_hash, generate_password_hash

try:
    from pages import TEMPLATES
except ImportError as exc:
    raise RuntimeError("pages.py must be in the same folder as app.py.") from exc


# ------------------------------ Configuration ------------------------------

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "").strip()
ADMIN_PHONE = os.environ.get("ADMIN_PHONE", "").strip()
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
B2_KEY_ID = os.environ.get("B2_KEY_ID", "").strip()
B2_APPLICATION_KEY = os.environ.get("B2_APPLICATION_KEY", "").strip()
B2_BUCKET = os.environ.get("B2_BUCKET", "zedgames").strip()
B2_ENDPOINT = os.environ.get("B2_ENDPOINT", "https://s3.eu-central-003.backblazeb2.com").strip()
if B2_ENDPOINT and not B2_ENDPOINT.startswith("http"):
    B2_ENDPOINT = "https://" + B2_ENDPOINT

app = Flask(__name__)

_secret = os.environ.get("SECRET_KEY", "")
if not _secret:
    # A random key per worker would log people out at random. Derive a stable one
    # instead, but please set SECRET_KEY in Render.
    app.logger.warning("SECRET_KEY is not set in Render -> Environment. Please add it.")
    _secret = hashlib.sha256(("zedgames|" + DATABASE_URL).encode()).hexdigest()
app.secret_key = _secret

app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("COOKIE_SECURE", "true").lower() == "true"
app.jinja_loader = DictLoader(TEMPLATES)

GAMES = ("CODM", "PUBG")
IMAGE_TYPES = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
PAYOUT_HOLD_DAYS = 7
ORDER_EXPIRY_MINUTES = 30
AUTO_CONFIRM_HOURS = 48
MAX_IMAGES = 6
MAX_IMAGE_BYTES = 5 * 1024 * 1024        # listing screenshots
KYC_MAX_BYTES = 10 * 1024 * 1024         # NRC photo and face photo (phone photos are big)
ADMIN_SESSION_HOURS = 8
MAINTENANCE_SECONDS = 30

_db_ready = False
_s3 = None
_last_maintenance = 0.0
_admin_failures = {}


# ------------------------------ Database ------------------------------------

def db_connect():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is missing in Render -> Environment.")
    kwargs = {}
    if "sslmode=" not in DATABASE_URL:
        local = "@localhost" in DATABASE_URL or "@127.0.0.1" in DATABASE_URL
        kwargs["sslmode"] = "prefer" if local else "require"
    return psycopg2.connect(
        DATABASE_URL, cursor_factory=RealDictCursor, connect_timeout=15, **kwargs
    )


class Database:
    def __enter__(self):
        self.conn = db_connect()
        self.cur = self.conn.cursor()
        return self

    def execute(self, sql, params=()):
        self.cur.execute(sql, params)
        return self.cur

    def one(self, sql, params=()):
        self.cur.execute(sql, params)
        return self.cur.fetchone()

    def all(self, sql, params=()):
        self.cur.execute(sql, params)
        return self.cur.fetchall()

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type:
                self.conn.rollback()
            else:
                self.conn.commit()
        finally:
            self.cur.close()
            self.conn.close()


def phone_normalise(value):
    digits = re.sub(r"\D", "", value or "")
    if digits.startswith("260"):
        digits = "0" + digits[3:]
    if len(digits) == 9 and digits[0] in "79":
        digits = "0" + digits
    if len(digits) != 10 or not digits.startswith("0"):
        raise ValueError("Enter a valid Zambian phone number, e.g. 0977123456.")
    return digits


SCHEMA = [
    """CREATE TABLE IF NOT EXISTS users (
        id SERIAL PRIMARY KEY, name TEXT NOT NULL, phone TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'buyer',
        banned BOOLEAN NOT NULL DEFAULT FALSE, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )""",
    """CREATE TABLE IF NOT EXISTS sellers (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        facebook_url TEXT NOT NULL DEFAULT '', nrc_number TEXT NOT NULL DEFAULT '',
        nrc_photo_key TEXT, selfie_key TEXT, status TEXT NOT NULL DEFAULT 'pending',
        note TEXT, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )""",
    """CREATE TABLE IF NOT EXISTS listings (
        id SERIAL PRIMARY KEY, seller_id INTEGER NOT NULL REFERENCES users(id),
        game TEXT NOT NULL, title TEXT NOT NULL, description TEXT DEFAULT '',
        price NUMERIC(12,2) NOT NULL CHECK(price > 0), image_key TEXT,
        status TEXT NOT NULL DEFAULT 'active', created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )""",
    """CREATE TABLE IF NOT EXISTS orders (
        id SERIAL PRIMARY KEY, listing_id INTEGER REFERENCES listings(id),
        buyer_id INTEGER NOT NULL REFERENCES users(id), seller_id INTEGER NOT NULL REFERENCES users(id),
        title TEXT NOT NULL, amount NUMERIC(12,2) NOT NULL,
        status TEXT NOT NULL DEFAULT 'awaiting_payment',
        payout_status TEXT NOT NULL DEFAULT 'held', payout_release_at TIMESTAMPTZ,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )""",
    """CREATE TABLE IF NOT EXISTS messages (
        id SERIAL PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
        sender_id INTEGER NOT NULL REFERENCES users(id), body TEXT NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )""",
    """CREATE TABLE IF NOT EXISTS disputes (
        id SERIAL PRIMARY KEY, order_id INTEGER NOT NULL UNIQUE REFERENCES orders(id) ON DELETE CASCADE,
        opened_by INTEGER NOT NULL REFERENCES users(id), reason TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'open', resolution TEXT,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), resolved_at TIMESTAMPTZ
    )""",
    """CREATE TABLE IF NOT EXISTS reviews (
        id SERIAL PRIMARY KEY, order_id INTEGER NOT NULL UNIQUE REFERENCES orders(id) ON DELETE CASCADE,
        seller_id INTEGER NOT NULL REFERENCES users(id), buyer_id INTEGER NOT NULL REFERENCES users(id),
        rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5), comment TEXT DEFAULT '',
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )""",
    """CREATE TABLE IF NOT EXISTS listing_images (
        id SERIAL PRIMARY KEY, listing_id INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
        image_key TEXT NOT NULL, position INTEGER NOT NULL DEFAULT 0
    )""",

]

# Older versions of the app created some tables with fewer columns. CREATE TABLE IF NOT EXISTS
# never adds columns to an existing table, so every column is added here if it is missing.
# Each statement runs on its own and a failure is logged but never stops the site.
def _add(table, definitions):
    return [f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {d}" for d in definitions]


MIGRATIONS = (
    _add("users", [
        "name TEXT NOT NULL DEFAULT ''", "password_hash TEXT NOT NULL DEFAULT ''",
        "role TEXT NOT NULL DEFAULT 'buyer'", "banned BOOLEAN NOT NULL DEFAULT FALSE",
        "created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()",
    ])
    + _add("sellers", [
        "facebook_url TEXT NOT NULL DEFAULT ''", "nrc_number TEXT NOT NULL DEFAULT ''",
        "nrc_photo_key TEXT", "selfie_key TEXT", "status TEXT NOT NULL DEFAULT 'pending'",
        "note TEXT", "created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()",
    ])
    + _add("listings", [
        "seller_id INTEGER", "game TEXT NOT NULL DEFAULT ''", "title TEXT NOT NULL DEFAULT ''",
        "description TEXT DEFAULT ''", "price NUMERIC(12,2) NOT NULL DEFAULT 0", "image_key TEXT",
        "status TEXT NOT NULL DEFAULT 'active'", "created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()",
        "tier TEXT DEFAULT ''", "level INTEGER", "skins TEXT DEFAULT ''", "weapons TEXT DEFAULT ''",
        "featured BOOLEAN NOT NULL DEFAULT FALSE", "premium BOOLEAN NOT NULL DEFAULT FALSE",
        "reject_note TEXT",
    ])
    + _add("orders", [
        "listing_id INTEGER", "buyer_id INTEGER", "seller_id INTEGER",
        "title TEXT NOT NULL DEFAULT ''", "amount NUMERIC(12,2) NOT NULL DEFAULT 0",
        "status TEXT NOT NULL DEFAULT 'awaiting_payment'", "payout_status TEXT NOT NULL DEFAULT 'held'",
        "payout_release_at TIMESTAMPTZ", "created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()",
        "updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()",
    ])
    + _add("messages", [
        "order_id INTEGER", "sender_id INTEGER", "body TEXT NOT NULL DEFAULT ''",
        "created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()",
    ])
    + _add("disputes", [
        "order_id INTEGER", "opened_by INTEGER", "reason TEXT NOT NULL DEFAULT ''",
        "status TEXT NOT NULL DEFAULT 'open'", "resolution TEXT",
        "created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()", "resolved_at TIMESTAMPTZ",
    ])
    + _add("reviews", [
        "order_id INTEGER", "seller_id INTEGER", "buyer_id INTEGER",
        "rating INTEGER NOT NULL DEFAULT 5", "comment TEXT DEFAULT ''",
        "created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()",
    ])
    + _add("listing_images", ["listing_id INTEGER", "image_key TEXT", "position INTEGER NOT NULL DEFAULT 0"])
    + [
        # Fill in details for orders that were created before these columns existed.
        "UPDATE orders o SET title=l.title,amount=l.price FROM listings l "
        "WHERE o.listing_id=l.id AND (o.title='' OR o.amount=0)",
        # The code uses ON CONFLICT on these columns, so they must be unique.
        "CREATE UNIQUE INDEX IF NOT EXISTS sellers_user_id_uniq ON sellers(user_id)",
        "CREATE UNIQUE INDEX IF NOT EXISTS disputes_order_id_uniq ON disputes(order_id)",
        "CREATE UNIQUE INDEX IF NOT EXISTS reviews_order_id_uniq ON reviews(order_id)",
        "CREATE INDEX IF NOT EXISTS listings_status_created_idx ON listings(status, created_at DESC)",
        "CREATE INDEX IF NOT EXISTS orders_buyer_idx ON orders(buyer_id, created_at DESC)",
        "CREATE INDEX IF NOT EXISTS orders_seller_idx ON orders(seller_id, created_at DESC)",
        "CREATE INDEX IF NOT EXISTS listing_images_idx ON listing_images(listing_id, position)",
    ]
)


def init_database():
    global _db_ready
    if _db_ready:
        return
    with Database() as db:
        # Stops two gunicorn workers creating the tables at the same moment.
        db.execute("SELECT pg_advisory_xact_lock(48151623)")
        for statement in SCHEMA:
            db.execute(statement)
        for statement in MIGRATIONS:
            db.execute("SAVEPOINT migration")
            try:
                db.execute(statement)
                db.execute("RELEASE SAVEPOINT migration")
            except psycopg2.Error as exc:
                db.execute("ROLLBACK TO SAVEPOINT migration")
                app.logger.warning("Skipped database update: %s (%s)", statement[:80], str(exc).strip()[:120])
    _db_ready = True


def run_maintenance():
    """Expire unpaid orders and auto-confirm deliveries nobody disputed."""
    with Database() as db:
        db.execute(
            """UPDATE orders SET status='cancelled',updated_at=NOW()
               WHERE status='awaiting_payment'
               AND created_at < NOW() - (%s * INTERVAL '1 minute')""",
            (ORDER_EXPIRY_MINUTES,),
        )
        confirmed = db.all(
            """UPDATE orders o SET status='completed',payout_status='held',
               payout_release_at=NOW() + (%s * INTERVAL '1 day'),updated_at=NOW()
               WHERE o.status='delivered'
               AND o.updated_at < NOW() - (%s * INTERVAL '1 hour')
               AND NOT EXISTS (SELECT 1 FROM disputes d WHERE d.order_id=o.id AND d.status='open')
               RETURNING o.listing_id""",
            (PAYOUT_HOLD_DAYS, AUTO_CONFIRM_HOURS),
        )
        for row in confirmed:
            if row["listing_id"]:
                db.execute("UPDATE listings SET status='sold' WHERE id=%s", (row["listing_id"],))


@app.before_request
def before_request():
    global _last_maintenance
    init_database()
    now = time.time()
    if now - _last_maintenance >= MAINTENANCE_SECONDS:
        _last_maintenance = now
        try:
            run_maintenance()
        except Exception:
            app.logger.exception("Maintenance job failed")


@app.after_request
def security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    if request.path.startswith("/admin"):
        response.headers["Cache-Control"] = "no-store"
    return response


# ------------------------------ Backblaze storage ---------------------------

class StorageError(ValueError):
    """An upload problem whose message is safe to show to the user."""


def b2_region():
    match = re.search(r"s3\.([a-z0-9-]+)\.backblazeb2\.com", B2_ENDPOINT)
    if match:
        return match.group(1)
    return os.environ.get("B2_REGION", "eu-central-003")


def storage_client():
    global _s3
    if not (B2_KEY_ID and B2_APPLICATION_KEY and B2_BUCKET and B2_ENDPOINT):
        return None
    if _s3 is None:
        base = dict(
            signature_version="s3v4",
            retries={"max_attempts": 3},
            connect_timeout=10,
            read_timeout=60,
        )
        try:
            # Newer boto3 adds checksum headers that Backblaze B2 rejects.
            config = Config(
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
                **base,
            )
        except TypeError:
            config = Config(**base)  # older boto3 does not know these options
        _s3 = boto3.client(
            "s3",
            endpoint_url=B2_ENDPOINT,
            aws_access_key_id=B2_KEY_ID,
            aws_secret_access_key=B2_APPLICATION_KEY,
            region_name=b2_region(),
            config=config,
        )
    return _s3


def looks_like_image(head):
    return (
        head.startswith(b"\xff\xd8\xff")
        or head.startswith(b"\x89PNG\r\n\x1a\n")
        or (head[:4] == b"RIFF" and head[8:12] == b"WEBP")
    )


def storage_error_message(exc):
    code = ""
    if isinstance(exc, ClientError):
        code = exc.response.get("Error", {}).get("Code", "")
    label = code or type(exc).__name__
    if code in ("InvalidAccessKeyId", "SignatureDoesNotMatch", "AccessDenied",
                "NoSuchBucket", "AuthorizationHeaderMalformed", "InvalidBucketName"):
        return f"Image storage rejected the upload ({label}). The site owner must check the Backblaze settings in Render."
    return f"Image upload failed ({label}). Please try again."


def upload_image(upload, private=False, max_bytes=MAX_IMAGE_BYTES):
    """Validate an uploaded image and store it in Backblaze. Returns the key."""
    if not upload or not upload.filename:
        return None
    ext = upload.filename.rsplit(".", 1)[-1].lower() if "." in upload.filename else ""
    if ext not in IMAGE_TYPES:
        raise ValueError("Images must be JPG, PNG or WEBP.")
    stream = upload.stream
    stream.seek(0, os.SEEK_END)
    size = stream.tell()
    stream.seek(0)
    if size == 0:
        raise ValueError("One of the images is empty. Choose the photo again.")
    if size > max_bytes:
        raise ValueError(f"Each image must be {max_bytes // (1024 * 1024)} MB or smaller.")
    header = stream.read(12)
    stream.seek(0)
    if not looks_like_image(header):
        raise ValueError("That file is not a real JPG, PNG or WEBP image.")
    client = storage_client()
    if not client:
        raise StorageError("Image storage is not set up yet. The site owner must add the B2 settings in Render.")
    key = ("private/" if private else "listings/") + uuid.uuid4().hex + "." + ext
    try:
        client.upload_fileobj(stream, B2_BUCKET, key, ExtraArgs={"ContentType": IMAGE_TYPES[ext]})
    except (ClientError, BotoCoreError) as exc:
        app.logger.exception("Backblaze upload failed")
        raise StorageError(storage_error_message(exc)) from exc
    return key


def file_url(key, seconds=300):
    if not key:
        return ""
    client = storage_client()
    if not client:
        return ""
    try:
        return client.generate_presigned_url(
            "get_object",
            Params={"Bucket": B2_BUCKET, "Key": key},
            ExpiresIn=max(60, min(int(seconds), 86400)),
        )
    except (ClientError, BotoCoreError):
        app.logger.exception("Could not create Backblaze download URL")
        return ""


# ------------------------------ Security helpers ----------------------------

def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)
    return session["_csrf"]


def require_csrf():
    expected = session.get("_csrf", "")
    supplied = request.form.get("csrf", "")
    if not expected or not supplied or not hmac.compare_digest(expected, supplied):
        abort(400, description="Your form session expired. Go back, refresh the page and try again.")


def safe_next(default_endpoint):
    destination = request.args.get("next", "")
    if destination.startswith("/") and not destination.startswith("//") and "\\" not in destination:
        return destination
    return url_for(default_endpoint)


def client_ip():
    forwarded = request.headers.get("X-Forwarded-For", "")
    return (forwarded.split(",")[0].strip() or request.remote_addr or "unknown")


# ------------------------------ User accounts -------------------------------

def current_user():
    """The logged-in marketplace user (cached for the request)."""
    if "user" in g:
        return g.user
    user = None
    uid = session.get("uid")
    if uid:
        with Database() as db:
            row = db.one("SELECT id,name,phone,role,banned FROM users WHERE id=%s", (uid,))
        if row and not row["banned"]:
            user = row
        else:
            session.pop("uid", None)
    g.user = user
    return user


def start_user_session(uid):
    session["uid"] = uid
    session["_csrf"] = secrets.token_urlsafe(32)
    g.pop("user", None)
    g.pop("approved", None)


def seller_approved():
    """True when the logged-in user is an approved seller (cached for the request)."""
    if "approved" in g:
        return g.approved
    user = current_user()
    approved = False
    if user:
        with Database() as db:
            seller = db.one("SELECT status FROM sellers WHERE user_id=%s", (user["id"],))
        approved = bool(seller and seller["status"] == "approved")
    g.approved = approved
    return approved


def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not current_user():
            flash("Please log in to continue.")
            return redirect(url_for("login", next=request.path))
        return fn(*args, **kwargs)
    return wrapped


def seller_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not current_user():
            flash("Please log in to continue.")
            return redirect(url_for("login", next=request.path))
        if not seller_approved():
            flash("Your seller application must be approved before you can list accounts.")
            return redirect(url_for("sell_apply"))
        return fn(*args, **kwargs)
    return wrapped


# ------------------------------ Admin (separate login) ----------------------
# The admin panel does not use marketplace accounts at all. It has its own
# username + password (set in Render) and its own session flag.

def _same(a, b):
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


def _admin_name_key(value):
    value = (value or "").strip()
    try:
        return phone_normalise(value)      # 0977.., 260977.. and +260977.. all match
    except ValueError:
        return value.lower()


def admin_credentials_ok(username, password):
    configured = ADMIN_USERNAME or ADMIN_PHONE
    if not configured or not ADMIN_PASSWORD:
        return False
    name_ok = _same(_admin_name_key(username), _admin_name_key(configured))
    password_ok = _same(password or "", ADMIN_PASSWORD)
    return name_ok and password_ok


def is_admin():
    started = session.get("admin_at")
    if not started:
        return False
    if time.time() - started > ADMIN_SESSION_HOURS * 3600:
        session.pop("admin_at", None)
        return False
    return True


def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not is_admin():
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapped


def admin_locked(ip):
    now = time.time()
    recent = [t for t in _admin_failures.get(ip, []) if now - t < 600]
    _admin_failures[ip] = recent
    return len(recent) >= 5


ADMIN_LOGIN_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>ZedGames Admin</title>
<style>
:root{color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:grid;place-items:center;padding:16px;
background:radial-gradient(circle at 30% 20%,#2a1054,#0b0612 60%);
font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#f3eefc}
form{width:100%;max-width:360px;background:#150c24;border:1px solid #3b2468;border-radius:16px;
padding:28px;box-shadow:0 20px 60px rgba(0,0,0,.5)}
h1{margin:0 0 4px;font-size:22px}
.sub{margin:0 0 18px;color:#a493c4;font-size:14px}
label{display:block;font-size:13px;color:#c9bbe6;margin:12px 0 6px}
input{width:100%;padding:12px;border-radius:10px;border:1px solid #3b2468;background:#0d0719;
color:#fff;font-size:16px}
input:focus{outline:2px solid #8b5cf6;border-color:#8b5cf6}
button{width:100%;margin-top:20px;padding:12px;border:0;border-radius:10px;
background:linear-gradient(135deg,#7c3aed,#a855f7);color:#fff;font-size:16px;font-weight:600;cursor:pointer}
.err{margin-top:14px;padding:10px 12px;border-radius:10px;background:#3a1020;color:#fda4af;font-size:14px}
a{display:block;text-align:center;margin-top:16px;color:#a493c4;font-size:13px;text-decoration:none}
</style></head><body>
<form method="post" autocomplete="off">
<h1>ZedGames Admin</h1><p class="sub">Staff only</p>
<input type="hidden" name="csrf" value="{{ csrf }}">
<label for="u">Username or phone</label>
<input id="u" name="username" autocomplete="username" required autofocus>
<label for="p">Password</label>
<input id="p" name="password" type="password" autocomplete="current-password" required>
<button type="submit">Log in</button>
{% if error %}<div class="err">{{ error }}</div>{% endif %}
<a href="/">&larr; Back to marketplace</a>
</form></body></html>"""


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if is_admin():
        return redirect(url_for("admin_dashboard"))
    error = ""
    if request.method == "POST":
        require_csrf()
        ip = client_ip()
        if not (ADMIN_PASSWORD and (ADMIN_USERNAME or ADMIN_PHONE)):
            error = "Admin login is not set up. Add ADMIN_PASSWORD and ADMIN_USERNAME (or ADMIN_PHONE) in Render -> Environment."
        elif admin_locked(ip):
            error = "Too many failed attempts. Wait 10 minutes and try again."
        elif admin_credentials_ok(request.form.get("username", ""), request.form.get("password", "")):
            _admin_failures.pop(ip, None)
            session["admin_at"] = int(time.time())
            session["_csrf"] = secrets.token_urlsafe(32)
            return redirect(url_for("admin_dashboard"))
        else:
            _admin_failures.setdefault(ip, []).append(time.time())
            error = "Wrong username or password."
    return render_template_string(ADMIN_LOGIN_HTML, error=error, csrf=csrf_token())


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_at", None)
    return redirect(url_for("admin_login"))


# ------------------------------ Page rendering ------------------------------

def urlencode_without_page(args):
    values = args.to_dict(flat=True)
    values.pop("page", None)
    result = urlencode(values)
    return result + ("&" if result else "")


ADMIN_TEMPLATES = ("admin.html", "kyc.html")


def render_page(template_name, **context):
    user = current_user()
    if template_name in ADMIN_TEMPLATES and is_admin():
        # The admin panel has no marketplace account, so give its templates an admin identity.
        user = {"id": 0, "name": "Admin", "phone": ADMIN_PHONE or ADMIN_USERNAME,
                "role": "admin", "banned": False}
    context.setdefault("user", user)
    context.setdefault("is_approved", seller_approved())
    context.setdefault("is_admin", is_admin())
    context.setdefault("csrf_token", csrf_token)
    context.setdefault("file_url", file_url)
    context.setdefault("urlencode_without_page", urlencode_without_page)
    context.setdefault("request", request)
    return app.jinja_env.get_template(template_name).render(**context)


def error_page(message, code):
    try:
        return render_page("error.html", msg=message), code
    except Exception:
        app.logger.exception("Could not render the error page")
        return f"<h1>{escape(message)}</h1><p><a href='/'>Back to ZedGames</a></p>", code


def seller_rating(seller_id):
    with Database() as db:
        row = db.one(
            "SELECT COALESCE(AVG(rating),0) AS avg,COUNT(*) AS n FROM reviews WHERE seller_id=%s",
            (seller_id,),
        )
    return {"avg": round(float(row["avg"] or 0), 1), "n": row["n"]}


def order_access(order, user):
    if is_admin():
        return True
    return bool(user and user["id"] in (order["buyer_id"], order["seller_id"]))


def get_order(order_id):
    with Database() as db:
        return db.one(
            """SELECT o.*,b.name AS buyer_name,s.name AS seller_name
               FROM orders o JOIN users b ON b.id=o.buyer_id
               JOIN users s ON s.id=o.seller_id WHERE o.id=%s""",
            (order_id,),
        )


def parse_listing_form(form):
    """Shared validation for creating and editing a listing."""
    try:
        level = int(form.get("level") or 0)
    except ValueError:
        level = -1
    try:
        price = float(form.get("price", "0"))
    except ValueError:
        price = 0.0
    if not math.isfinite(price):
        price = 0.0
    data = {
        "title": form.get("title", "").strip()[:120],
        "description": form.get("description", "").strip()[:5000],
        "tier": form.get("tier", "").strip()[:40],
        "skins": form.get("skins", "").strip()[:500],
        "weapons": form.get("weapons", "").strip()[:500],
        "level": level,
        "price": round(price, 2),
    }
    valid = len(data["title"]) >= 4 and 0 < data["price"] <= 10000000 and 0 <= level <= 1000
    return valid, data


# ------------------------------ Marketplace --------------------------------

RATING_SQL = "(SELECT ROUND(AVG(rating),1) FROM reviews r WHERE r.seller_id=l.seller_id) AS rating"


@app.route("/")
def home():
    game = request.args.get("game", "").upper()
    if game not in GAMES:
        game = ""
    term = request.args.get("q", "").strip()[:100]
    lo = request.args.get("min", "").strip()
    hi = request.args.get("max", "").strip()
    lvl = request.args.get("lvl", "").strip()
    sort = request.args.get("sort", "new")
    try:
        page_no = max(1, int(request.args.get("page", "1")))
    except ValueError:
        page_no = 1
    conditions = ["l.status='active'", "u.banned=FALSE"]
    params = []
    if game:
        conditions.append("l.game=%s")
        params.append(game)
    if term:
        conditions.append("(l.title ILIKE %s OR l.description ILIKE %s OR l.game ILIKE %s)")
        params.extend([f"%{term}%"] * 3)
    if lo:
        try:
            conditions.append("l.price >= %s")
            params.append(float(lo))
        except ValueError:
            lo = ""
    if hi:
        try:
            conditions.append("l.price <= %s")
            params.append(float(hi))
        except ValueError:
            hi = ""
    if lvl:
        try:
            conditions.append("l.level >= %s")
            params.append(int(lvl))
        except ValueError:
            lvl = ""
    order_by = "l.created_at DESC"
    if sort == "low":
        order_by = "l.price ASC,l.created_at DESC"
    elif sort == "high":
        order_by = "l.price DESC,l.created_at DESC"
    where = " AND ".join(conditions)
    page_size = 12
    top_sellers = []
    with Database() as db:
        total = db.one(
            f"SELECT COUNT(*) AS n FROM listings l JOIN users u ON u.id=l.seller_id WHERE {where}",
            params,
        )["n"]
        listings = db.all(
            f"""SELECT l.*,u.name AS seller_name,{RATING_SQL} FROM listings l
                JOIN users u ON u.id=l.seller_id WHERE {where}
                ORDER BY {order_by} LIMIT %s OFFSET %s""",
            params + [page_size, (page_no - 1) * page_size],
        )
        count_rows = db.all("SELECT game,COUNT(*) AS n FROM listings WHERE status='active' GROUP BY game")
        stats = {
            "sellers": db.one("SELECT COUNT(*) AS n FROM sellers WHERE status='approved'")["n"],
            "active": db.one("SELECT COUNT(*) AS n FROM listings WHERE status='active'")["n"],
            "sales": db.one("SELECT COUNT(*) AS n FROM orders WHERE status='completed'")["n"],
        }
        featured = db.all(
            f"""SELECT l.*,u.name AS seller_name,{RATING_SQL} FROM listings l
                JOIN users u ON u.id=l.seller_id
                WHERE l.status='active' AND u.banned=FALSE AND (l.featured OR l.premium)
                ORDER BY l.premium DESC,l.created_at DESC LIMIT 8"""
        )
        rows = db.all(
            """SELECT u.id,u.name,
               (SELECT COUNT(*) FROM orders o WHERE o.seller_id=u.id AND o.status='completed') AS sales,
               COALESCE((SELECT AVG(rating) FROM reviews r WHERE r.seller_id=u.id),0) AS rating,
               (SELECT COUNT(*) FROM disputes d JOIN orders o ON o.id=d.order_id WHERE o.seller_id=u.id) AS disputes
               FROM users u JOIN sellers s ON s.user_id=u.id
               WHERE s.status='approved' AND u.banned=FALSE"""
        )
    for r in rows:
        if r["sales"] > 0 and r["rating"]:
            trust = float(r["rating"]) / 5 * 100 - (r["disputes"] / r["sales"]) * 30
            top_sellers.append({
                "id": r["id"], "name": r["name"], "sales": r["sales"],
                "rating": round(float(r["rating"]), 1),
                "trust": int(max(0, min(100, round(trust)))),
            })
    top_sellers.sort(key=lambda x: (x["trust"], x["sales"]), reverse=True)
    top_sellers = top_sellers[:5]
    counts = {r["game"]: r["n"] for r in count_rows}
    pages = max(1, math.ceil(total / page_size))
    return render_page(
        "home.html", listings=listings, games=GAMES, counts=counts, stats=stats,
        game=game, term=term, lo=lo, hi=hi, sort=sort,
        page=page_no, pages=pages, total=total, lvl=lvl, featured=featured, top_sellers=top_sellers,
    )


@app.route("/listing/<int:listing_id>")
def listing_detail(listing_id):
    with Database() as db:
        listing = db.one(
            """SELECT l.*,u.name AS seller_name,s.facebook_url
               FROM listings l JOIN users u ON u.id=l.seller_id
               LEFT JOIN sellers s ON s.user_id=u.id WHERE l.id=%s""",
            (listing_id,),
        )
        if not listing:
            abort(404)
        if listing["status"] in ("pending", "rejected", "removed"):
            viewer = current_user()
            if not (is_admin() or (viewer and viewer["id"] == listing["seller_id"])):
                abort(404)
        images = db.all(
            "SELECT image_key FROM listing_images WHERE listing_id=%s ORDER BY position",
            (listing_id,),
        )
    return render_page("listing.html", l=listing, images=images, rating=seller_rating(listing["seller_id"]))


@app.route("/seller/<int:seller_id>")
def seller_profile(seller_id):
    with Database() as db:
        seller = db.one(
            """SELECT u.id,u.name,u.phone,s.facebook_url FROM users u
               JOIN sellers s ON s.user_id=u.id WHERE u.id=%s AND s.status='approved'""",
            (seller_id,),
        )
        if not seller:
            abort(404)
        listings = db.all(
            """SELECT l.*,u.name AS seller_name FROM listings l JOIN users u ON u.id=l.seller_id
               WHERE l.seller_id=%s AND l.status='active' ORDER BY l.created_at DESC""",
            (seller_id,),
        )
        reviews = db.all(
            """SELECT r.*,u.name AS buyer_name FROM reviews r JOIN users u ON u.id=r.buyer_id
               WHERE r.seller_id=%s ORDER BY r.created_at DESC""",
            (seller_id,),
        )
        sold = db.one(
            "SELECT COUNT(*) AS n FROM orders WHERE seller_id=%s AND status='completed'",
            (seller_id,),
        )["n"]
    return render_page(
        "seller.html", s=seller, listings=listings, reviews=reviews,
        sold=sold, rating=seller_rating(seller_id),
    )


# ------------------------------ Authentication -----------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        require_csrf()
        name = request.form.get("name", "").strip()[:80]
        try:
            phone = phone_normalise(request.form.get("phone", ""))
        except ValueError as exc:
            flash(str(exc))
            return render_page("auth.html", mode="register")
        password = request.form.get("password", "")
        if len(name) < 2 or len(password) < 8:
            flash("Enter your name and a password of at least 8 characters.")
            return render_page("auth.html", mode="register")
        try:
            with Database() as db:
                user = db.one(
                    "INSERT INTO users(name,phone,password_hash) VALUES(%s,%s,%s) RETURNING id",
                    (name, phone, generate_password_hash(password)),
                )
            start_user_session(user["id"])
            flash("Welcome to ZedGames. Your account has been created.")
            return redirect(url_for("home"))
        except psycopg2.IntegrityError:
            flash("That phone number is already registered. Please log in.")
    return render_page("auth.html", mode="register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        require_csrf()
        try:
            phone = phone_normalise(request.form.get("phone", ""))
        except ValueError as exc:
            flash(str(exc))
            return render_page("auth.html", mode="login")
        with Database() as db:
            user = db.one("SELECT * FROM users WHERE phone=%s", (phone,))
        if not user or not check_password_hash(user["password_hash"], request.form.get("password", "")):
            flash("Phone number or password is incorrect.")
        elif user["banned"]:
            flash("This account has been suspended. Contact ZedGames support.")
        else:
            start_user_session(user["id"])
            return redirect(safe_next("home"))
    return render_page("auth.html", mode="login")


@app.route("/logout")
def logout():
    session.pop("uid", None)
    g.pop("user", None)
    g.pop("approved", None)
    flash("You have been logged out.")
    return redirect(url_for("home"))


@app.route("/account", methods=["GET", "POST"])
@login_required
def account():
    user = current_user()
    if request.method == "POST":
        require_csrf()
        old_password = request.form.get("old_password", "")
        new_password = request.form.get("new_password", "")
        with Database() as db:
            row = db.one("SELECT password_hash FROM users WHERE id=%s", (user["id"],))
            if not check_password_hash(row["password_hash"], old_password):
                flash("Your current password is incorrect.")
            elif len(new_password) < 8:
                flash("Your new password must contain at least 8 characters.")
            else:
                db.execute(
                    "UPDATE users SET password_hash=%s WHERE id=%s",
                    (generate_password_hash(new_password), user["id"]),
                )
                flash("Your password has been updated.")
    return render_page("account.html")


# ------------------------------ Seller onboarding -------------------------

def error_hint(exc):
    text = type(exc).__name__
    if os.environ.get("SHOW_ERRORS") == "1":
        text += ": " + (str(exc).strip().splitlines() or [""])[0][:200]
    return text


def clean_facebook_url(value):
    value = (value or "").strip()
    if value and not value.lower().startswith(("http://", "https://")):
        value = "https://" + value
    host = (urlparse(value).hostname or "").lower()
    if host.endswith(("facebook.com", "fb.com", "fb.me")):
        return value[:300]
    return ""


@app.route("/sell/apply", methods=["GET", "POST"])
@login_required
def sell_apply():
    user = current_user()
    with Database() as db:
        existing = db.one("SELECT status FROM sellers WHERE user_id=%s", (user["id"],))
    if existing and existing["status"] in ("pending", "approved"):
        return redirect(url_for("sell_status"))
    if request.method == "POST":
        require_csrf()
        facebook = clean_facebook_url(request.form.get("facebook_url", ""))
        nrc = request.form.get("nrc_number", "").strip()[:40]
        if not facebook:
            flash("Enter your Facebook profile link (it should look like facebook.com/yourname).")
        elif len(nrc) < 5:
            flash("Enter your NRC number.")
        else:
            try:
                nrc_key = upload_image(request.files.get("nrc_photo"), private=True, max_bytes=KYC_MAX_BYTES)
                selfie_key = upload_image(request.files.get("selfie"), private=True, max_bytes=KYC_MAX_BYTES)
                if not nrc_key or not selfie_key:
                    raise ValueError("Upload both your NRC photo and your face photo.")
                with Database() as db:
                    db.execute(
                        """INSERT INTO sellers(user_id,facebook_url,nrc_number,nrc_photo_key,selfie_key,status,note)
                           VALUES(%s,%s,%s,%s,%s,'pending',NULL)
                           ON CONFLICT(user_id) DO UPDATE SET facebook_url=EXCLUDED.facebook_url,
                           nrc_number=EXCLUDED.nrc_number,nrc_photo_key=EXCLUDED.nrc_photo_key,
                           selfie_key=EXCLUDED.selfie_key,status='pending',note=NULL""",
                        (user["id"], facebook, nrc, nrc_key, selfie_key),
                    )
                flash("Your seller application has been submitted.")
                return redirect(url_for("sell_status"))
            except ValueError as exc:       # includes StorageError
                flash(str(exc))
            except Exception as exc:
                app.logger.exception("Seller application failed")
                flash(f"We could not save your application ({error_hint(exc)}). Please try again in a minute.")
    rejected = bool(existing and existing["status"] == "rejected")
    return render_page("sell_apply.html", rejected=rejected)


@app.route("/sell/status")
@login_required
def sell_status():
    user = current_user()
    with Database() as db:
        seller = db.one("SELECT status,note FROM sellers WHERE user_id=%s", (user["id"],))
    if not seller:
        return redirect(url_for("sell_apply"))
    if seller["status"] == "rejected":
        reason = f" Reason: {seller['note']}" if seller["note"] else ""
        flash("Your seller application was not approved." + reason + " You can apply again.")
        return redirect(url_for("sell_apply"))
    return render_page("sell_status.html", status="approved" if seller["status"] == "approved" else "pending")


@app.route("/sell/new", methods=["GET", "POST"])
@seller_required
def sell_new():
    if request.method == "POST":
        require_csrf()
        user = current_user()
        game = request.form.get("game", "").upper()
        valid, data = parse_listing_form(request.form)
        files = [f for f in request.files.getlist("images") if f and f.filename][:MAX_IMAGES]
        if game not in GAMES or not valid:
            flash("Check the game, title, level and price. Price must be greater than zero.")
        elif not files:
            flash("Add at least one screenshot of the account.")
        else:
            try:
                keys = [upload_image(f) for f in files]
                with Database() as db:
                    row = db.one(
                        """INSERT INTO listings(seller_id,game,title,description,price,image_key,status,tier,level,skins,weapons)
                           VALUES(%s,%s,%s,%s,%s,%s,'pending',%s,%s,%s,%s) RETURNING id""",
                        (user["id"], game, data["title"], data["description"], data["price"], keys[0],
                         data["tier"], data["level"] or None, data["skins"], data["weapons"]),
                    )
                    for pos, key in enumerate(keys):
                        db.execute(
                            "INSERT INTO listing_images(listing_id,image_key,position) VALUES(%s,%s,%s)",
                            (row["id"], key, pos),
                        )
                flash("Listing submitted. It will appear once an admin approves it.")
                return redirect(url_for("dashboard"))
            except ValueError as exc:       # includes StorageError
                flash(str(exc))
            except Exception as exc:
                app.logger.exception("Create listing failed")
                flash(f"Could not publish your listing ({error_hint(exc)}). Please try again.")
    return render_page("sell_new.html", games=GAMES)


def listing_for_editing(listing_id):
    """Return (listing, user) if the current visitor may edit it, else abort."""
    user = current_user()
    if not user and not is_admin():
        abort(403)
    with Database() as db:
        listing = db.one("SELECT * FROM listings WHERE id=%s", (listing_id,))
    if not listing:
        abort(404)
    if not is_admin() and listing["seller_id"] != user["id"]:
        abort(403)
    return listing, user


@app.route("/sell/<int:listing_id>/edit", methods=["GET", "POST"])
def sell_edit(listing_id):
    if not current_user() and not is_admin():
        flash("Please log in to continue.")
        return redirect(url_for("login", next=request.path))
    listing, _user = listing_for_editing(listing_id)
    if request.method == "POST":
        require_csrf()
        valid, data = parse_listing_form(request.form)
        if not valid:
            flash("Enter a valid title, level and price.")
        else:
            with Database() as db:
                db.execute(
                    """UPDATE listings SET title=%s,description=%s,price=%s,tier=%s,level=%s,skins=%s,weapons=%s
                       WHERE id=%s""",
                    (data["title"], data["description"], data["price"], data["tier"],
                     data["level"] or None, data["skins"], data["weapons"], listing_id),
                )
            flash("Listing updated.")
            return redirect(url_for("listing_detail", listing_id=listing_id))
    return render_page("sell_edit.html", l=listing)


@app.route("/sell/<int:listing_id>/remove", methods=["POST"])
def sell_remove(listing_id):
    require_csrf()
    listing_for_editing(listing_id)
    with Database() as db:
        db.execute("UPDATE listings SET status='removed' WHERE id=%s", (listing_id,))
    flash("Listing removed.")
    return redirect(url_for("admin_dashboard") if is_admin() else url_for("home"))


# ------------------------------ Dashboard / orders -------------------------

@app.route("/my")
@login_required
def dashboard():
    user = current_user()
    with Database() as db:
        orders = db.all(
            "SELECT * FROM orders WHERE buyer_id=%s OR seller_id=%s ORDER BY created_at DESC",
            (user["id"], user["id"]),
        )
        listings = db.all(
            "SELECT * FROM listings WHERE seller_id=%s ORDER BY created_at DESC",
            (user["id"],),
        )
        earnings = db.one(
            """SELECT
               COALESCE(SUM(CASE WHEN payout_status='held' AND status='completed' THEN amount ELSE 0 END),0) AS held,
               COALESCE(SUM(CASE WHEN payout_status='released' THEN amount ELSE 0 END),0) AS released
               FROM orders WHERE seller_id=%s""",
            (user["id"],),
        )
    return render_page("my.html", orders=orders, listings=listings, earn=earnings)


@app.route("/buy/<int:listing_id>", methods=["POST"])
@login_required
def buy(listing_id):
    require_csrf()
    user = current_user()
    with Database() as db:
        listing = db.one(
            """SELECT l.*,u.banned FROM listings l JOIN users u ON u.id=l.seller_id
               WHERE l.id=%s FOR UPDATE OF l""",
            (listing_id,),
        )
        if not listing or listing["status"] != "active" or listing["banned"]:
            flash("This listing is no longer available.")
            return redirect(url_for("home"))
        if listing["seller_id"] == user["id"]:
            flash("You cannot buy your own listing.")
            return redirect(url_for("listing_detail", listing_id=listing_id))
        # Stop two buyers paying for the same account at the same time.
        open_order = db.one(
            """SELECT id,buyer_id FROM orders WHERE listing_id=%s AND (
                 status IN ('paid','delivered','disputed')
                 OR (status='awaiting_payment' AND created_at >= NOW() - (%s * INTERVAL '1 minute')))
               ORDER BY id DESC LIMIT 1""",
            (listing_id, ORDER_EXPIRY_MINUTES),
        )
        if open_order:
            if open_order["buyer_id"] == user["id"]:
                return redirect(url_for("order_detail", order_id=open_order["id"]))
            flash("Another buyer is already purchasing this account. Please check again later.")
            return redirect(url_for("listing_detail", listing_id=listing_id))
        order = db.one(
            "INSERT INTO orders(listing_id,buyer_id,seller_id,title,amount) VALUES(%s,%s,%s,%s,%s) RETURNING id",
            (listing_id, user["id"], listing["seller_id"], listing["title"], listing["price"]),
        )
    flash("Order created. Follow the payment instructions shown on your order page.")
    return redirect(url_for("order_detail", order_id=order["id"]))


@app.route("/order/<int:order_id>", methods=["GET", "POST"])
def order_detail(order_id):
    user = current_user()
    if not user and not is_admin():
        flash("Please log in to continue.")
        return redirect(url_for("login", next=request.path))
    order = get_order(order_id)
    if not order:
        abort(404)
    if not order_access(order, user):
        abort(403)
    if request.method == "POST":
        require_csrf()
        if not user:                      # the admin panel can read orders but not chat
            abort(403)
        body = request.form.get("body", "").strip()
        if not body or len(body) > 2000:
            flash("Write a message of up to 2,000 characters.")
        else:
            with Database() as db:
                db.execute(
                    "INSERT INTO messages(order_id,sender_id,body) VALUES(%s,%s,%s)",
                    (order_id, user["id"], body),
                )
            return redirect(url_for("order_detail", order_id=order_id))
    with Database() as db:
        messages = db.all(
            """SELECT m.*,u.name FROM messages m JOIN users u ON u.id=m.sender_id
               WHERE m.order_id=%s ORDER BY m.created_at ASC""",
            (order_id,),
        )
        dispute = db.one("SELECT * FROM disputes WHERE order_id=%s", (order_id,))
        review = db.one(
            "SELECT * FROM reviews WHERE order_id=%s AND buyer_id=%s",
            (order_id, user["id"] if user else 0),
        )
    return render_page("order.html", o=order, msgs=messages, dispute=dispute, review=review)


@app.route("/order/<int:order_id>/delivered", methods=["POST"])
@login_required
def order_delivered(order_id):
    require_csrf()
    user = current_user()
    with Database() as db:
        order = db.one("SELECT * FROM orders WHERE id=%s FOR UPDATE", (order_id,))
        if not order:
            abort(404)
        if order["seller_id"] != user["id"] or order["status"] != "paid":
            abort(403)
        db.execute("UPDATE orders SET status='delivered',updated_at=NOW() WHERE id=%s", (order_id,))
    flash("Marked as delivered. The buyer can now verify the account.")
    return redirect(url_for("order_detail", order_id=order_id))


@app.route("/order/<int:order_id>/confirm", methods=["POST"])
@login_required
def order_confirm(order_id):
    require_csrf()
    user = current_user()
    with Database() as db:
        order = db.one("SELECT * FROM orders WHERE id=%s FOR UPDATE", (order_id,))
        if not order:
            abort(404)
        if order["buyer_id"] != user["id"] or order["status"] != "delivered":
            abort(403)
        db.execute(
            """UPDATE orders SET status='completed',payout_status='held',
               payout_release_at=NOW() + (%s * INTERVAL '1 day'),updated_at=NOW() WHERE id=%s""",
            (PAYOUT_HOLD_DAYS, order_id),
        )
        db.execute("UPDATE listings SET status='sold' WHERE id=%s", (order["listing_id"],))
    flash("Order completed. Seller payout is now in its holding period.")
    return redirect(url_for("order_detail", order_id=order_id))


@app.route("/order/<int:order_id>/dispute", methods=["POST"])
@login_required
def order_dispute(order_id):
    require_csrf()
    user = current_user()
    reason = request.form.get("reason", "").strip()[:3000]
    order = get_order(order_id)
    if not order or user["id"] not in (order["buyer_id"], order["seller_id"]):
        abort(403)
    if order["status"] not in ("paid", "delivered", "completed") or order["payout_status"] == "released":
        flash("This order can no longer be disputed.")
        return redirect(url_for("order_detail", order_id=order_id))
    if len(reason) < 10:
        flash("Please explain the problem in at least 10 characters.")
        return redirect(url_for("order_detail", order_id=order_id))
    with Database() as db:
        db.execute(
            """INSERT INTO disputes(order_id,opened_by,reason) VALUES(%s,%s,%s)
               ON CONFLICT(order_id) DO NOTHING""",
            (order_id, user["id"], reason),
        )
        db.execute("UPDATE orders SET status='disputed',updated_at=NOW() WHERE id=%s", (order_id,))
    flash("Your dispute has been sent to the admin team.")
    return redirect(url_for("order_detail", order_id=order_id))


@app.route("/order/<int:order_id>/review", methods=["POST"])
@login_required
def order_review(order_id):
    require_csrf()
    user = current_user()
    order = get_order(order_id)
    if not order or order["buyer_id"] != user["id"] or order["status"] != "completed":
        abort(403)
    try:
        rating = int(request.form.get("rating", "5"))
    except ValueError:
        rating = 0
    comment = request.form.get("comment", "").strip()[:1000]
    if rating not in range(1, 6):
        flash("Choose a rating from 1 to 5.")
    else:
        with Database() as db:
            db.execute(
                """INSERT INTO reviews(order_id,seller_id,buyer_id,rating,comment)
                   VALUES(%s,%s,%s,%s,%s) ON CONFLICT(order_id) DO NOTHING""",
                (order_id, order["seller_id"], user["id"], rating, comment),
            )
        flash("Thank you for reviewing the seller.")
    return redirect(url_for("order_detail", order_id=order_id))


# ------------------------------ Admin panel ---------------------------------

@app.route("/admin")
@admin_required
def admin_dashboard():
    term = request.args.get("u", "").strip()[:100]
    with Database() as db:
        stats = {
            "users": db.one("SELECT COUNT(*) AS n FROM users")["n"],
            "pending": db.one("SELECT COUNT(*) AS n FROM sellers WHERE status='pending'")["n"],
            "active": db.one("SELECT COUNT(*) AS n FROM listings WHERE status='active'")["n"],
            "open_disputes": db.one("SELECT COUNT(*) AS n FROM disputes WHERE status='open'")["n"],
            "volume": db.one("SELECT COALESCE(SUM(amount),0) AS n FROM orders WHERE status='completed'")["n"],
            "held": db.one("SELECT COALESCE(SUM(amount),0) AS n FROM orders WHERE payout_status='held' AND status='completed'")["n"],
        }
        pending_listings = db.all(
            """SELECT l.id,l.title,l.game,l.price,l.tier,l.level,u.name AS seller_name FROM listings l
               JOIN users u ON u.id=l.seller_id WHERE l.status='pending' ORDER BY l.created_at ASC"""
        )
        live_listings = db.all(
            """SELECT l.id,l.title,l.game,l.price,l.featured,l.premium,u.name AS seller_name FROM listings l
               JOIN users u ON u.id=l.seller_id WHERE l.status='active' ORDER BY l.created_at DESC LIMIT 40"""
        )
        sellers = db.all(
            """SELECT u.id AS user_id,u.name,u.phone,s.status FROM sellers s
               JOIN users u ON u.id=s.user_id WHERE s.status='pending' ORDER BY s.created_at ASC"""
        )
        orders = db.all(
            """SELECT o.*,b.name AS buyer_name,s.name AS seller_name FROM orders o
               JOIN users b ON b.id=o.buyer_id JOIN users s ON s.id=o.seller_id
               ORDER BY o.created_at DESC LIMIT 100"""
        )
        disputes = db.all(
            """SELECT d.*,o.title FROM disputes d JOIN orders o ON o.id=d.order_id
               ORDER BY d.created_at DESC LIMIT 100"""
        )
        if term:
            users = db.all(
                """SELECT id,name,phone,role,banned FROM users
                   WHERE name ILIKE %s OR phone ILIKE %s ORDER BY created_at DESC LIMIT 100""",
                (f"%{term}%", f"%{term}%"),
            )
        else:
            users = db.all("SELECT id,name,phone,role,banned FROM users ORDER BY created_at DESC LIMIT 100")
    return render_page(
        "admin.html", stats=stats, sellers=sellers, pending_listings=pending_listings,
        live_listings=live_listings, orders=orders, disputes=disputes, users=users,
        term=term, now=datetime.now(timezone.utc),
    )


@app.route("/admin/listing/<int:listing_id>/<action>", methods=["POST"])
@admin_required
def admin_listing_action(listing_id, action):
    require_csrf()
    with Database() as db:
        if not db.one("SELECT id FROM listings WHERE id=%s", (listing_id,)):
            abort(404)
        if action == "approve":
            db.execute("UPDATE listings SET status='active',reject_note=NULL WHERE id=%s", (listing_id,))
        elif action == "reject":
            note = request.form.get("note", "").strip()[:300]
            db.execute("UPDATE listings SET status='rejected',reject_note=%s WHERE id=%s", (note, listing_id))
        elif action == "feature":
            db.execute("UPDATE listings SET featured=NOT featured WHERE id=%s", (listing_id,))
        elif action == "premium":
            db.execute("UPDATE listings SET premium=NOT premium WHERE id=%s", (listing_id,))
        elif action == "remove":
            db.execute("UPDATE listings SET status='removed' WHERE id=%s", (listing_id,))
        else:
            abort(404)
    flash("Listing updated.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/kyc/<int:user_id>")
@admin_required
def admin_kyc(user_id):
    with Database() as db:
        seller = db.one(
            """SELECT s.*,u.name,u.phone FROM sellers s JOIN users u ON u.id=s.user_id
               WHERE s.user_id=%s""",
            (user_id,),
        )
    if not seller:
        abort(404)
    # Signed image links expire after five minutes, as the page says.
    return render_page("kyc.html", s=seller)


def set_seller_status(user_id, status):
    with Database() as db:
        if not db.one("SELECT user_id FROM sellers WHERE user_id=%s", (user_id,)):
            abort(404)
        note = request.form.get("note", "").strip()[:500] if status == "rejected" else None
        db.execute("UPDATE sellers SET status=%s,note=%s WHERE user_id=%s", (status, note, user_id))


@app.route("/admin/seller/<int:user_id>/approve", methods=["POST"])
@admin_required
def admin_seller_approve(user_id):
    require_csrf()
    set_seller_status(user_id, "approved")
    flash("Seller approved.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/seller/<int:user_id>/reject", methods=["POST"])
@admin_required
def admin_seller_reject(user_id):
    require_csrf()
    set_seller_status(user_id, "rejected")
    flash("Seller application rejected.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/order/<int:order_id>/mark-paid", methods=["POST"])
@admin_required
def admin_mark_paid(order_id):
    require_csrf()
    with Database() as db:
        order = db.one("SELECT * FROM orders WHERE id=%s FOR UPDATE", (order_id,))
        if not order or order["status"] != "awaiting_payment":
            flash("This order cannot be marked as paid.")
        else:
            db.execute("UPDATE orders SET status='paid',updated_at=NOW() WHERE id=%s", (order_id,))
            flash("Payment marked as received. Verify the money in your own account before using this action.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/order/<int:order_id>/cancel", methods=["POST"])
@admin_required
def admin_cancel_order(order_id):
    require_csrf()
    with Database() as db:
        db.execute(
            """UPDATE orders SET status='cancelled',updated_at=NOW()
               WHERE id=%s AND status='awaiting_payment'""",
            (order_id,),
        )
    flash("Order cancelled if it was still awaiting payment.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/order/<int:order_id>/complete", methods=["POST"])
@admin_required
def admin_complete_dispute(order_id):
    require_csrf()
    with Database() as db:
        order = db.one("SELECT * FROM orders WHERE id=%s FOR UPDATE", (order_id,))
        if not order or order["status"] != "disputed":
            flash("This order is not disputed.")
        else:
            db.execute(
                """UPDATE orders SET status='completed',payout_status='held',
                   payout_release_at=NOW() + (%s * INTERVAL '1 day'),updated_at=NOW() WHERE id=%s""",
                (PAYOUT_HOLD_DAYS, order_id),
            )
            db.execute("UPDATE listings SET status='sold' WHERE id=%s", (order["listing_id"],))
            db.execute(
                "UPDATE disputes SET status='resolved',resolution='Resolved in seller favour',resolved_at=NOW() WHERE order_id=%s",
                (order_id,),
            )
            flash("Dispute resolved in seller's favour.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/order/<int:order_id>/refund", methods=["POST"])
@admin_required
def admin_refund(order_id):
    require_csrf()
    with Database() as db:
        order = db.one("SELECT * FROM orders WHERE id=%s FOR UPDATE", (order_id,))
        if not order or order["status"] not in ("paid", "delivered", "disputed"):
            flash("This order cannot be refunded from its current status.")
        else:
            db.execute(
                "UPDATE orders SET status='refunded',payout_status='refunded',updated_at=NOW() WHERE id=%s",
                (order_id,),
            )
            db.execute("UPDATE listings SET status='active' WHERE id=%s AND status='sold'", (order["listing_id"],))
            db.execute(
                "UPDATE disputes SET status='resolved',resolution='Refunded by administrator',resolved_at=NOW() WHERE order_id=%s",
                (order_id,),
            )
            flash("Order marked refunded. Remember to make the actual refund separately.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/order/<int:order_id>/release", methods=["POST"])
@admin_required
def admin_release_payout(order_id):
    require_csrf()
    with Database() as db:
        order = db.one("SELECT * FROM orders WHERE id=%s FOR UPDATE", (order_id,))
        ready = (
            order
            and order["status"] == "completed"
            and order["payout_status"] == "held"
            and order["payout_release_at"]
            and order["payout_release_at"] <= datetime.now(timezone.utc)
        )
        if not ready:
            flash("Payout is not ready to be released.")
        else:
            db.execute("UPDATE orders SET payout_status='released',updated_at=NOW() WHERE id=%s", (order_id,))
            flash("Payout marked as released. Send the seller's payment separately.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/dispute/<int:dispute_id>/resolve", methods=["POST"])
@admin_required
def admin_resolve_dispute(dispute_id):
    require_csrf()
    resolution = request.form.get("resolution", "").strip()[:1000]
    if not resolution:
        flash("Enter a resolution.")
        return redirect(url_for("admin_dashboard"))
    with Database() as db:
        if not db.one("SELECT id FROM disputes WHERE id=%s", (dispute_id,)):
            abort(404)
        db.execute(
            "UPDATE disputes SET status='resolved',resolution=%s,resolved_at=NOW() WHERE id=%s",
            (resolution, dispute_id),
        )
    # The resolution is only recorded; use the order buttons to refund or pay the seller.
    flash("Dispute resolution saved. Use the order controls to decide the payment outcome.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/user/<int:user_id>/<action>", methods=["POST"])
@admin_required
def admin_user_action(user_id, action):
    require_csrf()
    if action not in ("ban", "unban"):
        abort(404)
    with Database() as db:
        db.execute("UPDATE users SET banned=%s WHERE id=%s", (action == "ban", user_id))
    flash("User suspended." if action == "ban" else "User restored.")
    return redirect(url_for("admin_dashboard"))


# ------------------------------ Error pages ---------------------------------

@app.errorhandler(400)
def bad_request(error):
    message = getattr(error, "description", None) or "That request could not be processed."
    return error_page(message, 400)


@app.errorhandler(403)
def forbidden(error):
    return error_page("You don't have permission to access this page.", 403)


@app.errorhandler(404)
def not_found(error):
    return error_page("The page or listing could not be found.", 404)


@app.errorhandler(413)
def too_large(error):
    flash("That upload is too large. The maximum total upload size is 32 MB.")
    return redirect(request.referrer or url_for("home"))


@app.errorhandler(500)
def server_error(error):
    detail = ""
    if is_admin():                      # only the logged-in admin sees the technical reason
        original = getattr(error, "original_exception", None) or error
        detail = f" [{type(original).__name__}: {original}]"
    return error_page("Something went wrong. Please try again." + detail, 500)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
