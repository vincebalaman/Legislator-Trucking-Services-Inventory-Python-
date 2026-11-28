import shutil
import sqlite3
import uuid
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent.parent
DB_NAME = str(PROJECT_DIR / "inventory.db")


def _database_directory():
    return Path(DB_NAME).expanduser().resolve().parent


def _image_storage_directory():
    return _database_directory() / "inventory_images"


def _resolve_image_path(image_path):
    path = Path(image_path).expanduser()
    if not path.is_absolute():
        path = _database_directory() / path
    return path.resolve()


def _is_within(path, directory):
    try:
        path.resolve().relative_to(directory.resolve())
        return True
    except ValueError:
        return False


def _to_stored_image_path(path):
    return path.resolve().relative_to(_database_directory()).as_posix()


def _store_item_images(item_id, image_paths, created_files):
    item_directory = _image_storage_directory() / str(item_id)
    stored_paths = []

    for image_path in image_paths:
        source = _resolve_image_path(image_path)
        if not source.is_file():
            raise FileNotFoundError(f"Picture file does not exist: {source}")

        if _is_within(source, item_directory):
            stored_path = source
        else:
            item_directory.mkdir(parents=True, exist_ok=True)
            stored_path = item_directory / f"{uuid.uuid4().hex}{source.suffix.lower()}"
            shutil.copy2(source, stored_path)
            created_files.append(stored_path)

        stored_paths.append(_to_stored_image_path(stored_path))

    return stored_paths


def _discard_created_files(paths):
    errors = []
    for path in paths:
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        except OSError as error:
            errors.append(f"{path.name}: {error}")
    return errors


def _cleanup_unreferenced_images(conn, image_paths):
    cursor = conn.cursor()
    storage_directory = _image_storage_directory()
    errors = []

    for image_path in set(image_paths):
        cursor.execute("SELECT 1 FROM item_images WHERE image_path = ? LIMIT 1", (image_path,))
        if cursor.fetchone():
            continue

        stored_file = _resolve_image_path(image_path)
        if not _is_within(stored_file, storage_directory):
            continue
        try:
            stored_file.unlink()
        except FileNotFoundError:
            continue
        except OSError as error:
            errors.append(f"{stored_file.name}: {error}")

    return errors


def _migrate_existing_image_paths(cursor, created_files):
    cursor.execute("SELECT id, item_id, image_path FROM item_images ORDER BY item_id, position, id")
    image_rows = cursor.fetchall()
    items_with_image_rows = {item_id for _, item_id, _ in image_rows}
    migrated_paths = {}
    source_cache = {}
    warnings = []

    for image_id, item_id, image_path in image_rows:
        cache_key = (item_id, image_path)
        if cache_key in source_cache:
            stored_path = source_cache[cache_key]
        else:
            try:
                stored_path = _store_item_images(item_id, [image_path], created_files)[0]
            except OSError as error:
                warnings.append(str(error))
                continue
            source_cache[cache_key] = stored_path

        cursor.execute(
            "UPDATE item_images SET image_path = ? WHERE id = ?",
            (stored_path, image_id)
        )
        migrated_paths.setdefault(item_id, []).append(stored_path)

    cursor.execute("SELECT id, image_path FROM inventory")
    for item_id, legacy_path in cursor.fetchall():
        paths = migrated_paths.get(item_id)
        if item_id in items_with_image_rows and not paths:
            continue
        if not paths and legacy_path:
            try:
                paths = _store_item_images(item_id, [legacy_path], created_files)
            except OSError as error:
                warnings.append(str(error))
                continue
            cursor.execute(
                "INSERT INTO item_images (item_id, image_path, position) VALUES (?, ?, 0)",
                (item_id, paths[0])
            )
        cursor.execute(
            "UPDATE inventory SET image_path = ? WHERE id = ?",
            (paths[0] if paths else None, item_id)
        )

    return warnings


