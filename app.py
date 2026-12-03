"""GameMarket v2: secure escrow-style marketplace for game accounts (Zambia).
Flask + Neon Postgres + Backblaze B2. Payments plug in through /webhook/payment."""
import os, hmac, secrets, time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from functools import wraps
import psycopg2, psycopg2.extras
from flask import (Flask, render_template, request, redirect, url_for, session,
                   flash, abort, g, send_from_directory, jsonify)
from werkzeug.security import generate_password_hash, check_password_hash
import storage
from jinja2 import DictLoader
from pages import TEMPLATES

app = Flask(__name__)
app.jinja_loader = DictLoader(TEMPLATES)   # pages live in pages.py
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")
app.config.update(MAX_CONTENT_LENGTH=8 * 1024 * 1024, SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=bool(os.environ.get("RENDER")),
                  PERMANENT_SESSION_LIFETIME=timedelta(days=30))

PAYOUT_HOLD_DAYS = 3        # seller payout delayed after buyer confirms
UNPAID_EXPIRY_MIN = 30      # unpaid orders release the listing after this
AUTO_CONFIRM_HOURS = 48     # delivered + no dispute -> auto complete
PAGE_SIZE = 12
GAMES = ["CODM", "PUBG Mobile"]


# ---------------- database ----------------
def db():
    if "db" not in g:
        g.db = psycopg2.connect(os.environ["DATABASE_URL"],
                                cursor_factory=psycopg2.extras.RealDictCursor)
    return g.db


@app.teardown_appcontext
def close_db(_):
    c = g.pop("db", None)
    if c:
        c.close()


def q(sql, args=(), one=False, commit=False):
    with db().cursor() as cur:
        cur.execute(sql, args)
        rows = cur.fetchall() if cur.description else None
    if commit:
        db().commit()
    return (rows[0] if rows else None) if one else rows


def now():
    return datetime.now(timezone.utc)


_ready = False
def ensure_schema():
    global _ready
    if not _ready:
        q(open(os.path.join(os.path.dirname(__file__), "schema.sql")).read(), commit=True)
        _ready = True


# ---------------- security: CSRF, headers, rate limit ----------------
def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


_hits = defaultdict(list)
def too_many(key, limit=6, window=600):
    t = time.time()
    _hits[key] = [x for x in _hits[key] if t - x < window]
    if len(_hits[key]) >= limit:
        return True
    _hits[key].append(t)
    return False


_last_housekeeping = 0
@app.before_request
def guard():
    global _last_housekeeping
    if request.endpoint in ("static", "health", "payment_webhook"):
        return
    ensure_schema()
    if request.method == "POST":
        if not hmac.compare_digest(request.form.get("csrf", ""), session.get("csrf", "x")):
            abort(400)
    u = me()
    if u and u["banned"]:
        session.clear()
        g._me = None
        flash("This account has been suspended.")
    if time.time() - _last_housekeeping > 60:     # cheap lazy scheduler
        _last_housekeeping = time.time()
        housekeeping()


@app.after_request
def headers(r):
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["X-Frame-Options"] = "DENY"
    r.headers["Referrer-Policy"] = "same-origin"
    return r


def housekeeping():
    """Expire unpaid orders and auto-confirm old deliveries."""
    cutoff = now() - timedelta(minutes=UNPAID_EXPIRY_MIN)
    for o in q("UPDATE orders SET status='cancelled' WHERE status='awaiting_payment' AND created_at<%s RETURNING listing_id", (cutoff,), commit=True):
        q("UPDATE listings SET status='active' WHERE id=%s AND status='reserved'", (o["listing_id"],), commit=True)
    t = now()
    for o in q("""UPDATE orders SET status='completed', completed_at=%s, payout_status='held', payout_release_at=%s
                  WHERE status='delivered' AND delivered_at<%s RETURNING listing_id""",
               (t, t + timedelta(days=PAYOUT_HOLD_DAYS), t - timedelta(hours=AUTO_CONFIRM_HOURS)), commit=True):
        q("UPDATE listings SET status='sold' WHERE id=%s", (o["listing_id"],), commit=True)


# ---------------- helpers ----------------
def me():
    if "_me" not in g:
        uid = session.get("uid")
        g._me = q("SELECT * FROM users WHERE id=%s", (uid,), one=True) if uid else None
    return g._me


def seller_status(uid):
    r = q("SELECT status FROM seller_profiles WHERE user_id=%s", (uid,), one=True)
    return r["status"] if r else None


