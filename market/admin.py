from django.contrib import admin
from .models import Listing, Order, Conversation, Message

admin.site.register(Listing)
admin.site.register(Order)
admin.site.register(Conversation)
admin.site.register(Message)