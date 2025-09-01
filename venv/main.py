import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, constr, validator
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

load_dotenv()

MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", 3306))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "admin")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "apirestcrud")

def get_connection():
    try:
        return mysql.connector.connect(
            host=MYSQL_HOST,
            port=MYSQL_PORT,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE
        )
    except Error as e:
        print("Erro ao conectar ao MySQL:", e)
        raise

class MovieSchema(BaseModel):
    searchTerm: constr(min_length=1, max_length=1024)
    count: int = 1
    poster_url: constr(min_length=1, max_length=2024)
    movie_id: int

    @validator("count")
    def validate_count(cls, v):
        if v < 1:
            raise ValueError("count deve ser >= 1")
        return v

app = FastAPI(title="API Movies CRUD MySQL")

def get_movie_by_movie_id(movie_id: int):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT id, searchTerm, count, poster_url, movie_id FROM movies WHERE movie_id = %s",
            (movie_id,)
        )
        movie = cursor.fetchone()
        if not movie:
            raise HTTPException(status_code=404, detail="Filme não encontrado")
        return movie
    finally:
        cursor.close()
        conn.close()

@app.post("/movies/", response_model=MovieSchema)
def create_movie(movie: MovieSchema):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        sql = """
        INSERT INTO movies (searchTerm, count, poster_url, movie_id)
        VALUES (%s, %s, %s, %s)
        """
        cursor.execute(sql, (movie.searchTerm, movie.count, movie.poster_url, movie.movie_id))
        conn.commit()
        return get_movie_by_movie_id(movie.movie_id)
    finally:
        cursor.close()
        conn.close()

@app.get("/movies/{movie_id}", response_model=MovieSchema)
def read_movie(movie_id: int):
    return get_movie_by_movie_id(movie_id)

@app.put("/movies/{movie_id}", response_model=MovieSchema)
def update_movie(movie_id: int, movie: MovieSchema):
    get_movie_by_movie_id(movie_id)
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        sql = """
        UPDATE movies
        SET searchTerm=%s, count=%s, poster_url=%s, movie_id=%s
        WHERE movie_id=%s
        """
        cursor.execute(sql, (movie.searchTerm, movie.count, movie.poster_url, movie.movie_id, movie_id))
        conn.commit()
        return get_movie_by_movie_id(movie.movie_id)
    finally:
        cursor.close()
        conn.close()

@app.delete("/movies/{movie_id}")
def delete_movie(movie_id: int):
    get_movie_by_movie_id(movie_id)
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM movies WHERE movie_id = %s", (movie_id,))
        conn.commit()
        return {"message": "Filme deletado com sucesso"}
    finally:
        cursor.close()
        conn.close()
