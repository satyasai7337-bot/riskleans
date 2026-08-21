"""Synthetic data generation for demo/seed purposes.

Produces a realistic-looking customer/merchant/device/transaction graph with a
minority of deliberately suspicious transactions mixed in (so the seeded
dataset actually exercises the risk pipeline's high-risk path), plus a small
corpus of historical fraud-case narratives and risk-policy documents for the
RAG Evidence Agent to retrieve against.
"""

import random
import uuid
from datetime import datetime, timedelta, timezone

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Ishaan", "Rohan", "Priya", "Ananya", "Diya",
    "Meera", "Kavya", "Rahul", "Sanjay", "Neha", "Pooja", "Arjun", "Kabir",
    "Isha", "Riya", "Karan", "Simran",
]
LAST_NAMES = [
    "Sharma", "Verma", "Iyer", "Patel", "Reddy", "Nair", "Gupta", "Singh",
    "Menon", "Chatterjee", "Rao", "Kapoor", "Malhotra", "Bose", "Pillai",
]
CITIES = [
    "Mumbai", "Bengaluru", "Delhi", "Chennai", "Hyderabad", "Pune", "Kolkata",
    "Ahmedabad", "Jaipur", "Kochi",
]
MERCHANT_NAMES = [
    ("QuickCart Retail", "ecommerce"), ("Zenith Electronics", "electronics"),
    ("Urban Grocers", "grocery"), ("FlyHigh Travels", "travel"),
    ("StreamPlus Subscriptions", "digital_services"), ("GoldTouch Jewellers", "jewellery"),
    ("FastFuel Petro", "fuel"), ("MediCare Pharmacy", "pharmacy"),
    ("StyleHub Fashion", "apparel"), ("BetWave Gaming", "gaming"),
    ("CryptoNest Exchange", "crypto"), ("HomeEase Furnishings", "home_goods"),
    ("PrimeDine Restaurants", "food"), ("SkyLine Airlines", "travel"),
    ("NovaTech Gadgets", "electronics"), ("EasyCash Wallet Top-up", "wallet"),
    ("LuxStay Hotels", "hospitality"), ("PixelPlay Games", "gaming"),
    ("GreenLeaf Organics", "grocery"), ("RapidRemit Transfers", "remittance"),
]

HIGH_RISK_CATEGORIES = {"crypto", "gaming", "wallet", "remittance", "jewellery"}


def _rand_datetime_within(days_back: int) -> datetime:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    delta = timedelta(
        days=random.randint(0, days_back),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
    )
    return now - delta


def generate_customers(n: int) -> list[dict]:
    customers = []
    for _ in range(n):
        avg_amount = round(random.uniform(400, 15000), 2)
        customers.append(
            {
                "id": uuid.uuid4(),
                "name": f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
                "email": f"customer{uuid.uuid4().hex[:8]}@example.com",
                "home_location": random.choice(CITIES),
                "account_created_at": _rand_datetime_within(720),
                "avg_transaction_amount": avg_amount,
                "created_at": _rand_datetime_within(720),
            }
        )
    return customers


def generate_merchants() -> list[dict]:
    merchants = []
    for name, category in MERCHANT_NAMES:
        is_high_risk_category = category in HIGH_RISK_CATEGORIES
        dispute_rate = round(random.uniform(0.08, 0.22) if is_high_risk_category else random.uniform(0.0, 0.06), 3)
        risk_tier = "high" if dispute_rate > 0.15 else ("elevated" if dispute_rate > 0.07 else "standard")
        merchants.append(
            {
                "id": uuid.uuid4(),
                "name": name,
                "category": category,
                "dispute_rate": dispute_rate,
                "avg_transaction_amount": round(random.uniform(300, 8000), 2),
                "risk_tier": risk_tier,
                "created_at": _rand_datetime_within(900),
            }
        )
    return merchants


def generate_devices(customers: list[dict]) -> list[dict]:
    devices = []
    for customer in customers:
        num_devices = random.choices([1, 2, 3], weights=[0.6, 0.3, 0.1])[0]
        for i in range(num_devices):
            first_seen = customer["account_created_at"] + timedelta(days=random.randint(0, 400))
            devices.append(
                {
                    "id": uuid.uuid4(),
                    "customer_id": customer["id"],
                    "fingerprint": uuid.uuid4().hex[:32],
                    "first_seen_at": min(first_seen, datetime.now(timezone.utc).replace(tzinfo=None)),
                    "is_trusted": i == 0,
                }
            )
    return devices


