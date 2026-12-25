
import pytest
from django.conf import settings
from django.urls import reverse

from shelter.models import CustomUser


@pytest.mark.django_db
def test_signup_creates_user_and_logs_them_in(client, valid_signup_data):
    response = client.post(
        reverse("shelter:signup"),
        valid_signup_data,
    )

    assert response.status_code == 302
    assert CustomUser.objects.filter(username="test_adopter").exists()
    assert "_auth_user_id" in client.session


@pytest.mark.django_db
def test_signup_invalid_data_does_not_create_user(client, valid_signup_data):
    valid_signup_data["password2"] = "DifferentPassword!739"

    response = client.post(
        reverse("shelter:signup"),
        valid_signup_data,
    )

    assert response.status_code == 200
    assert not CustomUser.objects.filter(username="test_adopter").exists()
    assert response.context["form"].errors


@pytest.mark.django_db
def test_signup_uses_default_redirect_when_next_is_missing(
    client, valid_signup_data
):
    response = client.post(
        reverse("shelter:signup"),
        valid_signup_data,
    )

    assert response.status_code == 302
    assert response.url == reverse(settings.LOGIN_REDIRECT_URL)


@pytest.mark.django_db
def test_signup_does_not_redirect_to_external_next_url(
    client, valid_signup_data
):
    response = client.post(
        f"{reverse('shelter:signup')}?next=https://example.com/phishing",
        valid_signup_data,
    )

    assert response.status_code == 302
    assert response.url != "https://example.com/phishing"


@pytest.mark.django_db
def test_signup_allows_safe_local_next_url(client, valid_signup_data):
    next_url = "/animals/"

    response = client.post(
        f"{reverse('shelter:signup')}?next={next_url}",
        valid_signup_data,
    )

    assert response.status_code == 302
    assert response.url == next_url


@pytest.mark.django_db
def test_signup_rejects_protocol_relative_next_url(
    client, valid_signup_data
):
    response = client.post(
        f"{reverse('shelter:signup')}?next=//evil.example",
        valid_signup_data,
    )

    assert response.status_code == 302
    assert response.url == reverse(settings.LOGIN_REDIRECT_URL)


@pytest.mark.django_db
def test_shelter_signup_creates_shelter_profile(
    client, valid_signup_data
):
    valid_signup_data["account_type"] = "shelter"

    response = client.post(
        reverse("shelter:signup"),
        valid_signup_data,
    )

    assert response.status_code == 302

    user = CustomUser.objects.get(username="test_adopter")

    assert user.account_type == "shelter"
    assert user.shelter_profile.name == user.full_name
    assert user.shelter_profile.contact_email == user.email
