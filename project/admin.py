from django.contrib import admin

# Register your models here.
from .models import User, Ingredient, PantryItem, Recipe, RecipeIngredient, Rating, MealPlanEntry


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'email', 'date_joined')


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'is_staple', 'default_unit')


@admin.register(PantryItem)
class PantryItemAdmin(admin.ModelAdmin):
    list_display = ('user', 'ingredient', 'quantity', 'unit', 'expiration_date')


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'is_public', 'servings', 'date_created')


@admin.register(RecipeIngredient)
class RecipeIngredientAdmin(admin.ModelAdmin):
    list_display = ('recipe', 'ingredient', 'quantity', 'unit', 'is_optional')


@admin.register(Rating)
class RatingAdmin(admin.ModelAdmin):
    list_display = ('recipe', 'user', 'score', 'date_rated')


@admin.register(MealPlanEntry)
class MealPlanEntryAdmin(admin.ModelAdmin):
    list_display = ('user', 'day_of_week', 'meal_type', 'recipe')
