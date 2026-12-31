from django.urls import path
from .import views
from .views import CustomLoginView
from django.contrib.auth import views as auth_views
from shelter import views as shelter_views

app_name = 'shelter'

urlpatterns = [
    path('',views.home, name = 'home',),
    path('animals/',views.animal_list,name = 'animal_list',),
    path("animals/<int:pk>/", views.animal_detail, name="animal_detail",),
    path("animals/create/", views.animal_create, name = "animal_create",),
    path("animals/<int:pk>/apply/", views.adoption_application_create, name = "adoption_application_create",),
    path("dashboard/", views.applicant_dashboard, name = "applicant_dashboard",),
    path("applications/<int:pk>/withdraw/", views.withdraw_adoption_application, name = "withdraw_adoption_application",),
    path("applications/<int:pk>/approve/", views.approve_adoption_application, name = "approve_adoption_application",),
    path("applications/<int:pk>/finalize/", views.finalize_adoption_view, name = "finalize_adoption",),
    path("shelter/dashboard/", views.shelter_dashboard, name = "shelter_dashboard",),
    # Auth
    path("login/", CustomLoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(next_page="shelter:home"), name="logout"),
    path("signup/", shelter_views.signup, name="signup"),
    
]