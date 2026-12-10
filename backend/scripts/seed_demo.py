"""Standalone demo-seed script: python scripts/seed_demo.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal, init_db
from app.seed_data import DEMO_PROJECT_NAME, seed_demo

if __name__ == "__main__":
    init_db()
    db = SessionLocal()
    try:
        project = seed_demo(db)
        print(f"Demo project ready: id={project.id} name={DEMO_PROJECT_NAME!r}")
    finally:
        db.close()
