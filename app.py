from flask import Flask,render_template,request,flash,redirect,url_for,session
from database import create_tables,get__db_connection
from werkzeug.security import generate_password_hash,check_password_hash
import sqlite3
import secrets
app = Flask(__name__)
# app.secret_key = "my_secret_key_123"
app.secret_key = secrets.token_hex(32)
ADMIN_REGISTRATION_CODE = "Admin@123"

create_tables()

@app.route('/')
def home():
    conn = get__db_connection()

    events = conn.execute(
        "SELECT * FROM events ORDER BY date ASC"
    ).fetchall()

    conn.close()

    return render_template('index.html', events=events)

@app.route('/register',methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        password = request.form['password']

       # Converts the plain password into a secure hash before storing it in the database.
        hashed_password = generate_password_hash(password)

        conn = get__db_connection()

        check = conn.execute(
            "SELECT id, name, email, role FROM users WHERE email = ?",
                (email,)
            ).fetchall()

        print("Matching users:", [dict(row) for row in check])

        try:
            conn.execute(
                "INSERT INTO users(name,email,phone,password) values (?,?,?,?)",
                (name,email,phone,hashed_password)
            )
            conn.commit()
            # Displays a success message after registration
            flash("Registeration successfull","success")
            # Redirects the user back to the registration page.
            return redirect(url_for('login'))
            #url_for() generates the URL for a particular Flask route using its function name
        except sqlite3.IntegrityError as e:
            print("DATABASE ERROR:", e)
            flash(str(e), "error")
        finally:
            conn.close()
    return render_template('register.html')      

# User Login
@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        conn = get__db_connection()

        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(user['password'], password):

            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['user_role'] = user['role']

            flash("Login successful!", "success")

            return redirect(url_for('dashboard'))

        else:

            flash("Invalid email or password!", "error")

    return render_template('login.html')


# Dashboard

@app.route('/dashboard')
def dashboard():

    if 'user_id' not in session:
        flash("Please login first!", "error")
        return redirect(url_for('login'))

    conn = get__db_connection()

    events = conn.execute(
        "SELECT * FROM events ORDER BY id DESC"
    ).fetchall()

    booked_events = conn.execute(
        "SELECT event_id FROM registrations WHERE user_id = ?",
        (session['user_id'],)
    ).fetchall()

    booked_event_ids = [row['event_id'] for row in booked_events]

    conn.close()

    return render_template(
        'dashboard.html',
        events=events,
        booked_event_ids=booked_event_ids
    )

# User Logout
@app.route('/logout')
def logout():

    session.clear()

    flash("You have logged out successfully!", "success")

    return redirect(url_for('login'))

# Check Admin Access
def check_admin():

    if 'user_id' not in session:
        flash("Please login first!", "error")
        return redirect(url_for('login'))

    if session.get('user_role') != 'admin':
        flash("Access denied! Admin only.", "error")
        return redirect(url_for('dashboard'))

    return None


@app.route('/add_event', methods=['GET', 'POST'])
def add_event():

    result = check_admin()

    if result:
        return result

    if request.method == 'POST':

        title = request.form['title']
        description = request.form['description']
        date = request.form['date']
        location = request.form['location']
        time_from = request.form['time_from']
        time_to = request.form['time_to']

        if time_from >= time_to:
            flash("End time must be later than start time!", "error")
            return redirect(url_for('add_event'))

        conn = get__db_connection()

        conn.execute(
            """INSERT INTO events
               (title, description, date, location, time_from, time_to)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (title, description, date, location, time_from, time_to)
        )

        conn.commit()
        conn.close()

        flash("Event added successfully!", "success")
        return redirect(url_for('home'))

    return render_template('add_event.html')



# Edit Event
@app.route('/edit_event/<int:event_id>', methods=['GET', 'POST'])
def edit_event(event_id):

    access = check_admin()

    if access:
        return access

    conn = get__db_connection()

    event = conn.execute(
        "SELECT * FROM events WHERE id = ?",
        (event_id,)
    ).fetchone()

    if event is None:
        conn.close()
        return "Event not found", 404

    if request.method == 'POST':

        title = request.form['title']
        description = request.form['description']
        date = request.form['date']
        location = request.form['location']

        conn.execute(
            """UPDATE events
               SET title = ?, description = ?, date = ?, location = ?
               WHERE id = ?""",
            (title, description, date, location, event_id)
        )

        conn.commit()
        conn.close()

        flash("Event updated successfully!", "success")

        return redirect(url_for('home'))

    conn.close()

    return render_template('edit_event.html', event=event)

# Delete Event
@app.route('/delete_event/<int:event_id>', methods=['POST'])
def delete_event(event_id):

    access = check_admin()

    if access:
        return access

    conn = get__db_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        # Delete event bookings first
        conn.execute(
            "DELETE FROM registrations WHERE event_id = ?",
            (event_id,)
        )

        # Delete the event
        conn.execute(
            "DELETE FROM events WHERE id = ?",
            (event_id,)
        )

        conn.commit()

        flash("Event deleted successfully!", "success")

    except sqlite3.OperationalError as e:
        conn.rollback()
        print("Delete Error:", e)
        flash("Database is busy. Please try again.", "error")

    finally:
        conn.close()

    return redirect(url_for('dashboard'))



@app.route('/register_event/<int:event_id>', methods=['POST'])
def register_event(event_id):

    if 'user_id' not in session:
        flash("Please login first!", "error")
        return redirect(url_for('login'))

    if session.get('user_role') == 'admin':
        flash("Admins cannot book events!", "error")
        return redirect(url_for('dashboard'))

    conn = get__db_connection()

    try:
        conn.execute(
            """INSERT INTO registrations (user_id, event_id)
               VALUES (?, ?)""",
            (session['user_id'], event_id)
        )

        conn.commit()

        flash("Event booked successfully!", "success")

    except sqlite3.IntegrityError:
        flash("You have already booked this event!", "error")

    finally:
        conn.close()

    return redirect(url_for('dashboard'))


@app.route('/participants/<int:event_id>')
def participants(event_id):

    result = check_admin()

    if result:
        return result

    conn = get__db_connection()

    event = conn.execute(
        "SELECT * FROM events WHERE id = ?",
        (event_id,)
    ).fetchone()

    if event is None:
        conn.close()
        flash("Event not found!", "error")
        return redirect(url_for('dashboard'))

    participants = conn.execute(
        """
        SELECT users.name, users.email, users.phone
        FROM registrations
        JOIN users ON registrations.user_id = users.id
        WHERE registrations.event_id = ?
        """,
        (event_id,)
    ).fetchall()

    conn.close()

    return render_template(
        'participants.html',
        event=event,
        participants=participants
    )


@app.route('/admin', methods=['GET', 'POST'])
def admin_register():

    if request.method == 'POST':

        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        password = request.form['password']
        admin_code = request.form['admin_code']

        if admin_code != ADMIN_REGISTRATION_CODE:
            flash("Invalid admin registration code!", "error")
            return redirect(url_for('admin_register'))

        hashed_password = generate_password_hash(password)

        conn = get__db_connection()

        try:
            conn.execute(
                """INSERT INTO users
                   (name, email, phone, password, role)
                   VALUES (?, ?, ?, ?, ?)""",
                (name, email, phone, hashed_password, 'admin')
            )

            conn.commit()

            flash("Admin registered successfully! Please login.", "success")
            return redirect(url_for('login'))

        except sqlite3.IntegrityError:
            flash("Email already registered!", "error")

        finally:
            conn.close()

    return render_template('admin_register.html')

@app.route('/faq')
def faq():

    if 'user_id' not in session:
        flash("Please login first!", "error")
        return redirect(url_for('login'))

    return render_template('faq.html')




if __name__ == '__main__':
    app.run(debug=True)