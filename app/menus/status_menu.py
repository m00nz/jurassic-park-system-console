from app.menu_engine import Menu, ZONES


def _status_indicator(value):
    if value == "offline":
        return "██ OFFLINE ██"
    return value.upper()

class StatusOverviewMenu(Menu):
    title = "SYSTEM STATUS"

    def render(self, ctx):
        lines = []
        lines.append("SYSTEM STATUS OVERVIEW")
        lines.append("═" * 65)
        lines.append("")

        hdr = f"  {'ZONE':<36} {'GATE':<12} {'POWER':<10} {'STATUS'}"
        lines.append(hdr)
        lines.append("  " + "─" * 60)

        for zone_key, zone_name in ZONES:
            gate = ctx.state.get(f"zone.{zone_key}.gate", "?").upper()
            power = ctx.state.get(f"zone.{zone_key}.power", "?").upper()
            system = ctx.state.get(f"zone.{zone_key}.system", "?")
            status = _status_indicator(system)
            lines.append(f"  {zone_name.strip():<36} {gate:<12} {power:<10} {status}")

        lines.append("")
        lines.append("  INFRASTRUCTURE")
        lines.append("  " + "─" * 60)

        main_gen = ctx.state.get("infra.power.main_generator", "?").upper()
        backup = ctx.state.get("infra.power.backup_generator", "?").upper()
        fuel = ctx.state.get("infra.power.fuel_reserves", "?")
        lines.append(
            f"  {'Power Plant':<24} Main: {main_gen:<8} "
            f"Backup: {backup:<8} Fuel: {fuel}%"
        )

        pump = ctx.state.get("infra.water.main_pump", "?").upper()
        treat = ctx.state.get("infra.water.treatment_facility", "?").upper()
        res = ctx.state.get("infra.water.reservoir_level", "?")
        lines.append(
            f"  {'Water Systems':<24} Pump: {pump:<8} "
            f"Treatment: {treat:<5} Reservoir: {res}%"
        )

        radio = ctx.state.get("infra.comms.radio_network", "?").upper()
        sat = ctx.state.get("infra.comms.satellite_uplink", "?").upper()
        sensors = ctx.state.get("infra.comms.perimeter_sensors", "?").upper()
        lines.append(
            f"  {'Communications':<24} Radio: {radio:<8} "
            f"Satellite: {sat:<5} Sensors: {sensors}"
        )

        lines.append("")
        lines.append("  0. Back")
        lines.append("")
        return "\n".join(lines)

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "back"
        return None
