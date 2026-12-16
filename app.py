"""Soko Bora Supermarket help desk backend.

Run the website:   python app.py          then open http://localhost:8000
Run in terminal:   python app.py --cli

No extra packages needed (standard library only).
Put index.html, styles.css and script.js in the same folder as this file.
"""

import difflib
import json
import os
import re
import sys
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

# ---------------------------------------------------------------------------
# Store details - EDIT THESE to your real information.
# ---------------------------------------------------------------------------
STORE = {
    "phone": os.getenv("SOKO_PHONE", "[254 705 856 703]"),
    "whatsapp": os.getenv("SOKO_WHATSAPP", "[0705 856 703]"),
    "email": os.getenv("SOKO_EMAIL", "[deniswanyoike2020@gmail.com]"),
    "paybill": os.getenv("SOKO_PAYBILL", "[123456]"),
    "hours": os.getenv("SOKO_HOURS", "[Mon-Sat 8am-8pm, Sun 9am-6pm]"),
}

# ---------------------------------------------------------------------------
# Help topics. To add a topic, copy one block and change it.
#   keywords: words or phrases that trigger the topic (lowercase)
#   menu:     True = shows as a quick button in the chat
#   related:  ids of topics offered as follow-up buttons
# ---------------------------------------------------------------------------
TOPICS = [
    {
        "id": "delivery", "title": "Delivery", "menu": True,
        "keywords": ["delivery", "deliver", "shipping", "ship", "courier",
                     "how long", "when will", "arrive", "peleka", "usafirishaji"],
        "answer": "Delivery options, fees and timing are confirmed for your order at checkout.\n"
                  "For an existing order, provide your order number through the contact options.",
        "related": ["delivery_areas", "track_order", "how_to_order"],
    },
    {
        "id": "delivery_areas", "title": "Delivery areas & fees",
        "keywords": ["delivery fee", "delivery cost", "areas", "area", "location",
                     "do you deliver", "free delivery", "fee", "charges"],
        "answer": "Available delivery areas and fees are shown for your address at checkout.\n"
                  "If your address is not available, contact the store before placing the order.",
        "related": ["delivery", "bulk_orders"],
    },
    {
        "id": "track_order", "title": "Track my order", "menu": True,
        "keywords": ["track", "tracking", "where is my order", "order status",
                     "status", "late", "delayed", "not arrived", "order number"],
        "answer": "To track an order, have your order number ready (it's in your SMS or email) "
                  f"and contact us on WhatsApp at {STORE['whatsapp']}.\n"
                  "If it's more than 5 days late, we'll follow up with the rider for you.",
        "related": ["delivery", "contact"],
    },
    {
        "id": "payment", "title": "Payment", "menu": True,
        "keywords": ["payment", "pay", "paying", "card", "visa", "mastercard",
                     "cash", "malipo", "lipa", "methods"],
        "answer": "We accept M-Pesa, Visa, and Mastercard.",
        "related": ["mpesa", "refunds", "vouchers"],
    },
    {
        "id": "mpesa", "title": "Paying with M-Pesa",
        "keywords": ["mpesa", "m pesa", "paybill", "till", "stk", "lipa na mpesa",
                     "mpesa failed", "payment failed"],
        "answer": f"Pay via M-Pesa Paybill {STORE['paybill']} and use your order number as the account number.\n"
                  "If money left your M-Pesa but the order isn't confirmed, don't pay again. "
                  "Send us the M-Pesa confirmation code and we'll sort it out.",
        "related": ["payment", "contact"],
    },
    {
        "id": "returns", "title": "Returns", "menu": True,
        "keywords": ["return", "returns", "returning", "exchange", "wrong item",
                     "damaged", "broken", "expired", "rudisha"],
        "answer": "Items can be returned within 7 days of purchase.\n"
                  "Bring the item and your receipt to any branch, or contact us if it was delivered.",
        "related": ["refunds", "complaints", "branches"],
    },
    {
        "id": "refunds", "title": "Refunds",
        "keywords": ["refund", "refunds", "money back", "reversal", "reverse"],
        "answer": "Once a return is approved, the refund goes back to the way you paid "
                  "(M-Pesa or card). Card refunds can take a few days to show on your statement.",
        "related": ["returns", "payment"],
    },
    {
        "id": "hours", "title": "Opening hours", "menu": True,
        "keywords": ["hours", "open", "opening", "close", "closing", "time",
                     "sunday", "holiday", "saa ngapi"],
        "answer": f"We are open {STORE['hours']}.",
        "related": ["branches", "contact"],
    },
    {
        "id": "branches", "title": "Branches", "menu": True,
        "keywords": ["branch", "branches", "store", "shop", "near me", "nearest",
                     "address", "directions", "where are you"],
        "answer": "Ask us for the branch nearest you, or check the store locator on our website.\n"
                  f"You can also call {STORE['phone']} for directions.",
        "related": ["hours", "stock"],
    },
    {
        "id": "how_to_order", "title": "How to order",
        "keywords": ["order", "how to order", "buy", "online", "place order",
                     "shop online", "agiza", "nunua"],
        "answer": "1. Add items to your cart on our website or WhatsApp us your list.\n"
                  "2. Choose delivery or pick-up.\n"
                  "3. Pay with M-Pesa or card and you'll get a confirmation SMS.",
        "related": ["payment", "delivery", "account"],
    },
    {
        "id": "offers", "title": "Offers & promotions", "menu": True,
        "keywords": ["offer", "offers", "promo", "promotion", "discount", "sale",
                     "deal", "deals", "punguzo", "bei"],
        "answer": "Our weekly offers are posted on our website and social pages every Monday. "
                  "Loyalty members also get exclusive discounts.",
        "related": ["loyalty", "vouchers"],
    },
    {
        "id": "loyalty", "title": "Loyalty points",
        "keywords": ["loyalty", "points", "rewards", "member", "membership",
                     "card points", "redeem"],
        "answer": "Loyalty registration, point earning and redemption depend on the current store programme.\n"
                  "Please ask at a till or contact the store to confirm eligibility.",
        "related": ["offers", "account"],
    },
    {
        "id": "stock", "title": "Product availability",
        "keywords": ["stock", "available", "availability", "in stock", "out of stock",
                     "do you have", "do you sell", "product", "item"],
        "answer": f"Stock changes daily per branch. Send the product name and your branch on WhatsApp "
                  f"({STORE['whatsapp']}) and we'll check for you.",
        "related": ["branches", "how_to_order"],
    },
    {
        "id": "vouchers", "title": "Gift vouchers",
        "keywords": ["voucher", "vouchers", "gift", "gift card", "coupon"],
        "answer": "Voucher availability, denominations and where they can be used should be confirmed with the store before purchase.",
        "related": ["payment", "offers"],
    },
    {
        "id": "bulk_orders", "title": "Bulk & business orders",
        "keywords": ["bulk", "wholesale", "corporate", "business", "large order",
                     "event", "office", "school", "jumla"],
        "answer": f"For bulk, office or event orders, email {STORE['email']} with your list "
                  "and delivery date and our team will send a quote.",
        "related": ["delivery_areas", "contact"],
    },
    {
        "id": "account", "title": "My account",
        "keywords": ["open account", "open an account", "create account", "create an account",
                     "account", "login", "log in", "sign in", "password",
                     "register", "sign up", "profile", "forgot"],
        "answer": "Use \"Forgot password\" on the login page to reset your password.\n"
                  "To change your phone number or delete your account, contact us.",
        "related": ["contact", "loyalty"],
    },
    {
        "id": "complaints", "title": "Complaints & feedback", "menu": True,
        "keywords": ["complaint", "complain", "feedback", "bad service", "rude",
                     "unhappy", "problem", "issue", "lalamiko"],
        "answer": f"We're sorry about that. Please email {STORE['email']} or WhatsApp "
                  f"{STORE['whatsapp']} with details (and your receipt or order number). "
                  "We aim to reply within one working day.",
        "related": ["contact", "returns"],
    },
    {
        "id": "contact", "title": "Talk to a person", "menu": True,
        "keywords": ["contact", "agent", "human", "person", "call", "phone",
                     "number", "email", "whatsapp", "talk", "speak", "customer care"],
        "answer": f"Phone: {STORE['phone']}\nWhatsApp: {STORE['whatsapp']}\n"
                  f"Email: {STORE['email']}\nAvailable {STORE['hours']}.",
        "related": ["complaints", "hours"],
    },
    {
        "id": "careers", "title": "Jobs at Soko Bora",
        "keywords": ["job", "jobs", "career", "careers", "vacancy", "hiring",
                     "employment", "kazi", "internship"],
        "answer": f"Open positions are posted on our website. You can also email your CV to {STORE['email']}.",
        "related": ["contact"],
    },
    # Small talk (not shown as buttons)
    {
        "id": "greeting", "title": "Hello", "hidden": True,
        "keywords": ["hi", "hello", "hey", "habari", "jambo", "mambo", "sasa",
                     "good morning", "good afternoon", "good evening"],
        "answer": "Hello! How can I help you today? Pick a topic below or type your question.",
        "related": [],
    },
    {
        "id": "thanks", "title": "Thanks", "hidden": True,
        "keywords": ["thanks", "thank you", "asante", "ok thanks", "bye", "goodbye"],
        "answer": "You're welcome! Thank you for shopping with Soko Bora.",
        "related": [],
    },
]

