"""
ZedGames Flask backend (single file, with the v2 gaming theme built in).
Keep this file beside pages.py.

Render environment variables:
  DATABASE_URL, SECRET_KEY, ADMIN_PHONE, ADMIN_PASSWORD,
  B2_KEY_ID, B2_APPLICATION_KEY, B2_BUCKET, B2_ENDPOINT

Install: Flask gunicorn psycopg2-binary boto3
Start command: gunicorn app:app
"""

import os
import re
import math
import uuid
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps
from urllib.parse import urlencode

import boto3
import psycopg2
from psycopg2.extras import RealDictCursor
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from botocore.config import Config
from botocore.exceptions import ClientError
from flask import (
    Flask, request, redirect, url_for, session, flash,
    render_template_string, abort
)

try:
    from pages import TEMPLATES
except ImportError as exc:
    raise RuntimeError("pages.py must be in the same folder as app.py.") from exc

# ------------------------------ Gaming theme (v2) ---------------------------
EXTRA_CSS = r'''
/* ---------- ZedGames v2 ---------- */
.two{display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media(max-width:700px){.two{grid-template-columns:1fr}}
body{
background-image:linear-gradient(#9561ff0c 1px,transparent 1px),linear-gradient(90deg,#9561ff0c 1px,transparent 1px),
radial-gradient(ellipse at 85% 0%,#6a2dd244,transparent 42%),radial-gradient(ellipse at 0% 40%,#d45cff14,transparent 38%);
background-size:46px 46px,46px 46px,auto,auto;background-attachment:fixed}
.top{top:0;padding:12px 12px 0;background:transparent;border-bottom:0;backdrop-filter:none}
.bar{height:62px;padding:0 10px 0 16px;border-radius:20px;background:#140e2494;
backdrop-filter:blur(22px) saturate(150%);border:1px solid #ffffff1f;box-shadow:0 14px 40px #0007,inset 0 1px #ffffff14}
.links .cta{animation:glow 3s ease-in-out infinite}
@keyframes glow{50%{box-shadow:0 0 30px #9561ffb0}}
button:not(.ghost):not(.bad):not(.ok):hover,.btn:not(.ghost):hover{box-shadow:0 0 0 1px #c3a4ff66,0 8px 34px #9561ffa0}
main{padding-top:26px}
/* hero */
.hero2{position:relative;overflow:hidden;text-align:center;padding:78px 22px 52px;border-radius:30px;
border:1px solid #ffffff1a;background:linear-gradient(130deg,#1f1138ee,#130c24 55%,#2a1148ee);box-shadow:var(--shadow)}
.hero2:before{content:"";position:absolute;inset:-40%;background:conic-gradient(from 0deg,transparent,#9561ff30,transparent 30%,#d45cff25,transparent 60%);animation:spin 18s linear infinite}
.hero2>*{position:relative;z-index:1}
@keyframes spin{to{transform:rotate(360deg)}}
.live{display:inline-flex;align-items:center;gap:8px;padding:6px 13px;border-radius:99px;font-size:11px;font-weight:700;letter-spacing:1px;background:#37d99a15;color:var(--green);border:1px solid #37d99a40}
.live i{width:7px;height:7px;border-radius:50%;background:var(--green);animation:pulse 1.6s infinite}
@keyframes pulse{50%{opacity:.25;transform:scale(1.6)}}
.hero2 h1{max-width:820px;margin:18px auto 12px;font-size:clamp(36px,7vw,68px);line-height:1.05}
.hero2 p{max-width:560px;margin:0 auto 26px;color:#b9adc9;font-size:16px}
.orb{position:absolute!important;font-size:44px;opacity:.5;animation:float 6s ease-in-out infinite;z-index:0!important}
.orb.a{left:6%;top:18%}.orb.b{right:7%;top:30%;animation-delay:-2s}.orb.c{left:12%;bottom:12%;animation-delay:-4s;font-size:32px}
@keyframes float{50%{transform:translateY(-16px) rotate(6deg)}}
/* game tiles */
.tile{min-height:170px;background-size:cover}
.tile:after{content:"";position:absolute;right:-30px;bottom:-30px;width:140px;height:140px;border-radius:50%;background:#ffffff14;filter:blur(2px);transition:.3s}
.tile:hover:after{transform:scale(1.4)}
.tile .emo{font-size:42px;margin-bottom:6px}
/* horizontal rows */
.hrow{display:flex;gap:16px;overflow-x:auto;scroll-snap-type:x mandatory;padding:6px 2px 18px;scrollbar-width:thin;scrollbar-color:#9561ff55 transparent}
.hrow .lc{flex:0 0 262px;scroll-snap-align:start}
@media(max-width:560px){.hrow .lc{flex-basis:205px}.hero2{padding:56px 16px 36px}.orb{display:none}}
.lc:hover{box-shadow:0 0 0 1px #9561ff,0 18px 44px #7038eb55}
.pricetag{position:absolute;right:10px;bottom:10px;padding:5px 11px;border-radius:99px;font-weight:800;font-size:13px;background:#090713d0;backdrop-filter:blur(8px);border:1px solid #9561ff66;color:#e1ccff}
.thumb:after{content:"";position:absolute;inset:auto 0 0;height:55%;background:linear-gradient(transparent,#110e1ecc);pointer-events:none}
.thumb .gt,.thumb .pricetag{z-index:2}
.row-title{display:flex;align-items:center;gap:10px}
.row-title:before{content:"";width:5px;height:24px;border-radius:4px;background:linear-gradient(var(--purple),var(--pink))}
.trust{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:30px 0}
@media(max-width:700px){.trust{grid-template-columns:1fr}}
/* toasts */
.toasts{position:fixed;top:92px;right:16px;z-index:100;display:flex;flex-direction:column;gap:10px;max-width:min(380px,calc(100% - 32px))}
.toast{padding:14px 18px;border-radius:14px;background:#1a1230ee;backdrop-filter:blur(16px);border:1px solid #9561ff66;
box-shadow:0 0 28px #9561ff44,0 14px 34px #0008;color:#f1e8ff;animation:tin .4s ease both;transition:.4s}
.toast.out{opacity:0;transform:translateX(40px)}
@keyframes tin{from{opacity:0;transform:translateX(40px)}}
/* scroll reveal (added by JS only) */
.rv{opacity:0;transform:translateY(20px);transition:opacity .6s,transform .6s}
.rv.in{opacity:1;transform:none}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}.rv{opacity:1;transform:none}}
'''

