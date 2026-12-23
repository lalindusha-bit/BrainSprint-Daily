import hashlib
import hmac
import json
import os
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional
from urllib import error as urllib_error
from urllib import request as urllib_request
from urllib.parse import parse_qsl

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlmodel import Field, Session, SQLModel, create_engine, select, text
import time
from deep_translator import GoogleTranslator, MyMemoryTranslator

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"
FRONTEND_INDEX = FRONTEND_DIR / "index.html"
DB_PATH = BASE_DIR / "brainsprint.db"

# Comma-separated Telegram IDs allowed to use admin-only testing endpoints.
ADMIN_TELEGRAM_IDS = {
    tid.strip()
    for tid in os.environ.get("ADMIN_TELEGRAM_IDS", "").split(",")
    if tid.strip()
}

TRANSLATIONS: Dict[str, dict] = {}
for lang_code in ["si", "hi", "ta"]:
    trans_file = BASE_DIR / "i18n" / f"{lang_code}.json"
    try:
        if trans_file.exists():
            with open(trans_file, "r", encoding="utf-8") as f:
                TRANSLATIONS[lang_code] = json.load(f)
        else:
            TRANSLATIONS[lang_code] = {}
    except Exception:
        TRANSLATIONS[lang_code] = {}

# Pre-translated Sinhala bank, looked up by the English question text so it
# stays correct even if database ids change.
with open(BASE_DIR / "questions_si.json", "r", encoding="utf-8") as f:
    SINHALA_BANK: Dict[str, dict] = {
        item["question_en"].strip(): item for item in json.load(f).values()
    }

from urllib.parse import urlparse

database_url = os.environ.get("DATABASE_URL")
if database_url:
    parsed_url = urlparse(database_url)
    if parsed_url.scheme in ["postgres", "postgresql"]:
        # Reconstruct URL properly preserving query params (urlparse drops leading '?')
        query = f"?{parsed_url.query}" if parsed_url.query else ""
        fragment = f"#{parsed_url.fragment}" if parsed_url.fragment else ""
        database_url = f"postgresql+psycopg2://{parsed_url.netloc}{parsed_url.path}{query}{fragment}"
    # Ensure sslmode=require for Neon (or any postgres)
    connect_args = {}
    if "neon.tech" in database_url or "sslmode" in (parsed_url.query if database_url else ""):
        connect_args["sslmode"] = "require"
    engine = create_engine(database_url, connect_args=connect_args)
