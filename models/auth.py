import base64
import os

import redis
from cryptography.fernet import Fernet
from functools import wraps
from flask import request, jsonify

import dotenv
dotenv.load_dotenv()

ENCRYPTION_KEY = os.getenv('ENCRYPTION_KEY')
if not ENCRYPTION_KEY:
    raise ValueError("A variável de ambiente ENCRYPTION_KEY não foi definida.")
cipher_suite = Fernet(ENCRYPTION_KEY.encode('utf-8'))

def encode_token(email, doc_number):
    token_data = f"{email}:{doc_number}"
    encrypted_token = cipher_suite.encrypt(token_data.encode('utf-8'))
    return base64.urlsafe_b64encode(encrypted_token).decode('utf-8')

def decode_token(token):
    try:
        decoded_token = base64.urlsafe_b64decode(token)
        decrypted_data = cipher_suite.decrypt(decoded_token).decode('utf-8')
        email, doc_number = decrypted_data.split(':', 1)
        return email, doc_number
    except Exception:
        return None, None

def redis_client():
    redis_host = os.getenv('redis_host', 'localhost')
    redis_port = int(os.getenv('redis_port', 6379))
    redis_db = int(os.getenv('redis_db', 0))
    redis_config = redis.Redis(host=redis_host, port=redis_port, db=redis_db, decode_responses=True)

    me_rate_limit = int(os.getenv('me_rate_limit', 10))
    #n vou meter 10 min só lamento
    me_rate_window = int(os.getenv('me_rate_window', 30))
    return redis_config, me_rate_limit, me_rate_window

def check_rate_limit(user_id, redis_config, limit, window):
    key = f"rate_limit:{user_id}"
    current = redis_config.get(key)
    if current is None:
        redis_config.setex(key, window, 1)
        return True
    if int(current) < limit:
        redis_config.incr(key)
        return True
    return False

def rate_limit_decorator(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        redis_config, limit, window = redis_client()
        identifier = None

        token = request.headers.get('Authorization')
        if token:
            email, _ = decode_token(token)
            if email:
                identifier = email

        if not identifier:
            identifier = request.remote_addr

        if not check_rate_limit(identifier, redis_config, limit, window):
            return jsonify({"message": "Limite de requisições excedido. Tente novamente mais tarde."}), 429

        return f(*args, **kwargs)
    return decorated_function
