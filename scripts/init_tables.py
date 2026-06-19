"""Initialize database tables from SQLAlchemy models."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db.session import init_db_sync

print("Initializing database tables...")
init_db_sync()
print("All tables created successfully!")
