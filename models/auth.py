import base64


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