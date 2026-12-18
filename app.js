const $ = (s,root=document)=>root.querySelector(s);
const api = async (url, options={}) => {
  const res=await fetch(url,{headers:{"Content-Type":"application/json",...(options.headers||{})},...options});
  const data=await res.json().catch(()=>({}));
  if(!res.ok) throw new Error(data.error||"Something went wrong.");
  return data;
};
const esc = s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const money = n=>Number(n)<=0?"FREE":`₹${Number(n).toFixed(0)}`;
const locs=window.SYNKRIDE?.locations||[];
let state={page:"dashboard",selectedRide:null,booking:null,rideStatus:0};
function appRoot(){return $("#app-view")}
function shell(title,sub,body){appRoot().innerHTML=`<div class="page-head"><p class="eyebrow">SYNKRIDE · HYDERABAD</p><h2>${title}</h2><p class="muted">${sub||""}</p></div>${body}`}
function locationOptions(selected=""){return locs.map(l=>`<option ${l===selected?"selected":""}>${esc(l)}</option>`).join("")}
function showApp(page){
  if(!window.SYNKRIDE?.loggedIn){location.href="/login";return}
  state.page=page; document.querySelector("#app-shell")?.scrollIntoView({behavior:"smooth"});
  const views={dashboard:dashboard,find:findRides,group:findRides,preferences:preferences,booking:booking,track:track,safety:safety,profile:profile};
  (views[page]||dashboard)();
}
async function dashboard(){
 const me=await api("/api/me");
 shell(`Welcome, ${esc(me.name)}!`,"Where are you headed today?",`
 <div class="panel"><h3>Find your next shared ride</h3><div class="form-grid">
 <label class="field">Pickup<select id="pickup">${locationOptions("HITEC City Metro Station")}</select></label>
 <label class="field">Destination<select id="destination">${locationOptions("Gachibowli")}</select></label>
 <label class="field">Vehicle<select id="vehicle"><option>Car</option><option>Bike</option></select></label>
 <label class="field">Departure<input id="departure" type="datetime-local"></label></div>
 <div id="distance-preview" class="notice">First 5 KM Free – ₹5 per additional KM.</div><div class="actions"><button class="btn primary" id="estimate">Calculate distance & fare</button><button class="btn ghost" id="create-ride">Create ride group</button><button class="btn ghost" onclick="showApp('find')">Find a Pool</button></div></div>
 <div class="panel-grid"><div class="panel"><h3>Community ride sharing</h3><p class="muted">Join riders heading towards your destination. Choose a car or bike and request a seat.</p></div><div class="panel"><h3>Safety status</h3><p class="success">✓ Account session active</p><p class="muted">Use the Safety Centre to manage trusted contacts and reports.</p></div></div>`);
 $("#estimate").onclick=estimateFare; $("#create-ride").onclick=createRide;
}
async function estimateFare(){
 try{const d=await api("/api/distance",{method:"POST",body:JSON.stringify({pickup:$("#pickup").value,destination:$("#destination").value})});$("#distance-preview").innerHTML=`Distance: <b>${d.distance_km} KM</b> · Fare: <b>${money(d.fare)}</b><br>First 5 KM Free – ₹5 per additional KM.`;state.estimate=d;}
 catch(e){alert(e.message)}
}
async function createRide(){
 try{const d=await api("/api/rides",{method:"POST",body:JSON.stringify({pickup:$("#pickup").value,destination:$("#destination").value,vehicle_type:$("#vehicle").value,departure_at:$("#departure").value,capacity:4})});alert(`Ride group created. ${d.distance_km} KM · ${money(d.fare)}`);findRides();}
 catch(e){alert(e.message)}
}
async function findRides(){
 const rides=await api("/api/rides");
 shell("Find a Pool","Browse community rides in Hyderabad.",`<div class="notice">First 5 KM Free – ₹5 per additional KM.</div><div class="actions"><button class="btn primary" onclick="showApp('dashboard')">Create a ride</button><button class="btn ghost" onclick="showApp('group')">Refresh groups</button></div><div id="rides-list">${rides.length?rides.map(r=>`<article class="ride-card"><div><span class="pill">${esc(r.vehicle_type)}</span><h3>${esc(r.pickup)} → ${esc(r.destination)}</h3><p>${r.distance_km} KM · ${esc(r.creator_name)} · ${esc(r.departure_at||"Flexible departure")}</p><p>${r.seats_left} seats available · Fare ${money(r.fare)}</p></div><button class="btn primary" onclick="requestRide(${r.id})" ${r.seats_left<1?"disabled":""}>Request to join</button></article>`).join(""):`<div class="empty">No open rides yet. Create the first Hyderabad ride group.</div>`}</div>`);
}
async function requestRide(id){try{const d=await api(`/api/rides/${id}/request`,{method:"POST",body:JSON.stringify({seats:1})});state.selectedRide=id;alert(d.message);booking();}catch(e){alert(e.message)}}
function preferences(){
 shell("Ride Preferences","Choose your preferred vehicle, driver and co-passenger settings.",`<div class="panel"><label class="field">Preferred vehicle<select id="pref-vehicle"><option>Car</option><option>Bike</option></select></label><label class="field">Driver preference<select id="pref-driver"><option value="any">Any verified driver</option><option value="female">Female driver preferred</option><option value="male">Male driver preferred</option></select></label><label class="field">Co-passenger preference<select id="pref-co"><option value="all">Everyone</option><option value="women">Women-only groups</option></select></label><button class="btn primary" id="save-prefs">Save preferences</button></div>`);
 api("/api/me").then(me=>{$("#pref-vehicle").value=me.preferred_vehicle||"Car";$("#pref-driver").value=me.driver_preference||"any";$("#pref-co").value=me.co_passenger_preference||"all";});
 $("#save-prefs").onclick=async()=>{try{const me=await api("/api/me");await api("/api/profile",{method:"PUT",body:JSON.stringify({...me,preferred_vehicle:$("#pref-vehicle").value,driver_preference:$("#pref-driver").value,co_passenger_preference:$("#pref-co").value})});alert("Preferences saved.");}catch(e){alert(e.message)}};
}
async function booking(){
 const req=await api("/api/my-requests");const active=req.find(x=>x.status==="pending"||x.status==="confirmed");
 if(!active){shell("Booking Confirmation","Request to join a ride before confirming.",`<div class="empty">No ride request found. <button class="btn primary" onclick="showApp('find')">Find a Pool</button></div>`);return}
 state.selectedRide=active.ride_id;
 shell("Booking Confirmation","Review your ride before confirming.",`<div class="panel"><div class="stats"><div class="stat">Pickup<b>${esc(active.pickup)}</b></div><div class="stat">Destination<b>${esc(active.destination)}</b></div><div class="stat">Distance<b>${active.distance_km} KM</b></div><div class="stat">Your fare<b>${money(active.fare)}</b></div></div><p class="notice">First 5 KM Free – ₹5 per additional KM.</p><label><input type="checkbox" id="share-trip" checked> Share trip with trusted contact</label><div class="actions"><button class="btn primary" id="confirm-booking">Confirm Booking</button></div></div>`);
 $("#confirm-booking").onclick=async()=>{try{const b=await api("/api/bookings",{method:"POST",body:JSON.stringify({ride_id:active.ride_id,share_trip:$("#share-trip").checked})});state.booking=b;alert(`Booking confirmed. Your ride PIN is ${b.pin}.`);track();}catch(e){alert(e.message)}};
}
async function track(){
 const list=await api("/api/bookings");
 const b=state.booking||list[0];
 if(!b){shell("Live Ride","Ride status and trip details.",`<div class="empty">No confirmed booking yet. <button class="btn primary" onclick="showApp('find')">Find a Pool</button></div>`);return}
 const stages=["Driver assigned","Arriving at pickup","Picked up","On the way","Dropped off"];
 shell("Live Ride","Status updates are demonstration workflow steps, not live GPS.",`<div class="panel"><div class="stats"><div class="stat">Ride PIN<b>${esc(b.pin)}</b></div><div class="stat">Fare<b>${money(b.fare)}</b></div><div class="stat">Status<b>${esc(b.status)}</b></div></div><p>${esc(b.pickup)} → ${esc(b.destination)}</p><div class="notice">This project does not provide live GPS or emergency dispatch.</div><div class="actions"><button class="btn primary" id="advance-status">Advance ride status</button><button class="btn ghost" onclick="showApp('safety')">Safety Centre</button><button class="btn danger" onclick="sendSOS()">SOS demo</button></div></div>`);
 $("#advance-status").onclick=async()=>{try{const d=await api(`/api/bookings/${b.id}/status`,{method:"PATCH",body:"{}"});state.booking={...b,status:d.status};track();}catch(e){alert(e.message)}};
}
async function safety(){
 const contacts=await api("/api/contacts");
 shell("Safety Centre","Tools to stay safe before, during and after a ride.",`<div class="panel-grid"><div class="panel"><h3>Trusted contacts</h3><div id="contact-list">${contacts.map(c=>`<p>${esc(c.contact)} <button class="btn ghost small" onclick="removeContact(${c.id})">Remove</button></p>`).join("")}</div><div class="actions"><input id="new-contact" placeholder="Name and phone"><button class="btn primary" id="add-contact">Add contact</button></div></div><div class="panel"><h3>Ride PIN verification</h3><input id="ride-pin" maxlength="4" placeholder="4-digit PIN"><button class="btn primary" id="verify-pin">Verify PIN</button><p class="muted">Use the PIN shown on your confirmed booking.</p></div><div class="panel"><h3>Report an incident</h3><select id="incident-type"><option>Unsafe driving</option><option>Harassment</option><option>Wrong route</option><option>Other</option></select><textarea id="incident-desc" rows="3" placeholder="Describe what happened"></textarea><button class="btn primary" id="submit-report">Submit report</button></div><div class="panel"><h3>Emergency SOS</h3><p class="muted">Demo only. No emergency service or contact is notified.</p><button class="btn danger" onclick="sendSOS()">Trigger SOS demo</button></div></div>`);
 $("#add-contact").onclick=async()=>{try{await api("/api/contacts",{method:"POST",body:JSON.stringify({contact:$("#new-contact").value})});safety();}catch(e){alert(e.message)}};
 $("#verify-pin").onclick=async()=>{try{const d=await api("/api/pin/verify",{method:"POST",body:JSON.stringify({pin:$("#ride-pin").value})});alert(d.valid?"PIN matches.":"PIN does not match.");}catch(e){alert(e.message)}};
 $("#submit-report").onclick=async()=>{try{const d=await api("/api/incidents",{method:"POST",body:JSON.stringify({type:$("#incident-type").value,description:$("#incident-desc").value})});alert(d.message);safety();}catch(e){alert(e.message)}};
}
async function removeContact(id){try{await api(`/api/contacts/${id}`,{method:"DELETE"});safety()}catch(e){alert(e.message)}}
async function sendSOS(){try{const d=await api("/api/sos",{method:"POST",body:"{}"});alert(d.message)}catch(e){alert(e.message)}}
async function profile(){
 const me=await api("/api/me"),books=await api("/api/bookings");
 shell("Profile and Ride History","Your account information and confirmed rides.",`<div class="panel"><div class="form-grid"><label class="field">Name<input id="profile-name" value="${esc(me.name)}"></label><label class="field">Email<input value="${esc(me.email)}" disabled></label><label class="field">Phone<input id="profile-phone" value="${esc(me.phone||"")}"></label><label class="field">College / community<input id="profile-college" value="${esc(me.college||"")}"></label></div><button class="btn primary" id="save-profile">Save profile</button></div><div class="panel"><h3>Ride history</h3>${books.length?books.map(b=>`<p>${esc(b.pickup)} → ${esc(b.destination)} · ${money(b.fare)} · ${esc(b.status)}</p>`).join(""):`<p class="muted">No bookings yet.</p>`}</div>`);
 $("#save-profile").onclick=async()=>{try{await api("/api/profile",{method:"PUT",body:JSON.stringify({...me,name:$("#profile-name").value,phone:$("#profile-phone").value,college:$("#profile-college").value})});alert("Profile saved.");profile();}catch(e){alert(e.message)}};
}
if(window.SYNKRIDE?.loggedIn){dashboard();}
