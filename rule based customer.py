import re
import random
from datetime import datetime

BOT_NAME = "Sia"
COMPANY = "TechNest"

# Mon=0 ... Sun=6  ->  (open_hour, close_hour) in 24h time; None = closed
HOURS = {
    0: (9, 18), 1: (9, 18), 2: (9, 18), 3: (9, 18), 4: (9, 18),
    5: (10, 16), 6: None,
}
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

EXIT_WORDS = {"bye", "exit", "quit", "goodbye", "q"}


# ----------------------------------------------------------------------
# Dynamic responses
# ----------------------------------------------------------------------
def fmt_hour(h):
    suffix = "AM" if h < 12 else "PM"
    return f"{h % 12 or 12}:00 {suffix}"


def hours_response(_text=None, _match=None):
    lines = ["Our business hours are:"]
    for d in range(7):
        slot = HOURS[d]
        lines.append(f"  {DAY_NAMES[d]:<10}: " + (f"{fmt_hour(slot[0])} - {fmt_hour(slot[1])}" if slot else "Closed"))
    now = datetime.now()
    slot = HOURS[now.weekday()]
    if slot and slot[0] <= now.hour < slot[1]:
        lines.append(f"\nWe're open right now (closing at {fmt_hour(slot[1])}).")
    else:
        lines.append("\nWe're closed right now, but you can still leave a message and we'll reply next business day.")
    return "\n".join(lines)


def order_response(text, _match=None):
    m = re.search(r"\b(?:order\s*(?:no\.?|number|id|#)?\s*)?#?([A-Z]{0,3}\d{5,10})\b", text, re.I)
    if m:
        return (f"Thanks! I found order #{m.group(1).upper()}. Tracking details are sent to your "
                "registered email; you can also check 'My Orders' on our website.")
    return ("To track an order, share your order number (e.g. 'track order 123456') "
            "or open 'My Orders' on our website.")

RULES = [
    ("greeting",
     [r"\b(hi|hello|hey|hola|namaste|good\s+(morning|afternoon|evening))\b"],
     [f"Hello! I'm {BOT_NAME}, the {COMPANY} assistant. Ask me about hours, shipping, returns, warranty or payments.",
      f"Hi there! How can I help you today?"]),

    ("thanks",
     [r"\b(thanks?|thank\s*you|thx|appreciate)\b"],
     ["You're welcome! Anything else I can help with?"]),

    ("hours",
     [r"\b(hours?|timings?|open(ing)?|clos(e|ing)|working\s+hours|business\s+hours)\b",
      r"\bwhen\s+(are|do)\s+you\s+(open|close)\b",
      r"\bopen\s+(on\s+)?(sunday|saturday|weekends?)\b"],
     hours_response),

    ("tracking",
     [r"\b(track|tracking|where\s+is\s+my\s+(order|package|parcel)|order\s+status)\b",
      r"\border\s*(no\.?|number|id|#)?\s*#?\d{5,10}\b"],
     order_response),

    ("returns",
     [r"\b(return|refund|exchange|money\s*back|send\s+back)\b"],
     "You can return most products within 30 days of delivery if they're unused and in original packaging. "
     "Refunds are issued to the original payment method within 5-7 business days after we receive the item."),

    ("warranty",
     [r"\b(warranty|guarantee|defect(ive)?|broken|damaged|repair)\b"],
     "All products come with a 1-year manufacturer warranty covering defects. "
     "Extended 2-year coverage is available at checkout. Accidental damage is not covered by the standard warranty."),

    ("shipping",
     [r"\b(shipping|delivery|deliver|ship|dispatch|courier|arrive)\b"],
     "Standard shipping takes 3-5 business days; express takes 1-2 days. "
     "Orders above Rs. 999 ship free. We dispatch within 24 hours on working days."),

    ("international",
     [r"\b(international|overseas|abroad|outside\s+(india|the\s+country)|other\s+countr(y|ies))\b"],
     "Yes, we ship to 40+ countries. International delivery takes 7-14 business days and "
     "customs duties are paid by the buyer."),

    ("payment",
     [r"\b(pay(ment|ing)?|upi|credit\s*card|debit\s*card|cod|cash\s+on\s+delivery|emi|net\s*banking)\b"],
     "We accept UPI, credit/debit cards, net banking and wallets. Cash on Delivery is available "
     "for orders under Rs. 5,000, and no-cost EMI is offered on select cards."),

    ("pricing",
     [r"\b(price|cost|how\s+much|discount|offer|coupon|promo|sale)\b"],
     "Prices are listed on each product page. Use code WELCOME10 for 10% off your first order, "
     "and watch our homepage for seasonal sales."),

    ("product",
     [r"\b(laptop|phone|mobile|headphones?|earbuds?|smart\s*watch|tablet|charger|products?|catalog(ue)?|stock|available)\b"],
     "We sell laptops, smartphones, headphones, smartwatches and accessories. Tell me what you're looking for "
     "and I'll point you in the right direction, or browse the full catalogue on our website."),

    ("account",
     [r"\b(password|login|log\s*in|sign\s*in|account|register|sign\s*up)\b"],
     "For login issues, use 'Forgot password' on the sign-in page to reset it by email. "
     "If you still can't get in, contact support@technest.example."),

    ("contact",
     [r"\b(contact|phone|call|email|mail|support|human|agent|representative|talk\s+to)\b"],
     "You can reach our team at support@technest.example or call 1800-123-4567 during business hours."),

    ("about",
     [r"\b(who\s+are\s+you|your\s+name|what\s+can\s+you\s+do|help)\b"],
     f"I'm {BOT_NAME}, a rule-based assistant for {COMPANY}. I can answer questions about business hours, "
     "shipping, returns, warranty, payments, pricing and order tracking."),
]

