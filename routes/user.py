from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta
from models import *
from models.auth import *

user_bp = Blueprint('user_bp', __name__)


def convert_iso(dt_str):
    try:
        return datetime.fromisoformat(dt_str) \
            if dt_str \
            else None
    except Exception:
        return None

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
@user_bp.route('/api/v1/auth/signup', methods=['POST'])
@rate_limit_decorator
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

@user_bp.route('/api/v1/auth/login', methods=['POST'])
@rate_limit_decorator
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

        cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
        user = cursor.fetchone()
        if not user:
            return jsonify({"message": "Credenciais inválidas"}), 401

        locked_until = user['locked_until']
        locked_until = convert_iso(locked_until)
        now_dt = datetime.now()
        if locked_until and now_dt < locked_until:
            remaining = int((locked_until - now_dt).total_seconds() // 60) + 1
            return jsonify({"message": f"Conta bloqueada. Tente novamente em {remaining} minuto(s)"}), 429

        if password != user['password']:
            failed = (user['failed_attempts'] or 0) + 1
            if failed >= 3:
                lock_expires = (now_dt + timedelta(minutes=1)).isoformat()
                cursor.execute(
                    'UPDATE users SET failed_attempts = ?, last_failed_at = ?, locked_until = ?, "updated-at" = ? WHERE email = ?',
                    (0, now_dt.isoformat(), lock_expires, now_dt.isoformat(), email)
                )
                conn.commit()
                return jsonify({"message": "Muitas tentativas inválidas. Conta bloqueada por 1 minutos."}), 429
            else:
                cursor.execute(
                    'UPDATE users SET failed_attempts = ?, last_failed_at = ?, "updated-at" = ? WHERE email = ?',
                    (failed, now_dt.isoformat(), now_dt.isoformat(), email)
                )
                conn.commit()
                return jsonify({"message": "Credenciais inválidas"}), 401

        now = now_dt.isoformat()
        cursor.execute(
            'UPDATE users SET loggedin = ?, "updated-at" = ?, failed_attempts = ?, last_failed_at = ?, locked_until = ? WHERE email = ?',
            (True, now, 0, None, None, email)
        )
        token = encode_token(user['email'], user['doc-number'])
        conn.commit()
    finally:
        if conn:
            conn.close()

    return jsonify({"token": token}), 200

@user_bp.route('/api/v1/auth/atualizar-senha', methods=['POST'])
@rate_limit_decorator
def atualizar_senha():
    token = request.headers.get('Authorization')
    if not token:
        return jsonify({"message": "Token ausente"}), 401
    data = request.get_json()
    email = data.get('email')
    doc_number = data.get('doc-number')
    new_password = data.get('password')

    if not all([email, doc_number, new_password]):
        return jsonify({"message": "Email, documento e nova senha são obrigatórios"}), 400

    email_token, doc_number_token = decode_token(token)
    if email != email_token or doc_number != doc_number_token:
        return jsonify({"message": "Token inválido para o usuário fornecido"}), 401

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

@user_bp.route('/api/v1/auth/logout', methods=['POST'])
@rate_limit_decorator
def logout():

    token = request.headers.get('Authorization')
    data = request.get_json()
    email = data.get('email')
    doc_number = data.get('doc-number')

    if not token:
        return jsonify({"message": "Token ausente"}), 401

    email_token, doc_number_token = decode_token(token)
    if not email_token or email != email_token or doc_number != doc_number_token:
        return jsonify({"message": "Token inválido"}), 401

    user = get_user_by_email_and_doc(email_token, doc_number_token)
    if not user:
        return jsonify({"message": "Usuário não encontrado"}), 404


    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        cursor.execute(
            'UPDATE users SET loggedin = ?, "updated-at" = ? WHERE email = ? AND "doc-number" = ?',
            (False, now, email_token, doc_number_token)
        )
        conn.commit()
    finally:
        if conn:
            conn.close()

    return jsonify({"message": "Logout realizado com sucesso", "updated-at": now}), 200

@user_bp.route('/api/v1/auth/me', methods=['GET'])
@rate_limit_decorator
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