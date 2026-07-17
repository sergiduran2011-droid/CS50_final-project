# CS50 - Final Project - WeatherPlanner 🌤️
#### Video Demo: <https://youtu.be/IOjj2RXswXI>
#### Description:

**WeatherPlanner** is a dynamic, user-friendly, and responsive web application built as the culminating Final Project for CS50x 2026. Designed with Python, Flask, SQLite, and Tailwind CSS, the application addresses a daily real-world challenge: helping users decide what activities are suitable for their day based on highly accurate local weather conditions and visual forecasts.

Rather than offering a dry grid of raw scientific statistics, WeatherPlanner transforms meteorological data from public APIs into a visually pleasing interface. The app provides custom text recommendations tailored to the current weather, implements persistent favorited locations, and integrates browser-based geolocation for instant local queries.

---

## Project Motivation and Community Impact

In our daily lives, weather dramatically influences our decisions—from choosing what clothes to wear to planning weekend activities or deciding when to run errands. Many weather websites are bloated with intrusive advertising, tracking scripts, and complex layouts that suffer from poor usability on mobile devices.

**WeatherPlanner** solves this by providing an elegant, distraction-free "dashboard." By delivering clear, immediate advice alongside a beautifully represented 3-day forecast, it acts as a lightweight utility that serves a clear purpose for its community of users.

---

## File Structure and Architecture

My project structure is intentionally kept modular and highly maintainable:

*   **`app.py`**: This serves as the main controller and routing engine for our Flask application. It defines the application endpoints (`/`, `/geocode`, `/add-favorite`, `/delete-favorite`), initializes the SQLite database, and handles incoming HTTP queries. For template rendering, it employs `render_template_string` utilizing Jinja2 syntax to deliver a dynamic, single-file frontend template (`HTML_TEMPLATE`).
*   **`helpers.py`**: This helper module contains all secondary functional programming, decoupling business and API logic from the server routing. It handles communications with external web APIs, parses raw JSON, maps weather condition codes to appropriate design assets, and calculates range-bar layouts for the user interface.
*   **`weather.db`**: A local, lightweight SQLite database file generated automatically during the initial app startup. It maintains user persistent settings.
*   **`README.md`**: This comprehensive technical documentation file.

---

## Key Technical Decisions and Engineering Challenges

### 1. State Persistence via HTTP GET Routing
A critical bug identified during development occurred when adding or removing favorited cities. Initially, the weather search was handled via HTTP `POST` requests, while adding a favorite was handled via a separate `POST` endpoint that redirected to `/`. When a user queried a city (e.g., Tokyo) and clicked the favorite star, the application performed a database transaction and redirected. This redirection triggered an HTTP `GET` request, causing the template to reload clean, thereby wiping out the weather report the user was just looking at.

To resolve this, I refactored the routing engine. Weather searches are now processed exclusively via HTTP `GET` queries using URL parameters (e.g., `/?city=Tokyo`). Now, when `/add-favorite` completes its database transaction, it redirects the browser back to `url_for("index", city=city_name)`. The application reloads while preserving the specific query in the URL, resulting in a seamless and intuitive user experience.

### 2. Custom Graphical Representation: 3-Day Thermal Bars
One of the key requirements of a successful CS50 Final Project is stepping outside of my comfort zone to implement custom features. In `helpers.py`, I built a custom normalization formula:
`min_percent = max(0, min(100, int((t_min + 10) / 55 * 100)))`

This formula maps a realistic global temperature scale (ranging from -10°C to 45°C) into a standard 0 to 100 percentage. This allows the Tailwind frontend to render a fluid HTML thermal bar representing the temperature range for each forecast day, offering visual data density without relying on heavy JavaScript graphing libraries.

### 3. Geolocation and Reverse Geocoding Policies
Integrating a GPS button using the browser's Geolocation API was relatively simple. However, raw coordinates (latitude and longitude) are not friendly to users. To translate coordinates back into city names, I implemented reverse geocoding via OpenStreetMap's Nominatim API.

During testing, I realized that Nominatim enforces strict rate-limiting policies and rejects generic headers. To ensure reliability and comply with their system administration policies, I customized the headers with a unique User-Agent string (`WeatherPlanner-CS50-StudentProject-Run`), preventing random HTTP `403 Forbidden` errors during evaluation.

### 4. Relational Database Design
The SQLite database implements a single table (`favorites`) with a unique constraint on `city_name`. This relational design ensures that users cannot accidentally bookmark the exact same city twice, maintaining clean data integrity without requiring complex redundant filters in the Python backend.

---

## AI Attribution
In alignment with the CS50x final project guidelines, I utilized Gemini to assist in debugging and optimizing performance. The AI's feedback was utilized to transition routing parameters from `POST` to `GET`, refine the HTML thermal bar mapping logic, and implement defensive error catching on reverse-geocoding fetch results. All core application components, design choices, database architectures, and styling structures remain my own work.
