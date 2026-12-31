
import json
import os
import sys
from pathlib import Path

import requests

ACTIVITIES = {
    "38": "Ski de montagne formation",
    "11": "Ski de montagne",
    "5": "Alpinisme",
    "7": "Escalade",
}

BASE_URL = "https://www.cafgrenoble.com/program/json"
SEEN_FILE = Path("seen.json")
TELEGRAM_API = "https://api.telegram.org"


def send_telegram(message):
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]

    response = requests.post(
        f"{TELEGRAM_API}/bot{token}/sendMessage",
        data={"chat_id": chat_id, "text": message},
        timeout=20,
    )
    response.raise_for_status()

    result = response.json()
    if not result.get("ok"):
        raise RuntimeError(f"Erreur Telegram : {result}")


def get_programs(activity_id):
    response = requests.get(
        BASE_URL,
        params={
            "activity": activity_id,
            "period": "next90days",
        },
        timeout=30,
    )
    response.raise_for_status()

    data = response.json()
    if "programs" not in data or not isinstance(data["programs"], list):
        raise ValueError(f"Réponse inattendue pour l'activité {activity_id}")

    return data["programs"]


def main():
    # Récupération des activités de toutes les catégories
    programs = {}

    for activity_id, category in ACTIVITIES.items():
        print(f"Vérification : {category}")
        for program in get_programs(activity_id):
            program_id = str(program["id"])
            programs[program_id] = {
                "program": program,
                "category": category,
            }

    # Chargement des activités déjà vues
    if SEEN_FILE.exists():
        seen = set(json.loads(SEEN_FILE.read_text(encoding="utf-8")))
        first_run = False
    else:
        seen = set()
        first_run = True

    current_ids = set(programs.keys())

    # Premier lancement : on initialise la liste sans notifier
    if first_run:
        SEEN_FILE.write_text(
            json.dumps(sorted(current_ids), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print(f"Initialisation terminée : {len(current_ids)} activités enregistrées.")
        return

    # Recherche des nouvelles activités
    new_ids = current_ids - seen

    for program_id in sorted(new_ids):
        item = programs[program_id]
        program = item["program"]
        category = item["category"]

        title = program.get("title", "Nouvelle activité")
        date = program.get("startsOn", "Date non précisée")

        message = (
            "🆕 Nouvelle activité au CAF Grenoble Isère !\n\n"
            f"📌 {title}\n"
            f"🏔️ Catégorie : {category}\n"
            f"📅 Date : {date}\n\n"
            "Voir le programme : https://www.cafgrenoble.com/programme-isere"
        )

        send_telegram(message)
        print(f"Notification envoyée : {title}")

    # On enregistre les activités après les notifications
    SEEN_FILE.write_text(
        json.dumps(sorted(seen | current_ids), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Terminé : {len(new_ids)} nouvelle(s) activité(s).")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"ERREUR : {error}", file=sys.stderr)
        sys.exit(1)

