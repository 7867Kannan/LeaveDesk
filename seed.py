from app.database import SessionLocal
from app.models import User
from app.security import hash_password


def seed_users():
    db = SessionLocal()

    try:
        # Check whether the manager already exists
        manager = db.query(User).filter(
            User.email == "priya.manager@leavedesk.test"
        ).first()

        # Create manager if not present
        if manager is None:
            manager = User(
                name="Priya Manager",
                email="priya.manager@leavedesk.test",
                password_hash=hash_password("Manager@123"),
                role="manager",
                manager_id=None
            )

            db.add(manager)
            db.flush()

        # Employee details
        employees = [
            {
                "name": "Arjun Employee",
                "email": "arjun@leavedesk.test",
                "password": "Employee@123"
            },
            {
                "name": "Meera Employee",
                "email": "meera@leavedesk.test",
                "password": "Employee@123"
            }
        ]

        # Create employees if they do not exist
        for employee in employees:

            existing_user = db.query(User).filter(
                User.email == employee["email"]
            ).first()

            if existing_user is None:
                new_user = User(
                    name=employee["name"],
                    email=employee["email"],
                    password_hash=hash_password(
                        employee["password"]
                    ),
                    role="employee",
                    manager_id=manager.id
                )

                db.add(new_user)

        db.commit()

        print("Database seeding completed successfully!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_users()