from django.conf import settings
from django.contrib import messages
from django.db.models import Avg, Count, Q
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.generic import CreateView, DetailView, ListView, TemplateView
from .models import Genre, Movie, Review


from .forms import ReviewForm, SignUpForm

def home(request):
    return HomeView.as_view()(request)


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

class HomeView(TemplateView):
    template_name = 'home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        movies = Movie.objects.prefetch_related("genres").annotate(
            average_rating=Avg("reviews__rating"),
            review_count=Count("reviews", distinct=True),
        )
        featured = list(movies.filter(is_featured=True).order_by("-created_at")[:6])
        context["featured_movies"] = featured
        context["featured_movie"] = featured[0] if featured else movies.order_by("title").first()
        if self.request.user.is_authenticated:
            rated_ids = Review.objects.filter(user=self.request.user).values("movie_id")
            movies_to_rate = movies.exclude(pk__in=rated_ids)
        else:
            movies_to_rate = movies
        context["movies_to_rate"] = movies_to_rate.order_by("-review_count", "title")[:3]
        context["movie_count"] = Movie.objects.count()
        return context


class MovieCatalogView(ListView):
    template_name = "catalog.html"
    context_object_name = "movies"
    model = Movie
    paginate_by = 24

    def get_queryset(self):
        queryset = Movie.objects.prefetch_related("genres").annotate(
            average_rating=Avg("reviews__rating"),
            review_count=Count("reviews", distinct=True),
        )
        query = self.request.GET.get("q", "").strip()
        genre = self.request.GET.get("genre", "").strip()
        if query:
            queryset = queryset.filter(Q(title__icontains=query) | Q(overview__icontains=query))
        if genre:
            queryset = queryset.filter(genres__slug=genre)
        return queryset.distinct().order_by("title")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_query"] = self.request.GET.get("q", "").strip()
        context["selected_genre"] = self.request.GET.get("genre", "").strip()
        context["genres"] = Genre.objects.all()
        return context


class MovieDetailView(DetailView):
    model = Movie
    template_name = "movie_detail.html"
    context_object_name = "movie"
    slug_field = "slug"
    slug_url_kwarg = "slug"

    def get_queryset(self):
        return Movie.objects.prefetch_related("genres", "reviews__user").annotate(
            average_rating=Avg("reviews__rating"),
            review_count=Count("reviews", distinct=True),
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        movie = context["movie"]
        existing_review = None
        if self.request.user.is_authenticated:
            existing_review = movie.reviews.filter(user=self.request.user).first()
        context["review_form"] = kwargs.get("review_form") or ReviewForm(instance=existing_review)
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        if not request.user.is_authenticated:
            return redirect(f"{reverse_lazy('login')}?next={request.path}#rate")

        existing_review = self.object.reviews.filter(user=request.user).first()
        form = ReviewForm(request.POST, instance=existing_review)
        if form.is_valid():
            review = form.save(commit=False)
            review.movie = self.object
            review.user = request.user
            review.save()
            messages.success(request, "Your rating has been saved.")
            return redirect(self.object.get_absolute_url())

        return self.render_to_response(self.get_context_data(object=self.object, review_form=form))
