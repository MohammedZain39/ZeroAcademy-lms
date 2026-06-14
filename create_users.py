from app import app, db, User

with app.app_context():

    users = [
        ("admin", "admin123", "admin"),
        ("Thanushka", "thanushka123", "student"),
        ("Sarayu", "sarayu123", "student"),
        ("Gayathri", "gayathri123", "student"),
        ("Ramya", "ramya123", "student"),
        ("Zain", "zain123", "student")
    ]

    for username, password, role in users:

        if not User.query.filter_by(username=username).first():

            user = User(
                username=username,
                password=password,
                role=role
            )

            db.session.add(user)

    db.session.commit()

    print("Users created")