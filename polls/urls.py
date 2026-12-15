from django.urls import path

from . import views

app_name = "polls"

urlpatterns = [
    path("", views.index_view, name="index"),
    path("register/", views.register_view, name="register"),
    path("login/", views.CustomLoginView.as_view(), name="login"),
    path("logout/", views.CustomLogoutView.as_view(), name="logout"),
    path("create/", views.create_poll_view, name="create"),
    path("vote/<int:choice_id>/", views.vote_view, name="vote"),
    path("poll/<int:poll_id>/delete/", views.delete_poll_view, name="delete"),
]
