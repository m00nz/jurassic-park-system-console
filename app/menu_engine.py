ZONES = [
    ("arrival_gate", "Arrival Gate"),
    ("guest_area", "Guest Area"),
    ("visitor_center", "Visitor Center"),
    ("interactive_park", "Interactive Park"),
    ("guided_tour_park", "Adventure Park Guided Tour"),
    ("employee_area", "Employee Area"),
    ("scientific_research", "Scientific Research"),
    ("classified_area", "Classified Area"),
    ("infrastructure_control_facilities", "Infrastructure Control Facilities"),
    ("lagoon", "Lagoon"),
    ("reserve_1", "Reserve 1"),
    ("reserve_2", "Reserve 2"),
    ("reserve_3", "Reserve 3"),
    ("reserve_4", "Reserve 4"),
]


class MenuContext:
    """Passed to every menu render/handle_input call."""

    def __init__(self, username, role, state, broadcast_fn=None, messages=None, auth=None):
        self.username = username
        self.role = role
        self.state = state
        self.messages = messages
        self.auth = auth
        self._broadcast_fn = broadcast_fn

    def is_admin(self):
        return self.role in ("admin", "gm")

    def is_gm(self):
        return self.role == "gm"

    def is_scientist(self):
        return self.role in ("scientist", "gm")

    def is_guest(self):
        return self.role == "park_guest"

    def broadcast(self, message):
        if self._broadcast_fn:
            self._broadcast_fn(message)


class Menu:
    """
    Base class for all menus.

    Subclasses must implement render() and handle_input().

    handle_input() return values:
      - A Menu instance     -> push it onto the navigation stack
      - "back"              -> pop current menu (go to parent)
      - "logout"            -> end the session
      - ("message", "text") -> show message, then re-render current menu
      - ("operation", desc, [(key, val), ...]) -> progress bar, then apply changes
      - None                -> re-render current menu (invalid input, etc.)
    """

    title = "MENU"

    def render(self, ctx):
        raise NotImplementedError

    def handle_input(self, choice, ctx):
        raise NotImplementedError

    def get_prompt(self, ctx):
        return "Select option: "
