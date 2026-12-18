
import os
import sqlite3
import pandas as pd

from datetime import datetime, timezone


DATABASE_NAME = "data/resourceflow.db"
os.makedirs("data", exist_ok=True)


# ==================================================
# DATABASE CONNECTION
# ==================================================

def get_connection():
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def utc_timestamp():
    """Return a UTC timestamp in ISO format."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ==================================================
# CREATE TABLES AND MIGRATIONS
# ==================================================

def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT NOT NULL,
                category TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity >= 0),
                warehouse TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                community_name TEXT NOT NULL,
                item_name TEXT NOT NULL,
                quantity_needed INTEGER NOT NULL
                    CHECK(quantity_needed > 0),
                status TEXT DEFAULT 'Pending',
                created_at TEXT,
                priority TEXT NOT NULL DEFAULT 'Medium'
                    CHECK(priority IN ('High', 'Medium', 'Low'))
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS allocations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id INTEGER NOT NULL,
                quantity_allocated INTEGER NOT NULL,
                status TEXT DEFAULT 'Approved',
                warehouse TEXT DEFAULT 'Unassigned',
                approved_at TEXT,
                FOREIGN KEY (request_id) REFERENCES requests(id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS item_catalogue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                category TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Migrate older requests tables.
        request_columns = {
            column["name"]
            for column in cursor.execute(
                "PRAGMA table_info(requests)"
            ).fetchall()
        }

        if "created_at" not in request_columns:
            cursor.execute("""
                ALTER TABLE requests
                ADD COLUMN created_at TEXT
            """)

        if "priority" not in request_columns:
            cursor.execute("""
                ALTER TABLE requests
                ADD COLUMN priority TEXT NOT NULL DEFAULT 'Medium'
            """)

        # Migrate older allocations tables.
        allocation_columns = {
            column["name"]
            for column in cursor.execute(
                "PRAGMA table_info(allocations)"
            ).fetchall()
        }

        if "warehouse" not in allocation_columns:
            cursor.execute("""
                ALTER TABLE allocations
                ADD COLUMN warehouse TEXT DEFAULT 'Unassigned'
            """)

        if "approved_at" not in allocation_columns:
            cursor.execute("""
                ALTER TABLE allocations
                ADD COLUMN approved_at TEXT
            """)

        # Merge duplicate inventory records.
        cursor.execute("""
            UPDATE inventory
            SET quantity = (
                SELECT SUM(i2.quantity)
                FROM inventory i2
                WHERE i2.item_name = inventory.item_name
                AND i2.warehouse = inventory.warehouse
            )
            WHERE id IN (
                SELECT MIN(id)
                FROM inventory
                GROUP BY item_name, warehouse
            )
        """)

        cursor.execute("""
            DELETE FROM inventory
            WHERE id NOT IN (
                SELECT MIN(id)
                FROM inventory
                GROUP BY item_name, warehouse
            )
        """)

        cursor.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_unique_inventory_item_warehouse
            ON inventory(item_name, warehouse)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_request_status
            ON requests(status)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_request_item
            ON requests(item_name)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_allocation_request
            ON allocations(request_id)
        """)

        # Import existing inventory items into the catalogue.
        cursor.execute("""
            INSERT OR IGNORE INTO item_catalogue (
                item_name, category, is_active
            )
            SELECT DISTINCT item_name, category, 1
            FROM inventory
            WHERE TRIM(item_name) != ''
        """)

        # Import items found only in historical requests.
        cursor.execute("""
            INSERT OR IGNORE INTO item_catalogue (
                item_name, category, is_active
            )
            SELECT DISTINCT
                r.item_name,
                COALESCE(
                    (
                        SELECT i.category
                        FROM inventory i
                        WHERE i.item_name = r.item_name
                        LIMIT 1
                    ),
                    'Other'
                ),
                1
            FROM requests r
            WHERE TRIM(r.item_name) != ''
        """)

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# ==================================================
# ITEM CATALOGUE MANAGEMENT
# ==================================================

