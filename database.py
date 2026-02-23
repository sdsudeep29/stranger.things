import sqlite3
import hashlib
from datetime import datetime
import os

DB_NAME = "heist.db"
UPLOAD_ROOT = "uploads"

def get_connection():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def hash_password(password):
    return hashlib.sha256(password.strip().encode()).hexdigest()


# ======================================================
# TABLE CREATION
# ======================================================
def create_tables():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS teams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            team_name TEXT UNIQUE,
            password_hash TEXT,
            created_at TEXT
        )
    """)

    # Add password_hash column if upgrading from old DB without it
    try:
        cur.execute("ALTER TABLE teams ADD COLUMN password_hash TEXT")
    except:
        pass

    cur.execute("""
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            team_id INTEGER,
            level INTEGER,
            file_name TEXT,
            file_data BLOB,
            score INTEGER,
            submitted_at TEXT
        )
    """)

    conn.commit()
    conn.close()


# ======================================================
# TEAM FUNCTIONS
# ======================================================
def add_team(team_name, password):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO teams (team_name, password_hash, created_at) VALUES (?, ?, ?)",
            (team_name, hash_password(password), datetime.now().isoformat())
        )
        conn.commit()
        return True, None
    except sqlite3.IntegrityError:
        return False, "Team name already exists."
    finally:
        conn.close()


def get_team_by_name(team_name):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, team_name, password_hash FROM teams WHERE team_name = ?", (team_name,))
    row = cur.fetchone()
    conn.close()
    return row

def verify_login(team_name, password):
    """Returns team dict if credentials correct, else None."""
    row = get_team_by_name(team_name.strip())
    if row is None:
        return None, "Team not found. Please register first."
    stored_hash = row[2]
    if stored_hash is None or stored_hash == hash_password(password):
        # stored_hash None = old team without password, allow login
        return {"id": row[0], "name": row[1]}, None
    if hash_password(password) != stored_hash:
        return None, "Incorrect password."
    return {"id": row[0], "name": row[1]}, None


# ======================================================
# SUBMISSION FUNCTIONS
# ======================================================
def save_submission(team_id, level, file_name, file_bytes, score):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO submissions (team_id, level, file_name, file_data, score, submitted_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (team_id, level, file_name, file_bytes, score, datetime.now().isoformat()))
    conn.commit()
    conn.close()


def replace_submission(team_id, level, file_name, file_bytes, score):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM submissions WHERE team_id = ? AND level = ?", (team_id, level))
    cur.execute("""
        INSERT INTO submissions (team_id, level, file_name, file_data, score, submitted_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (team_id, level, file_name, file_bytes, score, datetime.now().isoformat()))
    conn.commit()
    conn.close()


def get_attempt_count(team_id, level):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM submissions WHERE team_id = ? AND level = ?", (team_id, level))
    count = cur.fetchone()[0]
    conn.close()
    return count


def get_all_submissions():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT s.id, t.team_name, s.level, s.file_name, s.score, s.submitted_at
        FROM submissions s
        JOIN teams t ON t.id = s.team_id
        ORDER BY s.submitted_at DESC
    """)
    rows = cur.fetchall()
    conn.close()
    return rows


def update_submission_score(submission_id, score):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE submissions SET score = ? WHERE id = ?", (score, submission_id))
    conn.commit()
    conn.close()


# ======================================================
# LEADERBOARD
# ======================================================
def get_leaderboard():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT
            t.team_name,
            MAX(CASE WHEN s.level = 1 THEN s.score END) AS l1,
            MAX(CASE WHEN s.level = 2 THEN s.score END) AS l2,
            MAX(CASE WHEN s.level = 3 THEN s.score END) AS l3,
            MAX(CASE WHEN s.level = 4 THEN s.score END) AS l4,
            MAX(CASE WHEN s.level = 5 THEN s.score END) AS l5,
            MAX(CASE WHEN s.level = 6 THEN s.score END) AS l6
        FROM teams t
        LEFT JOIN submissions s ON t.id = s.team_id
        GROUP BY t.team_name
        ORDER BY
            COALESCE(l1,0)+COALESCE(l2,0)+COALESCE(l3,0)+
            COALESCE(l4,0)+COALESCE(l5,0)+COALESCE(l6,0) DESC
    """)
    rows = cur.fetchall()
    conn.close()
    return rows


# ======================================================
# FILE STORAGE — saves to uploads/team_name/level_X/
# ======================================================
def save_file_to_folder(team_name, level, file_name, file_bytes):
    safe_team = team_name.replace(" ", "_")
    folder = os.path.join(UPLOAD_ROOT, safe_team, f"level_{level}")
    os.makedirs(folder, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(folder, f"{timestamp}_{file_name}")
    with open(path, "wb") as f:
        f.write(file_bytes)
    return path


# ======================================================
# GET FILE DATA FOR DOWNLOAD
# ======================================================
def get_submission_file(submission_id):
    """Retrieve file data from a submission for download."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT file_name, file_data 
        FROM submissions 
        WHERE id = ?
    """, (submission_id,))
    row = cur.fetchone()
    conn.close()
    return row  # Returns (file_name, file_data) or None
