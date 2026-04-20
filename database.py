"""
Money Trails — Database Layer
SQLite-based data storage for transactions and users.
"""

import sqlite3
import os
import hashlib
import secrets
from datetime import datetime, date

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'money_trails.db')

CATEGORIES = {
    'income': ['Salary', 'Freelance', 'Business', 'Investment', 'Gift', 'Other Income'],
    'expense': ['Food & Dining', 'Transport', 'Shopping', 'Bills & Utilities',
                'Entertainment', 'Health & Fitness', 'Education', 'Rent',
                'Travel', 'Groceries', 'Personal Care', 'Other Expense']
}

CATEGORY_ICONS = {
    'Salary': '💰', 'Freelance': '💻', 'Business': '📊', 'Investment': '📈',
    'Gift': '🎁', 'Other Income': '💵',
    'Food & Dining': '🍔', 'Transport': '🚗', 'Shopping': '🛍️',
    'Bills & Utilities': '📱', 'Entertainment': '🎬', 'Health & Fitness': '💪',
    'Education': '📚', 'Rent': '🏠', 'Travel': '✈️', 'Groceries': '🛒',
    'Personal Care': '💅', 'Other Expense': '📦'
}


def get_db():
    """Get a database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize the database with required tables."""
    conn = get_db()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            full_name TEXT DEFAULT '',
            created_at TEXT DEFAULT (datetime('now'))
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
            category TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount > 0),
            date TEXT NOT NULL,
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    conn.commit()
    conn.close()


# ─── User Authentication ─────────────────────────────────────

def _hash_password(password, salt=None):
    """Hash a password with a salt using SHA-256."""
    if salt is None:
        salt = secrets.token_hex(16)
    hashed = hashlib.sha256((salt + password).encode()).hexdigest()
    return hashed, salt


def register_user(username, email, password, full_name=''):
    """Register a new user. Returns (success, message)."""
    conn = get_db()
    # Check if username or email already exists
    existing = conn.execute(
        'SELECT id FROM users WHERE username = ? OR email = ?',
        (username.lower(), email.lower())
    ).fetchone()
    if existing:
        conn.close()
        return False, 'Username or email already exists.'

    password_hash, salt = _hash_password(password)
    conn.execute(
        'INSERT INTO users (username, email, password_hash, salt, full_name) VALUES (?, ?, ?, ?, ?)',
        (username.lower(), email.lower(), password_hash, salt, full_name)
    )
    conn.commit()
    user_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
    conn.close()
    return True, user_id


def authenticate_user(username, password):
    """Authenticate a user. Returns user row or None."""
    conn = get_db()
    user = conn.execute(
        'SELECT * FROM users WHERE username = ? OR email = ?',
        (username.lower(), username.lower())
    ).fetchone()
    conn.close()

    if user:
        hashed, _ = _hash_password(password, user['salt'])
        if hashed == user['password_hash']:
            return user
    return None


def get_user_by_id(user_id):
    """Get user by ID."""
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    return user


def add_transaction(user_id, txn_type, category, amount, txn_date, notes=''):
    """Add a new transaction."""
    conn = get_db()
    conn.execute(
        'INSERT INTO transactions (user_id, type, category, amount, date, notes) VALUES (?, ?, ?, ?, ?, ?)',
        (user_id, txn_type, category, float(amount), txn_date, notes)
    )
    conn.commit()
    conn.close()


def get_transaction(txn_id, user_id):
    """Get a single transaction by ID for a specific user."""
    conn = get_db()
    row = conn.execute('SELECT * FROM transactions WHERE id = ? AND user_id = ?', (txn_id, user_id)).fetchone()
    conn.close()
    return row


def update_transaction(txn_id, user_id, txn_type, category, amount, txn_date, notes=''):
    """Update an existing transaction."""
    conn = get_db()
    conn.execute(
        'UPDATE transactions SET type=?, category=?, amount=?, date=?, notes=? WHERE id=? AND user_id=?',
        (txn_type, category, float(amount), txn_date, notes, txn_id, user_id)
    )
    conn.commit()
    conn.close()


def delete_transaction(txn_id, user_id):
    """Delete a transaction by ID for a specific user."""
    conn = get_db()
    conn.execute('DELETE FROM transactions WHERE id = ? AND user_id = ?', (txn_id, user_id))
    conn.commit()
    conn.close()


