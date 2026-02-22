import sqlite3
import json
from flask import Flask, render_template_string, request, jsonify
from datetime import datetime
import os

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'board.db')

@app.after_request
def add_header(response):
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    return response

def get_db():
    print(f"[DEBUG] Connecting to DB: {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # 게시판 종류 관리 테이블
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS applications (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        columns TEXT NOT NULL  -- JSON format: [{"key": "title", "label": "제목"}, ...]
    )
    ''')
    
    # 게시글 관리 테이블
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        application_id INTEGER,
        data TEXT NOT NULL,    -- JSON format: {"title": "...", "author": "...", ...}
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (application_id) REFERENCES applications (id)
    )
    ''')
    
    # 샘플 데이터 삽입 (없을 경우에만)
    cursor.execute("SELECT COUNT(*) FROM applications")
    if cursor.fetchone()[0] == 0:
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
        
    # 샘플 게시글 삽입 (없을 경우에만)
    cursor.execute("SELECT COUNT(*) FROM posts")
    if cursor.fetchone()[0] == 0:
        posts = [
            (1, json.dumps({"title": "반갑습니다!", "author": "관리자", "content": "새로운 게시판 시스템에 오신 것을 환영합니다."})),
            (1, json.dumps({"title": "두 번째 테스트", "author": "홍길동", "content": "글쓰기 기능이 아주 잘 작동하네요."})),
            (2, json.dumps({"title": "시스템 정기 점검 안내", "importance": "매우 높음", "content": "내일 새벽 2시부터 4시까지 점검이 있을 예정입니다."})),
            (2, json.dumps({"title": "개인정보 처리방침 개정", "importance": "보통", "content": "새로운 정책이 적용되었습니다. 확인 부탁드립니다."}))
        ]
        cursor.executemany("INSERT INTO posts (application_id, data) VALUES (?, ?)", posts)

    conn.commit()
    conn.close()

# --- API Routes ---

@app.route('/api/boards')
def get_boards():
    conn = get_db()
    boards = conn.execute("SELECT id, name, columns FROM applications").fetchall()
    conn.close()
    result = [dict(row) for row in boards]
    print(f"[DEBUG] Fetching boards: {len(result)} found")
    return jsonify(result)

@app.route('/api/boards/<int:board_id>', methods=['PUT'])
def update_board(board_id):
    data = request.json
    columns = data.get('columns')
    
    conn = get_db()
    conn.execute("UPDATE applications SET columns = ? WHERE id = ?", (json.dumps(columns), board_id))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})

@app.route('/api/posts/<int:app_id>')
def get_posts(app_id):
    conn = get_db()
    posts = conn.execute("SELECT id, data, created_at FROM posts WHERE application_id = ? ORDER BY id DESC", (app_id,)).fetchall()
    conn.close()
    
    result = []
    for row in posts:
        post = dict(row)
        post['data'] = json.loads(post['data'])
        result.append(post)
    print(f"[DEBUG] Fetching posts for app_id {app_id}: {len(result)} found")
    return jsonify(result)

@app.route('/api/posts', methods=['POST'])
def create_post():
    data = request.json
    app_id = data.get('application_id')
    post_data = data.get('data')
    
    conn = get_db()
    conn.execute("INSERT INTO posts (application_id, data) VALUES (?, ?)", (app_id, json.dumps(post_data)))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})

@app.route('/api/posts/<int:post_id>', methods=['PUT'])
def update_post(post_id):
    data = request.json
    post_data = data.get('data')
    
    conn = get_db()
    conn.execute("UPDATE posts SET data = ? WHERE id = ?", (json.dumps(post_data), post_id))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})

@app.route('/api/posts/<int:post_id>', methods=['DELETE'])
def delete_post(post_id):
    conn = get_db()
    conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})