DEFAULT_RESPONSE = ("Sorry, I don't have an answer for that yet. "
                    "Try one of the topics below, or talk to a person.")

# ---------------------------------------------------------------------------
# Matching (built once at startup so every request is fast)
# ---------------------------------------------------------------------------
TOPIC_BY_ID = {t["id"]: t for t in TOPICS}
MENU_IDS = [t["id"] for t in TOPICS if t.get("menu")]
WORD_TO_TOPIC = {}
for _t in TOPICS:
    for _kw in _t["keywords"]:
        if " " not in _kw:
            WORD_TO_TOPIC.setdefault(_kw, _t["id"])
KNOWN_WORDS = list(WORD_TO_TOPIC)


def _words(text):
    return re.sub(r"[^a-z0-9\s]", " ", text.lower()).split()


def find_topic(text):
    """Return the best-matching topic, or None."""
    words = _words(text)
    if not words:
        return None
    joined = " " + " ".join(words) + " "
    word_set = set(words)

    best, best_score = None, 0
    second_score = 0
    ambiguous_words = {"open", "opening", "close", "closing", "time",
                       "area", "areas", "store", "shop", "account", "order"}
    for topic in TOPICS:
        score = 0
        for kw in topic["keywords"]:
            if " " in kw:
                if f" {kw} " in joined:
                    score += 6
            elif kw in word_set:
                score += 1 if kw in ambiguous_words else 3
        if score > best_score:
            second_score = best_score
            best, best_score = topic, score
        elif score > second_score:
            second_score = score

    if best and best_score - second_score < 2:
        return None
    if best:
        return best

    # Typo tolerance, e.g. "delivry" -> delivery
    for w in words:
        if len(w) >= 4:
            close = difflib.get_close_matches(w, KNOWN_WORDS, n=1, cutoff=0.8)
            if close:
                return TOPIC_BY_ID[WORD_TO_TOPIC[close[0]]]
    return None


