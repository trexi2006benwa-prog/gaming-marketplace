
from flask import Flask, render_template_string

app = Flask(__name__)

@app.route("/")
def home():
    return render_template_string("""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GameVault | Gaming Marketplace</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            background: #090b10;
            color: #ffffff;
            font-family: Arial, sans-serif;
        }

        nav {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 22px 8%;
            border-bottom: 1px solid #20232c;
        }

        .logo {
            font-size: 25px;
            font-weight: bold;
            color: #f5bd45;
        }

        nav a {
            color: #c5c7ce;
            text-decoration: none;
            margin-left: 25px;
            font-size: 14px;
        }

        .hero {
            padding: 100px 8% 85px;
            text-align: center;
            background: radial-gradient(ellipse at top, #29200e, #090b10 65%);
        }

        .tag {
            color: #f5bd45;
            font-size: 12px;
            letter-spacing: 3px;
            margin-bottom: 25px;
        }

        h1 {
            font-size: clamp(38px, 6vw, 68px);
            max-width: 850px;
            margin: auto;
            line-height: 1.1;
        }

        h1 span {
            color: #f5bd45;
        }

        .hero p {
            color: #a5a8b2;
            max-width: 570px;
            margin: 25px auto;
            line-height: 1.7;
        }

        .btn {
            display: inline-block;
            background: #f5bd45;
            color: #111;
            padding: 15px 25px;
            border-radius: 6px;
            text-decoration: none;
            font-weight: bold;
            margin: 10px;
        }

        .btn.secondary {
            background: transparent;
            color: white;
            border: 1px solid #454956;
        }

        section {
            padding: 65px 8%;
        }

        .section-title {
            font-size: 28px;
            margin-bottom: 12px;
        }

        .section-description {
            color: #969aa5;
            margin-bottom: 30px;
        }

        .games {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 20px;
        }

        .game-card {
            background: #141720;
            border: 1px solid #282d39;
            padding: 30px;
            border-radius: 12px;
            transition: 0.2s;
        }

        .game-card:hover {
            border-color: #f5bd45;
            transform: translateY(-4px);
        }

        .game-icon {
            font-size: 38px;
            margin-bottom: 20px;
        }

        .game-card h3 {
            margin-bottom: 10px;
        }

        .game-card p {
            color: #999eaa;
            font-size: 14px;
            line-height: 1.6;
        }

        .trust {
            background: #11141c;
            text-align: center;
        }

        .trust p {
            color: #a5a8b2;
            max-width: 650px;
            margin: 15px auto;
            line-height: 1.7;
        }

        footer {
            padding: 30px 8%;
            border-top: 1px solid #20232c;
            color: #777d89;
            font-size: 13px;
            text-align: center;
        }

        @media (max-width: 600px) {
            nav {
                padding: 20px 5%;
            }

            nav a {
                margin-left: 10px;
                font-size: 12px;
            }

            .hero {
                padding: 75px 6%;
            }

            section {
                padding: 50px 6%;
            }
        }
    </style>
</head>
<body>

    <nav>
        <div class="logo">GAMEVAULT.</div>
        <div>
            <a href="#games">Games</a>
            <a href="#trust">How it works</a>
            <a href="#">Login</a>
        </div>
    </nav>

    <div class="hero">
        <div class="tag">THE GAMING MARKETPLACE</div>

        <h1>
            Your next gaming account
            <span>starts here.</span>
        </h1>

        <p>
            Discover gaming accounts, explore listings and connect
            with sellers through a marketplace designed with trust
            and security in mind.
        </p>

        <a href="#games" class="btn">Explore Games</a>
        <a href="#" class="btn secondary">Become a Seller</a>
    </div>

    <section id="games">
        <h2 class="section-title">Explore Games</h2>
        <p class="section-description">
            Find accounts from your favourite games.
        </p>

        <div class="games">
            <div class="game-card">
                <div class="game-icon">🎯</div>
                <h3>Call of Duty Mobile</h3>
                <p>Explore CODM account listings, weapons and collections.</p>
            </div>

            <div class="game-card">
                <div class="game-icon">🔫</div>
                <h3>PUBG Mobile</h3>
                <p>Discover PUBG Mobile accounts and rare collections.</p>
            </div>

            <div class="game-card">
                <div class="game-icon">🎮</div>
                <h3>More Games</h3>
                <p>More gaming categories will be added as the marketplace grows.</p>
            </div>
        </div>
    </section>

    <section class="trust" id="trust">
        <h2 class="section-title">Trade with confidence.</h2>
        <p>
            Our goal is to build a marketplace with seller verification,
            secure transaction processes and dispute support.
            Protection features will be introduced as the platform develops.
        </p>
    </section>

    <footer>
        © 2026 GameVault. All rights reserved.
        <br><br>
        Always check the applicable game publisher's account-transfer rules.
    </footer>

</body>
</html>
    """)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
