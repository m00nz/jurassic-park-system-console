import yaml
from datetime import datetime


class MessageManager:
    def __init__(self, messages_path):
        self.messages_path = messages_path
        self._messages = []
        self._load()

    def _load(self):
        with open(self.messages_path) as f:
            data = yaml.safe_load(f) or {}
        self._messages = data.get("messages", [])

    def reload(self):
        self._load()

    def get_inbox(self, username, role):
        """Return messages where username is a receiver or receivers contains '*'."""
        username = username.lower()
        results = []
        for msg in self._messages:
            receivers = [r.lower() for r in msg.get("receivers", [])]
            if "*" in receivers or username in receivers or role.lower() in receivers:
                results.append(msg)
        return sorted(results, key=lambda m: m.get("sent_at", ""), reverse=True)

    def get_sent(self, username):
        """Return messages sent by username."""
        username = username.lower()
        results = []
        for msg in self._messages:
            if msg.get("sender", "").lower() == username:
                results.append(msg)
        return sorted(results, key=lambda m: m.get("sent_at", ""), reverse=True)

    def add_message(self, sender, receivers, subject, body, sent_at=None):
        """Append a new message to the YAML file and reload."""
        if sent_at is None:
            sent_at = datetime.now().strftime("%Y-%m-%d %H:%M")

        new_msg = {
            "sender": sender,
            "receivers": receivers,
            "subject": subject,
            "body": body,
            "sent_at": sent_at,
        }

        with open(self.messages_path) as f:
            data = yaml.safe_load(f) or {}

        if "messages" not in data:
            data["messages"] = []

        data["messages"].append(new_msg)

        with open(self.messages_path, "w") as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False, allow_unicode=True)

        self._load()
