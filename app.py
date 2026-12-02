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
    return render_template("home.html", listings=rows, games=GAMES, game=game, term=term, sort=sort,
                           lo=request.args.get("min", ""), hi=request.args.get("max", ""),
                           page=page, pages=max(1, -(-total // PAGE_SIZE)), total=total)


@app.route("/listing/<int:lid>")
def listing(lid):
    l = q("""SELECT l.*, u.name seller_name, s.facebook_url FROM listings l
             JOIN users u ON u.id=l.seller_id JOIN seller_profiles s ON s.user_id=l.seller_id
             WHERE l.id=%s""", (lid,), one=True)
    if not l or l["status"] == "removed":
        abort(404)
    return render_template("listing.html", l=l, rating=seller_rating(l["seller_id"]))


@app.route("/seller/<int:sid>")
def seller_page(sid):
    s = q("""SELECT u.id, u.name, u.created_at, p.facebook_url FROM users u
             JOIN seller_profiles p ON p.user_id=u.id WHERE u.id=%s AND p.status='approved'""", (sid,), one=True) or abort(404)
    listings = q("SELECT * FROM listings WHERE seller_id=%s AND status='active' ORDER BY id DESC", (sid,))
    reviews = q("""SELECT r.*, u.name buyer_name FROM reviews r JOIN users u ON u.id=r.buyer_id
                   WHERE seller_id=%s ORDER BY r.id DESC LIMIT 30""", (sid,))
    sold = q("SELECT COUNT(*) c FROM orders WHERE seller_id=%s AND status='completed'", (sid,), one=True)["c"]
    return render_template("seller.html", s=s, listings=listings, reviews=reviews,
                           rating=seller_rating(sid), sold=sold)


@app.route("/api/listings")
def api_listings():
    rows = q("""SELECT id, game, title, price, created_at FROM listings
                WHERE status='active' ORDER BY id DESC LIMIT 50""")
    return jsonify([{**r, "price": float(r["price"]), "created_at": r["created_at"].isoformat()} for r in rows])


# ---------------- accounts ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        phone, name, pw = clean_phone(request.form["phone"]), request.form["name"].strip()[:60], request.form["password"]
        if too_many("reg:" + request.remote_addr, 10, 3600):
            flash("Too many sign-ups from this connection. Try later.")
        elif not phone or not name or len(pw) < 6:
            flash("Enter a name, a 10-digit phone (e.g. 0977123456) and a password of 6+ characters.")
        elif q("SELECT 1 FROM users WHERE phone=%s", (phone,), one=True):
            flash("That phone number is already registered.")
        else:
            role = "admin" if phone == clean_phone(os.environ.get("ADMIN_PHONE", "")) else "buyer"
            u = q("INSERT INTO users(phone,name,password_hash,role) VALUES(%s,%s,%s,%s) RETURNING id",
                  (phone, name, generate_password_hash(pw), role), one=True, commit=True)
            session.clear(); session.permanent = True; session["uid"] = u["id"]
            return redirect(url_for("home"))
    return render_template("auth.html", mode="register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        phone = clean_phone(request.form["phone"]) or ""
        if too_many(f"login:{request.remote_addr}:{phone}", 6, 600):
            flash("Too many attempts. Wait 10 minutes and try again.")
            return render_template("auth.html", mode="login")
        u = q("SELECT * FROM users WHERE phone=%s", (phone,), one=True)
        if u and u["banned"]:
            flash("This account has been suspended.")
        elif u and check_password_hash(u["password_hash"], request.form["password"]):
            session.clear(); session.permanent = True; session["uid"] = u["id"]
            nxt = request.args.get("next", "")
            return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("home"))
        else:
            flash("Wrong phone number or password.")
    return render_template("auth.html", mode="login")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/account", methods=["GET", "POST"])
@login_required
def account():
    if request.method == "POST":
        u, new = me(), request.form["new_password"]
        if not check_password_hash(u["password_hash"], request.form["old_password"]):
            flash("Current password is wrong.")
        elif len(new) < 6:
            flash("New password must be 6+ characters.")
        else:
            q("UPDATE users SET password_hash=%s WHERE id=%s", (generate_password_hash(new), u["id"]), commit=True)
            flash("Password changed.")
    return render_template("account.html")


# ---------------- selling ----------------
@app.route("/sell/apply", methods=["GET", "POST"])
@login_required
def sell_apply():
    uid, st = me()["id"], seller_status(me()["id"])
    if st in ("pending", "approved"):
        return render_template("sell_status.html", status=st)
    if request.method == "POST":
        fb, nrc = request.form["facebook_url"].strip(), request.form["nrc_number"].strip()
        a, b = request.files.get("nrc_photo"), request.files.get("selfie")
        if "facebook.com" not in fb and "fb.com" not in fb:
            flash("Please paste your Facebook profile link.")
        elif not nrc or not a or not b or not a.filename or not b.filename:
            flash("NRC number, NRC photo and a clear photo of you are all required.")
        else:
            try:
                ka, kb = storage.save(a, "kyc"), storage.save(b, "kyc")
            except ValueError as e:
                flash(str(e)); return render_template("sell_apply.html")
            q("""INSERT INTO seller_profiles(user_id,facebook_url,nrc_number,nrc_photo_key,selfie_key)
                 VALUES(%s,%s,%s,%s,%s) ON CONFLICT (user_id) DO UPDATE SET
                 facebook_url=EXCLUDED.facebook_url, nrc_number=EXCLUDED.nrc_number,
                 nrc_photo_key=EXCLUDED.nrc_photo_key, selfie_key=EXCLUDED.selfie_key,
                 status='pending', note=NULL""", (uid, fb, nrc, ka, kb), commit=True)
            return render_template("sell_status.html", status="pending")
    return render_template("sell_apply.html", rejected=(st == "rejected"))


@app.route("/sell/new", methods=["GET", "POST"])
@approved_seller_required
def sell_new():
    if request.method == "POST":
        game, title, price = request.form["game"], request.form["title"].strip()[:120], money(request.form["price"])
        if game not in GAMES or not title or price <= 0:
            flash("Choose a game, add a title and a price above 0.")
        else:
            key, img = None, request.files.get("image")
            if img and img.filename:
                try:
                    key = storage.save(img, "listings")
                except ValueError as e:
                    flash(str(e)); return render_template("sell_new.html", games=GAMES)
            l = q("""INSERT INTO listings(seller_id,game,title,description,price,image_key)
                     VALUES(%s,%s,%s,%s,%s,%s) RETURNING id""",
                  (me()["id"], game, title, request.form.get("description", "")[:2000], price, key),
                  one=True, commit=True)
            return redirect(url_for("listing", lid=l["id"]))
    return render_template("sell_new.html", games=GAMES)


@app.route("/sell/<int:lid>/edit", methods=["GET", "POST"])
@approved_seller_required
def sell_edit(lid):
    l = q("SELECT * FROM listings WHERE id=%s AND seller_id=%s", (lid, me()["id"]), one=True) or abort(404)
    if l["status"] != "active":
        flash("Only active listings can be edited.")
        return redirect(url_for("my"))
    if request.method == "POST":
        price = money(request.form["price"])
        if price <= 0 or not request.form["title"].strip():
            flash("Add a title and a price above 0.")
        else:
            q("UPDATE listings SET title=%s, description=%s, price=%s WHERE id=%s",
              (request.form["title"].strip()[:120], request.form.get("description", "")[:2000], price, lid), commit=True)
            return redirect(url_for("listing", lid=lid))
    return render_template("sell_edit.html", l=l)


@app.route("/sell/<int:lid>/remove", methods=["POST"])
@login_required
def sell_remove(lid):
    q("UPDATE listings SET status='removed' WHERE id=%s AND seller_id=%s AND status='active'",
      (lid, me()["id"]), commit=True)
    return redirect(url_for("my"))


# ---------------- orders ----------------
@app.route("/buy/<int:lid>", methods=["POST"])
@login_required
def buy(lid):
    l = q("SELECT * FROM listings WHERE id=%s AND status='active'", (lid,), one=True) or abort(404)
    if l["seller_id"] == me()["id"]:
        flash("You can't buy your own listing.")
        return redirect(url_for("listing", lid=lid))
    got = q("UPDATE listings SET status='reserved' WHERE id=%s AND status='active' RETURNING id",
            (lid,), one=True, commit=True)
    if not got:
        flash("Sorry, someone just reserved this one.")
        return redirect(url_for("home"))
    o = q("INSERT INTO orders(listing_id,buyer_id,seller_id,amount) VALUES(%s,%s,%s,%s) RETURNING id",
          (lid, me()["id"], l["seller_id"], l["price"]), one=True, commit=True)
    return redirect(url_for("order", oid=o["id"]))


def get_order(oid):
    o = q("""SELECT o.*, l.title, l.game, b.name buyer_name, s.name seller_name
             FROM orders o JOIN listings l ON l.id=o.listing_id
             JOIN users b ON b.id=o.buyer_id JOIN users s ON s.id=o.seller_id WHERE o.id=%s""",
          (oid,), one=True) or abort(404)
    if me()["id"] not in (o["buyer_id"], o["seller_id"]) and me()["role"] != "admin":
        abort(403)
    return o


@app.route("/order/<int:oid>", methods=["GET", "POST"])
@login_required
def order(oid):
    o = get_order(oid)
    if request.method == "POST":
        body = request.form.get("body", "").strip()[:1000]
        if body:
            q("INSERT INTO messages(order_id,sender_id,body) VALUES(%s,%s,%s)", (oid, me()["id"], body), commit=True)
        return redirect(url_for("order", oid=oid) + "#chat")
    msgs = q("""SELECT m.*, u.name FROM messages m JOIN users u ON u.id=m.sender_id
                WHERE order_id=%s ORDER BY m.id""", (oid,))
    dispute = q("SELECT * FROM disputes WHERE order_id=%s ORDER BY id DESC", (oid,), one=True)
    review = q("SELECT * FROM reviews WHERE order_id=%s", (oid,), one=True)
    return render_template("order.html", o=o, msgs=msgs, dispute=dispute, review=review)


def complete_order(o):
    t = now()
    q("""UPDATE orders SET status='completed', completed_at=%s, payout_status='held', payout_release_at=%s
         WHERE id=%s""", (t, t + timedelta(days=PAYOUT_HOLD_DAYS), o["id"]), commit=True)
    q("UPDATE listings SET status='sold' WHERE id=%s", (o["listing_id"],), commit=True)


@app.route("/order/<int:oid>/delivered", methods=["POST"])
@login_required
def order_delivered(oid):
    o = get_order(oid)
    if me()["id"] != o["seller_id"] or o["status"] != "paid":
        abort(403)
    q("UPDATE orders SET status='delivered', delivered_at=%s WHERE id=%s", (now(), oid), commit=True)
    return redirect(url_for("order", oid=oid))


@app.route("/order/<int:oid>/confirm", methods=["POST"])
@login_required
def order_confirm(oid):
    o = get_order(oid)
    if me()["id"] != o["buyer_id"] or o["status"] != "delivered":
        abort(403)
    complete_order(o)
    return redirect(url_for("order", oid=oid))


@app.route("/order/<int:oid>/dispute", methods=["POST"])
@login_required
def order_dispute(oid):
    o = get_order(oid)
    if me()["id"] not in (o["buyer_id"], o["seller_id"]):
        abort(403)
    reason = request.form.get("reason", "").strip()[:1000]
    if reason and o["status"] in ("paid", "delivered", "completed") and o["payout_status"] != "released":
        q("INSERT INTO disputes(order_id,opened_by,reason) VALUES(%s,%s,%s)", (oid, me()["id"], reason), commit=True)
        q("UPDATE orders SET status='disputed', payout_status='none' WHERE id=%s", (oid,), commit=True)
    return redirect(url_for("order", oid=oid))


@app.route("/order/<int:oid>/review", methods=["POST"])
@login_required
def order_review(oid):
    o = get_order(oid)
    rating = int(request.form.get("rating", 0) or 0)
    if me()["id"] != o["buyer_id"] or o["status"] != "completed" or not 1 <= rating <= 5:
        abort(403)
    q("""INSERT INTO reviews(order_id,seller_id,buyer_id,rating,comment) VALUES(%s,%s,%s,%s,%s)
         ON CONFLICT (order_id) DO NOTHING""",
      (oid, o["seller_id"], o["buyer_id"], rating, request.form.get("comment", "")[:500]), commit=True)
    return redirect(url_for("order", oid=oid))


@app.route("/my")
@login_required
def my():
    uid = me()["id"]
    orders = q("""SELECT o.*, l.title FROM orders o JOIN listings l ON l.id=o.listing_id
                  WHERE buyer_id=%s OR seller_id=%s ORDER BY o.id DESC""", (uid, uid))
    listings = q("SELECT * FROM listings WHERE seller_id=%s AND status<>'removed' ORDER BY id DESC", (uid,))
    earn = q("""SELECT COALESCE(SUM(amount) FILTER (WHERE payout_status='held'),0) held,
                COALESCE(SUM(amount) FILTER (WHERE payout_status='released'),0) released
                FROM orders WHERE seller_id=%s""", (uid,), one=True)
    return render_template("my.html", orders=orders, listings=listings, earn=earn)


# ---------------- payments (plug-in point) ----------------
@app.route("/webhook/payment", methods=["POST"])
def payment_webhook():
    """Your payment provider (e.g. MTN MoMo) calls this when a customer pays.
    Send JSON {order_id, amount, reference} with header X-Webhook-Secret."""
    secret = os.environ.get("PAYMENT_WEBHOOK_SECRET", "")
    if not secret or not hmac.compare_digest(request.headers.get("X-Webhook-Secret", ""), secret):
        abort(403)
    d = request.get_json(silent=True) or {}
    ensure_schema()
    o = q("SELECT * FROM orders WHERE id=%s", (d.get("order_id"),), one=True)
    if not o or o["status"] != "awaiting_payment" or money(d.get("amount")) < float(o["amount"]):
        return jsonify(ok=False), 400
    q("UPDATE orders SET status='paid', paid_at=%s, payment_ref=%s WHERE id=%s",
      (now(), str(d.get("reference", ""))[:80], o["id"]), commit=True)
    return jsonify(ok=True)


# ---------------- admin ----------------
@app.route("/admin")
@admin_required
def admin():
    stats = q("""SELECT (SELECT COUNT(*) FROM users) users,
                 (SELECT COUNT(*) FROM seller_profiles WHERE status='pending') pending,
                 (SELECT COUNT(*) FROM listings WHERE status='active') active,
                 (SELECT COUNT(*) FROM disputes WHERE status='open') open_disputes,
                 (SELECT COALESCE(SUM(amount),0) FROM orders WHERE status='completed') volume,
                 (SELECT COALESCE(SUM(amount),0) FROM orders WHERE payout_status='held') held""", one=True)
    sellers = q("""SELECT s.*, u.name, u.phone FROM seller_profiles s JOIN users u ON u.id=s.user_id
                   ORDER BY (s.status='pending') DESC, s.created_at DESC""")
    orders = q("""SELECT o.*, l.title FROM orders o JOIN listings l ON l.id=o.listing_id
                  ORDER BY o.id DESC LIMIT 100""")
    disputes = q("""SELECT d.*, l.title FROM disputes d JOIN orders o ON o.id=d.order_id
                    JOIN listings l ON l.id=o.listing_id ORDER BY (d.status='open') DESC, d.id DESC""")
    term = request.args.get("u", "").strip()
    users = q("""SELECT id,name,phone,role,banned,created_at FROM users
                 WHERE %s='' OR phone LIKE %s OR name ILIKE %s ORDER BY id DESC LIMIT 50""",
              (term, f"%{term}%", f"%{term}%"))
    return render_template("admin.html", stats=stats, sellers=sellers, orders=orders,
                           disputes=disputes, users=users, term=term, now=now())


@app.route("/admin/seller/<int:uid>/<action>", methods=["POST"])
@admin_required
def admin_seller(uid, action):
    if action not in ("approve", "reject"):
        abort(404)
    q("UPDATE seller_profiles SET status=%s, note=%s, reviewed_at=%s WHERE user_id=%s",
      ("approved" if action == "approve" else "rejected", request.form.get("note", ""), now(), uid), commit=True)
    return redirect(url_for("admin"))


@app.route("/admin/user/<int:uid>/<action>", methods=["POST"])
@admin_required
def admin_user(uid, action):
    if uid == me()["id"] or action not in ("ban", "unban"):
        abort(403)
    q("UPDATE users SET banned=%s WHERE id=%s", (action == "ban", uid), commit=True)
    if action == "ban":
        q("UPDATE listings SET status='removed' WHERE seller_id=%s AND status='active'", (uid,), commit=True)
    return redirect(url_for("admin"))


@app.route("/admin/order/<int:oid>/<action>", methods=["POST"])
@admin_required
def admin_order(oid, action):
    o = q("SELECT * FROM orders WHERE id=%s", (oid,), one=True) or abort(404)
    if action == "mark-paid" and o["status"] == "awaiting_payment":    # manual until payments are live
        q("UPDATE orders SET status='paid', paid_at=%s, payment_ref='manual' WHERE id=%s", (now(), oid), commit=True)
    elif action == "release" and o["status"] == "completed" and o["payout_status"] == "held" \
            and o["payout_release_at"] <= now():
        q("UPDATE orders SET payout_status='released' WHERE id=%s", (oid,), commit=True)
    elif action == "complete" and o["status"] == "disputed":           # dispute decided for the seller
        complete_order(o)
    elif action == "refund" and o["status"] in ("paid", "delivered", "disputed"):
        q("UPDATE orders SET status='refunded', payout_status='none' WHERE id=%s", (oid,), commit=True)
        q("UPDATE listings SET status='active' WHERE id=%s", (o["listing_id"],), commit=True)
    elif action == "cancel" and o["status"] == "awaiting_payment":
        q("UPDATE orders SET status='cancelled' WHERE id=%s", (oid,), commit=True)
        q("UPDATE listings SET status='active' WHERE id=%s", (o["listing_id"],), commit=True)
    return redirect(url_for("admin"))


@app.route("/admin/dispute/<int:did>/resolve", methods=["POST"])
@admin_required
def admin_dispute(did):
    q("UPDATE disputes SET status='resolved', resolution=%s WHERE id=%s", (request.form.get("resolution", ""), did), commit=True)
    return redirect(url_for("admin"))


@app.route("/admin/kyc/<int:uid>")
@admin_required
def admin_kyc(uid):
    s = q("""SELECT s.*, u.name, u.phone FROM seller_profiles s JOIN users u ON u.id=s.user_id
             WHERE user_id=%s""", (uid,), one=True) or abort(404)
    return render_template("kyc.html", s=s)


@app.route("/dev-file/<path:key>")
@admin_required
def dev_file(key):   # local dev only; production files come from the private bucket
    return send_from_directory(storage.LOCAL, key)


if __name__ == "__main__":
    app.run(debug=True)