def _related(ids):
    return [{"id": i, "title": TOPIC_BY_ID[i]["title"]} for i in ids if i in TOPIC_BY_ID]


def get_reply(message):
    """Return a reply dict for a customer message."""
    topic = find_topic(message)
    if topic is None:
        return {"id": None, "title": None, "answer": DEFAULT_RESPONSE,
                "related": _related(MENU_IDS)}
    return {"id": topic["id"], "title": topic["title"], "answer": topic["answer"],
            "related": _related(topic["related"])}


def get_response(keyword):
    """Kept for compatibility with the old code: returns just the answer text."""
    return get_reply(keyword)["answer"]


# Everything the page needs, prepared once so /api/topics is instant.
TOPICS_PAYLOAD = json.dumps({
    "menu": _related(MENU_IDS),
    "topics": [
        {"id": t["id"], "title": t["title"], "answer": t["answer"],
         "related": _related(t["related"])}
        for t in TOPICS if not t.get("hidden")
    ],
}).encode()

# ---------------------------------------------------------------------------
# Web server
# ---------------------------------------------------------------------------
STATIC_DIR = Path(__file__).resolve().parent
MAX_BODY = 2000
ALLOWED_STATIC_PATHS = {"/", "/index.html", "/styles.css", "/script.js"}
RATE_LIMIT_REQUESTS = 30
RATE_LIMIT_WINDOW = 60
rate_window = {}
rate_lock = __import__("threading").Lock()


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def end_headers(self):
        path = urlsplit(self.path).path
        if path in ALLOWED_STATIC_PATHS:
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/topics":
            return self._send_json(TOPICS_PAYLOAD, cache=True)
        if path not in ALLOWED_STATIC_PATHS:
            return self.send_error(404)
        return super().do_GET()

    def do_POST(self):
        if urlsplit(self.path).path != "/api/chat":
            return self.send_error(404)
        if not self._within_rate_limit():
            return self.send_error(429)
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except (TypeError, ValueError):
            return self.send_error(400)
        if length < 1:
            return self.send_error(400)
        if length > MAX_BODY:
            return self.send_error(413)
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
            message = str(data.get("message", ""))[:200]
        except (ValueError, AttributeError):
            return self.send_error(400)
        return self._send_json(json.dumps(get_reply(message)).encode())

    def _send_json(self, body, cache=False):
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "public, max-age=300" if cache else "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def _within_rate_limit(self):
        now = time.monotonic()
        key = self.client_address[0]
        with rate_lock:
            timestamps = [t for t in rate_window.get(key, []) if now - t < RATE_LIMIT_WINDOW]
            if len(timestamps) >= RATE_LIMIT_REQUESTS:
                rate_window[key] = timestamps
                return False
            timestamps.append(now)
            rate_window[key] = timestamps
            return True


def run_server(port=8000):
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"Soko Bora help desk running at http://localhost:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")


def run_cli():
    print("Welcome to Soko Bora Supermarket Customer Help Desk!")
    print("Topics: " + ", ".join(TOPIC_BY_ID[i]["title"] for i in MENU_IDS))
    while True:
        text = input("\nYour question (or 'quit' to exit): ").strip()
        if text.lower() == "quit":
            print("Thank you for contacting Soko Bora Supermarket.")
            break
        reply = get_reply(text)
        print(reply["answer"])
        if reply["related"]:
            print("You can also ask about: " + ", ".join(r["title"] for r in reply["related"]))


if __name__ == "__main__":
    if "--cli" in sys.argv:
        run_cli()
    else:
        port = int(os.environ.get("PORT",8000))
        run_server()