# --- Frontend (Single File) ---

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>모던 게시판</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600&family=Noto+Sans+KR:wght@300;400;700&display=swap" rel="stylesheet">
    <style>
        body { font-family: 'Noto Sans KR', 'Inter', sans-serif; background-color: #f8fafc; }
        .glass { background: rgba(255, 255, 255, 0.7); backdrop-filter: blur(10px); border: 1px solid rgba(255, 255, 255, 0.2); }
    </style>
</head>
<body class="p-4 md:p-8">
    <div id="app" class="max-w-6xl mx-auto">
        <!-- Header -->
        <header class="flex justify-between items-center mb-8">
            <h1 class="text-3xl font-bold text-slate-800 tracking-tight">게시판 시스템</h1>
            <div id="board-selector" class="flex gap-2">
                <!-- Board buttons will be injected here -->
            </div>
            <button onclick="init()" class="text-slate-400 hover:text-indigo-600 transition text-sm">🔄 새로고침</button>
        </header>

        <!-- Board Header -->
        <div class="flex justify-between items-end mb-4">
            <div>
                <div class="flex items-center gap-3">
                    <h2 id="current-board-name" class="text-xl font-semibold text-slate-700">게시판을 선택하세요</h2>
                    <button onclick="openSettingsModal()" id="settings-btn" class="hidden text-slate-400 hover:text-indigo-600 transition" title="게시판 설정">
                        <svg xmlns="http://www.w3.org/1999/xlink" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="lucide lucide-settings-2"><path d="M20 7h-9"/><path d="M14 17H5"/><circle cx="17" cy="17" r="3"/><circle cx="7" cy="7" r="3"/></svg>
                    </button>
                </div>
                <p id="current-board-desc" class="text-slate-500 text-sm">종류별로 다른 컬럼 구성이 적용됩니다.</p>
            </div>
            <button onclick="openModal()" id="write-btn" class="hidden bg-indigo-600 hover:bg-indigo-700 text-white px-5 py-2 rounded-lg font-medium transition-all shadow-md hover:shadow-lg active:scale-95">
                새 글 작성
            </button>
        </div>

        <!-- Table Container -->
        <div class="glass rounded-2xl shadow-xl overflow-hidden">
            <table class="w-full text-left border-collapse">
                <thead id="table-head" class="bg-slate-50 border-b border-slate-200">
                    <!-- Table header will be injected here -->
                </thead>
                <tbody id="table-body" class="divide-y divide-slate-100">
                    <!-- Table rows will be injected here -->
                    <tr>
                        <td colspan="100%" class="px-6 py-12 text-center text-slate-400">게시판을 선택하면 목록이 표시됩니다.</td>
                    </tr>
                </tbody>
            </table>
        </div>

    </div>

    <!-- Post Modal -->
    <div id="modal" class="fixed inset-0 bg-slate-900/40 backdrop-blur-sm hidden flex items-center justify-center z-50 p-4">
        <div class="bg-white rounded-2xl shadow-2xl w-full max-w-lg overflow-hidden transform transition-all">
            <div class="px-6 py-4 border-b border-slate-100 flex justify-between items-center bg-slate-50">
                <h3 id="modal-title" class="text-lg font-semibold text-slate-800">새 글 작성</h3>
                <button onclick="closeModal()" class="text-slate-400 hover:text-slate-600 text-2xl">&times;</button>
            </div>
            <form id="post-form" class="p-6 space-y-4">
                <div id="form-fields" class="space-y-4">
                    <!-- Dynamic form fields will be injected here -->
                </div>
                <div class="flex gap-2 pt-4 justify-end">
                    <button type="button" onclick="closeModal()" class="px-4 py-2 text-slate-600 hover:bg-slate-50 rounded-lg transition">취소</button>
                    <button type="submit" class="px-6 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg font-medium shadow-md transition">저장하기</button>
                </div>
            </form>
        </div>
    </div>

    <!-- Settings Modal -->
    <div id="settings-modal" class="fixed inset-0 bg-slate-900/40 backdrop-blur-sm hidden flex items-center justify-center z-50 p-4">
        <div class="bg-white rounded-2xl shadow-2xl w-full max-w-2xl overflow-hidden transform transition-all">
            <div class="px-6 py-4 border-b border-slate-100 flex justify-between items-center bg-slate-50">
                <h3 class="text-lg font-semibold text-slate-800">게시판 컬럼 설정</h3>
                <button onclick="closeSettingsModal()" class="text-slate-400 hover:text-slate-600 text-2xl">&times;</button>
            </div>
            <div class="p-6">
                <div class="overflow-x-auto">
                    <table class="w-full text-sm text-left">
                        <thead class="text-slate-500 border-b">
                            <tr>
                                <th class="pb-3 font-medium">컬럼명</th>
                                <th class="pb-3 font-medium">너비 (예: 150px)</th>
                                <th class="pb-3 font-medium text-center">노출 여부</th>
                            </tr>
                        </thead>
                        <tbody id="settings-table-body" class="divide-y">
                            <!-- Settings rows will be injected here -->
                        </tbody>
                    </table>
                </div>
                <div class="flex gap-2 pt-6 justify-end">
                    <button type="button" onclick="closeSettingsModal()" class="px-4 py-2 text-slate-600 hover:bg-slate-50 rounded-lg transition">취소</button>
                    <button type="button" onclick="saveSettings()" class="px-6 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg font-medium shadow-md transition">설정 저장</button>
                </div>
            </div>
        </div>
    </div>

    <script>
        let boards = [];
        let currentPosts = [];
        let currentAppId = null;
        let editingPostId = null;

        async function init() {
            try {
                const res = await fetch('/api/boards?t=' + Date.now());
                boards = await res.json();
                
                const selector = document.getElementById('board-selector');
                selector.innerHTML = boards.map(board => `
                    <button onclick="selectBoard(${board.id})" class="board-tab px-4 py-2 rounded-full border border-slate-200 hover:border-indigo-400 hover:text-indigo-600 transition font-medium text-sm bg-white shadow-sm" data-id="${board.id}">
                        ${board.name}
                    </button>
                `).join('');
                
                if (boards.length > 0) {
                    selectBoard(boards[0].id);
                }
            } catch (e) {
                console.error("Init failed:", e);
            }
        }

        async function selectBoard(appId) {
            currentAppId = appId;
            editingPostId = null;
            const board = boards.find(b => b.id === appId);
            const columns = JSON.parse(board.columns).filter(col => col.visible !== false);

            document.getElementById('current-board-name').innerText = board.name;
            document.getElementById('write-btn').classList.remove('hidden');
            document.getElementById('settings-btn').classList.remove('hidden');
            
            document.querySelectorAll('.board-tab').forEach(btn => {
                if (parseInt(btn.dataset.id) === appId) {
                    btn.classList.add('bg-indigo-50', 'text-indigo-600', 'border-indigo-200');
                } else {
                    btn.classList.remove('bg-indigo-50', 'text-indigo-600', 'border-indigo-200');
                }
            });

            // Render Head
            const thead = document.getElementById('table-head');
            thead.innerHTML = `
                <tr>
                    ${columns.map(col => `<th class="px-6 py-4 font-semibold text-slate-700 text-sm capitalize" style="${col.width ? `width: ${col.width}` : ''}">${col.label}</th>`).join('')}
                    <th class="px-6 py-4 font-semibold text-slate-700 text-sm" style="width: 120px">날짜</th>
                    <th class="px-6 py-4 font-semibold text-slate-700 text-sm text-right" style="width: 100px">관리</th>
                </tr>
            `;

            loadPosts();
        }

        async function loadPosts() {
            console.log("Loading posts for app:", currentAppId);
            const res = await fetch(`/api/posts/${currentAppId}?t=` + Date.now());
            if (!res.ok) {
                console.error("Failed to fetch posts");
                return;
            }
            const posts = await res.json();
            currentPosts = posts;
            const board = boards.find(b => b.id === currentAppId);
            const columns = JSON.parse(board.columns).filter(col => col.visible !== false);
            
            const tbody = document.getElementById('table-body');
            if (posts.length === 0) {
                tbody.innerHTML = '<tr><td colspan="100%" class="px-6 py-12 text-center text-slate-400">게시글이 없습니다.</td></tr>';
                return;
            }

            tbody.innerHTML = posts.map((post, index) => `
                <tr class="hover:bg-slate-50/50 transition duration-150">
                    ${columns.map(col => `
                        <td class="px-6 py-4 text-slate-600 text-sm break-all" style="${col.width ? `width: ${col.width}` : ''}">
                            ${post.data[col.key] || '-'}
                        </td>
                    `).join('')}
                    <td class="px-6 py-4 text-slate-400 text-xs">${post.created_at.split(' ')[0]}</td>
                    <td class="px-6 py-4 text-right space-x-2">
                        <button onclick="editPost(${index})" class="text-indigo-600 hover:text-indigo-800 text-sm font-medium">수정</button>
                        <button onclick="deletePost(${post.id})" class="text-rose-500 hover:text-rose-700 text-sm font-medium">삭제</button>
                    </td>
                </tr>
            `).join('');
        }

        function openModal(editing = false) {
            const board = boards.find(b => b.id === currentAppId);
            const columns = JSON.parse(board.columns);
            const fieldsContainer = document.getElementById('form-fields');
            
            document.getElementById('modal-title').innerText = editing ? '게시글 수정' : '새 글 작성';
            fieldsContainer.innerHTML = columns.map(col => `
                <div>
                    <label class="block text-sm font-medium text-slate-700 mb-1">${col.label}</label>
                    ${col.type === 'textarea' 
                        ? `<textarea name="${col.key}" class="w-full px-4 py-2 border border-slate-200 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none transition" rows="4" required></textarea>`
                        : `<input type="text" name="${col.key}" class="w-full px-4 py-2 border border-slate-200 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none transition" required>`
                    }
                </div>
            `).join('');

            document.getElementById('modal').classList.remove('hidden');
        }

        function closeModal() {
            document.getElementById('modal').classList.add('hidden');
            document.getElementById('post-form').reset();
            editingPostId = null;
        }

        // Settings Modal Functions
        function openSettingsModal() {
            const board = boards.find(b => b.id === currentAppId);
            const columns = JSON.parse(board.columns);
            const tbody = document.getElementById('settings-table-body');
            
            tbody.innerHTML = columns.map((col, idx) => `
                <tr>
                    <td class="py-3 font-medium text-slate-700">${col.label} <span class="text-xs text-slate-400">(${col.key})</span></td>
                    <td class="py-3">
                        <input type="text" id="col-width-${idx}" value="${col.width || ''}" class="w-24 px-2 py-1 border rounded focus:ring-1 focus:ring-indigo-500 outline-none">
                    </td>
                    <td class="py-3 text-center">
                        <input type="checkbox" id="col-visible-${idx}" ${col.visible !== false ? 'checked' : ''} class="w-4 height-4 text-indigo-600 border-slate-300 rounded focus:ring-indigo-500">
                    </td>
                </tr>
            `).join('');
            
            document.getElementById('settings-modal').classList.remove('hidden');
        }

        function closeSettingsModal() {
            document.getElementById('settings-modal').classList.add('hidden');
        }

        async function saveSettings() {
            const board = boards.find(b => b.id === currentAppId);
            const columns = JSON.parse(board.columns);
            
            const updatedColumns = columns.map((col, idx) => ({
                ...col,
                width: document.getElementById(`col-width-${idx}`).value,
                visible: document.getElementById(`col-visible-${idx}`).checked
            }));

            const res = await fetch(`/api/boards/${currentAppId}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ columns: updatedColumns })
            });

            if (res.ok) {
                alert('설정이 저장되었습니다!');
                closeSettingsModal();
                await init(); // Refresh board list and re-select
                selectBoard(currentAppId);
            }
        }

        function editPost(index) {
            const post = currentPosts[index];
            editingPostId = post.id;
            const data = post.data;
            openModal(true);
            
            const form = document.getElementById('post-form');
            Object.keys(data).forEach(key => {
                if (form.elements[key]) form.elements[key].value = data[key];
            });
        }

        async function deletePost(id) {
            if (!confirm('정말 삭제하시겠습니까?')) return;
            await fetch(`/api/posts/${id}`, { method: 'DELETE' });
            loadPosts();
        }

        document.getElementById('post-form').onsubmit = async (e) => {
            e.preventDefault();
            const formData = new FormData(e.target);
            const postData = {};
            formData.forEach((value, key) => postData[key] = value);

            const url = editingPostId ? `/api/posts/${editingPostId}` : '/api/posts';
            const method = editingPostId ? 'PUT' : 'POST';

            await fetch(url, {
                method: method,
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    application_id: currentAppId,
                    data: postData
                })
            });

            closeModal();
            loadPosts();
        };

        // Debug helper
        window.onerror = function(msg, url, line) {
            console.error("Global JS Error:", msg);
            alert("JS Error: " + msg);
        };

        init();
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
