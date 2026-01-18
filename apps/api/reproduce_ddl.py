import asyncio
from sqlalchemy.schema import CreateTable
from sqlalchemy.dialects import postgresql
from app.models.user import User
from app.database import engine

def print_ddl():
    print(CreateTable(User.__table__).compile(dialect=postgresql.dialect()))

if __name__ == "__main__":
    print_ddl()