def get_connection():
    conn = sqlite3.connect(DB_NAME, timeout=5.0)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    created_files = []
    try:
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
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS item_images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER NOT NULL REFERENCES inventory(id) ON DELETE CASCADE,
                image_path TEXT NOT NULL,
                position INTEGER NOT NULL DEFAULT 0
            )
        """)
        cursor.execute("""
            INSERT INTO item_images (item_id, image_path, position)
            SELECT inventory.id, inventory.image_path, 0
            FROM inventory
            WHERE inventory.image_path IS NOT NULL
              AND inventory.image_path <> ''
              AND NOT EXISTS (
                  SELECT 1 FROM item_images
                  WHERE item_images.item_id = inventory.id
              )
        """)
        warnings = _migrate_existing_image_paths(cursor, created_files)
        conn.commit()
        return warnings
    except (OSError, sqlite3.Error):
        conn.rollback()
        cleanup_errors = _discard_created_files(created_files)
        if cleanup_errors:
            raise OSError("Could not remove copied pictures after database migration failed: " + "; ".join(cleanup_errors))
        raise
    finally:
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

    image_paths_by_item = {}
    if rows:
        item_ids = [row[0] for row in rows]
        placeholders = ",".join("?" for _ in item_ids)
        cursor.execute(
            f"""
                SELECT item_id, image_path
                FROM item_images
                WHERE item_id IN ({placeholders})
                ORDER BY position, id
            """,
            item_ids
        )
        for item_id, image_path in cursor.fetchall():
            image_paths_by_item.setdefault(item_id, []).append(image_path)

    conn.close()
    result = []
    for row in rows:
        image_paths = image_paths_by_item.get(row[0], [])
        if not image_paths and row[6]:
            image_paths = [row[6]]
        resolved_paths = [_resolve_image_path(path).as_posix() for path in image_paths]
        first_image = resolved_paths[0] if resolved_paths else ""
        result.append((*row[:6], first_image, resolved_paths))
    return result


def _normalize_image_paths(image_path, image_paths):
    paths = image_paths if image_paths is not None else ([image_path] if image_path else [])
    return list(dict.fromkeys(path for path in paths if path))


def _save_item_images(cursor, item_id, image_paths):
    cursor.execute("DELETE FROM item_images WHERE item_id = ?", (item_id,))
    cursor.executemany(
        "INSERT INTO item_images (item_id, image_path, position) VALUES (?, ?, ?)",
        [(item_id, path, position) for position, path in enumerate(image_paths)]
    )


def _image_error_message(action, error, cleanup_errors):
    message = f"Could not {action} picture: {error}"
    if cleanup_errors:
        message += "\nCould not remove copied files: " + "; ".join(cleanup_errors)
    return message


def add_item(name, item_type, part_number, quantity, description, image_path="", image_paths=None):
    conn = get_connection()
    cursor = conn.cursor()
    created_files = []
    try:
        paths = _normalize_image_paths(image_path, image_paths)
        cursor.execute("""
            INSERT INTO inventory (name, type, part_number, quantity, description, image_path)
            VALUES (?, ?, ?, ?, ?, NULL)
        """, (name, item_type, part_number, quantity, description))
        item_id = cursor.lastrowid
        stored_paths = _store_item_images(item_id, paths, created_files)
        _save_item_images(cursor, item_id, stored_paths)
        cursor.execute(
            "UPDATE inventory SET image_path = ? WHERE id = ?",
            (stored_paths[0] if stored_paths else None, item_id)
        )
        conn.commit()
        return True, "Item added successfully."
    except sqlite3.IntegrityError:
        conn.rollback()
        _discard_created_files(created_files)
        return False, "Part Number must be unique!"
    except OSError as error:
        conn.rollback()
        cleanup_errors = _discard_created_files(created_files)
        return False, _image_error_message("copy", error, cleanup_errors)
    finally:
        conn.close()


def update_item(item_id, name, item_type, part_number, quantity, description, image_path="", image_paths=None):
    conn = get_connection()
    cursor = conn.cursor()
    created_files = []
    try:
        paths = _normalize_image_paths(image_path, image_paths)
        cursor.execute("SELECT image_path FROM item_images WHERE item_id = ?", (item_id,))
        old_paths = [row[0] for row in cursor.fetchall()]
        cursor.execute("""
            UPDATE inventory
            SET name = ?, type = ?, part_number = ?, quantity = ?, description = ?
            WHERE id = ?
        """, (name, item_type, part_number, quantity, description, item_id))
        if cursor.rowcount == 0:
            conn.rollback()
            return False, "Item could not be found."

        stored_paths = _store_item_images(item_id, paths, created_files)
        _save_item_images(cursor, item_id, stored_paths)
        cursor.execute(
            "UPDATE inventory SET image_path = ? WHERE id = ?",
            (stored_paths[0] if stored_paths else None, item_id)
        )
        conn.commit()
        cleanup_errors = _cleanup_unreferenced_images(conn, old_paths)
        if cleanup_errors:
            return True, "Item updated, but old pictures could not be removed: " + "; ".join(cleanup_errors)
        return True, "Item updated successfully."
    except sqlite3.IntegrityError:
        conn.rollback()
        cleanup_errors = _discard_created_files(created_files)
        message = "Part Number must be unique!"
        if cleanup_errors:
            message += "\nCould not remove copied files: " + "; ".join(cleanup_errors)
        return False, message
    except OSError as error:
        conn.rollback()
        cleanup_errors = _discard_created_files(created_files)
        return False, _image_error_message("copy", error, cleanup_errors)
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
    cursor.execute("SELECT image_path FROM item_images WHERE item_id = ?", (item_id,))
    old_paths = [row[0] for row in cursor.fetchall()]
    cursor.execute("DELETE FROM inventory WHERE id = ?", (item_id,))
    conn.commit()
    errors = _cleanup_unreferenced_images(conn, old_paths)
    conn.close()
    return errors
