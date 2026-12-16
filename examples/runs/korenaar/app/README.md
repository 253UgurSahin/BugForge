# De Korenaar

Bestellingen voor de bakkerij: wat er besteld is en wanneer het wordt afgehaald.

    python3 -m venv .venv && .venv/bin/pip install "django==5.2.*"
    .venv/bin/python manage.py migrate
    .venv/bin/python manage.py seed        # verzonnen voorbeelddata, gebruikers bakker, verkoop en zuid
    .venv/bin/python manage.py runserver 8000

Daarna http://127.0.0.1:8000, inloggen als `bakker` met het wachtwoord uit `DEMO_PASSWORD` (standaard `korenaar-demo`).
