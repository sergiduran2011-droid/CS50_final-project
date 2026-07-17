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

from flask import Flask, request, jsonify, render_template_string, redirect, url_for
from helpers import get_coordinates, get_weather
import sqlite3
import requests

app = Flask(__name__)
DB_NAME = "weather.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                city_name TEXT UNIQUE,
                country TEXT
            )
        """)
init_db()

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>WeatherPlanner 🌤️</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght=300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        body { font-family: 'Plus Jakarta Sans', sans-serif; transition: background 0.5s ease-in-out, color 0.5s ease; }
    </style>
</head>
<body class="bg-gradient-to-br {{ bg_style | default('from-slate-50 to-slate-100 text-slate-800') }} min-h-screen flex flex-col justify-between">

    <!-- Header -->
    <header class="w-full max-w-5xl mx-auto px-6 py-6 flex justify-between items-center">
        <div class="flex items-center gap-2">
            <span class="text-2xl">🌤️</span>
            <span class="font-bold text-xl tracking-tight {% if 'text-white' in (bg_style | default('')) %}text-white{% else %}bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent{% endif %}">WeatherPlanner</span>
        </div>
        <span class="text-xs font-semibold bg-blue-50/80 text-blue-600 px-3 py-1 rounded-full border border-blue-100">CS50 Final Project</span>
    </header>

    <main class="flex-grow flex items-center justify-center px-4 py-8">
        <div class="w-full max-w-md bg-white rounded-3xl shadow-xl shadow-slate-200/50 border border-slate-100 p-8 space-y-6 transition-all duration-300 text-slate-800">

            <!-- Intro -->
            <div class="text-center space-y-2">
                <h1 class="text-3xl font-extrabold tracking-tight text-slate-900">What's the plan?</h1>
                <p class="text-sm text-slate-500">Enter a city to check the current weather and get the perfect suggestion for your day.</p>
            </div>

            <!-- Formulario de búsqueda (ahora usa GET) -->
            <form method="GET" action="/" class="space-y-4 relative" autocomplete="off">
                <div class="relative flex gap-2">
                    <div class="relative flex-grow">
                        <input type="text" name="city" id="city" required placeholder="e.g., Viladecans, Tokyo, Paris..." value="{{ city | default('', true) }}"
                               oninput="getSuggestions(this.value)"
                               class="w-full pl-5 pr-12 py-4 bg-slate-50 border border-slate-200 rounded-2xl text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all">
                        <button type="submit" class="absolute right-3 top-1/2 -translate-y-1/2 bg-blue-600 hover:bg-blue-700 text-white p-2 rounded-xl transition-colors">
                            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path></svg>
                        </button>
                    </div>
                    <!-- Geolocalización -->
                    <button type="button" onclick="getLocation()" title="Use my current location" class="bg-slate-100 hover:bg-slate-200 text-slate-600 p-4 rounded-2xl border border-slate-200 transition-all flex items-center justify-center">
                        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17.657 16.657L13.414 20.9a1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"></path></svg>
                    </button>
                </div>
                <!-- Dropdown sugerencias -->
                <div id="suggestions-box" class="absolute left-0 right-12 mt-1 bg-white border border-slate-100 rounded-2xl shadow-xl z-50 overflow-hidden hidden"></div>
            </form>

            <!-- Favoritos -->
            {% if favorites %}
            <div class="flex flex-wrap gap-2 items-center">
                <span class="text-xs font-semibold text-slate-400 uppercase tracking-wider mr-1">Favorites:</span>
                {% for fav in favorites %}
                <div class="flex items-center bg-slate-50 border border-slate-100 rounded-lg px-2.5 py-1 text-xs font-medium text-slate-600 gap-1.5">
                    <!-- Enlace directo limpio sin formularios extra en el HTML -->
                    <a href="/?city={{ fav[0] }}" class="hover:text-blue-600 transition-colors">{{ fav[0] }}</a>
                    <a href="/delete-favorite/{{ fav[0] }}" class="text-slate-400 hover:text-red-500 font-bold">×</a>
                </div>
                {% endfor %}
            </div>
            {% endif %}

            {% if weather_data %}
            <div class="border-t border-slate-100 pt-6 space-y-6">
                <!-- Ubicacion y Temp -->
                <div class="flex justify-between items-center">
                    <div class="space-y-1">
                        <div class="flex items-center gap-1.5 text-slate-500 text-sm font-medium">
                            <span>{{ weather_data.city_name }}, {{ weather_data.country }}</span>
                            <!-- Botón Favorito -->
                            <form action="/add-favorite" method="POST" class="inline">
                                <input type="hidden" name="city_name" value="{{ weather_data.city_name }}">
                                <input type="hidden" name="country" value="{{ weather_data.country }}">
                                <button type="submit" class="text-yellow-400 hover:scale-110 transition-transform" title="Save to favorites">⭐</button>
                            </form>
                        </div>
                        <span class="inline-block text-xs font-semibold px-2.5 py-0.5 rounded-md bg-slate-100 text-slate-600">
                            WMO Code: {{ weather_data.code }}
                        </span>
                    </div>
                    <div class="text-right">
                        <span class="text-5xl font-black tracking-tighter text-slate-900">{{ weather_data.temp }}°C</span>
                    </div>
                </div>

                <!-- Tarjeta Plan -->
                <div class="p-5 bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-100/50 rounded-2xl space-y-2">
                    <span class="text-xs font-bold uppercase tracking-wider text-blue-600">Suggested Plan</span>
                    <p class="text-slate-700 text-sm font-medium leading-relaxed">{{ weather_data.recommendation }}</p>
                </div>

                <!-- Previsión de 3 días -->
                <div class="space-y-4">
                    <span class="text-xs font-bold uppercase tracking-wider text-slate-400">3-Day Forecast & Range</span>
                    <div class="space-y-3">
                        {% for f in weather_data.forecast %}
                        <div class="flex items-center justify-between text-sm py-1 bg-slate-50/50 px-3 rounded-xl border border-slate-100/50">
                            <div class="w-16 flex items-center gap-2">
                                <span class="text-2xl">{{ f.emoji }}</span>
                                <span class="font-semibold text-slate-600 text-xs">{{ f.day }}</span>
                            </div>
                            <div class="flex-grow mx-4 relative h-2 bg-slate-100 rounded-full overflow-hidden">
                                <div class="absolute h-full rounded-full bg-gradient-to-r from-blue-400 via-orange-400 to-red-400"
                                     style="left: {{ f.min_percent }}%; width: {{ f.bar_width }}%;"></div>
                            </div>
                            <div class="w-20 text-right text-xs font-bold text-slate-700">
                                <span>{{ f.temp_min }}°</span> / <span class="text-slate-900">{{ f.temp_max }}°</span>
                            </div>
                        </div>
                        {% endfor %}
                    </div>
                </div>
            </div>
            {% endif %}

            {% if error_message %}
            <div class="border-t border-slate-100 pt-6">
                <div class="p-4 bg-red-50 border border-red-100 text-red-700 rounded-2xl text-sm flex items-start gap-3">
                    <svg class="w-5 h-5 shrink-0 text-red-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path></svg>
                    <span>{{ error_message }}</span>
                </div>
            </div>
            {% endif %}

        </div>
    </main>

    <footer class="w-full text-center py-6 text-xs {% if 'text-white' in (bg_style | default('')) %}text-slate-300{% else %}text-slate-400{% endif %}">
        <p>Developed with Python, Flask, SQLite and Open-Meteo API</p>
    </footer>

    <script>
        // JS para autocompletado
        async function getSuggestions(query) {
            const box = document.getElementById('suggestions-box');
            if (query.trim().length < 3) {
                box.classList.add('hidden');
                return;
            }

            try {
                const response = await fetch(`https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(query)}&count=4&language=en`);
                if (!response.ok) {
                    throw new Error("Geocoding API network response failed");
                }
                const data = await response.json();
                const results = data.results;

                if (!results || results.length === 0) {
                    box.classList.add('hidden');
                    return;
                }

                box.innerHTML = '';
                results.forEach(city => {
                    const item = document.createElement('div');
                    item.className = "px-4 py-3 hover:bg-slate-50 cursor-pointer text-sm border-b border-slate-50 last:border-0";
                    item.innerHTML = `<span class="font-semibold text-slate-800">${city.name}</span>, <span class="text-slate-500 text-xs">${city.country || ''}</span>`;
                    item.onclick = () => {
                        document.getElementById('city').value = city.name;
                        box.classList.add('hidden');
                        document.querySelector('form').submit();
                    };
                    box.appendChild(item);
                });
                box.classList.remove('hidden');
            } catch (error) {
                console.error("Failed fetching geocode suggestions", error);
            }
        }

        // Ocultar sugerencias al pinchar fuera
        document.addEventListener('click', (e) => {
            if (e.target.id !== 'city') {
                document.getElementById('suggestions-box').classList.add('hidden');
            }
        });

        // Geolocalización del navegador
        function getLocation() {
            if (navigator.geolocation) {
                navigator.geolocation.getCurrentPosition(async (position) => {
                    const lat = position.coords.latitude;
                    const lon = position.coords.longitude;

                    const response = await fetch('/geocode', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ latitude: lat, longitude: lon })
                    });

                    if (response.ok) {
                        const data = await response.json();
                        if (data.city) {
                            document.getElementById('city').value = data.city;
                            document.querySelector('form').submit();
                        }
                    }
                }, () => {
                    alert("Could not retrieve location. Please type it manually.");
                });
            } else {
                alert("Geolocation is not supported by your browser.");
            }
        }
    </script>
</body>
</html>
"""

