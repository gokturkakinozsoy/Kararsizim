from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

User = get_user_model()


class RegisterForm(UserCreationForm):
    username = forms.CharField(
        label="Kullanıcı Adı",
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "placeholder": "ornek_kullanici",
                "autocomplete": "username",
            }
        ),
        help_text="Anketlerde yalnızca bu kullanıcı adın görünür.",
    )
    email = forms.EmailField(
        label="E-posta",
        required=True,
        widget=forms.EmailInput(
            attrs={
                "placeholder": "ornek@eposta.com",
                "autocomplete": "email",
            }
        ),
        help_text="E-posta adresin gizli tutulur ve başka kullanıcılara gösterilmez.",
    )
    password1 = forms.CharField(
        label="Parola",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "placeholder": "En az 8 karakter",
                "autocomplete": "new-password",
            }
        ),
    )
    password2 = forms.CharField(
        label="Parola (Tekrar)",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "placeholder": "Parolanı tekrar gir",
                "autocomplete": "new-password",
            }
        ),
    )

    class Meta:
        model = User
        fields = ("username", "email")

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("Bu kullanıcı adı zaten alınmış.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Bu e-posta adresi zaten kayıtlı.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label="Kullanıcı Adı veya E-posta",
        widget=forms.TextInput(
            attrs={
                "placeholder": "Kullanıcı adın veya e-posta adresin",
                "autocomplete": "username",
                "autofocus": True,
            }
        ),
    )
    password = forms.CharField(
        label="Parola",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "placeholder": "Parolan",
                "autocomplete": "current-password",
            }
        ),
    )

    error_messages = {
        "invalid_login": "Kullanıcı adı/e-posta veya parola hatalı.",
        "inactive": "Bu hesap aktif değil.",
    }
