import sqlite3
import mistune
from flask import Flask, jsonify, render_template, g
import re

DATABASE = 'database.db'

app = Flask(__name__)

# Initialize the new markdown renderer
markdown = mistune.create_markdown(renderer='html', plugins=['strikethrough', 'footnotes', 'table'])

def get_db():
    """Opens a new database connection if there is none yet for the current application context."""
    if not hasattr(g, 'sqlite_db'):
        g.sqlite_db = sqlite3.connect(DATABASE)
        g.sqlite_db.row_factory = sqlite3.Row
    return g.sqlite_db

@app.teardown_appcontext
def close_db(error):
    """Closes the database again at the end of the request."""
    if hasattr(g, 'sqlite_db'):
        g.sqlite_db.close()

def render_markdown(md_text):
    """Renders markdown text to HTML with all features enabled using mistune."""
    if not md_text:
        return ""
    # The mistune library handles all syntax, including nested lists and code blocks correctly.
    return markdown(md_text)

@app.route('/')
def index():
    """Serves the main HTML file for the blog."""
    return render_template('index.html')

@app.route('/api/content')
def get_all_content():
    """API endpoint to fetch all content metadata from the database."""
    db = get_db()
    cursor = db.cursor()
    
    def convert_md_in_list(rows):
        return [dict(row, content_html=render_markdown(row['content_md'])) for row in rows]

    cursor.execute("SELECT * FROM content WHERE type = 'post' AND draft = 0 ORDER BY date DESC")
    posts = convert_md_in_list(cursor.fetchall())
    
    cursor.execute("SELECT * FROM content WHERE type = 'thought' AND draft = 0 ORDER BY date DESC")
    thoughts = convert_md_in_list(cursor.fetchall())
    
    cursor.execute("SELECT * FROM content WHERE type = 'social' AND draft = 0 ORDER BY date DESC")
    social_posts = convert_md_in_list(cursor.fetchall())
    
    cursor.execute("SELECT * FROM content WHERE type = 'update' AND draft = 0 ORDER BY date DESC")
    updates = convert_md_in_list(cursor.fetchall())
    
    cursor.execute("SELECT * FROM content WHERE type = 'about' AND draft = 0")
    about_content_raw = cursor.fetchone()
    about = None
    if about_content_raw:
        about = dict(about_content_raw)
        about['content_html'] = render_markdown(about['content_md'])

    return jsonify({
        "posts": posts,
        "thoughts": thoughts,
        "social": social_posts,
        "updates": updates,
        "about": about
    })

@app.route('/api/content/<int:content_id>')
def get_content_detail(content_id):
    """API endpoint to fetch the full content of a specific blog post."""
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT content_md FROM content WHERE id = ?", (content_id,))
    item = cursor.fetchone()
    
    if item is None:
        return jsonify({"error": "Content not found"}), 404
        
    try:
        html_content = render_markdown(item['content_md'])
        return jsonify({"content_html": html_content})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)
