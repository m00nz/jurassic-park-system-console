import yaml


class AuthManager:
    def __init__(self, users_path):
        self.users_path = users_path
        self._users = {}
        self._load()

    def _load(self):
        with open(self.users_path) as f:
            data = yaml.safe_load(f)
        self._users = {}
        for u in data.get("users", []):
            self._users[u["username"].lower()] = u

    def reload(self):
        self._load()

    def validate(self, username, password):
        """Returns the user dict if valid, None otherwise."""
        user = self._users.get(username.lower())
        if user and user["password"] == password:
            return user
        return None

    def get_user(self, username):
        return self._users.get(username.lower())
