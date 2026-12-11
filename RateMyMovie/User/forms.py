
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model
from .models import Review

User = get_user_model()


class SignUpForm(UserCreationForm):
    """
    Custom user signup form with email validation.
    """

    email = forms.EmailField(
        required=True,
        help_text="We'll only use it if you forget your password.",
    )

    class Meta:
        model = User
        fields = ["username", "email"]

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "An account with this email already exists."
            )

        return email


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["rating", "comment"]
        widgets = {
            "rating": forms.RadioSelect,
            "comment": forms.Textarea(attrs={
                "rows": 4,
                "placeholder": "What did you think of the movie?",
                "class": "form-control",
            }),
        }
