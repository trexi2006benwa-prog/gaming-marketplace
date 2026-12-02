"""All HTML pages in one place. app.py loads them from here (no templates folder needed)."""

TEMPLATES = {}

TEMPLATES["account.html"] = r'''{% extends "base.html" %}{% block body %}<div class="card" style="max-width:420px;margin:auto"><h2>My account</h2>
<p class="mut">{{user.name}} · {{user.phone}}</p><h3>Change password</h3><form method="post"><input type="hidden" name="csrf" value="{{csrf_token()}}">
<input name="old_password" type="password" placeholder="Current password" required>
<input name="new_password" type="password" placeholder="New password" required><button>Save</button></form></div>{% endblock %}
'''

TEMPLATES["admin.html"] = r'''{% extends "base.html" %}{% block body %}
<div class="grid"><div class="card"><div class="mut">Users</div><b>{{stats.users}}</b></div><div class="card"><div class="mut">Pending sellers</div><b>{{stats.pending}}</b></div><div class="card"><div class="mut">Active listings</div><b>{{stats.active}}</b></div><div class="card"><div class="mut">Open disputes</div><b>{{stats.open_disputes}}</b></div><div class="card"><div class="mut">Completed volume</div><b>K{{'%.2f'|format(stats.volume)}}</b></div><div class="card"><div class="mut">Held for payout</div><b>K{{'%.2f'|format(stats.held)}}</b></div></div>
<h2>Seller applications</h2><div class="scroll"><table><tr><th>Name</th><th>Phone</th><th>Status</th><th></th></tr>
{% for s in sellers %}<tr><td>{{s.name}}</td><td>{{s.phone}}</td><td>{{s.status}}</td><td>
<a class="btn sm ghost" href="/admin/kyc/{{s.user_id}}">View ID</a>
<form class="inline" method="post" action="/admin/seller/{{s.user_id}}/approve"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm ok">Approve</button></form>
<form class="inline" method="post" action="/admin/seller/{{s.user_id}}/reject"><input type="hidden" name="csrf" value="{{csrf_token()}}"><input name="note" placeholder="reason"><button class="sm bad">Reject</button></form></td></tr>
{% else %}<tr><td colspan="4" class="mut">None</td></tr>{% endfor %}</table></div>
<h2>Orders</h2><div class="scroll"><table><tr><th>#</th><th>Item</th><th>Amount</th><th>Status</th><th>Payout</th><th></th></tr>
{% for o in orders %}<tr><td><a href="/order/{{o.id}}">{{o.id}}</a></td><td>{{o.title}}</td><td>K{{'%.2f'|format(o.amount)}}</td><td><span class="badge s-{{o.status}}">{{o.status.replace('_',' ')}}</span></td>
<td>{{o.payout_status}}{% if o.payout_release_at %} ({{o.payout_release_at.strftime('%d %b')}}){% endif %}</td><td>
{% if o.status=='awaiting_payment' %}<form class="inline" method="post" action="/admin/order/{{o.id}}/mark-paid"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm">Mark paid</button></form>
<form class="inline" method="post" action="/admin/order/{{o.id}}/cancel"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm ghost">Cancel</button></form>{% endif %}
{% if o.status=='disputed' %}<form class="inline" method="post" action="/admin/order/{{o.id}}/complete"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm ok">Side with seller</button></form>{% endif %}
{% if o.status in ('paid','delivered','disputed') %}<form class="inline" method="post" action="/admin/order/{{o.id}}/refund"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm bad">Refund</button></form>{% endif %}
{% if o.payout_status=='held' and o.payout_release_at <= now %}<form class="inline" method="post" action="/admin/order/{{o.id}}/release"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm ok">Release payout</button></form>{% endif %}
</td></tr>{% endfor %}</table></div>
<h2>Disputes</h2>{% for d in disputes %}<div class="card" style="margin-bottom:.6rem"><b>Order #{{d.order_id}} · {{d.title}}</b> <span class="tag">{{d.status}}</span><p>{{d.reason}}</p>
{% if d.status=='open' %}<form method="post" action="/admin/dispute/{{d.id}}/resolve"><input type="hidden" name="csrf" value="{{csrf_token()}}"><input name="resolution" placeholder="Decision" required><button class="sm">Mark resolved</button></form>{% else %}<p class="mut">{{d.resolution}}</p>{% endif %}</div>
{% else %}<p class="mut">None</p>{% endfor %}<h2>Users</h2><form method="get"><input name="u" value="{{term}}" placeholder="Search name or phone"></form>
<div class="scroll"><table><tr><th>Name</th><th>Phone</th><th>Role</th><th></th></tr>{% for x in users %}<tr><td>{{x.name}}</td><td>{{x.phone}}</td><td>{{x.role}}{% if x.banned %} · banned{% endif %}</td><td>{% if x.id!=user.id %}<form class="inline" method="post" action="/admin/user/{{x.id}}/{{'unban' if x.banned else 'ban'}}"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm {{'ok' if x.banned else 'bad'}}">{{'Unban' if x.banned else 'Ban'}}</button></form>{% endif %}</td></tr>{% endfor %}</table></div>{% endblock %}
'''

