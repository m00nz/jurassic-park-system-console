from app.menu_engine import Menu

PREFIX = "infra.comms"

CONTROLS = [
    ("radio_network", "Radio Network", ["on", "off"]),
    ("satellite_uplink", "Satellite Uplink", ["on", "off"]),
    ("internal_intercom", "Internal Intercom", ["on", "off"]),
    ("pa_system", "PA System", ["on", "off"]),
    ("emergency_beacon", "Emergency Beacon", ["standby", "active"]),
    ("perimeter_sensors", "Perimeter Sensors", ["on", "off"]),
]


class CommsMenu(Menu):
    title = "COMMUNICATIONS"

    def render(self, ctx):
        lines = []
        lines.append("COMMUNICATIONS CONTROL")
        lines.append("═" * 50)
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
            for key, label, _ in CONTROLS:
                val = ctx.state.get(f"{PREFIX}.{key}", "?")
                if val != "offline":
                    if choice == str(option_num):
                        ctx.state.set(f"{PREFIX}.{key}", "offline")
                        return ("message", f"{label}: {val.upper()} -> OFFLINE")
                    option_num += 1

        return None
