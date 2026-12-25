from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q


class EmailOrUsernameBackend(ModelBackend):
    """Authenticate with either a username or a verified account's email address."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        if username is None:
            username = kwargs.get(UserModel.USERNAME_FIELD)
        if username is None or password is None:
            return None
        identifier = username.strip()
        user = (
            UserModel.objects.filter(Q(username__iexact=identifier) | Q(email__iexact=identifier))
            .order_by('pk')
            .first()
        )
        if user is None:
            # Mitigate timing differences between unknown and known identifiers.
            UserModel().set_password(password)
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