def generate_transactions(
    customers: list[dict],
    merchants: list[dict],
    devices: list[dict],
    suspicious_ratio: float = 0.08,
) -> list[dict]:
    devices_by_customer: dict[uuid.UUID, list[dict]] = {}
    for device in devices:
        devices_by_customer.setdefault(device["customer_id"], []).append(device)

    transactions = []
    for customer in customers:
        cust_devices = devices_by_customer.get(customer["id"], [])
        num_txns = random.randint(8, 30)
        recent_failed_burst_customer = random.random() < 0.15

        for i in range(num_txns):
            merchant = random.choice(merchants)
            is_suspicious = random.random() < suspicious_ratio
            created_at = _rand_datetime_within(90)

            if is_suspicious:
                amount = round(float(customer["avg_transaction_amount"]) * random.uniform(4, 10), 2)
                device_id = None  # unrecognized device
                location = random.choice(["Unknown", customer["home_location"] + " (VPN)", "Foreign-IP-Region"])
                status = "processed"
            else:
                amount = round(
                    max(50.0, float(customer["avg_transaction_amount"]) * random.gauss(1.0, 0.3)), 2
                )
                device_id = random.choice(cust_devices)["id"] if cust_devices else None
                location = customer["home_location"]
                status = "processed"

            transactions.append(
                {
                    "id": uuid.uuid4(),
                    "customer_id": customer["id"],
                    "merchant_id": merchant["id"],
                    "device_id": device_id,
                    "amount": amount,
                    "currency": "INR",
                    "location": location,
                    "status": status,
                    "created_at": created_at,
                }
            )

        if recent_failed_burst_customer:
            burst_merchant = random.choice(merchants)
            base_time = _rand_datetime_within(3)
            for j in range(random.randint(2, 4)):
                transactions.append(
                    {
                        "id": uuid.uuid4(),
                        "customer_id": customer["id"],
                        "merchant_id": burst_merchant["id"],
                        "device_id": None,
                        "amount": round(float(customer["avg_transaction_amount"]) * random.uniform(1, 3), 2),
                        "currency": "INR",
                        "location": "Unknown",
                        "status": "failed",
                        "created_at": base_time + timedelta(minutes=j * 2),
                    }
                )

    return transactions


FRAUD_CASES = [
    {
        "title": "Card testing via micro-transactions before a large charge",
        "description": (
            "A fraud ring used a stolen card to run several small transactions (under 100 INR) across "
            "different merchants within minutes, testing whether the card was active, before attempting a "
            "single large purchase at an electronics merchant. The small-transaction burst combined with a "
            "large outlier charge shortly after is a strong card-testing signature."
        ),
        "pattern_type": "card_testing",
        "resolution": "held_and_confirmed_fraud",
    },
    {
        "title": "Account takeover via new device and password reset",
        "description": (
            "An attacker gained access to a customer's account, reset the password, registered a new device, "
            "and immediately attempted a high-value transfer to a wallet merchant. The combination of a new "
            "device, a new payee, and an amount far above the customer's historical average was flagged and "
            "the transaction was held pending customer verification, which confirmed the takeover."
        ),
        "pattern_type": "account_takeover",
        "resolution": "held_and_confirmed_fraud",
    },
    {
        "title": "First-party fraud via friendly chargeback pattern",
        "description": (
            "A customer made a series of legitimate-looking purchases at a travel merchant, then disputed "
            "each charge as unauthorized after the service was rendered. Repeated dispute filings against a "
            "single customer across otherwise-normal transactions indicated first-party (friendly fraud) "
            "rather than a compromised card."
        ),
        "pattern_type": "first_party_fraud",
        "resolution": "merchant_policy_updated",
    },
    {
        "title": "Mule account rapid fund movement",
        "description": (
            "A newly created account received several incoming transfers and immediately forwarded the funds "
            "to a crypto exchange merchant within minutes of receipt. High velocity of large transactions "
            "shortly after account creation, concentrated on a single high-risk-category merchant, is "
            "consistent with money-mule behavior."
        ),
        "pattern_type": "money_muling",
        "resolution": "held_and_confirmed_fraud",
    },
    {
        "title": "Geographic anomaly with impossible travel",
        "description": (
            "A customer's transaction location changed from Mumbai to a foreign IP-based region within 20 "
            "minutes of a prior in-person transaction, which is physically impossible to travel between. "
            "This impossible-travel signal, combined with a new device, resulted in a hold for manual review."
        ),
        "pattern_type": "geographic_anomaly",
        "resolution": "held_and_confirmed_fraud",
    },
    {
        "title": "Merchant collusion with inflated dispute rate",
        "description": (
            "A gaming merchant showed an unusually high dispute rate across many customers over a short "
            "period, suggesting either compromised merchant credentials or collusive fraud. Elevated merchant "
            "dispute rate was treated as a standing risk multiplier for all transactions routed through it."
        ),
        "pattern_type": "merchant_risk",
        "resolution": "merchant_policy_updated",
    },
    {
        "title": "Synthetic identity used to open and immediately stress an account",
        "description": (
            "An account created with inconsistent identity details was used for a large first transaction at "
            "a new merchant, with no prior transaction history to compare against. New-account, first-merchant, "
            "high-amount transactions are treated as elevated risk by default until a baseline is established."
        ),
        "pattern_type": "synthetic_identity",
        "resolution": "held_and_confirmed_fraud",
    },
    {
        "title": "Velocity abuse with rapid repeated failed attempts",
        "description": (
            "A customer's account showed four failed transaction attempts within ten minutes, followed by a "
            "successful transaction at a different merchant using a different, unrecognized device. Repeated "
            "recent failures immediately preceding a successful charge are a classic probing pattern."
        ),
        "pattern_type": "velocity_abuse",
        "resolution": "held_and_confirmed_fraud",
    },
    {
        "title": "Legitimate large purchase correctly cleared after verification",
        "description": (
            "A long-standing customer made a purchase eight times their average transaction amount at a "
            "furnishings merchant while furnishing a new home. Step-up verification (OTP + purchase context "
            "confirmation) cleared the transaction quickly with no further incidents, illustrating that high "
            "amount deviation alone should route to verification rather than an automatic hold."
        ),
        "pattern_type": "false_positive_case",
        "resolution": "verified_and_approved",
    },
    {
        "title": "Subscription merchant billing spike from a compromised card list",
        "description": (
            "Multiple unrelated customer accounts were charged by the same digital-subscription merchant "
            "within a short window, all using cards that had not transacted with that merchant before. "
            "Concentrated first-time-merchant activity across many customers pointed to a leaked card list "
            "being tested against one merchant."
        ),
        "pattern_type": "card_testing",
        "resolution": "held_and_confirmed_fraud",
    },
]

