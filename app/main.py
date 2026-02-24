import os
from flask import Flask, render_template
from flask_socketio import SocketIO

from app.auth import AuthManager
from app.state import StateManager
from app.messages import MessageManager
from app import terminal

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "dev-secret-key")

socketio = SocketIO(app, async_mode="eventlet", cors_allowed_origins="*")

config_dir = os.path.join(PROJECT_ROOT, "config")
data_dir = os.path.join(PROJECT_ROOT, "data")
os.makedirs(data_dir, exist_ok=True)

auth = AuthManager(os.path.join(config_dir, "users.yaml"))
state = StateManager(
    db_path=os.path.join(data_dir, "park.db"),
    defaults_path=os.path.join(config_dir, "park_defaults.yaml"),
)
messages = MessageManager(os.path.join(config_dir, "messages.yaml"))

terminal.register_handlers(socketio, auth, state, messages)


@app.route("/")
def index():
    return render_template("index.html")


if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5000, debug=False)
