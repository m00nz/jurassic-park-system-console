from app.menu_engine import Menu

PREFIX = "infra.water"

CONTROLS = [
    ("main_pump", "Main Pump Station", ["on", "off"]),
    ("treatment_facility", "Treatment Facility", ["on", "off"]),
    ("lagoon_flow", "Lagoon Flow Control", ["open", "restricted", "closed"]),
    ("fire_suppression", "Fire Suppression", ["armed", "disarmed", "triggered"]),
]


class WaterSystemsMenu(Menu):
    title = "WATER SYSTEMS"

    def render(self, ctx):
        lines = []
        lines.append("WATER SYSTEMS CONTROL")
        lines.append("═" * 50)
        lines.append("")

        reservoir = ctx.state.get(f"{PREFIX}.reservoir_level", "?")
        lines.append(f"  Reservoir Level: {reservoir}%")
        lines.append("")

        for key, label, _ in CONTROLS:
            val = ctx.state.get(f"{PREFIX}.{key}", "?")
            if val == "offline":
                lines.append(f"  {label:<24} ██ OFFLINE ██")
            else:
                lines.append(f"  {label:<24} {val.upper()}")

        lines.append("")
        option_num = 1

        if ctx.is_admin():
            for key, label, states in CONTROLS:
                val = ctx.state.get(f"{PREFIX}.{key}", "?")
                if val == "offline":
                    if ctx.is_gm():
                        lines.append(f"  {option_num}. Set {label} ONLINE")
                    option_num += 1
                    continue
                next_idx = (states.index(val) + 1) % len(states) if val in states else 0
                next_val = states[next_idx]
                lines.append(
                    f"  {option_num}. {label}: "
                    f"{val.upper()} -> {next_val.upper()}"
                )
                option_num += 1

            if ctx.is_gm():
                lines.append(f"  {option_num}. Set Reservoir Level")
                option_num += 1

        if ctx.is_gm():
            for key, label, _ in CONTROLS:
                val = ctx.state.get(f"{PREFIX}.{key}", "?")
                if val != "offline":
                    lines.append(f"  {option_num}. Set {label} OFFLINE")
                    option_num += 1

        lines.append("  0. Back")
        lines.append("")
        return "\n".join(lines)

    def _make_change(self, ctx, description, key, value):
        if ctx.is_gm():
            ctx.state.set(key, value)
            return ("message", description)
        return ("operation", description, [(key, value)])

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "back"

        if not ctx.is_admin():
            return None

        option_num = 1
        for key, label, states in CONTROLS:
            val = ctx.state.get(f"{PREFIX}.{key}", "?")
            if val == "offline":
                if ctx.is_gm() and choice == str(option_num):
                    ctx.state.set(f"{PREFIX}.{key}", states[0])
                    return ("message", f"{label}: OFFLINE -> {states[0].upper()}")
                option_num += 1
                continue
            if choice == str(option_num):
                next_idx = (states.index(val) + 1) % len(states) if val in states else 0
                next_val = states[next_idx]
                desc = f"{label}: {val.upper()} -> {next_val.upper()}"
                return self._make_change(ctx, desc, f"{PREFIX}.{key}", next_val)
            option_num += 1

        if ctx.is_gm():
            if choice == str(option_num):
                return ReservoirInputMenu()
            option_num += 1

        if ctx.is_gm():
            for key, label, _ in CONTROLS:
                val = ctx.state.get(f"{PREFIX}.{key}", "?")
                if val != "offline":
                    if choice == str(option_num):
                        ctx.state.set(f"{PREFIX}.{key}", "offline")
                        return ("message", f"{label}: {val.upper()} -> OFFLINE")
                    option_num += 1

        return None


class ReservoirInputMenu(Menu):
    title = "SET RESERVOIR"

    def render(self, ctx):
        current = ctx.state.get(f"{PREFIX}.reservoir_level", "?")
        lines = [
            "SET RESERVOIR LEVEL",
            "─" * 40,
            "",
            f"  Current level: {current}%",
            "  Enter new value (0-100) or 'cancel'.",
            "",
        ]
        return "\n".join(lines)

    def get_prompt(self, ctx):
        return "Reservoir %: "

    def handle_input(self, choice, ctx):
        if choice.lower() == "cancel":
            return "back"
        try:
            val = int(choice)
            if 0 <= val <= 100:
                ctx.state.set(f"{PREFIX}.reservoir_level", str(val))
                return "back"
        except ValueError:
            pass
        return ("message", "Invalid value. Enter 0-100 or 'cancel'.")
