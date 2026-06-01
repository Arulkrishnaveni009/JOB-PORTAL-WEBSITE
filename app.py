import os
import sqlite3
from datetime import datetime, timedelta
from functools import wraps
from pathlib import Path
from urllib.parse import urlparse

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "job-portal-dev-secret-change-in-production")

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "job_portal.db"
UPLOAD_FOLDER = BASE_DIR / "uploads"
ALLOWED_EXTENSIONS = {"pdf", "doc", "docx"}
app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


@app.template_filter("link_display")
def link_display(url):
    """Short, professional display of an external URL."""
    if not url or url == "#":
        return "Official website"
    parsed = urlparse(url)
    host = parsed.netloc[4:] if parsed.netloc.startswith("www.") else parsed.netloc
    path = parsed.path.strip("/")
    if path:
        short_path = path if len(path) <= 36 else path[:33] + "..."
        return f"{host}/{short_path}"
    return host


@app.template_filter("link_host")
def link_host(url):
    if not url or url == "#":
        return ""
    parsed = urlparse(url)
    host = parsed.netloc
    return host[4:] if host.startswith("www.") else host


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


FREE_COURSES = [
    (
        "Introduction to Python Programming",
        "freeCodeCamp",
        "Programming",
        "25 hours",
        "Beginner",
        "https://www.freecodecamp.org/learn/scientific-computing-with-python/",
        "Learn Python fundamentals, data structures, and build small projects — completely free with certificate.",
    ),
    (
        "Responsive Web Design",
        "freeCodeCamp",
        "Web Development",
        "300 hours",
        "Beginner",
        "https://www.freecodecamp.org/learn/2022/responsive-web-design/",
        "Master HTML, CSS, Flexbox, Grid, and accessibility to build modern responsive websites.",
    ),
    (
        "CS50: Introduction to Computer Science",
        "Harvard / edX",
        "Computer Science",
        "12 weeks",
        "Beginner",
        "https://www.edx.org/learn/computer-science/harvard-university-cs50-s-introduction-to-computer-science",
        "Harvard's famous intro course covering algorithms, data structures, C, Python, SQL, and web basics.",
    ),
    (
        "Google Digital Garage — Fundamentals of Digital Marketing",
        "Google",
        "Marketing",
        "40 hours",
        "Beginner",
        "https://grow.google/intl/uk/digital-garage/",
        "Free certification course on SEO, social media, email marketing, and analytics.",
    ),
    (
        "SQL for Data Science",
        "Khan Academy",
        "Database",
        "8 hours",
        "Beginner",
        "https://www.khanacademy.org/computing/computer-programming/sql",
        "Learn to query databases with SELECT, JOIN, aggregation, and real-world examples.",
    ),
    (
        "JavaScript Algorithms and Data Structures",
        "freeCodeCamp",
        "Programming",
        "300 hours",
        "Intermediate",
        "https://www.freecodecamp.org/learn/javascript-algorithms-and-data-structures-v8/",
        "Deep dive into ES6, regex, debugging, basic data structures, and algorithm thinking.",
    ),
    (
        "Front-End Web Development with React",
        "Meta / Coursera (Audit Free)",
        "Web Development",
        "6 weeks",
        "Intermediate",
        "https://www.coursera.org/specializations/meta-front-end-developer",
        "Build UIs with React, version control with Git, and deploy front-end applications.",
    ),
    (
        "Introduction to Git and GitHub",
        "Google / Coursera (Audit Free)",
        "DevOps",
        "15 hours",
        "Beginner",
        "https://www.coursera.org/learn/introduction-git-github",
        "Version control essentials for team projects and open-source contribution.",
    ),
    (
        "Machine Learning Crash Course",
        "Google Developers",
        "AI / ML",
        "15 hours",
        "Intermediate",
        "https://developers.google.com/machine-learning/crash-course",
        "TensorFlow intro, training models, classification, and real-world ML workflows.",
    ),
    (
        "Career Preparation & Resume Writing",
        "Job Portal Academy",
        "Career Skills",
        "5 hours",
        "All Levels",
        "#",
        "Tips on resume formatting, interview preparation, and applying through our job portal effectively.",
    ),
]

