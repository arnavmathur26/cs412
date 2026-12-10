from django import forms
from django.db.models import Q
from .models import User, Recipe, Ingredient, PantryItem, RecipeIngredient, Rating, MealPlanEntry, UNIT_CHOICES


class LoginForm(forms.Form):
    '''A form for logging in with an email and password.'''

    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput)


class UserForm(forms.ModelForm):
    '''A form to create a new User (signup).'''

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'password']
        widgets = {
            'password': forms.PasswordInput(render_value=True),
        }


class ProfileForm(forms.ModelForm):
    '''A form for a User to edit their own profile (no password change here).'''

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']


class RecipeForm(forms.ModelForm):
    '''A form to create or update a Recipe.'''

    class Meta:
        model = Recipe
        fields = ['title', 'description', 'instructions',
                  'prep_time_minutes', 'cook_time_minutes', 'servings',
                  'is_public']


class RecipeCreateForm(RecipeForm):
    '''A form to start a new Recipe, also picking which Ingredients it needs
    (quantities for each are entered on the next step).'''

    ingredients = forms.ModelMultipleChoiceField(
        queryset=Ingredient.objects.order_by('category', 'name'), required=False,
        widget=forms.CheckboxSelectMultiple)


class IngredientForm(forms.ModelForm):
    '''A form to create or update an Ingredient.'''

    class Meta:
        model = Ingredient
        fields = ['name', 'category', 'is_staple', 'default_unit']


class PantryItemForm(forms.ModelForm):
    '''A form to update a PantryItem. (The owning User is set from the URL, not this form.)'''

    class Meta:
        model = PantryItem
        fields = ['ingredient', 'quantity', 'unit', 'expiration_date']


class RecipeIngredientForm(forms.ModelForm):
    '''A form to attach an Ingredient (with quantity) to a Recipe. (The Recipe is set from the URL.)'''

    class Meta:
        model = RecipeIngredient
        fields = ['ingredient', 'quantity', 'unit', 'is_optional']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            # quantity's model default (0) would otherwise make an untouched
            # extra formset row look "changed" and fail required validation.
            self.initial['quantity'] = None


class RatingForm(forms.ModelForm):
    '''A form to update a Rating's score/review. (The User and Recipe are fixed at creation.)'''

    class Meta:
        model = Rating
        fields = ['score', 'review']


class MealPlanEntryForm(forms.ModelForm):
    '''A form to assign a Recipe to a day/meal slot. (The owning User is set from the session.)'''

    class Meta:
        model = MealPlanEntry
        fields = ['day_of_week', 'meal_type', 'recipe']

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['recipe'].queryset = Recipe.objects.filter(
            Q(owner=user) | Q(owner__isnull=True))


class AddPantryItemForm(forms.Form):
    '''A form to add (or restock) a PantryItem: pick an existing Ingredient, or name a new one.'''

    ingredient = forms.ModelChoiceField(queryset=Ingredient.objects.all(), required=False,
                                         help_text="Pick an existing ingredient...")
    new_ingredient_name = forms.CharField(required=False, label='...or name a new one',
                                           help_text="Used only if no ingredient is picked above.")
    quantity = forms.FloatField(min_value=0)
    unit = forms.ChoiceField(choices=UNIT_CHOICES, required=False)
    expiration_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))

    def clean(self):
        cleaned_data = super().clean()
        if not cleaned_data.get('ingredient') and not cleaned_data.get('new_ingredient_name'):
            raise forms.ValidationError('Pick an existing ingredient or name a new one.')
        return cleaned_data


class AddRatingForm(forms.Form):
    '''A form to rate one of your own Recipes (one rating per User per Recipe).'''

    score = forms.IntegerField(min_value=1, max_value=5)
    review = forms.CharField(required=False, widget=forms.Textarea)
