from django.contrib.auth.hashers import check_password, make_password
from django.db import transaction
from django.db.models import Avg, Count, Q
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse, reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from .auth import get_current_user, login_user, logout_user, login_required, LoginRequiredMixin
from .models import User, Ingredient, PantryItem, Recipe, RecipeIngredient, Rating, MealPlanEntry, UNIT_CHOICES
from .forms import (UserForm, ProfileForm, RecipeForm, RecipeCreateForm, IngredientForm, PantryItemForm,
                     RecipeIngredientForm, RatingForm, MealPlanEntryForm, AddPantryItemForm, AddRatingForm,
                     LoginForm)

# Create your views here.


class RecipeListView(LoginRequiredMixin, ListView):
    '''Show every Recipe the current User owns, plus the shared built-in Recipes.'''

    model = Recipe
    template_name = 'project/show_all_recipes.html'
    context_object_name = 'recipes'

    def get_queryset(self):
        current_user = get_current_user(self.request)
        return (Recipe.objects.filter(Q(owner=current_user) | Q(owner__isnull=True))
                .order_by('-date_created'))


class RecipeDetailView(LoginRequiredMixin, DetailView):
    '''Show a single Recipe (owned by the current User, or built-in), its
    ingredients, and the current User's own rating of it.'''

    model = Recipe
    template_name = 'project/show_recipe.html'
    context_object_name = 'recipe'

    def get_queryset(self):
        current_user = get_current_user(self.request)
        return Recipe.objects.filter(Q(owner=current_user) | Q(owner__isnull=True))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        current_user = get_current_user(self.request)
        context['ratings'] = self.object.get_ratings().filter(user=current_user)
        return context


@login_required
def create_recipe(request):
    '''Create a new Recipe, owned by the current User, in two steps: first the
    recipe's details plus a multi-select of which Ingredients it needs, then
    (on a second page) how much of each selected Ingredient is needed.'''

    current_user = get_current_user(request)

    if request.method == 'POST' and request.POST.get('stage') == 'ingredients':
        form = RecipeCreateForm(request.POST)
        ingredient_ids = [int(pk) for pk in request.POST.getlist('ingredients')]
        rows = []
        all_rows_valid = True
        for ingredient in Ingredient.objects.filter(pk__in=ingredient_ids):
            quantity_raw = request.POST.get(f'quantity_{ingredient.pk}', '').strip()
            try:
                quantity = float(quantity_raw)
            except ValueError:
                quantity = None
                all_rows_valid = False
            rows.append({
                'ingredient': ingredient,
                'quantity': quantity_raw,
                'unit': request.POST.get(f'unit_{ingredient.pk}', '').strip(),
                'is_optional': request.POST.get(f'optional_{ingredient.pk}') == 'on',
                'error': None if quantity is not None else 'Enter a quantity.',
                '_quantity': quantity,
            })

        if form.is_valid() and all_rows_valid:
            with transaction.atomic():
                recipe = form.save(commit=False)
                recipe.owner = current_user
                recipe.save()
                for row in rows:
                    RecipeIngredient.objects.create(
                        recipe=recipe, ingredient=row['ingredient'], quantity=row['_quantity'],
                        unit=row['unit'], is_optional=row['is_optional'])
            return redirect(recipe.get_absolute_url())

        return render(request, 'project/recipe_ingredients_form.html',
                      {'form': form, 'rows': rows, 'unit_choices': UNIT_CHOICES})

    if request.method == 'POST':
        form = RecipeCreateForm(request.POST)
        if form.is_valid():
            selected = form.cleaned_data['ingredients']
            if not selected:
                with transaction.atomic():
                    recipe = form.save(commit=False)
                    recipe.owner = current_user
                    recipe.save()
                return redirect(recipe.get_absolute_url())
            rows = [{'ingredient': ingredient, 'quantity': '', 'unit': ingredient.default_unit,
                     'is_optional': False, 'error': None} for ingredient in selected]
            return render(request, 'project/recipe_ingredients_form.html',
                          {'form': form, 'rows': rows, 'unit_choices': UNIT_CHOICES})
    else:
        form = RecipeCreateForm()

    return render(request, 'project/recipe_form.html', {'form': form})


