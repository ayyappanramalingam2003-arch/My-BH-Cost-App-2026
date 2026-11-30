import os
import sqlite3
import calendar
import hashlib
from datetime import date

from kivy.app import App
from kivy.metrics import dp
from kivy.core.window import Window
from kivy.utils import get_color_from_hex
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.popup import Popup
from kivy.uix.progressbar import ProgressBar

BG = "#101114"
PANEL = "#20232A"
GOLD = "#E2B85B"
WHITE = "#FFFFFF"
GREEN = "#65D69A"
RED = "#FF7777"
MUTED = "#AAAAAA"
BLUE = "#6EA8FE"

Window.clearcolor = get_color_from_hex(BG)


class MyBHCost(App):

    def build(self):
        self.title = "My BH Cost"
        self.db = sqlite3.connect(
            os.path.join(self.user_data_dir, "mybhcost.db")
        )
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS expenses(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                category TEXT,
                note TEXT,
                amount REAL,
                currency TEXT,
                rate REAL,
                type TEXT
            )
        """)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS settings(
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)
        self.db.execute(
            "INSERT OR IGNORE INTO settings VALUES('rate','220')"
        )
        self.db.commit()

        self.rate = float(self.db.execute(
            "SELECT value FROM settings WHERE key='rate'"
        ).fetchone()[0])

        self.current_month = date.today().replace(day=1)
        self.root = BoxLayout(orientation="vertical")
        self.show_pin_screen()
        return self.root

    # ---------------- PIN SECURITY ----------------

    def hash_pin(self, pin):
        return hashlib.sha256(pin.encode("utf-8")).hexdigest()

    def get_pin(self):
        row = self.db.execute(
            "SELECT value FROM settings WHERE key='pin_hash'"
        ).fetchone()
        return row[0] if row else None

    def save_pin(self, pin):
        self.db.execute(
            "INSERT OR REPLACE INTO settings VALUES(?,?)",
            ("pin_hash", self.hash_pin(pin))
        )
        self.db.commit()

    def show_pin_screen(self):
        self.root.clear_widgets()
        box = BoxLayout(
            orientation="vertical", padding=dp(28), spacing=dp(15)
        )
        box.add_widget(Label())
        box.add_widget(self.lbl("🔐", 48, GOLD))
        box.add_widget(self.lbl("MY BH COST", 28, GOLD))
        box.add_widget(self.lbl("PERSONAL EXPENSE MANAGER", 11, MUTED))

        if self.get_pin() is None:
            box.add_widget(self.lbl("CREATE YOUR 6 DIGIT PIN", 16))
            pin1 = self.pin_input("Enter new 6 digit PIN")
            pin2 = self.pin_input("Confirm 6 digit PIN")
            box.add_widget(pin1)
            box.add_widget(pin2)

            def create_pin():
                p1, p2 = pin1.text.strip(), pin2.text.strip()
                if len(p1) != 6 or not p1.isdigit():
                    self.message("PIN must contain exactly 6 digits.")
                    return
                if p1 != p2:
                    self.message("PINs do not match.")
                    return
                self.save_pin(p1)
                self.show_home()

            box.add_widget(self.btn("CREATE PIN", create_pin))
        else:
            box.add_widget(self.lbl("WELCOME BACK!", 18))
            box.add_widget(self.lbl("ENTER YOUR 6 DIGIT PIN", 14, MUTED))
            pin = self.pin_input("******", 24)
            box.add_widget(pin)

            def unlock():
                entered = pin.text.strip()
                if len(entered) != 6:
                    self.message("Enter all 6 digits.")
                elif self.hash_pin(entered) == self.get_pin():
                    self.show_home()
                else:
                    pin.text = ""
                    self.message("Incorrect PIN. Try again.")

            box.add_widget(self.btn("UNLOCK", unlock))
            pin.bind(on_text_validate=lambda *_: unlock())

        box.add_widget(Label())
        box.add_widget(self.lbl("YOUR MONEY • YOUR PRIVACY", 11, MUTED))
        box.add_widget(Label())
        self.root.add_widget(box)

    def pin_input(self, hint, size=20):
        return TextInput(
            hint_text=hint, password=True, multiline=False,
            input_filter="int", size_hint_y=None, height=dp(52),
            halign="center", font_size=dp(size)
        )

    # ---------------- COMMON UI ----------------

    def lbl(self, text, size=14, color=WHITE, align="center"):
        return Label(
            text=str(text), font_size=dp(size),
            color=get_color_from_hex(color),
            halign=align, valign="middle"
        )

    def btn(self, text, func, color=GOLD, height=48, font_size=14):
        b = Button(
            text=text, size_hint_y=None, height=dp(height),
            background_normal="",
            background_color=get_color_from_hex(color),
            color=get_color_from_hex(BG),
            bold=True, font_size=dp(font_size)
        )
        b.bind(on_release=lambda *_: func())
        return b

    def bd(self, amount, currency, rate):
        return amount / rate if currency == "INR" else amount

    def month_text(self):
        return self.current_month.strftime("%B %Y").upper()

    def month_rows(self):
        prefix = self.current_month.strftime("%Y-%m")
        return self.db.execute("""
            SELECT id,date,category,note,amount,currency,rate,type
            FROM expenses WHERE date LIKE ?
            ORDER BY date DESC,id DESC
        """, (prefix + "%",)).fetchall()

    def month_totals(self):
        salary = income = expense = 0.0
        for r in self.month_rows():
            value = self.bd(r[4], r[5], r[6])
            if r[7] == "Salary":
                salary += value
            elif r[7] == "Income":
                income += value
            else:
                expense += value
        return salary, income, expense

    # ---------------- HOME PAGE ----------------

    def show_home(self):
        self.root.clear_widgets()
        home = BoxLayout(
            orientation="vertical", padding=dp(10), spacing=dp(7)
        )

        # Header
        header = BoxLayout(size_hint_y=None, height=dp(43))
        header.add_widget(self.lbl("MY BH COST", 22, GOLD))
        header.add_widget(self.lbl("OFFLINE  🔒", 11, GREEN))
        home.add_widget(header)

        # Month navigation
        month_bar = BoxLayout(
            size_hint_y=None, height=dp(43), spacing=dp(8)
        )
        month_bar.add_widget(self.btn("◀", lambda: self.change_month(-1),
                                      PANEL, 42, 16))
        month_bar.add_widget(self.lbl(self.month_text(), 16, GOLD))
        month_bar.add_widget(self.btn("▶", lambda: self.change_month(1),
                                      PANEL, 42, 16))
        home.add_widget(month_bar)

        salary, income, expense = self.month_totals()
        balance = salary + income - expense

        summary = BoxLayout(
            orientation="vertical", size_hint_y=None,
            height=dp(145), padding=dp(8), spacing=dp(4)
        )
        summary.add_widget(self.lbl("MONTHLY BALANCE", 12, MUTED))
        summary.add_widget(self.lbl(f"{balance:.3f} BD", 27, GREEN))
        summary.add_widget(self.lbl(
            f"Salary: {salary:.3f} BD   |   Income: {income:.3f} BD", 12
        ))
        summary.add_widget(self.lbl(
            f"Expenses: {expense:.3f} BD", 13, RED
        ))
        summary.add_widget(self.lbl(
            f"INR Value: Rs. {balance * self.rate:.2f}", 13, GOLD
        ))
        home.add_widget(summary)

        actions = GridLayout(
            cols=2, spacing=dp(7), size_hint_y=None, height=dp(104)
        )
        actions.add_widget(self.btn("+ ADD EXPENSE", self.add_expense))
        actions.add_widget(self.btn("+ ADD SALARY", self.add_salary))
        actions.add_widget(self.btn("+ OTHER INCOME", self.add_income))
        actions.add_widget(self.btn("EXCHANGE RATE", self.change_rate))
        home.add_widget(actions)

        # Recent transactions with Edit/Delete
        home.add_widget(self.lbl("TRANSACTIONS  •  EDIT / DELETE", 14, GOLD))
        scroll = ScrollView(do_scroll_x=False)
        listing = BoxLayout(
            orientation="vertical", size_hint_y=None, spacing=dp(6)
        )
        listing.bind(minimum_height=listing.setter("height"))
        rows = self.month_rows()

        if not rows:
            listing.add_widget(self.lbl(
                "No transactions this month", 13, MUTED
            ))
        else:
            for row in rows:
                listing.add_widget(self.transaction_row(row))

        scroll.add_widget(listing)
        home.add_widget(scroll)

        # Bottom actions
        footer = GridLayout(
            cols=2, spacing=dp(7), size_hint_y=None, height=dp(46)
        )
        footer.add_widget(self.btn("CATEGORY CHART", self.category_chart,
                                   BLUE, 46, 12))
        footer.add_widget(self.btn("MONTHLY EXCEL", self.excel,
                                   GOLD, 46, 12))
        home.add_widget(footer)

        self.root.add_widget(home)

    def transaction_row(self, row):
        # row: id,date,category,note,amount,currency,rate,type
        card = BoxLayout(
            orientation="vertical", size_hint_y=None,
            height=dp(86), padding=[dp(5), dp(3)], spacing=dp(2)
        )
        top = BoxLayout(size_hint_y=None, height=dp(27))
        title = row[2] + ("  •  " + row[3] if row[3] else "")
        top.add_widget(self.lbl(title, 12, WHITE, "left"))
        amount_color = RED if row[7] == "Expense" else GREEN
        top.add_widget(self.lbl(
            f"{row[4]:.3f} {row[5]}", 12, amount_color
        ))
        card.add_widget(top)

        bottom = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(5))
        bottom.add_widget(self.lbl(row[1], 10, MUTED, "left"))
        bottom.add_widget(self.btn(
            "EDIT", lambda rid=row[0]: self.edit_transaction(rid),
            BLUE, 32, 10
        ))
        bottom.add_widget(self.btn(
            "DELETE", lambda rid=row[0]: self.confirm_delete(rid),
            RED, 32, 10
        ))
        card.add_widget(bottom)
        return card

    def change_month(self, step):
        year, month = self.current_month.year, self.current_month.month + step
        if month < 1:
            month, year = 12, year - 1
        elif month > 12:
            month, year = 1, year + 1
        self.current_month = date(year, month, 1)
        self.show_home()

    # ---------------- ADD / EDIT TRANSACTIONS ----------------

    def add_expense(self):
        self.form("Expense")

    def add_salary(self):
        self.form("Salary")

    def add_income(self):
        self.form("Income")

    def edit_transaction(self, transaction_id):
        row = self.db.execute("""
            SELECT id,date,category,note,amount,currency,rate,type
            FROM expenses WHERE id=?
        """, (transaction_id,)).fetchone()
        if row:
            self.form(row[7], existing=row)

    def form(self, typ, existing=None):
        is_edit = existing is not None
        box = BoxLayout(
            orientation="vertical", padding=dp(10), spacing=dp(6)
        )

        if typ == "Expense":
            categories = [
                "Tea / Coffee", "Vegetables", "Food / Grocery",
                "Room Rent", "Transport", "Shopping", "Medical",
                "Mobile Recharge", "Clothing", "Personal", "Other"
            ]
        elif typ == "Salary":
            categories = ["Salary", "Bonus"]
        else:
            categories = ["Extra Income", "Refund", "Other Income"]

        old_date = date.fromisoformat(existing[1]) if is_edit else date.today()
        old_category = existing[2] if is_edit else categories[0]
        if old_category not in categories:
            categories.append(old_category)

        cat = Spinner(
            text=old_category, values=categories,
            size_hint_y=None, height=dp(42)
        )
        amount = TextInput(
            hint_text="Enter Amount",
            text=str(existing[4]) if is_edit else "",
            multiline=False, input_filter="float",
            size_hint_y=None, height=dp(42)
        )
        currency = Spinner(
            text=existing[5] if is_edit else "BD",
            values=["BD", "INR"],
            size_hint_y=None, height=dp(42)
        )
        note = TextInput(
            hint_text="Details (optional)",
            text=existing[3] if is_edit else "",
            multiline=False, size_hint_y=None, height=dp(42)
        )

        selected = {"date": old_date}
        date_label = self.lbl(old_date.strftime("%d-%m-%Y"), 13, GOLD)

        box.add_widget(self.lbl("CATEGORY", 11, MUTED))
        box.add_widget(cat)
        box.add_widget(self.lbl("AMOUNT", 11, MUTED))
        box.add_widget(amount)
        box.add_widget(self.lbl("CURRENCY", 11, MUTED))
        box.add_widget(currency)
        box.add_widget(self.lbl("DATE", 11, MUTED))
        box.add_widget(date_label)
        box.add_widget(self.btn(
            "📅 SELECT DATE",
            lambda: self.pick_date(selected, date_label), PANEL, 40, 12
        ))
        box.add_widget(note)

        pop = Popup(
            title=("EDIT " if is_edit else "ADD ") + typ.upper(),
            content=box, size_hint=(0.93, 0.88)
        )

        def save():
            try:
                value = float(amount.text)
                if value <= 0:
                    raise ValueError
            except:
                self.message("Please enter a valid amount.")
                return

            if is_edit:
                self.db.execute("""
                    UPDATE expenses
                    SET date=?,category=?,note=?,amount=?,currency=?,rate=?,type=?
                    WHERE id=?
                """, (
                    selected["date"].isoformat(), cat.text, note.text,
                    value, currency.text, self.rate, typ, existing[0]
                ))
            else:
                self.db.execute("""
                    INSERT INTO expenses
                    (date,category,note,amount,currency,rate,type)
                    VALUES(?,?,?,?,?,?,?)
                """, (
                    selected["date"].isoformat(), cat.text, note.text,
                    value, currency.text, self.rate, typ
                ))

            self.db.commit()
            pop.dismiss()
            self.show_home()

        box.add_widget(self.btn(
            "UPDATE" if is_edit else "SAVE", save, GREEN, 43
        ))
        box.add_widget(self.btn("CANCEL", pop.dismiss, PANEL, 38, 12))
        pop.open()

    def confirm_delete(self, transaction_id):
        box = BoxLayout(
            orientation="vertical", padding=dp(12), spacing=dp(10)
        )
        pop = Popup(
            title="DELETE TRANSACTION?",
            content=box, size_hint=(0.88, 0.35)
        )
        box.add_widget(self.lbl(
            "Are you sure? This transaction will be deleted.", 13
        ))

        def delete():
            self.db.execute(
                "DELETE FROM expenses WHERE id=?", (transaction_id,)
            )
            self.db.commit()
            pop.dismiss()
            self.show_home()

        buttons = GridLayout(
            cols=2, spacing=dp(8), size_hint_y=None, height=dp(44)
        )
        buttons.add_widget(self.btn("DELETE", delete, RED, 44, 12))
        buttons.add_widget(self.btn("CANCEL", pop.dismiss, PANEL, 44, 12))
        box.add_widget(buttons)
        pop.open()

    # ---------------- CALENDAR DATE PICKER ----------------

    def pick_date(self, selected, date_label):
        state = {
            "year": selected["date"].year,
            "month": selected["date"].month
        }
        box = BoxLayout(
            orientation="vertical", padding=dp(8), spacing=dp(6)
        )
        title = self.lbl("", 15, GOLD)
        grid = GridLayout(cols=7, spacing=dp(3))
        pop = Popup(
            title="SELECT DATE", content=box, size_hint=(0.95, 0.78)
        )

        def refresh():
            grid.clear_widgets()
            title.text = date(
                state["year"], state["month"], 1
            ).strftime("%B %Y")
            for day_name in ["M", "T", "W", "T", "F", "S", "S"]:
                grid.add_widget(self.lbl(day_name, 11, GOLD))
            for week in calendar.monthcalendar(
                state["year"], state["month"]
            ):
                for day in week:
                    if day == 0:
                        grid.add_widget(Label(text=""))
                    else:
                        b = Button(
                            text=str(day), background_normal="",
                            background_color=get_color_from_hex(PANEL),
                            color=get_color_from_hex(WHITE)
                        )

                        def choose(instance, d=day):
                            selected["date"] = date(
                                state["year"], state["month"], d
                            )
                            date_label.text = selected[
                                "date"
                            ].strftime("%d-%m-%Y")
                            pop.dismiss()

                        b.bind(on_release=choose)
                        grid.add_widget(b)

        def move(step):
            state["month"] += step
            if state["month"] < 1:
                state["month"], state["year"] = 12, state["year"] - 1
            elif state["month"] > 12:
                state["month"], state["year"] = 1, state["year"] + 1
            refresh()

        head = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(5))
        head.add_widget(self.btn("◀", lambda: move(-1), PANEL, 40, 12))
        head.add_widget(title)
        head.add_widget(self.btn("▶", lambda: move(1), PANEL, 40, 12))
        box.add_widget(head)
        box.add_widget(grid)

        def today():
            selected["date"] = date.today()
            date_label.text = date.today().strftime("%d-%m-%Y")
            pop.dismiss()

        box.add_widget(self.btn("TODAY", today, GOLD, 40, 12))
        refresh()
        pop.open()

    # ---------------- CATEGORY CHART ----------------

    def category_chart(self):
        rows = self.db.execute("""
            SELECT category,amount,currency,rate
            FROM expenses
            WHERE date LIKE ? AND type='Expense'
        """, (self.current_month.strftime("%Y-%m") + "%",)).fetchall()

        totals = {}
        for category, amount, currency, rate in rows:
            totals[category] = totals.get(category, 0.0) + self.bd(
                amount, currency, rate
            )

        box = BoxLayout(
            orientation="vertical", padding=dp(12), spacing=dp(8)
        )
        box.add_widget(self.lbl(
            "EXPENSE BY CATEGORY  •  " + self.month_text(), 13, GOLD
        ))

        if not totals:
            box.add_widget(self.lbl("No expense data for this month.", 13, MUTED))
        else:
            max_value = max(totals.values()) or 1
            for category, value in sorted(
                totals.items(), key=lambda item: item[1], reverse=True
            ):
                line = BoxLayout(
                    orientation="vertical", size_hint_y=None,
                    height=dp(54), spacing=dp(2)
                )
                heading = BoxLayout(size_hint_y=None, height=dp(22))
                heading.add_widget(self.lbl(category, 12, WHITE, "left"))
                heading.add_widget(self.lbl(f"{value:.3f} BD", 12, GOLD))
                line.add_widget(heading)
                bar = ProgressBar(
                    max=max_value, value=value,
                    size_hint_y=None, height=dp(14)
                )
                line.add_widget(bar)
                box.add_widget(line)

        pop = Popup(
            title="CATEGORY CHART", content=box, size_hint=(0.92, 0.82)
        )
        box.add_widget(self.btn("CLOSE", pop.dismiss, PANEL, 42, 12))
        pop.open()

    # ---------------- EXCHANGE RATE ----------------

    def change_rate(self):
        box = BoxLayout(
            orientation="vertical", padding=dp(12), spacing=dp(10)
        )
        field = TextInput(
            text=str(self.rate), multiline=False, input_filter="float",
            size_hint_y=None, height=dp(45)
        )
        box.add_widget(self.lbl("1 BD = How many INR?"))
        box.add_widget(field)
        pop = Popup(
            title="EXCHANGE RATE", content=box, size_hint=(0.9, 0.4)
        )

        def save():
            try:
                rate = float(field.text)
                if rate <= 0:
                    raise ValueError
                self.rate = rate
                self.db.execute(
                    "UPDATE settings SET value=? WHERE key='rate'",
                    (str(rate),)
                )
                self.db.commit()
                pop.dismiss()
                self.show_home()
            except:
                self.message("Invalid exchange rate.")

        box.add_widget(self.btn("SAVE RATE", save))
        pop.open()

    # ---------------- MONTHLY REPORT ----------------

    def report(self):
        salary, income, expense = self.month_totals()
        balance = salary + income - expense
        rows = self.db.execute("""
            SELECT category,amount,currency,rate
            FROM expenses
            WHERE date LIKE ? AND type='Expense'
        """, (self.current_month.strftime("%Y-%m") + "%",)).fetchall()

        totals = {}
        for category, amount, currency, rate in rows:
            totals[category] = totals.get(category, 0.0) + self.bd(
                amount, currency, rate
            )

        box = BoxLayout(
            orientation="vertical", padding=dp(12), spacing=dp(7)
        )
        box.add_widget(self.lbl(self.month_text(), 16, GOLD))
        box.add_widget(self.lbl(f"Salary: {salary:.3f} BD", 13, GREEN))
        box.add_widget(self.lbl(f"Other income: {income:.3f} BD", 13, GREEN))
        box.add_widget(self.lbl(f"Expenses: {expense:.3f} BD", 13, RED))
        box.add_widget(self.lbl(f"Balance: {balance:.3f} BD", 16, GOLD))
        box.add_widget(self.lbl("CATEGORY BREAKDOWN", 13, GOLD))

        scroll = ScrollView()
        listing = BoxLayout(
            orientation="vertical", size_hint_y=None, spacing=dp(5)
        )
        listing.bind(minimum_height=listing.setter("height"))
        if not totals:
            listing.add_widget(self.lbl("No expenses this month", 12, MUTED))
        for category, value in sorted(
            totals.items(), key=lambda item: item[1], reverse=True
        ):
            listing.add_widget(self.lbl(
                f"{category}: {value:.3f} BD", 12, WHITE, "left"
            ))
        scroll.add_widget(listing)
        box.add_widget(scroll)

        pop = Popup(
            title="MONTHLY REPORT", content=box, size_hint=(0.92, 0.85)
        )
        box.add_widget(self.btn("CLOSE", pop.dismiss, PANEL, 42, 12))
        pop.open()

    # ---------------- BEAUTIFUL MONTHLY EXCEL ----------------

    def excel(self):
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.chart import BarChart, Reference
            from openpyxl.utils import get_column_letter

            month_key = self.current_month.strftime("%Y-%m")
            month_label = self.current_month.strftime("%B %Y")
            records = self.db.execute("""
                SELECT date,category,note,amount,currency,rate,type
                FROM expenses WHERE date LIKE ?
                ORDER BY date,id
            """, (month_key + "%",)).fetchall()

            wb = Workbook()
            ws = wb.active
            ws.title = "Monthly Summary"

            dark_fill = PatternFill("solid", fgColor="17191F")
            gold_fill = PatternFill("solid", fgColor="E2B85B")
            green_fill = PatternFill("solid", fgColor="DDF5E8")
            red_fill = PatternFill("solid", fgColor="FCE2E2")
            white_font = Font(color="FFFFFF", bold=True)
            gold_font = Font(color="E2B85B", bold=True)
            thin_gray = Side(style="thin", color="D9D9D9")

            salary, income, expense = self.month_totals()
            balance = salary + income - expense

            ws.merge_cells("A1:D1")
            ws["A1"] = "MY BH COST  |  MONTHLY FINANCIAL REPORT"
            ws["A1"].fill = dark_fill
            ws["A1"].font = Font(color="E2B85B", bold=True, size=16)
            ws["A1"].alignment = Alignment(horizontal="center")
            ws.row_dimensions[1].height = 30

            ws.merge_cells("A2:D2")
            ws["A2"] = month_label
            ws["A2"].font = Font(bold=True, size=13, color="333333")
            ws["A2"].alignment = Alignment(horizontal="center")

            summary_rows = [
                ("Salary (BD)", salary),
                ("Other Income (BD)", income),
                ("Total Expenses (BD)", expense),
                ("Remaining Balance (BD)", balance),
                ("INR Equivalent", balance * self.rate),
            ]
            ws.append([])
            ws.append(["SUMMARY", "AMOUNT"])
            for cell in ws[4][:2]:
                cell.fill = gold_fill
                cell.font = Font(bold=True, color="17191F")
            for item in summary_rows:
                ws.append(list(item))
                row_no = ws.max_row
                ws.cell(row_no, 2).number_format = '#,##0.000'
                ws.cell(row_no, 1).font = Font(bold=True)
                ws.cell(row_no, 2).fill = (
                    green_fill if "Balance" in item[0] else PatternFill()
                )

            category_start = ws.max_row + 2
            ws.cell(category_start, 1, "EXPENSE CATEGORY")
            ws.cell(category_start, 2, "TOTAL (BD)")
            for cell in ws[category_start][:2]:
                cell.fill = gold_fill
                cell.font = Font(bold=True, color="17191F")

            category_totals = {}
            for rec in records:
                if rec[6] == "Expense":
                    category_totals[rec[1]] = category_totals.get(rec[1], 0) + self.bd(
                        rec[3], rec[4], rec[5]
                    )

            for category, value in sorted(
                category_totals.items(), key=lambda item: item[1], reverse=True
            ):
                ws.append([category, value])
                ws.cell(ws.max_row, 2).number_format = '#,##0.000'

            if category_totals:
                chart = BarChart()
                chart.type = "bar"
                chart.style = 10
                chart.title = "Expenses by Category"
                chart.y_axis.title = "Category"
                chart.x_axis.title = "Amount (BD)"
                data = Reference(
                    ws, min_col=2, min_row=category_start,
                    max_row=category_start + len(category_totals)
                )
                cats = Reference(
                    ws, min_col=1, min_row=category_start + 1,
                    max_row=category_start + len(category_totals)
                )
                chart.add_data(data, titles_from_data=True)
                chart.set_categories(cats)
                chart.height = 7
                chart.width = 13
                ws.add_chart(chart, "D4")

            for col, width in {"A": 28, "B": 18, "C": 28, "D": 18}.items():
                ws.column_dimensions[col].width = width
            ws.freeze_panes = "A5"

            # Detailed transactions sheet
            detail = wb.create_sheet("Transactions")
            detail.merge_cells("A1:G1")
            detail["A1"] = "MY BH COST  |  TRANSACTION DETAILS"
            detail["A1"].fill = dark_fill
            detail["A1"].font = Font(color="E2B85B", bold=True, size=15)
            detail["A1"].alignment = Alignment(horizontal="center")
            detail.row_dimensions[1].height = 28

            headers = [
                "Date", "Category", "Details", "Amount",
                "Currency", "Exchange Rate", "Type"
            ]
            detail.append(headers)
            for cell in detail[2]:
                cell.fill = gold_fill
                cell.font = Font(bold=True, color="17191F")
                cell.alignment = Alignment(horizontal="center")

            for rec in records:
                detail.append(list(rec))
                row_no = detail.max_row
                detail.cell(row_no, 4).number_format = '#,##0.000'
                detail.cell(row_no, 6).number_format = '#,##0.00'
                fill = red_fill if rec[6] == "Expense" else green_fill
                for cell in detail[row_no]:
                    cell.fill = fill
                    cell.border = Border(bottom=thin_gray)

            widths = [15, 22, 30, 15, 13, 17, 16]
            for index, width in enumerate(widths, start=1):
                detail.column_dimensions[get_column_letter(index)].width = width
            detail.freeze_panes = "A3"
            detail.auto_filter.ref = f"A2:G{max(2, detail.max_row)}"

            # Save monthly Excel reports in their own folder
            folder = "/storage/emulated/0/Download/MY BH COST"
            os.makedirs(folder, exist_ok=True)
            filename = "My_BH_Cost_" + month_key + ".xlsx"
            path = os.path.join(folder, filename)
            wb.save(path)
            self.message("Monthly Excel report saved:\n" + path)

        except Exception as e:
            self.message("Excel Error:\n" + str(e) +
                         "\nCheck that openpyxl is installed.")

    # ---------------- MESSAGE ----------------

    def message(self, text):
        box = BoxLayout(
            orientation="vertical", padding=dp(12), spacing=dp(10)
        )
        pop = Popup(
            title="MY BH COST", content=box, size_hint=(0.9, 0.4)
        )
        box.add_widget(self.lbl(text, 12))
        box.add_widget(self.btn("OK", pop.dismiss))
        pop.open()


if __name__ == "__main__":
    MyBHCost().run()
