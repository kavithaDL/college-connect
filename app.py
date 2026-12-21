import os
from urllib.parse import urlsplit

from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from flask_wtf.csrf import CSRFProtect

from database.database import create_tables, get_db_connection


app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "local-development-secret-change-before-deployment"
)

csrf = CSRFProtect(app)
# Create database tables when the application starts
create_tables()


# Home page
@app.route('/')
def home():
    return render_template('index.html')


# Student registration
@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        usn = request.form.get('usn', '').strip()
        password = request.form.get('password', '')

        if not name or not email or not usn or not password:
            return "Please fill in all fields."

        hashed_password = generate_password_hash(password)
        connection = get_db_connection()

        try:
            connection.execute(
                """
                INSERT INTO students (name, email, usn, password)
                VALUES (?, ?, ?, ?)
                """,
                (name, email, usn, hashed_password)
            )
            connection.commit()
            return redirect(url_for('login'))

        except Exception as error:
            connection.rollback()
            print("Registration Error:", error)
            return "Registration failed. Email or USN may already exist."

        finally:
            connection.close()

    return render_template('register.html')


# Student login
# Student login
@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        connection = get_db_connection()

        try:
            student = connection.execute(
                "SELECT * FROM students WHERE email = ?",
                (email,)
            ).fetchone()

            if student and check_password_hash(student['password'], password):

                # Preserve the requested page before clearing the session
                next_page = session.pop('next_page', None)

                session.clear()

                session['student_id'] = student['id']
                session['student_name'] = student['name']
                session['student_email'] = student['email']
                session['student_usn'] = student['usn']

                if next_page:
                    parsed_url = urlsplit(next_page)

                    if parsed_url.path.startswith('/') and not parsed_url.netloc:
                        return redirect(next_page)

                return redirect(url_for('dashboard'))

            return "Invalid email or password. Please try again."

        finally:
            connection.close()

    return render_template('login.html')

# Student Dashboard

# Student Dashboard
@app.route('/dashboard')
def dashboard():

    if 'student_id' not in session:
        return redirect(url_for('login'))

    connection = get_db_connection()

    try:
        # Fetch student details
        student = connection.execute(
            "SELECT name, email, usn FROM students WHERE id = ?",
            (session['student_id'],)
        ).fetchone()

        if student is None:
            return redirect(url_for('login'))

        # Count events
        event_count = connection.execute(
            "SELECT COUNT(*) FROM events"
        ).fetchone()[0]

        # Count internships
        internship_count = connection.execute(
            "SELECT COUNT(*) FROM internships"
        ).fetchone()[0]

        # Count notifications
        notification_count = connection.execute(
            "SELECT COUNT(*) FROM notifications"
        ).fetchone()[0]

        return render_template(
            'dashboard.html',
            student=student,
            event_count=event_count,
            internship_count=internship_count,
            notification_count=notification_count
        )

    finally:
        connection.close()


# Student logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))



# Admin dashboard
# Admin login
@app.route('/admin-login', methods=['GET', 'POST'])
def admin_login():

    if request.method == 'POST':

        username = request.form.get('username')
        password = request.form.get('password')

        admin_username = os.environ.get("ADMIN_USERNAME")
        admin_password = os.environ.get("ADMIN_PASSWORD")

        if username == admin_username and password == admin_password:
            session.clear()
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))

        return "Invalid admin username or password."

    return render_template('admin-login.html')

# Admin Dashboard
@app.route('/admin-dashboard')
def admin_dashboard():

    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    connection = get_db_connection()

    try:
        event_count = connection.execute(
            "SELECT COUNT(*) FROM events"
        ).fetchone()[0]

        internship_count = connection.execute(
            "SELECT COUNT(*) FROM internships"
        ).fetchone()[0]

        registration_count = connection.execute(
            "SELECT COUNT(*) FROM event_registrations"
        ).fetchone()[0]

        notification_count = connection.execute(
            "SELECT COUNT(*) FROM notifications"
        ).fetchone()[0]

        return render_template(
            'admin-dashboard.html',
            event_count=event_count,
            internship_count=internship_count,
            registration_count=registration_count,
            notification_count=notification_count
        )

    finally:
        connection.close()



# View event registrations (Admin)
@app.route('/admin-registrations')
def admin_registrations():

    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    connection = get_db_connection()

    try:
        registrations = connection.execute(
            """
            SELECT * FROM event_registrations
            ORDER BY id DESC
            """
        ).fetchall()

        return render_template(
            'admin-registrations.html',
            registrations=registrations
        )

    finally:
        connection.close()