TOAST = r'''<div class="toasts">{% for m in get_flashed_messages() %}<div class="toast">✦ {{m}}</div>{% endfor %}</div>'''

SCRIPT = r'''<script>
document.querySelectorAll('.toast').forEach(function(t,i){setTimeout(function(){t.classList.add('out');setTimeout(function(){t.remove()},450)},5000+i*600)});
if('IntersectionObserver' in window){
var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}})},{threshold:.08});
document.querySelectorAll('.lc,.card,.tile,.section-head').forEach(function(el){el.classList.add('rv');io.observe(el)});}
</script>'''

HOME = r'''{% extends "base.html" %}{% block body %}
{% macro card(l) %}
<a class="lc" href="/listing/{{l.id}}">
<div class="thumb">
{% if l.image_key %}<img src="{{file_url(l.image_key,3600)}}" alt="{{l.title}}" loading="lazy">
{% else %}<div class="ph {{'codm' if l.game=='CODM' else 'pubg'}}">{{'🎯' if l.game=='CODM' else '🪖'}}</div>{% endif %}
<span class="gt">{{'CODM' if l.game=='CODM' else 'PUBG Mobile'}}</span>
<span class="pricetag">K{{'%.2f'|format(l.price)}}</span>
</div>
<div class="lb">
<h3>{{l.title}}</h3>
<div class="row"><span class="ver">✔ {{l.seller_name}}</span><span class="ver">⭐ {{ '%.1f'|format(l.rating) if l.rating else 'New' }}</span></div>
</div></a>
{% endmacro %}
{% set browsing = game or term or lo or hi or page>1 %}
{% if not browsing %}
<section class="hero2">
<span class="orb a">🎯</span><span class="orb b">🪖</span><span class="orb c">🏆</span>
<span class="live"><i></i>ZAMBIA'S GAMING MARKETPLACE</span>
<h1>Level up with a <span class="gradient">stacked account.</span></h1>
<p>Legendary CODM and PUBG Mobile accounts from verified Zambian sellers. Real accounts, real players, protected orders.</p>
<form method="get" class="hsearch">
<input name="q" placeholder="Search legendary, mythic, rare skins, Conqueror...">
<button>⌕ Search</button>
</form>
<div class="chips"><span>✔ Verified sellers</span><span>🔒 Held payouts</span><span>⚖️ Dispute protection</span></div>
<div class="stats">
<div><b>{{stats.sellers}}</b>VERIFIED SELLERS</div>
<div><b>{{stats.active}}</b>LIVE LISTINGS</div>
<div><b>{{stats.sales}}</b>COMPLETED SALES</div>
</div>
</section>
<div class="tiles">
{% for g in games %}
<a class="tile {{'codm' if g=='CODM' else 'pubg'}}" href="/?game={{g}}">
<span class="emo">{{'🎯' if g=='CODM' else '🪖'}}</span>
<b>{{'Call of Duty: Mobile' if g=='CODM' else 'PUBG Mobile'}}</b><small>{{counts.get(g,0)}} accounts available →</small>
</a>
{% endfor %}
</div>
{% if premium %}
<div class="section-head"><h2 class="row-title">🔥 Premium accounts</h2><span class="mut">Swipe →</span></div>
<div class="hrow">{% for l in premium %}{{card(l)}}{% endfor %}</div>
{% endif %}
{% if latest %}
<div class="section-head"><h2 class="row-title">⚡ Just listed</h2><span class="mut">Swipe →</span></div>
<div class="hrow">{% for l in latest %}{{card(l)}}{% endfor %}</div>
{% endif %}
{% else %}
<form method="get" class="card" style="margin-bottom:20px">
<div class="two">
<div><label>Search listings</label><input name="q" value="{{term}}" placeholder="Search accounts..."></div>
<div class="two">
<div><label>Min price</label><input name="min" value="{{lo}}" placeholder="K"></div>
<div><label>Max price</label><input name="max" value="{{hi}}" placeholder="K"></div>
</div></div>
{% if game %}<input type="hidden" name="game" value="{{game}}">{% endif %}
<label>Sort by</label>
<select name="sort"><option value="new">Newest first</option><option value="low" {{'selected' if sort=='low'}}>Lowest price</option><option value="high" {{'selected' if sort=='high'}}>Highest price</option></select>
<button>Apply filters</button>
</form>
<div class="filters"><a href="/">Clear filters</a>{% for g in games %}<a class="{{'on' if game==g}}" href="/?game={{g}}">{{g}}</a>{% endfor %}</div>
{% endif %}
<div class="section-head"><h2 class="row-title">{{'Search results' if browsing else 'All accounts'}}</h2><span class="mut">{{total}} listings</span></div>
<div class="grid">
{% for l in listings %}{{card(l)}}
{% else %}
<div class="card" style="grid-column:1/-1;text-align:center;padding:45px">
<div style="font-size:40px">🎮</div><h3>No accounts found</h3>
<p class="mut">Try a different search or check back soon.</p>
<a href="/" class="btn ghost">Browse all</a>
</div>
{% endfor %}
</div>
{% if pages>1 %}
<div class="filters" style="justify-content:center;margin:25px">
{% if page>1 %}<a href="?{{request.args|urlencode_without_page}}page={{page-1}}">← Previous</a>{% endif %}
<span class="mut">Page {{page}} of {{pages}}</span>
{% if page<pages %}<a href="?{{request.args|urlencode_without_page}}page={{page+1}}">Next →</a>{% endif %}
</div>{% endif %}
{% if not browsing %}
<div class="trust">
<div class="card"><b style="font-size:26px">🔎</b><h3>Find your account</h3><p class="mut">Browse by game, price and seller rating.</p></div>
<div class="card"><b style="font-size:26px">🔒</b><h3>Order protected</h3><p class="mut">Payouts to sellers are held after delivery so buyers can check the account.</p></div>
<div class="card"><b style="font-size:26px">⚖️</b><h3>Dispute help</h3><p class="mut">Problem with an order? Report it and our admins step in.</p></div>
</div>
<div class="banner"><h3>Have a stacked account?</h3><p>Get verified and start selling to gamers across Zambia.</p><a class="btn" href="/sell/apply">Become a seller →</a></div>
{% endif %}
{% endblock %}
'''