# Follow-up phrases that rely on the previous topic
FOLLOWUP_PATTERN = re.compile(r"^(what|how)\s+about\b|^and\b|^also\b|\b(that|it|this)\b", re.I)

FALLBACKS = [
    "Sorry, I didn't quite get that. You can ask about hours, shipping, returns, warranty or payments.",
    "I'm not sure how to help with that yet. Try rephrasing, or type 'contact' to reach a human agent.",
]


# ----------------------------------------------------------------------
# Core logic
# ----------------------------------------------------------------------
COMPILED = [(topic, [re.compile(p, re.I) for p in pats], resp) for topic, pats, resp in RULES]


def match_intent(text):
    """Return (topic, response, match) for the first rule that matches, else None."""
    for topic, patterns, resp in COMPILED:
        for pat in patterns:
            m = pat.search(text)
            if m:
                return topic, resp, m
    return None


def respond(text, context):
    """Generate a reply and update the conversation context dict."""
    cleaned = text.strip()
    if not cleaned:
        return "Please type a question and I'll do my best to help."

    result = match_intent(cleaned)

    if result:
        topic, resp, m = result
        context["last_topic"] = topic
    elif context.get("last_topic") and FOLLOWUP_PATTERN.search(cleaned):
        # Vague follow-up: repeat/clarify the previous topic
        topic = context["last_topic"]
        resp = next(r for t, _, r in COMPILED if t == topic)
        m = None
        prefix = f"Following up on {topic}:\n"
        reply = resp(cleaned, m) if callable(resp) else (random.choice(resp) if isinstance(resp, list) else resp)
        return prefix + reply
    else:
        context["fallbacks"] = context.get("fallbacks", 0) + 1
        if context["fallbacks"] >= 3:
            context["fallbacks"] = 0
            return "I'm still having trouble understanding. Please email support@technest.example for personal help."
        return random.choice(FALLBACKS)

    context["fallbacks"] = 0
    if callable(resp):
        return resp(cleaned, m)
    if isinstance(resp, list):
        return random.choice(resp)
    return resp


def is_exit(text):
    return text.strip().lower().strip("!. ") in EXIT_WORDS


def main():
    print(f"{BOT_NAME}: Welcome to {COMPANY} support! Type 'bye', 'exit' or 'quit' to leave.\n")
    context = {}
    while True:
        try:
            user = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print(f"\n{BOT_NAME}: Goodbye!")
            break
        if is_exit(user):
            print(f"{BOT_NAME}: Thanks for chatting with {COMPANY}. Have a great day!")
            break
        print(f"{BOT_NAME}: {respond(user, context)}\n")


if __name__ == "__main__":
    main()
