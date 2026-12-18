# SYNKRIDE — Move Together. Save Together.

A Flask + SQLite community ride-sharing demonstration based on the uploaded NexaRide reference project. The application preserves the reference's main workflow concepts: dashboard, pool discovery, group matching, ride preferences, booking, ride progress, safety centre, profile and ride history.

## What changed
- Rebranded NexaRide to SyncRide.
- Converted the Express demo backend to Python Flask.
- Added SQLite persistence, password hashing and session-based login.
- Added Hyderabad location list and approximate straight-line distance calculation using the Haversine formula.
- Added the requested fare rule: `max(0, distance_km - 5) * 5`.
- Added Car and Bike ride types.
- Added profile, ride request, booking, trusted contact and incident-report persistence.

## Run in VS Code (Windows)
1. Extract the ZIP.
2. Open the `SyncRide` folder in VS Code.
3. Open Terminal → New Terminal.
4. Run:
   ```powershell
   py -3.14 -m pip install -r requirements.txt
   py -3.14 app.py
   ```
   If your Python launcher uses a different version, `py -m pip install -r requirements.txt` and `py app.py` are also fine.
5. Open `http://127.0.0.1:5000`.

## Accounts
For quick demonstration, six seeded accounts are created:
- mohit@example.com
- pavan@example.com
- mahesh@example.com
- bhavya@example.com
- amrutha@example.com
- shreya@example.com

Seed password for each: `demo123`

You can also register a new account using the Register page. Passwords are stored as hashes, not plain text.

## Fare rule
- 0–5 KM: FREE
- Above 5 KM: ₹5 for each additional kilometre (including fractional kilometres)
- Formula: `max(0, distance - 5) × 5`

The server calculates the fare from its own distance result. Do not trust a client-provided fare.

## Important demo limitations
- The Hyderabad coordinates are approximate location-centre coordinates. Distance is straight-line (Haversine), not road-route distance.
- No live GPS, real driver verification, payment gateway, SMS/WhatsApp sharing or emergency dispatch is connected.
- SOS is explicitly simulated.
- Group requests are persisted. A real production service would also need moderation, identity verification, driver onboarding, notifications, rate limiting, CSRF protection, secure production secrets and operational safety processes.

## Project structure
```text
SyncRide/
├── app.py
├── database.py
├── schema.sql
├── requirements.txt
├── README.md
├── templates/
│   ├── index.html
│   └── auth.html
├── static/
│   ├── css/style.css
│   ├── js/app.js
│   └── images/
└── instance/
    └── syncride.db (created automatically)
```
