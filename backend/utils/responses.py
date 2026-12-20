from flask import jsonify


def ok(**data):
    return jsonify({"ok": True, **data})


def fail(message, status=400):
    return jsonify({"ok": False, "error": message}), status
