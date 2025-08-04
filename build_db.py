import os
import sqlite3
import yaml
import re

CONTENT_DIR = 'content'
DATABASE = 'database.db'

def parse_frontmatter(file_content):
    """Parses YAML frontmatter from a Markdown file."""
    match = re.search(r'^---\s*\n(.*?)\n---\s*\n(.*)', file_content, re.DOTALL | re.MULTILINE)
    if match:
        frontmatter_str, content_md = match.groups()
        try:
            frontmatter = yaml.safe_load(frontmatter_str)
            return frontmatter, content_md.strip()
        except yaml.YAMLError as e:
            print(f"Error parsing YAML: {e}")
            return None, file_content
    return None, file_content

def create_database():
    """Creates the database schema if it doesn't exist."""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS content (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            author TEXT,
            date TEXT,
            tags TEXT,
            draft BOOLEAN,
            pinned BOOLEAN,
            type TEXT,
            brief TEXT,
            file_path TEXT UNIQUE,
            content_md TEXT,
            platform TEXT,
            handle TEXT,
            display_name TEXT
        )
    ''')
    conn.commit()
    conn.close()

def sync_content_to_db():
    """Scans the content directory and syncs all .md files with the database."""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    all_file_paths = []

    for root, _, files in os.walk(CONTENT_DIR):
        for file in files:
            if file.endswith('.md'):
                file_path = os.path.join(root, file)
                all_file_paths.append(file_path)

                with open(file_path, 'r', encoding='utf-8') as f:
                    file_content = f.read()
                
                frontmatter, content_md = parse_frontmatter(file_content)

                if frontmatter:
                    data = {
                        'title': frontmatter.get('title', 'Untitled'),
                        'author': frontmatter.get('author', 'Anonymous'),
                        'date': str(frontmatter.get('date', '1970-01-01')),
                        'tags': ','.join(frontmatter.get('tags', [])),
                        'draft': frontmatter.get('draft', True),
                        'pinned': frontmatter.get('pinned', False),
                        'type': frontmatter.get('type', 'post'),
                        'brief': frontmatter.get('brief', ''),
                        'platform': frontmatter.get('platform'),
                        'handle': frontmatter.get('handle'),
                        'display_name': frontmatter.get('display_name', frontmatter.get('author')),
                        'file_path': file_path,
                        'content_md': content_md
                    }
                    
                    cursor.execute("SELECT id FROM content WHERE file_path = ?", (file_path,))
                    result = cursor.fetchone()

                    if result:
                        cursor.execute('''
                            UPDATE content SET title=?, author=?, date=?, tags=?, draft=?, pinned=?, type=?, brief=?, platform=?, handle=?, display_name=?, content_md=?
                            WHERE file_path=?
                        ''', (data['title'], data['author'], data['date'], data['tags'], data['draft'], data['pinned'], data['type'], data['brief'], data['platform'], data['handle'], data['display_name'], data['content_md'], file_path))
                    else:
                        cursor.execute('''
                            INSERT INTO content (title, author, date, tags, draft, pinned, type, brief, platform, handle, display_name, file_path, content_md)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (data['title'], data['author'], data['date'], data['tags'], data['draft'], data['pinned'], data['type'], data['brief'], data['platform'], data['handle'], data['display_name'], data['file_path'], data['content_md']))
                    
                    print(f"Synced: {file_path}")

    cursor.execute("SELECT file_path FROM content")
    db_paths = {row[0] for row in cursor.fetchall()}
    deleted_paths = db_paths - set(all_file_paths)
    
    for path in deleted_paths:
        cursor.execute("DELETE FROM content WHERE file_path = ?", (path,))
        print(f"Removed: {path}")

    conn.commit()
    conn.close()
    print("\nDatabase sync complete!")

if __name__ == '__main__':
    create_database()
    sync_content_to_db()
