"""Actitud e intensidad del humor de los locutores (se eligen en Preferences).

Las definiciones de cada una viven en el prompt (prompts/locutora.md); aquí solo las
claves, los nombres que ve la app y el banco de chistes de muestra por nivel, que se
graban con scripts/muestras_app.py (muestras/chistes/<nivel>-<n>.mp3).
"""

from snooze.config import config

ACTITUDES = {
    "roast": "Roast me",
    "motivate": "Motivate me",
    "kind": "Be kind",
    "chill": "Keep it chill",
    "chaos": "Chaos mode",
}

NIVELES = {
    1: "Clean",
    2: "Cheeky",
    3: "Spicy",
    4: "Dark",
    5: "No filter",
    6: "After Dark",  # 18+: humor adulto; sin confirmación porque solo lo usa Cesar
}

# Chistes de muestra para oír cada nivel en Preferences (▶). Se alternan las dos voces.
CHISTES = {
    1: [
        "Your bed called, Cesar. It says it's not you, it's the snooze button.",
        "Eight thousand steps yesterday. Not ten thousand, but hey, your shoes are proud of you.",
        "Why did the alarm clock get promoted? It always showed up on time. Unlike some people.",
    ],
    2: [
        "Cesar, you hit snooze so hard the button filed a complaint with HR.",
        "Your Body Battery is at forty-five. Your phone has more will to live, and it's been dropped in a toilet twice.",
        "Charon says he's a morning person. He's not. He's a 'morning, person', with a comma and a lot of resentment.",
    ],
    3: [
        "Six hours of sleep? Damn, Cesar, even vampires get a full day in the coffin.",
        "Zero intensity minutes. Your heart is basically on paid vacation and still complaining about the workload.",
        "Charon tried to work out once. The gym sent flowers to his family.",
    ],
    4: [
        "At this step count, the only marathon you'll ever finish is the line at your own funeral.",
        "The government promised a better tomorrow. Cesar promised ten thousand steps. Honestly, I trust the government more, and that should scare all of us.",
        "Callirrhoe says I'm dead inside. Joke's on her: at least dead people stop getting work emails.",
    ],
    5: [
        "Ten thousand steps, Cesar. It's not fucking rocket science, it's walking. Toddlers do it drunk on milk.",
        "Your sleep score is so bad the coroner asked us to stop sending him your data. He thought it was a case.",
        "Politicians and your workout plan have one thing in common: big promises in January, and by March everybody pretends it never happened. At least the politicians get paid for that shit.",
    ],
    6: [
        "Cesar, your sex life and your step count have the same problem: a lot of lying down, almost no cardio, and nobody's impressed.",
        "Six hours of sleep. At this rate you'll donate your body to science, and science is going to send it back with a one-star review.",
        "Charon's love life is like a Sunday confession: dark, quiet, and somehow he still walks out feeling guilty.",
    ],
}


def por_defecto() -> dict:
    c = config().get("estilo") or {}
    return {"actitud": c.get("actitud", "roast"), "intensidad": int(c.get("intensidad", 3))}


def del_dia(prefs: dict | None) -> dict:
    """El estilo que va al guion: lo de Preferences o, si no hay, el de config.yaml."""
    base, prefs = por_defecto(), prefs or {}
    actitud = prefs.get("actitud") or base["actitud"]
    intensidad = prefs.get("intensidad") or base["intensidad"]
    return {
        "actitud": actitud,
        "actitud_nombre": ACTITUDES[actitud],
        "intensidad": intensidad,
        "intensidad_nombre": NIVELES[intensidad],
    }
