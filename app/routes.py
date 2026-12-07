import os
from functools import wraps
from flask import (
    Blueprint, render_template, redirect, url_for,
    flash, request, current_app
)
from flask_login import (
    login_user, logout_user, login_required, current_user
)
from werkzeug.utils import secure_filename

from app import db
from app.models import User, Student
from app.forms import RegistrationForm, LoginForm, StudentForm, ProfileForm

main = Blueprint('main', __name__)


# Admin-only access
def admin_required(func):
    @wraps(func)
    @login_required
    def decorated_function(*args, **kwargs):
        if current_user.role != 'admin':
            flash('Admin permission required.')
            return redirect(url_for('main.dashboard'))
        return func(*args, **kwargs)
    return decorated_function


@main.route('/')
def home():
    return render_template('index.html')


# Registration
@main.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()

    if form.validate_on_submit():
        existing_user = User.query.filter_by(email=form.email.data).first()

        if existing_user:
            flash('Email already registered.')
        else:
            user = User(email=form.email.data)

            user.set_password(form.password.data)

            # First registered account becomes admin
            if User.query.count() == 0:
                user.role = 'admin'
            else:
                user.role = 'viewer'

            db.session.add(user)
            db.session.commit()

            flash('Registration successful!')
            return redirect(url_for('main.login'))

    return render_template('register.html', form=form)


# Login
@main.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()

    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()

        if user and user.check_password(form.password.data):
            login_user(user)
            flash('Login successful!')
            return redirect(url_for('main.dashboard'))

        flash('Invalid email or password.')

    return render_template('login.html', form=form)


# Logout
@main.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have logged out.')
    return redirect(url_for('main.login'))


# Dashboard
@main.route('/dashboard')
@login_required
def dashboard():
    students = Student.query.order_by(Student.full_name).all()
    return render_template('dashboard.html', students=students)


# Add student (admin only)
@main.route('/add_student', methods=['GET', 'POST'])
@admin_required
def add_student():
    form = StudentForm()

    if form.validate_on_submit():
        student = Student(
            full_name=form.full_name.data,
            email=form.email.data
        )

        db.session.add(student)
        db.session.commit()

        flash('Student added successfully!')
        return redirect(url_for('main.dashboard'))

    return render_template('add_student.html', form=form)


# Delete student (admin only)
@main.route('/delete_student/<int:student_id>')
@admin_required
def delete_student(student_id):
    student = db.session.get(Student, student_id)

    if student:
        db.session.delete(student)
        db.session.commit()
        flash('Student deleted successfully.')

    return redirect(url_for('main.dashboard'))


# Profile management
@main.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    form = ProfileForm()

    if form.validate_on_submit():
        current_user.display_name = form.display_name.data

        file = request.files.get('profile_image')

        if file and file.filename:
            allowed_extensions = {'jpg', 'jpeg', 'png'}
            extension = file.filename.rsplit('.', 1)[-1].lower()

            allowed_mimes = {'image/jpeg', 'image/png'}

            if extension not in allowed_extensions or file.mimetype not in allowed_mimes:
                flash('Only JPG, JPEG, and PNG images are allowed.')
                return redirect(url_for('main.profile'))

            filename = secure_filename(file.filename)

            upload_folder = os.path.join(
                current_app.static_folder, 'uploads'
            )
            os.makedirs(upload_folder, exist_ok=True)

            file.save(os.path.join(upload_folder, filename))
            current_user.image_filename = filename

        db.session.commit()
        flash('Profile updated successfully!')
        return redirect(url_for('main.profile'))

    form.display_name.data = current_user.display_name or ''

    return render_template('profile.html', form=form, user=current_user)