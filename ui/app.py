import customtkinter as ctk
from PIL import Image
import os
from database.db import fetch_items, add_item, update_item, update_quantity, delete_item
from ui.item_modal import ItemModal
from tkinter import messagebox

class InventoryApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Legislator Inventory Management System")
        self.geometry("1000x680")
        self.minsize(900, 600)

        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        # Top Control Bar (Search, Filter, Add Button)
        self.top_bar = ctk.CTkFrame(self)
        self.top_bar.pack(fill="x", padx=20, pady=(20, 10))

        # Search Engine Entry
        self.search_entry = ctk.CTkEntry(self.top_bar, placeholder_text="Search by Name, Part #, or Description...", width=320)
        self.search_entry.pack(side="left", padx=10, pady=10)
        self.search_entry.bind("<KeyRelease>", lambda event: self.refresh_inventory())

        # Filter Options
        ctk.CTkLabel(self.top_bar, text="Filter:").pack(side="left", padx=(15, 5))
        self.filter_option = ctk.CTkOptionMenu(
            self.top_bar, 
            values=["All", "Tools", "Car Parts", "Others"], 
            command=lambda val: self.refresh_inventory()
        )
        self.filter_option.pack(side="left", padx=5)

        # Add Item Button
        self.add_btn = ctk.CTkButton(
            self.top_bar, 
            text="+ Add New Item", 
            fg_color="green", 
            hover_color="darkgreen",
            command=self.open_add_modal
        )
        self.add_btn.pack(side="right", padx=10)

        # Scrollable Frame for List of Items
        self.scroll_frame = ctk.CTkScrollableFrame(self, label_text="Inventory Items")
        self.scroll_frame.pack(fill="both", expand=True, padx=20, pady=10)

        self.refresh_inventory()

    def refresh_inventory(self):
        # Clear existing items
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        search_query = self.search_entry.get().strip()
        selected_filter = self.filter_option.get()

        items = fetch_items(search_query=search_query, type_filter=selected_filter)

        if not items:
            ctk.CTkLabel(self.scroll_frame, text="No items found.", font=ctk.CTkFont(size=16), text_color="gray").pack(pady=30)
            return

        for item in items:
            self.create_item_row(item)

    def create_item_row(self, item):
        # item: (id, name, type, part_number, quantity, description, image_path)
        item_id, name, item_type, part_num, qty, desc, img_path = item

        card = ctk.CTkFrame(self.scroll_frame)
        card.pack(fill="x", pady=5, padx=5)

        # 1. Image Thumbnail Field
        img_widget = self.load_thumbnail(img_path)
        lbl_img = ctk.CTkLabel(card, image=img_widget, text="") if img_widget else ctk.CTkLabel(card, text="[No Image]", width=60, text_color="gray")
        lbl_img.pack(side="left", padx=10, pady=10)

        # 2. Main Details (Name, Part Number, Type, Description)
        details_frame = ctk.CTkFrame(card, fg_color="transparent")
        details_frame.pack(side="left", fill="both", expand=True, padx=10, pady=10)

        title_text = f"{name} ({part_num})"
        ctk.CTkLabel(details_frame, text=title_text, font=ctk.CTkFont(size=16, weight="bold"), anchor="w").pack(fill="x")
        
        sub_text = f"Type: {item_type} | Description: {desc if desc else 'N/A'}"
        ctk.CTkLabel(details_frame, text=sub_text, font=ctk.CTkFont(size=12), text_color="gray", anchor="w").pack(fill="x")

        # 3. Quantity Controls (+ / - buttons)
        qty_frame = ctk.CTkFrame(card, fg_color="transparent")
        qty_frame.pack(side="right", padx=15)

        btn_minus = ctk.CTkButton(qty_frame, text="-", width=30, fg_color="gray", command=lambda: self.adjust_qty(item_id, -1))
        btn_minus.pack(side="left", padx=2)

        lbl_qty = ctk.CTkLabel(qty_frame, text=f"Qty: {qty}", font=ctk.CTkFont(size=14, weight="bold"), width=70)
        lbl_qty.pack(side="left", padx=5)

        btn_plus = ctk.CTkButton(qty_frame, text="+", width=30, fg_color="gray", command=lambda: self.adjust_qty(item_id, 1))
        btn_plus.pack(side="left", padx=2)

        # 4. Actions (Edit & Delete Buttons)
        actions_frame = ctk.CTkFrame(card, fg_color="transparent")
        actions_frame.pack(side="right", padx=10)

        btn_edit = ctk.CTkButton(actions_frame, text="Edit", width=60, command=lambda data=item: self.open_edit_modal(data))
        btn_edit.pack(side="left", padx=3)

        btn_del = ctk.CTkButton(actions_frame, text="Delete", width=60, fg_color="red", hover_color="darkred", command=lambda: self.delete(item_id, name))
        btn_del.pack(side="left", padx=3)

    def load_thumbnail(self, path):
        if path and os.path.exists(path):
            try:
                pil_img = Image.open(path)
                return ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(60, 60))
            except Exception:
                return None
        return None

    def adjust_qty(self, item_id, delta):
        update_quantity(item_id, delta)
        self.refresh_inventory()

    def open_add_modal(self):
        ItemModal(self, title="Add New Item", on_save_callback=self.handle_add_save)

    def handle_add_save(self, item_id, name, item_type, part_number, quantity, description, image_path):
        success, msg = add_item(name, item_type, part_number, quantity, description, image_path)
        if not success:
            messagebox.showerror("Error", msg)
        else:
            self.refresh_inventory()

    def open_edit_modal(self, item_data):
        ItemModal(self, title="Edit Item", item_data=item_data, on_save_callback=self.handle_edit_save)

    def handle_edit_save(self, item_id, name, item_type, part_number, quantity, description, image_path):
        success, msg = update_item(item_id, name, item_type, part_number, quantity, description, image_path)
        if not success:
            messagebox.showerror("Error", msg)
        else:
            self.refresh_inventory()

    def delete(self, item_id, name):
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{name}'?"):
            delete_item(item_id)
            self.refresh_inventory()