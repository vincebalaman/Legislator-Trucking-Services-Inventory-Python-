from tkinter import messagebox

from database.db import init_db
from ui.app import InventoryApp

if __name__ == "__main__":
    image_warnings = init_db()

    app = InventoryApp()
    if image_warnings:
        visible_warnings = image_warnings[:10]
        warning_text = (
            "Some existing pictures could not be copied into the app's image folder. "
            "Those items may still depend on their original files:\n\n"
            + "\n".join(f"- {warning}" for warning in visible_warnings)
        )
        if len(image_warnings) > len(visible_warnings):
            warning_text += f"\n- And {len(image_warnings) - len(visible_warnings)} more."
        messagebox.showwarning("Picture Migration", warning_text, parent=app)

    app.mainloop()