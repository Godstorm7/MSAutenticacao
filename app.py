from flask import Flask, jsonify, request
import sqlite3
import base64
from datetime import datetime

app = Flask(__name__)

def get_db():
    conn = sqlite3.connect('auth.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            "doc-number" TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            username TEXT NOT NULL,
            "full-name" TEXT NOT NULL,
            loggedin BOOLEAN NOT NULL,
            "created-at" TEXT NOT NULL,
            "updated-at" TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def encode_token(email, doc_number):
    token_data = f"{email}:{doc_number}"
    return base64.b64encode(token_data.encode('utf-8')).decode('utf-8')

def decode_token(token):
    try:
        decoded = base64.b64decode(token).decode('utf-8')
        print(decoded)
        email, doc_number = decoded.split(':', 1)
        return email, doc_number
    except Exception:
        return None, None

def get_user_by_email(email):
    conn = get_db()
    try:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
        row = cursor.fetchone()
        return row
    finally:
        conn.close()

def get_user_by_email_and_doc(email, doc_number):
    conn = get_db()
    try:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE email = ? AND "doc-number" = ?', (email, doc_number))
        row = cursor.fetchone()
        return row
    finally:
        conn.close()

@app.route('/api/v1/auth/signup', methods=['POST'])
def signup():
    data = request.get_json()
    email = data.get('email')
    doc_number = data.get('doc-number')
    password = data.get('password')
    username = data.get('username')
    full_name = data.get('full-name')

    if not all([email, doc_number, password, username, full_name]):
        return jsonify({"message": "Todos os campos são obrigatórios"}), 400

    now = datetime.now().isoformat()
    loggedin = False

    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO users (email, "doc-number", password, username, "full-name", loggedin, "created-at", "updated-at") VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
            (email, doc_number, password, username, full_name, loggedin, now, now)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        return jsonify({"message": "Usuário com este email ou documento já existe"}), 409
    finally:
        if conn:
            conn.close()

    token = encode_token(email, doc_number)
    return jsonify({"token": {"token": token, "created-at": now}}), 201

@app.route('/api/v1/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    if not all([email, password]):
        return jsonify({"message": "Email e senha são obrigatórios"}), 400

    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE email = ? AND password = ?', (email, password))
        user = cursor.fetchone()
        if not user:
            return jsonify({"message": "Credenciais inválidas"}), 401

        now = datetime.now().isoformat()
        cursor.execute(
            'UPDATE users SET loggedin = ?, "updated-at" = ? WHERE email = ?',(True, now, email)
        )
        token = encode_token(user['email'], user['doc-number'])
        conn.commit()
    finally:
        if conn:
            conn.close()

    return jsonify({"token": token}), 200

@app.route('/api/v1/auth/atualizar-senha', methods=['POST'])
def atualizar_senha():
    data = request.get_json()
    email = data.get('email')
    doc_number = data.get('doc-number')
    new_password = data.get('password')
    if not all([email, doc_number, new_password]):
        return jsonify({"message": "Email, documento e nova senha são obrigatórios"}), 400

    user = get_user_by_email_and_doc(email, doc_number)
    if not user:
        return jsonify({"message": "Usuário não encontrado"}), 404

    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('UPDATE users SET password = ?, "updated-at" = ? WHERE email = ? AND "doc-number" = ?',
                       (new_password, datetime.now().isoformat(), email, doc_number))
        conn.commit()
    finally:
        if conn:
            conn.close()
    token = encode_token(user['email'], user['doc-number'])

    return jsonify({"message": "Password atualizada com sucesso", "token": token}), 200

@app.route('/api/v1/auth/logout', methods=['POST'])
def logout():

    token = request.headers.get('Authorization')


    if not token:
        return jsonify({"message": "Token ausente"}), 401

    email, doc_number = decode_token(token)
    if not email:
        return jsonify({"message": "Token inválido"}), 401

    user = get_user_by_email_and_doc(email, doc_number)
    if not user:
        return jsonify({"message": "Usuário não encontrado"}), 404

    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        cursor.execute(
            'UPDATE users SET loggedin = ?, "updated-at" = ? WHERE email = ? AND "doc-number" = ?',
            (False, now, email, doc_number)
        )
        conn.commit()
    finally:
        if conn:
            conn.close()

    return jsonify({"message": "Logout realizado com sucesso", "updated-at": now}), 200

@app.route('/api/v1/auth/me', methods=['GET'])
def me():
    token = request.headers.get('Authorization')
    if not token:
        return jsonify({"message": "Token ausente"}), 401

    email, doc_number = decode_token(token)
    user = get_user_by_email_and_doc(email, doc_number)
    if not user:
        return jsonify({"message": "Token Invalido"}), 404
    user_info = {
        "email": user['email'],
        "doc-number": user['doc-number'],
        "username": user['username'],
        "full-name": user['full-name'],
        "loggedin": bool(user['loggedin']),
        "created-at": user['created-at'],
        "updated-at": user['updated-at']
    }
    return jsonify(user_info), 200

@app.route('/')
def home():
    return "Hello, World!"

if __name__ == '__main__':
    init_db()
    app.run()
