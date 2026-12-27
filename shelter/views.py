
from django.shortcuts import get_object_or_404, render, redirect
from shelter.models import Animal, AnimalType, ShelterProfile,AdoptionApplication
from django.contrib.auth import login
from django.conf import settings
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils import timezone
from django.contrib.auth.views import LoginView
from django.urls import reverse
from django.db import transaction, IntegrityError
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import (
    CustomUserCreationForm,
    CustomLoginForm,
    AnimalListingForm,
    AdoptionApplicationForm,
    )



# Create your views here.
def home(request):
    featured_animals = []  # Placeholder for featured animals logic
    animal_types = AnimalType.objects.all()
    featured_dogs = Animal.objects.filter(animal_type__name='Dog', status='available').order_by('-arrival_date')[:5]
    context = {
        'featured_animals':featured_animals,
        'featured_dogs':featured_dogs,
        'animal_types':animal_types,
    }
    return render(request,'shelter/home.html',context)

def animal_list(request):

    animals = Animal.objects.filter(
        status='available'
        ).order_by('-arrival_date')

    # Fetch all animal types for filtering
    animal_types = AnimalType.objects.all()
    # Animal Type Filtering
    animal_type_id = request.GET.get('animal_type')
    selected_animal_type = None

    if animal_type_id:
        try:
            selected_animal_type = int(animal_type_id)
        except(TypeError, ValueError):
            # Ignore malformed filter values.
            selected_animal_type = None

    if selected_animal_type is not None:
        animals = animals.filter(animal_type_id = selected_animal_type)

    context={
        'animals': animals,
        'animal_types': animal_types,
        'selected_animal_type':selected_animal_type,
    }

    return render(request,'shelter/animal_list.html',context)

def animal_detail(request, pk):
    animal = get_object_or_404(Animal, pk=pk)
    return render(request, "shelter/animal_detail.html", {"animal": animal})

@login_required
def animal_create(request):
    #TODO: check if we need to assign status from submitted data or need another approach
    if request.method == "POST":
        form = AnimalListingForm(request.POST)
    
        if form.is_valid():
            animal = form.save(commit=False)
            
            #Server Controled Values
            animal.posted_by = request.user
            
            animal.save()
            
            messages.success(
                request,
                "your animal listing has been created successfully"
            )
            
            return redirect(
                "shelter:animal_detail",
                pk=animal.pk,
            )
    else:
        form = AnimalListingForm()
        
    return render(
        request,
        "shelter/animal_create.html",
        {"form":form}
    )
    

def signup(request):
    if request.method == "POST":
        form = CustomUserCreationForm(request.POST, request.FILES)
        if form.is_valid():
            with transaction.atomic():
                user = form.save()

                if user.account_type == 'shelter':
                    ShelterProfile.objects.create(
                        user=user,
                        name = user.full_name,
                        contact_email = user.email,
                    )
            login(request, user)  # log in immediately

            # Redirect to ?next= if provided, otherwise to LOGIN_REDIRECT_URL
            redirect_to = request.GET.get("next")
            if not redirect_to or not url_has_allowed_host_and_scheme(
                url = redirect_to,
                allowed_hosts = {request.get_host()},
                require_https = request.is_secure(),
            ):
                redirect_to = reverse(settings.LOGIN_REDIRECT_URL)

            return redirect(redirect_to)

    else:
        form = CustomUserCreationForm()

    return render(request, "registration/signup.html", {"form": form})

@login_required
def adoption_application_create(request, pk):
    animal = get_object_or_404(Animal, pk=pk)
    
    if animal.status != 'available':
        messages.error(
            request,
            "This animal is not available for adoption."
            )
        return redirect('shelter:animal_detail', pk=animal.pk)
    if request.method == "POST":
        form = AdoptionApplicationForm(request.POST)
        
        if form.is_valid():
            try:
                
                with transaction.atomic():
                    #lock animal row to prevent race conditions
                    animal = get_object_or_404(
                        Animal.objects.select_for_update(),
                        pk = pk
                    )
                    if animal.status != "available":
                        messages.error(
                            request,
                            "This animal is no longer available for adoption."
                        )
                        return redirect(
                            'shelter:animal_detail',
                            pk=animal.pk
                        )
                        
                    existing_application = AdoptionApplication.objects.filter(
                        animal = animal,
                        applicant = request.user,
                    ).exclude(status="withdrawn").exists()
                    
                    if existing_application:
                        messages.error(
                            request,
                            "You already have an active or previusly processed adoption application for this animal."
                        )
                        return redirect(
                            'shelter:animal_detail',
                            pk = animal.pk
                        )
                    application = form.save(commit=False)
                    
                    #server Controlled fields
                    application.animal = animal
                    application.applicant = request.user
                    application.save()
            except IntegrityError:
                messages.error(
                    request,
                    "An adoption application for this animal already exists for you."
                )
                return redirect(
                    'shelter:animal_detail',
                    pk = animal.pk
                )
            messages.success(
                request,
                "Your adoption application has been submitted successfully."
            )
            return redirect(
                'shelter:animal_detail',
                pk = animal.pk
            )
    else:
        form = AdoptionApplicationForm()
    
    return render(
        request,
        "shelter/adoption_application_create.html",
        {
            "form": form,
            "animal": animal
        }
    )