def get_item_catalogue(include_inactive=True):
    conn = get_connection()

    try:
        if include_inactive:
            return conn.execute("""
                SELECT id, item_name, category, is_active,
                       created_at, updated_at
                FROM item_catalogue
                ORDER BY item_name COLLATE NOCASE
            """).fetchall()

        return conn.execute("""
            SELECT id, item_name, category, is_active,
                   created_at, updated_at
            FROM item_catalogue
            WHERE is_active = 1
            ORDER BY item_name COLLATE NOCASE
        """).fetchall()

    finally:
        conn.close()


def add_catalogue_item(item_name, category):
    if not item_name or not item_name.strip():
        raise ValueError("Item name cannot be empty.")

    if not category or not category.strip():
        raise ValueError("Category cannot be empty.")

    item_name = item_name.strip()
    category = category.strip()

    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        existing = conn.execute("""
            SELECT id, is_active
            FROM item_catalogue
            WHERE item_name = ? COLLATE NOCASE
        """, (item_name,)).fetchone()

        if existing:
            if existing["is_active"] == 0:
                raise ValueError(
                    "This item already exists but is inactive. "
                    "Reactivate it instead of creating a duplicate."
                )

            raise ValueError(
                "An item with this name already exists."
            )

        conn.execute("""
            INSERT INTO item_catalogue (
                item_name, category, is_active
            )
            VALUES (?, ?, 1)
        """, (item_name, category))

        conn.commit()
        return True

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def update_catalogue_item(item_id, item_name, category):
    if not item_name or not item_name.strip():
        raise ValueError("Item name cannot be empty.")

    if not category or not category.strip():
        raise ValueError("Category cannot be empty.")

    item_name = item_name.strip()
    category = category.strip()

    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        existing = conn.execute("""
            SELECT item_name
            FROM item_catalogue
            WHERE id = ?
        """, (item_id,)).fetchone()

        if existing is None:
            raise ValueError("Catalogue item not found.")

        old_name = existing["item_name"]

        duplicate = conn.execute("""
            SELECT id
            FROM item_catalogue
            WHERE item_name = ? COLLATE NOCASE
            AND id != ?
        """, (item_name, item_id)).fetchone()

        if duplicate:
            raise ValueError(
                "Another catalogue item already uses this name."
            )

        conn.execute("""
            UPDATE item_catalogue
            SET item_name = ?,
                category = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (item_name, category, item_id))

        conn.execute("""
            UPDATE inventory
            SET item_name = ?,
                category = ?
            WHERE item_name = ?
        """, (item_name, category, old_name))

        conn.execute("""
            UPDATE requests
            SET item_name = ?
            WHERE item_name = ?
        """, (item_name, old_name))

        conn.commit()
        return True

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def set_catalogue_item_active(item_id, is_active):
    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        item = conn.execute("""
            SELECT id
            FROM item_catalogue
            WHERE id = ?
        """, (item_id,)).fetchone()

        if item is None:
            raise ValueError("Catalogue item not found.")

        conn.execute("""
            UPDATE item_catalogue
            SET is_active = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (1 if is_active else 0, item_id))

        conn.commit()
        return True

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# ==================================================
# INVENTORY MANAGEMENT
# ==================================================

