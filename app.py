import os, math, secrets, sqlite3
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, g
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db, init_app

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SYNKRIDE_SECRET", "syncride-demo-secret-change-this")
app.config["DATABASE"] = os.path.join(BASE_DIR, "instance", "syncride.db")
init_app(app)

HYDERABAD = {
 "Hitech City": (17.4435,78.3772), "Madhapur": (17.4483,78.3915),
 "Gachibowli": (17.4401,78.3489), "Kondapur": (17.4604,78.3560),
 "Kukatpally": (17.4849,78.4138), "Miyapur": (17.4968,78.3730),
 "Ameerpet": (17.4375,78.4483), "Banjara Hills": (17.4156,78.4347),
 "Jubilee Hills": (17.4326,78.4071), "Secunderabad": (17.4399,78.4983),
 "Begumpet": (17.4448,78.4635), "Dilsukhnagar": (17.3688,78.5247),
 "LB Nagar": (17.3457,78.5522), "Financial District": (17.4170,78.3600),
 "HITEC City Metro Station": (17.4473,78.3778)
}
# Correct a coordinate literal defensively (all coordinates are approximate city-centre points).
HYDERABAD["Financial District"] = (17.4170,78.3600)

def haversine(a, b):
    lat1, lon1 = map(math.radians, a); lat2, lon2 = map(math.radians, b)
    dlat, dlon = lat2-lat1, lon2-lon1
    h = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
    return 6371 * 2 * math.asin(math.sqrt(h))

def distance_between(pickup, destination):
    if pickup in HYDERABAD and destination in HYDERABAD:
        return round(haversine(HYDERABAD[pickup], HYDERABAD[destination]), 2)
    # Geocoding is deliberately not faked. Unknown typed locations must be selected from the list.
    raise ValueError("Please choose both locations from the Hyderabad location list.")

def fare_for(distance):
    return round(max(0, float(distance) - 5) * 5, 2)

def current_user():
    if "user_id" not in session: return None
    return get_db().execute("SELECT u.id,u.name,u.email,p.phone,p.college,p.preferred_vehicle,p.driver_preference,p.co_passenger_preference FROM users u LEFT JOIN profiles p ON p.user_id=u.id WHERE u.id=?", (session["user_id"],)).fetchone()

@app.context_processor
def inject_user():
    return {"current_user": current_user()}

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            if request.path.startswith("/api/"): return jsonify(error="Please log in first."), 401
            return redirect(url_for("login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper

def seed_data():
    db=get_db()
    for name,(lat,lon) in HYDERABAD.items():
        db.execute("INSERT OR IGNORE INTO locations(name,latitude,longitude) VALUES(?,?,?)",(name,lat,lon))
    # Create a few sample accounts only once; all are ordinary demo accounts and can be replaced.
    samples=[("Mohit","mohit@example.com"),("Pavan","pavan@example.com"),("Mahesh","mahesh@example.com"),
             ("Bhavya","bhavya@example.com"),("Amrutha","amrutha@example.com"),("Shreya","shreya@example.com")]
    for name,email in samples:
        cur=db.execute("SELECT id FROM users WHERE email=?",(email,))
        if not cur.fetchone():
            cur=db.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)",(name,email,generate_password_hash("demo123")))
            uid=cur.lastrowid
            db.execute("INSERT INTO profiles(user_id,phone,college) VALUES(?,?,?)",(uid,"","Hyderabad"))
    db.commit()

with app.app_context(): seed_data()

@app.route("/")
def index():
    return render_template("index.html", locations=list(HYDERABAD.keys()))

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        name=request.form.get("name","").strip()
        email=request.form.get("email","").strip().lower()
        password=request.form.get("password","")
        if not name or not email or len(password)<6:
            flash("Enter your name, a valid email and a password with at least 6 characters.","error")
        else:
            db=get_db()
            try:
                cur=db.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)",(name,email,generate_password_hash(password)))
                db.execute("INSERT INTO profiles(user_id,phone,college) VALUES(?,?,?)",(cur.lastrowid,request.form.get("phone","").strip(),"Hyderabad"))
                db.commit(); session.clear(); session["user_id"]=cur.lastrowid
                return redirect(url_for("index"))
            except sqlite3.IntegrityError: flash("An account with this email already exists.","error")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        user=get_db().execute("SELECT * FROM users WHERE email=?",(request.form.get("email","").strip().lower(),)).fetchone()
        if user and check_password_hash(user["password_hash"],request.form.get("password","")):
            session.clear(); session["user_id"]=user["id"]
            return redirect(request.args.get("next") or url_for("index"))
        flash("Incorrect email or password.","error")
    return render_template("auth.html", mode="login")