PAID_COURSES = [
    (
        "Complete Python Bootcamp: Zero to Hero",
        "Udemy",
        "Programming",
        "22 hours",
        "All Levels",
        "https://www.udemy.com/course/complete-python-bootcamp/",
        "Master Python 3, OOP, games, apps, and automation with projects and certificate of completion.",
        1,
        "₹1,299",
    ),
    (
        "AWS Certified Solutions Architect",
        "Coursera",
        "Cloud Computing",
        "12 weeks",
        "Intermediate",
        "https://www.coursera.org/professional-certificates/aws-cloud-solutions-architect",
        "Prepare for AWS certification with hands-on labs, architecture design, and exam readiness.",
        1,
        "₹2,499",
    ),
    (
        "The Complete Full Stack Web Development",
        "Udemy",
        "Web Development",
        "65 hours",
        "Intermediate",
        "https://www.udemy.com/course/the-complete-web-development-bootcamp/",
        "HTML, CSS, JavaScript, Node, React, MongoDB — build 16+ real-world portfolio projects.",
        1,
        "₹3,499",
    ),
    (
        "Data Science & Machine Learning A-Z",
        "Udemy",
        "Data Science",
        "40 hours",
        "Intermediate",
        "https://www.udemy.com/course/datascience/",
        "Python, pandas, visualization, regression, classification, and deployment for analysts.",
        1,
        "₹2,999",
    ),
    (
        "UI/UX Design Specialization",
        "Coursera",
        "Design",
        "6 months",
        "Beginner",
        "https://www.coursera.org/specializations/ui-ux-design",
        "User research, wireframes, prototyping in Figma, and usability testing for product design.",
        1,
        "₹1,799",
    ),
    (
        "Cybersecurity Fundamentals Professional",
        "IBM / Coursera",
        "Cybersecurity",
        "8 weeks",
        "Intermediate",
        "https://www.coursera.org/professional-certificates/ibm-cybersecurity-analyst",
        "Network security, threat intelligence, incident response, and SOC analyst career path.",
        1,
        "₹2,199",
    ),
    (
        "Digital Marketing Pro Certificate",
        "LinkedIn Learning",
        "Marketing",
        "20 hours",
        "Intermediate",
        "https://www.linkedin.com/learning/paths/become-a-digital-marketing-specialist",
        "SEO, PPC, analytics, content strategy, and campaign management for professionals.",
        1,
        "₹1,499",
    ),
    (
        "Java Programming Masterclass",
        "Udemy",
        "Programming",
        "80 hours",
        "Beginner",
        "https://www.udemy.com/course/java-the-complete-java-developer-course/",
        "Core Java, collections, multithreading, Spring basics, and interview preparation.",
        1,
        "₹1,899",
    ),
    (
        "Project Management Professional (PMP) Prep",
        "Simplilearn",
        "Business",
        "10 weeks",
        "Advanced",
        "https://www.simplilearn.com/pmp-certification-training-course",
        "Agile, waterfall, risk management, and PMP exam simulation with expert mentors.",
        1,
        "₹4,999",
    ),
    (
        "Job Portal Premium: Interview Mastery",
        "Job Portal Academy",
        "Career Skills",
        "12 hours",
        "All Levels",
        "#",
        "Mock interviews, salary negotiation, ATS resume review, and recruiter Q&A sessions.",
        1,
        "₹999",
    ),
]


def _course_row(course_tuple):
    """Normalize 7-tuple (free) or 9-tuple (paid) for INSERT."""
    if len(course_tuple) == 7:
        return (*course_tuple, 0, "Free")
    return course_tuple


