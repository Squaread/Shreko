import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RULES_FILE = BASE_DIR/"rules.json"

def load_rules():
    with open(RULES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)
        
def save_rules(data):
    with open(RULES_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)