from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3, os
from werkzeug.utils import secure_filename

# -------------------- Flask App Config --------------------
app = Flask(__name__)
app.secret_key = "crochet_secret"

DB_NAME = "patterns.db"
UPLOAD_FOLDER = "static/images"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# -------------------- Database Functions --------------------
def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    if not os.path.exists(DB_NAME):
        conn = get_db()
        conn.execute("""
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                title TEXT,
                description TEXT,
                instructions TEXT,
                image TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        conn.commit()
        conn.close()
        print("🧶 Database created!")

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# -------------------- Routes --------------------
@app.route("/")
def home():
    return render_template("home.html")

# -------------------- Register --------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    if request.method == "POST":
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, password)
            )
            conn.commit()
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            error = "Email already exists!"
        finally:
            conn.close()
    return render_template("register.html", error=error)

# -------------------- Login --------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        email = request.form['email']
        password = request.form['password']

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE email=? AND password=?",
            (email, password)
        ).fetchone()
        conn.close()

        if user:
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("home"))
        else:
            error = "Invalid email or password."
    return render_template("login.html", error=error)

# -------------------- Logout --------------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

# -------------------- Pattern List --------------------
@app.route("/patterns")
def pattern_list():
    conn = get_db()
    patterns = conn.execute("""
        SELECT patterns.*, users.name AS user_name
        FROM patterns
        LEFT JOIN users ON patterns.user_id = users.id
        ORDER BY patterns.created_at DESC
    """).fetchall()
    conn.close()
    return render_template("pattern_list.html", patterns=patterns)


# -------------------- Pattern Detail --------------------
@app.route("/pattern/<int:pattern_id>")
def pattern_detail(pattern_id):
    conn = get_db()
    pattern = conn.execute("SELECT * FROM patterns WHERE id=?", (pattern_id,)).fetchone()
    conn.close()
    return render_template("pattern_detail.html", pattern=pattern)

# -------------------- Create Pattern --------------------
@app.route("/patterns/create", methods=["GET", "POST"])
def create_pattern():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        title = request.form["title"]
        description = request.form["description"]
        instructions = request.form["instructions"]

        # Handle image upload
        image_file = request.files.get("image")
        image_filename = None
        if image_file and allowed_file(image_file.filename):
            filename = secure_filename(image_file.filename)
            image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            image_file.save(image_path)
            image_filename = filename

        conn = get_db()
        conn.execute(
            "INSERT INTO patterns (user_id, title, description, instructions, image) VALUES (?, ?, ?, ?, ?)",
            (session.get("user_id"), title, description, instructions, image_filename)
        )
        conn.commit()
        conn.close()
        return redirect(url_for("pattern_list"))

    return render_template("create_pattern.html")




# -------------------- Main --------------------
if __name__ == "__main__":
    # Ensure the images folder exists
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    init_db()
    print("🧵 Crochet Creations running at http://127.0.0.1:5000")
    app.run(debug=True)
