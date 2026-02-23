from app.menu_engine import Menu, ZONES

PREFIX_MAP = {
    "power": [
        ("main_generator", "Main Generator"),
        ("backup_generator", "Backup Generator"),
        ("load_shedding", "Load Shedding"),
    ],
    "water": [
        ("main_pump", "Main Pump Station"),
        ("treatment_facility", "Treatment Facility"),
        ("lagoon_flow", "Lagoon Flow Control"),
        ("fire_suppression", "Fire Suppression"),
    ],
    "comms": [
        ("radio_network", "Radio Network"),
        ("satellite_uplink", "Satellite Uplink"),
        ("internal_intercom", "Internal Intercom"),
        ("pa_system", "PA System"),
        ("emergency_beacon", "Emergency Beacon"),
        ("perimeter_sensors", "Perimeter Sensors"),
    ],
}


class GMToolsMenu(Menu):
    title = "GM TOOLS"

    def render(self, ctx):
        lines = []
        lines.append("GM TOOLS")
        lines.append("═" * 50)
        lines.append("")
        lines.append("  1. Broadcast Alert")
        lines.append("  2. Mass Zone Override (All Offline/Online)")
        lines.append("  3. Mass Infrastructure Override")
        lines.append("  4. View All State")
        lines.append("  5. Edit State Key")
        lines.append("  6. Reset All State to Defaults")
        lines.append("  0. Back")
        lines.append("")
        return "\n".join(lines)

    def handle_input(self, choice, ctx):
        if not ctx.is_gm():
            return "back"
        if choice == "1":
            return BroadcastMenu()
        elif choice == "2":
            return MassZoneMenu()
        elif choice == "3":
            return MassInfraMenu()
        elif choice == "4":
            return ViewStateMenu()
        elif choice == "5":
            return EditStateMenu()
        elif choice == "6":
            return ConfirmResetMenu()
        elif choice == "0":
            return "back"
        return None


class BroadcastMenu(Menu):
    title = "BROADCAST"

    def render(self, ctx):
        lines = [
            "GM BROADCAST",
            "─" * 40,
            "",
            "  Enter alert message to broadcast to all terminals.",
            "  Type 'cancel' to go back.",
            "",
        ]
        return "\n".join(lines)

    def get_prompt(self, ctx):
        return "Message: "

    def handle_input(self, choice, ctx):
        if choice.lower() == "cancel":
            return "back"
        if choice:
            ctx.broadcast(f"*** ALERT: {choice} ***")
            return ("message", "Alert broadcast sent to all terminals.")
        return None


class MassZoneMenu(Menu):
    title = "MASS ZONE OVERRIDE"

    def render(self, ctx):
        lines = [
            "MASS ZONE OVERRIDE",
            "─" * 40,
            "",
            "  1. Set ALL zones OFFLINE",
            "  2. Set ALL zones ONLINE",
            "  3. Lock ALL gates",
            "  4. Unlock ALL gates",
            "  5. Power OFF all zones",
            "  6. Power ON all zones",
            "  0. Back",
            "",
        ]
        return "\n".join(lines)

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "back"

        actions = {
            "1": ("system", "offline", "All zones set OFFLINE"),
            "2": ("system", "online", "All zones set ONLINE"),
            "3": ("gate", "locked", "All gates LOCKED"),
            "4": ("gate", "unlocked", "All gates UNLOCKED"),
            "5": ("power", "off", "All zones power OFF"),
            "6": ("power", "on", "All zones power ON"),
        }
        if choice in actions:
            prop, val, msg = actions[choice]
            for zone_key, _ in ZONES:
                ctx.state.set(f"zone.{zone_key}.{prop}", val)
            return ("message", msg)
        return None


class MassInfraMenu(Menu):
    title = "MASS INFRA OVERRIDE"

    def render(self, ctx):
        lines = [
            "MASS INFRASTRUCTURE OVERRIDE",
            "─" * 40,
            "",
            "  1. Set ALL infrastructure OFFLINE",
            "  2. Set ALL infrastructure ONLINE (default states)",
            "  0. Back",
            "",
        ]
        return "\n".join(lines)

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "back"

        defaults = {
            "power": {"main_generator": "on", "backup_generator": "auto", "load_shedding": "disabled"},
            "water": {
                "main_pump": "on", "treatment_facility": "on",
                "lagoon_flow": "open", "fire_suppression": "armed",
            },
            "comms": {
                "radio_network": "on", "satellite_uplink": "on",
                "internal_intercom": "on", "pa_system": "on",
                "emergency_beacon": "standby", "perimeter_sensors": "on",
            },
        }

        if choice == "1":
            for sys_key, controls in PREFIX_MAP.items():
                for ctrl_key, _ in controls:
                    ctx.state.set(f"infra.{sys_key}.{ctrl_key}", "offline")
            return ("message", "All infrastructure set OFFLINE")
        elif choice == "2":
            for sys_key, controls in PREFIX_MAP.items():
                for ctrl_key, _ in controls:
                    default_val = defaults.get(sys_key, {}).get(ctrl_key, "on")
                    ctx.state.set(f"infra.{sys_key}.{ctrl_key}", default_val)
            return ("message", "All infrastructure restored to default states")
        return None


class ViewStateMenu(Menu):
    title = "VIEW STATE"

    def render(self, ctx):
        all_state = ctx.state.get_all()
        lines = [
            "ALL STATE",
            "═" * 60,
            "",
        ]
        for key in sorted(all_state.keys()):
            if key.endswith(".display_name"):
                continue
            lines.append(f"  {key:<42} = {all_state[key]}")
        lines.append("")
        lines.append("  0. Back")
        lines.append("")
        return "\n".join(lines)

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "back"
        return None


class EditStateMenu(Menu):
    title = "EDIT STATE"

    def render(self, ctx):
        lines = [
            "EDIT STATE",
            "─" * 40,
            "",
            "  Enter as: key=value",
            "  Example: zone.reserve_1.system=offline",
            "  Type 'cancel' to go back.",
            "",
        ]
        return "\n".join(lines)

    def get_prompt(self, ctx):
        return "key=value: "

    def handle_input(self, choice, ctx):
        if choice.lower() == "cancel":
            return "back"
        if "=" in choice:
            key, value = choice.split("=", 1)
            key = key.strip()
            value = value.strip()
            if key and value:
                ctx.state.set(key, value)
                return ("message", f"State updated: {key} = {value}")
        return ("message", "Invalid format. Use: key=value")


class ConfirmResetMenu(Menu):
    title = "CONFIRM RESET"

    def render(self, ctx):
        lines = [
            "╔══════════════════════════════════════╗",
            "║        !! CONFIRM FULL RESET !!      ║",
            "╚══════════════════════════════════════╝",
            "",
            "  This will reset ALL park state to defaults.",
            "  All zone overrides and infrastructure",
            "  changes will be lost.",
            "",
            "  Type 'CONFIRM' to proceed or 'cancel'.",
            "",
        ]
        return "\n".join(lines)

    def get_prompt(self, ctx):
        return "Confirm: "

    def handle_input(self, choice, ctx):
        if choice == "CONFIRM":
            ctx.state.reset()
            return ("message", "All state reset to defaults.")
        return "back"