RISK_POLICIES = [
    {
        "title": "Amount deviation escalation policy",
        "content": (
            "Transactions exceeding 3x a customer's trailing average amount should be routed to step-up "
            "verification. Transactions exceeding 6x the average, combined with any other elevated signal "
            "(new device, new merchant, location change), should be held for manual review rather than "
            "auto-verified."
        ),
    },
    {
        "title": "New device handling guideline",
        "content": (
            "A transaction from a device seen for the first time in the last 24 hours is treated as elevated "
            "risk. If the new device is also paired with a first-time merchant or an amount above the "
            "customer's average, escalate directly to hold rather than verify."
        ),
    },
    {
        "title": "Merchant dispute-rate risk tiering",
        "content": (
            "Merchants with a trailing dispute rate above 15% are classified high risk tier; all their "
            "transactions receive a fixed risk score addition. Merchants between 7% and 15% are elevated "
            "tier with a smaller addition. Below 7% is standard tier."
        ),
    },
    {
        "title": "Velocity and burst-failure investigation guideline",
        "content": (
            "Four or more transactions from the same customer within a rolling one-hour window should be "
            "flagged for velocity review. Two or more failed transaction attempts within a ten-minute window "
            "immediately preceding a successful transaction should always trigger the Investigation Agent, "
            "regardless of the transaction's own risk score."
        ),
    },
    {
        "title": "High-risk merchant category guidance",
        "content": (
            "Crypto exchanges, gaming platforms, wallet top-ups, remittance services, and jewellery merchants "
            "carry structurally higher fraud exposure and should have their baseline risk score increased "
            "even when individual transaction signals look otherwise normal."
        ),
    },
    {
        "title": "Human-in-the-loop action mapping",
        "content": (
            "Risk score under 40: auto-approve, no human involvement required. Risk score 40-74: recommend "
            "additional verification (OTP or manual check) before completion. Risk score 75 and above: hold "
            "the transaction and require explicit human sign-off before it can be released -- the system "
            "must never auto-execute a hold or rejection without a human decision recorded."
        ),
    },
    {
        "title": "Geographic consistency check",
        "content": (
            "A transaction location that differs from the customer's most recent known location, especially "
            "within a short time window, should be treated as a location-change signal. Repeated location "
            "changes across consecutive transactions for the same customer warrant investigation regardless "
            "of amount."
        ),
    },
    {
        "title": "New-account baseline policy",
        "content": (
            "Customers with fewer than 3 prior transactions have no reliable spending baseline. Their "
            "transactions should not be penalized purely for lacking history, but any other elevated signal "
            "(new device, new merchant, high absolute amount) should be weighted more heavily than it would "
            "be for an established customer."
        ),
    },
]