def add_inventory(item_name, category, quantity, warehouse):
    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")

    item_name = item_name.strip()

    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        catalogue_item = conn.execute("""
            SELECT item_name, category, is_active
            FROM item_catalogue
            WHERE item_name = ? COLLATE NOCASE
        """, (item_name,)).fetchone()

        if catalogue_item is None:
            raise ValueError(
                "This item is not in the catalogue. "
                "Add it to the catalogue first."
            )

        if catalogue_item["is_active"] == 0:
            raise ValueError(
                "This item is inactive and cannot receive new stock."
            )

        item_name = catalogue_item["item_name"]
        category = catalogue_item["category"]

        conn.execute("""
            INSERT INTO inventory (
                item_name, category, quantity, warehouse
            )
            VALUES (?, ?, ?, ?)
            ON CONFLICT(item_name, warehouse)
            DO UPDATE SET
                quantity = inventory.quantity + excluded.quantity,
                category = excluded.category
        """, (item_name, category, quantity, warehouse))

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_inventory():
    conn = get_connection()

    try:
        return conn.execute("""
            SELECT id, item_name, category, quantity, warehouse
            FROM inventory
            ORDER BY item_name, warehouse
        """).fetchall()

    finally:
        conn.close()


# ==================================================
# COMMUNITY REQUESTS
# ==================================================

def add_request(community_name, item_name, quantity_needed, priority="Medium"):
    if not community_name or not community_name.strip():
        raise ValueError("Community name cannot be empty.")

    if quantity_needed <= 0:
        raise ValueError(
            "Requested quantity must be greater than zero."
        )

    if priority not in ("High", "Medium", "Low"):
        raise ValueError("Priority must be High, Medium or Low.")

    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        catalogue_item = conn.execute("""
            SELECT item_name, is_active
            FROM item_catalogue
            WHERE item_name = ? COLLATE NOCASE
        """, (item_name.strip(),)).fetchone()

        if catalogue_item is None:
            raise ValueError("This item is not in the catalogue.")

        if catalogue_item["is_active"] == 0:
            raise ValueError(
                "This item is inactive and cannot be requested."
            )

        conn.execute("""
            INSERT INTO requests (
                community_name,
                item_name,
                quantity_needed,
                status,
                created_at,
                priority
            )
            VALUES (?, ?, ?, 'Pending', ?, ?)
        """, (
            community_name.strip(),
            catalogue_item["item_name"],
            int(quantity_needed),
            utc_timestamp(),
            priority
        ))

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_requests():
    conn = get_connection()

    try:
        return conn.execute("""
            SELECT
                r.id,
                r.community_name,
                r.item_name,
                r.quantity_needed,
                r.status,
                r.created_at,
                r.priority,

                COALESCE(a.total_allocated, 0)
                    AS allocated_quantity,

                MAX(
                    r.quantity_needed -
                    COALESCE(a.total_allocated, 0),
                    0
                ) AS remaining_quantity,

                a.first_approved_at,

                CASE
                    WHEN r.status = 'Denied'
                        THEN 'Denied'
                    WHEN COALESCE(a.total_allocated, 0) >=
                         r.quantity_needed
                        THEN 'Allocated'
                    WHEN COALESCE(a.total_allocated, 0) > 0
                        THEN 'Partially Allocated'
                    ELSE 'Pending'
                END AS display_status,

                CASE
                    WHEN r.created_at IS NOT NULL
                     AND a.first_approved_at IS NOT NULL
                    THEN (
                        julianday(a.first_approved_at) -
                        julianday(r.created_at)
                    ) * 24
                    ELSE NULL
                END AS hours_to_first_approval

            FROM requests r

            LEFT JOIN (
                SELECT
                    request_id,
                    SUM(quantity_allocated) AS total_allocated,
                    MIN(approved_at) AS first_approved_at
                FROM allocations
                WHERE status = 'Approved'
                GROUP BY request_id
            ) a
            ON r.id = a.request_id

            ORDER BY r.id
        """).fetchall()

    finally:
        conn.close()


# ==================================================
# STOCK PLANNING
# ==================================================

