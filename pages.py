
"""All HTML pages in one place. app.py loads them from here."""

TEMPLATES = {}

TEMPLATES["base.html"] = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#090713">
<title>{% block title %}ZedGames | Zambia Gaming Marketplace{% endblock %}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap" rel="stylesheet">
<style>
:root{
--bg:#090713;--surface:#110e1e;--surface2:#181329;--surface3:#211a36;
--border:#302646;--text:#f6f2ff;--muted:#a59ab9;
--purple:#9561ff;--purple2:#7038eb;--pink:#d45cff;
--green:#37d99a;--red:#ff5575;--yellow:#ffc45c;
--radius:18px;--shadow:0 18px 50px #0005;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{
margin:0;background:var(--bg);color:var(--text);
font-family:'DM Sans',sans-serif;font-size:15px;line-height:1.6;
min-height:100vh;padding-bottom:35px;
background-image:radial-gradient(ellipse at 80% 0%,#5725a322,transparent 38%),
radial-gradient(ellipse at 0% 35%,#39156b18,transparent 35%);
}
a{color:#c2a5ff;text-decoration:none;transition:.2s}
a:hover{color:white}
.wrap{width:min(1160px,calc(100% - 36px));margin:auto}
.top{
position:sticky;top:0;z-index:50;background:#090713eF;
backdrop-filter:blur(18px);border-bottom:1px solid #ffffff12;
}
.bar{height:76px;display:flex;align-items:center;justify-content:space-between;gap:20px}
.logo{display:flex;align-items:center;gap:10px;color:white;font-family:'Space Grotesk',sans-serif;font-size:23px;font-weight:700;letter-spacing:-1px}
.logo-icon{width:39px;height:39px;border-radius:13px;background:linear-gradient(135deg,var(--purple),var(--pink));display:grid;place-items:center;box-shadow:0 5px 24px #9561ff55}
.logo b{color:#b995ff}
.links{display:flex;align-items:center;gap:7px}
.links a{color:var(--muted);font-size:14px;padding:10px 13px;border-radius:11px}
.links a:hover{color:white;background:#ffffff0b}
.links .cta,.btn.primary{
background:linear-gradient(135deg,var(--purple),var(--purple2));
color:white;font-weight:700;box-shadow:0 7px 24px #7038eb40;
}
.links .cta:hover,.btn.primary:hover{filter:brightness(1.15);transform:translateY(-2px)}
main{padding:32px 0 60px;min-height:70vh}
h1,h2,h3,h4{font-family:'Space Grotesk',sans-serif;line-height:1.25;letter-spacing:-.5px}
h1{font-size:clamp(30px,5vw,54px)}
h2{font-size:24px;margin:28px 0 16px}
h3{font-size:18px}
p{margin-top:0}
.mut{color:var(--muted);font-size:13px}
.card{
background:linear-gradient(145deg,#1b1530,#110e1e 75%);
border:1px solid var(--border);border-radius:var(--radius);
padding:22px;box-shadow:0 10px 30px #0002;
}
.card:hover{border-color:#6744a1}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(245px,1fr));gap:18px}
.row{display:flex;align-items:center;justify-content:space-between;gap:12px}
.price{font-size:19px;font-weight:800;color:#d6baff}
.tag,.badge,.pill{
display:inline-flex;align-items:center;gap:5px;
padding:5px 10px;border-radius:99px;font-size:11px;font-weight:700;
background:#9561ff20;color:#c9adff;border:1px solid #9561ff35;
}
.badge{text-transform:capitalize}
.s-awaiting_payment{background:#ffc45c18;color:var(--yellow)}
.s-paid,.s-delivered{background:#9561ff20;color:#c5a5ff}
.s-completed{background:#37d99a18;color:var(--green)}
.s-disputed{background:#ff557518;color:var(--red)}
.s-refunded,.s-cancelled{background:#ffffff10;color:var(--muted)}
input,select,textarea{
display:block;width:100%;padding:13px 15px;margin:7px 0 17px;
border:1px solid var(--border);border-radius:12px;
background:#0c0916;color:white;font:inherit;outline:none;
transition:.2s;
}
input:focus,select:focus,textarea:focus{
border-color:var(--purple);box-shadow:0 0 0 3px #9561ff20;
}
input::placeholder,textarea::placeholder{color:#706580}
input[type=file]{font-size:13px}
label{font-size:13px;color:#c7bad9;font-weight:600}
button,.btn{
display:inline-flex;align-items:center;justify-content:center;gap:8px;
padding:12px 18px;border:0;border-radius:12px;
background:linear-gradient(135deg,var(--purple),var(--purple2));
color:white;font:inherit;font-weight:700;cursor:pointer;
transition:.2s;box-shadow:0 7px 22px #7038eb30;
}
button:hover,.btn:hover{transform:translateY(-2px);filter:brightness(1.12);color:white}
button.sm,.btn.sm{padding:7px 11px;font-size:12px;width:auto}
button.bad,.btn.bad{background:linear-gradient(135deg,#ff5575,#b72d54)}
button.ok,.btn.ok{background:linear-gradient(135deg,#22c88b,#138a69)}
button.ghost,.btn.ghost{background:#ffffff08;border:1px solid var(--border);box-shadow:none;color:#ddd}
form.inline{display:inline}
form.inline input{display:inline-block;width:auto}
.flash{padding:14px 17px;background:#54213a;border:1px solid #a33c69;border-radius:13px;margin-bottom:18px;color:#ffd9e7}
.hero{
position:relative;overflow:hidden;text-align:center;padding:65px 24px 48px;
border:1px solid #ffffff12;border-radius:27px;
background:linear-gradient(125deg,#1c1033,#160f27 50%,#25113d);
box-shadow:var(--shadow);
}
.hero:before{content:"";position:absolute;width:350px;height:350px;background:#8d4dff22;filter:blur(90px);top:-180px;right:-70px}
.hero:after{content:"";position:absolute;width:300px;height:300px;background:#d45cff15;filter:blur(90px);bottom:-190px;left:-80px}
.hero>*{position:relative;z-index:1}
.hero .pill{margin-bottom:18px}
.hero h1{max-width:780px;margin:12px auto;font-size:clamp(34px,6vw,61px)}
.gradient{background:linear-gradient(90deg,#b48aff,#ed8cff);background-clip:text;-webkit-background-clip:text;color:transparent}
.hero p{max-width:610px;margin:15px auto 25px;color:#b9adc9;font-size:16px}
.hsearch{max-width:650px;margin:25px auto 15px;display:flex;gap:10px;padding:7px;background:#090713;border:1px solid #ffffff18;border-radius:15px}
.hsearch input{margin:0;border:0;background:transparent;box-shadow:none}
.hsearch button{white-space:nowrap}
.chips{display:flex;justify-content:center;gap:9px;flex-wrap:wrap;margin:22px 0}
.chips span{font-size:12px;padding:7px 12px;border:1px solid #ffffff17;border-radius:99px;color:#c4b5d6;background:#ffffff06}
.stats{display:flex;justify-content:center;gap:50px;flex-wrap:wrap;margin-top:30px}
.stats div{font-size:12px;color:var(--muted)}
.stats b{display:block;font-family:'Space Grotesk';font-size:25px;color:white}
.section-head{display:flex;align-items:end;justify-content:space-between;gap:12px;margin:30px 0 15px}
.section-head h2{margin:0}
.tiles{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:22px 0}
.tile{
min-height:150px;display:flex;flex-direction:column;justify-content:center;
padding:24px;border-radius:19px;position:relative;overflow:hidden;color:white;
border:1px solid #ffffff18;transition:.2s;
}
.tile:hover{transform:translateY(-4px);color:white;filter:brightness(1.1)}
.tile b{font:700 24px 'Space Grotesk'}
.tile small{color:#ffffffb5}
.tile .emo{font-size:30px}
.codm{background:linear-gradient(125deg,#4c1c5e,#a33d65)}
.pubg{background:linear-gradient(125deg,#6b3914,#bd7a27)}
.lc{background:#151022;border:1px solid var(--border);border-radius:17px;overflow:hidden;color:white;transition:.22s;display:block}
.lc:hover{transform:translateY(-5px);border-color:var(--purple);box-shadow:0 15px 35px #0006;color:white}
.thumb{height:180px;position:relative;background:#211832;overflow:hidden}
.thumb img{width:100%;height:100%;object-fit:cover;transition:.4s}
.lc:hover .thumb img{transform:scale(1.05)}
.ph{height:100%;display:grid;place-items:center;font-size:54px}
.gt{position:absolute;top:12px;left:12px;background:#090713d9;border:1px solid #ffffff25;border-radius:99px;padding:5px 10px;font-size:11px;font-weight:700}
.lb{padding:16px}
.lb h3{font-size:16px;margin:0 0 13px;min-height:40px}
.ver{font-size:11px;color:var(--muted)}
.banner{margin:35px 0;padding:35px;text-align:center;border-radius:22px;background:linear-gradient(120deg,#412079,#702e9c);border:1px solid #ffffff18}
.banner h3{font-size:25px;margin:0 0 8px}
.banner p{color:#e0d0f3}
.banner .btn{background:white;color:#4b267c;box-shadow:none}
.steps3{display:grid;grid-template-columns:repeat(3,1fr);gap:15px}
.steps3 .card b{font-size:27px;color:#b995ff}
.steps3 h3{margin:10px 0}
.filters{display:flex;gap:8px;flex-wrap:wrap;margin:17px 0}
.filters a{padding:8px 14px;border-radius:99px;background:#ffffff07;border:1px solid var(--border);color:var(--muted);font-size:12px}
.filters a.on,.filters a:hover{background:#9561ff25;color:white;border-color:var(--purple)}
.detail{display:grid;grid-template-columns:1.45fr 1fr;gap:24px}
.detail-image{width:100%;max-height:470px;object-fit:cover;border-radius:18px;border:1px solid var(--border)}
.buybox{position:sticky;top:95px;align-self:start}
.bigprice{font:700 34px 'Space Grotesk';color:#d5b7ff;margin:15px 0}
.seller{display:flex;gap:12px;align-items:center;background:#0b0815;padding:13px;border:1px solid var(--border);border-radius:14px;margin:18px 0}
.avatar{height:43px;width:43px;border-radius:14px;display:grid;place-items:center;background:linear-gradient(135deg,var(--purple),var(--pink));font-weight:800}
.safe{padding:0;list-style:none;color:var(--muted);font-size:13px}
.safe li{padding:8px 0;border-bottom:1px solid #ffffff0b}
.stepper{display:flex;gap:7px;margin:25px 0}
.step{flex:1;text-align:center;font-size:11px;color:var(--muted)}
.step i{width:31px;height:31px;margin:0 auto 7px;border-radius:50%;background:#29213b;display:grid;place-items:center;font-style:normal}
.step.done{color:white}
.step.done i{background:linear-gradient(135deg,var(--purple),var(--pink))}
.chat{max-height:350px;overflow:auto;display:flex;flex-direction:column;gap:9px;margin:15px 0}
.msg{max-width:82%;padding:12px 15px;border-radius:14px;background:#211a32;align-self:flex-start;border:1px solid #ffffff0b}
.msg.mine{align-self:flex-end;background:#42267c}
.scroll{overflow-x:auto;border:1px solid var(--border);border-radius:14px}
table{width:100%;border-collapse:collapse;font-size:13px}
td,th{padding:13px 14px;text-align:left;border-bottom:1px solid #ffffff0c;white-space:nowrap}
th{color:var(--muted);background:#0d0a17;font-size:11px;text-transform:uppercase;letter-spacing:.6px}
tr:hover td{background:#ffffff04}
.auth-card{max-width:470px;margin:30px auto}
.auth-brand{text-align:center;margin-bottom:22px}
.auth-brand .logo{justify-content:center}
.tabs{display:none}
footer{border-top:1px solid #ffffff12;padding:28px 0;color:var(--muted);font-size:12px;text-align:center}
@media(max-width:800px){
.bar{height:66px}.links a:not(.cta){display:none}
.detail{grid-template-columns:1fr}.buybox{position:static}
.steps3{grid-template-columns:1fr}
.stats{gap:25px}
}
@media(max-width:560px){
.wrap{width:calc(100% - 24px)}
main{padding-top:20px}
.hero{padding:42px 16px 32px}
.hero h1{font-size:37px}
.tiles{gap:10px}
.tile{padding:16px;min-height:125px}
.tile b{font-size:20px}
.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.thumb{height:125px}
.lb{padding:11px}
.lb h3{font-size:13px;min-height:35px}
.price{font-size:15px}
.ver{font-size:10px}
.card{padding:17px}
.hsearch{flex-direction:column;background:transparent;border:0;padding:0}
.hsearch input{background:#0c0916;border:1px solid var(--border)}
.hsearch button{width:100%}
.tabs{
display:flex;position:fixed;bottom:0;left:0;right:0;z-index:60;
background:#100c1df5;backdrop-filter:blur(18px);
border-top:1px solid var(--border);padding:9px 5px calc(9px + env(safe-area-inset-bottom));
}
.tabs a{flex:1;text-align:center;font-size:10px;color:var(--muted)}
.tabs a span{display:block;font-size:19px;line-height:1.4}
body{padding-bottom:85px}
}
</style>
</head>
<body>
<header class="top">
<div class="wrap bar">
<a class="logo" href="/"><span class="logo-icon">🎮</span>Zed<b>Games</b></a>
<nav class="links">
<a href="/">Marketplace</a>
{% if user %}
<a href="/my">My dashboard</a>
{% if user.role=='admin' %}<a href="/admin">Admin</a>{% endif %}
<a href="/account">Account</a>
<a href="/logout">Logout</a>
{% if is_approved %}<a class="cta" href="/sell/new">+ Sell account</a>
{% else %}<a class="cta" href="/sell/apply">Become a seller</a>{% endif %}
{% else %}
<a href="/login">Login</a><a class="cta" href="/register">Join ZedGames</a>
{% endif %}
</nav>
</div>
</header>
<main class="wrap">
{% for m in get_flashed_messages() %}<div class="flash">✦ {{m}}</div>{% endfor %}
{% block body %}{% endblock %}
</main>
<footer>
<div class="wrap">
<strong style="color:white;font-family:'Space Grotesk'">ZedGames</strong>
<p>Built for gamers in Zambia 🇿🇲</p>
<p>Trade responsibly. Always verify account details before completing a transaction.</p>
</div>
</footer>
<nav class="tabs">
<a href="/"><span>⌂</span>Explore</a>
{% if user %}
<a href="{{'/sell/new' if is_approved else '/sell/apply'}}"><span>＋</span>Sell</a>
<a href="/my"><span>▤</span>Orders</a>
{% if user.role=='admin' %}<a href="/admin"><span>⚙</span>Admin</a>{% endif %}
<a href="/account"><span>◉</span>Account</a>
{% else %}
<a href="/login"><span>↪</span>Login</a>
<a href="/register"><span>＋</span>Join</a>
{% endif %}
</nav>
</body>
</html>
'''

TEMPLATES["home.html"] = r'''{% extends "base.html" %}{% block body %}
{% macro card(l) %}
<a class="lc" href="/listing/{{l.id}}">
<div class="thumb">
{% if l.image_key %}<img src="{{file_url(l.image_key,3600)}}" alt="{{l.title}}" loading="lazy">
{% else %}<div class="ph {{'codm' if l.game=='CODM' else 'pubg'}}">{{'🎯' if l.game=='CODM' else '🪖'}}</div>{% endif %}
<span class="gt">{{l.game}}</span>
</div>
<div class="lb">
<h3>{{l.title}}</h3>
<div class="row"><span class="price">K{{'%.2f'|format(l.price)}}</span>
<span class="ver">⭐ {{l.rating}}</span></div>
<div class="ver" style="margin-top:9px">Seller: {{l.seller_name}}</div>
</div></a>
{% endmacro %}
{% set browsing = game or term or lo or hi or page>1 %}
{% if not browsing %}
<section class="hero">
<span class="pill">🇿🇲 THE GAMING MARKETPLACE</span>
<h1>Your next gaming account is <span class="gradient">waiting for you.</span></h1>
<p>Discover gaming accounts, explore listings and connect with sellers in Zambia. A marketplace built around gamers.</p>
<form method="get" class="hsearch">
<input name="q" placeholder="Search CODM, PUBG, legendary, rare skins...">
<button>⌕ Explore accounts</button>
</form>
<div class="chips">
<span>🎮 Gaming community</span><span>🇿🇲 Made for Zambia</span><span>⭐ Seller ratings</span>
</div>
<div class="stats">
<div><b>{{stats.sellers}}</b>SELLERS</div>
<div><b>{{stats.active}}</b>ACTIVE LISTINGS</div>
<div><b>{{stats.sales}}</b>COMPLETED SALES</div>
</div>
</section>
<h2>Explore games</h2>
<div class="tiles">
{% for g in games %}
<a class="tile {{'codm' if g=='CODM' else 'pubg'}}" href="/?game={{g}}">
<span class="emo">{{'🎯' if g=='CODM' else '🪖'}}</span>
<b>{{g}}</b><small>{{counts.get(g,0)}} available listings →</small>
</a>
{% endfor %}
</div>
{% else %}
<form method="get" class="card" style="margin-bottom:20px">
<div class="two">
<div><label>Search listings</label><input name="q" value="{{term}}" placeholder="Search accounts..."></div>
<div class="two">
<div><label>Minimum price</label><input name="min" value="{{lo}}" placeholder="K"></div>
<div><label>Maximum price</label><input name="max" value="{{hi}}" placeholder="K"></div>
</div></div>
{% if game %}<input type="hidden" name="game" value="{{game}}">{% endif %}
<label>Sort by</label>
<select name="sort"><option value="new">Newest first</option><option value="low" {{'selected' if sort=='low'}}>Lowest price</option><option value="high" {{'selected' if sort=='high'}}>Highest price</option></select>
<button>Apply filters</button>
</form>
<div class="filters"><a href="/">Clear filters</a>{% for g in games %}<a class="{{'on' if game==g}}" href="/?game={{g}}">{{g}}</a>{% endfor %}</div>
{% endif %}
<div class="section-head"><h2>{{'Search results' if browsing else 'Recently listed accounts'}}</h2><span class="mut">{{total}} listings</span></div>
<div class="grid">
{% for l in listings %}{{card(l)}}
{% else %}
<div class="card" style="grid-column:1/-1;text-align:center;padding:45px">
<div style="font-size:40px">🎮</div><h3>No accounts found</h3>
<p class="mut">Try changing your search or check back later.</p>
<a href="/" class="btn ghost">Browse all listings</a>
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
<h2>How ZedGames works</h2>
<div class="steps3">
<div class="card"><b>01</b><h3>Find your account</h3><p class="mut">Browse listings, compare prices and check seller ratings.</p></div>
<div class="card"><b>02</b><h3>Place your order</h3><p class="mut">Follow the platform's order process and check the payment instructions carefully.</p></div>
<div class="card"><b>03</b><h3>Complete the trade</h3><p class="mut">Check the account details and use the order process if you encounter a problem.</p></div>
</div>
<div class="banner"><h3>Have an account to sell?</h3><p>Apply to become a seller and start creating listings.</p><a class="btn" href="/sell/apply">Become a seller →</a></div>
{% endif %}
{% endblock %}
'''

TEMPLATES["auth.html"] = r'''{% extends "base.html" %}{% block body %}
<div class="card auth-card">
<div class="auth-brand"><div class="logo"><span class="logo-icon">🎮</span>Zed<b>Games</b></div></div>
<div style="text-align:center">
<div style="font-size:35px">{{'✨' if mode=='register' else '👋'}}</div>
<h2 style="margin:10px 0">{{'Create your account' if mode=='register' else 'Welcome back'}}</h2>
<p class="mut">{{'Join the Zambian gaming marketplace.' if mode=='register' else 'Login to continue to ZedGames.'}}</p>
</div>
<form method="post">
<input type="hidden" name="csrf" value="{{csrf_token()}}">
{% if mode=='register' %}
<label>Your name</label><input name="name" placeholder="Enter your name" required autocomplete="name">
{% endif %}
<label>Phone number</label><input name="phone" inputmode="tel" placeholder="0977123456" required autocomplete="tel">
<label>Password</label><input name="password" type="password" placeholder="Enter password" required autocomplete="{{'new-password' if mode=='register' else 'current-password'}}">
<button style="width:100%">{{'Create account →' if mode=='register' else 'Login →'}}</button>
</form>
<div style="text-align:center" class="mut">
{% if mode=='register' %}Already have an account? <a href="/login">Login</a>
{% else %}New to ZedGames? <a href="/register">Create an account</a>{% endif %}
</div>
</div>
{% endblock %}
'''

TEMPLATES["account.html"] = r'''{% extends "base.html" %}{% block body %}
<div class="card" style="max-width:580px;margin:auto">
<span class="pill">YOUR PROFILE</span>
<h2>Account settings</h2>
<div class="seller">
<div class="avatar">{{user.name[0]|upper}}</div>
<div><b>{{user.name}}</b><div class="mut">{{user.phone}}</div></div>
</div>
<h3>Change password</h3>
<p class="mut">Choose a strong password that you don't use on other websites.</p>
<form method="post">
<input type="hidden" name="csrf" value="{{csrf_token()}}">
<label>Current password</label><input name="old_password" type="password" required autocomplete="current-password">
<label>New password</label><input name="new_password" type="password" required autocomplete="new-password">
<button style="width:100%">Update password</button>
</form>
<a href="/my" class="btn ghost">Back to dashboard</a>
</div>{% endblock %}
'''

TEMPLATES["error.html"] = r'''{% extends "base.html" %}{% block body %}
<div class="card" style="max-width:550px;margin:50px auto;text-align:center;padding:45px">
<div style="font-size:55px">⚠️</div>
<h2>{{msg}}</h2>
<p class="mut">Something prevented us from completing that request.</p>
<a class="btn" href="/">Return to marketplace</a>
</div>{% endblock %}
'''

TEMPLATES["listing.html"] = r'''{% extends "base.html" %}{% block title %}{{l.title}} | ZedGames{% endblock %}{% block body %}
<p class="mut"><a href="/">← Back to marketplace</a></p>
<div class="detail">
<div>
{% if l.image_key %}
<img class="detail-image" src="{{file_url(l.image_key,3600)}}" alt="{{l.title}}">
{% else %}
<div class="ph {{'codm' if l.game=='CODM' else 'pubg'}}" style="height:350px;border-radius:18px;font-size:80px">{{'🎯' if l.game=='CODM' else '🪖'}}</div>
{% endif %}
<div class="card" style="margin-top:18px">
<span class="tag">{{l.game}}</span>
<h3>About this account</h3>
<p style="white-space:pre-wrap;color:#c6bad7">{{l.description or 'The seller has not added a description.'}}</p>
</div>
</div>
<aside class="card buybox">
<span class="pill">ACCOUNT LISTING</span>
<h1 style="font-size:27px;margin:15px 0">{{l.title}}</h1>
<div class="bigprice">K{{'%.2f'|format(l.price)}}</div>
<div class="seller">
<div class="avatar">{{l.seller_name[0]|upper}}</div>
<div><a href="/seller/{{l.seller_id}}"><b>{{l.seller_name}}</b></a>
<div class="mut">⭐ {{rating.avg}} · {{rating.n}} reviews</div>
<a href="{{l.facebook_url}}" target="_blank" rel="noopener" class="mut">Seller Facebook profile ↗</a>
</div>
</div>
{% if user and user.id==l.seller_id and l.status=='active' %}
<a class="btn" href="/sell/{{l.id}}/edit">Edit listing</a>
<form class="inline" method="post" action="/sell/{{l.id}}/remove"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm bad">Remove listing</button></form>
{% elif l.status=='active' %}
{% if user %}
<form method="post" action="/buy/{{l.id}}"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button style="width:100%">Continue to order →</button></form>
{% else %}
<a class="btn" style="width:100%" href="/login?next=/listing/{{l.id}}">Login to continue</a>
{% endif %}
{% else %}
<span class="badge">{{l.status}}</span>
{% endif %}
<ul class="safe">
<li>🎮 Check all account details before purchasing</li>
<li>⭐ Review seller ratings and feedback</li>
<li>💬 Keep communication on the platform</li>
<li>⚖️ Use the dispute process if available</li>
</ul>
</aside>
</div>{% endblock %}
'''

TEMPLATES["my.html"] = r'''{% extends "base.html" %}{% block body %}
<span class="pill">YOUR DASHBOARD</span>
<h1 style="font-size:34px">Welcome back, {{user.name}}.</h1>
<p class="mut">Manage your orders and marketplace activity.</p>
{% if listings %}
<div class="grid" style="margin:22px 0">
<div class="card"><div class="mut">Payout on hold</div><div class="bigprice" style="font-size:27px">K{{'%.2f'|format(earn.held)}}</div></div>
<div class="card"><div class="mut">Paid out</div><div class="bigprice" style="font-size:27px">K{{'%.2f'|format(earn.released)}}</div></div>
</div>
{% endif %}
<div class="section-head"><h2>My orders</h2><span class="mut">{{orders|length}} orders</span></div>
<div class="scroll"><table>
<tr><th>Order</th><th>Item</th><th>Amount</th><th>Status</th></tr>
{% for o in orders %}
<tr><td><a href="/order/{{o.id}}">#{{o.id}}</a></td><td>{{o.title}}</td><td>K{{'%.2f'|format(o.amount)}}</td><td><span class="badge s-{{o.status}}">{{o.status.replace('_',' ')}}</span></td></tr>
{% else %}<tr><td colspan="4" class="mut">You haven't placed any orders yet.</td></tr>{% endfor %}
</table></div>
{% if listings %}
<div class="section-head"><h2>My listings</h2><a class="btn sm" href="/sell/new">+ New listing</a></div>
<div class="scroll"><table>
<tr><th>Account</th><th>Price</th><th>Status</th><th>Action</th></tr>
{% for l in listings %}
<tr><td><a href="/listing/{{l.id}}">{{l.title}}</a></td><td>K{{'%.2f'|format(l.price)}}</td><td>{{l.status}}</td><td>{% if l.status=='active' %}<a href="/sell/{{l.id}}/edit">Edit</a>{% endif %}</td></tr>
{% endfor %}
</table></div>
{% endif %}
{% endblock %}
'''

TEMPLATES["seller.html"] = r'''{% extends "base.html" %}{% block body %}
<div class="card">
<div class="row">
<div><span class="pill">SELLER PROFILE</span><h1 style="font-size:30px">{{s.name}}</h1>
<p class="mut">⭐ {{rating.avg}} average rating · {{rating.n}} reviews · {{sold}} completed sales</p></div>
<div class="avatar" style="width:65px;height:65px;font-size:25px">{{s.name[0]|upper}}</div>
</div>
<a class="btn ghost" href="{{s.facebook_url}}" target="_blank" rel="noopener">Facebook profile ↗</a>
</div>
<div class="section-head"><h2>Active listings</h2></div>
<div class="grid">
{% for l in listings %}
<a class="lc" href="/listing/{{l.id}}">
<div class="thumb"><div class="ph {{'codm' if l.game=='CODM' else 'pubg'}}">{{'🎯' if l.game=='CODM' else '🪖'}}</div><span class="gt">{{l.game}}</span></div>
<div class="lb"><h3>{{l.title}}</h3><span class="price">K{{'%.2f'|format(l.price)}}</span></div>
</a>
{% else %}<p class="mut">No active listings right now.</p>{% endfor %}
</div>
<h2>Buyer reviews</h2>
{% for r in reviews %}
<div class="card" style="margin-bottom:10px"><b>{{r.buyer_name}}</b><span class="tag">{{'⭐'*r.rating}}</span><p class="mut" style="margin:8px 0 0">{{r.comment}}</p></div>
{% else %}<p class="mut">No reviews yet.</p>{% endfor %}
{% endblock %}
'''

TEMPLATES["sell_apply.html"] = r'''{% extends "base.html" %}{% block body %}
<div class="card" style="max-width:650px;margin:auto">
<span class="pill">SELLER REGISTRATION</span>
<h1 style="font-size:32px">Become a ZedGames seller.</h1>
<p class="mut">Complete your application so the team can review your seller details. Your submitted identification information should only be accessible to authorised administrators.</p>
{% if rejected %}<div class="flash">Your previous application was not approved. You can submit a new application.</div>{% endif %}
<form method="post" enctype="multipart/form-data">
<input type="hidden" name="csrf" value="{{csrf_token()}}">
<label>Facebook profile link</label><input name="facebook_url" placeholder="https://facebook.com/yourname" required>
<label>NRC number</label><input name="nrc_number" required>
<label>Upload a photo of your NRC</label><input type="file" name="nrc_photo" accept="image/*" required>
<label>Upload a clear photo of your face</label><input type="file" name="selfie" accept="image/*" capture="user" required>
<button style="width:100%">Submit seller application →</button>
</form>
<p class="mut">Please ensure your uploaded images are clear and readable.</p>
</div>{% endblock %}
'''

TEMPLATES["sell_edit.html"] = r'''{% extends "base.html" %}{% block body %}
<div class="card" style="max-width:650px;margin:auto">
<span class="pill">SELLER TOOLS</span><h1 style="font-size:32px">Edit your listing</h1>
<form method="post">
<input type="hidden" name="csrf" value="{{csrf_token()}}">
<label>Account title</label><input name="title" value="{{l.title}}" required>
<label>Description</label><textarea name="description" rows="6" placeholder="Describe the account and its contents...">{{l.description}}</textarea>
<label>Price in Kwacha (K)</label><input name="price" type="number" step="0.01" min="1" value="{{l.price}}" required>
<button style="width:100%">Save changes</button>
</form>
<a class="btn ghost" href="/listing/{{l.id}}">Cancel</a>
</div>{% endblock %}
'''

TEMPLATES["sell_new.html"] = r'''{% extends "base.html" %}{% block body %}
<div class="card" style="max-width:650px;margin:auto">
<span class="pill">CREATE A LISTING</span>
<h1 style="font-size:32px">Sell your gaming account.</h1>
<p class="mut">Give buyers accurate information so they understand exactly what they are purchasing.</p>
<form method="post" enctype="multipart/form-data">
<input type="hidden" name="csrf" value="{{csrf_token()}}">
<label>Select game</label>
<select name="game">{% for g in games %}<option>{{g}}</option>{% endfor %}</select>
<label>Listing title</label><input name="title" placeholder="Example: CODM Legendary Account" required>
<label>Description</label><textarea name="description" rows="6" placeholder="Describe skins, weapons, rank, level and other details..."></textarea>
<label>Price (K)</label><input name="price" type="number" step="0.01" min="1" placeholder="Enter your asking price" required>
<label>Account screenshot</label><input type="file" name="image" accept="image/*">
<button style="width:100%">Publish listing →</button>
</form>
</div>{% endblock %}
'''

TEMPLATES["sell_status.html"] = r'''{% extends "base.html" %}{% block body %}
<div class="card" style="max-width:550px;margin:45px auto;text-align:center;padding:38px">
{% if status=='approved' %}
<div style="font-size:55px">🎉</div><span class="pill">APPLICATION APPROVED</span>
<h1 style="font-size:32px">You're ready to sell.</h1>
<p class="mut">Your seller application has been approved. You can now create your first listing.</p>
<a class="btn" href="/sell/new">Create a listing →</a>
{% else %}
<div style="font-size:55px">📋</div><span class="pill">UNDER REVIEW</span>
<h1 style="font-size:32px">Application received.</h1>
<p class="mut">Your seller details are being reviewed. You'll be able to post accounts once your application is approved.</p>
<a class="btn ghost" href="/">Return to marketplace</a>
{% endif %}
</div>{% endblock %}
'''

TEMPLATES["kyc.html"] = r'''{% extends "base.html" %}{% block body %}
<span class="pill">ADMIN · PRIVATE DOCUMENTS</span>
<h1 style="font-size:30px">Seller verification</h1>
<div class="card">
<h2>{{s.name}}</h2>
<p class="mut">{{s.phone}} · NRC: {{s.nrc_number}}</p>
<a class="btn ghost" href="{{s.facebook_url}}" target="_blank" rel="noopener">Facebook profile ↗</a>
<p class="mut" style="margin-top:18px">Document links expire in 5 minutes. Keep these identity documents private.</p>
</div>
<div class="two" style="margin-top:18px">
<div class="card"><h3>NRC photo</h3><img src="{{file_url(s.nrc_photo_key)}}" alt="NRC photo" style="width:100%;border-radius:12px"></div>
<div class="card"><h3>Face photo</h3><img src="{{file_url(s.selfie_key)}}" alt="Seller face photo" style="width:100%;border-radius:12px"></div>
</div>
<p style="margin-top:20px"><a href="/admin">← Back to admin dashboard</a></p>
{% endblock %}
'''

TEMPLATES["order.html"] = r'''{% extends "base.html" %}{% block body %}
<span class="pill">ORDER MANAGEMENT</span>
<h1 style="font-size:32px">Order #{{o.id}}</h1>
<div class="card">
<div class="row"><div><h3 style="margin:0">{{o.title}}</h3><p class="mut">Buyer: {{o.buyer_name}} · Seller: {{o.seller_name}}</p></div>
<div style="text-align:right"><div class="bigprice" style="font-size:25px;margin:0">K{{'%.2f'|format(o.amount)}}</div><span class="badge s-{{o.status}}">{{o.status.replace('_',' ')}}</span></div></div>
{% set idx = {'awaiting_payment':1,'paid':2,'delivered':3,'completed':4,'disputed':2,'refunded':1,'cancelled':1}.get(o.status,1) %}
{% if o.payout_status=='released' %}{% set idx = 5 %}{% endif %}
<div class="stepper">
{% for s in ['Ordered','Paid','Delivered','Confirmed','Seller paid'] %}
<div class="step {{'done' if loop.index<=idx}}"><i>{{loop.index}}</i>{{s}}</div>
{% endfor %}
</div>
</div>
{% if o.status=='awaiting_payment' %}
<div class="flash" style="margin-top:18px">Payment is not live yet. An administrator will mark this order as paid after verifying payment. Unpaid orders expire after 30 minutes.</div>
{% endif %}
{% if o.status=='paid' and user.id==o.seller_id %}
<div class="card" style="margin-top:18px"><h3>Ready to deliver?</h3><p class="mut">Only mark this as delivered after handing over the account.</p>
<form method="post" action="/order/{{o.id}}/delivered"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="ok">Mark account as delivered</button></form></div>
{% endif %}
{% if o.status=='paid' and user.id==o.buyer_id %}
<div class="card" style="margin-top:18px">Your payment has been marked as received. Wait for the seller to hand over the account.</div>
{% endif %}
{% if o.status=='delivered' and user.id==o.buyer_id %}
<div class="card" style="margin-top:18px"><h3>Have you received the account?</h3><p class="mut">Check the login details and confirm that the account works before confirming.</p>
<form method="post" action="/order/{{o.id}}/confirm"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="ok">Confirm account received</button></form>
<p class="mut">No reply in 48 hours = auto-confirmed. Use the dispute process if there is a problem.</p></div>
{% endif %}
{% if o.status=='completed' %}
<div class="card" style="margin-top:18px"><h3>Order completed</h3><p class="mut">Seller payout is held until {{o.payout_release_at.strftime('%d %b %Y')}}.</p></div>
{% endif %}
{% if dispute %}
<div class="flash" style="margin-top:18px">Dispute ({{dispute.status}}): {{dispute.reason}}{% if dispute.resolution %}<br>Decision: {{dispute.resolution}}{% endif %}</div>
{% elif o.status in ('paid','delivered','completed') and o.payout_status!='released' %}
<details style="margin:18px 0" class="card"><summary style="cursor:pointer">⚖️ Report a problem with this order</summary>
<form method="post" action="/order/{{o.id}}/dispute" style="margin-top:15px">
<input type="hidden" name="csrf" value="{{csrf_token()}}">
<textarea name="reason" rows="4" required placeholder="Explain what went wrong..."></textarea>
<button class="bad">Submit dispute</button>
</form></details>
{% endif %}
{% if o.status=='completed' and user.id==o.buyer_id %}
{% if review %}
<div class="card" style="margin-top:18px"><b>Your review</b><p>{{'⭐'*review.rating}} {{review.comment}}</p></div>
{% else %}
<div class="card" style="margin-top:18px"><h3>Rate this seller</h3>
<form method="post" action="/order/{{o.id}}/review">
<input type="hidden" name="csrf" value="{{csrf_token()}}">
<label>Your rating</label>
<select name="rating"><option value="5">⭐⭐⭐⭐⭐ Excellent</option><option value="4">⭐⭐⭐⭐ Good</option><option value="3">⭐⭐⭐ Average</option><option value="2">⭐⭐ Poor</option><option value="1">⭐ Bad</option></select>
<input name="comment" placeholder="Write a comment (optional)">
<button>Submit review</button>
</form></div>
{% endif %}{% endif %}
<h2>Order chat</h2>
<div class="card">
<div class="chat">
{% for m in msgs %}
<div class="msg {{'mine' if m.sender_id==user.id}}"><b>{{m.name}}</b><br>{{m.body}}</div>
{% else %}<p class="mut">No messages yet. Start the conversation.</p>{% endfor %}
</div>
<form method="post">
<input type="hidden" name="csrf" value="{{csrf_token()}}">
<input name="body" placeholder="Write a message..." required>
<button>Send message →</button>
</form>
</div>
{% endblock %}
'''

TEMPLATES["admin.html"] = r'''{% extends "base.html" %}{% block body %}
<span class="pill">ZEDGAMES CONTROL CENTRE</span>
<h1 style="font-size:34px">Admin dashboard</h1>
<p class="mut">Manage users, seller applications, listings and orders.</p>
<div class="grid" style="margin:22px 0">
<div class="card"><div class="mut">Total users</div><div class="bigprice">{{stats.users}}</div></div>
<div class="card"><div class="mut">Pending sellers</div><div class="bigprice">{{stats.pending}}</div></div>
<div class="card"><div class="mut">Active listings</div><div class="bigprice">{{stats.active}}</div></div>
<div class="card"><div class="mut">Open disputes</div><div class="bigprice">{{stats.open_disputes}}</div></div>
<div class="card"><div class="mut">Completed volume</div><div class="bigprice">K{{'%.2f'|format(stats.volume)}}</div></div>
<div class="card"><div class="mut">Held for payout</div><div class="bigprice">K{{'%.2f'|format(stats.held)}}</div></div>
</div>
<div class="section-head"><h2>Seller applications</h2><span class="tag">{{stats.pending}} pending</span></div>
<div class="scroll"><table>
<tr><th>Name</th><th>Phone</th><th>Status</th><th>Actions</th></tr>
{% for s in sellers %}
<tr><td>{{s.name}}</td><td>{{s.phone}}</td><td><span class="badge">{{s.status}}</span></td>
<td>
<a class="btn sm ghost" href="/admin/kyc/{{s.user_id}}">View ID</a>
<form class="inline" method="post" action="/admin/seller/{{s.user_id}}/approve"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm ok">Approve</button></form>
<form class="inline" method="post" action="/admin/seller/{{s.user_id}}/reject"><input type="hidden" name="csrf" value="{{csrf_token()}}"><input name="note" placeholder="Reason"><button class="sm bad">Reject</button></form>
</td></tr>
{% else %}<tr><td colspan="4" class="mut">No pending applications.</td></tr>{% endfor %}
</table></div>
<div class="section-head"><h2>Orders</h2></div>
<div class="scroll"><table>
<tr><th>Order</th><th>Item</th><th>Amount</th><th>Status</th><th>Payout</th><th>Actions</th></tr>
{% for o in orders %}
<tr>
<td><a href="/order/{{o.id}}">#{{o.id}}</a></td><td>{{o.title}}</td>
<td>K{{'%.2f'|format(o.amount)}}</td>
<td><span class="badge s-{{o.status}}">{{o.status.replace('_',' ')}}</span></td>
<td>{{o.payout_status}}{% if o.payout_release_at %}<br><span class="mut">{{o.payout_release_at.strftime('%d %b')}}</span>{% endif %}</td>
<td>
{% if o.status=='awaiting_payment' %}
<form class="inline" method="post" action="/admin/order/{{o.id}}/mark-paid"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm ok">Mark paid</button></form>
<form class="inline" method="post" action="/admin/order/{{o.id}}/cancel"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm ghost">Cancel</button></form>
{% endif %}
{% if o.status=='disputed' %}
<form class="inline" method="post" action="/admin/order/{{o.id}}/complete"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm ok">Side with seller</button></form>
{% endif %}
{% if o.status in ('paid','delivered','disputed') %}
<form class="inline" method="post" action="/admin/order/{{o.id}}/refund"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm bad">Refund</button></form>
{% endif %}
{% if o.payout_status=='held' and o.payout_release_at <= now %}
<form class="inline" method="post" action="/admin/order/{{o.id}}/release"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm ok">Release payout</button></form>
{% endif %}
</td>
</tr>
{% endfor %}
</table></div>
<div class="section-head"><h2>Disputes</h2></div>
{% for d in disputes %}
<div class="card" style="margin-bottom:12px">
<div class="row"><b>Order #{{d.order_id}} · {{d.title}}</b><span class="badge">{{d.status}}</span></div>
<p style="margin-top:12px">{{d.reason}}</p>
{% if d.status=='open' %}
<form method="post" action="/admin/dispute/{{d.id}}/resolve">
<input type="hidden" name="csrf" value="{{csrf_token()}}">
<label>Resolution decision</label><input name="resolution" placeholder="Enter decision" required>
<button class="sm">Mark resolved</button>
</form>
{% else %}<p class="mut">{{d.resolution}}</p>{% endif %}
</div>
{% else %}<p class="mut">No disputes to review.</p>{% endfor %}
<div class="section-head"><h2>User management</h2></div>
<form method="get" class="card">
<label>Search users</label><input name="u" value="{{term}}" placeholder="Search by name or phone">
<button>Search users</button>
</form>
<div class="scroll" style="margin-top:14px"><table>
<tr><th>Name</th><th>Phone</th><th>Role</th><th>Account status</th><th>Action</th></tr>
{% for x in users %}
<tr><td>{{x.name}}</td><td>{{x.phone}}</td><td>{{x.role}}</td><td>{{'Banned' if x.banned else 'Active'}}</td>
<td>{% if x.id!=user.id %}
<form class="inline" method="post" action="/admin/user/{{x.id}}/{{'unban' if x.banned else 'ban'}}">
<input type="hidden" name="csrf" value="{{csrf_token()}}">
<button class="sm {{'ok' if x.banned else 'bad'}}">{{'Unban' if x.banned else 'Ban user'}}</button>
</form>{% endif %}</td></tr>
{% endfor %}
</table></div>
{% endblock %}
'''


# =====================================================================
#  ZedGames v2 design  -  PASTE EVERYTHING BELOW AT THE VERY BOTTOM OF pages.py
#  (keep the rest of pages.py exactly as it is)
# =====================================================================

_PALETTE = {
    "#9561ff": "#7c5cff", "#7038eb": "#5b3fe0", "#d45cff": "#4f8cff",
    "#090713": "#0b0b14", "#110e1e": "#13131f", "#181329": "#171726",
    "#211a36": "#1d1d2e", "#302646": "#26263a", "#a59ab9": "#9a9ab5",
    "#f6f2ff": "#f2f2fa", "#37d99a": "#2fd18b", "#ffc45c": "#ffbf47",
    "#ff5575": "#ff5c7a", "#100c1d": "#0e0e18", "#0c0916": "#0d0d17",
    "#0b0815": "#0d0d17", "#0d0a17": "#0f0f1a", "#1b1530": "#181826",
    "#c2a5ff": "#a99bff", "#d6baff": "#c9bfff", "#b995ff": "#a893ff",
    "#b48aff": "#a893ff", "#ed8cff": "#6fa3ff",
}

_LOGO = ('<svg class="lg" viewBox="0 0 48 48" aria-hidden="true"><defs><linearGradient id="zg" x1="0" y1="0" x2="1" y2="1">'
         '<stop offset="0" stop-color="#7c5cff"/><stop offset="1" stop-color="#4f8cff"/></linearGradient></defs>'
         '<path d="M24 3l17 6v13c0 11-7 19-17 23C14 41 7 33 7 22V9z" fill="url(#zg)"/>'
         '<path d="M15 16h18l-12 16h12" fill="none" stroke="#fff" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>'
         '<circle cx="35" cy="33" r="2.6" fill="#0b0b14"/></svg>')

_CSS = r'''
/* ---- ZedGames v2 ---- */
.two{display:grid;grid-template-columns:1fr 1fr;gap:16px}
body{background-image:radial-gradient(ellipse at 85% -5%,#2a2370 0,transparent 45%)}
.top{top:0;padding:10px 12px 0;background:transparent;border-bottom:0;backdrop-filter:none}
.bar{height:62px;padding:0 10px 0 14px;border-radius:18px;background:#14142296;backdrop-filter:blur(20px) saturate(150%);border:1px solid #ffffff1c;box-shadow:0 12px 36px #0007}
.logo .lg{width:36px;height:36px;flex:none}
.logo b{color:#4f8cff}
.links .cta{animation:none}
button:not(.ghost):not(.bad):not(.ok):hover,.btn:not(.ghost):hover{box-shadow:0 8px 26px #7c5cff70}
.card:hover{border-color:#3d3d5c}
.toasts{position:fixed;top:88px;right:16px;z-index:100;display:flex;flex-direction:column;gap:10px;max-width:min(380px,calc(100% - 32px))}
.toast{padding:13px 17px;border-radius:14px;background:#171726f2;backdrop-filter:blur(14px);border:1px solid #7c5cff77;box-shadow:0 0 26px #7c5cff40;transition:.4s}
.toast.out{opacity:0;transform:translateX(40px)}
/* marketplace */
.mkhead{display:flex;justify-content:space-between;align-items:end;gap:18px;flex-wrap:wrap;margin-bottom:18px}
.mkhead h1{font-size:clamp(28px,4.4vw,44px);line-height:1.1;max-width:16ch}
.msearch{display:flex;gap:8px;flex:1;min-width:250px;max-width:480px;background:#13131f;border:1px solid #26263a;border-radius:14px;padding:6px}
.msearch input{margin:0;border:0;background:none;box-shadow:none}
.mk{display:grid;grid-template-columns:240px 1fr 270px;gap:18px;align-items:start}
.panel{background:#13131f;border:1px solid #26263a;border-radius:16px;padding:18px}
.panel h3{font-size:16px;margin:0 0 12px}
.panel label{display:block;margin-top:12px}
.panel input,.panel select{margin:6px 0 4px}
.fdrawer summary{cursor:pointer;font-weight:700;font-family:'Space Grotesk',sans-serif;font-size:16px;list-style:none}
.sel{display:flex;gap:11px;align-items:center;padding:11px 0;border-top:1px solid #26263a}
.sel:first-of-type{border-top:0}
.trust{margin-left:auto;text-align:right;font:700 15px 'Space Grotesk';color:#2fd18b}
.trust small{display:block;font:400 11px 'DM Sans';color:#9a9ab5}
.hrow{display:flex;gap:14px;overflow-x:auto;scroll-snap-type:x mandatory;padding:4px 2px 14px}
.hrow .lc{flex:0 0 235px;scroll-snap-align:start}
.mk .grid{grid-template-columns:repeat(auto-fill,minmax(205px,1fr));gap:14px}
.lc .thumb{height:140px}
.tier{position:absolute;top:10px;right:10px;font-size:11px;font-weight:700;padding:4px 9px;border-radius:8px;background:#4f8cff2e;color:#9cc0ff;border:1px solid #4f8cff55}
.vb{color:#2fd18b;font-weight:700}
.buy{display:flex;align-items:center;justify-content:space-between;gap:8px}
.chip{display:inline-block;margin:0 6px 6px 0;padding:5px 11px;border-radius:99px;font-size:12px;font-weight:700;background:#4f8cff1f;color:#9cc0ff;border:1px solid #4f8cff44}
/* gallery */
.gal-main{width:100%;aspect-ratio:16/10;object-fit:cover;border-radius:16px;border:1px solid #26263a;background:#13131f}
.gal-th{display:flex;gap:8px;margin-top:10px;overflow-x:auto}
.gal-th img{width:84px;height:62px;object-fit:cover;border-radius:10px;border:2px solid transparent;cursor:pointer;opacity:.7}
.gal-th img.on,.gal-th img:hover{opacity:1;border-color:#7c5cff}
/* sell form */
.sellgrid{display:grid;grid-template-columns:1fr 320px;gap:18px;align-items:start}
.drop{border:2px dashed #7c5cff77;border-radius:16px;padding:26px;text-align:center;background:#7c5cff0f;cursor:pointer;transition:.2s}
.drop:hover,.drop.over{background:#7c5cff22;border-color:#7c5cff}
.drop b{display:block;font:600 18px 'Space Grotesk';margin:6px 0 4px}
.thumbs{display:grid;grid-template-columns:repeat(auto-fill,minmax(96px,1fr));gap:10px;margin-top:14px}
.th{aspect-ratio:1;border-radius:12px;position:relative;background:#171726 center/cover;border:1px solid #26263a}
.th.cover{outline:2px solid #4f8cff}
.th em{position:absolute;left:6px;bottom:6px;font-style:normal;font-size:10px;font-weight:700;background:#4f8cff;color:#06101f;padding:2px 7px;border-radius:6px}
.th button{position:absolute;padding:0;width:22px;height:22px;border-radius:50%;background:#0b0b14cc;font-size:12px;box-shadow:none}
.th .x{right:5px;top:5px}.th .c{left:5px;top:5px}
.tips{margin:14px 0;padding:12px 14px;border-radius:12px;background:#ffbf4714;border:1px solid #ffbf4745;color:#ffe3a6;font-size:13px}
.err{color:#ff5c7a;font-size:13px;min-height:18px;margin-top:8px}
.note{padding:12px 14px;border-radius:12px;background:#2fd18b14;border:1px solid #2fd18b40;color:#a8f0cf;font-size:13px;margin:16px 0}
.s-pending{background:#ffbf4718;color:#ffbf47}.s-active{background:#2fd18b18;color:#2fd18b}.s-rejected,.s-removed{background:#ff5c7a18;color:#ff5c7a}
@media(max-width:960px){.mk,.sellgrid{grid-template-columns:1fr}}
@media(max-width:560px){.mk .grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.lc .thumb{height:104px}.hrow .lc{flex-basis:200px}.two{grid-template-columns:1fr}}
@media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
'''

_JS = r'''<script>
document.querySelectorAll('.toast').forEach(function(t,i){setTimeout(function(){t.classList.add('out');setTimeout(function(){t.remove()},450)},5000+i*600)});
</script>'''

_CARD = r'''{% macro card(l) %}
<a class="lc" href="/listing/{{l.id}}">
<div class="thumb">
{% if l.image_key %}<img src="{{file_url(l.image_key,3600)}}" alt="{{l.title}}" loading="lazy">
{% else %}<div class="ph {{'codm' if l.game=='CODM' else 'pubg'}}">{{'🎯' if l.game=='CODM' else '🪖'}}</div>{% endif %}
<span class="gt">{{'PUBG Mobile' if l.game=='PUBG' else l.game}}</span>
{% if l.tier %}<span class="tier">{{l.tier}}</span>{% endif %}
</div>
<div class="lb">
<h3>{{l.title}}</h3>
<div class="ver" style="margin:-4px 0 12px"><span class="vb">✔ Verified</span> · {{l.seller_name}} · ⭐ {{ '%.1f'|format(l.rating) if l.rating else 'New' }}</div>
<div class="buy"><span class="price">K{{'%.2f'|format(l.price)}}</span><span class="tag">View details</span></div>
</div></a>
{% endmacro %}'''


def _v2_design():
    # 1. restyle the existing base layout (all other pages inherit it)
    b = TEMPLATES["base.html"]
    for old, new in _PALETTE.items():
        b = b.replace(old, new).replace(old.upper(), new)
    b = b.replace('<span class="logo-icon">🎮</span>', _LOGO)
    b = b.replace("</style>", _CSS + "</style>", 1)
    b = b.replace(
        '{% for m in get_flashed_messages() %}<div class="flash">✦ {{m}}</div>{% endfor %}',
        '<div class="toasts">{% for m in get_flashed_messages() %}<div class="toast">✦ {{m}}</div>{% endfor %}</div>',
    )
    b = b.replace("</body>", _JS + "</body>", 1)
    TEMPLATES["base.html"] = b
    TEMPLATES["auth.html"] = TEMPLATES["auth.html"].replace('<span class="logo-icon">🎮</span>', _LOGO)

    # 2. admin: listing approval and Featured / Premium controls
    admin_block = r'''
<div class="section-head"><h2>Listings waiting for approval</h2><span class="tag">{{pending_listings|length}} pending</span></div>
<div class="scroll"><table>
<tr><th>Listing</th><th>Seller</th><th>Tier</th><th>Level</th><th>Price</th><th>Actions</th></tr>
{% for l in pending_listings %}
<tr><td><a href="/listing/{{l.id}}">{{l.title}}</a></td><td>{{l.seller_name}}</td><td>{{l.tier}}</td><td>{{l.level or ''}}</td><td>K{{'%.2f'|format(l.price)}}</td>
<td>
<form class="inline" method="post" action="/admin/listing/{{l.id}}/approve"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm ok">Approve</button></form>
<form class="inline" method="post" action="/admin/listing/{{l.id}}/reject"><input type="hidden" name="csrf" value="{{csrf_token()}}"><input name="note" placeholder="Reason"><button class="sm bad">Reject</button></form>
</td></tr>
{% else %}<tr><td colspan="6" class="mut">No listings waiting.</td></tr>{% endfor %}
</table></div>
<div class="section-head"><h2>Live listings</h2></div>
<div class="scroll"><table>
<tr><th>Listing</th><th>Seller</th><th>Price</th><th>Tags</th><th>Actions</th></tr>
{% for l in live_listings %}
<tr><td><a href="/listing/{{l.id}}">{{l.title}}</a></td><td>{{l.seller_name}}</td><td>K{{'%.2f'|format(l.price)}}</td>
<td>{% if l.featured %}<span class="tag">Featured</span> {% endif %}{% if l.premium %}<span class="tag">Premium</span>{% endif %}</td>
<td>
<form class="inline" method="post" action="/admin/listing/{{l.id}}/feature"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm ghost">{{'Unfeature' if l.featured else 'Feature'}}</button></form>
<form class="inline" method="post" action="/admin/listing/{{l.id}}/premium"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm ghost">{{'Remove premium' if l.premium else 'Make premium'}}</button></form>
<form class="inline" method="post" action="/admin/listing/{{l.id}}/remove"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm bad">Remove</button></form>
</td></tr>
{% else %}<tr><td colspan="5" class="mut">No live listings.</td></tr>{% endfor %}
</table></div>
'''
    marker = '<div class="section-head"><h2>Orders</h2></div>'
    if marker in TEMPLATES["admin.html"]:
        TEMPLATES["admin.html"] = TEMPLATES["admin.html"].replace(marker, admin_block + marker, 1)

    # 3. my dashboard: show a clear status badge for each listing
    TEMPLATES["my.html"] = TEMPLATES["my.html"].replace(
        "<td>{{l.status}}</td>", '<td><span class="badge s-{{l.status}}">{{l.status}}</span>{% if l.reject_note %}<div class="mut">{{l.reject_note}}</div>{% endif %}</td>'
    ).replace("{% if l.status=='active' %}<a href=\"/sell/{{l.id}}/edit\">Edit</a>{% endif %}", "{% if l.status in ('active','pending','rejected') %}<a href=\"/sell/{{l.id}}/edit\">Edit</a>{% endif %}")

    # 4. new marketplace page
    TEMPLATES["home.html"] = '{% extends "base.html" %}{% block body %}\n' + _CARD + r'''
{% set browsing = game or term or lo or hi or lvl or page>1 %}
<div class="mkhead">
<h1>Find a stacked account you can trust.</h1>
<form method="get" class="msearch"><input name="q" value="{{term}}" placeholder="Search tier, skins, level..."><button>Search</button></form>
</div>
<div class="mk">
<aside class="panel">
<details class="fdrawer" open><summary>Filter accounts</summary>
<form method="get">
<label>Game</label>
<select name="game"><option value="">All games</option>{% for g in games %}<option value="{{g}}" {{'selected' if game==g}}>{{'PUBG Mobile' if g=='PUBG' else g}}</option>{% endfor %}</select>
<label>Minimum level</label><input name="lvl" type="number" min="0" value="{{lvl}}" placeholder="e.g. 100">
<label>Price (Kwacha)</label>
<div class="two" style="gap:8px"><input name="min" value="{{lo}}" placeholder="Min K"><input name="max" value="{{hi}}" placeholder="Max K"></div>
<label>Sort by</label>
<select name="sort"><option value="new">Newest first</option><option value="low" {{'selected' if sort=='low'}}>Lowest price</option><option value="high" {{'selected' if sort=='high'}}>Highest price</option></select>
<input type="hidden" name="q" value="{{term}}">
<button style="width:100%;margin-top:10px">Apply filters</button>
{% if browsing %}<a class="btn ghost" style="width:100%;margin-top:8px" href="/">Clear filters</a>{% endif %}
</form></details>
</aside>
<div>
{% if featured and not browsing %}
<div class="section-head"><h2>Featured accounts</h2></div>
<div class="hrow">{% for l in featured %}{{card(l)}}{% endfor %}</div>
{% endif %}
<div class="section-head"><h2>{{'Search results' if browsing else 'Recently listed'}}</h2><span class="mut">{{total}} accounts</span></div>
<div class="grid">
{% for l in listings %}{{card(l)}}
{% else %}
<div class="card" style="grid-column:1/-1;text-align:center;padding:40px"><div style="font-size:38px">🎮</div><h3>No accounts found</h3><p class="mut">Try a different search or check back soon.</p><a href="/" class="btn ghost">Browse all</a></div>
{% endfor %}
</div>
{% if pages>1 %}
<div class="filters" style="justify-content:center;margin:25px">
{% if page>1 %}<a href="?{{request.args|urlencode_without_page}}page={{page-1}}">← Previous</a>{% endif %}
<span class="mut">Page {{page}} of {{pages}}</span>
{% if page<pages %}<a href="?{{request.args|urlencode_without_page}}page={{page+1}}">Next →</a>{% endif %}
</div>{% endif %}
</div>
<aside class="panel">
<h3>Top sellers</h3>
{% for s in top_sellers %}
<a class="sel" href="/seller/{{s.id}}"><div class="avatar">{{s.name[0]|upper}}</div><div><b>{{s.name}}</b><div class="mut">{{s.sales}} sales · ⭐ {{s.rating}}</div></div><div class="trust">{{s.trust}}%<small>trust</small></div></a>
{% else %}<p class="mut" style="margin:0">Top sellers appear here after their first completed sales.</p>{% endfor %}
<p class="mut" style="margin:12px 0 0">Trust is worked out from completed sales, ratings and disputes.</p>
</aside>
</div>
<div class="banner"><h3>Have a stacked account?</h3><p>Get verified and start selling to gamers across Zambia.</p><a class="btn" href="/sell/apply">Become a seller →</a></div>
{% endblock %}
'''

    # 5. listing page with gallery and specs
    TEMPLATES["listing.html"] = r'''{% extends "base.html" %}{% block title %}{{l.title}} | ZedGames{% endblock %}{% block body %}
<p class="mut"><a href="/">← Back to marketplace</a></p>
<div class="detail">
<div>
{% if images %}
<img class="gal-main" id="gm" src="{{file_url(images[0].image_key,3600)}}" alt="{{l.title}}">
{% if images|length>1 %}<div class="gal-th">{% for im in images %}<img src="{{file_url(im.image_key,3600)}}" alt="Screenshot {{loop.index}}" class="{{'on' if loop.first}}" onclick="document.getElementById('gm').src=this.src;document.querySelectorAll('.gal-th img').forEach(function(x){x.classList.remove('on')});this.classList.add('on')">{% endfor %}</div>{% endif %}
{% elif l.image_key %}<img class="gal-main" src="{{file_url(l.image_key,3600)}}" alt="{{l.title}}">
{% else %}<div class="ph {{'codm' if l.game=='CODM' else 'pubg'}}" style="height:340px;border-radius:16px;font-size:80px">{{'🎯' if l.game=='CODM' else '🪖'}}</div>{% endif %}
<div class="card" style="margin-top:18px">
<span class="chip">{{'PUBG Mobile' if l.game=='PUBG' else l.game}}</span>{% if l.tier %}<span class="chip">Tier: {{l.tier}}</span>{% endif %}{% if l.level %}<span class="chip">Level {{l.level}}</span>{% endif %}
{% if l.skins %}<h3>Skins</h3><p style="color:#c6c6dc">{{l.skins}}</p>{% endif %}
{% if l.weapons %}<h3>Weapons</h3><p style="color:#c6c6dc">{{l.weapons}}</p>{% endif %}
<h3>About this account</h3>
<p style="white-space:pre-wrap;color:#c6c6dc">{{l.description or 'The seller has not added a description.'}}</p>
</div>
</div>
<aside class="card buybox">
{% if l.status!='active' %}<span class="badge s-{{l.status}}">{{l.status}}</span>{% else %}<span class="pill">✔ VERIFIED SELLER</span>{% endif %}
<h1 style="font-size:26px;margin:15px 0">{{l.title}}</h1>
<div class="bigprice">K{{'%.2f'|format(l.price)}}</div>
<div class="seller">
<div class="avatar">{{l.seller_name[0]|upper}}</div>
<div><a href="/seller/{{l.seller_id}}"><b>{{l.seller_name}}</b></a>
<div class="mut">⭐ {{rating.avg}} · {{rating.n}} reviews</div>
<a href="{{l.facebook_url}}" target="_blank" rel="noopener" class="mut">Seller Facebook profile ↗</a></div>
</div>
{% if l.status=='rejected' and l.reject_note %}<div class="flash">Not approved: {{l.reject_note}}</div>{% endif %}
{% if user and user.id==l.seller_id and l.status in ('active','pending','rejected') %}
<a class="btn" href="/sell/{{l.id}}/edit">Edit listing</a>
<form class="inline" method="post" action="/sell/{{l.id}}/remove"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button class="sm bad">Remove listing</button></form>
{% elif l.status=='active' %}
{% if user %}<form method="post" action="/buy/{{l.id}}"><input type="hidden" name="csrf" value="{{csrf_token()}}"><button style="width:100%">Continue to order →</button></form>
{% else %}<a class="btn" style="width:100%" href="/login?next=/listing/{{l.id}}">Login to continue</a>{% endif %}
{% endif %}
<ul class="safe">
<li>🎮 Check every detail before you order</li>
<li>⭐ Review the seller's ratings</li>
<li>💬 Keep all chat inside the order</li>
<li>⚖️ Use the dispute button if anything is wrong</li>
</ul>
</aside>
</div>{% endblock %}
'''

    # 6. seller listing form with drag-and-drop screenshots
    TEMPLATES["sell_new.html"] = r'''{% extends "base.html" %}{% block body %}
<span class="pill">CREATE A LISTING</span>
<h1 style="font-size:32px;margin:12px 0 18px">List your account</h1>
<form method="post" enctype="multipart/form-data">
<input type="hidden" name="csrf" value="{{csrf_token()}}">
<div class="sellgrid">
<div class="panel">
<h3>Screenshots</h3>
<div class="drop" id="drop" tabindex="0" role="button"><div style="font-size:30px">🖼️</div><b>Drop screenshots here or tap to choose</b><span class="mut">Up to 6 images · JPG, PNG or WEBP · 5 MB each</span></div>
<input type="file" id="imgs" name="images" accept="image/jpeg,image/png,image/webp" multiple>
<div class="thumbs" id="thumbs"></div>
<div class="err" id="err" role="alert"></div>
<div class="tips">Show your profile and level, rank or tier, skins, weapons and inventory. The first image is the cover. Never include your password in a screenshot or in the description.</div>
<div class="two">
<div><label>Game</label><select name="game" id="f-game">{% for g in games %}<option value="{{g}}">{{'PUBG Mobile' if g=='PUBG' else g}}</option>{% endfor %}</select></div>
<div><label>Tier / rank</label><input name="tier" id="f-tier" placeholder="e.g. Legendary"></div>
<div><label>Level</label><input name="level" type="number" min="0" max="1000" placeholder="e.g. 150"></div>
<div><label>Price (K)</label><input name="price" id="f-price" type="number" step="0.01" min="1" required placeholder="Asking price"></div>
</div>
<label>Title</label><input name="title" id="f-title" required placeholder="Example: Level 150 Legendary account, 12 skins">
<label>Skins</label><input name="skins" placeholder="e.g. Pharaoh DL Q33, Hollow Knight M4">
<label>Weapons</label><input name="weapons" placeholder="e.g. Peacemaker, Kilo Bolt-Action">
<label>Description</label><textarea name="description" rows="4" placeholder="Anything buyers should know..."></textarea>
<div class="note">After you publish, an admin reviews the listing. You can follow its status in your dashboard.</div>
<button style="width:100%" id="pubbtn">Publish listing</button>
</div>
<aside class="panel" style="position:sticky;top:90px">
<h3>How buyers will see it</h3>
<div class="lc" style="cursor:default"><div class="thumb" id="pv-img"><div class="ph codm">🎯</div><span class="gt" id="pv-game">CODM</span><span class="tier" id="pv-tier" style="display:none"></span></div>
<div class="lb"><h3 id="pv-title">Your title</h3><div class="ver" style="margin:-4px 0 12px"><span class="vb">✔ Verified</span> · You</div><div class="buy"><span class="price" id="pv-price">K0</span><span class="tag">View details</span></div></div></div>
</aside>
</div>
</form>
<script>
(function(){
var files=[],MAX=6,input=document.getElementById('imgs'),th=document.getElementById('thumbs'),dz=document.getElementById('drop'),err=document.getElementById('err');
input.style.display='none';
function sync(){var dt=new DataTransfer();files.forEach(function(f){dt.items.add(f)});input.files=dt.files;render()}
function add(list){err.textContent='';Array.from(list).forEach(function(f){
if(files.length>=MAX){err.textContent='You can add up to 6 images.';return}
if(!/^image\/(jpeg|png|webp)$/.test(f.type)){err.textContent='Only JPG, PNG or WEBP images are allowed.';return}
if(f.size>5*1024*1024){err.textContent=f.name+' is larger than 5 MB.';return}
files.push(f)});sync()}
function render(){th.innerHTML='';files.forEach(function(f,i){
var d=document.createElement('div');d.className='th'+(i==0?' cover':'');var u=URL.createObjectURL(f);d.style.backgroundImage='url('+u+')';
if(i==0){var e=document.createElement('em');e.textContent='Cover';d.appendChild(e)}
var x=document.createElement('button');x.type='button';x.className='x';x.textContent='×';x.setAttribute('aria-label','Remove image');x.onclick=function(){files.splice(i,1);sync()};d.appendChild(x);
if(i>0){var c=document.createElement('button');c.type='button';c.className='c';c.textContent='★';c.setAttribute('aria-label','Make cover');c.onclick=function(){files.unshift(files.splice(i,1)[0]);sync()};d.appendChild(c)}
th.appendChild(d)});
var pv=document.getElementById('pv-img');var first=pv.querySelector('img');
if(files[0]){if(!first){first=document.createElement('img');pv.insertBefore(first,pv.firstChild)}first.src=URL.createObjectURL(files[0]);var p=pv.querySelector('.ph');if(p)p.style.display='none'}
else{if(first)first.remove();var p2=pv.querySelector('.ph');if(p2)p2.style.display=''}}
dz.onclick=function(){input.click()};
dz.onkeydown=function(e){if(e.key=='Enter'||e.key==' '){e.preventDefault();input.click()}};
input.onchange=function(){var l=Array.from(input.files);files=files.concat([]);add(l.filter(function(f){return files.indexOf(f)<0}))};
['dragover','dragenter'].forEach(function(n){dz.addEventListener(n,function(e){e.preventDefault();dz.classList.add('over')})});
['dragleave','drop'].forEach(function(n){dz.addEventListener(n,function(e){e.preventDefault();dz.classList.remove('over')})});
dz.addEventListener('drop',function(e){add(e.dataTransfer.files)});
function bind(i,o,f){var a=document.getElementById(i);a.oninput=a.onchange=function(){document.getElementById(o).textContent=f(a.value)}}
bind('f-title','pv-title',function(v){return v||'Your title'});
bind('f-price','pv-price',function(v){return 'K'+(Number(v)||0).toLocaleString()});
bind('f-game','pv-game',function(v){return v=='PUBG'?'PUBG Mobile':v});
var t=document.getElementById('f-tier'),pt=document.getElementById('pv-tier');
t.oninput=function(){pt.textContent=t.value;pt.style.display=t.value?'':'none'};
document.querySelector('form').onsubmit=function(e){if(!files.length){e.preventDefault();err.textContent='Add at least one screenshot of the account.'}};
})();
</script>
{% endblock %}
'''

    # 7. edit form with the new fields
    TEMPLATES["sell_edit.html"] = r'''{% extends "base.html" %}{% block body %}
<div class="card" style="max-width:650px;margin:auto">
<span class="pill">SELLER TOOLS</span><h1 style="font-size:30px;margin:12px 0 4px">Edit your listing</h1>
<p class="mut">Status: <span class="badge s-{{l.status}}">{{l.status}}</span></p>
<form method="post">
<input type="hidden" name="csrf" value="{{csrf_token()}}">
<label>Title</label><input name="title" value="{{l.title}}" required>
<div class="two">
<div><label>Tier / rank</label><input name="tier" value="{{l.tier or ''}}"></div>
<div><label>Level</label><input name="level" type="number" min="0" max="1000" value="{{l.level or ''}}"></div>
</div>
<label>Skins</label><input name="skins" value="{{l.skins or ''}}">
<label>Weapons</label><input name="weapons" value="{{l.weapons or ''}}">
<label>Description</label><textarea name="description" rows="5">{{l.description}}</textarea>
<label>Price in Kwacha (K)</label><input name="price" type="number" step="0.01" min="1" value="{{l.price}}" required>
<button style="width:100%">Save changes</button>
</form>
<a class="btn ghost" style="margin-top:10px" href="/listing/{{l.id}}">Cancel</a>
</div>{% endblock %}
'''


_v2_design()

