import os
from tkinter import messagebox

import customtkinter as ctk
from PIL import Image

from database.db import fetch_items, add_item, update_item, update_quantity, delete_item
from ui.item_modal import ItemDetailsModal, ItemModal


class InventoryApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Legislator Inventory Management System")
        self.geometry("1120x760")
        self.minsize(960, 620)

        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        self.create_brand_header()
        self.create_controls()
        self.create_inventory_table()
        self.refresh_inventory()

    def create_brand_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(14, 4))

        logo_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "assets",
            "legislator-logo.png"
        )
        with Image.open(logo_path) as source:
            logo = source.copy()
        self.logo_image = ctk.CTkImage(logo, size=(76, 76))
        ctk.CTkLabel(header, image=self.logo_image, text="").pack(side="left", padx=(0, 14))

        title_frame = ctk.CTkFrame(header, fg_color="transparent")
        title_frame.pack(side="left", fill="y")
        ctk.CTkLabel(
            title_frame,
            text="Legislator Trucking Services",
            font=ctk.CTkFont(size=24, weight="bold"),
            anchor="w"
        ).pack(anchor="w", pady=(12, 0))
        ctk.CTkLabel(
            title_frame,
            text="Inventory Management",
            text_color="gray",
            anchor="w"
        ).pack(anchor="w")

    def create_controls(self):
        controls = ctk.CTkFrame(self)
        controls.pack(fill="x", padx=20, pady=(6, 10))

        self.search_entry = ctk.CTkEntry(
            controls,
            placeholder_text="Search name, part number, or description...",
            width=340
        )
        self.search_entry.pack(side="left", padx=10, pady=10)
        self.search_entry.bind("<KeyRelease>", self.on_search_key_release)

        ctk.CTkLabel(controls, text="Category:").pack(side="left", padx=(12, 5))
        self.filter_option = ctk.CTkOptionMenu(
            controls,
            values=["All", "Tools", "Car Parts", "Others"],
            command=self.on_filter_change
        )
        self.filter_option.pack(side="left", padx=5)

        ctk.CTkButton(
            controls,
            text="+ Add New Item",
            fg_color="green",
            hover_color="darkgreen",
            command=self.open_add_modal
        ).pack(side="right", padx=10, pady=8)

    def create_inventory_table(self):
        self.table_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.table_frame.pack(fill="both", expand=True, padx=20, pady=(0, 18))

        self.table_header = ctk.CTkFrame(self.table_frame)
        self.table_header.pack(fill="x", pady=(0, 2))
        headers = ["ITEM", "CATEGORY", "DESCRIPTION", "ON HAND", "ACTIONS"]
        weights = [3, 1, 3, 2, 2]
        for column, (label, weight) in enumerate(zip(headers, weights)):
            self.table_header.grid_columnconfigure(column, weight=weight, uniform="inventory")
            ctk.CTkLabel(
                self.table_header,
                text=label,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color="gray",
                anchor="w"
            ).grid(row=0, column=column, sticky="ew", padx=10, pady=10)

        self.scroll_frame = ctk.CTkScrollableFrame(self.table_frame)
        self.scroll_frame.pack(fill="both", expand=True)

    def refresh_inventory(self, selected_filter=None):
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        items = fetch_items(
            search_query=self.search_entry.get().strip(),
            type_filter=selected_filter if selected_filter is not None else self.filter_option.get()
        )

        if not items:
            ctk.CTkLabel(
                self.scroll_frame,
                text="No items found.",
                font=ctk.CTkFont(size=16),
                text_color="gray"
            ).pack(pady=30)
            return

        for item in items:
            self.create_item_row(item)

    def on_search_key_release(self, event):
        if event.widget is self.search_entry:
            self.refresh_inventory()

    def on_filter_change(self, selected_filter):
        self.refresh_inventory(selected_filter)

    def create_item_row(self, item):
        item_id, name, item_type, part_num, qty, desc, img_path = item[:7]
        weights = [3, 1, 3, 2, 2]

        row = ctk.CTkFrame(self.scroll_frame)
        row.pack(fill="x", pady=2, padx=2)
        for column, weight in enumerate(weights):
            row.grid_columnconfigure(column, weight=weight, uniform="inventory")

        item_cell = ctk.CTkFrame(row, fg_color="transparent")
        item_cell.grid(row=0, column=0, sticky="ew", padx=7, pady=6)
        thumbnail = self.load_thumbnail(img_path)
        if thumbnail:
            ctk.CTkLabel(item_cell, image=thumbnail, text="").pack(side="left", padx=(0, 8))
        else:
            ctk.CTkLabel(
                item_cell,
                text="No\nimage",
                width=52,
                height=48,
                text_color="gray"
            ).pack(side="left", padx=(0, 8))

        text_frame = ctk.CTkFrame(item_cell, fg_color="transparent")
        text_frame.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(
            text_frame,
            text=name,
            anchor="w",
            fg_color="transparent",
            hover_color=("gray85", "gray25"),
            text_color=("gray10", "gray90"),
            command=lambda data=item: self.open_details(data)
        ).pack(fill="x")
        ctk.CTkLabel(
            text_frame,
            text=f"Part #: {part_num}",
            text_color="gray",
            anchor="w"
        ).pack(fill="x", padx=10)

        ctk.CTkLabel(
            row,
            text=item_type,
            anchor="w",
            wraplength=100
        ).grid(row=0, column=1, sticky="ew", padx=10, pady=8)
        ctk.CTkLabel(
            row,
            text=desc or "N/A",
            anchor="w",
            justify="left",
            wraplength=250
        ).grid(row=0, column=2, sticky="ew", padx=10, pady=8)

        qty_cell = ctk.CTkFrame(row, fg_color="transparent")
        qty_cell.grid(row=0, column=3, sticky="ew", padx=5, pady=8)
        qty_cell.grid_columnconfigure(1, weight=1)
        ctk.CTkButton(
            qty_cell,
            text="-",
            width=30,
            fg_color="gray",
            command=lambda: self.adjust_qty(item_id, -1)
        ).grid(row=0, column=0, padx=2)
        ctk.CTkLabel(
            qty_cell,
            text=str(qty),
            font=ctk.CTkFont(size=14, weight="bold"),
            width=38
        ).grid(row=0, column=1, padx=3)
        ctk.CTkButton(
            qty_cell,
            text="+",
            width=30,
            fg_color="gray",
            command=lambda: self.adjust_qty(item_id, 1)
        ).grid(row=0, column=2, padx=2)

        actions = ctk.CTkFrame(row, fg_color="transparent")
        actions.grid(row=0, column=4, sticky="ew", padx=5, pady=8)
        ctk.CTkButton(
            actions,
            text="Edit",
            width=56,
            command=lambda data=item: self.open_edit_modal(data)
        ).pack(side="left", padx=2)
        ctk.CTkButton(
            actions,
            text="Delete",
            width=62,
            fg_color="red",
            hover_color="darkred",
            command=lambda: self.delete(item_id, name)
        ).pack(side="left", padx=2)

    def load_thumbnail(self, path):
        if path and os.path.exists(path):
            try:
                with Image.open(path) as source:
                    image = source.copy()
                return ctk.CTkImage(light_image=image, dark_image=image, size=(52, 48))
            except OSError:
                return None
        return None

    def adjust_qty(self, item_id, delta):
        update_quantity(item_id, delta)
        self.refresh_inventory()

    def open_details(self, item_data):
        ItemDetailsModal(self, item_data)

    def open_add_modal(self):
        ItemModal(self, title="Add New Item", on_save_callback=self.handle_add_save)

    def handle_add_save(
        self,
        name,
        item_type,
        part_number,
        quantity,
        description,
        image_paths
    ):
        success, msg = add_item(
            name,
            item_type,
            part_number,
            quantity,
            description,
            image_paths=image_paths
        )
        if not success:
            messagebox.showerror("Error", msg)
        else:
            self.refresh_inventory()
            if msg != "Item added successfully.":
                messagebox.showwarning("Picture Storage", msg)

    def open_edit_modal(self, item_data):
        ItemModal(self, title="Edit Item", item_data=item_data, on_save_callback=self.handle_edit_save)

    def handle_edit_save(
        self,
        item_id,
        name,
        item_type,
        part_number,
        quantity,
        description,
        image_paths
    ):
        success, msg = update_item(
            item_id,
            name,
            item_type,
            part_number,
            quantity,
            description,
            image_paths=image_paths
        )
        if not success:
            messagebox.showerror("Error", msg)
        else:
            self.refresh_inventory()
            if msg != "Item updated successfully.":
                messagebox.showwarning("Picture Storage", msg)

    def delete(self, item_id, name):
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{name}'?"):
            cleanup_errors = delete_item(item_id)
            self.refresh_inventory()
            if cleanup_errors:
                messagebox.showwarning(
                    "Picture Storage",
                    "The item was deleted, but some stored pictures could not be removed:\n\n"
                    + "\n".join(cleanup_errors)
                )
