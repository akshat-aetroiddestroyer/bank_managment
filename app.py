import json
import random
import string

import streamlit as st

DB_FILE = "data.json"


# --------------------------------------------------------------------------
# Backend (same data format as your original main.py / data.json)
# --------------------------------------------------------------------------
def load_data():
    try:
        with open(DB_FILE, "r") as fs:
            return json.load(fs)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_data(data):
    with open(DB_FILE, "w") as fs:
        json.dump(data, fs, indent=2)


def generate_account_no(data):
    existing = {u["accountNo."] for u in data}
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


def find_user(data, account_no, pin_text):
    """Return the matching user dict, or None."""
    account_no = account_no.strip()
    pin_text = pin_text.strip()
    if not account_no or not pin_text.isdigit():
        return None
    pin = int(pin_text)
    for u in data:
        if u["accountNo."] == account_no and u["pin"] == pin:
            return u
    return None


# --------------------------------------------------------------------------
# Page setup
# --------------------------------------------------------------------------
st.set_page_config(page_title="Bank Management System", page_icon="🏦", layout="centered")
st.title("🏦 Bank Management System")

# Keep data in session_state so edits persist across Streamlit reruns
if "data" not in st.session_state:
    st.session_state.data = load_data()
data = st.session_state.data

menu = st.sidebar.radio(
    "Menu",
    [
        "Create Account",
        "Deposit Money",
        "Withdraw Money",
        "Show Details",
        "Update Details",
        "Delete Account",
    ],
)
st.sidebar.divider()
st.sidebar.metric("Total accounts", len(data))


def credentials_inputs():
    acc = st.text_input("Account number")
    pin = st.text_input("4-digit PIN", type="password", max_chars=4)
    return acc, pin


# --------------------------------------------------------------------------
# 1. Create account
# --------------------------------------------------------------------------
if menu == "Create Account":
    st.subheader("Create a new account")
    with st.form("create_form", clear_on_submit=True):
        name = st.text_input("Name")
        age = st.number_input("Age", min_value=0, max_value=120, step=1, value=18)
        contact = st.text_input("Contact number")
        email = st.text_input("Email ID")
        pin = st.text_input("4-digit PIN", type="password", max_chars=4)
        submitted = st.form_submit_button("Create Account", type="primary")

    if submitted:
        name, contact, email, pin = name.strip(), contact.strip(), email.strip(), pin.strip()
        if not name or not email:
            st.error("Name and email are required.")
        elif not contact.isdigit():
            st.error("Contact must be a number.")
        elif age < 18:
            st.error("You must be at least 18 years old.")
        elif not pin.isdigit() or len(pin) != 4:
            st.error("PIN must be exactly 4 digits.")
        else:
            info = {
                "name": name,
                "age": int(age),
                "contact": int(contact),
                "email": email,
                "pin": int(pin),
                "accountNo.": generate_account_no(data),
                "balance": 0,
            }
            data.append(info)
            save_data(data)
            st.success("Bank account created successfully!")
            st.info("Save your account number — you need it to log in:")
            st.code(info["accountNo."], language=None)

# --------------------------------------------------------------------------
# 2. Deposit
# --------------------------------------------------------------------------
elif menu == "Deposit Money":
    st.subheader("Deposit money")
    with st.form("deposit_form", clear_on_submit=True):
        acc, pin = credentials_inputs()
        amount = st.number_input("Amount to deposit (max 10000)", min_value=0, step=100)
        submitted = st.form_submit_button("Deposit", type="primary")

    if submitted:
        user = find_user(data, acc, pin)
        if user is None:
            st.error("No such user exists.")
        elif amount <= 0:
            st.error("Enter an amount greater than 0.")
        elif amount > 10000:
            st.error("Sorry, too big an amount (max 10000 per deposit).")
        else:
            user["balance"] += int(amount)
            save_data(data)
            st.success("Money deposited successfully.")
            st.metric("New balance", user["balance"])

# --------------------------------------------------------------------------
# 3. Withdraw
# --------------------------------------------------------------------------
elif menu == "Withdraw Money":
    st.subheader("Withdraw money")
    with st.form("withdraw_form", clear_on_submit=True):
        acc, pin = credentials_inputs()
        amount = st.number_input("Amount to withdraw", min_value=0, step=100)
        submitted = st.form_submit_button("Withdraw", type="primary")

    if submitted:
        user = find_user(data, acc, pin)
        if user is None:
            st.error("No such user exists.")
        elif amount <= 0:
            st.error("Enter an amount greater than 0.")
        elif user["balance"] < amount:
            st.error("Insufficient funds.")
        else:
            user["balance"] -= int(amount)
            save_data(data)
            st.success("Money withdrawn successfully.")
            st.metric("New balance", user["balance"])

# --------------------------------------------------------------------------
# 4. Show details
# --------------------------------------------------------------------------
elif menu == "Show Details":
    st.subheader("Account details")
    with st.form("details_form"):
        acc, pin = credentials_inputs()
        submitted = st.form_submit_button("Show Details", type="primary")

    if submitted:
        user = find_user(data, acc, pin)
        if user is None:
            st.error("No such user exists.")
        else:
            st.metric("Balance", user["balance"])
            for key, value in user.items():
                if key == "balance":
                    continue
                shown = "••••" if key == "pin" else value
                st.write(f"**{key}** → {shown}")

# --------------------------------------------------------------------------
# 5. Update details
# --------------------------------------------------------------------------
elif menu == "Update Details":
    st.subheader("Update details")
    st.caption("Leave a field empty to keep it unchanged. Account number and balance cannot be changed.")
    with st.form("update_form", clear_on_submit=True):
        acc, pin = credentials_inputs()
        st.divider()
        new_name = st.text_input("New name")
        new_pin = st.text_input("New PIN", type="password", max_chars=4)
        new_age = st.text_input("New age")
        new_email = st.text_input("New email")
        new_contact = st.text_input("New contact")
        submitted = st.form_submit_button("Update Details", type="primary")

    if submitted:
        user = find_user(data, acc, pin)
        new_name, new_pin, new_age = new_name.strip(), new_pin.strip(), new_age.strip()
        new_email, new_contact = new_email.strip(), new_contact.strip()

        if user is None:
            st.error("No such user exists.")
        elif any(v and not v.isdigit() for v in (new_pin, new_age, new_contact)):
            st.error("PIN, age and contact must be numbers.")
        elif new_pin and len(new_pin) != 4:
            st.error("PIN must be exactly 4 digits.")
        elif new_age and int(new_age) < 18:
            st.error("Age must be at least 18.")
        else:
            if new_name:
                user["name"] = new_name
            if new_email:
                user["email"] = new_email
            if new_pin:
                user["pin"] = int(new_pin)
            if new_age:
                user["age"] = int(new_age)
            if new_contact:
                user["contact"] = int(new_contact)
            save_data(data)
            st.success("Details updated successfully.")

# --------------------------------------------------------------------------
# 6. Delete account
# --------------------------------------------------------------------------
elif menu == "Delete Account":
    st.subheader("Delete account")
    with st.form("delete_form", clear_on_submit=True):
        acc, pin = credentials_inputs()
        confirm = st.checkbox("I really want to delete my account")
        submitted = st.form_submit_button("Delete Account", type="primary")

    if submitted:
        user = find_user(data, acc, pin)
        if user is None:
            st.error("No such user exists.")
        elif not confirm:
            st.warning("Tick the confirmation box to delete your account.")
        else:
            data.remove(user)
            save_data(data)
            st.success("User deleted successfully.")