from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render

from .forms import LoginForm, RegisterForm


def index_view(request):
    return render(request, "polls/index.html")


def register_view(request):
    if request.user.is_authenticated:
        return redirect("polls:index")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user, backend="polls.backends.UsernameOrEmailBackend")
            messages.success(
                request,
                f"Hoş geldin, {user.username}! Hesabın başarıyla oluşturuldu.",
            )
            return redirect("polls:index")
    else:
        form = RegisterForm()

    return render(request, "registration/register.html", {"form": form})


class CustomLoginView(LoginView):
    template_name = "registration/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Tekrar hoş geldin, {self.request.user.username}!")
        return response


class CustomLogoutView(LogoutView):
    def dispatch(self, request, *args, **kwargs):
        if request.method == "POST" and request.user.is_authenticated:
            messages.info(request, "Hesabından çıkış yapıldı.")
        return super().dispatch(request, *args, **kwargs)


@login_required
def create_poll_view(request):
    messages.info(request, "Anket oluşturma ekranı Faz 3'te aktif edilecek.")
    return redirect("polls:index")
