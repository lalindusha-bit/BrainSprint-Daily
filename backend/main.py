import hashlib
import hmac
import json
import os
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib import error as urllib_error
from urllib import request as urllib_request
from urllib.parse import parse_qsl, quote

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlmodel import Field, Session, SQLModel, create_engine, select

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"
FRONTEND_INDEX = FRONTEND_DIR / "index.html"
DB_PATH = BASE_DIR / "brainsprint.db"

engine = create_engine(
    f"sqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False},
)


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    telegram_id: str = Field(unique=True, index=True)
    username: str = "player"
    streak: int = 0
    best_streak: int = 0
    last_played_date: Optional[str] = None
    total_score: int = 0
    coins: int = 0
    hints_left: int = 1
    streak_freezes: int = 0
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class QuizQuestion(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    question: str
    options_json: str
    correct_index: int
    category: str = "Science"


class DailyAttempt(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    play_date: str = Field(index=True)
    score: int
    correct_count: int
    time_taken_sec: int
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class Referral(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    referrer_id: str = Field(index=True)
    referred_id: str = Field(unique=True, index=True)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class AdRewardLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    reward_date: str = Field(index=True)
    reward_type: str
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class SubmitQuizRequest(BaseModel):
    init_data: Optional[str] = None
    telegram_id: Optional[str] = None
    username: Optional[str] = None
    answers: Dict[str, int]
    time_taken_sec: int


class AdBonusRequest(BaseModel):
    init_data: Optional[str] = None
    telegram_id: Optional[str] = None
    bonus_type: str = "hint"  # "hint", "double_coins", or "use_hint"
    question_id: Optional[int] = None


class StarsBuyRequest(BaseModel):
    init_data: Optional[str] = None
    telegram_id: Optional[str] = None
    item: str  # "streak_freeze" or "hint_bundle"
    payment_method: str = "stars"  # "stars" (mock/ready) or "coins"


class ClaimAdRequest(BaseModel):
    init_data: Optional[str] = None
    telegram_id: Optional[str] = None
    reward_type: str = "hint"  # "hint" or "double_coins"


class CreateInvoiceRequest(BaseModel):
    init_data: Optional[str] = None
    telegram_id: Optional[str] = None
    item: str  # "streak_freeze" or "hint_pack_5"


class ReferralRequest(BaseModel):
    init_data: Optional[str] = None
    referrer_id: str
    referred_id: Optional[str] = None


SEED_QUESTIONS = [
    # Science (5)
    {
        "question": "Which planet in our solar system has the most confirmed moons?",
        "options": ["Jupiter", "Saturn", "Uranus", "Neptune"],
        "correct_index": 1,
        "category": "Science",
    },
    {
        "question": "What is the chemical symbol for Gold?",
        "options": ["Gd", "Ag", "Au", "Go"],
        "correct_index": 2,
        "category": "Science",
    },
    {
        "question": "Which organelle is known as the powerhouse of the cell?",
        "options": ["Ribosome", "Nucleus", "Golgi apparatus", "Mitochondrion"],
        "correct_index": 3,
        "category": "Science",
    },
    {
        "question": "At what temperature are Celsius and Fahrenheit equal?",
        "options": ["0", "-32", "-40", "-273"],
        "correct_index": 2,
        "category": "Science",
    },
    {
        "question": "Which gas makes up about 78% of Earth's atmosphere?",
        "options": ["Oxygen", "Nitrogen", "Carbon Dioxide", "Argon"],
        "correct_index": 1,
        "category": "Science",
    },
    # Tech (5)
    {
        "question": "What does HTTP status code 200 indicate?",
        "options": ["Created", "Not Found", "OK", "Unauthorized"],
        "correct_index": 2,
        "category": "Tech",
    },
    {
        "question": "Which data structure operates on a Last-In, First-Out (LIFO) basis?",
        "options": ["Queue", "Stack", "Linked List", "Hash Map"],
        "correct_index": 1,
        "category": "Tech",
    },
    {
        "question": "In Git, which command creates a new branch and switches to it?",
        "options": ["git branch -d", "git checkout -b", "git merge", "git rebase"],
        "correct_index": 1,
        "category": "Tech",
    },
    {
        "question": "What is the binary representation of the decimal number 13?",
        "options": ["1011", "1100", "1101", "1110"],
        "correct_index": 2,
        "category": "Tech",
    },
    {
        "question": "Which port does HTTPS use by default?",
        "options": ["22", "80", "443", "8080"],
        "correct_index": 2,
        "category": "Tech",
    },
    # Math (5)
    {
        "question": "What is the value of 15% of 200?",
        "options": ["25", "30", "35", "40"],
        "correct_index": 1,
        "category": "Math",
    },
    {
        "question": "What is the smallest prime number?",
        "options": ["0", "1", "2", "3"],
        "correct_index": 2,
        "category": "Math",
    },
    {
        "question": "If 3x + 7 = 22, what is the value of x?",
        "options": ["3", "4", "5", "6"],
        "correct_index": 2,
        "category": "Math",
    },
    {
        "question": "What is the sum of interior angles of a triangle in degrees?",
        "options": ["90", "180", "270", "360"],
        "correct_index": 1,
        "category": "Math",
    },
    {
        "question": "What is 2 to the power of 8?",
        "options": ["128", "256", "512", "64"],
        "correct_index": 1,
        "category": "Math",
    },
    # Logic (5)
    {
        "question": "If a train travels at 90 km/h, how far does it go in 40 minutes?",
        "options": ["45 km", "50 km", "60 km", "75 km"],
        "correct_index": 2,
        "category": "Logic",
    },
    {
        "question": "What comes next in the sequence: 2, 6, 12, 20, 30, ...?",
        "options": ["36", "40", "42", "44"],
        "correct_index": 2,
        "category": "Logic",
    },
    {
        "question": "All Bloops are Razzies. All Razzies are Lazzies. Therefore, all Bloops are definitely:",
        "options": ["Lazzies", "Not Lazzies", "Only Razzies", "Cannot be determined"],
        "correct_index": 0,
        "category": "Logic",
    },
    {
        "question": "A bat and a ball cost $1.10 total. The bat costs $1.00 more than the ball. How much does the ball cost?",
        "options": ["$0.10", "$0.05", "$0.15", "$0.01"],
        "correct_index": 1,
        "category": "Logic",
    },
    {
        "question": "If 5 machines take 5 minutes to make 5 widgets, how long would 100 machines take to make 100 widgets?",
        "options": ["100 minutes", "20 minutes", "5 minutes", "1 minute"],
        "correct_index": 2,
        "category": "Logic",
    },
    # Geography (5)
    {
        "question": "What is the capital city of Poland?",
        "options": ["Krakow", "Gdansk", "Warsaw", "Wroclaw"],
        "correct_index": 2,
        "category": "Geography",
    },
    {
        "question": "Which river flows through Cairo, Egypt?",
        "options": ["Amazon", "Nile", "Tigris", "Danube"],
        "correct_index": 1,
        "category": "Geography",
    },
    {
        "question": "Which country has the longest coastline in the world?",
        "options": ["Russia", "Australia", "Canada", "Indonesia"],
        "correct_index": 2,
        "category": "Geography",
    },
    {
        "question": "Mount Kilimanjaro is located in which country?",
        "options": ["Kenya", "Tanzania", "Ethiopia", "Uganda"],
        "correct_index": 1,
        "category": "Geography",
    },
    {
        "question": "Which ocean is the deepest on Earth?",
        "options": ["Atlantic Ocean", "Indian Ocean", "Pacific Ocean", "Arctic Ocean"],
        "correct_index": 2,
        "category": "Geography",
    },
]


def get_session():
    with Session(engine) as session:
        yield session


def init_db():
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        existing_count = len(session.exec(select(QuizQuestion)).all())
        if existing_count == 0:
            for item in SEED_QUESTIONS:
                session.add(
                    QuizQuestion(
                        question=item["question"],
                        options_json=json.dumps(item["options"]),
                        correct_index=item["correct_index"],
                        category=item["category"],
                    )
                )
            session.commit()


def verify_telegram_init_data(
    init_data: Optional[str] = None,
    fallback_tg_id: Optional[str] = None,
    fallback_username: Optional[str] = None,
) -> dict:
    dev_mode = os.getenv("DEV_MODE", "1") == "1"
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "")

    if dev_mode and not init_data:
        return {
            "id": str(fallback_tg_id or "dev_user_1"),
            "username": fallback_username or "dev_player",
        }

    if not init_data:
        raise HTTPException(status_code=401, detail="Missing Telegram initData")

    parsed = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = parsed.pop("hash", None)

    if not received_hash:
        if dev_mode:
            return {
                "id": str(fallback_tg_id or "dev_user_1"),
                "username": fallback_username or "dev_player",
            }
        raise HTTPException(status_code=401, detail="Missing hash in initData")

    if not bot_token:
        if dev_mode:
            user_raw = parsed.get("user")
            if user_raw:
                try:
                    u = json.loads(user_raw)
                    return {
                        "id": str(u.get("id", fallback_tg_id or "dev_user_1")),
                        "username": u.get("username") or u.get("first_name", fallback_username or "player"),
                    }
                except json.JSONDecodeError:
                    pass
            return {
                "id": str(fallback_tg_id or "dev_user_1"),
                "username": fallback_username or "dev_player",
            }
        raise HTTPException(status_code=500, detail="TELEGRAM_BOT_TOKEN not configured")

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    calculated_hash = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()

    if not hmac.compare_digest(calculated_hash, received_hash):
        if dev_mode:
            return {
                "id": str(fallback_tg_id or "dev_user_1"),
                "username": fallback_username or "dev_player",
            }
        raise HTTPException(status_code=401, detail="Invalid initData signature")

    user_info = json.loads(parsed.get("user", "{}"))
    return {
        "id": str(user_info.get("id", fallback_tg_id or "dev_user_1")),
        "username": user_info.get("username") or user_info.get("first_name", fallback_username or "player"),
    }


def get_or_create_user(session: Session, tg_user: dict) -> User:
    user = session.exec(select(User).where(User.telegram_id == tg_user["id"])).first()
    if not user:
        user = User(telegram_id=tg_user["id"], username=tg_user["username"])
        session.add(user)
        session.commit()
        session.refresh(user)
    return user


def get_daily_questions(session: Session, target_date: date) -> List[QuizQuestion]:
    all_questions = list(session.exec(select(QuizQuestion)).all())
    if len(all_questions) <= 5:
        return all_questions
    rng = random.Random(target_date.toordinal())
    return rng.sample(all_questions, 5)


def serialize_user(user: User) -> dict:
    return {
        "telegram_id": user.telegram_id,
        "username": user.username,
        "streak": user.streak,
        "best_streak": user.best_streak,
        "last_played_date": user.last_played_date,
        "total_score": user.total_score,
        "coins": user.coins,
        "hints_left": user.hints_left,
        "streak_freezes": user.streak_freezes,
    }


app = FastAPI(title="BrainSprint Daily API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/")
def serve_frontend():
    if not FRONTEND_INDEX.exists():
        raise HTTPException(status_code=404, detail="Frontend not found")
    return FileResponse(FRONTEND_INDEX)


@app.get("/api/health")
def health(session: Session = Depends(get_session)):
    q_count = len(session.exec(select(QuizQuestion)).all())
    return {
        "status": "ok",
        "app": "BrainSprint Daily",
        "questions_seeded": q_count,
        "dev_mode": os.getenv("DEV_MODE", "1") == "1",
    }


@app.get("/api/config/monetization")
def get_monetization_config():
    return {
        "adsgram_block_id": os.getenv("ADSGRAM_BLOCK_ID", "").strip(),
        "monetag_zone_id": os.getenv("MONETAG_ZONE_ID", "").strip(),
        "stars_enabled": bool(os.getenv("TELEGRAM_BOT_TOKEN", "").strip()),
    }


@app.get("/api/daily-quiz")
def get_daily_quiz(
    init_data: Optional[str] = None,
    telegram_id: Optional[str] = None,
    username: Optional[str] = None,
    x_telegram_init_data: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
):
    raw_init = init_data or x_telegram_init_data
    tg_user = verify_telegram_init_data(raw_init, telegram_id, username)
    user = get_or_create_user(session, tg_user)
    today = date.today()
    today_str = today.isoformat()

    existing_attempt = session.exec(
        select(DailyAttempt).where(
            DailyAttempt.user_id == user.id,
            DailyAttempt.play_date == today_str,
        )
    ).first()

    questions = get_daily_questions(session, today)
    return {
        "date": today_str,
        "time_limit_sec": 60,
        "already_played_today": existing_attempt is not None,
        "today_attempt": (
            {
                "score": existing_attempt.score,
                "correct_count": existing_attempt.correct_count,
                "time_taken_sec": existing_attempt.time_taken_sec,
            }
            if existing_attempt
            else None
        ),
        "user": serialize_user(user),
        "questions": [
            {
                "id": q.id,
                "question": q.question,
                "category": q.category,
                "options": json.loads(q.options_json),
            }
            for q in questions
        ],
    }


@app.post("/api/submit-quiz")
def submit_quiz(
    payload: SubmitQuizRequest,
    x_telegram_init_data: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
):
    if payload.time_taken_sec < 0 or payload.time_taken_sec > 60:
        raise HTTPException(
            status_code=400,
            detail="time_taken_sec must be between 0 and 60 seconds",
        )

    raw_init = payload.init_data or x_telegram_init_data
    tg_user = verify_telegram_init_data(raw_init, payload.telegram_id, payload.username)
    user = get_or_create_user(session, tg_user)

    today = date.today()
    today_str = today.isoformat()
    yesterday_str = (today - timedelta(days=1)).isoformat()

    existing_attempt = session.exec(
        select(DailyAttempt).where(
            DailyAttempt.user_id == user.id,
            DailyAttempt.play_date == today_str,
        )
    ).first()
    if existing_attempt:
        raise HTTPException(
            status_code=400,
            detail="Daily quiz already completed today",
        )

    questions = get_daily_questions(session, today)
    correct_count = 0
    for q in questions:
        chosen = payload.answers.get(str(q.id))
        if chosen is not None and int(chosen) == q.correct_index:
            correct_count += 1

    speed_bonus = max(0, 60 - payload.time_taken_sec) if correct_count > 0 else 0
    score = (correct_count * 100) + speed_bonus
    coins_earned = 15 + (correct_count * 10)

    freeze_used = False
    if user.last_played_date == yesterday_str:
        user.streak += 1
    elif user.last_played_date is not None and user.streak > 0 and user.streak_freezes > 0:
        user.streak_freezes -= 1
        user.streak += 1
        freeze_used = True
    else:
        user.streak = 1

    if user.streak > user.best_streak:
        user.best_streak = user.streak

    user.last_played_date = today_str
    user.total_score += score
    user.coins += coins_earned

    attempt = DailyAttempt(
        user_id=user.id,
        play_date=today_str,
        score=score,
        correct_count=correct_count,
        time_taken_sec=payload.time_taken_sec,
    )
    session.add(attempt)
    session.add(user)
    session.commit()
    session.refresh(user)

    return {
        "score": score,
        "correct_count": correct_count,
        "total": len(questions),
        "time_taken_sec": payload.time_taken_sec,
        "coins_earned": coins_earned,
        "freeze_used": freeze_used,
        "user": serialize_user(user),
    }


@app.get("/api/leaderboard")
def get_leaderboard(session: Session = Depends(get_session)):
    top_users = session.exec(
        select(User)
        .order_by(User.total_score.desc(), User.best_streak.desc())
        .limit(10)
    ).all()
    return {
        "leaderboard": [
            {
                "rank": idx + 1,
                "telegram_id": u.telegram_id,
                "username": u.username,
                "total_score": u.total_score,
                "streak": u.streak,
                "best_streak": u.best_streak,
            }
            for idx, u in enumerate(top_users)
        ]
    }


@app.post("/api/reward/ad-bonus")
def reward_ad_bonus(
    payload: AdBonusRequest,
    x_telegram_init_data: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
):
    raw_init = payload.init_data or x_telegram_init_data
    tg_user = verify_telegram_init_data(raw_init, payload.telegram_id)
    user = get_or_create_user(session, tg_user)

    if payload.bonus_type == "hint":
        user.hints_left += 1
        message = "+1 Hint added via rewarded ad"
    elif payload.bonus_type == "double_coins":
        user.coins += 25
        message = "+25 Bonus Coins added via rewarded ad"
    elif payload.bonus_type == "use_hint":
        if user.hints_left <= 0:
            raise HTTPException(status_code=400, detail="No hints left")
        user.hints_left -= 1
        eliminate_index = None
        if payload.question_id is not None:
            q = session.get(QuizQuestion, payload.question_id)
            if q:
                wrong = [i for i in range(4) if i != q.correct_index]
                eliminate_index = random.choice(wrong)
        session.add(user)
        session.commit()
        session.refresh(user)
        return {
            "status": "ok",
            "message": "Hint used",
            "eliminate_index": eliminate_index,
            "user": serialize_user(user),
        }
    else:
        raise HTTPException(status_code=400, detail="Invalid bonus_type")

    session.add(user)
    session.commit()
    session.refresh(user)
    return {"status": "ok", "message": message, "user": serialize_user(user)}


@app.post("/api/rewards/claim-ad")
def claim_rewarded_ad(
    payload: ClaimAdRequest,
    x_telegram_init_data: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
):
    raw_init = payload.init_data or x_telegram_init_data
    tg_user = verify_telegram_init_data(raw_init, payload.telegram_id)
    user = get_or_create_user(session, tg_user)

    if payload.reward_type not in ("hint", "double_coins"):
        raise HTTPException(status_code=400, detail="Invalid reward_type")

    today = date.today().isoformat()
    daily_limit = int(os.getenv("AD_REWARD_DAILY_LIMIT", "5"))
    today_claims = session.exec(
        select(AdRewardLog).where(
            AdRewardLog.user_id == user.id,
            AdRewardLog.reward_date == today,
        )
    ).all()
    if len(today_claims) >= daily_limit:
        raise HTTPException(
            status_code=429,
            detail=f"Daily rewarded ad limit reached ({daily_limit}/day). Try again tomorrow!",
        )

    if payload.reward_type == "hint":
        user.hints_left += 1
        message = "+1 Free Hint added via rewarded ad"
    else:
        user.coins += 25
        message = "+25 Bonus Coins added via rewarded ad"

    session.add(user)
    session.add(
        AdRewardLog(
            user_id=user.id,
            reward_date=today,
            reward_type=payload.reward_type,
        )
    )
    session.commit()
    session.refresh(user)
    return {
        "status": "ok",
        "message": message,
        "remaining_today": max(0, daily_limit - len(today_claims) - 1),
        "user": serialize_user(user),
    }


@app.post("/api/stars/create-invoice")
def create_stars_invoice(
    payload: CreateInvoiceRequest,
    x_telegram_init_data: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
):
    raw_init = payload.init_data or x_telegram_init_data
    tg_user = verify_telegram_init_data(raw_init, payload.telegram_id)
    user = get_or_create_user(session, tg_user)

    catalog = {
        "streak_freeze": {
            "title": "Streak Freeze",
            "description": "Protect your BrainSprint Daily streak for 1 missed day.",
            "stars": 25,
        },
        "hint_pack_5": {
            "title": "5 Hints Pack",
            "description": "Add +5 hints to eliminate wrong answers in BrainSprint Daily.",
            "stars": 50,
        },
    }
    if payload.item not in catalog:
        raise HTTPException(status_code=400, detail="Unknown Stars item")

    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not bot_token:
        return {
            "status": "unavailable",
            "item": payload.item,
            "invoice_link": None,
            "message": "TELEGRAM_BOT_TOKEN is not configured yet. Set it in Render to enable Telegram Stars.",
        }

    spec = catalog[payload.item]
    api_url = f"https://api.telegram.org/bot{bot_token}/createInvoiceLink"
    req_body = json.dumps(
        {
            "title": spec["title"],
            "description": spec["description"],
            "payload": json.dumps({"item": payload.item, "telegram_id": user.telegram_id}),
            "currency": "XTR",
            "prices": [{"label": spec["title"], "amount": spec["stars"]}],
        }
    ).encode("utf-8")
    req = urllib_request.Request(
        api_url,
        data=req_body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib_request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read().decode("utf-8"))
    except urllib_error.HTTPError as exc:
        err_text = exc.read().decode("utf-8", errors="replace")
        raise HTTPException(status_code=502, detail=f"Telegram API error: {err_text}")
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to create Stars invoice: {exc}")

    if not result.get("ok") or not result.get("result"):
        raise HTTPException(
            status_code=502,
            detail=result.get("description", "Telegram createInvoiceLink failed"),
        )

    return {
        "status": "ok",
        "item": payload.item,
        "stars": spec["stars"],
        "invoice_link": result["result"],
    }


@app.post("/api/stars/buy")
def stars_buy(
    payload: StarsBuyRequest,
    x_telegram_init_data: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
):
    raw_init = payload.init_data or x_telegram_init_data
    tg_user = verify_telegram_init_data(raw_init, payload.telegram_id)
    user = get_or_create_user(session, tg_user)

    catalog = {
        "streak_freeze": {"stars": 15, "coins": 50},
        "hint_bundle": {"stars": 10, "coins": 40},
    }
    if payload.item not in catalog:
        raise HTTPException(status_code=400, detail="Unknown item")

    if payload.payment_method == "coins":
        cost = catalog[payload.item]["coins"]
        if user.coins < cost:
            raise HTTPException(status_code=400, detail="Insufficient coins")
        user.coins -= cost

    if payload.item == "streak_freeze":
        user.streak_freezes += 1
        msg = "Streak Freeze added"
    else:
        user.hints_left += 3
        msg = "Hint Bundle (+3 hints) added"

    session.add(user)
    session.commit()
    session.refresh(user)
    return {
        "status": "ok",
        "item": payload.item,
        "payment_method": payload.payment_method,
        "message": msg,
        "user": serialize_user(user),
    }


@app.post("/api/referral")
def track_referral(
    payload: ReferralRequest,
    x_telegram_init_data: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
):
    raw_init = payload.init_data or x_telegram_init_data
    tg_user = verify_telegram_init_data(raw_init, payload.referred_id)
    referred_id = payload.referred_id or tg_user["id"]

    if payload.referrer_id == referred_id:
        raise HTTPException(status_code=400, detail="Self-referral is not allowed")

    existing = session.exec(
        select(Referral).where(Referral.referred_id == referred_id)
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Referral already recorded for this user")

    referrer = get_or_create_user(session, {"id": payload.referrer_id, "username": f"user_{payload.referrer_id}"})
    referred = get_or_create_user(session, {"id": referred_id, "username": tg_user["username"]})

    referrer.coins += 50
    referred.coins += 50
    ref = Referral(referrer_id=referrer.telegram_id, referred_id=referred.telegram_id)

    session.add(ref)
    session.add(referrer)
    session.add(referred)
    session.commit()
    session.refresh(referred)

    return {
        "status": "ok",
        "bonus_each": 50,
        "referrer_id": referrer.telegram_id,
        "referred_id": referred.telegram_id,
        "user": serialize_user(referred),
    }


@app.post("/api/admin/send-daily-reminders")
def send_daily_reminders(
    x_admin_secret: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
):
    admin_secret = os.getenv("ADMIN_SECRET", "").strip()
    if admin_secret and x_admin_secret != admin_secret:
        raise HTTPException(status_code=403, detail="Invalid or missing X-Admin-Secret")

    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    app_url = os.getenv("APP_URL", "https://brainsprint-daily.onrender.com").strip()
    today_str = date.today().isoformat()

    users = session.exec(select(User)).all()
    pending_users = [u for u in users if u.last_played_date != today_str]

    sent = 0
    skipped = 0

    if not bot_token:
        return {
            "status": "ok",
            "date": today_str,
            "sent": 0,
            "skipped": len(pending_users),
            "note": "TELEGRAM_BOT_TOKEN not configured",
        }

    api_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    for user in pending_users:
        if not user.telegram_id.lstrip("-").isdigit():
            skipped += 1
            continue

        msg_text = (
            f"🔥 Day {user.streak + 1} Ready! Don't lose your {user.streak}-day streak. "
            "Finish today's 60s BrainSprint now!"
        )
        body = json.dumps(
            {
                "chat_id": user.telegram_id,
                "text": msg_text,
                "reply_markup": {
                    "inline_keyboard": [
                        [{"text": "Play Now (60s)", "web_app": {"url": app_url}}]
                    ]
                },
            }
        ).encode("utf-8")

        req = urllib_request.Request(
            api_url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib_request.urlopen(req, timeout=10) as resp:
                if resp.status == 200:
                    sent += 1
                else:
                    skipped += 1
        except (urllib_error.URLError, urllib_error.HTTPError, TimeoutError):
            skipped += 1

    return {
        "status": "ok",
        "date": today_str,
        "sent": sent,
        "skipped": skipped,
    }


@app.post("/api/telegram/webhook")
def telegram_webhook(update: Dict[str, Any]):
    message = update.get("message") or update.get("edited_message")
    if not isinstance(message, dict):
        return {"status": "ignored", "reason": "no_message"}

    chat_id = (message.get("chat") or {}).get("id")
    text = (message.get("text") or "").strip()
    if not chat_id or not text:
        return {"status": "ignored", "reason": "empty_text_or_chat"}

    cmd = text.split()[0].lower()
    if not (cmd == "/start" or cmd.startswith("/start@") or cmd == "/play" or cmd.startswith("/play@")):
        return {"status": "ignored", "reason": "unsupported_command"}

    parts = text.split(maxsplit=1)
    referral_code = parts[1].strip() if len(parts) > 1 and (cmd.startswith("/start")) else ""

    app_url = os.getenv("APP_URL", "https://brainsprint-daily.onrender.com").strip().rstrip("/")
    play_url = f"{app_url}?ref={quote(referral_code)}" if referral_code else app_url

    first_name = ((message.get("from") or {}).get("first_name") or "Player").strip()
    if referral_code:
        welcome_text = (
            f"👋 Welcome to BrainSprint Daily, {first_name}!\n\n"
            "⚡ Answer 5 fast trivia questions in 60 seconds, build your daily streak, and earn coins.\n"
            f"🎁 Referral code detected ({referral_code}) — tap below to play and claim your bonus!"
        )
    else:
        welcome_text = (
            f"👋 Welcome to BrainSprint Daily, {first_name}!\n\n"
            "⚡ 5 fast questions. 60 seconds. One daily streak.\n"
            "Tap below to start today's sprint!"
        )

    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not bot_token:
        return {
            "status": "ok",
            "sent": False,
            "note": "TELEGRAM_BOT_TOKEN not configured",
            "play_url": play_url,
            "referral_code": referral_code or None,
        }

    api_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    body = json.dumps(
        {
            "chat_id": chat_id,
            "text": welcome_text,
            "reply_markup": {
                "inline_keyboard": [
                    [{"text": "Play 60s Sprint", "web_app": {"url": play_url}}]
                ]
            },
        }
    ).encode("utf-8")

    req = urllib_request.Request(
        api_url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib_request.urlopen(req, timeout=10) as resp:
            resp_data = json.loads(resp.read().decode("utf-8"))
            return {
                "status": "ok",
                "sent": bool(resp_data.get("ok")),
                "chat_id": chat_id,
                "referral_code": referral_code or None,
            }
    except (urllib_error.URLError, urllib_error.HTTPError, TimeoutError) as exc:
        raise HTTPException(status_code=502, detail=f"Telegram sendMessage failed: {exc}")


@app.post("/api/admin/set-webhook")
def set_telegram_webhook(
    webhook_url: Optional[str] = None,
    x_admin_secret: Optional[str] = Header(default=None),
):
    admin_secret = os.getenv("ADMIN_SECRET", "").strip()
    if admin_secret and x_admin_secret != admin_secret:
        raise HTTPException(status_code=403, detail="Invalid or missing X-Admin-Secret")

    app_url = os.getenv("APP_URL", "https://brainsprint-daily.onrender.com").strip().rstrip("/")
    target_url = (webhook_url or f"{app_url}/api/telegram/webhook").strip()

    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not bot_token:
        return {
            "status": "unavailable",
            "webhook_url": target_url,
            "note": "TELEGRAM_BOT_TOKEN not configured",
        }

    api_url = f"https://api.telegram.org/bot{bot_token}/setWebhook"
    body = json.dumps(
        {
            "url": target_url,
            "allowed_updates": ["message"],
        }
    ).encode("utf-8")

    req = urllib_request.Request(
        api_url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib_request.urlopen(req, timeout=10) as resp:
            resp_data = json.loads(resp.read().decode("utf-8"))
    except (urllib_error.URLError, urllib_error.HTTPError, TimeoutError) as exc:
        raise HTTPException(status_code=502, detail=f"Telegram setWebhook failed: {exc}")

    return {
        "status": "ok" if resp_data.get("ok") else "error",
        "webhook_url": target_url,
        "telegram_response": resp_data,
    }
