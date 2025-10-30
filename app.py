from flask import Flask
from models import init_db
from routes.user import user_bp

app = Flask(__name__)


app.register_blueprint(user_bp)


@app.route('/')
def home():
    return "Hello, World!"

if __name__ == '__main__':
    init_db()
    app.run()