class RecipeUpdateView(LoginRequiredMixin, UpdateView):
    '''Update a Recipe owned by the current User.'''

    model = Recipe
    form_class = RecipeForm
    template_name = 'project/recipe_form.html'

    def get_queryset(self):
        return Recipe.objects.filter(owner=get_current_user(self.request))


class RecipeDeleteView(LoginRequiredMixin, DeleteView):
    '''Delete a Recipe: one owned by the current User, or a shared built-in one.
    Deleting a built-in Recipe removes it for every User, not just this one.'''

    model = Recipe
    template_name = 'project/confirm_delete.html'
    success_url = reverse_lazy('show_all_recipes')

    def get_queryset(self):
        current_user = get_current_user(self.request)
        return Recipe.objects.filter(Q(owner=current_user) | Q(owner__isnull=True))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cancel_url'] = self.object.get_absolute_url()
        if self.object.owner:
            context['object_label'] = f'the recipe "{self.object.title}"'
        else:
            context['object_label'] = f'"{self.object.title}" — built-in, shared by everyone'
        return context


class IngredientListView(LoginRequiredMixin, ListView):
    '''Show all Ingredients.'''

    model = Ingredient
    template_name = 'project/show_all_ingredients.html'
    context_object_name = 'ingredients'

    def get_queryset(self):
        return Ingredient.objects.order_by('category', 'name')


class IngredientDetailView(LoginRequiredMixin, DetailView):
    '''Show a single Ingredient and the Recipes that use it.'''

    model = Ingredient
    template_name = 'project/show_ingredient.html'
    context_object_name = 'ingredient'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['recipe_ingredients'] = self.object.recipeingredient_set.select_related('recipe')
        return context


class IngredientCreateView(LoginRequiredMixin, CreateView):
    '''Create a new Ingredient.'''

    model = Ingredient
    form_class = IngredientForm
    template_name = 'project/ingredient_form.html'


class IngredientUpdateView(LoginRequiredMixin, UpdateView):
    '''Update an existing Ingredient.'''

    model = Ingredient
    form_class = IngredientForm
    template_name = 'project/ingredient_form.html'


class IngredientDeleteView(LoginRequiredMixin, DeleteView):
    '''Delete an Ingredient.'''

    model = Ingredient
    template_name = 'project/confirm_delete.html'
    success_url = reverse_lazy('show_all_ingredients')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cancel_url'] = self.object.get_absolute_url()
        context['object_label'] = f'the ingredient "{self.object.name}"'
        return context


class SignUpView(CreateView):
    '''Create a new User account and log them in.'''

    model = User
    form_class = UserForm
    template_name = 'project/signup_form.html'
    context_object_name = 'app_user'

    def form_valid(self, form):
        form.instance.password = make_password(form.cleaned_data['password'])
        response = super().form_valid(form)
        login_user(self.request, self.object)
        return response

    def get_success_url(self):
        return reverse('show_all_recipes')


def login_view(request):
    '''Log in with an email and password, checked against the stored hash.'''

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            try:
                user = User.objects.get(email=form.cleaned_data['email'])
            except User.DoesNotExist:
                user = None
            if user is not None and check_password(form.cleaned_data['password'], user.password):
                login_user(request, user)
                return redirect(request.GET.get('next') or reverse('show_all_recipes'))
            form.add_error(None, 'Incorrect email or password.')
    else:
        form = LoginForm()

    return render(request, 'project/login.html', {'form': form})