def apply_theme(T):
    """Call once after importing TEMPLATES from pages.py."""
    base = T["base.html"]
    base = base.replace("</style>", EXTRA_CSS + "</style>", 1)
    base = base.replace(
        '{% for m in get_flashed_messages() %}<div class="flash">✦ {{m}}</div>{% endfor %}', TOAST
    )
    base = base.replace("</body>", SCRIPT + "</body>", 1)
    T["base.html"] = base
    T["home.html"] = HOME


apply_theme(TEMPLATES)


# ------------------------------ Configuration ------------------------------

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("COOKIE_SECURE", "true").lower() == "true"

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
ADMIN_PHONE = os.environ.get("ADMIN_PHONE", "").strip()
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
B2_KEY_ID = os.environ.get("B2_KEY_ID", "")
B2_APPLICATION_KEY = os.environ.get("B2_APPLICATION_KEY", "")
B2_BUCKET = os.environ.get("B2_BUCKET", "zedgames")
B2_ENDPOINT = os.environ.get("B2_ENDPOINT", "https://s3.eu-central-003.backblazeb2.com")

GAMES = ("CODM", "PUBG")
IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
PAYOUT_HOLD_DAYS = 7
ORDER_EXPIRY_MINUTES = 30
AUTO_CONFIRM_HOURS = 48
_db_ready = False
_s3 = None


