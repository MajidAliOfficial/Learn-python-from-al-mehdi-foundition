import flet as ft
import json
from datetime import datetime, date, time
from fpdf import FPDF
import matplotlib.pyplot as plt
import os

DATA_FILE = "finance_data_adv.json"

# ---------------- DATA HANDLING ----------------
def load_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def add_transaction(desc, t_type, amount, tx_date, category):
    data = load_data()
    if isinstance(tx_date, str):
        iso = tx_date
    elif isinstance(tx_date, date):
        iso = datetime.combine(tx_date, time.min).isoformat(sep=" ")
    else:
        iso = datetime.now().isoformat(sep=" ")
    entry = {
        "date": iso,
        "description": desc,
        "type": t_type,
        "amount": float(amount),
        "category": category
    }
    data.append(entry)
    save_data(data)

def get_summary():
    data = load_data()
    income = sum(i["amount"] for i in data if i["type"] == "income")
    expense = sum(i["amount"] for i in data if i["type"] == "expense")
    balance = income - expense
    return {"income": income, "expense": expense, "balance": balance, "count": len(data)}

# ---------------- PDF EXPORT ----------------
def generate_pdf(filename="finance_report.pdf"):
    data = load_data()
    summary = get_summary()

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Finance Report", ln=True, align="C")
    pdf.ln(5)

    pdf.set_font("Helvetica", size=12)
    pdf.cell(0, 7, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", ln=True)
    pdf.cell(0, 7, f"Total Income: {summary['income']}", ln=True)
    pdf.cell(0, 7, f"Total Expense: {summary['expense']}", ln=True)
    pdf.cell(0, 7, f"Remaining Balance: {summary['balance']}", ln=True)
    pdf.ln(6)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(40, 7, "Date", border=1)
    pdf.cell(60, 7, "Description", border=1)
    pdf.cell(30, 7, "Type", border=1)
    pdf.cell(30, 7, "Category", border=1)
    pdf.cell(30, 7, "Amount", border=1, ln=True)

    pdf.set_font("Helvetica", size=10)
    for item in sorted(data, key=lambda x: x["date"], reverse=True):
        pdf.cell(40, 7, item['date'][:19], border=1)
        pdf.cell(60, 7, item['description'][:30], border=1)
        pdf.cell(30, 7, item['type'], border=1)
        pdf.cell(30, 7, item['category'][:15], border=1)
        pdf.cell(30, 7, f"{item['amount']:.2f}", border=1, ln=True)

    pdf.output(filename)
    return filename

# ---------------- CHART EXPORT ----------------
def generate_chart(filename="chart.png"):
    data = load_data()
    income = sum(i["amount"] for i in data if i["type"] == "income")
    expense = sum(i["amount"] for i in data if i["type"] == "expense")

    labels = ["Income", "Expense"]
    values = [income, expense]

    plt.figure(figsize=(6,4))
    plt.bar(labels, values)
    plt.title("Income vs Expense")
    plt.ylabel("Amount")
    plt.tight_layout()
    plt.savefig(filename, dpi=150)
    plt.close()
    return filename

# ---------------- FLET UI ----------------
def main(page: ft.Page):
    page.title = "💰 Advanced Finance Tracker"
    page.window_width = 950
    page.window_height = 750
    page.bgcolor = ft.colors.BLACK
    page.theme_mode = ft.ThemeMode.DARK

    desc = ft.TextField(label="Description", width=300)
    amount = ft.TextField(label="Amount", width=130, keyboard_type=ft.KeyboardType.NUMBER)
    type_dd = ft.Dropdown(
        label="Type",
        width=130,
        options=[ft.dropdown.Option("income"), ft.dropdown.Option("expense")]
    )
    category = ft.TextField(label="Category (e.g. Rent, Food, Salary)", width=200)

    # ---- Date Picker setup (NEW FIX) ----
    date_picker = ft.DatePicker()
    date_field = ft.TextField(label="Date", width=140, read_only=True)
    def open_datepicker(e):
        date_picker.open = True
        page.update()
    def on_date_selected(e):
        if date_picker.value:
            date_field.value = date_picker.value.strftime("%Y-%m-%d")
            page.update()
    date_picker.on_change = on_date_selected
    date_btn = ft.IconButton(icon=ft.icons.CALENDAR_MONTH, tooltip="Pick Date", on_click=open_datepicker)

    status = ft.Text("", size=16, weight=ft.FontWeight.BOLD, color=ft.colors.CYAN_ACCENT_100)
    trans_list = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True)

    # ---------------- HANDLERS ----------------
    def refresh_view(e=None):
        s = get_summary()
        status.value = f"💵 Income: {s['income']:.2f}   💸 Expense: {s['expense']:.2f}   💰 Balance: {s['balance']:.2f}   🧾 Entries: {s['count']}"
        trans_list.controls.clear()
        for t in sorted(load_data(), key=lambda x: x["date"], reverse=True):
            color = ft.colors.GREEN_300 if t["type"] == "income" else ft.colors.RED_300
            item = ft.Container(
                content=ft.Text(
                    f"{t['date'][:19]} | {t['description']} | {t['category']} | {t['type']} | {t['amount']:.2f}",
                    color=color
                ),
                padding=6,
                bgcolor=ft.colors.with_opacity(0.05, ft.colors.WHITE),
                border_radius=8
            )
            trans_list.controls.append(item)
        page.update()

    def add_entry(e):
        if not desc.value or not amount.value or not type_dd.value:
            page.snack_bar = ft.SnackBar(ft.Text("⚠️ Fill all required fields"), bgcolor="#e74c3c")
            page.snack_bar.open = True
            page.update()
            return
        try:
            amt = float(amount.value)
        except ValueError:
            page.snack_bar = ft.SnackBar(ft.Text("Amount must be a number"), bgcolor="#e74c3c")
            page.snack_bar.open = True
            page.update()
            return

        tx_date = date_field.value or datetime.now().strftime("%Y-%m-%d")
        add_transaction(desc.value, type_dd.value, amt, tx_date, category.value or "-")

        for f in [desc, amount, category, date_field]:
            f.value = ""
        type_dd.value = None
        page.snack_bar = ft.SnackBar(ft.Text("✅ Transaction Added!"), bgcolor="#27ae60")
        page.snack_bar.open = True
        refresh_view()

    def export_pdf_click(e):
        fname = generate_pdf()
        page.snack_bar = ft.SnackBar(ft.Text(f"📄 PDF saved: {fname}"), bgcolor="#2980b9")
        page.snack_bar.open = True
        page.update()

    def export_chart_click(e):
        fname = generate_chart()
        page.snack_bar = ft.SnackBar(ft.Text(f"📊 Chart saved: {fname}"), bgcolor="#8e44ad")
        page.snack_bar.open = True
        page.update()
        try:
            if os.name == 'nt':
                os.startfile(fname)
        except:
            pass

    # ---------------- LAYOUT ----------------
    page.add(
        ft.Container(
            gradient=ft.LinearGradient(colors=["#0f2027", "#203a43", "#2c5364"]),
            padding=20,
            border_radius=12,
            content=ft.Column([
                ft.Text("💰 Advanced Finance Tracker", size=28, weight="bold", color=ft.colors.CYAN_ACCENT_100),
                ft.Row([desc, amount, type_dd], spacing=15),
                ft.Row([date_field, date_btn, category, ft.ElevatedButton("Add Entry", on_click=add_entry)], spacing=10),
                ft.Divider(),
                status,
                ft.Row([
                    ft.ElevatedButton("📄 Export PDF", on_click=export_pdf_click, bgcolor="#2980b9", color="white"),
                    ft.ElevatedButton("📊 Generate Chart", on_click=export_chart_click, bgcolor="#8e44ad", color="white"),
                    ft.ElevatedButton("🔄 Refresh", on_click=refresh_view, bgcolor="#f39c12", color="white")
                ], spacing=12),
                ft.Divider(),
                ft.Text("📜 Transactions", size=20, color=ft.colors.CYAN_ACCENT_100),
                trans_list
            ])
        ),
        date_picker  # must include picker so popup works
    )

    refresh_view()

if __name__ == "__main__":
    ft.app(target=main)