def _build_live_stock_plan():
    """
    Assess each pending request independently against current stock.

    Each row is a separate what-if scenario. Stock is not reserved
    for other pending requests during this calculation.

    Approved allocations have already been deducted from inventory.
    """

    conn = get_connection()

    try:
        requests = conn.execute("""
            SELECT
                r.id AS request_id,
                r.community_name,
                r.item_name,
                r.quantity_needed,
                r.status,
                r.priority,

                COALESCE((
                    SELECT SUM(a.quantity_allocated)
                    FROM allocations a
                    WHERE a.request_id = r.id
                    AND a.status = 'Approved'
                ), 0) AS already_allocated

            FROM requests r
            ORDER BY
                CASE r.priority
                    WHEN 'High' THEN 1
                    WHEN 'Medium' THEN 2
                    WHEN 'Low' THEN 3
                    ELSE 2
                END,
                r.id
        """).fetchall()

        stock_records = conn.execute("""
            SELECT item_name, SUM(quantity) AS total_available
            FROM inventory
            GROUP BY item_name
        """).fetchall()

    finally:
        conn.close()

    # This is the actual stock snapshot at the time of analysis.
    stock_by_item = {
        record["item_name"]: int(record["total_available"] or 0)
        for record in stock_records
    }

    plan = []

    for request in requests:
        item_name = request["item_name"]
        requested = int(request["quantity_needed"])
        already_allocated = int(request["already_allocated"])
        db_status = request["status"]

        remaining_needed = max(requested - already_allocated, 0)

        row = {
            "request_id": request["request_id"],
            "community_name": request["community_name"],
            "item_name": item_name,
            "priority": request["priority"],
            "quantity_requested": requested,
            "already_allocated": already_allocated,
            "remaining_needed": remaining_needed,
            "available_stock": None,
            "recommended_allocation": 0,
            "shortage": 0,
            "recommendation": ""
        }

        if db_status == "Denied":
            row["recommendation"] = "Denied - excluded from planning"

        elif remaining_needed == 0:
            row["recommendation"] = "Fully allocated"

        elif db_status == "Pending":
            # Do not reduce this stock value for other pending requests.
            # Each request is an independent approval scenario.
            available = stock_by_item.get(item_name, 0)
            recommended = min(remaining_needed, available)
            shortage = remaining_needed - recommended

            row["available_stock"] = available
            row["recommended_allocation"] = recommended
            row["shortage"] = shortage

            if shortage == 0:
                row["recommendation"] = "Sufficient stock available"
            elif recommended > 0:
                row["recommendation"] = "Partial allocation possible"
            else:
                row["recommendation"] = "Insufficient stock"

        else:
            row["recommendation"] = "Not included in live planning"

        plan.append(row)

    return plan


# ==================================================
# RESOURCE AVAILABILITY ANALYSIS
# ==================================================

def get_request_analysis():
    """
    Return all requests with independent live-stock scenarios.

    Each pending request is assessed against the same current
    stock snapshot. No stock is reserved during analysis.
    """

    plan = _build_live_stock_plan()

    columns = [
        "request_id",
        "community_name",
        "item_name",
        "priority",
        "quantity_requested",
        "already_allocated",
        "remaining_needed",
        "available_stock",
        "recommended_allocation",
        "shortage",
        "recommendation"
    ]

    return pd.DataFrame(plan, columns=columns)


# ==================================================
# ALLOCATION PLANNING
# ==================================================

def get_allocation_plan():
    """
    Return pending requests with independent live-stock scenarios.

    The displayed recommendations are not cumulative stock
    reservations and do not restrict approval order.
    """

    plan = _build_live_stock_plan()

    return [
        row for row in plan
        if row["recommendation"] != "Denied - excluded from planning"
        and row["remaining_needed"] > 0
        and row["recommendation"] != "Not included in live planning"
    ]


# ==================================================
# APPROVE ALLOCATION
# ==================================================

