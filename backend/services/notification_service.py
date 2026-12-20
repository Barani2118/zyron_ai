from ..models import notifications


def overview(conn, user_id):
    return {"items": notifications.list_for_user(conn, user_id), "unread": notifications.unread_count(conn, user_id)}
