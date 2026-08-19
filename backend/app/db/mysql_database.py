import urllib.parse
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import settings

encoded_password = urllib.parse.quote_plus(settings.MYSQL_PASSWORD)
MYSQL_URL = f"mysql+pymysql://{settings.MYSQL_USER}:{encoded_password}@{settings.MYSQL_SERVER}/{settings.MYSQL_DATABASE}"

mysql_engine = create_engine(
    MYSQL_URL,
    echo=False,
    pool_pre_ping=True,
    connect_args={"connect_timeout": 3}
)

MySQLSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=mysql_engine)

MySQLBase = declarative_base()

def get_mysql_db():
    db = MySQLSessionLocal()
    try:
        yield db
    finally:
        db.close()
