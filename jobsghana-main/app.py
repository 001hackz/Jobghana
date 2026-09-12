import os

from flask import Flask, flash, redirect, render_template, request, session, url_for
from flask_login import LoginManager, current_user, login_required, login_user, logout_user
from sqlalchemy import text
from werkzeug.security import check_password_hash, generate_password_hash

from models import Job, User, db

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "super-secret-key-change-this")
base_dir = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(base_dir, "jobs.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)
login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None


with app.app_context():
    db.create_all()
    with db.engine.connect() as conn:
        user_columns = {row[1] for row in conn.execute(text("PRAGMA table_info('user')"))}
        job_columns = {row[1] for row in conn.execute(text("PRAGMA table_info('job')"))}
    if "role" not in user_columns:
        with db.engine.begin() as conn:
            conn.execute(text("ALTER TABLE user ADD COLUMN role TEXT DEFAULT 'job_seeker'"))
    if "is_employer" not in user_columns:
        with db.engine.begin() as conn:
            conn.execute(text("ALTER TABLE user ADD COLUMN is_employer BOOLEAN DEFAULT 0"))
    if "user_id" not in job_columns:
        with db.engine.begin() as conn:
            conn.execute(text("ALTER TABLE job ADD COLUMN user_id INTEGER"))


@app.route("/")
def home():
    jobs = Job.query.order_by(Job.date_posted.desc()).limit(10).all()
    return render_template("home.html", jobs=jobs)


@app.route("/jobs")
def jobs():
    return render_template("jobs.html", jobs=Job.query.order_by(Job.date_posted.desc()).all())


@app.route("/job/<int:job_id>")
def job_details(job_id):
    return render_template("job_details.html", job=Job.query.get_or_404(job_id))


@app.route("/job/<int:job_id>/apply", methods=["POST"])
@login_required
def apply_job(job_id):
    Job.query.get_or_404(job_id)
    flash("Applications will be available soon. Please contact the employer directly for now.", "success")
    return redirect(url_for("job_details", job_id=job_id))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")
        role = request.form.get("role")
        if not name or not email or not password or not role:
            flash("Please fill in all fields", "error")
            return redirect(url_for("register"))
        if User.query.filter_by(email=email).first():
            flash("Email already registered", "error")
            return redirect(url_for("register"))
        user = User(
            name=name,
            email=email,
            password=generate_password_hash(password),
            role=role,
            is_employer=(role == "employer"),
        )
        db.session.add(user)
        db.session.commit()
        flash("Registration successful. Please login.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        user = User.query.filter_by(email=email).first()
        if not user or not password or not check_password_hash(user.password, password):
            flash("Invalid email or password", "error")
            return redirect(url_for("login"))
        login_user(user)
        session["user_id"] = user.id
        session["is_employer"] = user.is_employer
        session["user_name"] = user.name
        flash("Logged in successfully", "success")
        return redirect(url_for("dashboard" if user.is_employer or user.role == "employer" else "jobs"))
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    session.clear()
    flash("Logged out successfully", "success")
    return redirect(url_for("home"))


@app.route("/post-job", methods=["GET", "POST"])
@login_required
def post_job():
    if not (current_user.is_employer or current_user.role == "employer"):
        flash("Employers only. Please login.", "error")
        return redirect(url_for("login"))
    if request.method == "POST":
        title = request.form.get("title")
        company = request.form.get("company")
        location = request.form.get("location")
        description = request.form.get("description")
        if not title or not company or not location or not description:
            flash("Please fill in all required job fields", "error")
            return redirect(url_for("post_job"))
        db.session.add(Job(
            title=title,
            company=company,
            location=location,
            description=description,
            requirements=request.form.get("requirements") or "",
            user_id=current_user.id,
        ))
        db.session.commit()
        flash("Job posted successfully", "success")
        return redirect(url_for("dashboard"))
    return render_template("post_job.html")


@app.route("/dashboard")
@login_required
def dashboard():
    user = current_user
    user_role = user.role or ("employer" if user.is_employer else "job_seeker")
    jobs_list = (
        Job.query.filter_by(user_id=user.id).order_by(Job.date_posted.desc()).all()
        if user_role == "employer"
        else Job.query.order_by(Job.date_posted.desc()).limit(12).all()
    )
    return render_template("dashboard.html", jobs=jobs_list, user=user, applications=[], user_role=user_role)


if __name__ == "__main__":
    app.run(debug=True)
