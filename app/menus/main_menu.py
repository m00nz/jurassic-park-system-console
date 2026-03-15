import os
from app.menu_engine import Menu


HEADER = (
    "============================================\n"
    "=  INGEN JURASSIC PARK OPERATIONS v4.0.5   =\n"
    "=  Site A - Isla Neldar Control System     =\n"
    "============================================\n"
)

_guest_text_path = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "config", "guest_text.txt"
)
with open(_guest_text_path) as _f:
    GUEST_HEADER = _f.read()

_user_text_path = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "config", "user_text.txt"
)
with open(_user_text_path) as _f:
    USER_HEADER = _f.read()


class MainMenu(Menu):
    title = "MAIN MENU"

    def render(self, ctx):
        if ctx.is_guest():
            lines = [GUEST_HEADER, "\n"]
        else:
            lines = [USER_HEADER, "\n"]
        lines.append("MAIN MENU")
        lines.append("─────────────────────────────────────")

        if ctx.is_guest():
            lines.append("  1. Messages")
            lines.append("  2. Tourist Areas")
        else:
            lines.append("  1. Messages")
            lines.append("  2. System Status Overview")
            lines.append("  3. Zone Management")
            lines.append("  4. Power Plant")
            lines.append("  5. Water Systems")
            lines.append("  6. Communications")
            lines.append("  7. Scientific Research")
            if ctx.is_admin():
                lines.append("  8. User Directory")
            if ctx.is_gm():
                lines.append("  9. GM Tools")

        lines.append("  0. Logout")
        lines.append("")
        return "\n".join(lines)

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "logout"

        if ctx.is_guest():
            return self._handle_guest(choice, ctx)
        return self._handle_staff(choice, ctx)

    def _handle_guest(self, choice, ctx):
        if choice == "1":
            from app.menus.messages_menu import MessagesMenu
            return MessagesMenu()
        elif choice == "2":
            from app.menus.guest_menu import TouristAreasMenu
            return TouristAreasMenu()
        return None

    def _handle_staff(self, choice, ctx):
        if choice == "1":
            from app.menus.messages_menu import MessagesMenu
            return MessagesMenu()
        elif choice == "2":
            from app.menus.status_menu import StatusOverviewMenu
            return StatusOverviewMenu()
        elif choice == "3":
            from app.menus.zone_menu import ZoneListMenu
            return ZoneListMenu()
        elif choice == "4":
            from app.menus.power_menu import PowerPlantMenu
            return PowerPlantMenu()
        elif choice == "5":
            from app.menus.water_menu import WaterSystemsMenu
            return WaterSystemsMenu()
        elif choice == "6":
            from app.menus.comms_menu import CommsMenu
            return CommsMenu()
        elif choice == "7":
            if ctx.is_scientist():
                from app.menus.science_menu import ScientificResearchMenu
                return ScientificResearchMenu()
            return ("message", "*** ACCESS DENIED *** Insufficient clearance level.")
        elif choice == "8" and ctx.is_admin():
            from app.menus.gm_menu import UserListMenu
            return UserListMenu()
        elif choice == "9" and ctx.is_gm():
            from app.menus.gm_menu import GMToolsMenu
            return GMToolsMenu()
        return None
