from django.contrib import admin
from django.utils.html import format_html
from .models import User, Genre, Movie, WatchlistItem

class GenreAdmin(admin.ModelAdmin):
    list_display = ['name']
    prepopulated_fields = {'slug': ('name',)}

class MovieAdmin(admin.ModelAdmin):
    list_display = ['title', 'year']
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ['poster_preview']

    @admin.display(description='Poster preview')
    def poster_preview(self, obj):
        if not obj or not obj.poster_url:
            return 'No poster uploaded.'
        if not obj.poster_url.storage.exists(obj.poster_url.name):
            return format_html(
                '<strong style="color:#b32d2e">{}</strong>',
                'Poster file is missing from the media folder. '
                'Choose a file above and save to upload it again.',
            )
        return format_html(
            '<img src="{}" alt="Poster for {}" style="max-height:280px;max-width:190px;object-fit:contain">',
            obj.poster_url.url,
            obj.title,
        )

class WatchlistItemAdmin(admin.ModelAdmin):
    list_display = ['user', 'movie', 'added_at']

# Register your models here.
admin.site.register(User)
admin.site.register(Genre, GenreAdmin)
admin.site.register(Movie, MovieAdmin)
admin.site.register(WatchlistItem, WatchlistItemAdmin)
