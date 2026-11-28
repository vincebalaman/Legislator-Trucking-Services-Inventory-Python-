import os
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image


class ItemModal(ctk.CTkToplevel):
    def __init__(self, parent, title="Add Item", item_data=None, on_save_callback=None):
        super().__init__(parent)
        self.title(title)
        self.geometry("500x760")
        self.minsize(460, 680)
        self.resizable(True, True)

        self.item_data = item_data
        self.on_save_callback = on_save_callback
        if item_data and len(item_data) > 7:
            self.image_paths = list(item_data[7])
        elif item_data and item_data[6]:
            self.image_paths = [item_data[6]]
        else:
            self.image_paths = []

        self.grab_set()

        ctk.CTkLabel(self, text=title, font=ctk.CTkFont(size=20, weight="bold")).pack(pady=(15, 5))

        form_frame = ctk.CTkScrollableFrame(self)
        form_frame.pack(fill="both", expand=True, padx=25, pady=5)

        ctk.CTkLabel(form_frame, text="Item Name:").pack(anchor="w")
        self.entry_name = ctk.CTkEntry(form_frame, placeholder_text="e.g. Torque Wrench")
        self.entry_name.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(form_frame, text="Type:").pack(anchor="w")
        self.combo_type = ctk.CTkOptionMenu(form_frame, values=["Tools", "Car Parts", "Others"])
        self.combo_type.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(form_frame, text="Part Number:").pack(anchor="w")
        self.entry_part_num = ctk.CTkEntry(form_frame, placeholder_text="e.g. TL-9902")
        self.entry_part_num.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(form_frame, text="Initial Quantity:").pack(anchor="w")
        self.entry_qty = ctk.CTkEntry(form_frame, placeholder_text="e.g. 10")
        self.entry_qty.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(form_frame, text="Description:").pack(anchor="w")
        self.entry_desc = ctk.CTkTextbox(form_frame, height=90)
        self.entry_desc.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(form_frame, text="Pictures:").pack(anchor="w")
        self.images_frame = ctk.CTkScrollableFrame(form_frame, height=110)
        self.images_frame.pack(fill="x", pady=(0, 8))
        ctk.CTkButton(
            form_frame,
            text="Add Pictures",
            command=self.browse_images
        ).pack(anchor="w", pady=(0, 12))

        if self.item_data:
            self.entry_name.insert(0, self.item_data[1])
            self.combo_type.set(self.item_data[2])
            self.entry_part_num.insert(0, self.item_data[3])
            self.entry_qty.insert(0, str(self.item_data[4]))
            self.entry_desc.insert("1.0", self.item_data[5] or "")

        self.refresh_image_list()

        ctk.CTkButton(
            self,
            text="Save Item",
            fg_color="green",
            hover_color="darkgreen",
            command=self.save
        ).pack(pady=(5, 15))

    def browse_images(self):
        file_paths = filedialog.askopenfilenames(
            filetypes=[("Image Files", "*.png *.jpg *.jpeg *.bmp *.webp")]
        )
        for file_path in file_paths:
            if file_path not in self.image_paths:
                self.image_paths.append(file_path)
        self.refresh_image_list()

    def refresh_image_list(self):
        for widget in self.images_frame.winfo_children():
            widget.destroy()

        if not self.image_paths:
            ctk.CTkLabel(self.images_frame, text="No pictures selected", text_color="gray").pack(
                anchor="w", padx=8, pady=6
            )
            return

        for image_path in self.image_paths:
            row = ctk.CTkFrame(self.images_frame, fg_color="transparent")
            row.pack(fill="x", padx=4, pady=2)
            ctk.CTkLabel(
                row,
                text=os.path.basename(image_path),
                anchor="w"
            ).pack(side="left", fill="x", expand=True, padx=5)
            ctk.CTkButton(
                row,
                text="Remove",
                width=70,
                fg_color="gray",
                command=lambda path=image_path: self.remove_image(path)
            ).pack(side="right", padx=4, pady=3)

    def remove_image(self, image_path):
        self.image_paths.remove(image_path)
        self.refresh_image_list()

    def save(self):
        name = self.entry_name.get().strip()
        item_type = self.combo_type.get()
        part_num = self.entry_part_num.get().strip()
        qty_str = self.entry_qty.get().strip()
        desc = self.entry_desc.get("1.0", "end").strip()

        if not name or not part_num or not qty_str:
            messagebox.showwarning("Validation Error", "Item Name, Part Number, and Quantity are required.")
            return

        try:
            qty = int(qty_str)
            if qty < 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Validation Error", "Quantity must be a non-negative whole number.")
            return

        if self.on_save_callback:
            callback_data = dict(
                name=name,
                item_type=item_type,
                part_number=part_num,
                quantity=qty,
                description=desc,
                image_paths=list(self.image_paths)
            )
            if self.item_data:
                callback_data["item_id"] = self.item_data[0]
            self.on_save_callback(**callback_data)
        self.destroy()