def get_favorites_list():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT city_name, country FROM favorites LIMIT 5")
        return cursor.fetchall()

@app.route("/", methods=["GET"])
def index():
    weather_data = None
    error_message = None
    favorites = get_favorites_list()
    bg_style = "from-slate-50 to-slate-100 text-slate-800"

    # Ahora procesamos la ciudad directamente del GET (enlaces o barra de busqueda)
    city = request.args.get("city")

    if city:
        geo = get_coordinates(city)
        if geo:
            weather = get_weather(geo["latitude"], geo["longitude"])
            if weather:
                weather_data = {
                    "city_name": geo["name"],
                    "country": geo["country"],
                    "temp": weather["Temperature"],
                    "code": weather["weather_code"],
                    "recommendation": weather["recommendation"],
                    "forecast": weather["forecast"]
                }
                bg_style = weather["bg_style"]
            else:
                error_message = f"Could not connect to the weather service for {city}."
        else:
            error_message = f"We couldn't find any city named '{city}'. Please check the spelling."

    return render_template_string(
        HTML_TEMPLATE,
        weather_data=weather_data,
        error_message=error_message,
        city=city,
        favorites=favorites,
        bg_style=bg_style
    )


@app.route("/geocode", methods=["POST"])
def geocode():
    data = request.get_json()
    lat = data.get("latitude")
    lon = data.get("longitude")

    try:
        # Peticion de geolocalizacion inversa con Nominatim
        reverse_url = f"https://nominatim.openstreetmap.org/reverse?format=json&lat={lat}&lon={lon}"

        # He puesto un User Agent personalizado para que OSM no bloquee tu app al probarla muchas veces
        headers = {"User-Agent": "WeatherPlanner-CS50-StudentProject-Run"}

        rev_res = requests.get(reverse_url, headers=headers, timeout=5)
        if rev_res.ok:
            rev_data = rev_res.json()
            address = rev_data.get("address", {})
            city_name = address.get("city") or address.get("town") or address.get("village") or "Current Location"
            return jsonify({"city": city_name})
    except Exception as e:
         print("Reverse geocoding failed", e)

    return jsonify({"city": "Viladecans"})


@app.route("/add-favorite", methods=["POST"])
def add_favorite():
    city_name = request.form.get("city_name")
    country = request.form.get("country")
    if city_name:
        try:
            with sqlite3.connect(DB_NAME) as conn:
                conn.execute("INSERT INTO favorites (city_name, country) VALUES (?, ?)", (city_name, country))
        except sqlite3.IntegrityError:
            pass
    # Redirige manteniendo la busqueda en la URL para que no se borre el clima actual
    return redirect(url_for("index", city=city_name))


@app.route("/delete-favorite/<city_name>")
def delete_favorite(city_name):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("DELETE FROM favorites WHERE city_name = ?", (city_name,))
    # Redirige a la pantalla limpia
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)
