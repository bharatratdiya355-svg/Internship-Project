"""
Money Trails — Flask Application
Main entry point with all routes and authentication.
"""

from functools import wraps
from flask import (Flask, render_template, request, redirect,
                   url_for, flash, Response, session)
from database import (init_db, add_transaction, get_transaction,
                      update_transaction, delete_transaction,
                      get_transactions, get_dashboard_stats,
                      get_monthly_summary, get_csv_data,
                      register_user, authenticate_user, get_user_by_id,
                      CATEGORIES, CATEGORY_ICONS)
from datetime import date

app = Flask(__name__)
app.secret_key = 'money-trails-secret-key-2024'


# ─── Authentication Decorator ────────────────────────────────

def login_required(f):
    """Decorator to require login for protected routes."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to continue.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def get_current_user():
    """Get the currently logged-in user."""
    if 'user_id' in session:
        return get_user_by_id(session['user_id'])
    return None


@app.context_processor
def inject_user():
    """Make current user available in all templates."""
    return {'current_user': get_current_user()}


# ─── Auth Routes ─────────────────────────────────────────────

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page."""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash('Please enter both username and password.', 'error')
            return render_template('login.html')

        user = authenticate_user(username, password)
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash(f'Welcome back, {user["full_name"] or user["username"]}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'error')
            return render_template('login.html', username=username)

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """Registration page."""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        # Validation
        if not all([full_name, username, email, password, confirm_password]):
            flash('Please fill in all fields.', 'error')
            return render_template('register.html',
                                   full_name=full_name, username=username, email=email)

        if len(username) < 3:
            flash('Username must be at least 3 characters.', 'error')
            return render_template('register.html',
                                   full_name=full_name, username=username, email=email)

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'error')
            return render_template('register.html',
                                   full_name=full_name, username=username, email=email)

        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('register.html',
                                   full_name=full_name, username=username, email=email)

        success, result = register_user(username, email, password, full_name)
        if success:
            session['user_id'] = result
            session['username'] = username.lower()
            flash('Account created successfully! Welcome to Money Trails!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash(result, 'error')
            return render_template('register.html',
                                   full_name=full_name, username=username, email=email)

    return render_template('register.html')


@app.route('/logout')
def logout():
    """Log out the current user."""
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


# ─── App Routes (Protected) ─────────────────────────────────

@app.route('/')
@login_required
def dashboard():
    """Dashboard — overview of finances."""
    stats = get_dashboard_stats(session['user_id'])
    return render_template('dashboard.html',
                           stats=stats,
                           icons=CATEGORY_ICONS)


@app.route('/transactions')
@login_required
def transactions():
    """Transaction history with filters."""
    filters = {
        'type': request.args.get('type', ''),
        'category': request.args.get('category', ''),
        'date_from': request.args.get('date_from', ''),
        'date_to': request.args.get('date_to', ''),
        'search': request.args.get('search', '')
    }
    active_filters = {k: v for k, v in filters.items() if v}
    txns = get_transactions(session['user_id'],
                            active_filters if active_filters else None)
    return render_template('transactions.html',
                           transactions=txns,
                           filters=filters,
                           categories=CATEGORIES,
                           icons=CATEGORY_ICONS)


@app.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    """Add a new transaction."""
    if request.method == 'POST':
        txn_type = request.form.get('type', 'expense')
        category = request.form.get('category', '')
        amount = request.form.get('amount', 0)
        txn_date = request.form.get('date', date.today().isoformat())
        notes = request.form.get('notes', '')

        if not category or not amount:
            flash('Please fill in all required fields.', 'error')
            return render_template('add_transaction.html',
                                   categories=CATEGORIES,
                                   today=date.today().isoformat())

        try:
            amount = float(amount)
            if amount <= 0:
                raise ValueError
        except ValueError:
            flash('Please enter a valid positive amount.', 'error')
            return render_template('add_transaction.html',
                                   categories=CATEGORIES,
                                   today=date.today().isoformat())

        add_transaction(session['user_id'], txn_type, category, amount, txn_date, notes)
        flash('Transaction added successfully!', 'success')
        return redirect(url_for('dashboard'))

    return render_template('add_transaction.html',
                           categories=CATEGORIES,
                           today=date.today().isoformat())


@app.route('/edit/<int:txn_id>', methods=['GET', 'POST'])
@login_required
def edit(txn_id):
    """Edit an existing transaction."""
    txn = get_transaction(txn_id, session['user_id'])
    if not txn:
        flash('Transaction not found.', 'error')
        return redirect(url_for('transactions'))

    if request.method == 'POST':
        txn_type = request.form.get('type', 'expense')
        category = request.form.get('category', '')
        amount = request.form.get('amount', 0)
        txn_date = request.form.get('date', date.today().isoformat())
        notes = request.form.get('notes', '')

        if not category or not amount:
            flash('Please fill in all required fields.', 'error')
            return render_template('add_transaction.html',
                                   categories=CATEGORIES,
                                   today=date.today().isoformat(),
                                   txn=txn, editing=True)

        try:
            amount = float(amount)
            if amount <= 0:
                raise ValueError
        except ValueError:
            flash('Please enter a valid positive amount.', 'error')
            return render_template('add_transaction.html',
                                   categories=CATEGORIES,
                                   today=date.today().isoformat(),
                                   txn=txn, editing=True)

        update_transaction(txn_id, session['user_id'], txn_type, category, amount, txn_date, notes)
        flash('Transaction updated successfully!', 'success')
        return redirect(url_for('transactions'))

    return render_template('add_transaction.html',
                           categories=CATEGORIES,
                           today=date.today().isoformat(),
                           txn=txn, editing=True)


@app.route('/delete/<int:txn_id>', methods=['POST'])
@login_required
def delete(txn_id):
    """Delete a transaction."""
    delete_transaction(txn_id, session['user_id'])
    flash('Transaction deleted.', 'info')
    return redirect(url_for('transactions'))


@app.route('/summary')
@login_required
def summary():
    """Monthly summary with charts."""
    year = request.args.get('year', date.today().year, type=int)
    data = get_monthly_summary(session['user_id'], year)
    return render_template('summary.html',
                           data=data,
                           current_year=date.today().year,
                           icons=CATEGORY_ICONS)


@app.route('/export')
@login_required
def export():
    """Export transactions as CSV."""
    filters = {
        'type': request.args.get('type', ''),
        'category': request.args.get('category', ''),
        'date_from': request.args.get('date_from', ''),
        'date_to': request.args.get('date_to', ''),
    }
    active_filters = {k: v for k, v in filters.items() if v}
    csv_content = get_csv_data(session['user_id'],
                               active_filters if active_filters else None)
    return Response(
        csv_content,
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment;filename=money_trails_export.csv'}
    )


if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
