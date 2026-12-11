from django.urls import path
from . import views

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("usersignup/", views.UsersingupView.as_view(), name="usersignup"),
    path("movies/", views.MovieCatalogView.as_view(), name="movie_catalog"),
    path("movies/<slug:slug>/", views.MovieDetailView.as_view(), name="movie_detail")
]