# ------------------------------ Database ------------------------------------

def db_connect():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is missing in Render → Environment.")
    return psycopg2.connect(
        DATABASE_URL,
        sslmode="require" if ("dpg-" in DATABASE_URL or "render.com" in DATABASE_URL) else "prefer",
        cursor_factory=RealDictCursor,
        connect_timeout=15,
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


def init_database():
    global _db_ready
    if _db_ready:
        return
    schema = [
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
        "CREATE INDEX IF NOT EXISTS listings_status_created_idx ON listings(status, created_at DESC)",
        "CREATE INDEX IF NOT EXISTS orders_buyer_idx ON orders(buyer_id, created_at DESC)",
        "CREATE INDEX IF NOT EXISTS orders_seller_idx ON orders(seller_id, created_at DESC)",
    ]
    with Database() as db:
        for statement in schema:
            db.execute(statement)
        # Create the first administrator once, or restore admin role for configured phone.
        if ADMIN_PHONE and ADMIN_PASSWORD:
            admin_phone = phone_normalise(ADMIN_PHONE)
            admin = db.one("SELECT id FROM users WHERE phone=%s", (admin_phone,))
            if not admin:
                db.execute(
                    "INSERT INTO users(name,phone,password_hash,role) VALUES(%s,%s,%s,'admin')",
                    ("ZedGames Admin", admin_phone, generate_password_hash(ADMIN_PASSWORD)),
                )
            else:
                db.execute("UPDATE users SET role='admin' WHERE phone=%s", (admin_phone,))
    _db_ready = True


@app.before_request
def before_request():
    init_database()
    # Expire unpaid orders and auto-confirm old deliveries.
    with Database() as db:
        db.execute(
            """UPDATE orders SET status='cancelled',updated_at=NOW()
               WHERE status='awaiting_payment'
               AND created_at < NOW() - (%s * INTERVAL '1 minute')""",
            (ORDER_EXPIRY_MINUTES,),
        )
        db.execute(
            """UPDATE orders o SET status='completed',payout_status='held',
               payout_release_at=NOW() + (%s * INTERVAL '1 day'),updated_at=NOW()
               WHERE o.status='delivered'
               AND o.updated_at < NOW() - (%s * INTERVAL '1 hour')
               AND NOT EXISTS (SELECT 1 FROM disputes d WHERE d.order_id=o.id AND d.status='open')""",
            (PAYOUT_HOLD_DAYS, AUTO_CONFIRM_HOURS),
        )


# ------------------------------ Backblaze storage ---------------------------

def storage_client():
    global _s3
    if not (B2_KEY_ID and B2_APPLICATION_KEY and B2_BUCKET and B2_ENDPOINT):
        return None
    if _s3 is None:
        _s3 = boto3.client(
            "s3",
            endpoint_url=B2_ENDPOINT,
            aws_access_key_id=B2_KEY_ID,
            aws_secret_access_key=B2_APPLICATION_KEY,
            region_name="eu-central-003",
            config=Config(signature_version="s3v4"),
        )
    return _s3


def upload_image(upload, private=False):
    if not upload or not upload.filename:
        return None
    filename = secure_filename(upload.filename)
    if "." not in filename or filename.rsplit(".", 1)[1].lower() not in IMAGE_EXTENSIONS:
        raise ValueError("Images must be JPG, PNG or WEBP.")
    client = storage_client()
    if not client:
        raise ValueError("Backblaze is not configured yet. Add the B2 settings in Render.")
    ext = filename.rsplit(".", 1)[1].lower()
    key = ("private/" if private else "listings/") + uuid.uuid4().hex + "." + ext
    client.upload_fileobj(
        upload, B2_BUCKET, key,
        ExtraArgs={"ContentType": upload.mimetype or "application/octet-stream"},
    )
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
    except ClientError:
        app.logger.exception("Could not create Backblaze download URL")
        return ""


# ------------------------------ Helpers / security -------------------------

def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)
    return session["_csrf"]


