from .models import Notification


def user_notifications(request):
    if request.user.is_authenticated:

        alerts = Notification.objects.filter(user=request.user).order_by('-created_at')[:5]

        unread = Notification.objects.filter(user=request.user, is_read=False).count()
        return {'notifications': alerts, 'unread_count': unread}


    return {'notifications': [], 'unread_count': 0}

from taggit.models import Tag

def global_tags(request):
    return {'global_tags': Tag.objects.all()}