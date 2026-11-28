"""Color themes a doctor (or the super admin) can pick for a website + dashboard."""

THEMES = {
    "emerald": {
        "label": "এমারেল্ড সবুজ",
        "g900": "#06281d", "g800": "#0a3d2c", "g700": "#0d5a40", "g600": "#117a56", "g500": "#16996b",
        "g100": "#e3f4ec", "g50": "#f2faf6", "a500": "#e9a23b", "a600": "#c9831c", "a100": "#fdf1dc",
    },
    "ocean": {
        "label": "ওশান নীল",
        "g900": "#071a33", "g800": "#0b2a52", "g700": "#103d75", "g600": "#1652a0", "g500": "#1f6fd1",
        "g100": "#e2edfb", "g50": "#f1f6fd", "a500": "#f2b134", "a600": "#c98a12", "a100": "#fdf3db",
    },
    "teal": {
        "label": "টিল",
        "g900": "#04252a", "g800": "#073a41", "g700": "#0a5560", "g600": "#0e7482", "g500": "#1495a6",
        "g100": "#dff3f5", "g50": "#f0f9fa", "a500": "#f08a4b", "a600": "#c9672b", "a100": "#fde9dc",
    },
    "royal": {
        "label": "রয়্যাল বেগুনি",
        "g900": "#1a1036", "g800": "#2a1a57", "g700": "#3b2580", "g600": "#5133aa", "g500": "#6b4fd1",
        "g100": "#ece7fb", "g50": "#f6f3fd", "a500": "#f4b740", "a600": "#c98f17", "a100": "#fdf3dc",
    },
    "maroon": {
        "label": "মেরুন",
        "g900": "#2a0a12", "g800": "#45111e", "g700": "#651a2c", "g600": "#86233b", "g500": "#a8304d",
        "g100": "#f8e4e9", "g50": "#fcf2f4", "a500": "#e0a83c", "a600": "#b8831a", "a100": "#fbf0d9",
    },
    "forest": {
        "label": "ফরেস্ট ও কমলা",
        "g900": "#14240b", "g800": "#203a12", "g700": "#2f5419", "g600": "#3f7021", "g500": "#538f2b",
        "g100": "#e7f2dd", "g50": "#f3f9ee", "a500": "#f0812a", "a600": "#c4600f", "a100": "#fde6d4",
    },
}

THEME_CHOICES = [(k, v["label"]) for k, v in THEMES.items()]


def theme_css(key):
    """CSS variables for both the public site (--green-*, --amber-*) and the dashboard (--g*, --amber*)."""
    t = THEMES.get(key) or THEMES["emerald"]
    return (
        ":root{"
        f"--green-900:{t['g900']};--green-800:{t['g800']};--green-700:{t['g700']};--green-600:{t['g600']};"
        f"--green-500:{t['g500']};--green-100:{t['g100']};--green-50:{t['g50']};"
        f"--amber-500:{t['a500']};--amber-600:{t['a600']};--amber-100:{t['a100']};"
        f"--g900:{t['g900']};--g800:{t['g800']};--g700:{t['g700']};--g600:{t['g600']};--g500:{t['g500']};"
        f"--g100:{t['g100']};--g50:{t['g50']};--amber:{t['a500']};--amber-d:{t['a600']};--amber-l:{t['a100']};"
        "}"
    )
