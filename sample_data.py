
from database import get_connection


def seed_inventory():
    """Insert sample inventory records if the table is empty."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT COUNT(*) FROM inventory")
    record_count = cursor.fetchone()[0]

    if record_count == 0:
        inventory_items = [
            ("Rice (50kg bag)", "Food", 250, "Lagos Warehouse"),
            ("Beans (25kg bag)", "Food", 150, "Kano Warehouse"),
            ("Bottled Water (Pack)", "Water", 400, "Lagos Warehouse"),
            ("Water Purification Tablets", "Water", 120, "Maiduguri Warehouse"),
            ("First Aid Kit", "Medical", 80, "Maiduguri Warehouse"),
            ("Paracetamol (Pack)", "Medical", 200, "Kano Warehouse"),
            ("Blankets", "Household", 300, "Lagos Warehouse"),
            ("Mosquito Nets", "Household", 180, "Maiduguri Warehouse")
        ]

        cursor.executemany("""
            INSERT INTO inventory
            (item_name, category, quantity, warehouse)
            VALUES (?, ?, ?, ?)
        """, inventory_items)

        connection.commit()

    connection.close()

def get_inventory():
    """Retrieve all inventory records."""

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM inventory
        ORDER BY item_name
    """)

    records = cursor.fetchall()

    connection.close()

    return [dict(record) for record in records]