def logout_view(request):
    '''Log out of this app.'''

    logout_user(request)
    return redirect(reverse('login'))


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    '''Update the current User's own profile (name/email only).'''

    model = User
    form_class = ProfileForm
    template_name = 'project/profile_form.html'
    context_object_name = 'app_user'

    def get_object(self, queryset=None):
        return get_current_user(self.request)

    def get_success_url(self):
        return reverse('show_all_recipes')


class RecipeIngredientCreateView(LoginRequiredMixin, CreateView):
    '''Attach an Ingredient (with quantity) to a Recipe owned by the current User.'''

    model = RecipeIngredient
    form_class = RecipeIngredientForm
    template_name = 'project/recipeingredient_form.html'

    def get_recipe(self):
        return get_object_or_404(Recipe, pk=self.kwargs['pk'], owner=get_current_user(self.request))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['recipe'] = self.get_recipe()
        return context

    def form_valid(self, form):
        form.instance.recipe = self.get_recipe()
        return super().form_valid(form)

    def get_success_url(self):
        return self.object.recipe.get_absolute_url()


class RecipeIngredientDeleteView(LoginRequiredMixin, DeleteView):
    '''Remove an Ingredient from a Recipe owned by the current User.'''

    model = RecipeIngredient
    template_name = 'project/confirm_delete.html'

    def get_queryset(self):
        return RecipeIngredient.objects.filter(recipe__owner=get_current_user(self.request))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cancel_url'] = self.object.recipe.get_absolute_url()
        context['object_label'] = f'"{self.object.ingredient.name}" from {self.object.recipe.title}'
        return context

    def get_success_url(self):
        return self.object.recipe.get_absolute_url()


class PantryItemUpdateView(LoginRequiredMixin, UpdateView):
    '''Update a PantryItem's quantity/unit/expiration, if it's the current User's.'''

    model = PantryItem
    form_class = PantryItemForm
    template_name = 'project/pantryitem_form.html'

    def get_queryset(self):
        return PantryItem.objects.filter(user=get_current_user(self.request))

    def get_success_url(self):
        return reverse('pantry_list')


class PantryItemDeleteView(LoginRequiredMixin, DeleteView):
    '''Remove a PantryItem from the current User's pantry.'''

    model = PantryItem
    template_name = 'project/confirm_delete.html'

    def get_queryset(self):
        return PantryItem.objects.filter(user=get_current_user(self.request))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cancel_url'] = reverse('pantry_list')
        context['object_label'] = f'"{self.object.ingredient.name}" from your pantry'
        return context

    def get_success_url(self):
        return reverse('pantry_list')


class RatingUpdateView(LoginRequiredMixin, UpdateView):
    '''Update one of the current User's own Ratings.'''

    model = Rating
    form_class = RatingForm
    template_name = 'project/rating_form.html'

    def get_queryset(self):
        return Rating.objects.filter(user=get_current_user(self.request))

    def get_success_url(self):
        return self.object.recipe.get_absolute_url()


class RatingDeleteView(LoginRequiredMixin, DeleteView):
    '''Delete one of the current User's own Ratings.'''

    model = Rating
    template_name = 'project/confirm_delete.html'

    def get_queryset(self):
        return Rating.objects.filter(user=get_current_user(self.request))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cancel_url'] = self.object.recipe.get_absolute_url()
        context['object_label'] = f"{self.object.user}'s rating of {self.object.recipe.title}"
        return context

    def get_success_url(self):
        return self.object.recipe.get_absolute_url()


class TopRatedRecipesView(LoginRequiredMixin, ListView):
    '''Report: the current User's own Recipes ranked by their rating of them.'''

    model = Recipe
    template_name = 'project/top_rated_recipes.html'
    context_object_name = 'recipes'

    def get_queryset(self):
        return (Recipe.objects.filter(owner=get_current_user(self.request))
                .annotate(avg_score=Avg('rating__score'), rating_count=Count('rating'))
                .filter(rating_count__gte=1)
                .order_by('-avg_score', '-rating_count'))


