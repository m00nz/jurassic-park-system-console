from app.menu_engine import Menu, ZONES


def _status_indicator(value):
    if value == "offline":
        return "██ OFFLINE ██"
    return value.upper()


class ZoneListMenu(Menu):
    title = "ZONE MANAGEMENT"

    def render(self, ctx):
        lines = []
        lines.append("ZONE MANAGEMENT")
        lines.append("═" * 65)
        lines.append("")
        hdr = f"  {'#':<4} {'ZONE':<36} {'GATE':<12} {'POWER':<10} {'STATUS'}"
        lines.append(hdr)
        lines.append("  " + "─" * 60)

        for i, (zone_key, zone_name) in enumerate(ZONES, 1):
            gate = ctx.state.get(f"zone.{zone_key}.gate", "?").upper()
            power = ctx.state.get(f"zone.{zone_key}.power", "?").upper()
            system = ctx.state.get(f"zone.{zone_key}.system", "?")
            status = _status_indicator(system)
            lines.append(
                f"  {i:<4} {zone_name.strip():<36} {gate:<12} {power:<10} {status}"
            )

        lines.append("")
        lines.append("  0. Back")
        lines.append("")
        return "\n".join(lines)

    def get_prompt(self, ctx):
        return "Select zone: "

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "back"
        try:
            idx = int(choice) - 1
            if 0 <= idx < len(ZONES):
                return ZoneDetailMenu(ZONES[idx][0])
        except ValueError:
            pass
        return None


class ZoneDetailMenu(Menu):
    title = "ZONE DETAIL"

    def __init__(self, zone_key):
        self.zone_key = zone_key

    def _prefix(self):
        return f"zone.{self.zone_key}"

    def render(self, ctx):
        p = self._prefix()
        name = ctx.state.get(f"{p}.display_name", self.zone_key)
        gate = ctx.state.get(f"{p}.gate", "?")
        power = ctx.state.get(f"{p}.power", "?")
        system = ctx.state.get(f"{p}.system", "?")
        is_offline = system == "offline"

        lines = []
        status_label = "██ OFFLINE ██" if is_offline else "ONLINE"
        lines.append(f"{name.upper():<36} {status_label}")
        lines.append("─" * 50)
        lines.append("")

        if is_offline:
            lines.append(f"  Gate:   {gate.upper():<12} [UNAVAILABLE - SYSTEM OFFLINE]")
            lines.append(f"  Power:  {power.upper():<12} [UNAVAILABLE - SYSTEM OFFLINE]")
        else:
            lines.append(f"  Gate:   {gate.upper()}")
            lines.append(f"  Power:  {power.upper()}")

        lines.append("")
        option_num = 1

        if ctx.is_admin() and not is_offline:
            new_gate = "unlocked" if gate == "locked" else "locked"
            lines.append(
                f"  {option_num}. Toggle Gate  "
                f"({gate.upper()} -> {new_gate.upper()})"
            )
            option_num += 1
            new_power = "off" if power == "on" else "on"
            lines.append(
                f"  {option_num}. Toggle Power "
                f"({power.upper()} -> {new_power.upper()})"
            )
            option_num += 1

        if ctx.is_gm():
            new_sys = "online" if is_offline else "offline"
            lines.append(
                f"  {option_num}. Set System "
                f"({system.upper()} -> {new_sys.upper()})"
            )
            option_num += 1

        lines.append("  0. Back")
        lines.append("")
        return "\n".join(lines)

    def _make_change(self, ctx, description, key, value):
        """Return operation tuple for admins, instant message for GM."""
        if ctx.is_gm():
            ctx.state.set(key, value)
            return ("message", description)
        return ("operation", description, [(key, value)])

    def handle_input(self, choice, ctx):
        p = self._prefix()
        system = ctx.state.get(f"{p}.system", "online")
        is_offline = system == "offline"

        if choice == "0":
            return "back"

        option = 1

        if ctx.is_admin() and not is_offline:
            if choice == str(option):
                gate = ctx.state.get(f"{p}.gate", "locked")
                new_gate = "unlocked" if gate == "locked" else "locked"
                name = ctx.state.get(f"{p}.display_name", self.zone_key)
                desc = f"[{name}] Gate: {gate.upper()} -> {new_gate.upper()}"
                return self._make_change(ctx, desc, f"{p}.gate", new_gate)
            option += 1
            if choice == str(option):
                power = ctx.state.get(f"{p}.power", "on")
                new_power = "off" if power == "on" else "on"
                name = ctx.state.get(f"{p}.display_name", self.zone_key)
                desc = f"[{name}] Power: {power.upper()} -> {new_power.upper()}"
                return self._make_change(ctx, desc, f"{p}.power", new_power)
            option += 1

        if ctx.is_gm():
            if choice == str(option):
                new_sys = "online" if is_offline else "offline"
                ctx.state.set(f"{p}.system", new_sys)
                name = ctx.state.get(f"{p}.display_name", self.zone_key)
                return ("message", f"[{name}] System: {system.upper()} -> {new_sys.upper()}")

        return None