def get_transactions(user_id, filters=None):
    """Get transactions with optional filters for a specific user."""
    conn = get_db()
    query = 'SELECT * FROM transactions WHERE user_id = ?'
    params = [user_id]

    if filters:
        if filters.get('type'):
            query += ' AND type = ?'
            params.append(filters['type'])
        if filters.get('category'):
            query += ' AND category = ?'
            params.append(filters['category'])
        if filters.get('date_from'):
            query += ' AND date >= ?'
            params.append(filters['date_from'])
        if filters.get('date_to'):
            query += ' AND date <= ?'
            params.append(filters['date_to'])
        if filters.get('search'):
            query += ' AND (notes LIKE ? OR category LIKE ?)'
            search_term = f"%{filters['search']}%"
            params.extend([search_term, search_term])

    query += ' ORDER BY date DESC, id DESC'
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return rows


def get_dashboard_stats(user_id):
    """Get summary statistics for the dashboard for a specific user."""
    conn = get_db()

    total_income = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE user_id=? AND type='income'",
        (user_id,)
    ).fetchone()[0]

    total_expense = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE user_id=? AND type='expense'",
        (user_id,)
    ).fetchone()[0]

    # Current month stats
    current_month = date.today().strftime('%Y-%m')
    month_income = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE user_id=? AND type='income' AND date LIKE ?",
        (user_id, f'{current_month}%')
    ).fetchone()[0]

    month_expense = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE user_id=? AND type='expense' AND date LIKE ?",
        (user_id, f'{current_month}%')
    ).fetchone()[0]

    # Recent transactions
    recent = conn.execute(
        'SELECT * FROM transactions WHERE user_id=? ORDER BY date DESC, id DESC LIMIT 5',
        (user_id,)
    ).fetchall()

    # Category breakdown for current month (expenses)
    category_data = conn.execute(
        "SELECT category, SUM(amount) as total FROM transactions WHERE user_id=? AND type='expense' AND date LIKE ? GROUP BY category ORDER BY total DESC",
        (user_id, f'{current_month}%')
    ).fetchall()

    # Today's spending
    today = date.today().strftime('%Y-%m-%d')
    today_expense = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE user_id=? AND type='expense' AND date = ?",
        (user_id, today)
    ).fetchone()[0]

    conn.close()

    return {
        'total_income': total_income,
        'total_expense': total_expense,
        'balance': total_income - total_expense,
        'month_income': month_income,
        'month_expense': month_expense,
        'month_balance': month_income - month_expense,
        'today_expense': today_expense,
        'recent': recent,
        'category_data': category_data
    }


def get_monthly_summary(user_id, year=None):
    """Get monthly income/expense summary for charts for a specific user."""
    if year is None:
        year = date.today().year

    conn = get_db()

    monthly = conn.execute('''
        SELECT
            strftime('%m', date) as month,
            type,
            SUM(amount) as total
        FROM transactions
        WHERE user_id = ? AND strftime('%Y', date) = ?
        GROUP BY month, type
        ORDER BY month
    ''', (user_id, str(year))).fetchall()

    # Category breakdown for the year
    categories = conn.execute('''
        SELECT category, SUM(amount) as total
        FROM transactions
        WHERE user_id = ? AND type='expense' AND strftime('%Y', date) = ?
        GROUP BY category
        ORDER BY total DESC
    ''', (user_id, str(year))).fetchall()

    conn.close()

    # Build monthly data
    months_data = {str(i).zfill(2): {'income': 0, 'expense': 0} for i in range(1, 13)}
    for row in monthly:
        months_data[row['month']][row['type']] = row['total']

    month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                   'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

    return {
        'year': year,
        'months': month_names,
        'income': [months_data[str(i).zfill(2)]['income'] for i in range(1, 13)],
        'expense': [months_data[str(i).zfill(2)]['expense'] for i in range(1, 13)],
        'categories': categories
    }


def get_csv_data(user_id, filters=None):
    """Generate CSV content from transactions for a specific user."""
    transactions = get_transactions(user_id, filters)
    lines = ['Date,Type,Category,Amount,Notes']
    for t in transactions:
        notes = t['notes'].replace('"', '""') if t['notes'] else ''
        lines.append(f'{t["date"]},{t["type"]},{t["category"]},{t["amount"]},"{notes}"')
    return '\n'.join(lines)
