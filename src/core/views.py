from django.contrib import messages
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.decorators import login_not_required  # type:ignore
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView
from django.db.models import Prefetch, Q
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.decorators import method_decorator
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from .forms import (
    CustomAuthenticationForm,
    CustomCreationForm,
    PetForm,
    PetImageFormSet,
    UserProfileForm,
)
from .models import Breed, Color, Event, Gender, Pet, Pet_image


# Normal Views
@login_not_required
def index(request):
    events = Event.objects.exclude(image='').exclude(image__isnull=True).order_by("-start_date")[:5]
    context = {"events": events}

    return render(request, "core/index.html", context)

@login_not_required
def terms_conditions(request):
    return render(request, "core/terms_conditions.html")


# User Views
class CustomLoginView(LoginView):
    authentication_form = CustomAuthenticationForm
    template_name = 'core/login.html'
    next_page = reverse_lazy('core:index')

    def form_valid(self, form: AuthenticationForm):
        user = form.get_user()
        messages.success(self.request, f"Bienvenido de Nuevo {user.username}")
        return super().form_valid(form)


@method_decorator(login_not_required, name='dispatch')
class CustomRegisterView(CreateView):
    form_class = CustomCreationForm
    template_name = "core/register.html"
    success_url = reverse_lazy("core:index")

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object) # type: ignore
        return response


class UpdateProfileView(UpdateView):
    model = User
    form_class = UserProfileForm
    template_name = "core/profile.html"
    success_url = reverse_lazy("core:index")

    def get_object(self):
        return self.request.user
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    
    def form_valid(self, form):
        response = super().form_valid(form)
        update_session_auth_hash(self.request, self.request.user) # type: ignore
        messages.success(self.request, "Perfil Actualizado")
        return response


# Pet Views
class PetListView(ListView):
    model = Pet
    template_name = "core/pet_list.html"
    context_object_name = "pets"
    paginate_by = 12

    def get_queryset(self):
        queryset = Pet.objects.prefetch_related(
            Prefetch(
                "images",
                queryset=Pet_image.objects.filter(
                    type__name="profile"
                ),
                to_attr="profile_images"
            )
        )

        # Values
        query = self.request.GET.get("q")
        breed = self.request.GET.get("breed")
        gender_id = self.request.GET.get("gender")
        primary_color = self.request.GET.get("primary_color")
        secondary_color = self.request.GET.get("secondary_color")
        min_age = self.request.GET.get("min_age")
        max_age = self.request.GET.get("max_age")
        min_size = self.request.GET.get("min_size")
        max_size = self.request.GET.get("max_size")
        ordering = self.request.GET.get("ordering")

        # Name
        if query:
            queryset = queryset.filter(name__icontains=query)

        # Breed (by name)
        if breed:
            queryset = queryset.filter(breed__name=breed)

        # Gender
        if gender_id:
            queryset = queryset.filter(gender_id=gender_id)

        # Fur colors no matter the order
        if primary_color and secondary_color:
            queryset = queryset.filter(
                Q(
                    breed__fur__primary_color_id=primary_color,
                    breed__fur__secondary_color_id=secondary_color
                )
                |
                Q(
                    breed__fur__primary_color_id=secondary_color,
                    breed__fur__secondary_color_id=primary_color
                )
            )

        elif primary_color:
            queryset = queryset.filter(
                Q(breed__fur__primary_color_id=primary_color)
                |
                Q(breed__fur__secondary_color_id=primary_color)
            )

        elif secondary_color:
            queryset = queryset.filter(
                Q(breed__fur__primary_color_id=secondary_color)
                |
                Q(breed__fur__secondary_color_id=secondary_color)
            )

        # Age
        if min_age:
            queryset = queryset.filter(age__gte=min_age)

        if max_age:
            queryset = queryset.filter(age__lte=max_age)

        # Size
        if min_size:
            queryset = queryset.filter(size__gte=min_size)

        if max_size:
            queryset = queryset.filter(size__lte=max_size)

        # Ordering
        ordering_options = {
            "newest": "-entry_date",
            "oldest": "entry_date",
            "age_asc": "age",
            "age_desc": "-age",
            "name": "name",
        }

        if ordering in ordering_options:
            queryset = queryset.order_by(ordering_options[ordering], "pk")

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Unique breeds by name
        context["breeds"] = (
            Breed.objects.order_by("name")
            .values_list("name", flat=True)
            .distinct()
        )

        # Filter options
        context["genders"] = Gender.objects.all()
        context["colors"] = Color.objects.all().order_by("name")

        # Select values
        context["selected_breed"] = self.request.GET.get("breed", "")
        context["selected_gender"] = self.request.GET.get("gender", "")
        context["selected_primary_color"] = self.request.GET.get(
            "primary_color", ""
        )
        context["selected_secondary_color"] = self.request.GET.get(
            "secondary_color", ""
        )

        context["min_age"] = self.request.GET.get("min_age", "")
        context["max_age"] = self.request.GET.get("max_age", "")
        context["min_size"] = self.request.GET.get("min_size", "")
        context["max_size"] = self.request.GET.get("max_size", "")
        context["selected_ordering"] = self.request.GET.get("ordering", "")

        return context


class PetCreateView(CreateView):
    model = Pet
    form_class = PetForm
    template_name = "core/pet_form.html"
    success_url = reverse_lazy("core:list")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        if self.request.POST:
            context["image_formset"] = PetImageFormSet(
                self.request.POST,
                self.request.FILES
            )
        else:
            context["image_formset"] = PetImageFormSet()

        return context

    def form_valid(self, form):
        context = self.get_context_data()
        image_formset = context["image_formset"]

        if image_formset.is_valid():
            self.object = form.save()

            image_formset.instance = self.object
            image_formset.save()

            return redirect("core:list")

        return self.form_invalid(form)


class PetDetailView(DetailView):
    model = Pet
    template_name = "core/pet_detail.html"
    context_object_name = "pet"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["full_body_image"] = self.object.get_image_by_type("full_body") # type: ignore
        return context


class PetUpdateView(UpdateView):
    model = Pet
    form_class = PetForm
    template_name = "core/pet_form.html"

    def get_success_url(self):
        return reverse(
            "core:detail",
            kwargs={"pk": self.object.pk}
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        if self.request.POST:
            context["image_formset"] = PetImageFormSet(
                self.request.POST,
                self.request.FILES,
                instance=self.object
            )
        else:
            context["image_formset"] = PetImageFormSet(
                instance=self.object
            )

        return context

    def form_valid(self, form):
        context = self.get_context_data()
        image_formset = context["image_formset"]

        if image_formset.is_valid():
            self.object = form.save()
            image_formset.instance = self.object
            image_formset.save()
            return redirect("core:detail", pk=self.object.pk)

        return self.form_invalid(form)


class PetDeleteView(DeleteView):
    model = Pet
    template_name = "core/pet_confirm_delete.html"
    success_url = reverse_lazy("core:list")