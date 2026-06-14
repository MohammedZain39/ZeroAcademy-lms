
from flask_sqlalchemy import SQLAlchemy
import os
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, redirect, session


app = Flask(__name__)
app.secret_key = "your_secret_key_123"

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))
    role = db.Column(db.String(20))


class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)    

@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        user = User.query.filter_by(
            username=username,
            password=password
        ).first()

        if user:

            session["user_id"] = user.id
            session["role"] = user.role
            session["username"] = user.username

            if user.role == "admin":
                return redirect("/admin")

            return redirect("/dashboard")

        return "Invalid Login"

    return render_template("login.html")

@app.route("/admin")
def admin():

    if "user_id" not in session:
        return redirect("/")

    if session.get("role") != "admin":
        return redirect("/dashboard")

    courses = Course.query.all()

    return render_template(
        "admin.html",
        courses=courses
    )


@app.route("/add_course", methods=["POST"])
def add_course():

    if session.get("role") != "admin":
        return "Access Denied"

    course_name = request.form["course_name"]

    course = Course(name=course_name)

    db.session.add(course)
    db.session.commit()

    return redirect("/admin")

class Section(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(db.String(200))

    course_id = db.Column(
        db.Integer,
        db.ForeignKey('course.id')
    )

class Video(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(db.String(200))

    filename = db.Column(db.String(300))

    section_id = db.Column(
        db.Integer,
        db.ForeignKey('section.id')
    )

class SectionAccess(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer)

    section_id = db.Column(db.Integer)

    unlocked = db.Column(
        db.Boolean,
        default=False
    )



@app.route("/course/<int:course_id>")
def course_details(course_id):

    if "user_id" not in session:
        return redirect("/")

    course = Course.query.get_or_404(course_id)

    if session.get("role") == "admin":

        sections = Section.query.filter_by(
            course_id=course_id
        ).all()

    else:

        unlocked_ids = [
            access.section_id
            for access in SectionAccess.query.filter_by(
                user_id=session["user_id"],
                unlocked=True
            ).all()
        ]

        sections = Section.query.filter(
            Section.course_id == course_id,
            Section.id.in_(unlocked_ids)
        ).all()

    return render_template(
        "course.html",
        course=course,
        sections=sections
    )

@app.route("/add_section", methods=["POST"])
def add_section():

    if session.get("role") != "admin":
        return "Access Denied"

    title = request.form["section_title"]

    course_id = request.form["course_id"]

    section = Section(
        title=title,
        course_id=course_id
    )

    db.session.add(section)
    db.session.commit()

    return redirect(
        f"/course/{course_id}"
    )

@app.route("/add_video", methods=["POST"])
def add_video():

    if session.get("role") != "admin":
        return "Access Denied"

    title = request.form["title"]

    section_id = request.form["section_id"]

    file = request.files["video"]

    filename = secure_filename(file.filename)

    file.save(
        os.path.join(
            "static/videos",
            filename
        )
    )

    video = Video(
        title=title,
        filename=filename,
        section_id=section_id
    )

    db.session.add(video)
    db.session.commit()

    return redirect(
        f"/section/{section_id}"
    )



@app.route("/watch/<int:section_id>")
def watch_video(section_id):

    if "user_id" not in session:
        return redirect("/")

    section = Section.query.get_or_404(section_id)

    return render_template(
        "section.html",
        section=section
    )

@app.route("/watch_video/<int:video_id>")
def watch_video_page(video_id):

    if "user_id" not in session:
        return redirect("/")

    video = Video.query.get_or_404(video_id)

    return render_template(
        "watch.html",
        video=video
    )


@app.route("/upload_video/<int:section_id>", methods=["POST"])
def upload_video(section_id):

    video = request.files["video"]

    filename = secure_filename(video.filename)

    save_path = os.path.join(
        "static",
        "videos",
        filename
    )

    video.save(save_path)

    section = Section.query.get(section_id)

    section.video_file = filename

    db.session.commit()

    return redirect(
        f"/course/{section.course_id}"
    )


@app.route("/section/<int:section_id>")
def section_page(section_id):

    if "user_id" not in session:
        return redirect("/")

    section = Section.query.get_or_404(section_id)

    videos = Video.query.filter_by(
        section_id=section_id
    ).all()

    return render_template(
        "section.html",
        section=section,
        videos=videos
    )

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect("/")

    courses = Course.query.all()

    return render_template(
        "dashboard.html",
        courses=courses
    )


@app.route("/delete_video/<int:video_id>")
def delete_video(video_id):

    if session.get("role") != "admin":
        return "Access Denied"

    video = Video.query.get_or_404(video_id)

    section_id = video.section_id

    db.session.delete(video)
    db.session.commit()

    return redirect(
        f"/section/{section_id}"
    )


@app.route("/delete_section/<int:section_id>")
def delete_section(section_id):

    if session.get("role") != "admin":
        return "Access Denied"

    section = Section.query.get_or_404(section_id)

    course_id = section.course_id

    videos = Video.query.filter_by(
        section_id=section_id
    ).all()

    for video in videos:
        db.session.delete(video)

    db.session.delete(section)

    db.session.commit()

    return redirect(
        f"/course/{course_id}"
    )



@app.route("/delete_course/<int:course_id>")
def delete_course(course_id):

    if session.get("role") != "admin":
        return "Access Denied"

    course = Course.query.get_or_404(course_id)

    sections = Section.query.filter_by(
        course_id=course_id
    ).all()

    for section in sections:

        videos = Video.query.filter_by(
            section_id=section.id
        ).all()

        for video in videos:
            db.session.delete(video)

        db.session.delete(section)

    db.session.delete(course)

    db.session.commit()

    return redirect("/admin")



@app.route("/unlock_section/<int:user_id>/<int:section_id>")
def unlock_section(user_id, section_id):

    if session.get("role") != "admin":
        return "Access Denied"

    existing = SectionAccess.query.filter_by(
        user_id=user_id,
        section_id=section_id
    ).first()

    if not existing:

        access = SectionAccess(
            user_id=user_id,
            section_id=section_id,
            unlocked=True
        )

        db.session.add(access)
        db.session.commit()

    return redirect(
        f"/manage_access/{section_id}"
    )



@app.route("/lock_section/<int:user_id>/<int:section_id>")
def lock_section(user_id, section_id):

    if session.get("role") != "admin":
        return "Access Denied"

    access = SectionAccess.query.filter_by(
        user_id=user_id,
        section_id=section_id
    ).first()

    if access:

        db.session.delete(access)
        db.session.commit()

    return redirect(
        f"/manage_access/{section_id}"
    )



@app.route("/manage_access/<int:section_id>")
def manage_access(section_id):

    section = Section.query.get_or_404(section_id)

    course = Course.query.get(section.course_id)

    students = User.query.filter_by(
        role="student"
    ).all()

    return render_template(
        "manage_access.html",
        section=section,
        course=course,
        students=students,
        SectionAccess=SectionAccess
    )


@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")


@app.after_request
def add_header(response):

    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"

    return response

if __name__ == "__main__":

    with app.app_context():
        db.create_all()

    app.run(debug=True)