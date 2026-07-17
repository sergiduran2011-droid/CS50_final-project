# ==============================================================================
# CS50x Final Project - AI Tool Attribution
# In compliance with CS50's Academic Honesty policy for the Final Project,
# I hereby cite that I utilized Gemini (AI assistant) to help debug, optimize,
# and refactor my original code.
# Specifically, the AI assisted in:
#   1. Transitioning the search flow from POST to GET parameters to prevent
#      weather state loss when adding/deleting favorites.
#   2. Enhancing the User-Agent handling for OpenStreetMap's Nominatim API.
#   3. Structuring and refining the visual range normalizations in helpers.py.
# The core concept, SQLite database design, and implementation remain my own.
# ==============================================================================

import requests
from datetime import datetime

def get_coordinates(city_name):
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {
        "name": city_name,
        "count": 1,
        "language": "en",
    }
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }

    try:
        response = requests.get(url, params=params, headers=headers, timeout=5)
        response.raise_for_status()
        data = response.json()

        results = data.get("results")
        if not results:
            print(f"No results for city: {city_name}")
            return None
        first_result = results[0]
        return {
            "latitude": first_result.get("latitude"),
            "longitude": first_result.get("longitude"),
            "name": first_result.get("name"),
            "country": first_result.get("country"),
        }
    except Exception as e:
        print(f"Error when searching for city coordinates: {e}")
        return None


def get_weather(lat, lon):
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": ["temperature_2m", "weather_code"],
        "daily": ["weather_code", "temperature_2m_max", "temperature_2m_min"],
        "timezone": "auto",
        "forecast_days": 3
    }

    try:
        response = requests.get(url, params=params, timeout=5)
        response.raise_for_status()
        data = response.json()

        current = data.get("current", {})
        temp = current.get("temperature_2m")
        raw_code = current.get("weather_code")
        code = int(raw_code) if raw_code is not None else None
        plan = get_plan_recommendation(code, temp)

        bg_style = get_bg_style(code, temp)

        daily_data = data.get("daily", {})
        times = daily_data.get("time", [])
        temp_maxs = daily_data.get("temperature_2m_max", [])
        temp_mins = daily_data.get("temperature_2m_min", [])
        daily_codes = daily_data.get("weather_code", [])

        forecast = []
        for i in range(len(times)):
            date_obj = datetime.strptime(times[i], "%Y-%m-%d")
            day_name = date_obj.strftime("%a") if i > 0 else "Today"

            t_min = temp_mins[i]
            t_max = temp_maxs[i]

            # Normalizo el rango de temperatura (-10C a 45C) para pintar la barra en el frontend
            # Sumo 10 y divido entre 55 para mapearlo a porcentaje (0% - 100%)
            min_percent = max(0, min(100, int((t_min + 10) / 55 * 100)))
            max_percent = max(0, min(100, int((t_max + 10) / 55 * 100)))
            bar_width = max(5, max_percent - min_percent)

            forecast.append({
                "day": day_name,
                "temp_max": t_max,
                "temp_min": t_min,
                "emoji": get_weather_emoji(daily_codes[i]),
                "min_percent": min_percent,
                "bar_width": bar_width
            })

        return {
            "Temperature": temp,
            "weather_code": code,
            "recommendation": plan,
            "bg_style": bg_style,
            "forecast": forecast
        }

    except Exception as e:
        print(f"Error when connecting with Open-Meteo: {e}")
        return None

def get_weather_emoji(code):
    if code == 0:
        return "☀️"
    elif code in [1, 2, 3]:
        return "⛅"
    elif code in [45, 48]:
        return "🌫️"
    elif code in [51, 53, 55, 61, 63, 65, 80, 81, 82]:
        return "🌧️"
    elif code in [71, 73, 75, 77, 85, 86]:
        return "❄️"
    elif code in [95, 96, 99]:
        return "⛈️"
    return "☁️"

def get_bg_style(code, temp):
    # Colores de Tailwind segun el clima
    if code is None:
        return "from-slate-50 to-slate-100 text-slate-800"

    # Si hace calor (> 25°C), metemos tonos calidos
    if temp and temp > 25:
        return "from-amber-100 via-orange-100 to-yellow-100 text-slate-800"

    # Lluvia / Tormenta
    if code in [51, 53, 55, 61, 63, 65, 80, 81, 82, 95, 96, 99]:
        return "from-slate-700 to-slate-900 text-white dark-theme"

    # Nieve
    elif code in [71, 73, 75, 77, 85, 86]:
        return "from-blue-100 to-cyan-100 text-slate-800"

    # Despejado o un poco nublado
    elif code in [0, 1, 2, 3]:
        return "from-sky-100 via-blue-50 to-indigo-50 text-slate-800"

    # Nublado total / Neblina
    else:
        return "from-slate-100 via-slate-200 to-zinc-100 text-slate-800"

def get_plan_recommendation(code, temp):
    if code is None:
        return "Cozy day to stay inside and work on your CS50 project!"

    if code in [51, 53, 55, 61, 63, 65, 80, 81, 82]:
        return "It is pouring down! Good excuse to stay inside, drink some tea and code."
    elif code in [71, 73, 75, 77, 85, 86]:
        return "Snowing outside! Time to stay warm, watch a movie, or just relax."
    elif code == 0:
        if temp and temp > 25:
            return "Beautiful sunny day! Grab your sneakers and go for a walk in the park!"
        else:
            return "Nice and sunny, but a bit chilly. Perfect for a brisk walk or some errands."
    else:
        return "A bit cloudy or overcast. Still a great day to grab a coffee with friends."