class ItemDetailsModal(ctk.CTkToplevel):
    def __init__(self, parent, item_data):
        super().__init__(parent)
        self.title(item_data[1])
        self.geometry("760x700")
        self.minsize(600, 560)

        self.item_data = item_data
        if len(item_data) > 7:
            self.image_paths = list(item_data[7])
        elif item_data[6]:
            self.image_paths = [item_data[6]]
        else:
            self.image_paths = []
        self.image_index = 0
        self.display_image = None

        self.grab_set()

        ctk.CTkLabel(
            self,
            text=item_data[1],
            font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", padx=24, pady=(20, 10))

        self.image_label = ctk.CTkLabel(self, text="")
        self.image_label.pack(fill="both", expand=True, padx=20, pady=5)

        gallery_controls = ctk.CTkFrame(self, fg_color="transparent")
        gallery_controls.pack(fill="x", padx=20, pady=5)
        self.previous_button = ctk.CTkButton(
            gallery_controls,
            text="Previous",
            width=100,
            command=lambda: self.show_image(self.image_index - 1)
        )
        self.previous_button.pack(side="left")
        self.image_counter = ctk.CTkLabel(gallery_controls, text="")
        self.image_counter.pack(side="left", expand=True)
        self.next_button = ctk.CTkButton(
            gallery_controls,
            text="Next",
            width=100,
            command=lambda: self.show_image(self.image_index + 1)
        )
        self.next_button.pack(side="right")

        details_frame = ctk.CTkFrame(self)
        details_frame.pack(fill="x", padx=24, pady=(8, 20))
        ctk.CTkLabel(
            details_frame,
            text=f"Category: {item_data[2]}     Part number: {item_data[3]}     Quantity: {item_data[4]}",
            anchor="w"
        ).pack(fill="x", padx=14, pady=(12, 6))
        ctk.CTkLabel(
            details_frame,
            text="Description",
            font=ctk.CTkFont(weight="bold"),
            anchor="w"
        ).pack(fill="x", padx=14, pady=(4, 2))
        ctk.CTkLabel(
            details_frame,
            text=item_data[5] or "No description provided.",
            anchor="w",
            justify="left",
            wraplength=680
        ).pack(fill="x", padx=14, pady=(0, 14))

        self.show_image(0)

    def show_image(self, index):
        if not self.image_paths:
            self.display_image = None
            self.image_label.configure(image=None, text="No pictures available")
            self.image_counter.configure(text="0 pictures")
            self.previous_button.configure(state="disabled")
            self.next_button.configure(state="disabled")
            return

        self.image_index = index % len(self.image_paths)
        image_path = self.image_paths[self.image_index]
        try:
            with Image.open(image_path) as source:
                image = source.copy()
            image.thumbnail((620, 400))
        except OSError:
            self.display_image = None
            self.image_label.configure(
                image=None,
                text=f"Unable to load picture:\n{os.path.basename(image_path)}"
            )
        else:
            self.display_image = ctk.CTkImage(
                light_image=image,
                dark_image=image,
                size=image.size
            )
            self.image_label.configure(image=self.display_image, text="")

        self.image_counter.configure(
            text=f"Picture {self.image_index + 1} of {len(self.image_paths)}"
        )
        button_state = "normal" if len(self.image_paths) > 1 else "disabled"
        self.previous_button.configure(state=button_state)
        self.next_button.configure(state=button_state)
