import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from pathlib import Path

DB_FILE = Path(__file__).with_name("shopease.db")


class ShopEaseApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ShopEase - Shop Management System")
        self.root.geometry("1100x720")
        self.root.minsize(900, 600)
        self.conn = sqlite3.connect(DB_FILE)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.create_tables()
        self.cart = []
        self.build_ui()
        self.refresh_all()

    def create_tables(self):
        cur = self.conn.cursor()
        cur.execute("""CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE COLLATE NOCASE,
            price REAL NOT NULL CHECK(price > 0),
            stock INTEGER NOT NULL CHECK(stock >= 0))""")
        cur.execute("""CREATE TABLE IF NOT EXISTS customers(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT UNIQUE)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS bills(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_no TEXT NOT NULL UNIQUE,
            customer_id INTEGER,
            customer_name TEXT NOT NULL,
            phone TEXT,
            total REAL NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(customer_id) REFERENCES customers(id))""")
        cur.execute("""CREATE TABLE IF NOT EXISTS bill_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY(bill_id) REFERENCES bills(id) ON DELETE CASCADE)""")
        self.conn.commit()

    def build_ui(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Title.TLabel", font=("Arial", 20, "bold"), foreground="#514bd8")
        style.configure("Treeview", rowheight=27, font=("Arial", 10))
        style.configure("Treeview.Heading", font=("Arial", 10, "bold"))

        header = ttk.Frame(self.root, padding=(16, 12))
        header.pack(fill="x")
        ttk.Label(header, text="ShopEase", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="  Shop Management System", font=("Arial", 11)).pack(side="left", pady=(7, 0))

        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        self.dashboard_tab = ttk.Frame(self.tabs, padding=14)
        self.products_tab = ttk.Frame(self.tabs, padding=14)
        self.billing_tab = ttk.Frame(self.tabs, padding=14)
        self.history_tab = ttk.Frame(self.tabs, padding=14)
        self.customers_tab = ttk.Frame(self.tabs, padding=14)
        self.reports_tab = ttk.Frame(self.tabs, padding=14)

        for tab, title in [
            (self.dashboard_tab, "Dashboard"), (self.products_tab, "Products"),
            (self.billing_tab, "Billing"), (self.history_tab, "Bill History"),
            (self.customers_tab, "Customers"), (self.reports_tab, "Reports")
        ]:
            self.tabs.add(tab, text=title)

        self.build_dashboard()
        self.build_products()
        self.build_billing()
        self.build_history()
        self.build_customers()
        self.build_reports()

    def make_tree(self, parent, columns, headings, widths=None):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, pady=8)
        tree = ttk.Treeview(frame, columns=columns, show="headings")
        for i, (col, heading) in enumerate(zip(columns, headings)):
            tree.heading(col, text=heading)
            tree.column(col, width=(widths[i] if widths else 130), anchor="w")
        ybar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        xbar = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=ybar.set, xscrollcommand=xbar.set)
        tree.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        xbar.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        return tree

    def build_dashboard(self):
        ttk.Label(self.dashboard_tab, text="Shop Overview", style="Title.TLabel").pack(anchor="w", pady=(0, 15))
        cards = ttk.Frame(self.dashboard_tab)
        cards.pack(fill="x")
        self.stat_vars = {}
        for key, label in [("products", "Total Products"), ("stock", "Items in Stock"),
                           ("bills", "Total Bills"), ("sales", "Total Sales")]:
            box = ttk.LabelFrame(cards, text=label, padding=18)
            box.pack(side="left", fill="x", expand=True, padx=5)
            var = tk.StringVar(value="0")
            self.stat_vars[key] = var
            ttk.Label(box, textvariable=var, font=("Arial", 18, "bold"), foreground="#514bd8").pack()
        ttk.Label(self.dashboard_tab, text="Low Stock Alerts (5 or fewer)", font=("Arial", 12, "bold")).pack(anchor="w", pady=(24, 5))
        self.low_tree = self.make_tree(self.dashboard_tab, ("name", "stock"), ("Product", "Stock"), (350, 120))
        ttk.Label(self.dashboard_tab, text="Recent Bills", font=("Arial", 12, "bold")).pack(anchor="w", pady=(14, 5))
        self.recent_tree = self.make_tree(self.dashboard_tab, ("bill", "customer", "date", "total"),
                                          ("Bill No.", "Customer", "Date", "Total"), (150, 220, 220, 120))

    def build_products(self):
        ttk.Label(self.products_tab, text="Product Inventory", style="Title.TLabel").pack(anchor="w", pady=(0, 12))
        form = ttk.LabelFrame(self.products_tab, text="Add / Update Product", padding=12)
        form.pack(fill="x")
        self.p_name = tk.StringVar()
        self.p_price = tk.StringVar()
        self.p_stock = tk.StringVar()
        for col, (label, var) in enumerate([("Product Name", self.p_name), ("Price (₹)", self.p_price), ("Stock Quantity", self.p_stock)]):
            ttk.Label(form, text=label).grid(row=0, column=col, sticky="w", padx=5)
            ttk.Entry(form, textvariable=var, width=27).grid(row=1, column=col, sticky="ew", padx=5, pady=5)
        ttk.Button(form, text="Save Product", command=self.add_product).grid(row=1, column=3, padx=8)
        ttk.Button(form, text="Delete Selected", command=self.delete_product).grid(row=1, column=4, padx=5)
        form.columnconfigure(0, weight=1)
        self.product_tree = self.make_tree(self.products_tab, ("id", "name", "price", "stock", "status"),
                                           ("ID", "Product", "Price", "Stock", "Status"), (60, 300, 130, 100, 140))

    def build_billing(self):
        ttk.Label(self.billing_tab, text="Customer Billing", style="Title.TLabel").pack(anchor="w", pady=(0, 12))
        customer = ttk.LabelFrame(self.billing_tab, text="Customer Details", padding=10)
        customer.pack(fill="x")
        self.customer_name = tk.StringVar()
        self.customer_phone = tk.StringVar()
        ttk.Label(customer, text="Customer Name").grid(row=0, column=0, sticky="w")
        ttk.Entry(customer, textvariable=self.customer_name, width=35).grid(row=1, column=0, padx=(0, 12), pady=4)
        ttk.Label(customer, text="Mobile Number").grid(row=0, column=1, sticky="w")
        ttk.Entry(customer, textvariable=self.customer_phone, width=25).grid(row=1, column=1, pady=4)
        add = ttk.LabelFrame(self.billing_tab, text="Add Item", padding=10)
        add.pack(fill="x", pady=10)
        self.bill_product = tk.StringVar()
        self.bill_qty = tk.StringVar(value="1")
        ttk.Label(add, text="Product").grid(row=0, column=0, sticky="w")
        self.product_combo = ttk.Combobox(add, textvariable=self.bill_product, state="readonly", width=45)
        self.product_combo.grid(row=1, column=0, padx=(0, 12), pady=4)
        ttk.Label(add, text="Quantity").grid(row=0, column=1, sticky="w")
        ttk.Entry(add, textvariable=self.bill_qty, width=10).grid(row=1, column=1, padx=(0, 12), pady=4)
        ttk.Button(add, text="Add to Bill", command=self.add_to_cart).grid(row=1, column=2)
        self.cart_tree = self.make_tree(self.billing_tab, ("name", "price", "qty", "amount"),
                                        ("Product", "Price", "Quantity", "Amount"), (330, 130, 120, 140))
        bottom = ttk.Frame(self.billing_tab)
        bottom.pack(fill="x")
        self.cart_total_var = tk.StringVar(value="Total: ₹0.00")
        ttk.Label(bottom, textvariable=self.cart_total_var, font=("Arial", 16, "bold")).pack(side="left")
        ttk.Button(bottom, text="Remove Selected", command=self.remove_cart_item).pack(side="right", padx=5)
        ttk.Button(bottom, text="Clear Cart", command=self.clear_cart).pack(side="right", padx=5)
        ttk.Button(bottom, text="Complete Sale & Save Bill", command=self.complete_sale).pack(side="right", padx=5)

    def build_history(self):
        top = ttk.Frame(self.history_tab)
        top.pack(fill="x")
        ttk.Label(top, text="Bill History", style="Title.TLabel").pack(side="left")
        ttk.Button(top, text="View / Print Selected", command=self.view_selected_bill).pack(side="right")
        self.history_tree = self.make_tree(self.history_tab, ("id", "bill", "date", "customer", "phone", "total"),
                                           ("ID", "Bill No.", "Date & Time", "Customer", "Phone", "Total"),
                                           (50, 130, 180, 180, 130, 110))

    def build_customers(self):
        ttk.Label(self.customers_tab, text="Customer Directory", style="Title.TLabel").pack(anchor="w", pady=(0, 12))
        self.customer_tree = self.make_tree(self.customers_tab, ("name", "phone", "visits", "spent"),
                                            ("Customer", "Mobile", "Total Visits", "Total Spent"),
                                            (250, 180, 130, 150))

    def build_reports(self):
        ttk.Label(self.reports_tab, text="Sales Reports", style="Title.TLabel").pack(anchor="w", pady=(0, 12))
        self.report_text = tk.Text(self.reports_tab, height=16, font=("Arial", 12), wrap="word")
        self.report_text.pack(fill="both", expand=True)
        self.report_text.configure(state="disabled")

    def add_product(self):
        name = self.p_name.get().strip()
        try:
            price = float(self.p_price.get())
            stock = int(self.p_stock.get())
            if not name or price <= 0 or stock < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid details", "Enter a product name, a price greater than 0 and stock of 0 or more.")
            return
        cur = self.conn.cursor()
        existing = cur.execute("SELECT id FROM products WHERE name=?", (name,)).fetchone()
        if existing:
            cur.execute("UPDATE products SET price=?, stock=stock+? WHERE id=?", (price, stock, existing[0]))
        else:
            cur.execute("INSERT INTO products(name,price,stock) VALUES(?,?,?)", (name, price, stock))
        self.conn.commit()
        self.p_name.set(""); self.p_price.set(""); self.p_stock.set("")
        self.refresh_all()
        messagebox.showinfo("Saved", "Product saved successfully.")

    def delete_product(self):
        selected = self.product_tree.selection()
        if not selected:
            messagebox.showwarning("Select product", "Please select a product to delete.")
            return
        product_id = int(self.product_tree.item(selected[0], "values")[0])
        if messagebox.askyesno("Confirm", "Delete selected product?"):
            self.conn.execute("DELETE FROM products WHERE id=?", (product_id,))
            self.conn.commit()
            self.refresh_all()

    def add_to_cart(self):
        selected = self.product_combo.get()
        if not selected:
            messagebox.showwarning("Select product", "Please select a product.")
            return
        try:
            qty = int(self.bill_qty.get())
            if qty < 1: raise ValueError
        except ValueError:
            messagebox.showerror("Invalid quantity", "Quantity must be a whole number greater than 0.")
            return
        product_id = int(selected.split(" | ")[0])
        product = self.conn.execute("SELECT id,name,price,stock FROM products WHERE id=?", (product_id,)).fetchone()
        existing_qty = sum(x["qty"] for x in self.cart if x["id"] == product_id)
        if qty + existing_qty > product[3]:
            messagebox.showerror("Insufficient stock", f"Only {product[3] - existing_qty} more item(s) available.")
            return
        line = next((x for x in self.cart if x["id"] == product_id), None)
        if line:
            line["qty"] += qty
        else:
            self.cart.append({"id": product[0], "name": product[1], "price": product[2], "qty": qty})
        self.refresh_cart()

    def refresh_cart(self):
        for item in self.cart_tree.get_children():
            self.cart_tree.delete(item)
        total = 0
        for line in self.cart:
            amount = line["price"] * line["qty"]
            total += amount
            self.cart_tree.insert("", "end", values=(line["name"], f"₹{line['price']:.2f}", line["qty"], f"₹{amount:.2f}"))
        self.cart_total_var.set(f"Total: ₹{total:.2f}")

    def remove_cart_item(self):
        selected = self.cart_tree.selection()
        if not selected:
            return
        name = self.cart_tree.item(selected[0], "values")[0]
        self.cart = [x for x in self.cart if x["name"] != name]
        self.refresh_cart()

    def clear_cart(self):
        self.cart.clear()
        self.refresh_cart()

    def complete_sale(self):
        if not self.cart:
            messagebox.showwarning("Empty bill", "Add at least one product to the bill.")
            return
        name = self.customer_name.get().strip() or "Walk-in Customer"
        phone = self.customer_phone.get().strip()
        if phone and (not phone.isdigit() or len(phone) != 10):
            messagebox.showerror("Invalid mobile", "Enter a valid 10-digit mobile number, or leave it blank.")
            return
        total = sum(x["price"] * x["qty"] for x in self.cart)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        bill_no = "SE" + datetime.now().strftime("%y%m%d%H%M%S")
        cur = self.conn.cursor()
        try:
            customer_id = None
            if phone:
                row = cur.execute("SELECT id FROM customers WHERE phone=?", (phone,)).fetchone()
                if row:
                    customer_id = row[0]
                    cur.execute("UPDATE customers SET name=? WHERE id=?", (name, customer_id))
                else:
                    cur.execute("INSERT INTO customers(name,phone) VALUES(?,?)", (name, phone))
                    customer_id = cur.lastrowid
            cur.execute("INSERT INTO bills(bill_no,customer_id,customer_name,phone,total,created_at) VALUES(?,?,?,?,?,?)",
                        (bill_no, customer_id, name, phone, total, now))
            bill_id = cur.lastrowid
            for line in self.cart:
                cur.execute("UPDATE products SET stock=stock-? WHERE id=? AND stock>=?", (line["qty"], line["id"], line["qty"]))
                if cur.rowcount != 1:
                    raise ValueError(f"Stock changed for {line['name']}. Please check stock and try again.")
                amount = line["price"] * line["qty"]
                cur.execute("INSERT INTO bill_items(bill_id,product_name,price,quantity,amount) VALUES(?,?,?,?,?)",
                            (bill_id, line["name"], line["price"], line["qty"], amount))
            self.conn.commit()
        except Exception as exc:
            self.conn.rollback()
            messagebox.showerror("Could not complete sale", str(exc))
            return
        bill_data = self.get_bill(bill_id)
        self.cart.clear()
        self.customer_name.set(""); self.customer_phone.set("")
        self.refresh_cart(); self.refresh_all()
        self.show_receipt(bill_data)

    def get_bill(self, bill_id):
        bill = self.conn.execute("SELECT bill_no,customer_name,phone,total,created_at FROM bills WHERE id=?", (bill_id,)).fetchone()
        items = self.conn.execute("SELECT product_name,price,quantity,amount FROM bill_items WHERE bill_id=?", (bill_id,)).fetchall()
        return {"bill_no": bill[0], "customer": bill[1], "phone": bill[2] or "-", "total": bill[3], "date": bill[4], "items": items}

    def show_receipt(self, bill):
        win = tk.Toplevel(self.root)
        win.title("Customer Bill - " + bill["bill_no"])
        win.geometry("520x600")
        ttk.Label(win, text="SHOPEASE STORE", font=("Arial", 18, "bold"), foreground="#514bd8").pack(pady=(15, 3))
        ttk.Label(win, text="Thank you for shopping with us!").pack()
        details = f"\nBill No: {bill['bill_no']}\nDate: {bill['date']}\nCustomer: {bill['customer']}\nMobile: {bill['phone']}\n"
        text = tk.Text(win, font=("Courier New", 10), padx=12, pady=10)
        text.pack(fill="both", expand=True, padx=12, pady=12)
        text.insert("end", details + "\n" + "-" * 47 + "\n")
        text.insert("end", f"{'Item':20}{'Qty':>5}{'Amount':>12}\n" + "-" * 47 + "\n")
        for item, price, qty, amount in bill["items"]:
            text.insert("end", f"{item[:20]:20}{qty:>5}{amount:>12.2f}\n")
        text.insert("end", "-" * 47 + f"\nTOTAL: ₹{bill['total']:.2f}\n\nPlease visit again!\n")
        text.configure(state="disabled")
        buttons = ttk.Frame(win); buttons.pack(pady=8)
        ttk.Button(buttons, text="Save Bill as TXT", command=lambda: self.save_receipt(bill)).pack(side="left", padx=5)
        ttk.Button(buttons, text="Close", command=win.destroy).pack(side="left", padx=5)

    def save_receipt(self, bill):
        path = filedialog.asksaveasfilename(defaultextension=".txt", initialfile=f"{bill['bill_no']}.txt",
                                            filetypes=[("Text files", "*.txt")])
        if not path:
            return
        lines = ["SHOPEASE STORE", f"Bill No: {bill['bill_no']}", f"Date: {bill['date']}",
                 f"Customer: {bill['customer']}", f"Mobile: {bill['phone']}", "-" * 40]
        for item, price, qty, amount in bill["items"]:
            lines.append(f"{item} | {qty} x ₹{price:.2f} = ₹{amount:.2f}")
        lines += ["-" * 40, f"TOTAL: ₹{bill['total']:.2f}", "Thank you!"]
        Path(path).write_text("\n".join(lines), encoding="utf-8")
        messagebox.showinfo("Saved", "Bill saved successfully.")

    def view_selected_bill(self):
        selected = self.history_tree.selection()
        if not selected:
            messagebox.showwarning("Select bill", "Please select a bill from the history.")
            return
        bill_id = int(self.history_tree.item(selected[0], "values")[0])
        self.show_receipt(self.get_bill(bill_id))

    def refresh_all(self):
        self.refresh_products()
        self.refresh_history()
        self.refresh_customers()
        self.refresh_dashboard()
        self.refresh_reports()
        self.refresh_product_combo()

    def refresh_products(self):
        for i in self.product_tree.get_children(): self.product_tree.delete(i)
        rows = self.conn.execute("SELECT id,name,price,stock FROM products ORDER BY name").fetchall()
        for row in rows:
            self.product_tree.insert("", "end", values=(row[0], row[1], f"₹{row[2]:.2f}", row[3], "LOW STOCK" if row[3] <= 5 else "Available"))

    def refresh_product_combo(self):
        rows = self.conn.execute("SELECT id,name,price,stock FROM products WHERE stock>0 ORDER BY name").fetchall()
        self.product_combo["values"] = [f"{r[0]} | {r[1]} | ₹{r[2]:.2f} | Stock {r[3]}" for r in rows]
        if self.product_combo.get() not in self.product_combo["values"]:
            self.bill_product.set("")

    def refresh_history(self):
        for i in self.history_tree.get_children(): self.history_tree.delete(i)
        rows = self.conn.execute("SELECT id,bill_no,created_at,customer_name,phone,total FROM bills ORDER BY id DESC").fetchall()
        for row in rows:
            self.history_tree.insert("", "end", values=(row[0], row[1], row[2], row[3], row[4] or "-", f"₹{row[5]:.2f}"))

    def refresh_customers(self):
        for i in self.customer_tree.get_children(): self.customer_tree.delete(i)
        rows = self.conn.execute("""SELECT c.name,c.phone,COUNT(b.id),COALESCE(SUM(b.total),0)
            FROM customers c LEFT JOIN bills b ON b.customer_id=c.id GROUP BY c.id ORDER BY c.name""").fetchall()
        for row in rows:
            self.customer_tree.insert("", "end", values=(row[0], row[1], row[2], f"₹{row[3]:.2f}"))

    def refresh_dashboard(self):
        products, stock = self.conn.execute("SELECT COUNT(*),COALESCE(SUM(stock),0) FROM products").fetchone()
        bills, sales = self.conn.execute("SELECT COUNT(*),COALESCE(SUM(total),0) FROM bills").fetchone()
        self.stat_vars["products"].set(str(products))
        self.stat_vars["stock"].set(str(stock))
        self.stat_vars["bills"].set(str(bills))
        self.stat_vars["sales"].set(f"₹{sales:.2f}")
        for i in self.low_tree.get_children(): self.low_tree.delete(i)
        for row in self.conn.execute("SELECT name,stock FROM products WHERE stock<=5 ORDER BY stock"):
            self.low_tree.insert("", "end", values=row)
        for i in self.recent_tree.get_children(): self.recent_tree.delete(i)
        for row in self.conn.execute("SELECT bill_no,customer_name,created_at,total FROM bills ORDER BY id DESC LIMIT 5"):
            self.recent_tree.insert("", "end", values=(row[0], row[1], row[2], f"₹{row[3]:.2f}"))

    def refresh_reports(self):
        total, count = self.conn.execute("SELECT COALESCE(SUM(total),0),COUNT(*) FROM bills").fetchone()
        today = datetime.now().strftime("%Y-%m-%d")
        today_total = self.conn.execute("SELECT COALESCE(SUM(total),0) FROM bills WHERE substr(created_at,1,10)=?", (today,)).fetchone()[0]
        text = (f"ALL-TIME SALES       : ₹{total:.2f}\n"
                f"TOTAL BILLS          : {count}\n"
                f"AVERAGE BILL VALUE  : ₹{(total/count if count else 0):.2f}\n"
                f"TODAY'S SALES        : ₹{today_total:.2f}\n\n"
                f"RECENT DAILY SALES\n" + "-" * 48 + "\n")
        rows = self.conn.execute("""SELECT substr(created_at,1,10),COUNT(*),SUM(total)
            FROM bills GROUP BY substr(created_at,1,10) ORDER BY 1 DESC LIMIT 15""").fetchall()
        if rows:
            for day, bills, amount in rows:
                text += f"{day}   |  {bills} bill(s)  |  ₹{amount:.2f}\n"
        else:
            text += "No sales recorded yet.\n"
        self.report_text.configure(state="normal")
        self.report_text.delete("1.0", "end")
        self.report_text.insert("1.0", text)
        self.report_text.configure(state="disabled")


def main():
    root = tk.Tk()
    app = ShopEaseApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
