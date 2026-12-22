import json
from pathlib import Path

path = Path("D:/Projects/BrainSprint-Daily/backend/main.py")
content = path.read_text(encoding="utf-8", errors="replace")

# Add difficulty to first batch (Science 5, Tech 5, Math 5, Logic 5 = 20 questions, lines 120-213)
science_tech_math_logic = [
    # Science (5) - easy
    {
        "question": "Which planet in our solar system has the most confirmed moons?",
        "options": ["Jupiter", "Saturn", "Uranus", "Neptune"],
        "correct_index": 1,
        "category": "Science",
        "difficulty": "easy",
    },
    {
        "question": "What is the chemical symbol for Gold?",
        "options": ["Gd", "Ag", "Au", "Go"],
        "correct_index": 2,
        "category": "Science",
        "difficulty": "easy",
    },
    {
        "question": "Which organelle is known as the powerhouse of the cell?",
        "options": ["Ribosome", "Nucleus", "Golgi apparatus", "Mitochondrion"],
        "correct_index": 3,
        "category": "Science",
        "difficulty": "easy",
    },
    {
        "question": "At what temperature are Celsius and Fahrenheit equal?",
        "options": ["0", "-32", "-40", "-273"],
        "correct_index": 2,
        "category": "Science",
        "difficulty": "easy",
    },
    {
        "question": "Which gas makes up about 78% of Earth's atmosphere?",
        "options": ["Oxygen", "Nitrogen", "Carbon Dioxide", "Argon"],
        "correct_index": 1,
        "category": "Science",
        "difficulty": "easy",
    },
    # Tech (5) - easy
    {
        "question": "What does HTTP status code 200 indicate?",
        "options": ["Created", "Not Found", "OK", "Unauthorized"],
        "correct_index": 2,
        "category": "Tech",
        "difficulty": "easy",
    },
    {
        "question": "Which data structure operates on a Last-In, First-Out (LIFO) basis?",
        "options": ["Queue", "Stack", "Linked List", "Hash Map"],
        "correct_index": 1,
        "category": "Tech",
        "difficulty": "easy",
    },
    {
        "question": "In Git, which command creates a new branch and switches to it?",
        "options": ["git branch -d", "git checkout -b", "git merge", "git rebase"],
        "correct_index": 1,
        "category": "Tech",
        "difficulty": "easy",
    },
    {
        "question": "What is the binary representation of the decimal number 13?",
        "options": ["1011", "1100", "1101", "1110"],
        "correct_index": 2,
        "category": "Tech",
        "difficulty": "easy",
    },
    {
        "question": "Which port does HTTPS use by default?",
        "options": ["22", "80", "443", "8080"],
        "correct_index": 2,
        "category": "Tech",
        "difficulty": "easy",
    },
    # Math (5) - easy
    {
        "question": "What is the value of 15% of 200?",
        "options": ["25", "30", "35", "40"],
        "correct_index": 1,
        "category": "Math",
        "difficulty": "easy",
    },
    {
        "question": "What is the smallest prime number?",
        "options": ["0", "1", "2", "3"],
        "correct_index": 2,
        "category": "Math",
        "difficulty": "easy",
    },
    {
        "question": "If 3x + 7 = 22, what is the value of x?",
        "options": ["3", "4", "5", "6"],
        "correct_index": 2,
        "category": "Math",
        "difficulty": "easy",
    },
    {
        "question": "What is the sum of interior angles of a triangle in degrees?",
        "options": ["90", "180", "270", "360"],
        "correct_index": 1,
        "category": "Math",
        "difficulty": "easy",
    },
    {
        "question": "What is 2 to the power of 8?",
        "options": ["128", "256", "512", "64"],
        "correct_index": 1,
        "category": "Math",
        "difficulty": "easy",
    },
    # Logic (5) - easy
    {
        "question": "If a train travels at 90 km/h, how far does it go in 40 minutes?",
        "options": ["45 km", "50 km", "60 km", "75 km"],
        "correct_index": 2,
        "category": "Logic",
        "difficulty": "easy",
    },
    {
        "question": "What comes next in the sequence: 2, 6, 12, 20, 30, ...?",
        "options": ["36", "40", "42", "44"],
        "correct_index": 2,
        "category": "Logic",
        "difficulty": "easy",
    },
    {
        "question": "All Bloops are Razzies. All Razzies are Lazzies. Therefore, all Bloops are definitely:",
        "options": ["Lazzies", "Not Lazzies", "Only Razzies", "Cannot be determined"],
        "correct_index": 0,
        "category": "Logic",
        "difficulty": "easy",
    },
    {
        "question": "A bat and a ball cost $1.10 total. The bat costs $1.00 more than the ball. How much does the ball cost?",
        "options": ["$0.10", "$0.05", "$0.15", "$0.01"],
        "correct_index": 1,
        "category": "Logic",
        "difficulty": "easy",
    },
    {
        "question": "If 5 machines take 5 minutes to make 5 widgets, how long would 100 machines take to make 100 widgets?",
        "options": ["100 minutes", "20 minutes", "5 minutes", "1 minute"],
        "correct_index": 2,
        "category": "Logic",
        "difficulty": "easy",
    },
]

output = 'SEED_QUESTIONS = [\n'
# Write first batch
for q in science_tech_math_logic:
    output += f'    {{\n        "question": "{q["question"]}",\n        "options": {json.dumps(q["options"])[1:-1}],\n        "correct_index": {q["correct_index"]},\n        "category": "{q["category"]}",\n        "difficulty": "{q["difficulty"]}",\n    }},\n'

# Write remaining original questions without difficulty first (they'll get added later)
# Actually let me rewrite the whole SEED_QUESTIONS with difficulty tags

# Read the full file and replace
print("First batch ready with difficulty fields")
