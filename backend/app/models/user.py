import hmac

from config import GRADE, USERS
from app.models.user_pro import UserPro


class User():
    def checkPassword(username, password):
        if not isinstance(username, str) or not isinstance(password, str):
            return False
        expected_password = USERS.get(username)
        return expected_password is not None and hmac.compare_digest(expected_password, password)

    def getAuthenticatedUser(username, user_id):
        """Return the session identity only when it still belongs to a real user."""
        if not isinstance(username, str) or not username:
            return None
        if not isinstance(user_id, int) or isinstance(user_id, bool) or user_id < 1:
            return None

        if GRADE != "base":
            get_user_by_name = getattr(UserPro, "get_user_by_name", None)
            if not callable(get_user_by_name):
                return None
            userinfo = get_user_by_name(username)
            if userinfo and userinfo.get("user_id") == user_id:
                return userinfo
            return None

        if user_id == 1 and username in USERS:
            return {"username": username, "user_id": user_id}
        return None
