import os
import eventlet
from flask import request
from flask_socketio import emit

from app.menu_engine import MenuContext, ZONES
from app import operations

sessions = {}

_splash_path = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "config", "splash_screen.txt"
)
with open(_splash_path) as _f:
    SPLASH_ART = _f.read()

_boot_text_path = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "config", "boot_text.txt"
)
with open(_boot_text_path) as _f:
    BOOT_TEXT = _f.read()

_loading_status_path = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "config", "loading_status.txt"
)
with open(_loading_status_path) as _f:
    LOADING_STATUS = _f.read()


def register_handlers(socketio, auth, state, messages=None):

    def _broadcast_alert(message):
        for sid, sess in sessions.items():
            if sess["authenticated"]:
                socketio.emit("alert", {"text": message}, to=sid)

    def _make_ctx(session):
        return MenuContext(
            session["username"], session["role"], state, _broadcast_alert,
            messages=messages, auth=auth,
        )

    def _render_current_menu(session, sid=None, message=None):
        if not session["menu_stack"]:
            return
        menu = session["menu_stack"][-1]
        ctx = _make_ctx(session)

        def _emit(event, data=None):
            if sid:
                socketio.emit(event, data, to=sid) if data else socketio.emit(event, to=sid)
            else:
                emit(event, data) if data else emit(event)

        _emit("clear")
        if message:
            _emit("output", {"text": f"\n{message}\n\n", "effect": "instant"})
        _emit("output", {"text": menu.render(ctx), "effect": "instant"})
        _emit("prompt", {"text": menu.get_prompt(ctx), "password": False})

    def _start_operation(session, sid, description, changes, speed):
        """Start a timed or manual progress operation for an admin."""
        session["operation_active"] = True
        op_id = operations.create_operation(sid, description, changes)

        emit("progress", {"description": description, "percent": 0})

        if speed == "manual":
            return

        speed_seconds = int(speed)
        total_ticks = 20
        interval = speed_seconds / total_ticks
        step = 5

        def _run_timed():
            for tick in range(1, total_ticks + 1):
                eventlet.sleep(interval)
                op = operations.get_operation(op_id)
                if op is None:
                    return
                pct = min(tick * step, 100)
                operations.advance_operation(op_id, step)
                socketio.emit("progress", {
                    "description": description,
                    "percent": pct,
                }, to=sid)

            _complete_operation(op_id, sid, session, description, changes)

        socketio.start_background_task(_run_timed)

    def _complete_operation(op_id, sid, session, description, changes):
        """Apply changes and re-render the admin's menu after operation completes."""
        operations.complete_operation(op_id)
        for key, value in changes:
            state.set(key, value)
        session["operation_active"] = False
        socketio.emit("progress_complete", to=sid)
        _render_current_menu(session, sid=sid, message=description)

    def complete_manual_operation(op_id):
        """Called from GM menu to finish a manual operation at 100%."""
        op = operations.get_operation(op_id)
        if op is None:
            return
        sid = op["sid"]
        session = sessions.get(sid)
        if session is None:
            operations.complete_operation(op_id)
            return
        _complete_operation(op_id, sid, session, op["description"], op["changes"])

    def advance_manual_operation(op_id):
        """Called from GM menu to advance a manual operation by 10%."""
        new_pct = operations.advance_operation(op_id, 10)
        if new_pct is None:
            return None
        op = operations.get_operation(op_id)
        if op is None:
            return None
        socketio.emit("progress", {
            "description": op["description"],
            "percent": new_pct,
        }, to=op["sid"])
        if new_pct >= 100:
            sid = op["sid"]
            session = sessions.get(sid)
            if session:
                _complete_operation(op_id, sid, session, op["description"], op["changes"])
        return new_pct

    socketio._terminal_complete_manual = complete_manual_operation
    socketio._terminal_advance_manual = advance_manual_operation

    @socketio.on("connect")
    def handle_connect():
        sid = request.sid
        sessions[sid] = {
            "authenticated": False,
            "username": None,
            "role": None,
            "menu_stack": [],
            "login_state": "username",
            "login_username": None,
            "operation_active": False,
        }
        emit("splash", {"text": SPLASH_ART})
        emit("clear")
        emit("output", {"text": BOOT_TEXT, "effect": "typewriter"})
        emit("prompt", {"text": "Username: ", "password": False})

    @socketio.on("disconnect")
    def handle_disconnect():
        sessions.pop(request.sid, None)

    @socketio.on("input")
    def handle_input(data):
        sid = request.sid
        session = sessions.get(sid)
        if not session:
            return
        if session.get("operation_active"):
            return
        text = data.get("text", "").strip()

        if not session["authenticated"]:
            _handle_login(session, text, auth, state)
        else:
            _handle_menu(session, text, sid)

    def _handle_login(session, text, auth_mgr, state_mgr):
        if session["login_state"] == "username":
            session["login_username"] = text
            session["login_state"] = "password"
            emit("prompt", {"text": "Password: ", "password": True})

        elif session["login_state"] == "password":
            user = auth_mgr.validate(session["login_username"], text)
            if user:
                session["authenticated"] = True
                session["username"] = user["username"]
                session["role"] = user["role"]

                from app.menus.main_menu import MainMenu

                main = MainMenu()
                session["menu_stack"] = [main]

                ctx = _make_ctx(session)
                display = user.get("display_name", user["username"])
                role_label = user["role"].upper()
                if ctx.is_admin():
                    _render_loading_status(session)

                emit("clear")
                emit(
                    "output",
                    {
                        "text": (
                            f"\nAccess granted.\n"
                            f"Welcome, {display}.\n"
                            f"Clearance level: {role_label}\n\n"
                        ),
                        "effect": "instant",
                    },
                )
                emit("prompt", {"text": "Loading...", "password": False})
                emit("output", {"text": main.render(ctx), "effect": "instant"})
                emit("prompt", {"text": main.get_prompt(ctx), "password": False})
            else:
                emit(
                    "output",
                    {"text": "\n*** ACCESS DENIED ***\n\n", "effect": "instant"},
                )
                session["login_state"] = "username"
                session["login_username"] = None
                emit("prompt", {"text": "Username: ", "password": False})

    def _handle_menu(session, text, sid):
        if not session["menu_stack"]:
            return

        current = session["menu_stack"][-1]
        ctx = _make_ctx(session)
        result = current.handle_input(text, ctx)

        if result is None:
            _render_current_menu(session)

        elif result == "back":
            if len(session["menu_stack"]) > 1:
                session["menu_stack"].pop()
            _render_current_menu(session)

        elif result == "logout":
            session["authenticated"] = False
            session["menu_stack"] = []
            session["login_state"] = "username"
            session["login_username"] = None
            emit("clear")
            emit(
                "output",
                {"text": "\nSession terminated.\n\n", "effect": "instant"},
            )
            emit("prompt", {"text": "Username: ", "password": False})

        elif isinstance(result, tuple) and result[0] == "operation":
            _, description, changes = result
            speed = state.get("config.operation_speed", "60")
            if ctx.is_gm():
                for key, value in changes:
                    state.set(key, value)
                _render_current_menu(session, message=description)
            else:
                _start_operation(session, sid, description, changes, speed)

        elif isinstance(result, tuple) and result[0] == "message":
            _render_current_menu(session, message=result[1])

        else:
            session["menu_stack"].append(result)
            _render_current_menu(session)

    def _render_loading_status(session):
        if not session["authenticated"]:
            return
        ctx = _make_ctx(session)
        if ctx.is_admin():
            emit("output", {"text": LOADING_STATUS, "effect": "typewriter"})
            emit("system_status", {"text": _loading_status_text(ctx), "effect": "typewriter"})

    def _loading_status_text(ctx):
        unknown_status = "██ UNKNOWN ██"
        lines = []
        lines.append("Detecting zone status....................... STARTED")
        for zone_key, zone_name in ZONES:
            gate = ctx.state.get(f"zone.{zone_key}.gate", unknown_status).upper()
            power = ctx.state.get(f"zone.{zone_key}.power", unknown_status).upper()
            system = ctx.state.get(f"zone.{zone_key}.system", unknown_status)
            status = _status_indicator(system)
            zone_name_len = len(zone_name)
            zone_name_len_padding = (34 - zone_name_len) * "."
            if system == "offline":
                lines.append(f".. {zone_name} state {zone_name_len_padding} ██ OFFLINE ██")
                lines.append(f".. {zone_name} power {zone_name_len_padding} {unknown_status}")
                lines.append(f".. {zone_name} gates {zone_name_len_padding} {unknown_status}")
            else:
                lines.append(f".. {zone_name} state {zone_name_len_padding} {status}")
                lines.append(f".. {zone_name} power {zone_name_len_padding} {power}")
                lines.append(f".. {zone_name} gates {zone_name_len_padding} {gate}")
        lines.append("Detecting zone status....................... DONE")
        # lines.append("-" * 52)
        lines.append("Detecting infrastructure status............. STARTED")
        lines.append("Detecting power subsystem status............ STARTED")

        main_gen = ctx.state.get("infra.power.main_generator", unknown_status).upper()
        lines.append(f".. power plant status ...................... {main_gen}")

        backup_gen = ctx.state.get("infra.power.backup_generator", unknown_status).upper()
        lines.append(f".. backup generator status.................. {backup_gen}")

        fuel = ctx.state.get("infra.power.fuel_reserves", unknown_status)
        if int(fuel) < 5:
            lines.append(".. fuel reserves ............................ ██ LEVEL CRITICAL ██")
        elif int(fuel) < 20:
            lines.append(".. fuel reserves ............................ LOW LEVEL WARNING")
        lines.append(f".. fuel reserves ........................... {fuel}%")

        lines.append("Detecting power subsystem status............ DONE")
        lines.append("Detecting water subsystem status............ STARTED")

        pump = ctx.state.get("infra.water.main_pump", unknown_status).upper()
        lines.append(f".. main pump status ........................ {pump}")
        
        treat = ctx.state.get("infra.water.treatment_facility", unknown_status).upper()
        lines.append(f".. treatment facility status ............... {treat}")
        
        res = ctx.state.get("infra.water.reservoir_level", unknown_status)
        if int(res) < 15:
            lines.append(".. reservoir level ......................... ██ LEVEL CRITICAL ██")
        elif int(res) < 50:
            lines.append(".. reservoir level ......................... LOW LEVEL WARNING")
        lines.append(f".. reservoir level ......................... {res}%")

        lines.append("Detecting water subsystem status............ DONE")
        lines.append("Detecting communication subsystem status.... STARTED")

        radio = ctx.state.get("infra.comms.radio_network", unknown_status).upper()
        lines.append(f".. radio network ........................... {radio}")

        sat = ctx.state.get("infra.comms.satellite_uplink", unknown_status).upper()
        lines.append(f".. satellite uplink ........................ {sat}")

        sensors = ctx.state.get("infra.comms.perimeter_sensors", unknown_status).upper()
        lines.append(f".. perimeter sensors ....................... {sensors}")

        lines.append("Detecting communication subsystem status.... DONE")
        lines.append("Detecting infrastructure status............. DONE")
        lines.append("System detection status complete............ OK")
        return "\n".join(lines)

    def _status_indicator(value):
        if value == "offline":
            return "██ OFFLINE ██"
        return value.upper()