@app.route("/logout", methods=["POST"])
def logout():
    session.clear(); return redirect(url_for("index"))

@app.get("/api/me")
@login_required
def api_me():
    u=current_user()
    return jsonify(dict(u))

@app.put("/api/profile")
@login_required
def update_profile():
    d=request.get_json(force=True); db=get_db()
    db.execute("UPDATE users SET name=? WHERE id=?",(str(d.get("name","")).strip()[:80],session["user_id"]))
    db.execute("UPDATE profiles SET phone=?,college=?,preferred_vehicle=?,driver_preference=?,co_passenger_preference=? WHERE user_id=?",
      (str(d.get("phone",""))[:40],str(d.get("college",""))[:100],d.get("preferred_vehicle","Car"),d.get("driver_preference","any"),d.get("co_passenger_preference","all"),session["user_id"]))
    db.commit(); return api_me()

@app.get("/api/locations")
def api_locations(): return jsonify(list(HYDERABAD.keys()))

@app.post("/api/distance")
def api_distance():
    d=request.get_json(force=True)
    try:
        km=distance_between(d.get("pickup",""),d.get("destination",""))
        return jsonify(distance_km=km, fare=fare_for(km), fare_message="First 5 KM Free – ₹5 per additional KM.")
    except ValueError as e: return jsonify(error=str(e)),400

@app.get("/api/rides")
@login_required
def list_rides():
    db=get_db()
    rows=db.execute("""SELECT r.*,u.name creator_name,
      (SELECT COUNT(*) FROM ride_requests q WHERE q.ride_id=r.id AND q.status IN ('pending','confirmed')) seats_taken
      FROM rides r JOIN users u ON u.id=r.creator_id WHERE r.status='open' ORDER BY r.departure_at""").fetchall()
    result=[]
    for x in rows:
        item=dict(x); item["fare"]=fare_for(x["distance_km"]); item["seats_left"]=max(0,x["capacity"]-x["seats_taken"])
        item["mine"]=x["creator_id"]==session["user_id"]
        result.append(item)
    return jsonify(result)

@app.post("/api/rides")
@login_required
def create_ride():
    d=request.get_json(force=True)
    try: km=distance_between(d.get("pickup",""),d.get("destination",""))
    except ValueError as e: return jsonify(error=str(e)),400
    vehicle=d.get("vehicle_type","Car")
    if vehicle not in ("Car","Bike"): return jsonify(error="Choose Car or Bike."),400
    departure=d.get("departure_at") or datetime.now().isoformat(timespec="minutes")
    db=get_db()
    cur=db.execute("""INSERT INTO rides(creator_id,pickup,destination,distance_km,departure_at,vehicle_type,capacity,women_only,driver_preference)
      VALUES(?,?,?,?,?,?,?,?,?)""",(session["user_id"],d["pickup"],d["destination"],km,departure,vehicle,max(1,min(6,int(d.get("capacity",4)))),int(bool(d.get("women_only"))),d.get("driver_preference","any")))
    rid=cur.lastrowid
    db.execute("INSERT INTO ride_groups(ride_id,group_name) VALUES(?,?)",(rid,(d.get("group_name") or "Hyderabad Shared Ride")[:80]))
    db.execute("INSERT INTO ride_requests(ride_id,user_id,seats,status) VALUES(?,?,1,'confirmed')",(rid,session["user_id"]))
    db.commit()
    return jsonify(id=rid,distance_km=km,fare=fare_for(km),message="Ride group created."),201

@app.post("/api/rides/<int:ride_id>/request")
@login_required
def request_ride(ride_id):
    d=request.get_json(silent=True) or {}; seats=max(1,min(4,int(d.get("seats",1))))
    db=get_db(); ride=db.execute("SELECT * FROM rides WHERE id=? AND status='open'",(ride_id,)).fetchone()
    if not ride: return jsonify(error="Ride not found."),404
    if ride["creator_id"]==session["user_id"]: return jsonify(error="You created this ride."),400
    taken=db.execute("SELECT COALESCE(SUM(seats),0) n FROM ride_requests WHERE ride_id=? AND status IN ('pending','confirmed')",(ride_id,)).fetchone()["n"]
    if taken+seats>ride["capacity"]: return jsonify(error="Not enough seats available."),409
    try: db.execute("INSERT INTO ride_requests(ride_id,user_id,seats,status) VALUES(?,?,?,'pending')",(ride_id,session["user_id"],seats))
    except sqlite3.IntegrityError: return jsonify(error="You already requested this ride."),409
    db.commit(); return jsonify(message="Ride request sent.")

