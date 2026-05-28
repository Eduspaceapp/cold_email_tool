import psycopg2, os

from dotenv import load_dotenv
load_dotenv()

def connect_db():
    
    conn = psycopg2.connect(
            host= os.getenv("host"),
            dbname= os.getenv("dbname"),
            user= os.getenv("user"),
            password= os.getenv("password"),
            port="5432"
        )
    
    return conn