def require_csrf():
    expected = session.get("_csrf", "")
    supplied = request.form.get("csrf", "")
    if not expected or not supplied or not hmac.compare_digest(expected, supplied):
        abort(400, description="Your form session expired. Go back and try again.")


def current_user():
    uid = session.get("uid")
    if not uid:
        return None
    with Database() as db:
        user = db.one("SELECT id,name,phone,role,banned FROM users WHERE id=%s", (uid,))
    if not user or user["banned"]:
        session.clear()
        return None
    return user


def is_approved(user=None):
    user = user or current_user()
    if not user:
        return False
    if user["role"] == "admin":
        return True
    with Database() as db:
        seller = db.one("SELECT status FROM sellers WHERE user_id=%s", (user["id"],))
    return bool(seller and seller["status"] == "approved")


def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not current_user():
            flash("Please log in to continue.")
            return redirect(url_for("login", next=request.path))
        return fn(*args, **kwargs)
    return wrapped


def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        user = current_user()
        if not user or user["role"] != "admin":
            abort(403)
        return fn(*args, **kwargs)
    return wrapped


def seller_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        user = current_user()
        if not user:
            return redirect(url_for("login"))
        if not is_approved(user):
            flash("Your seller application must be approved before you can list accounts.")
            return redirect(url_for("sell_apply"))
        return fn(*args, **kwargs)
    return wrapped


def render_page(template_name, **context):
    user = current_user()
    context.setdefault("user", user)
    context.setdefault("is_approved", is_approved(user))
    context.setdefault("csrf_token", csrf_token)
    context.setdefault("file_url", file_url)
    context.setdefault("urlencode_without_page", urlencode_without_page)
    context.setdefault("request", request)

    from jinja2 import DictLoader

    app.jinja_loader = DictLoader(TEMPLATES)

    return app.jinja_env.get_template(template_name).render(**context)


def urlencode_without_page(args):
    values = args.to_dict(flat=True)
    values.pop("page", None)
    result = urlencode(values)
    return result + ("&" if result else "")


def seller_rating(seller_id):
    with Database() as db:
        row = db.one(
            "SELECT COALESCE(AVG(rating),0) AS avg,COUNT(*) AS n FROM reviews WHERE seller_id=%s",
            (seller_id,),
        )
    return {"avg": round(float(row["avg"] or 0), 1), "n": row["n"]}


