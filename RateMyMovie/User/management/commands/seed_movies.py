"""
Demo data for MovieSite: real movies from 1939 to 2025, genres, demo users and reviews.

    python manage.py seed_movies

Safe to run more than once: anything that already exists is skipped.

Notes
- Posters are left empty (poster_url is an ImageField, so posters are uploaded files).
  The site shows a colored placeholder with the title until you upload one in the admin.
- Trailer links open a YouTube search for that movie's trailer.
- runtime_minutes holds the TOTAL minutes (e.g. 148), because runtime_display does
  divmod(runtime_minutes, 60) to show "2h 28m". runtime_hour is filled in to match.
"""
from datetime import timedelta
from urllib.parse import quote_plus

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

# "...models" = models.py of the app this command lives in (up from commands/ and management/),
# so it works whatever the app is called (User, movies, ...)
from ...models import Genre, Movie, Review

# (title, year, runtime in minutes, [genres], overview)
MOVIES = [
    # ---------- Classics ----------
    ("The Wizard of Oz", 1939, 102, ["Fantasy", "Family", "Musical"],
     "A Kansas farm girl is swept by a tornado into a colorful land and must reach a mysterious wizard to find her way home."),
    ("Citizen Kane", 1941, 119, ["Drama", "Mystery"],
     "Reporters piece together the life of a powerful newspaper owner, trying to explain the last word he spoke."),
    ("Casablanca", 1942, 102, ["Drama", "Romance"],
     "In wartime Morocco, a cynical nightclub owner is forced to choose between his old love and helping her escape."),
    ("Singin' in the Rain", 1952, 103, ["Musical", "Comedy", "Romance"],
     "As Hollywood switches from silent films to talkies, a star and a newcomer try to save a troubled production."),
    ("Rear Window", 1954, 112, ["Mystery", "Thriller"],
     "Stuck in his apartment with a broken leg, a photographer starts to believe a neighbor across the courtyard committed murder."),
    ("Seven Samurai", 1954, 207, ["Action", "Drama"],
     "Villagers threatened by bandits hire seven wandering samurai to defend their farms at harvest time."),
    ("Vertigo", 1958, 128, ["Mystery", "Thriller", "Romance"],
     "A retired detective with a fear of heights is hired to follow a woman who seems possessed by the past."),
    ("Some Like It Hot", 1959, 121, ["Comedy", "Romance"],
     "Two musicians who witness a gangland killing escape town by disguising themselves in an all-women band."),
    ("Psycho", 1960, 109, ["Horror", "Thriller"],
     "A woman on the run checks into a quiet roadside motel run by a polite young man and his unseen mother."),
    ("Lawrence of Arabia", 1962, 228, ["Adventure", "Drama", "History"],
     "A British officer unites rival Arab tribes against the Ottoman Empire during the First World War."),
    ("Dr. Strangelove", 1964, 95, ["Comedy"],
     "A rogue general sends bombers to attack the Soviet Union, and the people in charge scramble to stop the end of the world."),
    ("2001: A Space Odyssey", 1968, 149, ["Sci-Fi", "Adventure"],
     "A mysterious black monolith leads humanity from its earliest days to a mission to Jupiter with a calm, watchful computer."),
    ("The Godfather", 1972, 175, ["Crime", "Drama"],
     "The aging head of a crime family slowly hands control of his empire to his reluctant youngest son."),
    ("Jaws", 1975, 124, ["Thriller", "Adventure"],
     "When a great white shark attacks a beach town, the police chief, a scientist and a fisherman go out to hunt it."),
    ("Star Wars", 1977, 121, ["Sci-Fi", "Adventure", "Action"],
     "A farm boy joins a smuggler, a princess and an old knight to fight an empire and its planet-destroying station."),
    ("Alien", 1979, 117, ["Sci-Fi", "Horror"],
     "The crew of a cargo spaceship answers a distress signal and brings back something deadly."),
    ("Raiders of the Lost Ark", 1981, 115, ["Action", "Adventure"],
     "An archaeologist races rival treasure hunters across the globe to find a legendary ancient relic."),
    ("E.T. the Extra-Terrestrial", 1982, 115, ["Sci-Fi", "Family"],
     "A lonely boy befriends an alien stranded on Earth and helps him find a way home."),
    ("Back to the Future", 1985, 116, ["Sci-Fi", "Comedy", "Adventure"],
     "A teenager is sent thirty years into the past in a time-traveling car and must make sure his parents fall in love."),
    ("The Princess Bride", 1987, 98, ["Fantasy", "Adventure", "Romance", "Comedy"],
     "A grandfather reads a tale of a farmhand turned hero who sets out to rescue his true love."),
    ("My Neighbor Totoro", 1988, 86, ["Animation", "Family", "Fantasy"],
     "Two sisters move to the countryside and discover gentle forest spirits living near their new home."),
    ("Goodfellas", 1990, 146, ["Crime", "Drama"],
     "The true story of a young man's rise and fall through three decades in the mob."),
    ("The Silence of the Lambs", 1991, 118, ["Thriller", "Crime", "Horror"],
     "An FBI trainee seeks the help of an imprisoned, brilliant killer to catch another one."),
    ("Jurassic Park", 1993, 127, ["Sci-Fi", "Adventure"],
     "Scientists tour an island theme park filled with cloned dinosaurs just as the security systems fail."),
    ("The Shawshank Redemption", 1994, 142, ["Drama"],
     "A banker sentenced to life in prison forms a lasting friendship and quietly holds on to hope."),
    ("Pulp Fiction", 1994, 154, ["Crime", "Comedy"],
     "The lives of two hitmen, a boxer and a gangster's wife cross in a series of stories told out of order."),
    ("Toy Story", 1995, 81, ["Animation", "Family", "Comedy"],
     "A cowboy doll feels replaced when a shiny space ranger toy becomes his owner's new favorite."),
    ("Titanic", 1997, 194, ["Drama", "Romance"],
     "A young artist and a wealthy woman fall in love aboard the famous ship on its doomed first voyage."),
    ("The Matrix", 1999, 136, ["Sci-Fi", "Action"],
     "A hacker learns that the world he lives in is a simulation, and joins the people fighting it."),

    # ---------- 2000s and 2010s ----------
    ("Spirited Away", 2001, 125, ["Animation", "Fantasy", "Family"],
     "A ten-year-old girl wanders into a world of spirits and must work in a bathhouse to free her parents."),
    ("The Lord of the Rings: The Fellowship of the Ring", 2001, 178, ["Fantasy", "Adventure"],
     "A quiet hobbit sets out with eight companions to destroy a ring of terrible power."),
    ("The Dark Knight", 2008, 152, ["Action", "Crime", "Drama"],
     "Batman faces the Joker, a criminal who wants to prove that anyone can be pushed into chaos."),
    ("Inception", 2010, 148, ["Sci-Fi", "Thriller", "Action"],
     "A thief who steals secrets from people's dreams is offered one last job: planting an idea instead."),
    ("Interstellar", 2014, 169, ["Sci-Fi", "Drama", "Adventure"],
     "With Earth's crops failing, a former pilot leads a mission through a wormhole to find humanity a new home."),
    ("The Grand Budapest Hotel", 2014, 99, ["Comedy", "Drama"],
     "A legendary concierge and his young lobby boy are drawn into the theft of a priceless painting."),
    ("Mad Max: Fury Road", 2015, 120, ["Action", "Sci-Fi", "Adventure"],
     "In a desert wasteland, a rebel driver and a drifter flee a warlord across hundreds of miles of sand."),
    ("Get Out", 2017, 104, ["Horror", "Thriller"],
     "A young man visits his girlfriend's family for the weekend and finds that their welcome hides something."),
    ("Coco", 2017, 105, ["Animation", "Family", "Musical"],
     "A boy who dreams of becoming a musician crosses into the Land of the Dead to find his great-great-grandfather."),
    ("Spider-Man: Into the Spider-Verse", 2018, 117, ["Animation", "Action", "Adventure"],
     "Teenager Miles Morales becomes Spider-Man and teams up with spider-heroes from other dimensions."),
    ("Parasite", 2019, 132, ["Thriller", "Drama", "Comedy"],
     "A poor family schemes its way into the household of a wealthy one, until a secret in the basement surfaces."),

    # ---------- 2020s ----------
    ("Everything Everywhere All at Once", 2022, 139, ["Sci-Fi", "Comedy", "Action"],
     "A laundromat owner in the middle of a tax audit discovers she can tap into the lives of her other selves."),
    ("Top Gun: Maverick", 2022, 130, ["Action", "Drama"],
     "A veteran Navy pilot returns to train a group of young aviators for a near-impossible mission."),
    ("Oppenheimer", 2023, 180, ["Drama", "History"],
     "The story of the physicist who led the project to build the atomic bomb, and what it cost him."),
    ("Barbie", 2023, 114, ["Comedy", "Fantasy"],
     "After an existential crisis, Barbie leaves her perfect pink world for the real one."),
    ("Spider-Man: Across the Spider-Verse", 2023, 140, ["Animation", "Action", "Adventure"],
     "Miles Morales is pulled across the multiverse and clashes with a society of spider-heroes."),
    ("Past Lives", 2023, 106, ["Drama", "Romance"],
     "Two childhood friends from Seoul reconnect decades later in New York and face the paths they didn't take."),
    ("The Boy and the Heron", 2023, 124, ["Animation", "Fantasy"],
     "Grieving his mother, a boy follows a talking grey heron into a strange world between life and death."),
    ("Dune: Part Two", 2024, 166, ["Sci-Fi", "Adventure"],
     "Paul Atreides unites with the desert Fremen to take revenge on those who destroyed his family."),
    ("Inside Out 2", 2024, 96, ["Animation", "Family", "Comedy"],
     "As Riley becomes a teenager, new emotions like Anxiety move into headquarters."),
    ("Wicked", 2024, 160, ["Musical", "Fantasy"],
     "Before Dorothy arrives, two very different young witches meet at school in the Land of Oz."),
    ("The Wild Robot", 2024, 102, ["Animation", "Family", "Sci-Fi"],
     "A robot shipwrecked on a wild island learns to survive and raises an orphaned gosling."),
    ("Anora", 2024, 139, ["Comedy", "Drama", "Romance"],
     "A young Brooklyn dancer's whirlwind marriage to the son of a Russian oligarch is put to the test."),
    ("Conclave", 2024, 120, ["Thriller", "Drama"],
     "A cardinal running the secret vote for a new pope uncovers scandals among the candidates."),
    ("Sinners", 2025, 137, ["Horror", "Thriller", "Drama"],
     "Twin brothers return to their Mississippi hometown to open a juke joint, and something evil comes with the night."),
    ("Superman", 2025, 129, ["Action", "Sci-Fi", "Adventure"],
     "Superman tries to balance his alien heritage with his human family while facing Lex Luthor."),
    ("F1", 2025, 155, ["Drama", "Sports"],
     "A veteran racing driver comes out of retirement to mentor a rookie on a struggling Formula One team."),
    ("Weapons", 2025, 128, ["Horror", "Mystery"],
     "When all but one child from the same class disappear on the same night, a town searches for answers."),
]

