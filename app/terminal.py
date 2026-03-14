import os
import eventlet
from flask import request
from flask_socketio import emit

from app.menu_engine import MenuContext
from app import operations

sessions = {}

_splash_path = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "config", "boot_screen.txt"
)
with open(_splash_path) as _f:
    SPLASH_ART = _f.read()

BOOT_TEXT = """\
INGEN SYSTEMS BIOS v2.3
Copyright (C) 1989-1993 International Genetics Technologies, Inc.

Memory Test.......... 640K OK
Extended Memory...... 16384K OK

Loading INGEN ParkOS v4.0.5...

Initializing network interface......... OK
Connecting to Isla Neldar Control Net.. OK
Loading security modules............... OK
Loading park management subsystems..... OK
Loading zone control matrices.......... OK

════════════════════════════════════════════════
  INGEN JURASSIC PARK - OPERATIONS TERMINAL
  Isla Neldar - Site A
  RESTRICTED ACCESS - AUTHORIZED PERSONNEL ONLY
════════════════════════════════════════════════

"""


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
