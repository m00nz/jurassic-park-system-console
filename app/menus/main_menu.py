from app.menu_engine import Menu


HEADER = (
    "╔══════════════════════════════════════════╗\n"
    "║  INGEN JURASSIC PARK OPERATIONS v4.0.5  ║\n"
    "║  Site A - Isla Neldar Control System     ║\n"
    "╚══════════════════════════════════════════╝\n"
)


class MainMenu(Menu):
    title = "MAIN MENU"

    def render(self, ctx):
        lines = [HEADER, ""]
        lines.append("MAIN MENU")
        lines.append("─────────────────────────────────────")
        lines.append("  1. System Status Overview")
        lines.append("  2. Zone Management")
        lines.append("  3. Power Plant")
        lines.append("  4. Water Systems")
        lines.append("  5. Communications")
        if ctx.is_gm():
            lines.append("  6. GM Tools")
        lines.append("  0. Logout")
        lines.append("")
        return "\n".join(lines)

    def handle_input(self, choice, ctx):
        if choice == "1":
            from app.menus.status_menu import StatusOverviewMenu
            return StatusOverviewMenu()
        elif choice == "2":
            from app.menus.zone_menu import ZoneListMenu
            return ZoneListMenu()
        elif choice == "3":
            from app.menus.power_menu import PowerPlantMenu
            return PowerPlantMenu()
        elif choice == "4":
            from app.menus.water_menu import WaterSystemsMenu
            return WaterSystemsMenu()
        elif choice == "5":
            from app.menus.comms_menu import CommsMenu
            return CommsMenu()
        elif choice == "6" and ctx.is_gm():
            from app.menus.gm_menu import GMToolsMenu
            return GMToolsMenu()
        elif choice == "0":
            return "logout"
        return None