TEMPLATES["auth.html"] = r'''{% extends "base.html" %}{% block body %}
<div class="card" style="max-width:430px;margin:1.5rem auto"><div style="text-align:center;font-size:2.4rem">{{'✨' if mode=='register' else '🔑'}}</div>
<h2 style="text-align:center;margin:.2rem 0">{{'Create your account' if mode=='register' else 'Welcome back'}}</h2>
<p class="mut" style="text-align:center">{{'Free. Takes 20 seconds.' if mode=='register' else 'Login with your phone number.'}}</p>
<form method="post"><input type="hidden" name="csrf" value="{{csrf_token()}}">
{% if mode=='register' %}<label>Your name</label><input name="name" required autocomplete="name">{% endif %}
<label>Phone number</label><input name="phone" inputmode="tel" placeholder="0977123456" required autocomplete="tel">
<label>Password</label><input name="password" type="password" required autocomplete="{{'new-password' if mode=='register' else 'current-password'}}">
<button>{{'Create account' if mode=='register' else 'Login'}}</button></form>
<p class="mut" style="text-align:center;margin-bottom:0">{% if mode=='register' %}Already have an account? <a href="/login">Login</a>{% else %}New here? <a href="/register">Create an account</a>{% endif %}</p></div>{% endblock %}
'''