@login_required
def applicant_dashboard(request):
    applications = (AdoptionApplication.objects.filter(applicant=request.user).select_related("animal", "animal__animal_type")
                    )

    return render(
        request,
        "shelter/applicant_dashboard.html",
        {"applications": applications}
    )

class CustomLoginView(LoginView):
    authentication_form = CustomLoginForm
    template_name = "registration/login.html"

@login_required
def withdraw_adoption_application(request, pk):
    if request.method != "POST":
        return redirect("shelter:applicant_dashboard")

    application = get_object_or_404(
        AdoptionApplication,
        pk=pk,
        applicant=request.user
        )

    if application.status != "pending":
        messages.error(
            request,
            "only Pending applications can be withdrawn."
        )
        return redirect("shelter:applicant_dashboard")
    application.status = "withdrawn"
    application.save(update_fields=["status"])

    messages.success(
        request,
        "your adoption application has been withdrawn successfully."
    )
    return redirect("shelter:applicant_dashboard")


@login_required
def shelter_dashboard(request):
    applications = (
        AdoptionApplication.objects
        .filter(animal__posted_by=request.user)
        .select_related(
            "animal",
            "animal__animal_type",
            "applicant",
        )
    )

    return render(
        request,
        "shelter/shelter_dashboard.html",
        {"applications": applications},
    )

@login_required
def approve_adoption_application(request, pk):

    if request.method != "POST":
        return redirect("shelter:shelter_dashboard")

    with transaction.atomic():
        #retrieve and lock the animal using select_for_update()
        #verify that the logged-in user is the animal's posted_by user.
        #lock and retrieve the the selected application ,ensuring it belongs to that animal

        animal = get_object_or_404(
            Animal.objects.select_for_update(of=("self",)),
            adoptionapplication__pk=pk,
            posted_by=request.user
        )

        #verify the animal is still available for adoption.
        if animal.status != "available":
            messages.error(
                request,
                "This animal is no longer available for adoption.",
            )
            return redirect("shelter:shelter_dashboard")

        #verify the application is still pending.
        application = get_object_or_404(
            AdoptionApplication.objects.select_for_update(),
            pk=pk,
            animal = animal,
        )
        if application.status != "pending":
            messages.error(
                request,
                "This adoption application is no longer pending.",
            )
            return redirect("shelter:shelter_dashboard")

        #mark the selected application as approved
        #reject other pending applications for the same animal
        application.status = "approved"
        application.save(update_fields=["status"])

        AdoptionApplication.objects.filter(
            animal=animal,
            status="pending",
        ).exclude(
            pk=application.pk,
        ).update(status="rejected")


        #change animal's status to pending
        animal.status = "pending"
        animal.save(update_fields=["status"])
    messages.success(
        request,
        "The adoption application has been approved successfully.",
    )
    #commit everything to the database in a single transaction
    return redirect("shelter:shelter_dashboard")

@login_required
def finalize_adoption(request, pk):
    # Accept POST requests only.
    if request.method != "POST":
        return redirect("shelter:shelter_dashboard")

    # Lock the animal first, then the selected application.
    # Verify the logged-in user owns the listing through animal.posted_by.
    with transaction.atomic():
        animal = get_object_or_404(
            Animal.objects.select_for_update(of=("self",)),
            adoptionapplication__pk=pk,
            posted_by=request.user,
        )

        # Require the animal to be pending.
        if animal.status != "pending":
            messages.error(
                request,
                "This animal is not waiting for adoption.",
            )
            return redirect("shelter:shelter_dashboard")

        # Lock the application and verify it belongs to this animal.
        application = get_object_or_404(
            AdoptionApplication.objects.select_for_update(),
            pk=pk,
            animal=animal,
        )

        # Require the selected application to be approved.
        if application.status != "approved":
            messages.error(
                request,
                "Only approved applications can be finalized.",
            )
            return redirect("shelter:shelter_dashboard")

        # Assign the applicant as the animal's owner.
        animal.owner = application.applicant

        # Mark the animal as adopted.
        animal.status = "adopted"

        # Record the adoption date.
        animal.adoption_date = timezone.localdate()

        # Commit all changes atomically.
        animal.save(
            update_fields=[
                "owner",
                "status",
                "adoption_date",
            ]
        )

    messages.success(
        request,
        "The adoption has been finalized successfully.",
    )
    return redirect("shelter:shelter_dashboard")