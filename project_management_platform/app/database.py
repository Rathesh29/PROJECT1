from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Indha URL ungaloda PostgreSQL details-a poruthu maarum
SQLALCHEMY_DATABASE_URL = "postgresql://postgres:Rathesh%40123@localhost/project_db"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()