class MealPlanEntryCreateView(LoginRequiredMixin, CreateView):
    '''Assign a Recipe to a day/meal slot of the current User's weekly meal plan,
    replacing whatever Recipe (if any) already occupied that slot.'''

    model = MealPlanEntry
    form_class = MealPlanEntryForm
    template_name = 'project/mealplanentry_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = get_current_user(self.request)
        return kwargs

    def get_initial(self):
        initial = super().get_initial()
        if 'day_of_week' in self.request.GET:
            initial['day_of_week'] = self.request.GET['day_of_week']
        if 'meal_type' in self.request.GET:
            initial['meal_type'] = self.request.GET['meal_type']
        return initial

    def form_valid(self, form):
        user = get_current_user(self.request)
        form.instance.user = user
        MealPlanEntry.objects.filter(user=user, day_of_week=form.instance.day_of_week,
                                      meal_type=form.instance.meal_type).delete()
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('show_meal_plan')


class MealPlanEntryDeleteView(LoginRequiredMixin, DeleteView):
    '''Remove a Recipe from a day/meal slot of the current User's weekly meal plan.'''

    model = MealPlanEntry
    template_name = 'project/confirm_delete.html'

    def get_queryset(self):
        return MealPlanEntry.objects.filter(user=get_current_user(self.request))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cancel_url'] = reverse('show_meal_plan')
        context['object_label'] = (f'{self.object.recipe.title} from '
                                    f'{self.object.get_day_of_week_display()} '
                                    f'{self.object.get_meal_type_display()}')
        return context

    def get_success_url(self):
        return reverse('show_meal_plan')


@login_required
def add_pantry_item(request):
    '''Add a PantryItem to the current User's pantry, picking an existing Ingredient
    or creating a new one by name; restocks (adds quantity to) an existing PantryItem
    for that Ingredient instead of creating a duplicate row.'''

    app_user = get_current_user(request)

    if request.method == 'POST':
        form = AddPantryItemForm(request.POST)
        if form.is_valid():
            ingredient = form.cleaned_data['ingredient']
            if not ingredient:
                ingredient, _ = Ingredient.objects.get_or_create(
                    name=form.cleaned_data['new_ingredient_name'])

            pantry_item, created = PantryItem.objects.get_or_create(
                user=app_user, ingredient=ingredient,
                defaults={'quantity': 0, 'unit': form.cleaned_data['unit'] or ''})
            pantry_item.quantity += form.cleaned_data['quantity']
            if form.cleaned_data['unit']:
                pantry_item.unit = form.cleaned_data['unit']
            if form.cleaned_data['expiration_date']:
                pantry_item.expiration_date = form.cleaned_data['expiration_date']
            pantry_item.save()
            return redirect(reverse('pantry_list'))
    else:
        form = AddPantryItemForm()

    return render(request, 'project/add_pantry_item.html', {'form': form, 'app_user': app_user})


@login_required
def pantry_list(request):
    '''View and manage the current User's pantry: add items, or edit/remove existing ones.'''

    app_user = get_current_user(request)
    pantry_items = app_user.get_pantry_items().select_related('ingredient')

    return render(request, 'project/pantry_list.html',
                  {'app_user': app_user, 'pantry_items': pantry_items})


@login_required
def add_rating(request, recipe_pk):
    '''Rate any Recipe the current User can see (their own, or a built-in one).
    If they already rated this Recipe, their existing Rating is updated instead
    of creating a second one.'''

    current_user = get_current_user(request)
    recipe = get_object_or_404(Recipe.objects.filter(Q(owner=current_user) | Q(owner__isnull=True)),
                                pk=recipe_pk)

    if request.method == 'POST':
        form = AddRatingForm(request.POST)
        if form.is_valid():
            Rating.objects.update_or_create(
                user=current_user, recipe=recipe,
                defaults={'score': form.cleaned_data['score'], 'review': form.cleaned_data['review']})
            return redirect(recipe.get_absolute_url())
    else:
        form = AddRatingForm()

    return render(request, 'project/add_rating.html', {'form': form, 'recipe': recipe})


