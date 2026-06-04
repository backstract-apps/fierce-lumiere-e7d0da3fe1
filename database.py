

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

engine = create_engine(
     "sqlite+libsql:///embedded.db",
     connect_args={
         "sync_url": "libsql://coll-74d7f84a0f6a4cd88562234cdbaa126e-mayson.aws-ap-south-1.turso.io",
         "auth_token": "eyJhbGciOiJFZERTQSIsInR5cCI6IkpXVCJ9.eyJpYXQiOjE3ODA1NzkzMDgsInAiOnsicm9hIjp7Im5zIjpbIjAxOWU5MmNjLTA3MDEtNzNkOS04ZTIyLTY1ZTQ0ZWFmY2MxMSJdfSwicnciOnsibnMiOlsiMDE5ZTkyY2MtMDcwMS03M2Q5LThlMjItNjVlNDRlYWZjYzExIl19fSwicmlkIjoiZTgzNDVjNTgtZjAzZi00OTc0LTljYWEtZTdjZGU3NzA2NDVkIn0.iaQK4PvjYuEVOulFb5J7pMYhnRUSVfSqACpfkdgZoIJCTD-mSapL-tLzBLsOlJhWumEK3qpDe8t1afTmKaGIAg",
     },
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, expire_on_commit=False)
Base = declarative_base()