# Admin logout
@app.route('/admin-logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('admin_login'))


# Events page
@app.route('/events')
def events():

    connection = get_db_connection()

    events = connection.execute(
        "SELECT * FROM events ORDER BY date"
    ).fetchall()

    connection.close()

    return render_template('events.html', events=events)


# Internships page
@app.route('/internships')
def internships():

    connection = get_db_connection()

    internships = connection.execute(
        "SELECT * FROM internships ORDER BY id DESC"
    ).fetchall()

    connection.close()

    return render_template('internships.html', internships=internships)


# Notifications page

# Notifications page
@app.route('/notifications')
def notifications():

    connection = get_db_connection()

    try:
        notifications = connection.execute(
            "SELECT * FROM notifications ORDER BY id DESC"
        ).fetchall()

        return render_template(
            'notifications.html',
            notifications=notifications
        )

    finally:
        connection.close()


# Add notification (Admin)
@app.route('/add-notification', methods=['GET', 'POST'])
def add_notification():

    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    if request.method == 'POST':

        title = request.form.get('title', '').strip()
        message = request.form.get('message', '').strip()
        date = request.form.get('date', '').strip()

        if not title or not message or not date:
            return "Please fill in all fields."

        connection = get_db_connection()

        try:
            connection.execute(
                """
                INSERT INTO notifications (title, message, date)
                VALUES (?, ?, ?)
                """,
                (title, message, date)
            )

            connection.commit()
            return "Notification added successfully!"

        finally:
            connection.close()

    return render_template('add-notification.html')



# Edit notification (Admin)
@app.route('/edit-notification/<int:id>', methods=['GET', 'POST'])
def edit_notification(id):

    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    connection = get_db_connection()

    try:
        notification = connection.execute(
            "SELECT * FROM notifications WHERE id = ?",
            (id,)
        ).fetchone()

        if not notification:
            return "Notification not found."

        if request.method == 'POST':

            title = request.form.get('title', '').strip()
            message = request.form.get('message', '').strip()
            date = request.form.get('date', '').strip()

            if not title or not message or not date:
                return "Please fill in all fields."

            connection.execute(
                """
                UPDATE notifications
                SET title = ?, message = ?, date = ?
                WHERE id = ?
                """,
                (title, message, date, id)
            )

            connection.commit()

            return redirect(url_for('notifications'))

        return render_template(
            'edit-notification.html',
            notification=notification
        )

    finally:
        connection.close()


# Delete notification (Admin)
@app.route('/delete-notification/<int:id>', methods=['POST'])
def delete_notification(id):

    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    connection = get_db_connection()

    try:
        connection.execute(
            "DELETE FROM notifications WHERE id = ?",
            (id,)
        )

        connection.commit()

        return redirect(url_for('notifications'))

    finally:
        connection.close()


# Add event
@app.route('/add-event', methods=['GET', 'POST'])
def add_event():

    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    if request.method == 'POST':

        name = request.form.get('name')
        category = request.form.get('category')
        date = request.form.get('date')
        venue = request.form.get('venue')
        description = request.form.get('description')

        connection = get_db_connection()

        try:
            connection.execute(
                """
                INSERT INTO events (name, category, date, venue, description)
                VALUES (?, ?, ?, ?, ?)
                """,
                (name, category, date, venue, description)
            )
            connection.commit()
            return "Event added successfully!"

        finally:
            connection.close()

    return render_template('add-event.html')


# Edit Event
@app.route('/edit-event/<int:id>', methods=['GET', 'POST'])
def edit_event(id):

    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    connection = get_db_connection()

    try:
        event = connection.execute(
            "SELECT * FROM events WHERE id = ?",
            (id,)
        ).fetchone()

        if event is None:
            return "Event not found!"

        if request.method == 'POST':

            name = request.form.get('name')
            category = request.form.get('category')
            date = request.form.get('date')
            venue = request.form.get('venue')
            description = request.form.get('description')

            connection.execute(
                """
                UPDATE events
                SET name = ?, category = ?, date = ?,
                    venue = ?, description = ?
                WHERE id = ?
                """,
                (name, category, date, venue, description, id)
            )

            connection.commit()

            return redirect(url_for('events'))

        return render_template('edit-event.html', event=event)

    finally:
        connection.close()



# Delete Event
@app.route('/delete-event/<int:id>', methods=['POST'])
def delete_event(id):

    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    connection = get_db_connection()

    try:
        connection.execute(
            "DELETE FROM events WHERE id = ?",
            (id,)
        )

        connection.commit()

        return redirect(url_for('events'))

    finally:
        connection.close()



# Add internship
@app.route('/add-internship', methods=['GET', 'POST'])
def add_internship():

    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    if request.method == 'POST':

        title = request.form.get('title')
        company = request.form.get('company')
        duration = request.form.get('duration')
        skills = request.form.get('skills')
        stipend = request.form.get('stipend')
        application_link = request.form.get('application_link')
        description = request.form.get('description')

        connection = get_db_connection()

        try:
            connection.execute(
                """
                INSERT INTO internships
                (title, company, duration, skills, stipend, application_link, description)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (title, company, duration, skills, stipend,
                 application_link, description)
            )
            connection.commit()
            return "Internship added successfully!"

        finally:
            connection.close()

    return render_template('add-internship.html')


# Edit Internship
@app.route('/edit-internship/<int:id>', methods=['GET', 'POST'])
def edit_internship(id):

    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    connection = get_db_connection()

    try:
        internship = connection.execute(
            "SELECT * FROM internships WHERE id = ?",
            (id,)
        ).fetchone()

        if internship is None:
            return "Internship not found!"

        if request.method == 'POST':

            title = request.form.get('title')
            company = request.form.get('company')
            duration = request.form.get('duration')
            skills = request.form.get('skills')
            stipend = request.form.get('stipend')
            application_link = request.form.get('application_link')
            description = request.form.get('description')

            connection.execute(
                """
                UPDATE internships
                SET title = ?, company = ?, duration = ?,
                    skills = ?, stipend = ?, application_link = ?,
                    description = ?
                WHERE id = ?
                """,
                (title, company, duration, skills, stipend,
                 application_link, description, id)
            )

            connection.commit()

            return redirect(url_for('internships'))

        return render_template('edit-internship.html',
                               internship=internship)

    finally:
        connection.close()
        
        
# Delete Internship
@app.route('/delete-internship/<int:id>', methods=['POST'])
def delete_internship(id):

    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    connection = get_db_connection()

    try:
        connection.execute(
            "DELETE FROM internships WHERE id = ?",
            (id,)
        )

        connection.commit()

        return redirect(url_for('internships'))

    finally:
        connection.close()



# Event registration

# Event Registration
@app.route('/event-registration', methods=['GET', 'POST'])
def event_registration():

    if 'student_id' not in session:
        event_name = request.args.get('event', '')

        session['next_page'] = url_for(
            'event_registration',
            event=event_name
        )

        return redirect(url_for('login'))

    connection = get_db_connection()

    try:
        # Get student details
        student = connection.execute(
            "SELECT * FROM students WHERE id = ?",
            (session['student_id'],)
        ).fetchone()

        if not student:
            session.clear()
            return redirect(url_for('login'))

        event_name = request.args.get('event', '')

        if request.method == 'POST':

            event_name = request.form.get(
                'event_name', ''
            ).strip()

            if not event_name:
                return "Please select a valid event."

            # Check duplicate registration
            existing_registration = connection.execute(
                """
                SELECT id FROM event_registrations
                WHERE event_name = ? AND usn = ?
                """,
                (event_name, student['usn'])
            ).fetchone()

            if existing_registration:
                return "You have already registered for this event!"

            # Insert new registration
            connection.execute(
                """
                INSERT INTO event_registrations
                (event_name, student_name, usn, email)
                VALUES (?, ?, ?, ?)
                """,
                (
                    event_name,
                    student['name'],
                    student['usn'],
                    student['email']
                )
            )

            connection.commit()

            return "Event registration successful!"

        return render_template(
            'event-registration.html',
            event_name=event_name,
            student_name=student['name'],
            usn=student['usn'],
            email=student['email']
        )

    finally:
        connection.close()



# My Event Registrations
@app.route('/my-registrations')
def my_registrations():

    if 'student_id' not in session:
        return redirect(url_for('login'))

    connection = get_db_connection()

    try:
        student = connection.execute(
            "SELECT usn FROM students WHERE id = ?",
            (session['student_id'],)
        ).fetchone()

        if not student:
            session.clear()
            return redirect(url_for('login'))

        registrations = connection.execute(
            """
            SELECT * FROM event_registrations
            WHERE usn = ?
            ORDER BY id DESC
            """,
            (student['usn'],)
        ).fetchall()

        return render_template(
            'my-registrations.html',
            registrations=registrations
        )

    finally:
        connection.close()


# Run application
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
