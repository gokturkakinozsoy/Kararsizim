from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import F
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import LoginForm, PollCreateForm, RegisterForm
from .models import Choice, Poll, VoteRecord
from .ratelimit import get_client_ip, is_rate_limited, rate_limit

POLLS_PER_PAGE = 20


def _get_voted_map(request, poll_ids: list[int] | None = None) -> dict[int, int | None]:
    """Return {poll_id: choice_id} for polls the current user or guest session voted on."""
    if poll_ids is not None and not poll_ids:
        return {}

    if request.user.is_authenticated:
        qs = VoteRecord.objects.filter(user=request.user)
    else:
        session_key = request.session.session_key
        if not session_key:
            return {}
        qs = VoteRecord.objects.filter(session_key=session_key)

    if poll_ids is not None:
        qs = qs.filter(poll_id__in=poll_ids)

    return dict(qs.values_list("poll_id", "choice_id"))


def _serialize_poll_results(poll: Poll, voted_choice_id: int | None) -> dict:
    choices = list(poll.choices.all())
    total_votes = sum(c.votes for c in choices)
    max_votes = max((c.votes for c in choices), default=0)
    serialized_choices = []
    for c in choices:
        percentage = round((c.votes / total_votes) * 100) if total_votes > 0 else 0
        serialized_choices.append(
            {
                "id": c.id,
                "text": c.text,
                "votes": c.votes,
                "percentage": percentage,
                "is_selected": c.id == voted_choice_id,
                "is_leader": max_votes > 0 and c.votes == max_votes,
            }
        )
    return {
        "poll_id": poll.id,
        "total_votes": total_votes,
        "voted_choice_id": voted_choice_id,
        "choices": serialized_choices,
    }


def _wants_json(request) -> bool:
    return (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in request.headers.get("Accept", "")
    )


def index_view(request):
    polls_qs = Poll.objects.select_related("author").prefetch_related("choices").all()
    paginator = Paginator(polls_qs, POLLS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get("page"))

    page_polls = list(page_obj.object_list)
    voted_map = _get_voted_map(request, poll_ids=[poll.id for poll in page_polls])

    poll_items = []
    for poll in page_polls:
        has_voted = poll.id in voted_map
        voted_choice_id = voted_map.get(poll.id)
        results = _serialize_poll_results(poll, voted_choice_id)
        poll_items.append(
            {
                "poll": poll,
                "has_voted": has_voted,
                "voted_choice_id": voted_choice_id,
                "total_votes": results["total_votes"],
                "choices": results["choices"],
                "can_delete": (
                    request.user.is_authenticated
                    and poll.author_id == request.user.id
                ),
            }
        )

    return render(
        request,
        "polls/index.html",
        {
            "poll_items": poll_items,
            "page_obj": page_obj,
            "total_poll_count": paginator.count,
        },
    )


def _claim_guest_votes(old_session_key: str | None, user) -> None:
    """Attach any guest VoteRecords from the pre-login session to the authenticated user."""
    if not old_session_key:
        return

    guest_records = list(
        VoteRecord.objects.filter(session_key=old_session_key, user__isnull=True)
    )
    if not guest_records:
        return

    existing_poll_ids = set(
        VoteRecord.objects.filter(
            user=user, poll_id__in=[record.poll_id for record in guest_records]
        ).values_list("poll_id", flat=True)
    )

    for record in guest_records:
        if record.poll_id in existing_poll_ids:
            continue
        try:
            with transaction.atomic():
                VoteRecord.objects.filter(pk=record.pk, user__isnull=True).update(
                    user=user,
                    session_key=None,
                )
        except IntegrityError:
            continue


