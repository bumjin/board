import sqlite3
import json
import os

DB_PATH = 'board.db'

def setup():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"Deleted old {DB_PATH}")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Tables
    cursor.execute('''
    CREATE TABLE applications (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        columns TEXT NOT NULL
    )
    ''')
    cursor.execute('''
    CREATE TABLE posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        application_id INTEGER,
        data TEXT NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (application_id) REFERENCES applications (id)
    )
    ''')
    
    # App data
    apps = [
        (1, '일반 게시판', json.dumps([
            {"key": "title", "label": "제목", "type": "text", "width": "", "visible": True},
            {"key": "author", "label": "작성자", "type": "text", "width": "150px", "visible": True},
            {"key": "content", "label": "내용", "type": "textarea", "width": "", "visible": True}
        ])),
        (2, '공지사항', json.dumps([
            {"key": "title", "label": "공지 제목", "type": "text", "width": "", "visible": True},
            {"key": "importance", "label": "중요도", "type": "text", "width": "120px", "visible": True},
            {"key": "content", "label": "공지 내용", "type": "textarea", "width": "", "visible": True}
        ]))
    ]
    cursor.executemany("INSERT INTO applications (id, name, columns) VALUES (?, ?, ?)", apps)
    
    # Post data
    posts = [
        (1, json.dumps({"title": "반갑습니다!", "author": "관리자", "content": "새로운 게시판 시스템에 오신 것을 환영합니다."})),
        (1, json.dumps({"title": "두 번째 테스트", "author": "홍길동", "content": "글쓰기 기능이 아주 잘 작동하네요."})),
        (2, json.dumps({"title": "시스템 정기 점검 안내", "importance": "매우 높음", "content": "내일 새벽 2시부터 4시까지 점검이 있을 예정입니다."})),
        (2, json.dumps({"title": "개인정보 처리방침 개정", "importance": "보통", "content": "새로운 정책이 적용되었습니다. 확인 부탁드립니다."}))
    ]
    cursor.executemany("INSERT INTO posts (application_id, data) VALUES (?, ?)", posts)
    
    conn.commit()
    
    cursor.execute("SELECT COUNT(*) FROM posts")
    count = cursor.fetchone()[0]
    print(f"Successfully inserted {count} sample posts.")
    
    conn.close()

if __name__ == "__main__":
    setup()
