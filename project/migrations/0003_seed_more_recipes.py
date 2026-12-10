# Generated manually — seeds a handful of extra built-in Recipes so the
# recipe list/search/shopping pages have more than three recipes to show.

from django.db import migrations


RECIPES = [
    {
        'title': 'Veggie Stir Fry',
        'description': 'A quick weeknight stir fry with rice and whatever veggies are on hand.',
        'instructions': 'Cook rice. Stir-fry garlic, broccoli, and bell pepper in olive oil. '
                         'Add soy sauce and toss with the rice.',
        'prep_time_minutes': 10,
        'cook_time_minutes': 15,
        'servings': 2,
        'ingredients': [
            ('Rice', 1.0, 'cups', False),
            ('Garlic', 2.0, 'cloves', False),
            ('Olive Oil', 2.0, 'tbsp', False),
            ('Broccoli', 2.0, 'cups', False),
            ('Bell Pepper', 1.0, 'count', False),
            ('Soy Sauce', 3.0, 'tbsp', False),
        ],
    },
    {
        'title': 'Beef Tacos',
        'description': 'Classic ground beef tacos with all the toppings.',
        'instructions': 'Brown the ground beef with taco seasoning. Warm the tortillas and '
                         'fill with beef, lettuce, tomato, and cheese.',
        'prep_time_minutes': 10,
        'cook_time_minutes': 15,
        'servings': 4,
        'ingredients': [
            ('Ground Beef', 1.0, 'lbs', False),
            ('Taco Seasoning', 2.0, 'tbsp', False),
            ('Tortillas', 8.0, 'count', False),
            ('Tomato', 1.0, 'count', False),
            ('Lettuce', 1.0, 'cups', False),
            ('Cheddar Cheese', 0.5, 'cups', True),
        ],
    },
    {
        'title': 'Margherita Pizza',
        'description': 'A simple pizza with tomato sauce, fresh mozzarella, and basil.',
        'instructions': 'Spread sauce on the dough, top with mozzarella, bake until golden, '
                         'then finish with fresh basil and a drizzle of olive oil.',
        'prep_time_minutes': 15,
        'cook_time_minutes': 12,
        'servings': 4,
        'ingredients': [
            ('Pizza Dough', 1.0, 'count', False),
            ('Tomato Sauce', 0.5, 'cups', False),
            ('Mozzarella Cheese', 1.5, 'cups', False),
            ('Basil', 0.25, 'cups', True),
            ('Olive Oil', 1.0, 'tbsp', True),
        ],
    },
    {
        'title': 'Greek Salad',
        'description': 'A fresh, no-cook salad of tomato, cucumber, olives, and feta.',
        'instructions': 'Chop the tomato, cucumber, and red onion. Toss with olives, feta, '
                         'and a drizzle of olive oil.',
        'prep_time_minutes': 15,
        'cook_time_minutes': 0,
        'servings': 2,
        'ingredients': [
            ('Tomato', 2.0, 'count', False),
            ('Cucumber', 1.0, 'count', False),
            ('Red Onion', 0.5, 'count', False),
            ('Feta Cheese', 0.5, 'cups', False),
            ('Kalamata Olives', 0.25, 'cups', True),
            ('Olive Oil', 2.0, 'tbsp', False),
        ],
    },
]


def seed_recipes(apps, schema_editor):
    Ingredient = apps.get_model('project', 'Ingredient')
    Recipe = apps.get_model('project', 'Recipe')
    RecipeIngredient = apps.get_model('project', 'RecipeIngredient')

    for recipe_data in RECIPES:
        recipe = Recipe.objects.create(
            owner=None,
            title=recipe_data['title'],
            description=recipe_data['description'],
            instructions=recipe_data['instructions'],
            prep_time_minutes=recipe_data['prep_time_minutes'],
            cook_time_minutes=recipe_data['cook_time_minutes'],
            servings=recipe_data['servings'],
            is_public=True,
        )
        for name, quantity, unit, is_optional in recipe_data['ingredients']:
            ingredient, _ = Ingredient.objects.get_or_create(name=name)
            RecipeIngredient.objects.create(
                recipe=recipe, ingredient=ingredient,
                quantity=quantity, unit=unit, is_optional=is_optional)


def remove_recipes(apps, schema_editor):
    Recipe = apps.get_model('project', 'Recipe')
    Recipe.objects.filter(title__in=[r['title'] for r in RECIPES], owner__isnull=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('project', '0002_mealplanentry'),
    ]

    operations = [
        migrations.RunPython(seed_recipes, remove_recipes),
    ]