@login_required
def can_cook_report(request):
    '''Report: which of the current User's Recipes they can cook right now with
    what's in their pantry, and which they're missing ingredients for.'''

    app_user = get_current_user(request)
    pantry_by_ingredient = {item.ingredient_id: item for item in app_user.get_pantry_items()}

    can_cook = []
    missing_some = []

    for recipe in Recipe.objects.filter(Q(owner=app_user) | Q(owner__isnull=True)):
        required = recipe.get_ingredients().filter(is_optional=False).select_related('ingredient')
        missing = []
        for ri in required:
            pantry_item = pantry_by_ingredient.get(ri.ingredient_id)
            covered = pantry_item is not None and (
                (ri.unit and pantry_item.unit and ri.unit != pantry_item.unit)
                or pantry_item.quantity >= ri.quantity
            )
            if not covered:
                missing.append(ri)

        if not required:
            continue
        if missing:
            missing_some.append({'recipe': recipe, 'missing': missing})
        else:
            can_cook.append(recipe)

    return render(request, 'project/can_cook_report.html',
                  {'app_user': app_user, 'can_cook': can_cook, 'missing_some': missing_some})


@login_required
def show_meal_plan(request):
    '''Show the current User's weekly meal plan as a day x meal-type grid.'''

    app_user = get_current_user(request)
    entries = {(e.day_of_week, e.meal_type): e for e in app_user.get_meal_plan()}

    grid = []
    for day_code, day_label in MealPlanEntry.DAYS_OF_WEEK:
        row = {'day_code': day_code, 'day_label': day_label, 'meals': []}
        for meal_code, meal_label in MealPlanEntry.MEAL_TYPES:
            row['meals'].append({
                'meal_code': meal_code,
                'meal_label': meal_label,
                'entry': entries.get((day_code, meal_code)),
            })
        grid.append(row)

    return render(request, 'project/show_meal_plan.html', {'app_user': app_user, 'grid': grid})


@login_required
def grocery_list(request):
    '''Report: a grocery list built from the current User's weekly meal plan,
    grouping needed ingredients by (ingredient, unit) and comparing against their pantry.'''

    app_user = get_current_user(request)
    recipe_ids = app_user.get_meal_plan().values_list('recipe_id', flat=True).distinct()
    recipes = Recipe.objects.filter(pk__in=recipe_ids)

    needed = {}
    for recipe in recipes:
        for ri in recipe.get_ingredients().select_related('ingredient'):
            key = (ri.ingredient_id, ri.unit)
            if key not in needed:
                needed[key] = {'ingredient': ri.ingredient, 'unit': ri.unit,
                                'quantity': 0.0, 'recipes': set()}
            needed[key]['quantity'] += ri.quantity
            needed[key]['recipes'].add(recipe.title)

    pantry_qty = {}
    for item in app_user.get_pantry_items():
        pantry_qty[(item.ingredient_id, item.unit)] = pantry_qty.get(
            (item.ingredient_id, item.unit), 0.0) + item.quantity

    need_to_buy = []
    have_enough = []
    for (ingredient_id, unit), info in sorted(needed.items(), key=lambda kv: kv[1]['ingredient'].name):
        have = pantry_qty.get((ingredient_id, unit), 0.0)
        shortfall = info['quantity'] - have
        entry = {'ingredient': info['ingredient'], 'unit': unit, 'needed': info['quantity'],
                 'have': have, 'shortfall': shortfall, 'recipes': sorted(info['recipes'])}
        if shortfall > 0:
            need_to_buy.append(entry)
        else:
            have_enough.append(entry)

    return render(request, 'project/grocery_list.html',
                  {'app_user': app_user, 'need_to_buy': need_to_buy, 'have_enough': have_enough})
