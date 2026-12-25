
from flask import (
    Flask, render_template, request,
    redirect, url_for, flash
)
from database import get_db, create_tables
from datetime import date

app = Flask(__name__)
app.secret_key = "change-this-secret-key"

create_tables()


@app.route('/')
def dashboard():
    db = get_db()

    properties = db.execute(
        "SELECT COUNT(*) FROM properties"
    ).fetchone()[0]

    tenants = db.execute(
        "SELECT COUNT(*) FROM tenants"
    ).fetchone()[0]

    income = db.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM payments"
    ).fetchone()[0]

    expenses = db.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM expenses"
    ).fetchone()[0]

    db.close()

    return render_template(
        'dashboard.html',
        properties=properties,
        tenants=tenants,
        income=income,
        expenses=expenses
    )


# PROPERTIES
@app.route('/properties')
def properties():
    db = get_db()
    data = db.execute(
        "SELECT * FROM properties ORDER BY id DESC"
    ).fetchall()
    db.close()
    return render_template('properties.html', properties=data)


@app.route('/properties/add', methods=['GET', 'POST'])
def add_property():
    if request.method == 'POST':
        name = request.form['name'].strip()
        address = request.form['address'].strip()
        location = request.form['location'].strip()

        if not name:
            flash("Property name is required.")
            return redirect(url_for('add_property'))

        db = get_db()
        db.execute(
            "INSERT INTO properties (name, address, location) VALUES (?, ?, ?)",
            (name, address, location)
        )
        db.commit()
        db.close()

        flash("Property added successfully!")
        return redirect(url_for('properties'))

    return render_template('add_property.html')


@app.route('/properties/delete/<int:id>', methods=['POST'])
def delete_property(id):
    db = get_db()
    linked = db.execute(
        "SELECT COUNT(*) FROM tenants WHERE property_id = ?", (id,)
    ).fetchone()[0]

    if linked:
        flash("Cannot delete a property with registered tenants.")
    else:
        db.execute("DELETE FROM properties WHERE id = ?", (id,))
        db.commit()
        flash("Property deleted.")

    db.close()
    return redirect(url_for('properties'))


# TENANTS
@app.route('/tenants')
def tenants():
    db = get_db()
    data = db.execute("""
        SELECT tenants.*, properties.name AS property_name
        FROM tenants
        LEFT JOIN properties ON tenants.property_id = properties.id
        ORDER BY tenants.id DESC
    """).fetchall()
    db.close()
    return render_template('tenants.html', tenants=data)


@app.route('/tenants/add', methods=['GET', 'POST'])
def add_tenant():
    db = get_db()

    if request.method == 'POST':
        try:
            db.execute("""
                INSERT INTO tenants
                (full_name, phone, email, property_id, house_no, rent, move_in)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                request.form['full_name'].strip(),
                request.form['phone'].strip(),
                request.form['email'].strip(),
                int(request.form['property_id']),
                request.form['house_no'].strip(),
                float(request.form['rent']),
                request.form['move_in']
            ))

            db.commit()
            flash("Tenant registered successfully!")
            return redirect(url_for('tenants'))

        except (ValueError, KeyError):
            flash("Please enter valid tenant details.")
        finally:
            db.close()

        return redirect(url_for('add_tenant'))

    properties = db.execute(
        "SELECT * FROM properties"
    ).fetchall()
    db.close()

    return render_template(
        'add_tenant.html',
        properties=properties,
        today=date.today().isoformat()
    )


@app.route('/tenants/delete/<int:id>', methods=['POST'])
def delete_tenant(id):
    db = get_db()
    payments = db.execute(
        "SELECT COUNT(*) FROM payments WHERE tenant_id = ?", (id,)
    ).fetchone()[0]

    if payments:
        flash("Tenant has payment history and cannot be deleted.")
    else:
        db.execute("DELETE FROM tenants WHERE id = ?", (id,))
        db.commit()
        flash("Tenant deleted.")

    db.close()
    return redirect(url_for('tenants'))


# PAYMENTS
@app.route('/payments')
def payments():
    db = get_db()
    data = db.execute("""
        SELECT payments.*, tenants.full_name
        FROM payments
        JOIN tenants ON payments.tenant_id = tenants.id
        ORDER BY payments.payment_date DESC
    """).fetchall()
    db.close()
    return render_template('payments.html', payments=data)


@app.route('/payments/add', methods=['GET', 'POST'])
def add_payment():
    db = get_db()

    if request.method == 'POST':
        try:
            amount = float(request.form['amount'])
            if amount <= 0:
                raise ValueError

            db.execute("""
                INSERT INTO payments
                (tenant_id, amount, payment_month, payment_date, method, reference)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                int(request.form['tenant_id']),
                amount,
                request.form['payment_month'],
                request.form['payment_date'],
                request.form['method'],
                request.form['reference']
            ))

            db.commit()
            flash("Payment recorded successfully!")

        except (ValueError, KeyError):
            flash("Invalid payment details.")

        finally:
            db.close()

        return redirect(url_for('payments'))

    tenants = db.execute(
        "SELECT * FROM tenants ORDER BY full_name"
    ).fetchall()
    db.close()

    return render_template(
        'add_payment.html',
        tenants=tenants,
        today=date.today().isoformat(),
        month=date.today().strftime('%Y-%m')
    )


# EXPENSES
@app.route('/expenses')
def expenses():
    db = get_db()
    data = db.execute(
        "SELECT * FROM expenses ORDER BY expense_date DESC"
    ).fetchall()
    db.close()
    return render_template('expenses.html', expenses=data)


@app.route('/expenses/add', methods=['GET', 'POST'])
def add_expense():
    if request.method == 'POST':
        try:
            amount = float(request.form['amount'])
            if amount <= 0:
                raise ValueError

            db = get_db()
            db.execute("""
                INSERT INTO expenses
                (description, amount, expense_date, category)
                VALUES (?, ?, ?, ?)
            """, (
                request.form['description'].strip(),
                amount,
                request.form['expense_date'],
                request.form['category']
            ))
            db.commit()
            db.close()

            flash("Expense recorded!")
            return redirect(url_for('expenses'))

        except (ValueError, KeyError):
            flash("Enter valid expense details.")

    return render_template(
        'add_expense.html',
        today=date.today().isoformat()
    )


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
