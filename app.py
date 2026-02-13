from flask import Flask, render_template, request, jsonify, redirect, url_for, session
import mysql.connector
from mysql.connector import Error
from functools import wraps
from config import Config
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config.from_object(Config)
# REQUIRED for sessions to work!
app.secret_key = app.config['SECRET_KEY']
# --- Database Configuration ---


def get_db_connection():
    """Establishes a connection to the MySQL database."""
    try:
        connection = mysql.connector.connect(
            host=app.config['DB_HOST'],
            user=app.config['DB_USER'],
            password=app.config['DB_PASSWORD'],
            database=app.config['DB_NAME']
        )
        return connection
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Handles user registration."""
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        # HASH THE PASSWORD
        password = generate_password_hash(request.form['password']) 
        
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor()
            # Check if email exists
            cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            if cursor.fetchone():
                return "Email already registered."
            
            try:
                sql = "INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)"
                cursor.execute(sql, (username, email, password))
                connection.commit()
                connection.close()
                return redirect(url_for('index'))
            except Error as e:
                print(f"Error: {e}")
                return "Registration failed. Email might already exist."
        
    return render_template('register.html')
# --- Routes ---
@app.route('/')
def index():
    """Renders the homepage."""
    return render_template('index.html')

@app.route('/tournaments')
def tournaments_page():
    """Renders the tournaments page."""
    return "Tournament Listing Page (Coming Soon)"

@app.route('/api/tournaments', methods=['GET'])
def get_tournaments():
    """API endpoint to fetch all tournaments for the frontend."""
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM tournaments")
        tournaments = cursor.fetchall()
        cursor.close()
        connection.close()
        return jsonify(tournaments)
    else:
        return jsonify({"error": "Database connection failed"}), 500


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handles user login and sets the session."""
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password'] # The raw password from form
        
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
            user = cursor.fetchone()
            cursor.close()
            connection.close()
            
            # CHECK THE HASH
            if user and check_password_hash(user['password_hash'], password):
                session['user_id'] = user['id']
                session['username'] = user['username']
                return redirect(url_for('index'))
            else:
                return "Invalid email or password."
     
    return render_template('login.html')

@app.route('/logout')
def logout():
    """Logs the user out by clearing the session."""
    session.clear()
    return redirect(url_for('index'))

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


@app.route('/dashboard')
@login_required
def dashboard():
    """Renders the user dashboard."""
    return render_template('dashboard.html')

# ... (existing imports)

@app.route('/create-team', methods=['GET', 'POST'])
@login_required
def create_team():
    """Handles creating a new Free Fire team."""
    if request.method == 'POST':
        team_name = request.form['team_name']
        captain_id = session['user_id']
        game = 'FreeFire' # Hardcoded to Free Fire for this update
        
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor()
            try:
                sql = "INSERT INTO teams (team_name, captain_id, game_preference) VALUES (%s, %s, %s)"
                cursor.execute(sql, (team_name, captain_id, game))
                connection.commit()
                cursor.close()
                connection.close()
                return redirect(url_for('dashboard'))
            except Error as e:
                print(f"Error: {e}")
                return "Failed to create team. Team name might be taken."
                
    return render_template('create_team.html')

@app.route('/teams')
def teams_list():
    """Lists all registered teams."""
    connection = get_db_connection()
    teams = []
    if connection:
        cursor = connection.cursor(dictionary=True)
        # JOIN to get the username of the captain from the users table
        query = """
            SELECT t.team_name, t.game_preference, u.username 
            FROM teams t
            JOIN users u ON t.captain_id = u.id
        """
        cursor.execute(query)
        teams = cursor.fetchall()
        cursor.close()
        connection.close()
    
    return render_template('teams.html', teams=teams)

@app.route('/tournament/<int:tournament_id>')
def tournament_details(tournament_id):
    """Displays details for a specific tournament."""
    connection = get_db_connection()
    tournament = None
    registered_teams = []
    
    if connection:
        cursor = connection.cursor(dictionary=True)
        
        # Fetch tournament details
        cursor.execute("SELECT * FROM tournaments WHERE id = %s", (tournament_id,))
        tournament = cursor.fetchone()
        
        # Fetch registered teams (requires a bridge table in real app, 
        # for now, placeholder)
        if tournament:
            cursor.execute("""
                SELECT t.team_name FROM teams t
                JOIN tournament_registrations tr ON t.id = tr.team_id
                WHERE tr.tournament_id = %s
            """, (tournament_id,))
            registered_teams = cursor.fetchall()
            
        cursor.close()
        connection.close()
        
    if not tournament:
        return "Tournament not found", 404
        
    return render_template('tournament.html', tournament=tournament, registered_teams=registered_teams)

@app.route('/register-team/<int:tournament_id>', methods=['GET', 'POST'])
@login_required
def register_team_for_tournament(tournament_id):
    """Handles team registration for a tournament."""
    user_id = session['user_id']
    connection = get_db_connection()
    
    # 1. Fetch user's teams to show in a dropdown
    cursor = connection.cursor(dictionary=True)
    cursor.execute("SELECT id, team_name FROM teams WHERE captain_id = %s", (user_id,))
    user_teams = cursor.fetchall()
    
    if request.method == 'POST':
        team_id = request.form['team_id']
        
        try:
            # 2. Register team
            cursor.execute(
                "INSERT INTO tournament_registrations (tournament_id, team_id) VALUES (%s, %s)",
                (tournament_id, team_id)
            )
            connection.commit()
            cursor.close()
            connection.close()
            return redirect(url_for('tournament_details', tournament_id=tournament_id))
        except Error as e:
            print(f"Error: {e}")
            return "Registration failed. Team might already be registered."
            
    cursor.close()
    connection.close()
    return render_template('register_team_form.html', tournament_id=tournament_id, teams=user_teams)

@app.route('/tournaments')
def tournaments():
    """Fetches all tournaments from the database and displays them."""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    
    # Select all tournaments, ordered by start date
    cursor.execute("SELECT * FROM tournaments ORDER BY start_date ASC")
    all_tournaments = cursor.fetchall()
    
    cursor.close()
    connection.close()
    
    return render_template('tournaments.html', tournaments=all_tournaments)

if __name__ == '__main__':
    # Run the application 
    app.run(host='0.0.0.0', port=5000, debug=True)