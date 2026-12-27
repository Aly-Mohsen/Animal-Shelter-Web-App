import pytest

from django.urls import reverse

from shelter.models import AdoptionApplication, Animal
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.db import close_old_connections
from django.test import Client

#verify the complete successful approval workflow: selected application
#approved, other pending applications rejected, animal moved to pending, and
#owner left unchanged.

@pytest.mark.django_db
def test_listing_manager_can_approve_application(
    client,
    adoption_applications,
):
    animal, applications = adoption_applications
    selected_application = applications[0]
    original_owner = animal.owner

    manager = animal.posted_by
    client.force_login(manager)

    url = reverse(
        "shelter:approve_adoption_application",
        kwargs={"pk": selected_application.pk},
    )

    response = client.post(url)

    selected_application.refresh_from_db()
    animal.refresh_from_db()

    assert response.status_code == 302
    assert selected_application.status == "approved"
    assert animal.status == "pending"
    assert animal.owner == original_owner

    for application in applications[1:]:
        application.refresh_from_db()
        assert application.status == "rejected"
        
@pytest.mark.django_db
def test_another_user_cannot_approve_application(
    client,
    django_user_model,
    adoption_applications,
):
    animal, applications = adoption_applications
    application = applications[0]

    unauthorized_user = django_user_model.objects.create_user(
        username="unauthorized_manager",
        password="test-password",
    )
    client.force_login(unauthorized_user)

    url = reverse(
        "shelter:approve_adoption_application",
        kwargs={"pk": application.pk},
    )

    response = client.post(url)

    application.refresh_from_db()
    animal.refresh_from_db()

    assert response.status_code == 404
    assert application.status == "pending"
    assert animal.status == "available"
    
@pytest.mark.django_db
def test_anonymous_user_cannot_approve_application(
    client,
    adoption_applications,
):
    _, applications = adoption_applications
    application = applications[0]

    url = reverse(
        "shelter:approve_adoption_application",
        kwargs={"pk": application.pk},
    )

    response = client.post(url)

    application.refresh_from_db()

    assert response.status_code == 302
    assert "/login/" in response.url
    assert application.status == "pending"
    
@pytest.mark.django_db
def test_cannot_approve_application_for_pending_animal(
    client,
    adoption_applications,
):
    animal, applications = adoption_applications
    application = applications[0]

    animal.status = "pending"
    animal.save(update_fields=["status"])

    client.force_login(animal.posted_by)

    response = client.post(
        reverse(
            "shelter:approve_adoption_application",
            kwargs={"pk": application.pk},
        )
    )

    application.refresh_from_db()
    animal.refresh_from_db()

    assert response.status_code == 302
    assert application.status == "pending"
    assert animal.status == "pending"

    assert AdoptionApplication.objects.filter(
        animal=animal,
        status="pending",
    ).count() == 3
    
@pytest.mark.django_db
def test_cannot_approve_rejected_application(
    client,
    adoption_applications,
):
    animal, applications = adoption_applications
    application = applications[0]

    application.status = "rejected"
    application.save(update_fields=["status"])

    client.force_login(animal.posted_by)

    response = client.post(
        reverse(
            "shelter:approve_adoption_application",
            kwargs={"pk": application.pk},
        )
    )

    application.refresh_from_db()
    animal.refresh_from_db()

    assert response.status_code == 302
    assert application.status == "rejected"
    assert animal.status == "available"

    assert AdoptionApplication.objects.filter(
        animal=animal,
        status="pending",
    ).count() == 2
    
    assert any(
    "no longer pending" in str(message)
    for message in response.wsgi_request._messages
)
    
@pytest.mark.django_db(transaction=True)
def test_concurrent_approvals_select_only_one_applicant(
    adoption_applications,
):
    animal, applications = adoption_applications
    manager = animal.posted_by
    barrier = Barrier(2)

    def approve_application(application_id):
        close_old_connections()

        try:
            client = Client()
            client.force_login(manager)

            url = reverse(
                "shelter:approve_adoption_application",
                kwargs={"pk": application_id},
            )

            barrier.wait(timeout=10)

            response = client.post(url)
            return response.status_code

        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(
                approve_application,
                applications[0].pk,
            ),
            executor.submit(
                approve_application,
                applications[1].pk,
            ),
        ]

        response_statuses = [
            future.result(timeout=20)
            for future in futures
        ]

    animal.refresh_from_db()

    for application in applications:
        application.refresh_from_db()

    assert all(status == 302 for status in response_statuses)
    assert animal.status == "pending"

    assert AdoptionApplication.objects.filter(
        animal=animal,
        status="approved",
    ).count() == 1

    assert AdoptionApplication.objects.filter(
        animal=animal,
        status="rejected",
    ).count() == 2
    
@pytest.mark.django_db
def test_approval_preserves_withdrawn_applications(
    client,
    adoption_applications,
):
    animal, applications = adoption_applications

    withdrawn_application = applications[2]
    withdrawn_application.status = "withdrawn"
    withdrawn_application.save(update_fields=["status"])

    client.force_login(animal.posted_by)

    response = client.post(
        reverse(
            "shelter:approve_adoption_application",
            kwargs={"pk": applications[0].pk},
        )
    )

    withdrawn_application.refresh_from_db()

    assert response.status_code == 302
    assert withdrawn_application.status == "withdrawn"