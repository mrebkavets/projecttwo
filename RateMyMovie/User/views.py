from django.shortcuts import render
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from .models import User, Genre, Movie, WatchlistItem
from .forms import SignUpForm
from django.contrib.auth import get_user_model
from datetime import timedelta
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import redirect_to_login
from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView
from django.views.generic.edit import FormMixin

User = get_user_model()


def get_next_url(request):
    """
    Where to go after signing up.

    Uses ?next= (or the hidden "next" field) when it points to a page on THIS
    site, e.g. the movie the visitor wanted to review. Anything else, including
    links to other websites, falls back to LOGIN_REDIRECT_URL (the homepage).
    """
    next_url = request.POST.get("next") or request.GET.get("next") or ""
    is_safe = url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    )
    return next_url if is_safe else settings.LOGIN_REDIRECT_URL


class UsersingupView(CreateView):
    form_class = SignUpForm
    template_name = 'registration/signup.html'
    success_url = reverse_lazy('login')

class HomeView(ListView):
    template_name = 'home.html'
    model = Movie

    def get_context_data(self, **kwargs):
            context = super().get_context_data(**kwargs)
            
            context["genres"] = Genre.objects.all()
            context["movies_list_featured"] = Movie.objects.filter(is_featured=True).order_by("-created_at")[:1]
            context["movies_list_featured_weekly"] = Movie.objects.filter(is_featured=True).order_by("-created_at")[1:8]
            context["movies_list"] = Movie.objects.all().order_by("-created_at")[:3]
            context["movies_list_action"] = Movie.objects.filter(genres__name="Action").order_by("-created_at")[:2]
            context["movies_list_comedy"] = Movie.objects.filter(genres__name="Comedy").order_by("-created_at")[:2]
            context["movies_list_drama"] = Movie.objects.filter(genres__name="Drama").order_by("-created_at")[:7]   
            #context["movies_list"] = Movie.objects.filter(genres__in=context["genres"]).order_by("-created_at")[:7]    

            return context
    

class MovieDetailView( DetailView):
    model = Movie
    template_name = "movie_detail.html"
    context_object_name = "movie"           # the template uses {{ movie }}
    slug_field = "slug"                     # the Movie field to look up by
    slug_url_kwarg = "slug"                 # the name in the URL: movies/<slug:slug>/