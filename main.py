from database.db import init_db
from ui.app import InventoryApp

if __name__ == "__main__":
    # 1. Initialize SQLite Database Tables
    init_db()

    # 2. Launch Desktop GUI Application
    app = InventoryApp()
    app.mainloop()