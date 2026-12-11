HABITS = [
    {"key": "breathing", "label": "5 min breathing / meditation", "icon": "lungs"},
    {"key": "gratitude", "label": "Write 1 thing I am grateful for", "icon": "heart"},
    {"key": "movement", "label": "10 min physical movement", "icon": "run"},
    {"key": "no_screen", "label": "No screen 30 min before sleep", "icon": "device-mobile-off"},
    {"key": "water", "label": "Drink 8 glasses of water", "icon": "droplet"},
]

# Approximate values per common portion (kcal, protein g) — quick-add on the
# fitness page; the user can edit the numbers before saving.
# Life Wheel areas, in the order they are drawn around the wheel (clockwise from top-right)
LIFE_AREAS = [
    {"key": "health", "label": "Health", "id": "Kesehatan", "color": "#F43F5E"},
    {"key": "emotions", "label": "Emotions", "id": "Emosi", "color": "#F59E0B"},
    {"key": "mind", "label": "Mind", "id": "Pikiran", "color": "#EC4899"},
    {"key": "relationships", "label": "Relationships", "id": "Hubungan", "color": "#3B82F6"},
    {"key": "career", "label": "Career", "id": "Karier", "color": "#8B5CF6"},
    {"key": "money", "label": "Money", "id": "Keuangan", "color": "#10B981"},
    {"key": "environment", "label": "Environment", "id": "Lingkungan", "color": "#06B6D4"},
]

FOOD_PRESETS = [
    {"item": "Nasi putih", "portion": "1 centong (100 g)", "calories": 130, "protein_g": 2.7},
    {"item": "Nasi putih", "portion": "1 piring (200 g)", "calories": 260, "protein_g": 5.4},
    {"item": "Nasi uduk", "portion": "1 porsi (~150 g)", "calories": 350, "protein_g": 5},
    {"item": "Bakwan goreng", "portion": "1 buah", "calories": 140, "protein_g": 2},
    {"item": "Ayam goreng", "portion": "1 potong paha (~100 g)", "calories": 250, "protein_g": 25},
    {"item": "Dada ayam panggang", "portion": "100 g", "calories": 165, "protein_g": 31},
    {"item": "Telur rebus", "portion": "1 butir", "calories": 78, "protein_g": 6.3},
    {"item": "Tempe kukus", "portion": "50 g", "calories": 96, "protein_g": 10},
    {"item": "Tahu", "portion": "1 potong (50 g)", "calories": 38, "protein_g": 4},
    {"item": "Ikan nila bakar", "portion": "100 g", "calories": 128, "protein_g": 26},
    {"item": "Oatmeal", "portion": "40 g kering", "calories": 150, "protein_g": 5},
    {"item": "Roti tawar", "portion": "1 lembar", "calories": 70, "protein_g": 2.5},
    {"item": "Brokoli rebus", "portion": "100 g", "calories": 35, "protein_g": 2.4},
    {"item": "Pisang", "portion": "1 buah sedang", "calories": 105, "protein_g": 1.3},
    {"item": "Apel", "portion": "1 buah sedang", "calories": 95, "protein_g": 0.5},
    {"item": "Susu full cream", "portion": "250 ml", "calories": 150, "protein_g": 8},
    {"item": "Whey protein", "portion": "1 scoop (30 g)", "calories": 120, "protein_g": 24},
    {"item": "Mie instan goreng", "portion": "1 bungkus", "calories": 380, "protein_g": 8},
    {"item": "Kopi hitam tanpa gula", "portion": "1 cangkir", "calories": 2, "protein_g": 0.3},
    {"item": "Teh manis", "portion": "1 gelas", "calories": 70, "protein_g": 0},
    {"item": "Air putih", "portion": "1 gelas", "calories": 0, "protein_g": 0},
]

HABIT_ICONS = {
    "lungs": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 4v10M6 4a4 4 0 0 0 4 4h4a4 4 0 0 0 4-4M6 14v6M18 8a4 4 0 0 0-4 4v6"/></svg>',
    "heart": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg>',
    "run": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="5" r="3"/><path d="M5 20l3-4 2 2 4-6 3 4"/></svg>',
    "device-mobile-off": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 1l22 22M7.93 4.93A7 7 0 0 0 3 12a7 7 0 0 0 10.07 5.07M16.07 16.07A7 7 0 0 1 21 12a7 7 0 0 1-4.93 6.57"/></svg>',
    "droplet": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2.69l5.66 5.66a8 8 0 1 1-11.31 0z"/></svg>',
}
