import uuid
import threading


_lock = threading.Lock()
active_operations = {}


def create_operation(sid, description, changes):
    """Register a pending state change. Returns the operation id."""
    op_id = uuid.uuid4().hex[:8]
    with _lock:
        active_operations[op_id] = {
            "op_id": op_id,
            "sid": sid,
            "description": description,
            "changes": changes,
            "progress": 0,
        }
    return op_id


def advance_operation(op_id, amount=10):
    """Advance progress by amount%. Returns new progress or None if not found."""
    with _lock:
        op = active_operations.get(op_id)
        if op is None:
            return None
        op["progress"] = min(op["progress"] + amount, 100)
        return op["progress"]


def get_operation(op_id):
    """Return a copy of the operation dict, or None."""
    with _lock:
        op = active_operations.get(op_id)
        return dict(op) if op else None


def complete_operation(op_id):
    """Remove and return the operation."""
    with _lock:
        return active_operations.pop(op_id, None)


def get_active_operations():
    """Return a list of all active operations (copies)."""
    with _lock:
        return [dict(op) for op in active_operations.values()]
