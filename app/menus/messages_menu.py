from app.menu_engine import Menu


class MessagesMenu(Menu):
    title = "MESSAGES"

    def render(self, ctx):
        inbox = ctx.messages.get_inbox(ctx.username, ctx.role)
        sent = ctx.messages.get_sent(ctx.username)
        lines = [
            "MESSAGES",
            "═" * 50,
            "",
            f"  1. Inbox      ({len(inbox)} message{'s' if len(inbox) != 1 else ''})",
            f"  2. Sent       ({len(sent)} message{'s' if len(sent) != 1 else ''})",
            "  0. Back",
            "",
        ]
        return "\n".join(lines)

    def handle_input(self, choice, ctx):
        if choice == "1":
            return InboxListMenu()
        elif choice == "2":
            return SentListMenu()
        elif choice == "0":
            return "back"
        return None


class InboxListMenu(Menu):
    title = "INBOX"

    def render(self, ctx):
        messages = ctx.messages.get_inbox(ctx.username, ctx.role)
        lines = [
            "INBOX",
            "═" * 65,
            "",
        ]
        if not messages:
            lines.append("  No messages.")
        else:
            hdr = f"  {'#':<4} {'FROM':<16} {'SUBJECT':<28} {'DATE'}"
            lines.append(hdr)
            lines.append("  " + "─" * 60)
            for i, msg in enumerate(messages, 1):
                sender = msg.get("sender", "?")
                subject = msg.get("subject", "(no subject)")
                if len(subject) > 26:
                    subject = subject[:23] + "..."
                date = msg.get("sent_at", "?")
                lines.append(f"  {i:<4} {sender:<16} {subject:<28} {date}")
        lines.append("")
        lines.append("  0. Back")
        lines.append("")
        return "\n".join(lines)

    def get_prompt(self, ctx):
        return "Read message #: "

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "back"
        messages = ctx.messages.get_inbox(ctx.username, ctx.role)
        try:
            idx = int(choice) - 1
            if 0 <= idx < len(messages):
                return ReadMessageMenu(messages[idx])
        except ValueError:
            pass
        return None


class SentListMenu(Menu):
    title = "SENT"

    def render(self, ctx):
        messages = ctx.messages.get_sent(ctx.username)
        lines = [
            "SENT MESSAGES",
            "═" * 65,
            "",
        ]
        if not messages:
            lines.append("  No sent messages.")
        else:
            hdr = f"  {'#':<4} {'TO':<16} {'SUBJECT':<28} {'DATE'}"
            lines.append(hdr)
            lines.append("  " + "─" * 60)
            for i, msg in enumerate(messages, 1):
                receivers = msg.get("receivers", [])
                to_str = ", ".join(receivers)
                if len(to_str) > 14:
                    to_str = to_str[:11] + "..."
                subject = msg.get("subject", "(no subject)")
                if len(subject) > 26:
                    subject = subject[:23] + "..."
                date = msg.get("sent_at", "?")
                lines.append(f"  {i:<4} {to_str:<16} {subject:<28} {date}")
        lines.append("")
        lines.append("  0. Back")
        lines.append("")
        return "\n".join(lines)

    def get_prompt(self, ctx):
        return "Read message #: "

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "back"
        messages = ctx.messages.get_sent(ctx.username)
        try:
            idx = int(choice) - 1
            if 0 <= idx < len(messages):
                return ReadMessageMenu(messages[idx])
        except ValueError:
            pass
        return None


class ReadMessageMenu(Menu):
    title = "READ MESSAGE"

    def __init__(self, msg):
        self.msg = msg

    def render(self, ctx):
        sender = self.msg.get("sender", "?")
        receivers = ", ".join(self.msg.get("receivers", []))
        subject = self.msg.get("subject", "(no subject)")
        date = self.msg.get("sent_at", "?")
        body = self.msg.get("body", "").rstrip()

        lines = [
            "─" * 50,
            f"  From:    {sender}",
            f"  To:      {receivers}",
            f"  Subject: {subject}",
            f"  Date:    {date}",
            "─" * 50,
            "",
            body,
            "",
            "  0. Back",
            "",
        ]
        return "\n".join(lines)

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "back"
        return None