STAFF_PICKS = {"Casablanca", "Spirited Away", "Sinners"}

DEMO_PASSWORD = "moviesite123"

# (username, bio)
USERS = [
    ("maya", "Animation fan. Will cry at anything by Studio Ghibli."),
    ("jordan", "Sci-fi first, everything else second."),
    ("sam", "I watch one old movie and one new movie every week."),
    ("priya", "Horror and thrillers. The scarier the better."),
    ("leo", "Musicals, comedies and anything with a great soundtrack."),
]

# (username, movie title, rating, comment, days ago)
# Reviews from the last 7 days make a movie "trending" on the homepage.
REVIEWS = [
    ("maya", "Spirited Away", 5, "Every frame is beautiful. I notice something new every time.", 2),
    ("sam", "Spirited Away", 5, "", 3),
    ("leo", "Spirited Away", 4, "The soundtrack alone is worth it.", 20),
    ("maya", "My Neighbor Totoro", 5, "The bus stop scene in the rain is perfect.", 30),
    ("maya", "The Boy and the Heron", 4, "Strange and gorgeous. Needs a second watch.", 1),
    ("maya", "Coco", 5, "Bring tissues. The last song got the whole room.", 4),
    ("maya", "Inside Out 2", 4, "Anxiety is far too relatable.", 5),
    ("maya", "The Wild Robot", 5, "Didn't expect a robot movie to hit this hard.", 2),
    ("jordan", "Dune: Part Two", 5, "Huge in every way. See it on the biggest screen you can.", 1),
    ("jordan", "Interstellar", 5, "The docking scene alone is worth it.", 15),
    ("jordan", "Inception", 4, "Confusing the first time, brilliant the second.", 40),
    ("jordan", "The Matrix", 5, "Holds up better than I expected.", 2),
    ("jordan", "2001: A Space Odyssey", 4, "Slow, but nothing else looks like it.", 60),
    ("jordan", "Alien", 5, "", 25),
    ("jordan", "Everything Everywhere All at Once", 5, "Chaotic in the best way, and it has a real heart.", 6),
    ("sam", "Casablanca", 5, "Every line is a classic for a reason.", 3),
    ("sam", "Citizen Kane", 4, "Easier to admire than to love, but wow.", 50),
    ("sam", "Rear Window", 5, "Hitchcock building tension with one apartment.", 2),
    ("sam", "Seven Samurai", 5, "Three and a half hours that fly by.", 35),
    ("sam", "Parasite", 5, "Funny, then terrifying. The tone shifts are incredible.", 1),
    ("sam", "Past Lives", 5, "Quiet and devastating.", 4),
    ("sam", "Oppenheimer", 4, "", 12),
    ("sam", "The Godfather", 5, "", 45),
    ("priya", "Sinners", 5, "Part blues musical, part vampire movie, all great.", 1),
    ("priya", "Weapons", 4, "Kept me guessing until the very end.", 3),
    ("priya", "Get Out", 5, "Smart, funny and genuinely scary.", 18),
    ("priya", "Psycho", 5, "", 55),
    ("priya", "The Silence of the Lambs", 5, "Two great performances face to face.", 22),
    ("priya", "Jaws", 4, "Still makes me nervous at the beach.", 9),
    ("priya", "Parasite", 4, "", 2),
    ("leo", "Singin' in the Rain", 5, "The title number never gets old.", 28),
    ("leo", "Wicked", 4, "Defying Gravity in a theater gave me chills.", 5),
    ("leo", "Barbie", 4, "Funnier and sharper than I expected.", 10),
    ("leo", "The Grand Budapest Hotel", 5, "Every shot looks like a little cake.", 3),
    ("leo", "Some Like It Hot", 5, "", 33),
    ("leo", "Back to the Future", 5, "A perfect script.", 14),
    ("leo", "Top Gun: Maverick", 4, "Better than the original.", 8),
    ("leo", "Anora", 4, "Wild, funny and sad all at once.", 2),
]


