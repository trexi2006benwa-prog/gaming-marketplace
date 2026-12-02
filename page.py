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
{% for o in orders %}<tr><td><a href="/order/{{o.id}}">{{o.id}}</a></td><td>{{o.title}}</td><td>K{{'%.2f'|format(o.amount)}}</td><td>{{o.status}}</td>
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
<div class="card" style="max-width:420px;margin:auto"><h2>{{'Create account' if mode=='register' else 'Login'}}</h2>
<form method="post"><input type="hidden" name="csrf" value="{{csrf_token()}}">
{% if mode=='register' %}<label>Name</label><input name="name" required>{% endif %}
<label>Phone number</label><input name="phone" inputmode="tel" placeholder="0977123456" required>
<label>Password</label><input name="password" type="password" required>
<button>{{'Sign up' if mode=='register' else 'Login'}}</button></form></div>{% endblock %}
'''

TEMPLATES["base.html"] = r'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{% block title %}GameMarket{% endblock %}</title>
<style>
:root{--bg:#0f1117;--card:#181b24;--line:#2a2f3d;--tx:#e8eaf0;--mut:#9aa1b2;--acc:#7c5cff;--ok:#2ecc71;--bad:#ff5c6c}
*{box-sizing:border-box}body{margin:0;font:16px/1.5 system-ui,sans-serif;background:var(--bg);color:var(--tx)}
a{color:var(--acc);text-decoration:none}
header{display:flex;flex-wrap:wrap;gap:.5rem 1rem;align-items:center;justify-content:space-between;padding:.8rem 1rem;border-bottom:1px solid var(--line);background:var(--card);position:sticky;top:0;z-index:5}
header b{font-size:1.2rem;color:var(--tx)}nav{display:flex;flex-wrap:wrap;gap:.9rem;font-size:.95rem}
main{max-width:1000px;margin:0 auto;padding:1rem}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:1rem}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:1rem;overflow:hidden}
.card img{width:100%;height:150px;object-fit:cover;border-radius:8px;margin-bottom:.6rem;background:#222}
.price{font-weight:700;font-size:1.1rem}.mut{color:var(--mut);font-size:.9rem}
input,select,textarea,button{font:inherit;width:100%;padding:.7rem;margin:.3rem 0 .8rem;border-radius:8px;border:1px solid var(--line);background:#0c0e14;color:var(--tx)}
button,.btn{background:var(--acc);border:0;color:#fff;font-weight:600;cursor:pointer;display:inline-block;text-align:center;padding:.7rem 1rem;border-radius:8px}
.btn.sm,button.sm{width:auto;padding:.35rem .7rem;margin:.1rem;font-size:.85rem}
.bad{background:var(--bad)}.ok{background:var(--ok)}.ghost{background:transparent;border:1px solid var(--line)}
.flash{background:#3a2430;border:1px solid var(--bad);padding:.7rem;border-radius:8px;margin-bottom:1rem}
.tag{display:inline-block;padding:.1rem .6rem;border-radius:99px;background:#262b3a;font-size:.8rem}
.filters{display:flex;gap:.5rem;margin-bottom:1rem;flex-wrap:wrap}.filters a{padding:.35rem .9rem;border:1px solid var(--line);border-radius:99px}
.filters a.on{background:var(--acc);color:#fff;border-color:var(--acc)}
.msg{padding:.5rem .7rem;margin:.3rem 0;border-radius:8px;background:#222736}.msg b{font-size:.85rem}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.9rem}td,th{padding:.5rem;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}
form.inline{display:inline}form.inline input{width:auto;display:inline;margin:0;padding:.3rem}
@media(min-width:700px){.two{display:grid;grid-template-columns:1fr 1fr;gap:1.5rem}}
</style></head><body>
<header><a href="/"><b>🎮 GameMarket</b></a>
<nav><a href="/">Browse</a>
{% if user %}<a href="/my">My orders</a>
{% if is_approved %}<a href="/sell/new">Post account</a>{% else %}<a href="/sell/apply">Become a seller</a>{% endif %}
{% if user.role=='admin' %}<a href="/admin">Admin</a>{% endif %}<a href="/account">Account</a><a href="/logout">Logout</a>
{% else %}<a href="/login">Login</a><a href="/register">Sign up</a>{% endif %}</nav></header>
<main>{% for m in get_flashed_messages() %}<div class="flash">{{m}}</div>{% endfor %}{% block body %}{% endblock %}</main>
</body></html>
'''

