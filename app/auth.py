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

    def get_all_users(self):
        """Return all non-GM users (without passwords)."""
        return [
            {
                "username": u["username"],
                "role": u["role"],
                "display_name": u.get("display_name", u["username"]),
            }
            for u in self._users.values()
            if u.get("role") != "gm"
        ]
