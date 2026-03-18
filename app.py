# from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from flask import Flask, render_template, request, session, redirect, url_for,jsonify
import sqlite3, requests
from sentence_transformers import SentenceTransformer
import os
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)
model = SentenceTransformer('all-MiniLM-L6-v2')

app.secret_key = os.getenv("SECRET_KEY")
API_KEY = os.getenv("GOOGLE_API_KEY")
def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT NOT NULL,
                  password TEXT NOT NULL)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        author TEXT,
        category TEXT,
        description TEXT,
        thumbnail TEXT,
        preview TEXT,
        isbn TEXT 
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS ratings(
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              user_id INTEGER,
              book_id INTEGER,
              rating INTEGER CHECK(rating >= 1 AND rating <= 5),
              UNIQUE(user_id, book_id),
              FOREIGN KEY (user_id) REFERENCES users(id),
              FOREIGN KEY (book_id) REFERENCES books(id)
              ) ''')
    c.execute('''
    CREATE TABLE IF NOT EXISTS wishlist(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        book_id INTEGER,
        UNIQUE(user_id, book_id),
        FOREIGN KEY(user_id) REFERENCES users(id),
        FOREIGN KEY(book_id) REFERENCES books(id)
    )
    ''')
    c.execute("CREATE INDEX IF NOT EXISTS idx_books_title ON books(title)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_books_author ON books(author)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_books_category ON books(category)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_ratings_user ON ratings(user_id)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_wishlist_user ON wishlist(user_id)")
    conn.commit()
    conn.close()

@app.route('/')
def home():
    if 'username' in session:
        return f'Welcome {session["username"]}! <br><a href="/logout">Logout</a>'
    return render_template('index.html')


# @app.route('/about')
# def about():
#     return render_template('about.html')

# @app.route('/contact')
# def contact():
#     return render_template('contact.html')

# @app.route('/login', methods=['GET', 'POST'])
# def login():
#     if request.method == "POST":
#         username = request.form['username']
#         password = request.form['password']
#         conn = sqlite3.connect('database.db')
#         cursor = conn.cursor()
#         cursor.execute("SELECT * FROM users WHERE username = ? AND password = ?",(username,password))

#         user = cursor.fetchone()
#         conn.close()

#     if user:
#         session['username'] = username
#         session['user_id'] = user[0]
#         return jsonify({"status": "success"})
#     else:
#         return jsonify({
#             "status": "error",
#             "message": "Invalid username or password"
#         })

# @app.route('/login', methods=['GET'])
# def login_page():
#     return render_template("login.html")
                                
# ---------------- LOGIN PAGE (GET) ----------------
@app.route('/login', methods=['GET'])
def login_page():
    return render_template("login.html")


# ---------------- LOGIN API (POST) ----------------
@app.route('/login', methods=['POST'])
def login():

    data = request.get_json()

    username = data.get('username')
    password = data.get('password')

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE username = ? AND password = ?",
        (username, password)
    )

    user = cursor.fetchone()
    conn.close()

    if user:
        session['username'] = username
        session['user_id'] = user[0]
        return jsonify({"status": "success"})
    else:
        return jsonify({
            "status": "error",
            "message": "Invalid username or password"
        })

@app.route('/dashboard')
def dashboard():

    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template("dashboard.html")


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == "POST":
        username = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
        conn.commit()
        conn.close()

        return redirect(url_for('login'))
    return render_template('register.html')

# @app.route('/add_books',methods = ['GET','POST'])
# def add_books():
#     if 'username' not in session:
#         return redirect(url_for("login"))
    
#     if request.method == "POST":
#         title = request.form['title']
#         author = request.form['author']
#         category = request.form['category']

#         conn = sqlite3.connect('database.db')
#         cursor = conn.cursor()

#         cursor.execute(
#             "INSERT INTO books(title,author,category) VALUES (?,?,?)",(title,author,category)
#         )
#         conn.commit()
#         conn.close()
#         return redirect(url_for("dashboard"))
#     return render_template("add_books.html")

@app.route('/api/add_book', methods=['POST'])
def api_add_book():
    if 'username' not in session:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json()

    title = data.get('title')
    author = data.get('author')
    category = data.get('category')
    description = data.get('description')
    thumbnail = data.get('thumbnail')
    preview = data.get('preview')
    isbn = data.get('isbn')

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO books (title, author, category, description, thumbnail, preview, isbn) VALUES (?, ?, ?,?,?,?,?)",
        (title, author, category, description,thumbnail,preview,isbn)
    )

    conn.commit()
    conn.close()

    return jsonify({"message": "Book added successfully"})

@app.route('/add_book')
def add_book():
    if 'username' not in session:
        return redirect(url_for("login"))
    return render_template("add_book.html")

@app.route('/api/books')
def api_books():
    if 'username' not in session:
        return jsonify({"error": "Unauthorized"}), 401

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute("""
        SELECT b.id, b.title, b.author, b.category, b.preview, r.rating
        FROM books b
        LEFT JOIN ratings r
            ON b.id = r.book_id
            AND r.user_id = ?
    """, (session['user_id'],))

    books = cursor.fetchall()
    conn.close()

    book_list = []

    for book in books:
        book_list.append({
            "id": book[0],
            "title": book[1],
            "author": book[2],
            "category": book[3],
            "preview": book[4],
            "rating": book[5]
        })

    return jsonify(book_list)

@app.route('/api/delete_book/<int:book_id>',methods=['DELETE'])
def api_delete_books(book_id):
    if 'username' not in session:
        return jsonify({'error':'unauthorized'}),401
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('DELETE FROM books WHERE id = ?',(book_id,))
    conn.commit()
    conn.close()

    return jsonify({'message':'Book deleted successfully'})



@app.route('/api/update_book/<int:book_id>',methods=['PUT'])
def api_update_book(book_id):
    if 'username' not in session:
        return jsonify({'error':'unauthorized'}),401
    
    data = request.get_json()

    title = data.get('title')
    author = data.get('author')
    category = data.get('category')
    
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("""
                   UPDATE books
                   SET title = ?,author = ?,category = ? 
                   WHERE id = ?
                   """,(title,author,category,book_id))

    conn.commit()
    conn.close()

    return jsonify({'message':'Book updated successfully'})

@app.route('/api/recommendations')
def api_recommendations():
    if 'username' not in session:
        return jsonify({'error':'unauthorized'}),401
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    #get category count
    cursor.execute("""
    SELECT id, title, author, category, description
    FROM books
    """)
    
    books =  cursor.fetchall()

    # if not result:
    #     cursor.close()
    #     return jsonify([])

    if not books:
        conn.close()
        return jsonify([])

    book_ids = []
    book_texts = []
    # book_category = []

    for book in books:
        book_ids.append(book[0])
        text = f"{book[1] or ''} {book[2] or ''} {book[3] or ''} {book[4] or ''}"
        book_texts.append(text)
        # book_category.append(book[3] or "")

    # # TF-IDF
    # vectorizer = TfidfVectorizer(stop_words='english')
    # tfidf_matrix = vectorizer.fit_transform(book_texts)
    embeddings = model.encode(book_texts)

    # Get highly rated books (>=4)
    cursor.execute("""
        SELECT book_id, rating
        FROM ratings
        WHERE user_id = ?
        AND rating >= 4
    """, (session['user_id'],))

    liked_books = cursor.fetchall()

    if not liked_books:
        cursor.execute("""
            SELECT id, title, author, category
            FROM books
            ORDER BY RANDOM()
            LIMIT 5
        """)
        
        random_books = cursor.fetchall()
        conn.close()

        return jsonify([
            {
                "id": b[0],
                "title": b[1],
                "author": b[2],
                "category": b[3]
            }
            for b in random_books
        ])

    liked_indices = []

    for liked in liked_books:
        if liked[0] in book_ids:
            liked_indices.append(book_ids.index(liked[0]))

    if not liked_indices:
        conn.close()
        return jsonify([])

    # Compute similarity
    # similarity_scores = np.zeros(len(book_ids))

    # for idx in liked_indices:
    #     sim = cosine_similarity([embeddings[idx]],embeddings)
    #     similarity_scores += sim.flatten()
# Sentence Transformer Embeddings
    # embeddings = model.encode(book_texts)

    # Compute similarity
    similarity_scores = np.zeros(len(book_ids))

    for idx in liked_indices:
        sim = cosine_similarity([embeddings[idx]], embeddings)
        similarity_scores += sim.flatten()

    # Sort by similarity
    similar_indices = similarity_scores.argsort()[::-1]

    recommendations = []

    for idx in similar_indices:
        if idx not in liked_indices:
            recommendations.append({
                "id": book_ids[idx],
                "title": books[idx][1],
                "author": books[idx][2],
                "category": books[idx][3]
            })

    conn.close()

    return jsonify(recommendations[:5])

@app.route('/recommendations')
def recommendations_page():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template("recommendations.html")

@app.route('/api/rate_book',methods=['POST'])
def rate_book():
    if 'username' not in session:
        return jsonify({'error':'unauthorized'}),401
    
    data = request.get_json()
    book_id = data.get('book_id')
    rating =  data.get('rating')

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute('''
        INSERT OR REPLACE INTO ratings (user_id, book_id, rating)
                   VALUES (?,?,?)
        ''', (session['user_id'], book_id, rating))
    conn.commit()
    conn.close()

    return jsonify({'message':'Rating saved successfully'})

@app.route('/debug/ratings')
def debug_ratings():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM ratings")
    data = cursor.fetchall()
    conn.close()
    return jsonify(data)

@app.route('/api/search_books')
def search_books():
    if 'username' not in session:
        return jsonify({'error':'unauthorized'}),401
    
    query = request.args.get('q')

    if not query:
        return jsonify([])
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

        # ⭐ STEP 1: Check database first
    cursor.execute("""
    SELECT title, author, category, description, thumbnail, preview, isbn
    FROM books
    WHERE LOWER(title) LIKE ?
    LIMIT 10
    """, ('%' + query.lower() + '%',))

    local_books = cursor.fetchall()

    if local_books:
        conn.close()

        return jsonify([
            {
                "title": b[0],
                "author": b[1],
                "category": b[2],
                "description": b[3],
                "thumbnail": b[4],
                "preview": b[5],
                "isbn": b[6]
            }
            for b in local_books
        ])
    
    # ⭐ STEP 2: If not found → call Google API
    url = f"https://www.googleapis.com/books/v1/volumes?q={query}&key={API_KEY}"

    response = requests.get(url)
    data = response.json()

    results = []

    for item in data.get('items', [])[:10]:
        volume = item.get('volumeInfo', {})

        isbn = None
        for identifier in volume.get('industryIdentifiers', []):
            if identifier['type'] in ['ISBN_10','ISBN_13']:
                isbn = identifier['identifier']
                break

        results.append({
            "title": volume.get("title"),
            "author": ", ".join(volume.get("authors", [])),
            "category": ", ".join(volume.get("categories", [])),
            "description": volume.get("description"),
            "thumbnail": volume.get("imageLinks", {}).get("thumbnail"),
            "preview": volume.get("previewLink"),
            "isbn": isbn
        })
    conn.close()
    return jsonify(results)

# @app.route('/api/search_books')
# def search_books():
#     if 'username' not in session:
#         return jsonify({'error':'unauthorized'}),401
    
#     query = request.args.get('q')

#     if not query:
#         return jsonify([])
    
#     url = f"https://www.googleapis.com/books/v1/volumes?q={query}&key={API_KEY}"

#     print("Calling Google URL:", url)

#     response = requests.get(url)
#     print("Status Code:", response.status_code)

#     print("Raw Text:", response.text[:500])  # print first 500 chars

#     data = response.json()
#     print("Keys in response:", data.keys())

#     return jsonify(data)

@app.route('/search')
def search_page():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template("search.html")

# @app.route('/api/save_book', methods=['POST'])
# def save_book():
#     if 'username' not in session:
#         return jsonify({'error':'unauthorized'}),401

#     data = request.get_json()

#     title = data.get('title')
#     author = data.get('author')
#     category = data.get('category')
#     description = data.get('description')
#     thumbnail = data.get('thumbnail')
#     preview = data.get('preview')
#     isbn = data.get('isbn')

#     conn = sqlite3.connect('database.db')
#     cursor = conn.cursor()

#     # check duplicate
#     cursor.execute("SELECT id FROM books WHERE isbn=?", (isbn,))
#     row = cursor.fetchone()

#     if row:
#         book_id = row[0]
#     else:
#         cursor.execute("""
#             INSERT INTO books (title, author, category, description, thumbnail, preview, isbn)
#             VALUES (?, ?, ?, ?, ?, ?, ?)
#         """,(title,author,category,description,thumbnail,preview,isbn))
#         book_id = cursor.lastrowid

#     # ⭐ add to wishlist automatically
#     cursor.execute("""
#         INSERT OR IGNORE INTO wishlist (user_id, book_id)
#         VALUES (?,?)
#     """,(session['user_id'], book_id))

#     conn.commit()
#     conn.close()

#     return jsonify({'message':'Saved','book_id':book_id})

@app.route('/api/save_book', methods=['POST'])
def save_book():
    print("SAVE BOOK CALLED")
    print("SESSION:", session)
    print("USER ID:", session.get('user_id'))
    if 'username' not in session:
        return jsonify({'error':'unauthorized'}),401

    data = request.get_json()

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    # Try duplicate check using isbn if exists

    book_id = None

    # ⭐ 1️⃣ Check duplicate using ISBN (if exists)
    if data.get('isbn'):
        cursor.execute("SELECT id FROM books WHERE isbn=?", (data.get('isbn'),))
        row = cursor.fetchone()
        if row:
            book_id = row[0]

    # ⭐ 2️⃣ If not found, check duplicate using title + author
    if not book_id:
        cursor.execute("""
            SELECT id FROM books
            WHERE LOWER(title)=LOWER(?) AND LOWER(author)=LOWER(?)
        """,(data.get('title'), data.get('author')))
        row = cursor.fetchone()
        if row:
            book_id = row[0]

    # If no duplicate, insert new
    if not book_id:
        cursor.execute("""
            INSERT INTO books (title, author, category, description, thumbnail, preview, isbn)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """,(
            data.get('title'),
            data.get('author'),
            data.get('category'),
            data.get('description'),
            data.get('thumbnail'),
            data.get('preview'),
            data.get('isbn')
        ))
        book_id = cursor.lastrowid

    # ⭐ ALWAYS insert wishlist
    cursor.execute("""
        INSERT OR IGNORE INTO wishlist (user_id, book_id)
        VALUES (?,?)
    """,(session['user_id'], book_id))

    conn.commit()
    conn.close()

    return jsonify({'message':'Saved'})

@app.route('/api/add_to_library', methods = ['POST'])
def add_to_library():
    if 'username' not in session:
        return jsonify({'error':'unauthorized'}),401
    
    data = request.get_json()
    book_id  = data.get('book_id')

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute(''' INSERT  or IGNORE INTO wishlist(user_id,book_id)
                  VALUES (?,?)''',(session['user_id'],book_id))
    conn.commit()
    conn.close()

    return jsonify({'message':'Added to my library'})

@app.route('/api/my_library')
def my_library():
    if 'username' not in session:
        return jsonify({'message':'unauthorized'}),401
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute(''' SELECT b.id,b.title,b.author,b.category,b.preview
                   FROM wishlist w
                   JOIN books b ON w.book_id = b.id
                   WHERE w.user_id = ?
                   ''',(session['user_id'],))
    
    books = cursor.fetchall()
    conn.close()

    result = []
    for b in books:
        result.append({
            "id":b[0],
            "title":b[1],
            "author":b[2],
            "category":b[3],
            "preview": b[4]
        })
    return jsonify(result)

@app.route('/api/remove_from_library/<int:book_id>', methods=['DELETE'])
def remove_from_library(book_id):
    if 'username' not in session:
        return jsonify({'error':'unauthorized'}),401

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM wishlist
        WHERE user_id = ? AND book_id = ?
    """,(session['user_id'], book_id))

    conn.commit()
    conn.close()

    return jsonify({'message':'Removed from library'})

@app.route('/my_library')
def my_library_page():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template("my_library.html")

# @app.route('/api/trending')
# def trending_books():
#     conn = sqlite3.connect('database.db')
#     cursor = conn.cursor()

#     cursor.execute("""
#     SELECT b.id, b.title, b.author, COUNT(w.book_id) as saves
#     FROM wishlist w
#     JOIN books b ON w.book_id = b.id
#     GROUP BY w.book_id
#     ORDER BY saves DESC
#     LIMIT 5
#     """)

#     books = cursor.fetchall()
#     conn.close()

#     return jsonify([
#         {"id": b[0], "title": b[1], "author": b[2]}
#         for b in books
#     ])

@app.route('/api/trending')
def trending_books():
    if 'username' not in session:
        return jsonify({'error':'unauthorized'}),401

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute("""
    SELECT b.id, b.title, b.author, b.category, b.preview, COUNT(w.book_id) as saves
    FROM wishlist w
    JOIN books b ON w.book_id = b.id
    GROUP BY w.book_id
    ORDER BY saves DESC
    LIMIT 5
    """)

    books = cursor.fetchall()
    conn.close()

    return jsonify([
        {
            "id": b[0],
            "title": b[1],
            "author": b[2],
            "category": b[3],
            "preview": b[4],
            "saves": b[5]
        }
        for b in books
    ])

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('home'))

@app.route('/debug/wishlist')
def debug_wishlist():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM wishlist")
    data = cursor.fetchall()
    conn.close()
    return jsonify(data)

if __name__ == '__main__':
    init_db()
    app.run(debug=True)