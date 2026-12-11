from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import ChatMessage, Profile, Tweet


class StyledFormMixin:
    def _style_fields(self):
        for field in self.fields.values():
            existing = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = f"{existing} form-control".strip()


class TweetForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Tweet
        fields = ["text", "photo"]
        widgets = {
            "text": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Share an update, idea, or quick thought...",
                    "maxlength": 280,
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()


class MessageForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = ChatMessage
        fields = ["body", "image", "video", "voice"]
        widgets = {
            "body": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Write a message or attach media...",
                    "maxlength": 1000,
                }
            ),
            "image": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "video": forms.ClearableFileInput(attrs={"accept": "video/*"}),
            "voice": forms.ClearableFileInput(attrs={"accept": "audio/*"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()
        self.fields["image"].label = "Picture"
        self.fields["video"].label = "Video"
        self.fields["voice"].label = "Voice"


class UserRegistrationForm(StyledFormMixin, UserCreationForm):
    display_name = forms.CharField(max_length=80, required=False)
    email = forms.EmailField()

    class Meta:
        model = User
        fields = ("display_name", "username", "email", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("This email is already registered.")
        return email

    def save(self, commit=True):
        user = super().save(commit=commit)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save(update_fields=["email"])
        profile = user.profile
        profile.display_name = self.cleaned_data.get("display_name", "").strip()
        if commit:
            profile.save()
        return user


class StyledAuthenticationForm(StyledFormMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()


class ProfilePictureForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["profile_picture"]
        widgets = {
            "profile_picture": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()
        self.fields["profile_picture"].label = "Profile picture"