def order_access(order, user):
    return user and (user["role"] == "admin" or user["id"] in (order["buyer_id"], order["seller_id"]))


def get_order(order_id):
    with Database() as db:
        return db.one(
            """SELECT o.*,b.name AS buyer_name,s.name AS seller_name
               FROM orders o JOIN users b ON b.id=o.buyer_id
               JOIN users s ON s.id=o.seller_id WHERE o.id=%s""",
            (order_id,),
        )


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
        params.extend([f"%{term}%", f"%{term}%", f"%{term}%"])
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
    order_by = "l.created_at DESC"
    if sort == "low":
        order_by = "l.price ASC,l.created_at DESC"
    elif sort == "high":
        order_by = "l.price DESC,l.created_at DESC"
    where = " AND ".join(conditions)
    page_size = 12
    premium, latest = [], []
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
        if not (game or term or lo or hi or page_no > 1):
            card_sql = f"""SELECT l.*,u.name AS seller_name,{RATING_SQL}
                FROM listings l JOIN users u ON u.id=l.seller_id
                WHERE l.status='active' AND u.banned=FALSE ORDER BY {{}} LIMIT 8"""
            premium = db.all(card_sql.format("l.price DESC"))
            latest = db.all(card_sql.format("l.created_at DESC"))
    counts = {r["game"]: r["n"] for r in count_rows}
    pages = max(1, math.ceil(total / page_size))
    return render_page(
        "home.html", listings=listings, games=GAMES, counts=counts, stats=stats,
        game=game, term=term, lo=lo, hi=hi, sort=sort,
        page=page_no, pages=pages, total=total, premium=premium, latest=latest,
    )


@app.route("/listing/<int:listing_id>")
def listing_detail(listing_id):
    with Database() as db:
        listing = db.one(
            """SELECT l.*,u.name AS seller_name,u.id AS seller_id,s.facebook_url
               FROM listings l JOIN users u ON u.id=l.seller_id
               LEFT JOIN sellers s ON s.user_id=u.id WHERE l.id=%s""",
            (listing_id,),
        )
    if not listing:
        abort(404)
    return render_page("listing.html", l=listing, rating=seller_rating(listing["seller_id"]))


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
                    """INSERT INTO users(name,phone,password_hash)
                       VALUES(%s,%s,%s) RETURNING id""",
                    (name, phone, generate_password_hash(password)),
                )
            session.clear()
            session["uid"] = user["id"]
            csrf_token()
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
            session.clear()
            session["uid"] = user["id"]
            csrf_token()
            destination = request.args.get("next", "")
            if not destination.startswith("/") or destination.startswith("//"):
                destination = url_for("home")
            return redirect(destination)
    return render_page("auth.html", mode="login")


@app.route("/logout")
def logout():
    session.clear()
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

@app.route("/sell/apply", methods=["GET", "POST"])
@login_required
def sell_apply():
    user = current_user()
    with Database() as db:
        existing = db.one("SELECT * FROM sellers WHERE user_id=%s", (user["id"],))
    if request.method == "POST":
        require_csrf()
        facebook = request.form.get("facebook_url", "").strip()
        nrc = request.form.get("nrc_number", "").strip()[:40]
        if not (facebook.startswith("https://") or facebook.startswith("http://")) or len(nrc) < 5:
            flash("Enter a valid Facebook profile link and NRC number.")
        else:
            try:
                nrc_key = upload_image(request.files.get("nrc_photo"), private=True)
                selfie_key = upload_image(request.files.get("selfie"), private=True)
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
            except ValueError as exc:
                flash(str(exc))
            except Exception:
                app.logger.exception("Seller application upload failed")
                flash("We could not submit your application. Check Backblaze settings and try again.")
    rejected = bool(existing and existing["status"] == "rejected")
    return render_page("sell_apply.html", rejected=rejected)


@app.route("/sell/status")
@login_required
def sell_status():
    user = current_user()
    with Database() as db:
        seller = db.one("SELECT status FROM sellers WHERE user_id=%s", (user["id"],))
    if seller and seller["status"] == "approved":
        status = "approved"
    else:
        status = "pending"
    return render_page("sell_status.html", status=status)


