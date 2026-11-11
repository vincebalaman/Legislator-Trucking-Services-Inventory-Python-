import sqlite3
import os

DB_NAME = "inventory.db"

def get_connection():
    return sqlite3.connect(DB_NAME)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            part_number TEXT UNIQUE NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 0,
            description TEXT,
            image_path TEXT
        )
    """)
    conn.commit()
    conn.close()

def fetch_items(search_query="", type_filter="All"):
    conn = get_connection()
    cursor = conn.cursor()
    
    query = "SELECT id, name, type, part_number, quantity, description, image_path FROM inventory WHERE 1=1"
    params = []

    if type_filter and type_filter != "All":
        query += " AND type = ?"
        params.append(type_filter)

    if search_query:
        query += " AND (name LIKE ? OR part_number LIKE ? OR description LIKE ?)"
        wildcard_search = f"%{search_query}%"
        params.extend([wildcard_search, wildcard_search, wildcard_search])

    query += " ORDER BY id DESC"
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return rows

def add_item(name, item_type, part_number, quantity, description, image_path):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO inventory (name, type, part_number, quantity, description, image_path)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, item_type, part_number, quantity, description, image_path))
        conn.commit()
        return True, "Item added successfully."
    except sqlite3.IntegrityError:
        return False, "Part Number must be unique!"
    finally:
        conn.close()

def update_item(item_id, name, item_type, part_number, quantity, description, image_path):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE inventory
            SET name = ?, type = ?, part_number = ?, quantity = ?, description = ?, image_path = ?
            WHERE id = ?
        """, (name, item_type, part_number, quantity, description, image_path, item_id))
        conn.commit()
        return True, "Item updated successfully."
    except sqlite3.IntegrityError:
        return False, "Part Number must be unique!"
    finally:
        conn.close()

def update_quantity(item_id, delta):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE inventory SET quantity = MAX(0, quantity + ?) WHERE id = ?", (delta, item_id))
    conn.commit()
    conn.close()

def delete_item(item_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM inventory WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()