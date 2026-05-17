from flask import Flask, request
from html import escape

from suppression_store import append_unsubscribe
from unsubscribe_tokens import verify_token

app = Flask(__name__)

@app.get("/")
def home():
    return "Unsubscribe service is running.", 200

@app.get("/healthz")
def healthz():
    return "ok", 200

@app.get("/unsubscribe/<token>")
def unsubscribe_page(token):
    data = verify_token(token)

    if not data:
        return "Invalid unsubscribe link.", 400

    return f"""
    <!doctype html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>Unsubscribe</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                max-width: 640px;
                margin: 60px auto;
                line-height: 1.5;
                padding: 0 20px;
            }}
            button {{
                font-size: 16px;
                padding: 10px 16px;
                cursor: pointer;
            }}
            .muted {{
                color: #666;
                font-size: 14px;
            }}
        </style>
    </head>
    <body>
        <h1>Unsubscribe</h1>

        <p>
            Click the button below to stop receiving outreach from Harvard Undergraduate CBE.
        </p>

        <form method="POST" action="/unsubscribe/{escape(token)}">
            <button type="submit">Unsubscribe</button>
        </form>
    </body>
    </html>
    """, 200

@app.post("/unsubscribe/<token>")
def unsubscribe_submit(token):
    data = verify_token(token)

    if not data:
        return "Invalid unsubscribe link.", 400

    email = data["email"]
    campaign_id = data.get("campaign_id", "")

    source = detect_unsubscribe_source()

    append_unsubscribe(
        email = email,
        reason = "unsubscribe",
        source = source,
        campaign_id = campaign_id,
    )

    return f"""
    <!doctype html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>Unsubscribed</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                max-width: 640px;
                margin: 60px auto;
                line-height: 1.5;
                padding: 0 20px;
            }}
        </style>
    </head>
    <body>
        <h1>You have been unsubscribed.</h1>
        <p>
            You will no longer receive outreach emails from Harvard Undergraduate CBE.
        </p>
    </body>
    </html>
    """, 200

def detect_unsubscribe_source():
    if request.form.get("List-Unsubscribe") == "One-Click":
        return "one-click-header"

    raw_body = request.get_data(as_text = True) or ""

    if "List-Unsubscribe=One-Click" in raw_body:
        return "one-click-header"

    if request.headers.get("List-Unsubscribe") == "One-Click":
        return "one-click-header"

    return "unsubscribe-page-form"

if __name__ == "__main__":
    app.run(debug = True)