@app.route("/sell/new", methods=["GET", "POST"])
@seller_required
def sell_new():
    if request.method == "POST":
        require_csrf()
        game = request.form.get("game", "").upper()
        title = request.form.get("title", "").strip()[:120]
        description = request.form.get("description", "").strip()[:5000]
        try:
            price = float(request.form.get("price", "0"))
        except ValueError:
            price = 0
        if game not in GAMES or len(title) < 4 or price <= 0 or price > 10000000:
            flash("Check the game, title and price. Price must be greater than zero.")
        else:
            try:
                image_key = upload_image(request.files.get("image")) if request.files.get("image") else None
                with Database() as db:
                    db.execute(
                        """INSERT INTO listings(seller_id,game,title,description,price,image_key)
                           VALUES(%s,%s,%s,%s,%s,%s)""",
                        (current_user()["id"], game, title, description, price, image_key),
                    )
                flash("Your listing is now published.")
                return redirect(url_for("home"))
            except ValueError as exc:
                flash(str(exc))
            except Exception:
                app.logger.exception("Create listing failed")
                flash("Could not publish your listing. Please try again.")
    return render_page("sell_new.html", games=GAMES)


@app.route("/sell/<int:listing_id>/edit", methods=["GET", "POST"])
@login_required
def sell_edit(listing_id):
    user = current_user()
    with Database() as db:
        listing = db.one("SELECT * FROM listings WHERE id=%s", (listing_id,))
    if not listing:
        abort(404)
    if listing["seller_id"] != user["id"] and user["role"] != "admin":
        abort(403)
    if request.method == "POST":
        require_csrf()
        title = request.form.get("title", "").strip()[:120]
        description = request.form.get("description", "").strip()[:5000]
        try:
            price = float(request.form.get("price", "0"))
        except ValueError:
            price = 0
        if len(title) < 4 or price <= 0:
            flash("Enter a valid title and price.")
        else:
            with Database() as db:
                db.execute(
                    "UPDATE listings SET title=%s,description=%s,price=%s WHERE id=%s",
                    (title, description, price, listing_id),
                )
            flash("Listing updated.")
            return redirect(url_for("listing_detail", listing_id=listing_id))
    return render_page("sell_edit.html", l=listing)


@app.route("/sell/<int:listing_id>/remove", methods=["POST"])
@login_required
def sell_remove(listing_id):
    require_csrf()
    user = current_user()
    with Database() as db:
        listing = db.one("SELECT * FROM listings WHERE id=%s", (listing_id,))
        if not listing:
            abort(404)
        if listing["seller_id"] != user["id"] and user["role"] != "admin":
            abort(403)
        db.execute("UPDATE listings SET status='removed' WHERE id=%s", (listing_id,))
    flash("Listing removed.")
    return redirect(url_for("home"))


# ------------------------------ Dashboard / orders -------------------------

