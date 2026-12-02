import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-later")

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "mysql+pymysql://smartgrid:smartgrid123@localhost:3306/smartgridops"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
