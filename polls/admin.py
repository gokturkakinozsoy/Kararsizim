from django.contrib import admin

from .models import Choice, Poll, VoteRecord


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 2
    max_num = 5


@admin.register(Poll)
class PollAdmin(admin.ModelAdmin):
    list_display = ("question", "author", "created_at")
    search_fields = ("question", "author__username")
    list_filter = ("created_at",)
    inlines = [ChoiceInline]


@admin.register(Choice)
class ChoiceAdmin(admin.ModelAdmin):
    list_display = ("text", "poll", "votes")
    search_fields = ("text", "poll__question")


@admin.register(VoteRecord)
class VoteRecordAdmin(admin.ModelAdmin):
    list_display = ("poll", "choice", "user", "session_key", "created_at")
    list_filter = ("created_at",)