TEMPLATES["base.html"] = r'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#0a0c16">
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>🎮</text></svg>">
<title>{% block title %}GameMarket · Safe game accounts in Zambia{% endblock %}</title>
<style>
:root{--bg:#0a0c16;--card:#141829;--card2:#1a1f36;--line:#262c49;--tx:#eef0fa;--mut:#8e96b8;--acc:#7c5cff;--acc2:#22d3ee;--ok:#22c55e;--bad:#ef4444;--warn:#f59e0b;--r:16px}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--tx);background-color:var(--bg);background-image:radial-gradient(900px 480px at 88% -8%,#3a22a055,transparent),radial-gradient(700px 420px at -8% 6%,#0e6a8a44,transparent);background-repeat:no-repeat;min-height:100vh;padding-bottom:76px}
a{color:#a99bff;text-decoration:none}a:hover{color:#c9c0ff}
.wrap{max-width:1100px;margin:0 auto;padding:0 1rem}
.top{position:sticky;top:0;z-index:20;background:rgba(10,12,22,.78);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}
.bar{display:flex;align-items:center;justify-content:space-between;height:62px;gap:1rem}
.logo{font-size:1.25rem;font-weight:700;color:var(--tx);letter-spacing:-.02em}.logo b{background:linear-gradient(90deg,var(--acc),var(--acc2));-webkit-background-clip:text;background-clip:text;color:transparent}
.links{display:flex;align-items:center;gap:.4rem}.links a{color:var(--mut);padding:.45rem .8rem;border-radius:99px;font-size:.95rem}.links a:hover{color:var(--tx);background:#ffffff0d}
.links .cta{color:#fff;background:linear-gradient(135deg,var(--acc),#5b8cff);font-weight:600;box-shadow:0 6px 18px #7c5cff55}
main{padding:1.2rem 0 2rem}
h1,h2,h3{line-height:1.2;letter-spacing:-.02em}h2{font-size:1.5rem;margin:1.6rem 0 .8rem}
.card{background:linear-gradient(180deg,var(--card2),var(--card));border:1px solid var(--line);border-radius:var(--r);padding:1.1rem}
.mut{color:var(--mut);font-size:.92rem}.price{font-weight:800;font-size:1.15rem}
input,select,textarea,button{font:inherit;width:100%;padding:.8rem .9rem;margin:.3rem 0 .85rem;border-radius:12px;border:1px solid var(--line);background:#0c0f1d;color:var(--tx);outline:none;transition:.15s}
input:focus,select:focus,textarea:focus{border-color:var(--acc);box-shadow:0 0 0 3px #7c5cff33}
label{font-size:.88rem;color:var(--mut)}
button,.btn{background:linear-gradient(135deg,var(--acc),#5b8cff);border:0;color:#fff;font-weight:600;cursor:pointer;display:inline-block;text-align:center;padding:.8rem 1.2rem;border-radius:12px;box-shadow:0 8px 22px #7c5cff44}
button:hover,.btn:hover{transform:translateY(-1px);color:#fff;filter:brightness(1.08)}
.btn.sm,button.sm{width:auto;padding:.4rem .8rem;margin:.1rem;font-size:.85rem;box-shadow:none;border-radius:10px}
.bad{background:linear-gradient(135deg,#ef4444,#b91c1c)}.ok{background:linear-gradient(135deg,#22c55e,#15803d)}.ghost{background:transparent;border:1px solid var(--line);box-shadow:none;color:var(--tx)}
.flash{background:#3a1d2a;border:1px solid #7f2a3f;color:#ffd5dc;padding:.8rem 1rem;border-radius:12px;margin-bottom:1rem}
.tag{display:inline-block;padding:.15rem .7rem;border-radius:99px;background:#262c49;font-size:.8rem;color:#cfd4ee}
.badge{display:inline-block;padding:.15rem .7rem;border-radius:99px;font-size:.78rem;font-weight:600;background:#262c49;color:#cfd4ee;text-transform:capitalize}
.s-awaiting_payment{background:#f59e0b22;color:#fbbf24}.s-paid,.s-delivered{background:#22d3ee22;color:#67e8f9}.s-completed{background:#22c55e22;color:#4ade80}.s-disputed{background:#ef444422;color:#f87171}.s-refunded,.s-cancelled{background:#64748b33;color:#94a3b8}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:1rem}
.hero{padding:2.2rem 0 1rem;text-align:center}
.pill{display:inline-block;padding:.3rem .9rem;border:1px solid var(--line);border-radius:99px;font-size:.85rem;color:var(--mut);background:#ffffff08}
.hero h1{font-size:clamp(2rem,6vw,3.4rem);margin:.9rem auto .6rem;max-width:760px;font-weight:800}
.hero h1 em{font-style:normal;background:linear-gradient(90deg,var(--acc),var(--acc2));-webkit-background-clip:text;background-clip:text;color:transparent}
.hero p{max-width:560px;margin:0 auto 1.2rem;color:var(--mut);font-size:1.05rem}
.hsearch{display:flex;gap:.5rem;max-width:620px;margin:0 auto}.hsearch input,.hsearch button{margin:0;padding:1rem}.hsearch button{width:auto}
.chips{display:flex;flex-wrap:wrap;gap:.5rem;justify-content:center;margin:1.1rem 0}.chips span{font-size:.85rem;padding:.35rem .8rem;border-radius:99px;background:#ffffff0a;border:1px solid var(--line)}
.stats{display:flex;justify-content:center;gap:2rem;flex-wrap:wrap;margin-top:1rem}.stats div{color:var(--mut);font-size:.85rem}.stats b{display:block;font-size:1.6rem;color:var(--tx)}
.tiles{display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin:1.2rem 0}
.tile{display:flex;flex-direction:column;gap:.2rem;padding:1.3rem;border-radius:var(--r);color:#fff;position:relative;overflow:hidden;min-height:120px;transition:.2s}.tile:hover{transform:translateY(-3px);color:#fff}
.tile .emo{font-size:2.2rem}.tile b{font-size:1.2rem}.tile small{opacity:.85}
.codm,.ph.codm{background:linear-gradient(135deg,#ef4444,#7f1d1d)}.pubg,.ph.pubg{background:linear-gradient(135deg,#f59e0b,#92400e)}
.lc{display:block;background:var(--card);border:1px solid var(--line);border-radius:var(--r);overflow:hidden;color:var(--tx);transition:.2s}.lc:hover{transform:translateY(-4px);border-color:#4b3fb3;box-shadow:0 14px 34px #00000066;color:var(--tx)}
.thumb{position:relative;aspect-ratio:16/10;background:#0c0f1d}.thumb img{width:100%;height:100%;object-fit:cover;display:block}
.ph{width:100%;height:100%;display:flex;align-items:center;justify-content:center;font-size:3rem}.ph.big{aspect-ratio:16/10;border-radius:var(--r);font-size:5rem}
.gt{position:absolute;left:.6rem;top:.6rem;background:#000a;backdrop-filter:blur(6px);padding:.15rem .6rem;border-radius:99px;font-size:.75rem}
.lb{padding:.8rem .9rem}.lb h3{margin:0 0 .5rem;font-size:1rem;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.row{display:flex;justify-content:space-between;align-items:center;gap:.5rem}.ver{font-size:.78rem;color:var(--mut)}
.steps3{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:1rem}.steps3 .card b{font-size:1.5rem;display:block}
.banner{margin:2rem 0;padding:1.6rem;border-radius:var(--r);background:linear-gradient(135deg,#3b2bb0,#0e7490);text-align:center}.banner h3{margin:0 0 .4rem;font-size:1.3rem}.banner .btn{background:#fff;color:#1a1f36;box-shadow:none;margin-top:.6rem}
.filters{display:flex;gap:.5rem;margin:.6rem 0;flex-wrap:wrap}.filters a{padding:.4rem 1rem;border:1px solid var(--line);border-radius:99px;color:var(--mut)}.filters a.on{background:var(--acc);color:#fff;border-color:var(--acc)}
.detail{display:grid;gap:1.2rem}.buybox{position:sticky;top:78px;align-self:start}
.bigprice{font-size:2.1rem;font-weight:800;margin:.2rem 0 .8rem}
.seller{display:flex;gap:.8rem;align-items:center;padding:.7rem;border-radius:12px;background:#0c0f1d;margin-bottom:1rem}
.avatar{width:42px;height:42px;border-radius:50%;background:linear-gradient(135deg,var(--acc),var(--acc2));display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;flex:none}
.safe{list-style:none;padding:0;margin:1rem 0 0;font-size:.9rem;color:var(--mut)}.safe li{padding:.3rem 0}
.stepper{display:flex;gap:.3rem;margin:1rem 0 1.4rem}.step{flex:1;text-align:center;font-size:.75rem;color:var(--mut)}.step i{display:flex;width:30px;height:30px;margin:0 auto .3rem;border-radius:50%;background:#262c49;align-items:center;justify-content:center;font-style:normal;font-weight:700}
.step.done{color:var(--tx)}.step.done i{background:linear-gradient(135deg,var(--acc),var(--acc2));color:#fff}
.chat{max-height:380px;overflow:auto;display:flex;flex-direction:column;gap:.4rem;margin-bottom:.6rem}
.msg{max-width:82%;padding:.55rem .8rem;border-radius:14px;background:#222845;align-self:flex-start}.msg.mine{align-self:flex-end;background:#3b2fa0}.msg b{font-size:.75rem;opacity:.7}
.scroll{overflow-x:auto;border:1px solid var(--line);border-radius:var(--r)}table{border-collapse:collapse;width:100%;font-size:.9rem}td,th{padding:.65rem .8rem;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}th{color:var(--mut);font-weight:500;background:#0e1122}
form.inline{display:inline}form.inline input{width:auto;display:inline;margin:0;padding:.35rem .6rem}
footer{border-top:1px solid var(--line);padding:1.6rem 0;color:var(--mut);font-size:.88rem;text-align:center}
.tabs{display:none}
@media(min-width:760px){.two{display:grid;grid-template-columns:1fr 1fr;gap:1.5rem}.detail{grid-template-columns:1.4fr 1fr}.tiles{grid-template-columns:repeat(auto-fit,minmax(240px,1fr))}}
@media(max-width:759px){.links a:not(.cta){display:none}body{padding-bottom:84px}.hsearch{flex-direction:column}.hsearch button{width:100%}
.tabs{display:flex;position:fixed;bottom:0;left:0;right:0;z-index:30;background:rgba(14,17,34,.94);backdrop-filter:blur(14px);border-top:1px solid var(--line);padding:.4rem .2rem calc(.4rem + env(safe-area-inset-bottom,0px))}
.tabs a{flex:1;text-align:center;font-size:.72rem;color:var(--mut);padding:.2rem}.tabs a span{display:block;font-size:1.3rem;line-height:1.2}.tabs a:hover{color:var(--tx)}}
</style></head><body>
<header class="top"><div class="wrap bar"><a class="logo" href="/">🎮 Game<b>Market</b></a>
<nav class="links"><a href="/">Browse</a>
{% if user %}<a href="/my">My orders</a>{% if user.role=='admin' %}<a href="/admin">Admin</a>{% endif %}<a href="/account">Account</a><a href="/logout">Logout</a>
{% if is_approved %}<a class="cta" href="/sell/new">+ Post account</a>{% else %}<a class="cta" href="/sell/apply">Become a seller</a>{% endif %}
{% else %}<a href="/login">Login</a><a class="cta" href="/register">Sign up free</a>{% endif %}</nav></div></header>
<main class="wrap">{% for m in get_flashed_messages() %}<div class="flash">{{m}}</div>{% endfor %}{% block body %}{% endblock %}</main>
<footer><div class="wrap">🔒 Escrow-protected game account trading · Made in Zambia 🇿🇲</div></footer>
<nav class="tabs"><a href="/"><span>🏠</span>Browse</a>
{% if user %}<a href="{{'/sell/new' if is_approved else '/sell/apply'}}"><span>➕</span>Sell</a><a href="/my"><span>🧾</span>Orders</a>{% if user.role=='admin' %}<a href="/admin"><span>🛠</span>Admin</a>{% endif %}<a href="/account"><span>👤</span>Account</a>
{% else %}<a href="/login"><span>🔑</span>Login</a><a href="/register"><span>✨</span>Sign up</a>{% endif %}</nav>
</body></html>
'''

TEMPLATES["error.html"] = r'''{% extends "base.html" %}{% block body %}<div class="card" style="max-width:480px;margin:auto;text-align:center"><h2>{{msg}}</h2><a class="btn" href="/">Go home</a></div>{% endblock %}
'''

TEMPLATES["home.html"] = r'''{% extends "base.html" %}{% block body %}
{% macro card(l) %}<a class="lc" href="/listing/{{l.id}}"><div class="thumb">{% if l.image_key %}<img src="{{file_url(l.image_key,3600)}}" alt="" loading="lazy">{% else %}<div class="ph {{'codm' if l.game=='CODM' else 'pubg'}}">{{'🎯' if l.game=='CODM' else '🪖'}}</div>{% endif %}<span class="gt">{{l.game}}</span></div>
<div class="lb"><h3>{{l.title}}</h3><div class="row"><span class="price">K{{'%.2f'|format(l.price)}}</span><span class="ver">✔ {{l.seller_name}}{% if l.rating|float>0 %} · ⭐ {{l.rating}}{% endif %}</span></div></div></a>{% endmacro %}
{% set browsing = game or term or lo or hi or page>1 %}
{% if not browsing %}
<section class="hero"><span class="pill">🇿🇲 Built for Zambian gamers</span>
<h1>Buy &amp; sell game accounts <em>without the scam stress</em></h1>
<p>Every seller is ID-checked. Your money stays locked in escrow until you confirm the account is really yours.</p>
<form method="get" class="hsearch"><input name="q" placeholder="Search CODM, PUBG, legendary, level 150…"><button>Search</button></form>
<div class="chips"><span>🔒 Escrow protection</span><span>✔ ID-verified sellers</span><span>⏱ 3-day safety window</span><span>⚖️ Dispute help</span></div>
<div class="stats"><div><b>{{stats.sellers}}</b>verified sellers</div><div><b>{{stats.active}}</b>accounts for sale</div><div><b>{{stats.sales}}</b>safe sales done</div></div></section>
<div class="tiles">{% for g in games %}<a class="tile {{'codm' if g=='CODM' else 'pubg'}}" href="/?game={{g}}"><span class="emo">{{'🎯' if g=='CODM' else '🪖'}}</span><b>{{g}}</b><small>{{counts.get(g,0)}} accounts</small></a>{% endfor %}</div>
{% else %}
<form method="get" class="two" style="margin-top:.4rem"><input name="q" value="{{term}}" placeholder="Search accounts…">
<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:.4rem"><input name="min" value="{{lo}}" placeholder="Min K" inputmode="numeric"><input name="max" value="{{hi}}" placeholder="Max K" inputmode="numeric">
<select name="sort"><option value="new">Newest</option><option value="low" {{'selected' if sort=='low'}}>Cheapest</option><option value="high" {{'selected' if sort=='high'}}>Priciest</option></select></div>
{% if game %}<input type="hidden" name="game" value="{{game}}">{% endif %}<button>Search</button></form>
<div class="filters"><a href="/">✕ Clear</a>{% for g in games %}<a href="/?game={{g}}" class="{{'on' if game==g}}">{{g}}</a>{% endfor %}</div>
{% endif %}
<div class="row" style="margin-top:1rem"><h2 style="margin:.4rem 0">{{'Results' if browsing else 'Fresh listings'}}</h2><span class="mut">{{total}} account{{'' if total==1 else 's'}}</span></div>
<div class="grid">{% for l in listings %}{{card(l)}}{% else %}<div class="card" style="grid-column:1/-1;text-align:center"><h3>Nothing here yet</h3><p class="mut">Try another search, or be the first verified seller to post.</p></div>{% endfor %}</div>
{% if pages>1 %}<div class="filters" style="margin-top:1.2rem;justify-content:center;align-items:center">
{% if page>1 %}<a href="?{{request.args|urlencode_without_page}}page={{page-1}}">← Prev</a>{% endif %}<span class="mut">Page {{page}} of {{pages}}</span>
{% if page<pages %}<a href="?{{request.args|urlencode_without_page}}page={{page+1}}">Next →</a>{% endif %}</div>{% endif %}
{% if not browsing %}
<h2>How it stays safe</h2><div class="steps3">
<div class="card"><b>1️⃣</b><h3>Pick an account</h3><p class="mut">Only ID-verified sellers can post. Check their rating and reviews first.</p></div>
<div class="card"><b>2️⃣</b><h3>We hold your money</h3><p class="mut">You pay GameMarket, not the seller. The seller hands over the account.</p></div>
<div class="card"><b>3️⃣</b><h3>Confirm &amp; done</h3><p class="mut">Happy? Confirm. Problem? Open a dispute. The seller is paid after a 3-day safety window.</p></div></div>
<div class="banner"><h3>Got a game account to sell?</h3><div>Get verified once and reach buyers who trust the platform.</div><a class="btn" href="/sell/apply">Become a seller</a></div>
{% endif %}{% endblock %}
'''

TEMPLATES["kyc.html"] = r'''{% extends "base.html" %}{% block body %}
<h2>{{s.name}} · {{s.phone}}</h2><p>NRC: {{s.nrc_number}} · <a href="{{s.facebook_url}}" target="_blank" rel="noopener">Facebook</a></p>
<p class="mut">Links expire in 5 minutes. Private to admins.</p>
<div class="two"><div><h3>NRC photo</h3><img src="{{file_url(s.nrc_photo_key)}}" style="width:100%"></div>
<div><h3>Face photo</h3><img src="{{file_url(s.selfie_key)}}" style="width:100%"></div></div>
<a href="/admin">← Back</a>{% endblock %}
'''

TEMPLATES["listing.html"] = r'''{% extends "base.html" %}{% block title %}{{l.title}} · GameMarket{% endblock %}{% block body %}
<p class="mut"><a href="/">← Back to browse</a></p>
<div class="detail"><div>
{% if l.image_key %}<img src="{{file_url(l.image_key,3600)}}" style="width:100%;border-radius:16px;display:block" alt="">{% else %}<div class="ph big {{'codm' if l.game=='CODM' else 'pubg'}}">{{'🎯' if l.game=='CODM' else '🪖'}}</div>{% endif %}
<div class="card" style="margin-top:1rem"><h3 style="margin-top:0">About this account</h3><p style="white-space:pre-wrap">{{l.description or 'No description added.'}}</p></div></div>
<aside class="card buybox"><span class="tag">{{l.game}}</span><h1 style="font-size:1.4rem;margin:.5rem 0">{{l.title}}</h1>
<div class="bigprice">K{{'%.2f'|format(l.price)}}</div>
<div class="seller"><div class="avatar">{{l.seller_name[0]|upper}}</div><div><a href="/seller/{{l.seller_id}}"><b>{{l.seller_name}}</b></a> ✔ verified<br><span class="mut">⭐ {{rating.avg}} ({{rating.n}} reviews) · <a href="{{l.facebook_url}}" target="_blank" rel="noopener">Facebook</a></span></div></div>
{% if user and user.id==l.seller_id and l.status=='active' %}<a class="btn" href="/sell/{{l.id}}/edit">Edit listing</a> <form class="inline" method="post" action="/sell/{{l.id}}/remove"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm bad">Remove</button></form>
{% elif l.status=='active' %}{% if user %}<form method="post" action="/buy/{{l.id}}"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button>🔒 Buy securely</button></form>{% else %}<a class="btn" style="display:block" href="/login?next=/listing/{{l.id}}">Login to buy</a>{% endif %}
{% else %}<span class="badge">{{l.status}}</span>{% endif %}
<ul class="safe"><li>🔒 Your money is held by GameMarket, not the seller</li><li>✅ Seller is paid only after you confirm</li><li>⏱ 3-day safety window after you confirm</li><li>⚖️ One tap to open a dispute</li></ul></aside></div>{% endblock %}
'''

TEMPLATES["my.html"] = r'''{% extends "base.html" %}{% block body %}
{% if listings %}<div class="grid"><div class="card"><div class="mut">Payout on hold</div><div class="bigprice" style="font-size:1.6rem;margin:0">K{{'%.2f'|format(earn.held)}}</div></div><div class="card"><div class="mut">Paid out</div><div class="bigprice" style="font-size:1.6rem;margin:0">K{{'%.2f'|format(earn.released)}}</div></div></div>{% endif %}
<h2>My orders</h2><div class="scroll"><table><tr><th>#</th><th>Item</th><th>Amount</th><th>Status</th></tr>
{% for o in orders %}<tr><td><a href="/order/{{o.id}}">{{o.id}}</a></td><td>{{o.title}}</td><td>K{{'%.2f'|format(o.amount)}}</td><td><span class="badge s-{{o.status}}">{{o.status.replace('_',' ')}}</span></td></tr>{% else %}<tr><td colspan="4" class="mut">None yet</td></tr>{% endfor %}</table></div>
{% if listings %}<h2>My listings</h2><div class="scroll"><table>{% for l in listings %}<tr><td><a href="/listing/{{l.id}}">{{l.title}}</a></td><td>K{{'%.2f'|format(l.price)}}</td><td>{{l.status}}</td><td>{% if l.status=='active' %}<a href="/sell/{{l.id}}/edit">Edit</a>{% endif %}</td></tr>{% endfor %}</table></div>{% endif %}{% endblock %}
'''

TEMPLATES["order.html"] = r'''{% extends "base.html" %}{% block body %}
<h2 style="margin-top:.4rem">Order #{{o.id}} · {{o.title}}</h2>
<p><span class="badge s-{{o.status}}">{{o.status.replace('_',' ')}}</span> &nbsp; <b>K{{'%.2f'|format(o.amount)}}</b> · buyer {{o.buyer_name}} · seller {{o.seller_name}}</p>
{% set idx = {'awaiting_payment':1,'paid':2,'delivered':3,'completed':4,'disputed':2,'refunded':1,'cancelled':1}.get(o.status,1) %}
{% if o.payout_status=='released' %}{% set idx = 5 %}{% endif %}
<div class="stepper">{% for s in ['Ordered','Paid','Delivered','Confirmed','Seller paid'] %}<div class="step {{'done' if loop.index<=idx}}"><i>{{loop.index}}</i>{{s}}</div>{% endfor %}</div>
{% if o.status=='awaiting_payment' %}<div class="card">💳 Payment is not live yet. An admin will mark this order as paid. Unpaid orders expire after 30 minutes.</div>{% endif %}
{% if o.status=='paid' and user.id==o.seller_id %}<form method="post" action="/order/{{o.id}}/delivered"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="ok">📦 I have handed over the account</button></form>{% endif %}
{% if o.status=='paid' and user.id==o.buyer_id %}<div class="card">✅ Payment received and held safely. Wait for the seller to hand over the account.</div>{% endif %}
{% if o.status=='delivered' and user.id==o.buyer_id %}<form method="post" action="/order/{{o.id}}/confirm"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="ok">✅ I received the account and it works</button></form><p class="mut">No reply in 48 hours = auto-confirmed. Problem? Open a dispute below.</p>{% endif %}
{% if o.status=='completed' %}<div class="card">🎉 Completed. Seller payout is held until {{o.payout_release_at.strftime('%d %b %Y')}}.</div>{% endif %}
{% if dispute %}<div class="flash">⚖️ Dispute ({{dispute.status}}): {{dispute.reason}}{% if dispute.resolution %}<br>Decision: {{dispute.resolution}}{% endif %}</div>
{% elif o.status in ('paid','delivered','completed') and o.payout_status!='released' %}
<details style="margin:1rem 0"><summary class="mut" style="cursor:pointer">Problem with this order?</summary><form method="post" action="/order/{{o.id}}/dispute"><input type="hidden" name="csrf" value="{{csrf_token()}}"><textarea name="reason" rows="3" required placeholder="What went wrong?"></textarea><button class="bad">Open dispute</button></form></details>{% endif %}
{% if o.status=='completed' and user.id==o.buyer_id %}{% if review %}<p class="mut">Your review: {{'⭐'*review.rating}} {{review.comment}}</p>{% else %}
<div class="card" style="margin:1rem 0"><b>Rate this seller</b><form method="post" action="/order/{{o.id}}/review"><input type="hidden" name="csrf" value="{{csrf_token()}}"><select name="rating"><option value="5">⭐⭐⭐⭐⭐ Excellent</option><option value="4">⭐⭐⭐⭐ Good</option><option value="3">⭐⭐⭐ OK</option><option value="2">⭐⭐ Poor</option><option value="1">⭐ Bad</option></select><input name="comment" placeholder="Comment (optional)"><button>Submit review</button></form></div>{% endif %}{% endif %}
<h3 id="chat">💬 Chat</h3><div class="chat">{% for m in msgs %}<div class="msg {{'mine' if m.sender_id==user.id}}"><b>{{m.name}}</b><br>{{m.body}}</div>{% else %}<p class="mut">No messages yet. Say hi!</p>{% endfor %}</div>
<form method="post"><input type="hidden" name="csrf" value="{{csrf_token()}}"><input name="body" placeholder="Type a message…" required><button>Send</button></form>{% endblock %}
'''

TEMPLATES["sell_apply.html"] = r'''{% extends "base.html" %}{% block body %}
<div class="card" style="max-width:520px;margin:auto"><h2>Become a seller</h2>
{% if rejected %}<div class="flash">Your last application was not approved. You can send it again.</div>{% endif %}
<p class="mut">Sellers are checked by our team. Your NRC and photo are kept private and are only seen by admins.</p>
<form method="post" enctype="multipart/form-data"><input type="hidden" name="csrf" value="{{csrf_token()}}">
<label>Facebook profile link</label><input name="facebook_url" placeholder="https://facebook.com/yourname" required>
<label>NRC number</label><input name="nrc_number" required>
<label>Photo of your NRC</label><input type="file" name="nrc_photo" accept="image/*" required>
<label>Clear photo of your face</label><input type="file" name="selfie" accept="image/*" capture="user" required>
<button>Send for approval</button></form></div>{% endblock %}
'''

TEMPLATES["sell_edit.html"] = r'''{% extends "base.html" %}{% block body %}<div class="card" style="max-width:520px;margin:auto"><h2>Edit listing</h2><form method="post"><input type="hidden" name="csrf" value="{{csrf_token()}}">
<label>Title</label><input name="title" value="{{l.title}}" required>
<label>Description</label><textarea name="description" rows="4">{{l.description}}</textarea>
<label>Price (K)</label><input name="price" type="number" step="0.01" min="1" value="{{l.price}}" required><button>Save</button></form></div>{% endblock %}
'''

TEMPLATES["sell_new.html"] = r'''{% extends "base.html" %}{% block body %}
<div class="card" style="max-width:520px;margin:auto"><h2>Post an account</h2>
<form method="post" enctype="multipart/form-data"><input type="hidden" name="csrf" value="{{csrf_token()}}">
<label>Game</label><select name="game">{% for g in games %}<option>{{g}}</option>{% endfor %}</select>
<label>Title</label><input name="title" placeholder="Legendary account, Level 150" required>
<label>Description</label><textarea name="description" rows="4"></textarea>
<label>Price (K)</label><input name="price" type="number" step="0.01" min="1" required>
<label>Screenshot</label><input type="file" name="image" accept="image/*">
<button>Post</button></form></div>{% endblock %}
'''

TEMPLATES["sell_status.html"] = r'''{% extends "base.html" %}{% block body %}<div class="card" style="max-width:520px;margin:auto">
{% if status=='approved' %}<h2>You're an approved seller ✔</h2><a class="btn" href="/sell/new">Post an account</a>
{% else %}<h2>Application received</h2><p>We are checking your details. You'll be able to post accounts once approved.</p>{% endif %}</div>{% endblock %}
'''

TEMPLATES["seller.html"] = r'''{% extends "base.html" %}{% block body %}
<h2>{{s.name}} ✔ verified seller</h2>
<p>⭐ {{rating.avg}} ({{rating.n}} reviews) · {{sold}} completed sales · <a href="{{s.facebook_url}}" target="_blank" rel="noopener">Facebook</a></p>
<h3>Active listings</h3><div class="grid">{% for l in listings %}<a class="card" href="/listing/{{l.id}}" style="color:inherit"><span class="tag">{{l.game}}</span><h3>{{l.title}}</h3><div class="price">K{{'%.2f'|format(l.price)}}</div></a>{% else %}<p class="mut">Nothing listed right now.</p>{% endfor %}</div>
<h3>Reviews</h3>{% for r in reviews %}<div class="msg"><b>{{r.buyer_name}}</b> · {{'⭐'*r.rating}}<br>{{r.comment}}</div>{% else %}<p class="mut">No reviews yet.</p>{% endfor %}{% endblock %}
'''
