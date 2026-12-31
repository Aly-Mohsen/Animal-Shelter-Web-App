from django.db import transaction
from django.utils import timezone

from shelter.models import Animal, AdoptionApplication


class AdoptionError(Exception):
    """Base exception for adoption business-rule violations."""


class AnimalNotAvailableError(AdoptionError):
    pass


class ApplicationNotPendingError(AdoptionError):
    pass


class UnauthorizedAdoptionActionError(AdoptionError):
    pass


class AnimalNotPendingError(AdoptionError):
    pass


class ApplicationNotApprovedError(AdoptionError):
    pass

@transaction.atomic
def approve_application(*, application_id, acting_user):
    """
    Approve an adoption application.

    The acting user must own the animal listing.
    The animal must be available.
    The application must still be pending.

    Other pending applications for the same animal are rejected.
    """

    # Lock the animal first to serialize competing operations.
    try:

        animal = (
            Animal.objects
            .select_for_update(of=("self",))
            .get(
                adoptionapplication__pk=application_id,
                posted_by=acting_user,
            )
        )
    except Animal.DoesNotExist as error:
        raise UnauthorizedAdoptionActionError(
            "You are not authorized to approve this application."
        ) from error

    if animal.status != "available":
        raise AnimalNotAvailableError(
            "This animal is no longer available for adoption."
        )

    # Lock the selected application after locking the animal.
    try:
        application = (AdoptionApplication.objects
                       .select_for_update()
                       .get(
                           pk=application_id,
                           animal=animal
                       )
                       )
    except AdoptionApplication.DoesNotExist as error:
        raise UnauthorizedAdoptionActionError(
            "The adoption application could not be found."
        ) from error

    if application.status != "pending":
        raise ApplicationNotPendingError(
            "This adoption application is no longer pending."
        )

    # Approve the selected application.
    application.status = "approved"
    application.save(update_fields=["status"])

    # Reject all other pending applications for this animal.
    AdoptionApplication.objects.filter(
        animal=animal,
        status="pending",
    ).exclude(
        pk=application.pk,
    ).update(status="rejected")

    # Move the animal into the pending adoption state.
    animal.status = "pending"
    animal.save(update_fields=["status"])

    return application

@transaction.atomic
def finalize_adoption(*, application_id, acting_user):

    try:
        animal = (
            Animal.objects
            .select_for_update(of=("self",))
            .get(
                adoptionapplication__pk=application_id,
                posted_by=acting_user,
            )
        )
    except Animal.DoesNotExist as error:
        raise UnauthorizedAdoptionActionError(
            "You are not authorized to finalize this adoption."
        ) from error

    if animal.status != "pending":
        raise AnimalNotPendingError(
            "This animal is not waiting for adoption."
        )

    try:
        application = (
            AdoptionApplication.objects
            .select_for_update()
            .get(
                pk=application_id,
                animal=animal,
            )
        )
    except AdoptionApplication.DoesNotExist as error:
        raise UnauthorizedAdoptionActionError(
            "The adoption application could not be found."
        ) from error

    if application.status != "approved":
        raise ApplicationNotApprovedError(
            "Only approved applications can be finalized."
        )

    animal.owner = application.applicant
    animal.status = "adopted"
    animal.adoption_date = timezone.localdate()

    animal.save(
        update_fields=[
            "owner",
            "status",
            "adoption_date",
        ]
    )

    return animal
