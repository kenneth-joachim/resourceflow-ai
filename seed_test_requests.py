
from pathlib import Path
import argparse
import os

PROJECT_DIR = Path(__file__).resolve().parent
os.chdir(PROJECT_DIR)

from database import (
    get_item_catalogue,
    get_requests,
    add_request
)


# ==================================================
# COMMUNITY REQUESTS
# ==================================================

REQUESTS = [
    # HIGH PRIORITY: 10
    ("Kofa Settlement", "Baby Food (400g) - Fortified", 12, "High"),
    ("Gidan Ruwa", "Rice (50kg bag)", 220, "High"),
    ("Borno East Clinic", "First Aid Kit", 120, "High"),
    ("Dala Community", "Water Purification Tablets", 150, "High"),
    ("Rimi Health Centre", "Paracetamol (Pack)", 250, "High"),
    ("Kofa Settlement Annex", "Baby Food (400g) - Fortified", 8, "High"),
    ("Tudun Wada", "Rice (50kg bag)", 180, "High"),
    ("Madobi Community", "Bottled Water (Pack)", 500, "High"),
    ("Biu Relief Point", "First Aid Kit", 100, "High"),
    ("Gwoza North", "Mosquito Nets", 250, "High"),

    # MEDIUM PRIORITY: 12
    ("Kuje Central", "Beans (25kg bag)", 80, "Medium"),
    ("Mubi South", "Blankets", 100, "Medium"),
    ("Ojo Riverside", "Bottled Water (Pack)", 150, "Medium"),
    ("Epe Coastal", "Cooking Oil (5L)", 40, "Medium"),
    ("Zaria West", "Rice (50kg bag)", 60, "Medium"),
    ("Bama Extension", "Mosquito Nets", 100, "Medium"),
    ("Gombe Central", "Paracetamol (Pack)", 100, "Medium"),
    ("Damaturu East", "Water Purification Tablets", 60, "Medium"),
    ("Ilorin North", "Baby Food (400g) - Fortified", 20, "Medium"),
    ("Minna Central", "Beans (25kg bag)", 250, "Medium"),
    ("Yola Riverside", "Blankets", 400, "Medium"),
    ("Ikorodu North", "Bottled Water (Pack)", 300, "Medium"),

    # LOW PRIORITY: 8
    ("Agege Community", "Beans (25kg bag)", 40, "Low"),
    ("Surulere West", "Blankets", 50, "Low"),
    ("Badagry Central", "Cooking Oil (5L)", 20, "Low"),
    ("Ota Settlement", "Rice (50kg bag)", 30, "Low"),
    ("Oshodi East", "Bottled Water (Pack)", 100, "Low"),
    ("Ifo Community", "Mosquito Nets", 40, "Low"),
    ("Ikeja North", "Paracetamol (Pack)", 30, "Low"),
    ("Ikoyi Central", "Water Purification Tablets", 25, "Low"),
]


# ==================================================
# CATALOGUE VALIDATION
# ==================================================

def validate_catalogue():

    catalogue = get_item_catalogue(include_inactive=False)

    active_items = {
        item["item_name"]
        for item in catalogue
        if item["is_active"] == 1
    }

    required_items = {
        item_name
        for _, item_name, _, _ in REQUESTS
    }

    missing_items = required_items - active_items

    if missing_items:
        raise ValueError(
            "These items are missing or inactive:\n"
            + "\n".join(sorted(missing_items))
        )


# ==================================================
# DUPLICATE DETECTION
# ==================================================

def get_missing_requests():

    existing_requests = get_requests()

    existing_pairs = {
        (
            record["community_name"].strip().casefold(),
            record["item_name"].strip().casefold()
        )
        for record in existing_requests
    }

    missing = []

    for request in REQUESTS:

        community, item, quantity, priority = request

        pair = (
            community.strip().casefold(),
            item.strip().casefold()
        )

        if pair not in existing_pairs:
            missing.append(request)

    return missing


# ==================================================
# SEEDING
# ==================================================

def main(insert=False):

    print("\nRESOURCEFLOW AI - DATA SEEDER")
    print("=" * 48)

    validate_catalogue()

    missing_requests = get_missing_requests()

    if not missing_requests:
        print("All 30 requests already exist.")
        print("No records were added.")
        return

    print(f"Requests ready for insertion: {len(missing_requests)}")

    if not insert:

        print("\nPREVIEW MODE - NO DATABASE CHANGES\n")

        for community, item, quantity, priority in missing_requests:
            print(
                f"{community} | {item} | "
                f"{quantity} | {priority}"
            )

        print("\nTo insert these requests, run:")
        print("python seed_test_requests.py --insert")
        return

    inserted = 0

    for community, item, quantity, priority in missing_requests:

        add_request(
            community,
            item,
            quantity,
            priority
        )

        inserted += 1

    print(f"\nSuccessfully inserted {inserted} requests.")
    print("Inventory quantities were not changed.")
    print("All new requests have Pending status.")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--insert",
        action="store_true",
        help="Insert the synthetic requests."
    )

    args = parser.parse_args()

    main(insert=args.insert)
