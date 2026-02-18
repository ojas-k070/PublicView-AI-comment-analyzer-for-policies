from flask import Flask, render_template, request, redirect, url_for, session
from pymongo import MongoClient
from bson.objectid import ObjectId
from werkzeug.security import check_password_hash, generate_password_hash

# Import your detection logic from scam.py
try:
    from scam import detect_scam_counts
except ImportError:
    print("Error: scam.py not found! Ensure scam.py is in the same folder as App.py.")

app = Flask(__name__, template_folder='templates')
app.secret_key = 'supersecretkey'

# --- Configuration ---
ADMIN_EMAIL = "ojaskulkarni1730@gmail.com"
ADMIN_PASSWORD = "pass123"
SCAM_KEYWORDS = [
    "win", "winner", "prize", "congratulations", "click", "urgent", "lottery",
    "transfer", "bank", "limited", "offer", "free", "claim", "password", "verified"
]

# --- MongoDB connection ---
client = MongoClient("mongodb://127.0.0.1:27017/")
db = client["sih_project"]
users_col = db["Users"]
policies_col = db["Policies"]

# --- Admin Setup ---
admin_exists = users_col.find_one({"email": ADMIN_EMAIL})
if not admin_exists:
    users_col.insert_one({
        "name": "Admin",
        "email": ADMIN_EMAIL,
        "password_hash": generate_password_hash(ADMIN_PASSWORD),
        "role": "admin"
    })

# --- Routes ---

@app.route('/')
def home():
    return render_template('home.htm')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = f"{request.form.get('first_name')} {request.form.get('last_name')}".strip()
        email = request.form.get('email').lower().strip()
        password = request.form.get('password')
        
        if users_col.find_one({"email": email}):
            return render_template('register.htm', error="Email already registered.")

        users_col.insert_one({
            "name": name,
            "email": email,
            "password_hash": generate_password_hash(password),
            "role": 'public'
        })
        return redirect(url_for('login'))
    return render_template('register.htm')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email').lower().strip()
        password = request.form.get('password')
        user = users_col.find_one({"email": email})
        
        if user:
            # Match admin credentials
            if email == ADMIN_EMAIL and password == ADMIN_PASSWORD:
                session.update({'user_id': str(user['_id']), 'user_role': 'admin', 'user_name': user['name']})
                return redirect(url_for('admin_dashboard'))
            
            # Match regular user hashed password
            if check_password_hash(user['password_hash'], password):
                session.update({'user_id': str(user['_id']), 'user_role': 'public', 'user_name': user['name']})
                return redirect(url_for('user_dashboard'))
                
        return render_template('login.htm', error='Invalid credentials.')
    return render_template('login.htm')

@app.route('/user_dashboard')
def user_dashboard():
    if 'user_id' in session:
        schemes = list(policies_col.find())
        return render_template('user_dashboard.htm', name=session['user_name'], schemes=schemes)
    return redirect(url_for('login'))

@app.route('/admin_dashboard')
def admin_dashboard():
    if session.get('user_role') == 'admin':
        schemes = list(policies_col.find())
        
        total_alerts = 0
        total_feedback = 0
        
        for s in schemes:
            if 'comments' in s:
                # Count alerts
                total_alerts += sum(1 for c in s['comments'] if "Alert" in c.get('sentiment', ''))
                # Count total comments
                total_feedback += len(s['comments'])

        return render_template('admin_dashboard.htm', 
                               name=session['user_name'], 
                               schemes=schemes,
                               total_alerts=total_alerts,
                               total_feedback=total_feedback) # Send this new variable
    return redirect(url_for('login'))

@app.route('/add_comment', methods=['POST'])
def add_comment():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    scheme_id = request.form.get('scheme_id')
    comment_text = request.form.get('comment')

    if not scheme_id or not comment_text:
        return redirect(url_for('user_dashboard'))

    # Background Analysis using scam.py
    df_details, _ = detect_scam_counts([comment_text], SCAM_KEYWORDS)
    
    total_scam_words = df_details.iloc[0]['Total']
    scam_status = " Alert" if total_scam_words > 0 else " Safe"
    policy_review = df_details.iloc[0]['Review']

    new_comment = {
        "author": session['user_name'],
        "text": comment_text,
        "sentiment": scam_status, 
        "policy_review": policy_review 
    }

    policies_col.update_one(
        {"_id": ObjectId(scheme_id)},
        {"$push": {"comments": new_comment}}
    )
    return redirect(url_for('user_dashboard'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)