TEMPLATES["error.html"] = r'''{% extends "base.html" %}{% block body %}<div class="card" style="max-width:480px;margin:auto;text-align:center"><h2>{{msg}}</h2><a class="btn" href="/">Go home</a></div>{% endblock %}
'''

TEMPLATES["home.html"] = r'''{% extends "base.html" %}{% block body %}
<h2>Verified game accounts</h2>
<form method="get" class="two" style="margin-bottom:.5rem"><input name="q" value="{{term}}" placeholder="Search accounts…">
<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:.4rem"><input name="min" value="{{lo}}" placeholder="Min K" inputmode="numeric"><input name="max" value="{{hi}}" placeholder="Max K" inputmode="numeric">
<select name="sort"><option value="new">Newest</option><option value="low" {{'selected' if sort=='low'}}>Cheapest</option><option value="high" {{'selected' if sort=='high'}}>Priciest</option></select></div>
{% if game %}<input type="hidden" name="game" value="{{game}}">{% endif %}<button>Search</button></form>
<div class="filters"><a href="/" class="{{'on' if not game}}">All</a>{% for g in games %}<a href="/?game={{g}}" class="{{'on' if game==g}}">{{g}}</a>{% endfor %}</div>
<p class="mut">{{total}} account{{'' if total==1 else 's'}}</p>
<div class="grid">{% for l in listings %}<a class="card" href="/listing/{{l.id}}" style="color:inherit">
{% if l.image_key %}<img src="{{file_url(l.image_key,3600)}}" alt="" loading="lazy">{% endif %}
<span class="tag">{{l.game}}</span><h3 style="margin:.4rem 0">{{l.title}}</h3><div class="price">K{{'%.2f'|format(l.price)}}</div>
<div class="mut">{{l.seller_name}} ✔{% if l.rating|float>0 %} · ⭐ {{l.rating}}{% endif %}</div></a>
{% else %}<p class="mut">No accounts found.</p>{% endfor %}</div>
{% if pages>1 %}<div class="filters" style="margin-top:1rem;justify-content:center">
{% if page>1 %}<a href="?{{request.args|urlencode_without_page}}page={{page-1}}">← Prev</a>{% endif %}<span class="mut">Page {{page}} of {{pages}}</span>
{% if page<pages %}<a href="?{{request.args|urlencode_without_page}}page={{page+1}}">Next →</a>{% endif %}</div>{% endif %}{% endblock %}
'''

TEMPLATES["kyc.html"] = r'''{% extends "base.html" %}{% block body %}
<h2>{{s.name}} · {{s.phone}}</h2><p>NRC: {{s.nrc_number}} · <a href="{{s.facebook_url}}" target="_blank" rel="noopener">Facebook</a></p>
<p class="mut">Links expire in 5 minutes. Private to admins.</p>
<div class="two"><div><h3>NRC photo</h3><img src="{{file_url(s.nrc_photo_key)}}" style="width:100%"></div>
<div><h3>Face photo</h3><img src="{{file_url(s.selfie_key)}}" style="width:100%"></div></div>
<a href="/admin">← Back</a>{% endblock %}
'''

TEMPLATES["listing.html"] = r'''{% extends "base.html" %}{% block body %}
<div class="two"><div>{% if l.image_key %}<img src="{{file_url(l.image_key,3600)}}" style="width:100%;border-radius:12px" alt="">{% endif %}</div>
<div><span class="tag">{{l.game}}</span><h2>{{l.title}}</h2>
<div class="price" style="font-size:1.6rem">K{{'%.2f'|format(l.price)}}</div>
<p>{{l.description}}</p>
<p class="mut">Seller: <a href="/seller/{{l.seller_id}}">{{l.seller_name}}</a> ✔ verified · ⭐ {{rating.avg}} ({{rating.n}}) · <a href="{{l.facebook_url}}" target="_blank" rel="noopener">Facebook</a></p>
{% if user and user.id==l.seller_id and l.status=='active' %}<a class="btn" href="/sell/{{l.id}}/edit">Edit</a> <form class="inline" method="post" action="/sell/{{l.id}}/remove"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm bad">Remove</button></form>
{% elif l.status=='active' %}<form method="post" action="/buy/{{l.id}}"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button>Buy now</button></form>
<p class="mut">Your money is held by GameMarket until you confirm you received the account.</p>
{% else %}<p class="tag">{{l.status}}</p>{% endif %}</div></div>{% endblock %}
'''