def trailer_search(title, year):
    return f"https://www.youtube.com/results?search_query={quote_plus(f'{title} {year} trailer')}"


class Command(BaseCommand):
    help = "Add real demo movies (1939-2025), genres, demo users and reviews."

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        now = timezone.now()

        # ---------- Genres and movies ----------
        new_movies = 0
        for title, year, minutes, genre_names, overview in MOVIES:
            movie, created = Movie.objects.get_or_create(
                slug=slugify(f"{title}-{year}"),
                defaults={
                    "title": title,
                    "year": year,
                    "runtime_minutes": minutes,          # total minutes, e.g. 148
                    "runtime_hour": minutes // 60,       # e.g. 2
                    "overview": overview,
                    "trailer_url": trailer_search(title, year),
                    "is_featured": title in STAFF_PICKS,
                },
            )
            new_movies += created
            for name in genre_names:
                genre, _ = Genre.objects.get_or_create(name=name, defaults={"slug": slugify(name)})
                movie.genres.add(genre)

        # ---------- Demo users ----------
        users = {}
        for username, bio in USERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"email": f"{username}@example.com", "bio": bio},
            )
            if created:
                user.set_password(DEMO_PASSWORD)          # stores a hash, not the password
                user.save()
            users[username] = user

        # ---------- Reviews ----------
        new_reviews = 0
        for username, title, rating, comment, days_ago in REVIEWS:
            movie = Movie.objects.get(title=title)
            review, created = Review.objects.get_or_create(
                user=users[username],
                movie=movie,
                defaults={"rating": rating, "comment": comment},
            )
            if created:
                # created_at is filled in automatically as "now"; move it back in time
                when = now - timedelta(days=days_ago)
                Review.objects.filter(pk=review.pk).update(created_at=when, updated_at=when)
                new_reviews += 1

        self.stdout.write(self.style.SUCCESS(
            f"Added {new_movies} movies and {new_reviews} reviews. "
            f"Totals: {Movie.objects.count()} movies, {Genre.objects.count()} genres, "
            f"{Review.objects.count()} reviews, {User.objects.count()} users.\n"
            f"Demo logins: {', '.join(u for u, _ in USERS)} (password: {DEMO_PASSWORD})"
        ))