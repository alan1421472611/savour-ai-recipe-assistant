"""Project-original public recipe sketches; never derived from school CSVs.

Text authored for this demo with AI assistance on 2026-12-03. See
PUBLIC_CORPUS.md for provenance, attribution and the CC0-1.0 dedication.
"""
from types import MappingProxyType

_SKETCHES = (
    ("Classic Chicken Noodle Soup", "Starter", "chicken carrot celery onion egg noodles stock parsley", "Poach chicken in stock with diced onion, carrot and celery. Lift out and shred the meat. Cook noodles in the broth, return the chicken and scatter parsley over each bowl."),
    ("Creamy Tomato Basil Soup", "Starter", "tomato basil onion garlic cream vegetable stock olive oil", "Warm chopped onion and garlic in olive oil. Add tomatoes and vegetable stock and simmer until soft. Blend, stir in a little cream and tear basil over the soup."),
    ("Roasted Pumpkin Soup", "Starter", "pumpkin onion vegetable stock olive oil nutmeg cream", "Roast pumpkin pieces with oil until soft. Put them in a saucepan with cooked onion and vegetable stock. Blend to a pouring consistency and finish with nutmeg and a swirl of cream."),
    ("Lemon Garlic Roast Chicken", "Main", "chicken lemon garlic rosemary olive oil pepper", "Rub chicken with oil, crushed garlic, lemon zest and chopped rosemary. Roast in a suitable tray until thoroughly cooked, checking the thickest part. Rest briefly and serve with the tray juices."),
    ("Chicken Alfredo Pasta", "Main", "chicken fettuccine parmesan cream butter garlic pepper", "Boil fettuccine and reserve some cooking water. Cook sliced chicken thoroughly in a separate pan. Warm garlic, butter and cream, add parmesan and loosen with pasta water before tossing with the pasta and chicken."),
    ("Herb Grilled Chicken", "Main", "chicken oregano thyme lemon olive oil garlic greens", "Coat chicken pieces with lemon, oil, garlic and chopped herbs. Grill on both sides until thoroughly cooked. Rest, slice and arrange beside washed greens."),
    ("Mushroom Risotto", "Main", "arborio rice mushroom onion vegetable stock parmesan butter", "Brown sliced mushrooms and set aside. Soften onion in butter, stir in arborio rice, then add warm stock in small additions. When the rice is tender, fold in mushrooms and parmesan."),
    ("Vegetable Lasagna", "Main", "lasagna zucchini spinach tomato ricotta mozzarella basil", "Cook zucchini and spinach until excess moisture has evaporated. Alternate pasta sheets, tomato sauce, vegetables and ricotta in a baking dish. Top with mozzarella and bake until the pasta is cooked and the sauce bubbles."),
    ("Chocolate Fudge Cake", "Dessert", "flour cocoa sugar eggs butter milk baking powder chocolate", "Combine flour, cocoa, sugar and baking powder. Stir in beaten eggs, milk and melted butter. Bake in a lined cake tin until the centre is set; cool before spreading melted chocolate over the surface."),
    ("Classic Vanilla Sponge Cake", "Dessert", "flour sugar eggs butter milk vanilla baking powder", "Beat softened butter with sugar, then add eggs a little at a time. Fold in flour, baking powder, vanilla and enough milk for a soft batter. Bake in a lined tin until springy and leave to cool."),
    ("Apple Cinnamon Crumble", "Dessert", "apple cinnamon oats flour butter brown sugar lemon", "Put sliced apples in a small baking dish with lemon juice and cinnamon. Rub butter into flour, oats and brown sugar. Sprinkle over the fruit and bake until the apples soften and the topping turns crisp."),
    ("Lemon Cheesecake", "Dessert", "cream cheese lemon sugar eggs biscuits butter vanilla", "Press crushed biscuits mixed with melted butter into a tin. Gently mix cream cheese, sugar, eggs, vanilla and lemon zest. Pour onto the base, bake until just set and chill after cooling."),
    ("Garlic Butter Prawns", "Starter", "prawns garlic butter lemon parsley chilli", "Melt butter in a pan and briefly warm sliced garlic and chilli. Add cleaned prawns and cook through, turning once. Spoon into small dishes with lemon juice and chopped parsley."),
    ("Greek Salad", "Starter", "cucumber tomato onion feta olives oregano olive oil lemon", "Cut cucumber and tomatoes into bite-size pieces and thinly slice onion. Add olives and crumbled feta. Toss with lemon juice, olive oil and oregano just before serving."),
    ("Vegetable Fried Rice", "Main", "rice peas carrot spring onion egg soy sauce sesame oil garlic", "Use properly chilled cooked rice. Stir-fry diced carrot, peas and garlic, then add the rice and heat thoroughly. Scramble an egg in the pan and finish with soy sauce, sesame oil and spring onion."),
    ("Berry Yogurt Parfait", "Dessert", "yogurt berries honey granola mint", "Spoon yogurt into a glass, add washed berries and a layer of granola. Repeat the layers. Finish with a small drizzle of honey and a mint leaf, serving while the granola is crisp."),
    ("Cumin Carrot Hummus", "Starter", "chickpea carrot tahini cumin lemon olive oil", "Steam carrot until soft and cool slightly. Blend with drained chickpeas, tahini, lemon and cumin. Add water a spoonful at a time for a spoonable dip and finish with olive oil."),
    ("Pea Mint Cups", "Starter", "peas mint lemon yogurt pepper", "Cook peas until tender, drain and cool. Crush roughly with lemon juice and chopped mint. Spoon into small cups and add a little yogurt and pepper."),
    ("Ginger Tofu Noodles", "Main", "tofu ginger noodles pak choi soy sauce sesame oil", "Brown cubes of tofu in a pan. Boil noodles separately and drain. Stir-fry ginger and pak choi, add tofu and noodles, then toss with soy sauce and a little sesame oil."),
    ("Smoky Lentil Peppers", "Main", "lentils bell pepper paprika onion tomato olive oil", "Soften chopped onion in oil and add tomato, cooked lentils and smoked paprika. Fill halved bell peppers with the mixture. Bake in a covered dish until the peppers are tender."),
    ("Dill Salmon Potatoes", "Main", "salmon potato dill lemon olive oil", "Roast small potato pieces with olive oil. Add salmon to the tray when the potatoes are nearly tender and cook the fish through. Finish with chopped dill and lemon juice."),
    ("Orange Cocoa Oat Pots", "Dessert", "oats orange cocoa milk maple syrup", "Simmer oats with milk, cocoa and a little maple syrup until thick. Divide between small pots. Cool slightly and top with peeled orange pieces."),
    ("Pear Cardamom Skillet", "Dessert", "pear cardamom butter maple syrup yogurt", "Slice pears and place in a pan with a little butter and ground cardamom. Cook gently until tender, turning carefully. Add maple syrup and serve with plain yogurt."),
    ("Coconut Mango Cups", "Dessert", "mango coconut milk chia lime", "Stir chia seeds into coconut milk and refrigerate until thickened. Dice ripe mango and add lime zest. Divide the chilled mixture into cups and spoon mango over each portion."),
)