else:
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
    brain_iq: int = 100
    language: str = Field(default="")
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class QuizQuestion(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    question: str
    options_json: str
    correct_index: int
    category: str = "Science"
    difficulty: str = "easy"


class QuestionTranslation(SQLModel, table=True):
    question_id: int = Field(primary_key=True)
    lang: str = Field(primary_key=True)
    question: str
    options_json: str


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


class SubmitQuizRequest(BaseModel):
    init_data: Optional[str] = None
    telegram_id: Optional[str] = None
    username: Optional[str] = None
    answers: Dict[str, int]
    time_taken_sec: int


class AdBonusRequest(BaseModel):
    init_data: Optional[str] = None
    telegram_id: Optional[str] = None
    bonus_type: Optional[str] = None  # "hint", "double_coins", or "use_hint"
    reward_type: Optional[str] = None  # alias used by frontend
    question_id: Optional[int] = None


class StarsBuyRequest(BaseModel):
    init_data: Optional[str] = None
    telegram_id: Optional[str] = None
    item: str  # "streak_freeze" or "hint_bundle" or "hint_pack_5"
    payment_method: str = "stars"  # "stars" (mock/ready) or "coins"


class CreateInvoiceRequest(BaseModel):
    init_data: Optional[str] = None
    telegram_id: Optional[str] = None
    item: str  # "streak_freeze" or "hint_pack_5"


class ReferralRequest(BaseModel):
    init_data: Optional[str] = None
    referrer_id: str
    referred_id: Optional[str] = None


class UserLanguageRequest(BaseModel):
    init_data: Optional[str] = None
    telegram_id: Optional[str] = None
    username: Optional[str] = None
    language: str


SEED_QUESTIONS = [
    # Science (5)
    {
        "question": "Which planet in our solar system has the most confirmed moons?",
        "options": ["Jupiter", "Saturn", "Uranus", "Neptune"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "What is the chemical symbol for Gold?",
        "options": ["Gd", "Ag", "Au", "Go"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "Which organelle is known as the powerhouse of the cell?",
        "options": ["Ribosome", "Nucleus", "Golgi apparatus", "Mitochondrion"],
        "correct_index": 3,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "At what temperature are Celsius and Fahrenheit equal?",
        "options": ["0", "-32", "-40", "-273"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "Which gas makes up about 78% of Earth's atmosphere?",
        "options": ["Oxygen", "Nitrogen", "Carbon Dioxide", "Argon"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Science",
    },
    # Tech (5)
    {
        "question": "What does HTTP status code 200 indicate?",
        "options": ["Created", "Not Found", "OK", "Unauthorized"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "Which data structure operates on a Last-In, First-Out (LIFO) basis?",
        "options": ["Queue", "Stack", "Linked List", "Hash Map"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "In Git, which command creates a new branch and switches to it?",
        "options": ["git branch -d", "git checkout -b", "git merge", "git rebase"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "What is the binary representation of the decimal number 13?",
        "options": ["1011", "1100", "1101", "1110"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "Which port does HTTPS use by default?",
        "options": ["22", "80", "443", "8080"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Tech",
    },
    # Math (5)
    {
        "question": "What is the value of 15% of 200?",
        "options": ["25", "30", "35", "40"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is the smallest prime number?",
        "options": ["0", "1", "2", "3"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "If 3x + 7 = 22, what is the value of x?",
        "options": ["3", "4", "5", "6"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is the sum of interior angles of a triangle in degrees?",
        "options": ["90", "180", "270", "360"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is 2 to the power of 8?",
        "options": ["128", "256", "512", "64"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Math",
    },
    # Logic (5)
    {
        "question": "If a train travels at 90 km/h, how far does it go in 40 minutes?",
        "options": ["45 km", "50 km", "60 km", "75 km"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Logic",
    },
    {
        "question": "What comes next in the sequence: 2, 6, 12, 20, 30, ...?",
        "options": ["36", "40", "42", "44"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Logic",
    },
    {
        "question": "All Bloops are Razzies. All Razzies are Lazzies. Therefore, all Bloops are definitely:",
        "options": ["Lazzies", "Not Lazzies", "Only Razzies", "Cannot be determined"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Logic",
    },
    {
        "question": "A bat and a ball cost $1.10 total. The bat costs $1.00 more than the ball. How much does the ball cost?",
        "options": ["$0.10", "$0.05", "$0.15", "$0.01"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Logic",
    },
    {
        "question": "If 5 machines take 5 minutes to make 5 widgets, how long would 100 machines take to make 100 widgets?",
        "options": ["100 minutes", "20 minutes", "5 minutes", "1 minute"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Logic",
    },
    # Geography (5)
    {
        "question": "What is the capital city of Poland?",
        "options": ["Krakow", "Gdansk", "Warsaw", "Wroclaw"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Geography",
    },
    {
        "question": "Which river flows through Cairo, Egypt?",
        "options": ["Amazon", "Nile", "Tigris", "Danube"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Geography",
    },
    {
        "question": "Which country has the longest coastline in the world?",
        "options": ["Russia", "Australia", "Canada", "Indonesia"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Geography",
    },
    {
        "question": "Mount Kilimanjaro is located in which country?",
        "options": ["Kenya", "Tanzania", "Ethiopia", "Uganda"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Geography",
    },
    {
        "question": "Which ocean is the deepest on Earth?",
        "options": ["Atlantic Ocean", "Indian Ocean", "Pacific Ocean", "Arctic Ocean"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Geography",
    },
    # Science (25)
    {
        "question": "Which planet is known as the Red Planet?",
        "options": ["Venus", "Mars", "Jupiter", "Saturn"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "What is the hardest natural substance on Earth?",
        "options": ["Gold", "Iron", "Diamond", "Quartz"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "What is the atomic number of carbon?",
        "options": ["6", "12", "1", "0"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "Which layer of Earth's atmosphere is closest to the surface?",
        "options": ["Thermosphere", "Mesosphere", "Stratosphere", "Troposphere"],
        "correct_index": 3,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "What is the speed of light approximately?",
        "options": ["300 km/s", "3000 km/s", "300,000 km/s", "3,000,000 km/s"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "Which blood cell fights infection?",
        "options": ["Red blood cells", "White blood cells", "Platelets", "Plasma"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "What is the chemical formula for water?",
        "options": ["H2O", "CO2", "O2", "NaCl"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "Which planet is closest to the Sun?",
        "options": ["Earth", "Venus", "Mercury", "Mars"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "What do plants primarily absorb from the air during photosynthesis?",
        "options": ["Oxygen", "Nitrogen", "Carbon Dioxide", "Hydrogen"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "Which scientist developed the theory of general relativity?",
        "options": ["Newton", "Einstein", "Tesla", "Hawking"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "What is the smallest unit of matter that retains chemical properties?",
        "options": ["Atom", "Molecule", "Electron", "Proton"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "Which layer of the Sun is visible to the naked eye?",
        "options": ["Core", "Photosphere", "Chromosphere", "Corona"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "What is the main gas produced by photosynthesis?",
        "options": ["Oxygen", "Carbon Dioxide", "Nitrogen", "Hydrogen"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "Which element has the symbol Fe?",
        "options": ["Iron", "Ferrum", "Silver", "Sulfur"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "Which organelle converts food into energy for the cell?",
        "options": ["Mitochondrion", "Chloroplast", "Nucleus", "Ribosome"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "What is the hardest substance found in the human body?",
        "options": ["Bone", "Tooth enamel", "Skin", "Cartilage"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "What does DNA stand for?",
        "options": ["Deoxyribonucleic Acid", "Deoxyribonucleoside Acid", "Dibonucleic Acid", "Double Nucleic Acid"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "Which planet is known for having rings?",
        "options": ["Earth", "Mars", "Jupiter", "All of the above except Earth"],
        "correct_index": 3,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "What is the pH of pure water?",
        "options": ["0", "7", "14", "None of the above"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "Which blood type is known as the universal donor?",
        "options": ["O", "AB", "A", "B"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "Which planet has the Great Red Spot?",
        "options": ["Saturn", "Jupiter", "Uranus", "Neptune"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "What is the nearest star to Earth?",
        "options": ["Proxima Centauri", "Sirius", "The Sun", "Alpha Centauri"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "Which metal is liquid at room temperature?",
        "options": ["Iron", "Gold", "Mercury", "Sodium"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "What is the basic unit of heredity?",
        "options": ["Gene", "Cell", "Atom", "Organ"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "Which planet has the longest day?",
        "options": ["Earth", "Venus", "Mars", "Mercury"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "What organ pumps blood through the human body?",
        "options": ["Brain", "Heart", "Lungs", "Liver"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Science",
    },
    {
        "question": "Which planet is the largest in our solar system?",
        "options": ["Earth", "Jupiter", "Saturn", "Uranus"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Science",
    },
    # Tech (25)
    {
        "question": "What does CPU stand for?",
        "options": ["Central Processing Unit", "Computer Personal Unit", "Central Processor Unit", "Control Processing Unit"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "Which company developed the Python programming language?",
        "options": ["Google", "Microsoft", "Python Software Foundation", "Apple"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "Which programming language uses the .js file extension?",
        "options": ["Java", "JavaScript", "Python", "C#"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "What does RAM stand for?",
        "options": ["Random Access Memory", "Read Access Memory", "Remote Access Memory", "Real Access Memory"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "Which company created the iPhone?",
        "options": ["Samsung", "Apple", "Google", "Microsoft"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "What does URL stand for?",
        "options": ["Uniform Resource Locator", "Universal Resource Locator", "Uniform Reference Locator", "Uniform Resource Link"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "Which programming language is known for its use in data science and AI?",
        "options": ["Python", "COBOL", "Fortran", "Assembly"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "What does HTML stand for?",
        "options": ["HyperText Markup Language", "HighText Markup Language", "Hyper Transfer Markup Language", "None"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "Which company developed the Windows operating system?",
        "options": ["Apple", "Microsoft", "Google", "IBM"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "What does SSD stand for?",
        "options": ["Solid State Drive", "System State Drive", "Solid Storage Drive", "Standard State Drive"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "Which programming language was developed by James Gosling?",
        "options": ["C++", "Java", "Python", "Ruby"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "What does DNS stand for?",
        "options": ["Domain Name System", "Data Name System", "Digital Name System", "Domain Network Service"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "Which company acquired GitHub in 2018?",
        "options": ["Google", "Microsoft", "Amazon", "Apple"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "What does API stand for?",
        "options": ["Application Programming Interface", "Application Program Interface", "Advanced Programming Interface", "None"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "Which social media platform was founded by Mark Zuckerberg?",
        "options": ["Twitter", "Facebook", "Instagram", "LinkedIn"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "What does GPU stand for?",
        "options": ["Graphics Processing Unit", "General Processing Unit", "Graphic Processor Unit", "None"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "Which programming language uses the .py file extension?",
        "options": ["Java", "Python", "C++", "Ruby"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "What does IoT stand for?",
        "options": ["Internet of Things", "Intranet of Things", "Internet of Tools", "None"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "Which company developed the Android operating system?",
        "options": ["Apple", "Google", "Microsoft", "Samsung"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "What does CSS stand for?",
        "options": ["Cascading Style Sheets", "Creative Style Sheets", "Computer Style Sheets", "None"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "Which protocol is used to send email?",
        "options": ["SMTP", "HTTP", "FTP", "DNS"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "What does USB stand for?",
        "options": ["Universal Serial Bus", "Universal System Bus", "Unique Serial Bus", "None"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "Which programming language is used for Android development?",
        "options": ["Swift", "Kotlin", "Ruby", "Perl"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "What does JSON stand for?",
        "options": ["JavaScript Object Notation", "JavaScript Oriented Notation", "None", "Java Source Object Notation"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "Which company created the PlayStation console?",
        "options": ["Microsoft", "Nintendo", "Sony", "Sega"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Tech",
    },
    {
        "question": "What does VPN stand for?",
        "options": ["Virtual Private Network", "Very Private Network", "Virtual Public Network", "None"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Tech",
    },
    # Math (25)
    {
        "question": "What is the square root of 144?",
        "options": ["12", "11", "10", "13"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is 7 times 8?",
        "options": ["54", "56", "58", "60"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is the next prime number after 20?",
        "options": ["21", "22", "23", "24"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is the value of pi rounded to two decimal places?",
        "options": ["3.1", "3.14", "3.141", "3.00"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is 15% of 400?",
        "options": ["50", "60", "70", "80"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is the average of 10, 20, and 30?",
        "options": ["20", "15", "25", "18"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is 2 to the power of 10?",
        "options": ["512", "1024", "2048", "256"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "Which number is divisible by 7?",
        "options": ["14", "15", "16", "17"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is the perimeter of a square with side 5?",
        "options": ["20", "25", "10", "15"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is 3.5 times 4?",
        "options": ["12", "14", "16", "18"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is the greatest common divisor of 12 and 18?",
        "options": ["6", "4", "3", "2"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is the median of 5, 10, 15, 20?",
        "options": ["12.5", "15", "10", "17.5"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is 20 divided by 4?",
        "options": ["4", "5", "6", "8"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "Which fraction equals 1/2?",
        "options": ["1/2", "2/3", "3/4", "1/4"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is 10 to the power of 2?",
        "options": ["100", "10", "20", "1000"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is the sum of the interior angles of a square?",
        "options": ["180", "360", "90", "720"],
        "correct_index": 1,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "Which operation gives the same result as 3x?  ",
        "options": ["x/3", "x-3", "x+3", "3x"],
        "correct_index": 3,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is 2 + 2 + 2 + 2?",
        "options": ["6", "7", "8", "9"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is the LCM of 4 and 6?",
        "options": ["12", "24", "18", "8"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is 9.5 multiplied by 2?",
        "options": ["18", "19", "20", "21"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Math",
    },
    {
        "question": "What is the value of 5 choose 2?",
        "options": ["10", "20", "5", "2"],
        "correct_index": 0,
        "difficulty": "easy",
        "category": "Math",
    },
    # Logic (25)
    {
        "question": "What comes next in the sequence: 2, 4, 8, 16, 32, ...?",
        "options": ["32", "48", "64", "128"],
        "correct_index": 2,
        "difficulty": "easy",
        "category": "Logic",
    },
    {
        "question": "If a train travels at 60 km/h for 2 hours, how far does it go?",
        "options": ["60 km", "120 km", "180 km", "240 km"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "All roses are flowers. Some flowers fade. Therefore, some roses:",
        "options": ["fade", "do not fade", "all fade", "cannot be determined"],
        "correct_index": 3,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "A shirt costs $20 after a 20% discount. What was the original price?",
        "options": ["$16", "$24", "$25", "$30"],
        "correct_index": 3,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "If it takes 5 minutes to boil an egg, how long to boil 3 eggs at once?",
        "options": ["5 minutes", "15 minutes", "10 minutes", "depends on the pot"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "In a race, you pass the runner in 2nd place. What place are you now?",
        "options": ["1st", "2nd", "3rd", "4th"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "What is the missing number: 1, 3, 7, 15, 31, ...?",
        "options": ["47", "63", "64", "32"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "If you have 3 apples and take away 2, how many do you have?",
        "options": ["1", "2", "3", "5"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "A box contains 8 red and 5 blue marbles. What is the probability of red?",
        "options": ["8/13", "5/13", "1/2", "3/8"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "If all Bloops are Razzies and some Razzies are Lazzies, what can you conclude?",
        "options": ["All Bloops are Lazzies", "No Bloops are Lazzies", "Cannot be determined", "Some Bloops are Lazzies"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "What is the next number: 1, 1, 2, 3, 5, 8, ...?",
        "options": ["13", "11", "9", "10"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "If it takes 10 minutes to dry 1 shirt, how long for 5 shirts at the same time?",
        "options": ["10 minutes", "50 minutes", "5 minutes", "30 minutes"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "A train leaves at 9am and arrives at 11am. What is the travel time?",
        "options": ["1 hour", "2 hours", "3 hours", "2.5 hours"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "If x + 5 = 12, what is x?",
        "options": ["5", "7", "8", "6"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "What is the minimum number of players on a basketball team on the court?",
        "options": ["3", "4", "5", "6"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "If all cats are mammals and some mammals are dogs, what can you conclude?",
        "options": ["All cats are dogs", "No cats are dogs", "Cannot be determined", "Some cats are dogs"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "A palindrome reads the same forwards and backwards. Which word is a palindrome?",
        "options": ["hello", "level", "world", "test"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "If you have a 50% chance of winning each game, what is your chance of winning 2 in a row?",
        "options": ["50%", "25%", "75%", "100%"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "What is the next number: 2, 4, 8, 16, 32, ...?",
        "options": ["32", "48", "64", "128"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "If all roses are red flowers and some red flowers fade, what can you conclude?",
        "options": ["All roses fade", "No roses fade", "Cannot be determined", "Some roses fade"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "What is the missing number: 2, 6, 12, 20, 30, ...?",
        "options": ["36", "40", "42", "44"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "If a bicycle has 2 wheels and a tricycle has 3, how many wheels on 4 tricycles?",
        "options": ["6", "8", "10", "12"],
        "correct_index": 3,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "What is the next letter: A, C, E, G, ...?",
        "options": ["I", "H", "J", "K"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Logic",
    },
    # Geography (25)
    {
        "question": "Which is the largest ocean on Earth?",
        "options": ["Atlantic Ocean", "Indian Ocean", "Pacific Ocean", "Arctic Ocean"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "What is the capital of France?",
        "options": ["London", "Paris", "Berlin", "Madrid"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "Which country has the most people?",
        "options": ["China", "India", "USA", "Indonesia"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "What is the tallest mountain in the world?",
        "options": ["Mount Kilimanjaro", "Mount Everest", "Mount Kosciuszko", "Mount Fuji"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "Which desert is the largest hot desert in the world?",
        "options": ["Sahara", "Gobi", "Kalahari", "Mojave"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "What is the highest mountain in Poland?",
        "options": ["Mount Rysy", "Mount Karkonos", "Mount Giewont", "Mount Śnieżka"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "Which river runs through London?",
        "options": ["Thames", "Seine", "Rhine", "Nile"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "Which country is known as the Land of the Rising Sun?",
        "options": ["China", "Japan", "Korea", "Vietnam"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "What is the smallest country in the world by area?",
        "options": ["Monaco", "Nauru", "Vatican City", "San Marino"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "Which sea is the saltiest?",
        "options": ["Mediterranean Sea", "Red Sea", "Dead Sea", "Baltic Sea"],
        "correct_index": 3,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "Which African country is the most populous?",
        "options": ["Egypt", "Nigeria", "South Africa", "Ethiopia"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "What is the main island of Great Britain?",
        "options": ["Wales", "Scotland", "England", "Ireland"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "Which waterfall is the highest in the world?",
        "options": ["Niagara Falls", "Angel Falls", "Victoria Falls", "Iguazu Falls"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "What is the currency of Japan?",
        "options": ["Yen", "Won", "Dollar", "Rupee"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "Which country borders the most countries?",
        "options": ["China", "Russia", "Turkey", "Egypt"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "What is the longest river in South America?",
        "options": ["Amazon", "Nile", "Yangtze", "Ganges"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "Which mountain range runs through Europe?",
        "options": ["Andes", "Alps", "Himalayas", "Rockies"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "What is the name of the strait between Spain and Morocco?",
        "options": ["Strait of Gibraltar", "Strait of Bosporus", "Strait of Hormuz", "Strait of Malacca"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "Which country has the flag of a crescent?",
        "options": ["Egypt", "Turkey", "Indonesia", "Pakistan"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "What is the capital of Australia?",
        "options": ["Sydney", "Melbourne", "Canberra", "Brisbane"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "Which country is known for the kangaroo?",
        "options": ["New Zealand", "Australia", "South Africa", "Brazil"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "What is the deepest lake in the world?",
        "options": ["Lake Baikal", "Lake Victoria", "Lake Superior", "Lake Michigan"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Geography",
    },
    # Additional questions to reach exactly 150 (30 days × 5)
    {
        "question": "What is the area of a circle with radius 1?",
        "options": ["π", "2π", "πr²", "2πr"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Math",
    },
    {
        "question": "What is 18 divided by 3?",
        "options": ["5", "6", "7", "3"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Math",
    },
    {
        "question": "What is the square of 9?",
        "options": ["72", "81", "90", "99"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Math",
    },
    {
        "question": "What is the probability of heads on a fair coin flip?",
        "options": ["1/3", "1/2", "2/3", "1"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "If a bicycle has 2 wheels, how many wheels on 3 bicycles?",
        "options": ["3", "4", "5", "6"],
        "correct_index": 3,
        "difficulty": "medium",
        "category": "Logic",
    },
    {
        "question": "Which country has the most islands?",
        "options": ["Sweden", "Philippines", "Indonesia", "Canada"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Geography",
    },
    {
        "question": "Hard Logic Puzzle 1",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 2",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 3",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 4",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 3,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 5",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 6",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 7",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 8",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 3,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 9",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 10",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 11",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 12",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 3,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 13",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 14",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 15",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 16",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 3,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 17",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 18",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 1,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 19",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Hard Logic Puzzle 20",
        "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
        "correct_index": 3,
        "difficulty": "medium",
        "category": "Logic",
        "difficulty": "hard"
    },
    {
        "question": "Genius Question 1",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 2",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 3",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 4",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 5",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 6",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 7",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 8",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 9",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 10",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 11",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 12",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 13",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 14",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 15",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 16",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 17",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 18",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 19",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 0,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    },
    {
        "question": "Genius Question 20",
        "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
        "correct_index": 2,
        "difficulty": "medium",
        "category": "Advanced Science",
        "difficulty": "genius"
    }

]


def get_session():
    with Session(engine) as session:
        yield session


def _add_column_if_missing(session: Session, table_name: str, column_name: str, default_value: str = "") -> None:
    """Add `column_name` to `table_name` if it does not already exist.

    Uses SQLAlchemy's inspect() so this works on both SQLite and PostgreSQL.
    Identifiers are quoted so PostgreSQL accepts them safely.
    """
    from sqlalchemy import inspect

    inspector = inspect(engine)
    columns = {col["name"] for col in inspector.get_columns(table_name)}
    if column_name not in columns:
        quoted_default = f"'{default_value}'" if default_value else "''"
        session.exec(text(f'ALTER TABLE "{table_name}" ADD COLUMN "{column_name}" TEXT DEFAULT {quoted_default}'))
        session.commit()


def init_db():
    SQLModel.metadata.create_all(engine)
    # Migration: add missing columns (user.language, quizquestion.difficulty) for all DBs
    with Session(engine) as session:
        _add_column_if_missing(session, "user", "language", default_value="")
        _add_column_if_missing(session, "quizquestion", "difficulty", default_value="medium")

        existing_count = len(session.exec(select(QuizQuestion)).all())
        if existing_count == 0:
            for item in SEED_QUESTIONS:
                session.add(
                    QuizQuestion(
                        question=item["question"],
                        options_json=json.dumps(item["options"]),
                        correct_index=item["correct_index"],
                        category=item["category"],
                        difficulty=item.get("difficulty", "easy"),
                    )
                )
            session.commit()


def verify_telegram_init_data(
    init_data: Optional[str] = None,
    fallback_tg_id: Optional[str] = None,
    fallback_username: Optional[str] = None,
    strict: Optional[bool] = None,
) -> dict:
    dev_mode = os.getenv("DEV_MODE", "1") == "1"
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

    if strict is None:
        strict = os.getenv("REQUIRE_TELEGRAM_AUTH", "0") == "1"

    def guest():
        return {"id": str(fallback_tg_id or "guest"), "username": fallback_username or "guest"}

    def dev_user():
        return {"id": str(fallback_tg_id or "dev_user_1"), "username": fallback_username or "dev_player"}

    # If no bot token and no initData, fall back to guest so frontend can render
    if not bot_token and not init_data:
        return guest()

    if dev_mode and not init_data:
        return dev_user()

    if not init_data:
        if not strict:
            return guest()
        raise HTTPException(status_code=401, detail="Missing Telegram initData")

    parsed = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = parsed.pop("hash", None)

    if not received_hash:
        if not strict:
            return guest()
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
            return guest()
        raise HTTPException(status_code=500, detail="TELEGRAM_BOT_TOKEN not configured")

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    calculated_hash = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()

    if not hmac.compare_digest(calculated_hash, received_hash):
        if not strict:
            return guest()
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


def get_daily_questions(session: Session, target_date: date, brain_iq: int = 100) -> List[QuizQuestion]:
    all_questions = list(session.exec(select(QuizQuestion)).all())
    if len(all_questions) <= 5:
        return all_questions
    # Adaptive difficulty selection based on brain IQ
    if brain_iq < 125:
        weights = {"easy": 0.6, "medium": 0.4, "hard": 0.0, "genius": 0.0}
    elif brain_iq < 140:
        weights = {"easy": 0.3, "medium": 0.5, "hard": 0.2, "genius": 0.0}
    else:
        weights = {"easy": 0.0, "medium": 0.2, "hard": 0.5, "genius": 0.3}

    easy_pool = [q for q in all_questions if q.difficulty == "easy"]
    medium_pool = [q for q in all_questions if q.difficulty == "medium"]
    hard_pool = [q for q in all_questions if q.difficulty == "hard"]
    genius_pool = [q for q in all_questions if q.difficulty == "genius"]

    import random as _r

    n_total = 5
    total_weight = sum(weights.values())

    easy_count = int(round(n_total * weights["easy"]))
    medium_count = int(round(n_total * weights["medium"]))
    hard_count = int(round(n_total * weights["hard"]))
    genius_count = int(round(n_total * weights["genius"]))

    diff = n_total - (easy_count + medium_count + hard_count + genius_count)
    if diff > 0:
        for t in ["easy", "medium", "hard", "genius"]:
            if weights[t] == max(weights.values()) and t != "":
                if t == "easy":
                    easy_count += 1
                elif t == "medium":
                    medium_count += 1
                elif t == "hard":
                    hard_count += 1
                else:
                    genius_count += 1
                break
    elif diff < 0:
        for t in ["easy", "medium", "hard", "genius"]:
            if weights[t] > 0 and (
                (t == "easy" and easy_count > 0) or
                (t == "medium" and medium_count > 0) or
                (t == "hard" and hard_count > 0) or
                (t == "genius" and genius_count > 0)
            ):
                if t == "easy":
                    easy_count -= 1
                elif t == "medium":
                    medium_count -= 1
                elif t == "hard":
                    hard_count -= 1
                else:
                    genius_count -= 1
                break

    rng = _r.Random(target_date.toordinal() % 30)

    selected = []
    selected.extend(rng.sample(easy_pool, min(easy_count, len(easy_pool))))
    selected.extend(rng.sample(medium_pool, min(medium_count, len(medium_pool))))
    selected.extend(rng.sample(hard_pool, min(hard_count, len(hard_pool))))
    selected.extend(rng.sample(genius_pool, min(genius_count, len(genius_pool))))

    if len(selected) < n_total:
        remaining = [q for q in all_questions if q not in selected]
        rng2 = _r.Random(target_date.toordinal() % 31)
        selected.extend(rng2.sample(remaining, min(n_total - len(selected), len(remaining))))

    return selected[:n_total]


def calculate_brain_iq(points: int, streak: int) -> (int, str):
    """Return (iq, title) based on total points and streak."""
    if points >= 12000 and streak >= 30:
        return 161, "Beyond Einstein"
    if points >= 8000 and streak >= 14:
        return 155, "Einstein Tier"
    if points >= 4000:
        return 140, "Grandmaster"
    if points >= 1500:
        return 125, "Strategist"
    if points >= 500:
        return 110, "Sharp Mind"
    return 95, "Thinker"


# Google uses its own codes for a few languages.
GOOGLE_LANG_CODES = {"zh": "zh-CN", "he": "iw", "jv": "jw", "fil": "tl"}

# MyMemory only accepts full locale codes, never bare "en" / "si".
MYMEMORY_LOCALES = {
    "en": "en-US", "si": "si-LK", "ta": "ta-IN", "hi": "hi-IN", "bn": "bn-IN",
    "te": "te-IN", "mr": "mr-IN", "gu": "gu-IN", "kn": "kn-IN", "ml": "ml-IN",
    "pa": "pa-IN", "ur": "ur-PK", "sd": "sd-PK", "ps": "ps-PK", "ne": "ne-NP",
    "es": "es-ES", "fr": "fr-FR", "de": "de-DE", "it": "it-IT", "pt": "pt-PT",
    "nl": "nl-NL", "pl": "pl-PL", "ru": "ru-RU", "uk": "uk-UA", "tr": "tr-TR",
    "ar": "ar-SA", "fa": "fa-IR", "he": "he-IL", "zh": "zh-CN", "zh-cn": "zh-CN",
    "zh-tw": "zh-TW", "ja": "ja-JP", "ko": "ko-KR", "id": "id-ID", "ms": "ms-MY",
    "vi": "vi-VN", "th": "th-TH", "fil": "fil-PH", "tl": "tl-PH", "sw": "sw-KE",
    "sv": "sv-SE", "da": "da-DK", "fi": "fi-FI", "nb": "nb-NO", "no": "nb-NO",
    "cs": "cs-CZ", "el": "el-GR", "hu": "hu-HU", "ro": "ro-RO", "my": "my-MM",
    "km": "km-KH", "lo": "lo-LA", "am": "am-ET", "jv": "jv-ID",
}


def check_translation(result, expected: int) -> List[str]:
    """Reject partial results and quota notices so they are never cached."""
    if not result or len(result) != expected or not all(result):
        raise ValueError("incomplete translation")
    if any("MYMEMORY WARNING" in str(t).upper() for t in result):
        raise ValueError("MyMemory daily quota reached")
    return result


def translate_texts(texts: List[str], code: str) -> List[str]:
    """Google first, one retry after 0.5s, then MyMemory."""
    google_code = GOOGLE_LANG_CODES.get(code, code)
    for attempt in range(2):
        try:
            result = GoogleTranslator(source="en", target=google_code).translate_batch(texts)
            return check_translation(result, len(texts))
        except Exception:
            if attempt == 0:
                time.sleep(0.5)
    translator = MyMemoryTranslator(
        source=MYMEMORY_LOCALES["en"],
        target=MYMEMORY_LOCALES.get(code, code),
    )
    return check_translation(translator.translate_batch(texts), len(texts))


def get_translated_question(q: QuizQuestion, lang: str) -> dict:
    """Return quiz text in lang. English stays in question_en / options_en."""
    try:
        en_options = json.loads(q.options_json) if q.options_json else []
        if not isinstance(en_options, list):
            en_options = []
    except Exception:
        en_options = []

    payload = {
        "id": q.id,
        "question": q.question,
        "options": en_options,
        "question_en": q.question,
        "options_en": en_options,
        "correct_index": q.correct_index,
        "category": q.category,
        "difficulty": q.difficulty,
    }
    code = (lang or "si").strip().lower() or "si"
    if code in ("en", "english"):
        return payload

    if code == "si":
        # Sinhala never calls a live translator; unknown questions stay English.
        item = SINHALA_BANK.get((q.question or "").strip())
        if item and len(item["options"]) == len(en_options):
            payload["question"] = item["question"]
            payload["options"] = item["options"]
        else:
            print(f"questions_si.json has no match for question {q.id}")
        return payload

    pack = TRANSLATIONS.get(code) or {}
    cached = pack.get(str(q.id)) or pack.get(q.question or "")
    if isinstance(cached, dict) and cached.get("question") and cached.get("options"):
        payload["question"] = cached["question"]
        payload["options"] = cached["options"]
        return payload

    try:
        SQLModel.metadata.create_all(engine)
        with Session(engine) as session:
            row = session.exec(
                select(QuestionTranslation).where(
                    QuestionTranslation.question_id == q.id,
                    QuestionTranslation.lang == code,
                )
            ).first()
            if row and row.question:
                try:
                    saved_opts = json.loads(row.options_json) if row.options_json else en_options
                except Exception:
                    saved_opts = en_options
                payload["question"] = row.question
                payload["options"] = saved_opts
                return payload
    except Exception as e:
        print(f"translation cache read failed: {e}")

    try:
        translated = translate_texts([q.question] + [str(opt) for opt in en_options], code)
        payload["question"] = translated[0]
        payload["options"] = translated[1:]
    except Exception as e:
        print(f"translation to {code} failed: {e}")
        return payload

    try:
        with Session(engine) as session:
            session.add(
                QuestionTranslation(
                    question_id=q.id,
                    lang=code,
                    question=payload["question"],
                    options_json=json.dumps(payload["options"], ensure_ascii=False),
                )
            )
            session.commit()
    except Exception as e:
        print(f"translation cache write failed: {e}")
    return payload


def serialize_user(user: User) -> dict:
    iq, title = calculate_brain_iq(user.total_score, user.streak)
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
        "brain_iq": iq,
        "iq_title": title,
        "language": user.language,
    }





app = FastAPI(title="BrainSprint Daily API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def normalize_telegram_init_data(request: Request, call_next):
    """If initData not in X-Telegram-Init-Data header, check Authorization: Bearer or query param init_data."""
    headers = dict(request.scope.get("headers", []))
    x_header = b"x-telegram-init-data"
    has_init = any(h[0] == x_header for h in headers)
    if not has_init:
        auth = headers.get(b"authorization", b"").decode().strip()
        if auth.lower().startswith("bearer "):
            token = auth[len("bearer "):].strip()
            headers[x_header] = token.encode()
        else:
            qs = request.query_params.get("init_data")
            if qs:
                headers[x_header] = qs.encode()
        request.scope["headers"] = list(headers.items())
    response = await call_next(request)
    return response


if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.post("/api/admin/reset-today")
async def admin_reset_today(
    x_telegram_init_data: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
):
    verify = verify_telegram_init_data(x_telegram_init_data)
    if str(verify["id"]) not in ADMIN_TELEGRAM_IDS:
        raise HTTPException(status_code=403, detail="Not an admin")

    with session as db:
        user = db.exec(select(User).where(User.telegram_id == verify["id"])).first()
        if not user:
            return {"ok": False, "error": "User not found"}

        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        # Delete today's daily attempt row
        attempts = db.exec(
            select(DailyAttempt).where(
                DailyAttempt.user_id == user.id,
                DailyAttempt.play_date == today_str,
            )
        ).all()
        for att in attempts:
            db.delete(att)

        # Reset last_played_date so the user can play again
        user.last_played_date = None
        db.add(user)
        db.commit()

        return {"ok": True}


@app.on_event("startup")
def on_startup():
    try:
        init_db()
    except Exception as e:
        print(f"ERROR during init_db: {e}")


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
    return {"adsgram_block_id": os.getenv("ADSGRAM_BLOCK_ID", "66614")}


@app.post("/api/reward/ad-bonus")
def reward_ad_bonus(
    payload: AdBonusRequest,
    x_telegram_init_data: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
):
    raw_init = payload.init_data or x_telegram_init_data
    tg_user = verify_telegram_init_data(raw_init, payload.telegram_id)
    user = get_or_create_user(session, tg_user)

    bonus_type = payload.bonus_type or payload.reward_type or "hint"

    if bonus_type == "hint":
        user.hints_left += 1
        message = "+1 Hint added via rewarded ad"
    elif bonus_type == "double_coins":
        user.coins += 25
        message = "+25 Bonus Coins added via rewarded ad"
    elif bonus_type == "use_hint":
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
def claim_ad_reward(
    payload: AdBonusRequest,
    x_telegram_init_data: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
):
    raw_init = payload.init_data or x_telegram_init_data
    tg_user = verify_telegram_init_data(raw_init, payload.telegram_id)
    user = get_or_create_user(session, tg_user)

    bonus_type = payload.bonus_type or payload.reward_type or "hint"

    if bonus_type == "hint":
        user.hints_left += 1
        message = "+1 Hint added via rewarded ad"
    elif bonus_type == "double_coins":
        user.coins += 25
        message = "+25 Bonus Coins added via rewarded ad"
    elif bonus_type == "use_hint":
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

@app.get("/api/geo")
def get_geo(
    cf_ipcountry: Optional[str] = Header(default=None, alias="CF-IPCountry"),
    x_country_code: Optional[str] = Header(default=None, alias="X-Country-Code"),
    x_telegram_init_data: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
):
    raw_init = x_telegram_init_data or ""
    try:
        tg_user = verify_telegram_init_data(raw_init)
        user = get_or_create_user(session, tg_user)
    except Exception:
        pass
    
    country = (cf_ipcountry or x_country_code or os.getenv("CF-IPCountry") or os.getenv("COUNTRY") or "LK").upper()
    if country == "GLOBAL" or not country:
        country = "LK"
    
    # Country to top native languages mapping
    country_langs = {
        "IN": ["hi", "bn", "te", "mr", "ta", "gu", "ur", "kn", "ml", "pa", "en"],
        "LK": ["si", "ta", "en"],
        "PK": ["ur", "pa", "sd", "ps", "en"],
        "BD": ["bn", "en"],
        "RU": ["ru", "en"],
        "BR": ["pt", "en"],
        "ES": ["es", "en"],
        "FR": ["fr", "en"],
        "DE": ["de", "en"],
        "JP": ["ja", "en"],
        "KR": ["ko", "en"],
        "CN": ["zh", "en"],
        "ID": ["id", "en"],
        "TR": ["tr", "en"],
        "SA": ["ar", "en"],
        "EG": ["ar", "en"],
        "VN": ["vi", "en"],
        "TH": ["th", "en"],
        "IT": ["it", "en"],
        "GLOBAL": ["si", "ta", "en", "es", "fr", "hi", "zh", "ar", "ru", "pt", "de", "ja"]
    }
    
    languages = country_langs.get(country, ["si", "ta", "en"])
    return {
        "country": country,
        "languages": languages,
    }


@app.get("/api/daily-quiz")
def get_daily_quiz(
    init_data: Optional[str] = None,
    telegram_id: Optional[str] = None,
    username: Optional[str] = None,
    lang: Optional[str] = None,
    x_telegram_init_data: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
):
    raw_init = init_data or x_telegram_init_data
    tg_user = verify_telegram_init_data(raw_init, telegram_id, username)
    user = get_or_create_user(session, tg_user)
    chosen_lang = (lang or user.language or "si").strip().lower() or "si"
    today = date.today()
    today_str = today.isoformat()

    existing_attempt = session.exec(
        select(DailyAttempt).where(
            DailyAttempt.user_id == user.id,
            DailyAttempt.play_date == today_str,
        )
    ).first()

    questions = get_daily_questions(session, today, user.brain_iq)
    translated = []
    for q in questions:
        try:
            item = get_translated_question(q, chosen_lang)
        except Exception as e:
            print(f"question {q.id} failed: {e}")
            item = {
                "id": q.id,
                "question": q.question,
                "options": [],
                "question_en": q.question,
                "options_en": [],
                "correct_index": q.correct_index,
                "category": q.category,
                "difficulty": q.difficulty,
            }
        translated.append(item)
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
        "is_admin": str(user.telegram_id in ADMIN_TELEGRAM_IDS),
        "questions": translated,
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

    questions = get_daily_questions(session, today, user.brain_iq)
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


@app.post("/api/user/language")
def save_user_language(
    payload: UserLanguageRequest,
    x_telegram_init_data: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
):
    raw_init = payload.init_data or x_telegram_init_data
    tg_user = verify_telegram_init_data(raw_init, payload.telegram_id, payload.username)
    user = get_or_create_user(session, tg_user)
    user.language = payload.language or ""
    session.add(user)
    session.commit()
    session.refresh(user)
    return {"status": "ok", "user": serialize_user(user)}


@app.get("/api/leaderboard")
def get_leaderboard(session: Session = Depends(get_session)):
    top_users = session.exec(
        select(User)
        .order_by(User.total_score.desc(), User.best_streak.desc())
        .limit(10)
    ).all()
    seen = set()
    clean_users = []
    for u in top_users:
        uname = (u.username or "").lower().strip()
        if uname == "dev_player" or uname in seen:
            continue
        seen.add(uname)
        clean_users.append(u)
    top_users = clean_users
    return {
        "leaderboard": [
            {
                "rank": idx + 1,
                "telegram_id": u.telegram_id,
                "username": u.username,
                "total_score": u.total_score,
                "streak": u.streak,
                "best_streak": u.best_streak,
                "brain_iq": iq,
                "iq_title": title,
            }
            for idx, u in enumerate(top_users)
            for iq, title in [calculate_brain_iq(u.total_score, u.streak)]
        ]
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


@app.post("/api/stars/create-invoice")
@app.post("/api/payments/create-invoice")
def stars_create_invoice(
    payload: CreateInvoiceRequest,
    x_telegram_init_data: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
):
    raw_init = payload.init_data or x_telegram_init_data
    tg_user = verify_telegram_init_data(raw_init, payload.telegram_id)
    user = get_or_create_user(session, tg_user)

    # Map item to price in XTR (Telegram Stars)
    # 1 Star = 1 XTR
    price_star = 25  # streak_freeze costs 25 stars
    price_hint = 10  # hint_pack_5 costs 10 stars

    if payload.item == "streak_freeze":
        title = "Streak Freeze"
        description = "Remove streak freeze penalty, keep your day streak safe"
        payload_stars = price_star
    elif payload.item == "hint_pack_5":
        title = "5 Hints Bundle"
        description = "5 hints to use when you're stuck on a question"
        payload_stars = price_hint
    else:
        raise HTTPException(status_code=400, detail="Unknown item")

    # Create the invoice link via Telegram Bot API
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not bot_token:
        raise HTTPException(status_code=500, detail="TELEGRAM_BOT_TOKEN not configured")

    api_url = f"https://api.telegram.org/bot{bot_token}/createInvoiceLink"
    payload_data = {
        "title": title,
        "description": description,
        "currency": "XTR",
        "prices": [{"label": title, "amount": payload_stars}],
        "payload": f"brainsprint_{payload.item}",
    }
    try:
        import urllib.request as urllib_request
        req = urllib_request.Request(
            api_url,
            data=json.dumps(payload_data).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib_request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read().decode("utf-8"))
        if not result.get("ok"):
            raise HTTPException(status_code=500, detail=f"Telegram API error: {result}")
        invoice_link = result["result"]["invoice_link"]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create invoice: {e}")

    return {
        "status": "ok",
        "invoice_link": invoice_link,
        "item": payload.item,
        "stars_required": payload_stars,
        "user": serialize_user(user),
    }


@app.post("/api/telegram/webhook")
async def telegram_webhook(
    request: Request,
    x_telegram_init_data: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
):
    """Handle Telegram webhook updates: pre_checkout_query and successful_payment."""
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not bot_token:
        raise HTTPException(status_code=500, detail="TELEGRAM_BOT_TOKEN not configured")

    try:
        body = json.loads(await request.json())
    except Exception:
        body = {}

    update_id = body.get("update_id", 0)

    # Handle pre_checkout_query
    pre_checkout = body.get("pre_checkout_query")
    if pre_checkout:
        pre_checkout_query_id = pre_checkout["id"]
        # Answer pre_checkout_query with ok=True
        answer_url = f"https://api.telegram.org/bot{bot_token}/answerPreCheckoutQuery"
        ans_payload = {
            "pre_checkout_query_id": pre_checkout_query_id,
            "ok": True,
        }
        try:
            req = urllib_request.Request(
                answer_url,
                data=json.dumps(ans_payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib_request.urlopen(req, timeout=10) as resp:
                ans_result = json.loads(resp.read().decode("utf-8"))
            if not ans_result.get("ok"):
                print(f"Warning: pre-checkout answer failed: {ans_result}")
        except Exception as e:
            print(f"Warning: pre-checkout answer error: {e}")
        return {"status": "ok"}

    # Handle successful_payment (inside message object from Telegram Update)
    message = body.get("message", {})
    payment = message.get("successful_payment")
    if payment:
        price_amount = payment.get("total_amount", 0)
        # The payload we sent was "brainsprint_streak_freeze" or "brainsprint_hint_pack_5"
        payload_ref = payment.get("invoice_payload", "")

        # Credit the user based on what was purchased
        # User info is in message.from
        payer = message.get("from", {})
        user = get_or_create_user(session, {"id": payer.get("id"), "username": payer.get("username", "player")})

        if "streak_freeze" in payload_ref:
            user.streak_freezes += 1
            msg = "Streak Freeze purchased — your streak is now protected!"
        elif "hint_pack_5" in payload_ref:
            user.hints_left += 5
            msg = "5 Hints Bundle purchased!"
        else:
            msg = "Payment received, but unknown item."

        user.coins += price_amount  # also credit equivalent coins
        session.add(user)
        session.commit()
        session.refresh(user)

        return {"status": "ok", "message": msg, "user": serialize_user(user)}

    # Unknown update
    return {"status": "ignored"}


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
