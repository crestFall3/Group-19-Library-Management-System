"""
Library Management Support System – Final Enhanced Version
CSC 419 Project

Features:
- Secure Librarian Login
- Add Students via GUI (Matric Number, Name, Department)
- Add Books via GUI (Title, Author, Location, Status)
- Borrow and Return Books (Automatic Status Update)
- Reports: Overdue Books
- Preloaded Dummy Data for Testing

Technology:
- Python 3
- Tkinter (GUI)
- SQLite (Database)
"""

import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
import hashlib

# ===================== CONFIG =====================
DB_NAME = "library_system.db"
DAILY_FINE = 50
MAX_BORROW = 3
BORROW_DAYS = 14

# ===================== DATABASE =====================
def connect_db():
    return sqlite3.connect(DB_NAME)


def initialize_database():
    conn = connect_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS Admin (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS Students (
            StudentID INTEGER PRIMARY KEY AUTOINCREMENT,
            MatricNo TEXT UNIQUE,
            FirstName TEXT,
            LastName TEXT,
            Department TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS Books (
            BookID INTEGER PRIMARY KEY AUTOINCREMENT,
            Title TEXT,
            Author TEXT,
            Location TEXT,
            Status TEXT DEFAULT 'Available'
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS Transactions (
            TransactionID INTEGER PRIMARY KEY AUTOINCREMENT,
            StudentID INTEGER,
            BookID INTEGER,
            BorrowDate TEXT,
            DueDate TEXT,
            ReturnDate TEXT
        )
    """)

    # default admin
    cur.execute("SELECT * FROM Admin")
    if not cur.fetchone():
        hashed = hashlib.sha256("admin123".encode()).hexdigest()
        cur.execute("INSERT INTO Admin VALUES (?, ?)", ('admin', hashed))

    # dummy books
    cur.execute("SELECT COUNT(*) FROM Books")
    if cur.fetchone()[0] == 0:
        books = [
            ("Introduction to Python", "John Doe", "Shelf A1", "Available"),
            ("Data Structures", "Jane Smith", "Shelf B2", "Available"),
            ("System Analysis", "Alan Turing", "Shelf C3", "Available"),
            ("Operating Systems", "Silberschatz", "Shelf D1", "Available"),
        ]
        cur.executemany(
            "INSERT INTO Books (Title, Author, Location, Status) VALUES (?, ?, ?, ?)",
            books
        )

    conn.commit()
    conn.close()

# ===================== CORE LOGIC =====================
def add_student(matric, first, last, dept):
    conn = connect_db()
    try:
        conn.execute(
            "INSERT INTO Students (MatricNo, FirstName, LastName, Department) VALUES (?, ?, ?, ?)",
            (matric, first, last, dept)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        messagebox.showerror("Error", "Matric number already exists")
    conn.close()


def add_book(title, author, location):
    conn = connect_db()
    conn.execute(
        "INSERT INTO Books (Title, Author, Location, Status) VALUES (?, ?, ?, 'Available')",
        (title, author, location)
    )
    conn.commit()
    conn.close()


# def checkout_book(student_id, book_id):
#     conn = connect_db()
#     cur = conn.cursor()

#     cur.execute("SELECT Status FROM Books WHERE BookID=?", (book_id,))
#     if cur.fetchone()[0] != 'Available':
#         conn.close()
#         return "Book not available"

#     borrow = datetime.now()
#     due = borrow + timedelta(days=BORROW_DAYS)

#     cur.execute(
#         "INSERT INTO Transactions (StudentID, BookID, BorrowDate, DueDate) VALUES (?, ?, ?, ?)",
#         (student_id, book_id, borrow.isoformat(), due.isoformat())
#     )
#     cur.execute("UPDATE Books SET Status='Unavailable' WHERE BookID=?", (book_id,))

#     conn.commit()
#     conn.close()
#     return "Checkout successful"

def checkout_book(student_id, book_id):
    conn = connect_db()
    cur = conn.cursor()

    cur.execute("SELECT Status FROM Books WHERE BookID=?", (book_id,))
    if cur.fetchone()[0] != 'Available':
        conn.close()
        return "Book not available"

    borrow = datetime.now()
    due = borrow + timedelta(days=BORROW_DAYS)

    # Stores dates in ISO format for easy calculation, we will format it in the GUI
    cur.execute(
        "INSERT INTO Transactions (StudentID, BookID, BorrowDate, DueDate) VALUES (?, ?, ?, ?)",
        (student_id, book_id, borrow.isoformat(), due.isoformat())
    )
    cur.execute("UPDATE Books SET Status='Unavailable' WHERE BookID=?", (book_id,))

    conn.commit()
    conn.close()
    return "Checkout successful"


def return_book(book_id):
    conn = connect_db()
    cur = conn.cursor()

    cur.execute(
        "SELECT TransactionID, DueDate FROM Transactions WHERE BookID=? AND ReturnDate IS NULL",
        (book_id,)
    )
    row = cur.fetchone()
    if not row:
        conn.close()
        return "No active transaction"

    trans_id, due = row
    due = datetime.fromisoformat(due)
    ret = datetime.now()
    fine = max(0, (ret - due).days * DAILY_FINE)

    cur.execute("UPDATE Transactions SET ReturnDate=? WHERE TransactionID=?", (ret.isoformat(), trans_id))
    cur.execute("UPDATE Books SET Status='Available' WHERE BookID=?", (book_id,))

    conn.commit()
    conn.close()
    return f"Returned. Fine: ₦{fine}" if fine else "Returned successfully"

# ===================== LOGIN =====================
class Login:
    def __init__(self, root):
        self.root = root
        root.title("Librarian Login")
        root.geometry("300x200")

        tk.Label(root, text="Username").pack()
        self.user = tk.Entry(root)
        self.user.pack()

        tk.Label(root, text="Password").pack()
        self.pwd = tk.Entry(root, show="*")
        self.pwd.pack()

        tk.Button(root, text="Login", command=self.login).pack(pady=10)

    def login(self):
        conn = connect_db()
        cur = conn.cursor()
        hashed = hashlib.sha256(self.pwd.get().encode()).hexdigest()
        cur.execute("SELECT * FROM Admin WHERE username=? AND password=?", (self.user.get(), hashed))
        if cur.fetchone():
            self.root.destroy()
            main_app()
        else:
            messagebox.showerror("Error", "Invalid login")
        conn.close()

# ===================== MAIN APP =====================
class LibraryApp:
    def __init__(self, root):
        root.title("Library Management Support System")
        root.geometry("900x550")

        tabs = ttk.Notebook(root)
        tabs.pack(expand=1, fill="both")

        self.students_tab(tabs)
        self.books_tab(tabs)
        self.transactions_tab(tabs)
        self.reports_tab(tabs)

    # -------- STUDENTS --------
    def students_tab(self, tabs):
        tab = ttk.Frame(tabs)
        tabs.add(tab, text="Students")

        form = ttk.LabelFrame(tab, text="Add Student")
        form.pack(fill='x', padx=10, pady=10)

        self.matric = ttk.Entry(form)
        self.first = ttk.Entry(form)
        self.last = ttk.Entry(form)
        self.dept = ttk.Entry(form)

        for lbl, ent in zip(
            ["Matric No", "First Name", "Last Name", "Department"],
            [self.matric, self.first, self.last, self.dept]
        ):
            ttk.Label(form, text=lbl).pack(side='left', padx=5)
            ent.pack(side='left', padx=5)

        ttk.Button(form, text="Add Student", command=self.add_student_gui).pack(side='left', padx=10)

        self.student_table = self.create_table(tab, "Students")

    def add_student_gui(self):
        add_student(self.matric.get(), self.first.get(), self.last.get(), self.dept.get())
        self.refresh_table(self.student_table, "Students")

    # -------- BOOKS --------
    def books_tab(self, tabs):
        tab = ttk.Frame(tabs)
        tabs.add(tab, text="Books")

        form = ttk.LabelFrame(tab, text="Add Book")
        form.pack(fill='x', padx=10, pady=10)

        self.title = ttk.Entry(form)
        self.author = ttk.Entry(form)
        self.location = ttk.Entry(form)

        for lbl, ent in zip(
            ["Title", "Author", "Location"],
            [self.title, self.author, self.location]
        ):
            ttk.Label(form, text=lbl).pack(side='left', padx=5)
            ent.pack(side='left', padx=5)

        ttk.Button(form, text="Add Book", command=self.add_book_gui).pack(side='left', padx=10)

        self.book_table = self.create_table(tab, "Books")

    def add_book_gui(self):
        add_book(self.title.get(), self.author.get(), self.location.get())
        self.refresh_table(self.book_table, "Books")


    # -------- REFACTORED TRANSACTIONS --------
    def transactions_tab(self, tabs):
        tab = ttk.Frame(tabs)
        tabs.add(tab, text="Transactions")

        # Control Panel for Borrow/Return
        controls = ttk.LabelFrame(tab, text="Circulation Management")
        controls.pack(fill='x', padx=10, pady=10)

        self.std_id_entry = ttk.Entry(controls, width=10)
        self.bk_id_entry = ttk.Entry(controls, width=10)

        ttk.Label(controls, text="Student ID:").pack(side='left', padx=5)
        self.std_id_entry.pack(side='left', padx=5)
        ttk.Label(controls, text="Book ID:").pack(side='left', padx=5)
        self.bk_id_entry.pack(side='left', padx=5)

        ttk.Button(controls, text="Borrow Book", command=self.gui_checkout).pack(side='left', padx=5)
        ttk.Button(controls, text="Return Book", command=self.gui_return).pack(side='left', padx=5)

        self.trans_table = self.create_table(tab, "Transactions")

    def gui_checkout(self):
        res = checkout_book(self.std_id_entry.get(), self.bk_id_entry.get())
        messagebox.showinfo("Result", res)
        self.refresh_table(self.trans_table, "Transactions")
        self.refresh_table(self.book_table, "Books")

    def gui_return(self):
        res = return_book(self.bk_id_entry.get())
        messagebox.showinfo("Result", res)
        self.refresh_table(self.trans_table, "Transactions")
        self.refresh_table(self.book_table, "Books")    

    # -------- REPORTS --------
    def reports_tab(self, tabs):
        tab = ttk.Frame(tabs)
        tabs.add(tab, text="Reports")
        ttk.Button(tab, text="Overdue Books", command=self.overdue_report).pack(pady=20)

    def overdue_report(self):
        conn = connect_db()
        cur = conn.cursor()
        cur.execute("SELECT BookID, DueDate FROM Transactions WHERE ReturnDate IS NULL")
        overdue = [r for r in cur.fetchall() if datetime.now() > datetime.fromisoformat(r[1])]
        messagebox.showinfo("Report", f"Overdue books: {len(overdue)}")
        conn.close()

    # -------- TABLE UTILS --------
    def create_table(self, parent, table):
        tree = ttk.Treeview(parent, show='headings')
        conn = connect_db()
        cur = conn.cursor()
        cur.execute(f"PRAGMA table_info({table})")
        cols = [c[1] for c in cur.fetchall()]
        tree['columns'] = cols
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, width=120)
        tree.pack(expand=True, fill='both')
        self.refresh_table(tree, table)
        conn.close()
        return tree

    # def refresh_table(self, tree, table):
    #     for row in tree.get_children():
    #         tree.delete(row)
    #     conn = connect_db()
    #     cur = conn.cursor()
    #     cur.execute(f"SELECT * FROM {table}")
    #     for row in cur.fetchall():
    #         tree.insert('', tk.END, values=row)
    #     conn.close()

    def refresh_table(self, tree, table):
        for row in tree.get_children():
            tree.delete(row)
        
        conn = connect_db()
        cur = conn.cursor()
        cur.execute(f"SELECT * FROM {table}")
        
        for row in cur.fetchall():
            new_row = list(row)
            # If we are looking at the Transactions table, format columns 3, 4, and 5 (Dates)
            if table == "Transactions":
                for i in [3, 4, 5]: # Index of BorrowDate, DueDate, ReturnDate
                    if new_row[i]: # If the date exists
                        try:
                            dt = datetime.fromisoformat(new_row[i])
                            new_row[i] = dt.strftime("%d/%m/%Y %H:%M")
                        except (ValueError, TypeError):
                            pass
            
            tree.insert('', tk.END, values=new_row)
        conn.close()


def main_app():
    root = tk.Tk()
    LibraryApp(root)
    root.mainloop()

# ===================== RUN =====================
if __name__ == '__main__':
    initialize_database()
    root = tk.Tk()
    Login(root)
    root.mainloop()