def approve_request(request_id):
    """
    Approve any pending request, regardless of its age or position.

    The system allocates from available warehouse stock.
    If stock is insufficient, it makes a partial allocation.
    """

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("BEGIN IMMEDIATE")

        request = cursor.execute("""
            SELECT *
            FROM requests
            WHERE id = ?
        """, (request_id,)).fetchone()

        if request is None:
            raise ValueError("Request not found.")

        if request["status"] != "Pending":
            raise ValueError("This request is not pending.")

        item_name = request["item_name"]

        previous_allocation = cursor.execute("""
            SELECT COALESCE(SUM(quantity_allocated), 0)
                AS total_allocated
            FROM allocations
            WHERE request_id = ?
            AND status = 'Approved'
        """, (request_id,)).fetchone()

        already_allocated = int(
            previous_allocation["total_allocated"]
        )

        remaining_needed = (
            int(request["quantity_needed"]) - already_allocated
        )

        if remaining_needed <= 0:
            cursor.execute("""
                UPDATE requests
                SET status = 'Allocated'
                WHERE id = ?
            """, (request_id,))

            conn.commit()

            return {
                "allocated": 0,
                "remaining": 0,
                "status": "Allocated"
            }

        inventory_records = cursor.execute("""
            SELECT id, quantity, warehouse
            FROM inventory
            WHERE item_name = ?
            AND quantity > 0
            ORDER BY id
        """, (item_name,)).fetchall()

        total_allocated = 0
        approval_time = utc_timestamp()

        for record in inventory_records:
            if remaining_needed <= 0:
                break

            quantity_to_allocate = min(
                remaining_needed,
                int(record["quantity"])
            )

            cursor.execute("""
                UPDATE inventory
                SET quantity = quantity - ?
                WHERE id = ?
            """, (quantity_to_allocate, record["id"]))

            cursor.execute("""
                INSERT INTO allocations (
                    request_id,
                    quantity_allocated,
                    status,
                    warehouse,
                    approved_at
                )
                VALUES (?, ?, 'Approved', ?, ?)
            """, (
                request_id,
                quantity_to_allocate,
                record["warehouse"],
                approval_time
            ))

            remaining_needed -= quantity_to_allocate
            total_allocated += quantity_to_allocate

        new_status = (
            "Allocated" if remaining_needed == 0 else "Pending"
        )

        cursor.execute("""
            UPDATE requests
            SET status = ?
            WHERE id = ?
        """, (new_status, request_id))

        conn.commit()

        return {
            "allocated": total_allocated,
            "remaining": remaining_needed,
            "status": new_status
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# ==================================================
# DENY ALLOCATION
# ==================================================

def deny_request(request_id):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("BEGIN IMMEDIATE")

        request = cursor.execute("""
            SELECT id, status
            FROM requests
            WHERE id = ?
        """, (request_id,)).fetchone()

        if request is None:
            raise ValueError("Request not found.")

        if request["status"] != "Pending":
            raise ValueError("Only pending requests can be denied.")

        previous_allocation = cursor.execute("""
            SELECT COALESCE(SUM(quantity_allocated), 0)
                AS total_allocated
            FROM allocations
            WHERE request_id = ?
            AND status = 'Approved'
        """, (request_id,)).fetchone()

        if previous_allocation["total_allocated"] > 0:
            raise ValueError(
                "This request has an existing allocation. "
                "Resolve the partial allocation before denying it."
            )

        cursor.execute("""
            UPDATE requests
            SET status = 'Denied'
            WHERE id = ?
        """, (request_id,))

        conn.commit()

        return {
            "request_id": request_id,
            "status": "Denied"
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# ==================================================
# ALLOCATION HISTORY
# ==================================================

def get_allocations():
    conn = get_connection()

    try:
        return conn.execute("""
            SELECT
                a.id AS allocation_id,
                a.request_id,
                r.community_name,
                r.item_name,
                a.quantity_allocated,
                a.warehouse,
                a.status,
                a.approved_at

            FROM allocations a

            JOIN requests r
            ON a.request_id = r.id

            ORDER BY a.id DESC
        """).fetchall()

    finally:
        conn.close()