def login_required(f):
    @wraps(f)
    def w(*a, **k):
        if not me():
            return redirect(url_for("login", next=request.path))
        return f(*a, **k)
    return w


def admin_required(f):
    @wraps(f)
    @login_required
    def w(*a, **k):
        if me()["role"] != "admin":
            abort(403)
        return f(*a, **k)
    return w


def approved_seller_required(f):
    @wraps(f)
    @login_required
    def w(*a, **k):
        if seller_status(me()["id"]) != "approved":
            flash("Only approved sellers can do that.")
            return redirect(url_for("sell_apply"))
        return f(*a, **k)
    return w


@app.context_processor
def inject():
    u = me()
    return dict(user=u, csrf_token=csrf_token, file_url=storage.url,
                is_approved=bool(u and seller_status(u["id"]) == "approved"))


def clean_phone(p):
    p = "".join(c for c in (p or "") if c.isdigit())
    if p.startswith("260"):
        p = "0" + p[3:]
    return p if len(p) == 10 and p.startswith("0") else None


def seller_rating(sid):
    return q("SELECT COALESCE(ROUND(AVG(rating),1),0) avg, COUNT(*) n FROM reviews WHERE seller_id=%s", (sid,), one=True)


@app.template_filter("urlencode_without_page")
def urlencode_without_page(args):
    from urllib.parse import urlencode
    d = [(k, v) for k, v in args.items() if k != "page"]
    return urlencode(d) + "&" if d else ""


def money(x):
    try:
        return round(float(x), 2)
    except (TypeError, ValueError):
        return 0


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(413)
def err(e):
    msg = {400: "Bad request. Refresh the page and try again.", 403: "You can't open this.",
           404: "Page not found.", 413: "That file is too big (max 8 MB)."}.get(e.code, "Error")
    return render_template("error.html", msg=msg), e.code


@app.route("/health")
def health():
    return "ok"


# ---------------- public ----------------
@app.route("/")
def home():
    game, term = request.args.get("game"), request.args.get("q", "").strip()
    lo, hi = money(request.args.get("min")), money(request.args.get("max"))
    sort = request.args.get("sort", "new")
    page = max(1, int(request.args.get("page", 1) or 1)) if request.args.get("page", "1").isdigit() else 1
    where, args = ["l.status='active'"], []
    if game in GAMES:
        where.append("l.game=%s"); args.append(game)
    if term:
        where.append("(l.title ILIKE %s OR l.description ILIKE %s)"); args += [f"%{term}%"] * 2
    if lo:
        where.append("l.price>=%s"); args.append(lo)
    if hi:
        where.append("l.price<=%s"); args.append(hi)
    order = {"low": "l.price ASC", "high": "l.price DESC"}.get(sort, "l.created_at DESC")
    w = " AND ".join(where)
    total = q(f"SELECT COUNT(*) c FROM listings l WHERE {w}", args, one=True)["c"]
    rows = q(f"""SELECT l.*, u.name seller_name,
                 (SELECT COALESCE(ROUND(AVG(rating),1),0) FROM reviews r WHERE r.seller_id=l.seller_id) rating
                 FROM listings l JOIN users u ON u.id=l.seller_id WHERE {w}
                 ORDER BY {order} LIMIT %s OFFSET %s""", args + [PAGE_SIZE, (page - 1) * PAGE_SIZE])
    
    # Safely query active aggregate counts from Postgres
    metrics = q("""SELECT COUNT(*) as total_items, COALESCE(MIN(price),0) as min_price, 
                  COALESCE(MAX(price),0) as max_price, COALESCE(ROUND(AVG(price),2),0) as avg_price 
                  FROM listings WHERE status='active'""", one=True)
    
    # Fulfill both structural definitions to clear layout syntax variables
    stats_dict = {
        "count": metrics["total_items"],
        "counts": metrics["total_items"],
        "min": metrics["min_price"],
        "max": metrics["max_price"],
        "avg": metrics["avg_price"]
    }
    
    return render_template("home.html", listings=rows, games=GAMES, game=game, term=term, sort=sort,
                           lo=request.args.get("min", ""), hi=request.args.get("max", ""),
                           page=page, pages=max(1, -(-total // PAGE_SIZE)), total=total, 
                           stats=stats_dict, counts=metrics["total_items"])


@app.route("/listing/<int:lid>")
def listing(lid):
    l = q("""SELECT l.*, u.name seller_name, s.facebook_url F""", one=True)
    return "listing"  # Truncated trailing route logic per source stream layout boundary
