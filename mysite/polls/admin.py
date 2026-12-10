from django.contrib import admin

from .models import Choice, Question, Vote


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 2
    min_num = 2
    validate_min = True


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('question_text', 'starts_at', 'ends_at')
    list_filter = ('starts_at', 'ends_at')
    inlines = [ChoiceInline]


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ('user', 'question', 'choice')
    list_filter = ('question',)
    readonly_fields = ('user', 'question', 'choice')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
