import customtkinter as ctk
from tkinter import filedialog, messagebox
import os

class ItemModal(ctk.CTkToplevel):
    def __init__(self, parent, title="Add Item", item_data=None, on_save_callback=None):
        super().__init__(parent)
        self.title(title)
        self.geometry("450x580")
        self.resizable(False, False)
        
        self.item_data = item_data  # tuple: (id, name, type, part_number, quantity, description, image_path)
        self.on_save_callback = on_save_callback
        self.image_path = item_data[6] if item_data and len(item_data) > 6 else ""

        self.grab_set()  # Make window modal

        # Title
        ctk.CTkLabel(self, text=title, font=ctk.CTkFont(size=20, weight="bold")).pack(pady=15)

        # Form Fields Frame
        form_frame = ctk.CTkFrame(self, fg_color="transparent")
        form_frame.pack(fill="both", expand=True, padx=25)

        # Name
        ctk.CTkLabel(form_frame, text="Item Name:").pack(anchor="w")
        self.entry_name = ctk.CTkEntry(form_frame, placeholder_text="e.g. Torque Wrench")
        self.entry_name.pack(fill="x", pady=(0, 10))

        # Type Dropdown
        ctk.CTkLabel(form_frame, text="Type:").pack(anchor="w")
        self.combo_type = ctk.CTkOptionMenu(form_frame, values=["Tools", "Car Parts", "Others"])
        self.combo_type.pack(fill="x", pady=(0, 10))

        # Part Number
        ctk.CTkLabel(form_frame, text="Part Number:").pack(anchor="w")
        self.entry_part_num = ctk.CTkEntry(form_frame, placeholder_text="e.g. TL-9902")
        self.entry_part_num.pack(fill="x", pady=(0, 10))

        # Quantity
        ctk.CTkLabel(form_frame, text="Initial Quantity:").pack(anchor="w")
        self.entry_qty = ctk.CTkEntry(form_frame, placeholder_text="e.g. 10")
        self.entry_qty.pack(fill="x", pady=(0, 10))

        # Description
        ctk.CTkLabel(form_frame, text="Description:").pack(anchor="w")
        self.entry_desc = ctk.CTkEntry(form_frame, placeholder_text="Brief description...")
        self.entry_desc.pack(fill="x", pady=(0, 10))

        # Picture Selection Button
        img_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        img_frame.pack(fill="x", pady=(5, 15))
        
        self.btn_img = ctk.CTkButton(img_frame, text="Browse Picture", command=self.browse_image)
        self.btn_img.pack(side="left")
        
        self.lbl_img_path = ctk.CTkLabel(img_frame, text=os.path.basename(self.image_path) if self.image_path else "No file selected", text_color="gray")
        self.lbl_img_path.pack(side="left", padx=10)

        # Pre-fill data if Editing
        if self.item_data:
            self.entry_name.insert(0, self.item_data[1])
            self.combo_type.set(self.item_data[2])
            self.entry_part_num.insert(0, self.item_data[3])
            self.entry_qty.insert(0, str(self.item_data[4]))
            self.entry_desc.insert(0, self.item_data[5] or "")

        # Action Buttons
        btn_save = ctk.CTkButton(self, text="Save Item", fg_color="green", hover_color="darkgreen", command=self.save)
        btn_save.pack(pady=15)

    def browse_image(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Image Files", "*.png *.jpg *.jpeg *.bmp *.webp")]
        )
        if file_path:
            self.image_path = file_path
            self.lbl_img_path.configure(text=os.path.basename(file_path))

    def save(self):
        name = self.entry_name.get().strip()
        item_type = self.combo_type.get()
        part_num = self.entry_part_num.get().strip()
        qty_str = self.entry_qty.get().strip()
        desc = self.entry_desc.get().strip()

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
            self.on_save_callback(
                item_id=self.item_data[0] if self.item_data else None,
                name=name,
                item_type=item_type,
                part_number=part_num,
                quantity=qty,
                description=desc,
                image_path=self.image_path
            )
        self.destroy()