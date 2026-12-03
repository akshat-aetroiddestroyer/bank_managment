import json
import random
import string
import tkinter as tk
from tkinter import ttk, messagebox

DB_FILE = "data.json"


# --------------------------------------------------------------------------
# Backend (same data format as your original main.py, so data.json still works)
# --------------------------------------------------------------------------
class BankBackend:
    def __init__(self, path=DB_FILE):
        self.path = path
        self.data = []
        self.load()

    def load(self):
        try:
            with open(self.path, "r") as fs:
                self.data = json.load(fs)
        except (FileNotFoundError, json.JSONDecodeError):
            self.data = []

    def save(self):
        with open(self.path, "w") as fs:
            json.dump(self.data, fs, indent=2)

    def generate_account_no(self):
        existing = {u["accountNo."] for u in self.data}
        while True:
            chars = (
                random.choices(string.digits, k=3)
                + random.choices(string.ascii_letters, k=2)
                + random.choices("!@#$%^&*()", k=2)
            )
            random.shuffle(chars)
            acc = "".join(chars)
            if acc not in existing:
                return acc

    def find(self, account_no, pin):
        for u in self.data:
            if u["accountNo."] == account_no and u["pin"] == pin:
                return u
        return None


# --------------------------------------------------------------------------
# GUI
# --------------------------------------------------------------------------
class BankApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Bank Management System")
        self.geometry("520x520")
        self.minsize(480, 480)
        self.bank = BankBackend()

        style = ttk.Style(self)
        style.configure("Title.TLabel", font=("Segoe UI", 16, "bold"))
        style.configure("TButton", padding=6)

        ttk.Label(self, text="🏦 Bank Management System", style="Title.TLabel").pack(pady=(12, 6))

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=10, pady=10)

        self.build_create(nb)
        self.build_deposit(nb)
        self.build_withdraw(nb)
        self.build_details(nb)
        self.build_update(nb)
        self.build_delete(nb)

    # ---------- helpers ----------
    def make_form(self, parent, fields, button_text, command):
        """fields: list of (key, label, is_password). Returns dict key -> Entry."""
        frame = ttk.Frame(parent, padding=20)
        frame.columnconfigure(1, weight=1)
        entries = {}
        for r, (key, label, secret) in enumerate(fields):
            ttk.Label(frame, text=label).grid(row=r, column=0, sticky="w", pady=5, padx=(0, 10))
            e = ttk.Entry(frame, show="*" if secret else "")
            e.grid(row=r, column=1, sticky="ew", pady=5)
            entries[key] = e
        ttk.Button(frame, text=button_text, command=command).grid(
            row=len(fields), column=0, columnspan=2, pady=15
        )
        return frame, entries

    @staticmethod
    def clear(entries):
        for e in entries.values():
            e.delete(0, tk.END)

    @staticmethod
    def parse_pin(text):
        text = text.strip()
        if not text.isdigit():
            return None
        return int(text)

    def login(self, entries):
        """Validate account no + pin from a form. Returns user dict or None."""
        acc = entries["acc"].get().strip()
        pin = self.parse_pin(entries["pin"].get())
        if not acc or pin is None:
            messagebox.showerror("Error", "Enter a valid account number and numeric PIN.")
            return None
        user = self.bank.find(acc, pin)
        if user is None:
            messagebox.showerror("Error", "No such user exists.")
        return user

    # ---------- Create account ----------
    def build_create(self, nb):
        fields = [
            ("name", "Name", False),
            ("age", "Age", False),
            ("contact", "Contact", False),
            ("email", "Email ID", False),
            ("pin", "4-digit PIN", True),
        ]
        frame, self.c = self.make_form(nb, fields, "Create Account", self.create_account)
        nb.add(frame, text="Create")

    def create_account(self):
        c = self.c
        name = c["name"].get().strip()
        email = c["email"].get().strip()
        age_s, contact_s, pin_s = (c["age"].get().strip(), c["contact"].get().strip(),
                                   c["pin"].get().strip())

        if not name or not email:
            return messagebox.showerror("Error", "Name and email are required.")
        if not (age_s.isdigit() and contact_s.isdigit() and pin_s.isdigit()):
            return messagebox.showerror("Error", "Age, contact and PIN must be numbers.")
        if int(age_s) < 18:
            return messagebox.showerror("Error", "You must be at least 18 years old.")
        if len(pin_s) != 4:
            return messagebox.showerror("Error", "PIN must be exactly 4 digits.")

        info = {
            "name": name,
            "age": int(age_s),
            "contact": int(contact_s),
            "email": email,
            "pin": int(pin_s),
            "accountNo.": self.bank.generate_account_no(),
            "balance": 0,
        }
        self.bank.data.append(info)
        self.bank.save()

        # Copy account number to clipboard for convenience
        self.clipboard_clear()
        self.clipboard_append(info["accountNo."])

        messagebox.showinfo(
            "Success",
            f"Bank account created successfully!\n\nAccount No.: {info['accountNo.']}\n"
            "(Copied to clipboard — keep it safe, you need it to log in.)",
        )
        self.clear(c)

    # ---------- Deposit ----------
    def build_deposit(self, nb):
        fields = [("acc", "Account Number", False), ("pin", "PIN", True),
                  ("amount", "Amount to deposit", False)]
        frame, self.d = self.make_form(nb, fields, "Deposit", self.deposit)
        nb.add(frame, text="Deposit")

    def deposit(self):
        user = self.login(self.d)
        if not user:
            return
        amt = self.d["amount"].get().strip()
        if not amt.isdigit() or int(amt) <= 0:
            return messagebox.showerror("Error", "Enter a valid positive amount.")
        amt = int(amt)
        if amt > 10000:
            return messagebox.showerror("Error", "Sorry, too big an amount (max 10000 per deposit).")
        user["balance"] += amt
        self.bank.save()
        messagebox.showinfo("Success", f"Money deposited successfully.\nNew balance: {user['balance']}")
        self.clear(self.d)

    # ---------- Withdraw ----------
    def build_withdraw(self, nb):
        fields = [("acc", "Account Number", False), ("pin", "PIN", True),
                  ("amount", "Amount to withdraw", False)]
        frame, self.w = self.make_form(nb, fields, "Withdraw", self.withdraw)
        nb.add(frame, text="Withdraw")

    def withdraw(self):
        user = self.login(self.w)
        if not user:
            return
        amt = self.w["amount"].get().strip()
        if not amt.isdigit() or int(amt) <= 0:
            return messagebox.showerror("Error", "Enter a valid positive amount.")
        amt = int(amt)
        if user["balance"] < amt:
            return messagebox.showerror("Error", "Insufficient funds.")
        user["balance"] -= amt
        self.bank.save()
        messagebox.showinfo("Success", f"Money withdrawn successfully.\nNew balance: {user['balance']}")
        self.clear(self.w)

    # ---------- Show details ----------
    def build_details(self, nb):
        fields = [("acc", "Account Number", False), ("pin", "PIN", True)]
        frame, self.s = self.make_form(nb, fields, "Show Details", self.show_details)
        self.details_box = tk.Text(frame, height=9, width=40, state="disabled",
                                   relief="solid", borderwidth=1)
        self.details_box.grid(row=len(fields) + 1, column=0, columnspan=2, sticky="nsew")
        nb.add(frame, text="Details")

    def show_details(self):
        user = self.login(self.s)
        if not user:
            return
        self.details_box.config(state="normal")
        self.details_box.delete("1.0", tk.END)
        for k, v in user.items():
            shown = "****" if k == "pin" else v
            self.details_box.insert(tk.END, f"{k} -> {shown}\n")
        self.details_box.config(state="disabled")

    # ---------- Update details ----------
    def build_update(self, nb):
        fields = [
            ("acc", "Account Number", False),
            ("pin", "Current PIN", True),
            ("name", "New name", False),
            ("new_pin", "New PIN", True),
            ("age", "New age", False),
            ("email", "New email", False),
            ("contact", "New contact", False),
        ]
        frame, self.u = self.make_form(nb, fields, "Update Details", self.update_details)
        ttk.Label(
            frame,
            text="Leave a field empty to keep it unchanged.\nAccount number and balance cannot be changed.",
            foreground="gray",
        ).grid(row=len(fields) + 1, column=0, columnspan=2)
        nb.add(frame, text="Update")

    def update_details(self):
        user = self.login(self.u)
        if not user:
            return
        u = self.u
        name = u["name"].get().strip()
        email = u["email"].get().strip()
        new_pin = u["new_pin"].get().strip()
        age = u["age"].get().strip()
        contact = u["contact"].get().strip()

        for label, val in (("PIN", new_pin), ("Age", age), ("Contact", contact)):
            if val and not val.isdigit():
                return messagebox.showerror("Error", f"{label} must be a number.")
        if new_pin and len(new_pin) != 4:
            return messagebox.showerror("Error", "PIN must be exactly 4 digits.")
        if age and int(age) < 18:
            return messagebox.showerror("Error", "Age must be at least 18.")

        if name:
            user["name"] = name
        if email:
            user["email"] = email
        if new_pin:
            user["pin"] = int(new_pin)
        if age:
            user["age"] = int(age)
        if contact:
            user["contact"] = int(contact)

        self.bank.save()
        messagebox.showinfo("Success", "Details updated successfully.")
        self.clear(u)

    # ---------- Delete ----------
    def build_delete(self, nb):
        fields = [("acc", "Account Number", False), ("pin", "PIN", True)]
        frame, self.x = self.make_form(nb, fields, "Delete Account", self.delete_user)
        nb.add(frame, text="Delete")

    def delete_user(self):
        user = self.login(self.x)
        if not user:
            return
        if messagebox.askyesno("Confirm", "Do you really want to delete your account?"):
            self.bank.data.remove(user)
            self.bank.save()
            messagebox.showinfo("Success", "User deleted successfully.")
            self.clear(self.x)


if __name__ == "__main__":
    BankApp().mainloop()
