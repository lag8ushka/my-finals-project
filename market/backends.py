from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import User

class EmailBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        try:
            user = User.objects.filter(email=username).first()

            if user is None:
                return None

        except Exception:
            return None

        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None