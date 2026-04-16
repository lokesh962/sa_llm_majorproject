from database import engine, SessionLocal
from model import Base, User

print("Creating tables...")
Base.metadata.create_all(bind=engine)
print("Tables created successfully.")

print("Seeding default users...")
db = SessionLocal()
for username, password, role in [
    ("hr", "hr123", "hr"),
    ("user", "user123", "user"),
]:
    existing = db.query(User).filter(User.username == username).first()
    if not existing:
        db.add(User(username=username, password=password, role=role))

if db.dirty or db.new:
    db.commit()
    print("Default users inserted.")
else:
    print("Default users already exist.")
db.close()