@app.get("/api/my-requests")
@login_required
def my_requests():
    rows=get_db().execute("""SELECT q.*,r.pickup,r.destination,r.departure_at,r.vehicle_type,r.distance_km,u.name creator_name
      FROM ride_requests q JOIN rides r ON r.id=q.ride_id JOIN users u ON u.id=r.creator_id WHERE q.user_id=? ORDER BY q.id DESC""",(session["user_id"],)).fetchall()
    return jsonify([dict(x, fare=fare_for(x["distance_km"])) for x in rows])

@app.post("/api/bookings")
@login_required
def create_booking():
    d=request.get_json(force=True); rid=int(d.get("ride_id",0)); db=get_db()
    ride=db.execute("SELECT * FROM rides WHERE id=?",(rid,)).fetchone()
    if not ride: return jsonify(error="Ride not found."),404
    req=db.execute("SELECT * FROM ride_requests WHERE ride_id=? AND user_id=?",(rid,session["user_id"])).fetchone()
    if not req: return jsonify(error="Request to join this ride first."),400
    pin=f"{secrets.randbelow(10000):04d}"; fare=fare_for(ride["distance_km"])
    cur=db.execute("INSERT INTO booking_details(ride_id,user_id,fare,pin,share_trip) VALUES(?,?,?,?,?)",(rid,session["user_id"],fare,pin,int(bool(d.get("share_trip")))))
    db.execute("UPDATE ride_requests SET status='confirmed' WHERE id=?",(req["id"],)); db.commit()
    return jsonify(id=cur.lastrowid,ride_id=rid,fare=fare,pin=pin,status="Driver assigned",pickup=ride["pickup"],destination=ride["destination"],distance_km=ride["distance_km"]),201

@app.get("/api/bookings")
@login_required
def bookings():
    rows=get_db().execute("""SELECT b.*,r.pickup,r.destination,r.vehicle_type,r.distance_km FROM booking_details b JOIN rides r ON r.id=b.ride_id WHERE b.user_id=? ORDER BY b.id DESC""",(session["user_id"],)).fetchall()
    return jsonify([dict(x) for x in rows])

@app.patch("/api/bookings/<int:booking_id>/status")
@login_required
def booking_status(booking_id):
    stages=["Driver assigned","Arriving at pickup","Picked up","On the way","Dropped off"]
    db=get_db(); b=db.execute("SELECT * FROM booking_details WHERE id=? AND user_id=?",(booking_id,session["user_id"])).fetchone()
    if not b:return jsonify(error="Booking not found."),404
    nxt=stages[min(stages.index(b["status"])+1,len(stages)-1)]
    db.execute("UPDATE booking_details SET status=? WHERE id=?",(nxt,booking_id)); db.commit()
    return jsonify(status=nxt)

@app.get("/api/contacts")
@login_required
def contacts():
    return jsonify([dict(x) for x in get_db().execute("SELECT * FROM trusted_contacts WHERE user_id=?",(session["user_id"],)).fetchall()])

@app.post("/api/contacts")
@login_required
def add_contact():
    c=(request.get_json(force=True).get("contact") or "").strip()
    if not c:return jsonify(error="Enter a contact name and number."),400
    db=get_db(); db.execute("INSERT INTO trusted_contacts(user_id,contact) VALUES(?,?)",(session["user_id"],c[:100])); db.commit()
    return jsonify(message="Trusted contact added."),201

@app.delete("/api/contacts/<int:contact_id>")
@login_required
def delete_contact(contact_id):
    db=get_db(); db.execute("DELETE FROM trusted_contacts WHERE id=? AND user_id=?",(contact_id,session["user_id"])); db.commit()
    return jsonify(message="Contact removed.")

@app.post("/api/incidents")
@login_required
def report_incident():
    d=request.get_json(force=True); desc=str(d.get("description","")).strip()
    if not desc:return jsonify(error="Please describe the incident."),400
    db=get_db(); cur=db.execute("INSERT INTO incidents(user_id,incident_type,description) VALUES(?,?,?)",(session["user_id"],d.get("type","Other"),desc[:1000])); db.commit()
    return jsonify(message="Report submitted successfully.",id=cur.lastrowid),201

@app.post("/api/pin/verify")
@login_required
def verify_pin():
    d=request.get_json(force=True); pin=d.get("pin","")
    ok=get_db().execute("SELECT 1 FROM booking_details WHERE user_id=? AND pin=?",(session["user_id"],str(pin))).fetchone()
    return jsonify(valid=bool(ok))

@app.post("/api/sos")
@login_required
def sos():
    return jsonify(simulated=True,message="Demo only. No emergency service or contact was notified.")

@app.get("/health")
def health(): return jsonify(status="ok",app="SyncRide")

if __name__=="__main__":
    app.run(debug=True)
