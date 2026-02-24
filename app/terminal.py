from flask import request
from flask_socketio import emit

from app.menu_engine import MenuContext

sessions = {}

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
            messages=messages,
        )

    def _render_current_menu(session, message=None):
        if not session["menu_stack"]:
            return
        menu = session["menu_stack"][-1]
        ctx = _make_ctx(session)
        emit("clear")
        if message:
            emit("output", {"text": f"\n{message}\n\n", "effect": "instant"})
        emit("output", {"text": menu.render(ctx), "effect": "instant"})
        emit("prompt", {"text": menu.get_prompt(ctx), "password": False})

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
        }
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
        text = data.get("text", "").strip()

        if not session["authenticated"]:
            _handle_login(session, text, auth, state)
        else:
            _handle_menu(session, text)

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

    def _handle_menu(session, text):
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

        elif isinstance(result, tuple) and result[0] == "message":
            _render_current_menu(session, message=result[1])

        else:
            session["menu_stack"].append(result)
            _render_current_menu(session)
