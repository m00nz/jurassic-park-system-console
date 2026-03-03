from app.menu_engine import Menu

PREFIX = "infra.power"

CONTROLS = [
    ("main_generator", "Main Generator", ["on", "off"]),
    ("backup_generator", "Backup Generator", ["on", "off", "auto"]),
    ("load_shedding", "Load Shedding", ["enabled", "disabled"]),
]


def _power_output(state):
    """Derive a power output percentage from generator states."""
    main = state.get(f"{PREFIX}.main_generator", "off")
    backup = state.get(f"{PREFIX}.backup_generator", "off")
    fuel = int(state.get(f"{PREFIX}.fuel_reserves", "0"))

    if main == "offline" and backup == "offline":
        return 0
    if main == "offline" and backup in ("off", "auto"):
        return 0

    output = 0
    if main == "on":
        output += 80
    if backup == "on":
        output += 20
    elif backup == "auto" and main != "on":
        output += 60

    return min(int(output * fuel / 100), 100)


class PowerPlantMenu(Menu):
    title = "POWER PLANT"

    def render(self, ctx):
        lines = []
        lines.append("POWER PLANT CONTROL")
        lines.append("═" * 50)
        lines.append("")

        output = _power_output(ctx.state)
        fuel = ctx.state.get(f"{PREFIX}.fuel_reserves", "?")
        lines.append(f"  Power Output:   {output}%")
        lines.append(f"  Fuel Reserves:  {fuel}%")
        lines.append("")

        option_num = 1
        for key, label, _ in CONTROLS:
            val = ctx.state.get(f"{PREFIX}.{key}", "?")
            is_offline = val == "offline"
            if is_offline:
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
                    else:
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
                lines.append(f"  {option_num}. Set Fuel Reserves")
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
                return FuelInputMenu()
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


class FuelInputMenu(Menu):
    title = "SET FUEL"

    def render(self, ctx):
        current = ctx.state.get(f"{PREFIX}.fuel_reserves", "?")
        lines = [
            "SET FUEL RESERVES",
            "─" * 40,
            "",
            f"  Current level: {current}%",
            "  Enter new value (0-100) or 'cancel'.",
            "",
        ]
        return "\n".join(lines)

    def get_prompt(self, ctx):
        return "Fuel %: "

    def handle_input(self, choice, ctx):
        if choice.lower() == "cancel":
            return "back"
        try:
            val = int(choice)
            if 0 <= val <= 100:
                ctx.state.set(f"{PREFIX}.fuel_reserves", str(val))
                return "back"
        except ValueError:
            pass
        return ("message", "Invalid value. Enter 0-100 or 'cancel'.")