TEMPLATES["my.html"] = r'''{% extends "base.html" %}{% block body %}
{% if listings %}<div class="grid"><div class="card"><div class="mut">Payout on hold</div><div class="price">K{{'%.2f'|format(earn.held)}}</div></div><div class="card"><div class="mut">Paid out</div><div class="price">K{{'%.2f'|format(earn.released)}}</div></div></div>{% endif %}
<h2>My orders</h2><div class="scroll"><table><tr><th>#</th><th>Item</th><th>Amount</th><th>Status</th></tr>
{% for o in orders %}<tr><td><a href="/order/{{o.id}}">{{o.id}}</a></td><td>{{o.title}}</td><td>K{{'%.2f'|format(o.amount)}}</td><td>{{o.status}}</td></tr>{% else %}<tr><td colspan="4" class="mut">None yet</td></tr>{% endfor %}</table></div>
{% if listings %}<h2>My listings</h2><div class="scroll"><table>{% for l in listings %}<tr><td><a href="/listing/{{l.id}}">{{l.title}}</a></td><td>K{{'%.2f'|format(l.price)}}</td><td>{{l.status}}</td><td>{% if l.status=='active' %}<a href="/sell/{{l.id}}/edit">Edit</a>{% endif %}</td></tr>{% endfor %}</table></div>{% endif %}{% endblock %}
'''

TEMPLATES["order.html"] = r'''{% extends "base.html" %}{% block body %}
<h2>Order #{{o.id}} · {{o.title}}</h2>
<p><span class="tag">{{o.status.replace('_',' ')}}</span> K{{'%.2f'|format(o.amount)}} · buyer {{o.buyer_name}} · seller {{o.seller_name}}</p>
{% if o.status=='awaiting_payment' %}<div class="card">Payment is not live yet. An admin will mark this order as paid.</div>{% endif %}
{% if o.status=='paid' and user.id==o.seller_id %}<form method="post" action="/order/{{o.id}}/delivered"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="ok">I have handed over the account</button></form>{% endif %}
{% if o.status=='delivered' and user.id==o.buyer_id %}<form method="post" action="/order/{{o.id}}/confirm"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="ok">I received the account and it works</button></form>{% endif %}
{% if o.status=='completed' %}<p class="mut">Completed. Seller payout is held until {{o.payout_release_at.strftime('%d %b %Y')}}.</p>{% endif %}
{% if dispute %}<div class="flash">Dispute ({{dispute.status}}): {{dispute.reason}}{% if dispute.resolution %}<br>Resolution: {{dispute.resolution}}{% endif %}</div>
{% elif o.status in ('paid','delivered','completed') and o.payout_status!='released' %}
<details><summary>Problem with this order?</summary><form method="post" action="/order/{{o.id}}/dispute"><input type="hidden" name="csrf" value="{{csrf_token()}}"><textarea name="reason" rows="3" required placeholder="What went wrong?"></textarea><button class="bad">Open dispute</button></form></details>{% endif %}
{% if o.status=='completed' and user.id==o.buyer_id %}{% if review %}<p class="mut">Your review: {{'⭐'*review.rating}} {{review.comment}}</p>{% else %}<details open><summary>Rate this seller</summary><form method="post" action="/order/{{o.id}}/review"><input type="hidden" name="csrf" value="{{csrf_token()}}"><select name="rating"><option value="5">⭐⭐⭐⭐⭐ Excellent</option><option value="4">⭐⭐⭐⭐ Good</option><option value="3">⭐⭐⭐ OK</option><option value="2">⭐⭐ Poor</option><option value="1">⭐ Bad</option></select><input name="comment" placeholder="Comment (optional)"><button>Submit review</button></form></details>{% endif %}{% endif %}
<h3 id="chat">Chat</h3>{% for m in msgs %}<div class="msg"><b>{{m.name}}</b><br>{{m.body}}</div>{% else %}<p class="mut">No messages yet.</p>{% endfor %}
<form method="post"><input type="hidden" name="csrf" value="{{csrf_token()}}"><input name="body" placeholder="Type a message" required><button>Send</button></form>{% endblock %}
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