PUBLIC_RECIPES = tuple(MappingProxyType({
    "recipe_id": f"savour-original-{index:03d}",
    "title": title, "course": course, "ingredients": ingredients, "steps": steps,
    "license": "CC0-1.0", "source": "PUBLIC_CORPUS.md",
    "attribution": "Savour AI project-original demo text (AI-assisted), 2026-12-03",
}) for index, (title, course, ingredients, steps) in enumerate(_SKETCHES, 1))
_BY_ID = MappingProxyType({item["recipe_id"]: item for item in PUBLIC_RECIPES})


def is_public_recipe(item):
    """Match every corpus field, rather than trusting a caller's license label."""
    if not isinstance(item, dict) or "split" in item:
        return False
    rid = item.get("recipe_id")
    original = _BY_ID.get(rid) if isinstance(rid, str) else None
    return original is not None and all(item.get(key) == value for key, value in original.items())


def public_recipe_copy(item):
    """Detach cached evidence from mutable caller data and discard extra fields."""
    if not is_public_recipe(item):
        raise ValueError("Private or unapproved recipes cannot enter public retrieval.")
    return dict(_BY_ID[item["recipe_id"]])


def public_evidence(course_results):
    """Reject unapproved/modified evidence and reconstruct network-bound fields."""
    if not isinstance(course_results, dict) or set(course_results) != {"Starter", "Main", "Dessert"}:
        raise ValueError("Only public course evidence can be sent to Groq.")
    safe = {}
    for course, items in course_results.items():
        if not isinstance(items, list):
            raise ValueError("Invalid public evidence list.")
        safe[course] = []
        seen = set()
        for item in items:
            if not is_public_recipe(item) or item["course"] != course:
                raise ValueError("Private or unapproved recipes cannot be sent to Groq.")
            sid = item.get("source_id")
            if sid not in {f"{course[0]}{rank}" for rank in range(1, 17)} or sid in seen:
                raise ValueError("Invalid public source identity.")
            seen.add(sid)
            safe[course].append({**_BY_ID[item["recipe_id"]], "source_id": sid})
    return safe