@rate_limit(scope="register", limit=5, window_seconds=600, methods=("POST",))
def register_view(request):
    if request.user.is_authenticated:
        return redirect("polls:index")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            old_session_key = request.session.session_key
            try:
                with transaction.atomic():
                    user = form.save()
            except IntegrityError:
                form.add_error(
                    None,
                    "Bu kullanıcı adı veya e-posta adresi zaten kayıtlı. Lütfen farklı bir bilgi dene.",
                )
            else:
                login(request, user, backend="polls.backends.UsernameOrEmailBackend")
                _claim_guest_votes(old_session_key, user)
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

    def post(self, request, *args, **kwargs):
        if is_rate_limited(
            scope="login",
            identifier=f"ip:{get_client_ip(request)}",
            limit=10,
            window_seconds=300,
        ):
            return HttpResponse(
                "Çok fazla giriş denemesi yaptınız. Lütfen birkaç dakika sonra tekrar deneyin.",
                status=429,
            )
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        old_session_key = self.request.session.session_key
        response = super().form_valid(form)
        _claim_guest_votes(old_session_key, self.request.user)
        messages.success(
            self.request,
            f"Tekrar hoş geldin, {self.request.user.username}!",
        )
        return response


class CustomLogoutView(LogoutView):
    def dispatch(self, request, *args, **kwargs):
        if request.method == "POST" and request.user.is_authenticated:
            messages.info(request, "Hesabından çıkış yapıldı.")
        return super().dispatch(request, *args, **kwargs)


@login_required
@rate_limit(scope="create_poll", limit=10, window_seconds=600, methods=("POST",), by_user=True)
def create_poll_view(request):
    if request.method == "POST":
        raw_choices = request.POST.getlist("choices")
        form = PollCreateForm(request.POST, choice_values=raw_choices)
        if form.is_valid():
            with transaction.atomic():
                poll = Poll.objects.create(
                    author=request.user,
                    question=form.cleaned_data["question"],
                )
                Choice.objects.bulk_create(
                    [Choice(poll=poll, text=text) for text in form.cleaned_choices]
                )
            messages.success(request, "Anketin yayınlandı! Topluluk oy vermeye başlayabilir.")
            return redirect("polls:index")
        choice_inputs = raw_choices if len(raw_choices) >= 2 else (raw_choices + ["", ""])[:2]
    else:
        form = PollCreateForm()
        choice_inputs = ["", ""]

    return render(
        request,
        "polls/create.html",
        {
            "form": form,
            "choice_inputs": choice_inputs,
        },
    )


@require_POST
@rate_limit(scope="vote", limit=30, window_seconds=60, methods=("POST",))
def vote_view(request, choice_id):
    choice = get_object_or_404(Choice.objects.select_related("poll"), pk=choice_id)
    poll = choice.poll

    if request.user.is_authenticated:
        vote_kwargs = {
            "poll": poll,
            "choice": choice,
            "user": request.user,
        }
    else:
        if not request.session.session_key:
            request.session.create()
        vote_kwargs = {
            "poll": poll,
            "choice": choice,
            "session_key": request.session.session_key,
        }

    already_voted = False
    voted_choice_id = choice.id

    try:
        with transaction.atomic():
            VoteRecord.objects.create(**vote_kwargs)
            Choice.objects.filter(pk=choice.pk).update(votes=F("votes") + 1)
    except IntegrityError:
        already_voted = True
        if request.user.is_authenticated:
            existing = VoteRecord.objects.filter(poll=poll, user=request.user).first()
        else:
            existing = VoteRecord.objects.filter(
                poll=poll, session_key=request.session.session_key
            ).first()
        voted_choice_id = existing.choice_id if existing else None

    if _wants_json(request):
        poll_refreshed = Poll.objects.prefetch_related("choices").get(pk=poll.pk)
        payload = _serialize_poll_results(poll_refreshed, voted_choice_id)
        payload["already_voted"] = already_voted
        status_code = 409 if already_voted else 200
        return JsonResponse(payload, status=status_code)

    if already_voted:
        messages.info(request, "Bu ankete daha önce oy verdin.")
    else:
        messages.success(request, "Oyun kaydedildi!")
    return redirect("polls:index")


@login_required
@require_POST
def delete_poll_view(request, poll_id):
    poll = get_object_or_404(Poll, pk=poll_id)
    if poll.author_id != request.user.id:
        return HttpResponseForbidden("Bu anketi silme yetkiniz yok.")

    poll.delete()
    messages.info(request, "Anketin silindi.")
    return redirect("polls:index")
