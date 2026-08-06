import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session, declarative_base

from common import *
from utils import get_project_root
from config import config_manager

path = get_project_root() / "database" / (config_manager.get(DB_PATH)) # type: ignore

if not path.exists():
    os.makedirs(path.parent, exist_ok=True)

# 创建数据库引擎
engine = create_engine(f"sqlite:///{path}", echo=True)

# 创建ORM基类
Base = declarative_base()

# 创建线程安全的 Session 工厂
SessionLocal = scoped_session(sessionmaker(bind=engine))