def init_db():
    conn = get_db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            company TEXT NOT NULL,
            description TEXT NOT NULL,
            recruiter_id INTEGER NOT NULL,
            posted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (recruiter_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            job_id INTEGER NOT NULL,
            resume TEXT NOT NULL,
            status TEXT DEFAULT 'Applied',
            applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
            UNIQUE (user_id, job_id)
        );

        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            provider TEXT NOT NULL,
            category TEXT NOT NULL,
            duration TEXT NOT NULL,
            level TEXT NOT NULL,
            link TEXT NOT NULL,
            description TEXT NOT NULL,
            is_paid INTEGER DEFAULT 0,
            price TEXT DEFAULT 'Free'
        );
        """
    )

    job_cols = [row[1] for row in conn.execute("PRAGMA table_info(jobs)").fetchall()]
    if "posted_at" not in job_cols:
        conn.execute(
            "ALTER TABLE jobs ADD COLUMN posted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
        )
        conn.execute(
            "UPDATE jobs SET posted_at = CURRENT_TIMESTAMP WHERE posted_at IS NULL"
        )

    course_cols = [row[1] for row in conn.execute("PRAGMA table_info(courses)").fetchall()]
    if "is_paid" not in course_cols:
        conn.execute("ALTER TABLE courses ADD COLUMN is_paid INTEGER DEFAULT 0")
        conn.execute("ALTER TABLE courses ADD COLUMN price TEXT DEFAULT 'Free'")
        conn.execute("UPDATE courses SET is_paid = 0, price = 'Free' WHERE price IS NULL")

    course_count = conn.execute("SELECT COUNT(*) AS c FROM courses").fetchone()["c"]
    if course_count == 0:
        all_courses = [_course_row(c) for c in FREE_COURSES] + list(PAID_COURSES)
        conn.executemany(
            """
            INSERT INTO courses (title, provider, category, duration, level, link, description, is_paid, price)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            all_courses,
        )
    else:
        paid_count = conn.execute(
            "SELECT COUNT(*) AS c FROM courses WHERE is_paid = 1"
        ).fetchone()["c"]
        if paid_count == 0:
            conn.executemany(
                """
                INSERT INTO courses (title, provider, category, duration, level, link, description, is_paid, price)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                PAID_COURSES,
            )

    conn.commit()
    conn.close()


def fetch_recent_jobs(conn, limit=None):
    query = """
        SELECT j.*, u.name AS recruiter_name
        FROM jobs j
        JOIN users u ON j.recruiter_id = u.id
        ORDER BY j.posted_at DESC, j.id DESC
    """
    if limit:
        query += f" LIMIT {int(limit)}"
    return conn.execute(query).fetchall()


def prepare_jobs(jobs):
    enriched = []
    now = datetime.now()
    for job in jobs:
        row = dict(job)
        posted_at = row.get("posted_at") or ""
        row["posted_display"] = posted_at[:10] if len(posted_at) >= 10 else "Recently"
        try:
            dt = datetime.strptime(posted_at[:19], "%Y-%m-%d %H:%M:%S")
            row["is_new"] = (now - dt) < timedelta(days=7)
        except (ValueError, TypeError):
            row["is_new"] = True
        enriched.append(row)
    return enriched


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def login_required(role=None):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in to continue.", "error")
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                flash("You do not have permission to access that page.", "error")
                if session.get("role") == "recruiter":
                    return redirect(url_for("recruiter_dashboard"))
                return redirect(url_for("seeker_dashboard"))
            return view(*args, **kwargs)

        return wrapped

    return decorator


def get_home_data(conn):
    jobs = prepare_jobs(fetch_recent_jobs(conn))
    free_courses = conn.execute(
        "SELECT * FROM courses WHERE is_paid = 0 ORDER BY category, title"
    ).fetchall()
    paid_courses = conn.execute(
        "SELECT * FROM courses WHERE is_paid = 1 ORDER BY category, title"
    ).fetchall()
    categories = [
        row["category"]
        for row in conn.execute(
            "SELECT DISTINCT category FROM courses ORDER BY category"
        ).fetchall()
    ]
    job_count = conn.execute("SELECT COUNT(*) AS c FROM jobs").fetchone()["c"]
    user_count = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
    free_count = len(free_courses)
    paid_count = len(paid_courses)
    course_count = free_count + paid_count
    return (
        jobs,
        free_courses,
        paid_courses,
        categories,
        job_count,
        user_count,
        course_count,
        free_count,
        paid_count,
    )


@app.route("/")
def index():
    conn = get_db()
    (
        jobs,
        free_courses,
        paid_courses,
        categories,
        job_count,
        user_count,
        course_count,
        free_count,
        paid_count,
    ) = get_home_data(conn)
    conn.close()
    return render_template(
        "index.html",
        jobs=jobs,
        free_courses=free_courses,
        paid_courses=paid_courses,
        categories=categories,
        job_count=job_count,
        user_count=user_count,
        course_count=course_count,
        free_count=free_count,
        paid_count=paid_count,
    )


@app.route("/jobs")
def job_list():
    return redirect(url_for("index") + "#recent-jobs")


@app.route("/courses")
def course_list():
    return redirect(url_for("index") + "#courses-panel")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/how-it-works")
def how_it_works():
    return render_template("how_it_works.html")


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        message = request.form.get("message", "").strip()
        if not all([name, email, message]):
            flash("Please fill in all contact fields.", "error")
        else:
            flash("Thank you! Your message has been received. We will reply soon.", "success")
            return redirect(url_for("contact"))
    return render_template("contact.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "")

        if not all([name, email, password, role]):
            flash("All fields are required.", "error")
            return render_template("register.html")

        if role not in ("recruiter", "seeker"):
            flash("Please select a valid role.", "error")
            return render_template("register.html")

        if len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
            return render_template("register.html")

        hashed = generate_password_hash(password)
        try:
            conn = get_db()
            conn.execute(
                "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                (name, email, hashed, role),
            )
            conn.commit()
            conn.close()
            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("This email is already registered. Try logging in.", "error")
        except Exception:
            flash("Registration failed. Please try again.", "error")
        return render_template("register.html")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Email and password are required.", "error")
            return render_template("login.html")

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["email"] = user["email"]
            session["role"] = user["role"]
            flash(f"Welcome back, {user['name']}!", "success")
            if user["role"] == "recruiter":
                return redirect(url_for("recruiter_dashboard"))
            return redirect(url_for("seeker_dashboard"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))


@app.route("/recruiter", methods=["GET", "POST"])
@login_required(role="recruiter")
def recruiter_dashboard():
    conn = get_db()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        company = request.form.get("company", "").strip()
        description = request.form.get("description", "").strip()

        if not all([title, company, description]):
            flash("All job fields are required.", "error")
        else:
            conn.execute(
                "INSERT INTO jobs (title, company, description, recruiter_id) VALUES (?, ?, ?, ?)",
                (title, company, description, session["user_id"]),
            )
            conn.commit()
            flash("Job posted successfully.", "success")

    jobs = conn.execute(
        "SELECT * FROM jobs WHERE recruiter_id = ? ORDER BY id DESC",
        (session["user_id"],),
    ).fetchall()

    jobs_with_apps = []
    for job in jobs:
        applications = conn.execute(
            """
            SELECT a.id, a.status, a.resume, a.applied_at,
                   u.name AS applicant_name, u.email AS applicant_email
            FROM applications a
            JOIN users u ON a.user_id = u.id
            WHERE a.job_id = ?
            ORDER BY a.applied_at DESC
            """,
            (job["id"],),
        ).fetchall()
        jobs_with_apps.append({"job": job, "applications": applications})

    conn.close()
    return render_template("recruiter.html", jobs=jobs_with_apps)


@app.route("/recruiter/application/<int:app_id>/status", methods=["POST"])
@login_required(role="recruiter")
def update_application_status(app_id):
    status = request.form.get("status", "")
    if status not in ("Applied", "Shortlisted", "Rejected"):
        flash("Invalid status.", "error")
        return redirect(url_for("recruiter_dashboard"))

    conn = get_db()
    application = conn.execute(
        """
        SELECT a.id FROM applications a
        JOIN jobs j ON a.job_id = j.id
        WHERE a.id = ? AND j.recruiter_id = ?
        """,
        (app_id, session["user_id"]),
    ).fetchone()

    if application:
        conn.execute("UPDATE applications SET status = ? WHERE id = ?", (status, app_id))
        conn.commit()
        flash("Application status updated.", "success")
    else:
        flash("Application not found.", "error")

    conn.close()
    return redirect(url_for("recruiter_dashboard"))


@app.route("/recruiter/resume/<path:filename>")
@login_required(role="recruiter")
def download_resume(filename):
    conn = get_db()
    allowed = conn.execute(
        """
        SELECT a.resume FROM applications a
        JOIN jobs j ON a.job_id = j.id
        WHERE a.resume = ? AND j.recruiter_id = ?
        """,
        (filename, session["user_id"]),
    ).fetchone()
    conn.close()

    if not allowed:
        flash("Resume not found.", "error")
        return redirect(url_for("recruiter_dashboard"))

    return send_from_directory(app.config["UPLOAD_FOLDER"], filename, as_attachment=True)


@app.route("/seeker", methods=["GET", "POST"])
@login_required(role="seeker")
def seeker_dashboard():
    conn = get_db()

    if request.method == "POST":
        job_id = request.form.get("job_id")
        file = request.files.get("resume")

        if not job_id:
            flash("Invalid job selection.", "error")
        elif not file or file.filename == "":
            flash("Please upload a resume.", "error")
        elif not allowed_file(file.filename):
            flash("Allowed formats: PDF, DOC, DOCX.", "error")
        else:
            job = conn.execute("SELECT id FROM jobs WHERE id = ?", (job_id,)).fetchone()
            if not job:
                flash("Job not found.", "error")
            else:
                existing = conn.execute(
                    "SELECT id FROM applications WHERE user_id = ? AND job_id = ?",
                    (session["user_id"], job_id),
                ).fetchone()
                if existing:
                    flash("You have already applied for this job.", "error")
                else:
                    filename = secure_filename(file.filename)
                    unique_name = f"{session['user_id']}_{job_id}_{filename}"
                    filepath = UPLOAD_FOLDER / unique_name
                    file.save(filepath)
                    conn.execute(
                        "INSERT INTO applications (user_id, job_id, resume) VALUES (?, ?, ?)",
                        (session["user_id"], job_id, unique_name),
                    )
                    conn.commit()
                    flash("Application submitted successfully.", "success")

    jobs = fetch_recent_jobs(conn)

    my_apps = {
        row["job_id"]: row["status"]
        for row in conn.execute(
            "SELECT job_id, status FROM applications WHERE user_id = ?",
            (session["user_id"],),
        ).fetchall()
    }

    conn.close()
    return render_template("seeker.html", jobs=jobs, my_apps=my_apps)


init_db()

if __name__ == "__main__":
    UPLOAD_FOLDER.mkdir(exist_ok=True)
    app.run(debug=True, port=5000)