@app.route("/my")
@login_required
def dashboard():
    user = current_user()
    with Database() as db:
        orders = db.all(
            """SELECT o.*,o.title,o.amount FROM orders o
               WHERE o.buyer_id=%s OR o.seller_id=%s ORDER BY o.created_at DESC""",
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
        order = db.one(
            """INSERT INTO orders(listing_id,buyer_id,seller_id,title,amount)
               VALUES(%s,%s,%s,%s,%s) RETURNING id""",
            (listing_id, user["id"], listing["seller_id"], listing["title"], listing["price"]),
        )
    flash("Order created. Follow the payment instructions shown on your order page.")
    return redirect(url_for("order_detail", order_id=order["id"]))


@app.route("/order/<int:order_id>", methods=["GET", "POST"])
@login_required
def order_detail(order_id):
    user = current_user()
    order = get_order(order_id)
    if not order:
        abort(404)
    if not order_access(order, user):
        abort(403)
    if request.method == "POST":
        require_csrf()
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
        review = db.one("SELECT * FROM reviews WHERE order_id=%s AND buyer_id=%s", (order_id, user["id"]))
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
    if not order or not order_access(order, user) or user["role"] == "admin":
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


# ------------------------------ Admin ---------------------------------------

@app.route("/admin")
@admin_required
def admin_dashboard():
    user = current_user()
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
            users = db.all(
                "SELECT id,name,phone,role,banned FROM users ORDER BY created_at DESC LIMIT 100"
            )
    return render_page(
        "admin.html", stats=stats, sellers=sellers, orders=orders,
        disputes=disputes, users=users, term=term, now=datetime.now(timezone.utc),
    )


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
    # Signed URLs expire after five minutes, as stated in the page.
    return render_page("kyc.html", s=seller)


def admin_seller_status(user_id, status):
    with Database() as db:
        seller = db.one("SELECT user_id FROM sellers WHERE user_id=%s", (user_id,))
        if not seller:
            abort(404)
        note = request.form.get("note", "").strip()[:500] if status == "rejected" else None
        db.execute("UPDATE sellers SET status=%s,note=%s WHERE user_id=%s", (status, note, user_id))


@app.route("/admin/seller/<int:user_id>/approve", methods=["POST"])
@admin_required
def admin_seller_approve(user_id):
    require_csrf()
    admin_seller_status(user_id, "approved")
    flash("Seller approved.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/seller/<int:user_id>/reject", methods=["POST"])
@admin_required
def admin_seller_reject(user_id):
    require_csrf()
    admin_seller_status(user_id, "rejected")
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
            db.execute("UPDATE disputes SET status='resolved',resolution='Resolved in seller favour',resolved_at=NOW() WHERE order_id=%s", (order_id,))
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
            db.execute("UPDATE orders SET status='refunded',payout_status='refunded',updated_at=NOW() WHERE id=%s", (order_id,))
            db.execute("UPDATE listings SET status='active' WHERE id=%s AND status='sold'", (order["listing_id"],))
            db.execute("UPDATE disputes SET status='resolved',resolution='Refunded by administrator',resolved_at=NOW() WHERE order_id=%s", (order_id,))
            flash("Order marked refunded. Remember to make the actual refund separately.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/order/<int:order_id>/release", methods=["POST"])
@admin_required
def admin_release_payout(order_id):
    require_csrf()
    with Database() as db:
        order = db.one("SELECT * FROM orders WHERE id=%s FOR UPDATE", (order_id,))
        if not order or order["status"] != "completed" or order["payout_status"] != "held" or not order["payout_release_at"] or order["payout_release_at"] > datetime.now(timezone.utc):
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
        dispute = db.one("SELECT * FROM disputes WHERE id=%s", (dispute_id,))
        if not dispute:
            abort(404)
        db.execute(
            "UPDATE disputes SET status='resolved',resolution=%s,resolved_at=NOW() WHERE id=%s",
            (resolution, dispute_id),
        )
        # Resolution is recorded; an administrator must separately choose refund or seller payout.
    flash("Dispute resolution saved. Use the order controls to decide the payment outcome.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/user/<int:user_id>/<action>", methods=["POST"])
@admin_required
def admin_user_action(user_id, action):
    require_csrf()
    if action not in ("ban", "unban"):
        abort(404)
    if user_id == current_user()["id"]:
        flash("You cannot suspend your own admin account.")
    else:
        with Database() as db:
            db.execute("UPDATE users SET banned=%s WHERE id=%s", (action == "ban", user_id))
        flash("User suspended." if action == "ban" else "User restored.")
    return redirect(url_for("admin_dashboard"))


# ------------------------------ Error pages ---------------------------------

@app.errorhandler(403)
def forbidden(error):
    return render_page("error.html", msg="You don't have permission to access this page."), 403


@app.errorhandler(404)
def not_found(error):
    return render_page("error.html", msg="The page or listing could not be found."), 404


@app.errorhandler(413)
def too_large(error):
    flash("That upload is too large. Maximum upload size is 12 MB.")
    return redirect(request.referrer or url_for("home"))


@app.errorhandler(500)
def server_error(error):
    app.logger.exception("Unexpected server error")
    return render_page("error.html", msg="Something went wrong. Please try again."), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
