import os
import re
import logging
import shutil
import tempfile

from flask import Flask, request, jsonify, render_template, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from PIL import Image
import mysql.connector
from mysql.connector import Error

# Optional: OCR support. On serverless platforms (Vercel) the tesseract
# binary is usually not installed, so we degrade gracefully instead of
# crashing the whole app.
try:
    import pytesseract
    _tess_path = os.environ.get('TESSERACT_CMD') or shutil.which('tesseract')
    if _tess_path:
        pytesseract.pytesseract.tesseract_cmd = _tess_path
        OCR_AVAILABLE = True
    else:
        OCR_AVAILABLE = False
except ImportError:
    OCR_AVAILABLE = False

logging.basicConfig(level=logging.DEBUG)

# --------------------------------------------------------------------------
# Database configuration (env-driven so the same code works locally with
# XAMPP/MySQL and in production with a hosted MySQL, e.g. PlanetScale,
# Railway, Aiven, etc.)
# --------------------------------------------------------------------------
DB_CONFIG = {
    'host': os.environ.get('DB_HOST', 'localhost'),
    'port': int(os.environ.get('DB_PORT', 3306)),
    'database': os.environ.get('DB_NAME', 'blood_donation'),
    'user': os.environ.get('DB_USER', 'root'),
    'password': os.environ.get('DB_PASSWORD', ''),
}
# Some hosted MySQL providers (PlanetScale, Aiven, TiDB Cloud) require TLS.
if os.environ.get('DB_SSL', 'false').lower() == 'true':
    DB_CONFIG['ssl_disabled'] = False


def create_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except Error as e:
        print(f"Database connection error: {e}")
        return None


def create_user(username, email, password):
    conn = create_connection()
    if not conn:
        return False
    cursor = None
    try:
        cursor = conn.cursor()

        clean_email = email.strip().lower()
        clean_password = password.strip()

        hashed_pw = generate_password_hash(clean_password, method='pbkdf2:sha256')

        query = """
        INSERT INTO users (username, email, password_hash)
        VALUES (%s, %s, %s)
        """
        cursor.execute(query, (username.strip(), clean_email, hashed_pw))
        conn.commit()
        print(f"User created: {clean_email}")
        return True
    except Error as e:
        print(f"Error creating user: {e}")
        return False
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def get_user_by_email(email):
    conn = create_connection()
    if not conn:
        return None
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        clean_email = email.strip().lower()
        query = "SELECT * FROM users WHERE email = %s"
        cursor.execute(query, (clean_email,))
        user = cursor.fetchone()
        print(f"User lookup: {clean_email} -> {'Found' if user else 'Not found'}")
        return user
    except Error as e:
        print(f"Error fetching user: {e}")
        return None
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def store_contact_message(name, address, phone, email, message):
    conn = create_connection()
    if not conn:
        return False
    cursor = None
    try:
        cursor = conn.cursor()
        query = """
        INSERT INTO contact_messages (name, address, phone, email, message)
        VALUES (%s, %s, %s, %s, %s)
        """
        cursor.execute(query, (name, address, phone, email, message))
        conn.commit()
        print("Message stored successfully")
        return True
    except Error as e:
        print(f"Database error: {e}")
        return False
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# --------------------------------------------------------------------------
# Flask app
# --------------------------------------------------------------------------
app = Flask(__name__, template_folder='templates', static_folder='static')

# IMPORTANT: a stable secret key must be provided via env var in production.
# Random keys break sessions on every restart / serverless cold start.
app.secret_key = os.environ.get('SECRET_KEY') or os.urandom(24)

# Vercel's filesystem is read-only except for /tmp, and nothing written
# there persists between invocations. Use /tmp automatically when running
# on Vercel, otherwise use a local uploads/ folder for normal hosting.
if os.environ.get('VERCEL'):
    UPLOAD_FOLDER = os.path.join(tempfile.gettempdir(), 'uploads')
else:
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# --------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload_file():
    if 'bloodTestFile' not in request.files:
        return jsonify({'error': 'No file part'}), 400

    file = request.files['bloodTestFile']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'Unsupported file type'}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)

    results = extract_blood_test_data(filepath)
    if results:
        return jsonify({
            'message': 'File successfully uploaded and analyzed',
            **results
        }), 200
    else:
        return jsonify({'error': 'Failed to process the file'}), 500


def extract_blood_test_data(image_path):
    if not OCR_AVAILABLE:
        return {
            'hemoglobin': "Data not found",
            'wbc': "Data not found",
            'rbc': "Data not found",
            'recommendations': {},
            'note': "OCR engine is not available on this server. Install tesseract-ocr, "
                    "or set TESSERACT_CMD to enable automatic report analysis."
        }
    try:
        img = Image.open(image_path)
        extracted_text = pytesseract.image_to_string(img, lang='eng')

        cleaned_text = (
            extracted_text.replace("VBC", "WBC")
            .replace("RDC", "RBC")
            .replace(" ", "")
            .replace("\n", "")
            .lower()
        )

        patterns = {
            'hemoglobin': r'(hemoglobin|hb)[:\-](\d+\.?\d*)',
            'wbc': r'(wbc|whitebloodcells)[:\-](\d+\.?\d*)',
            'rbc': r'(rbc|redbloodcells)[:\-](\d+\.?\d*)'
        }

        results = {}
        for key, pattern in patterns.items():
            match = re.search(pattern, cleaned_text, re.IGNORECASE)
            if match:
                value = match.group(2)
                units = {
                    'hemoglobin': 'g/dL',
                    'wbc': 'cells/cumm',
                    'rbc': 'million/cumm'
                }
                results[key] = f"{value} {units[key]}"
            else:
                results[key] = "Data not found"

        results['recommendations'] = generate_recommendations(
            results['hemoglobin'], results['wbc'], results['rbc']
        )
        return results

    except Exception as e:
        print(f"OCR/Extraction Error: {str(e)}")
        return {'hemoglobin': "Data not found", 'wbc': "Data not found", 'rbc': "Data not found", 'recommendations': {}}


def generate_recommendations(hemoglobin, wbc, rbc):
    """
    Generates personalized diet and exercise recommendations based on blood test results.
    Uses standard medical reference ranges:
    - Hemoglobin (Hb): Men 13.5-17.5 g/dL | Women 12.0-15.5 g/dL
    - WBC: 4,000-11,000 cells/uL
    - RBC: Men 4.7-6.1 million/uL | Women 4.2-5.4 million/uL
    """
    recommendations = {}

    if hemoglobin != "Data not found":
        try:
            hb_value = float(hemoglobin.split()[0])
            hb_unit = hemoglobin.split()[1]

            if hb_unit not in ["g/dL", "g/dl"]:
                recommendations['hemoglobin'] = "Unsupported unit. Use g/dL."
                raise ValueError("Invalid hemoglobin unit")

            if hb_value < 13.5:
                recommendations['hemoglobin'] = {
                    'diet': [
                        "Iron-rich foods: Spinach, lentils, red meat, tofu, fortified cereals",
                        "Vitamin C boosters: Oranges, bell peppers, strawberries (enhances iron absorption)",
                        "Avoid iron blockers: Tea/coffee with meals"
                    ],
                    'exercise': [
                        "Light cardio: 30-min brisk walking, swimming",
                        "Avoid high-altitude workouts"
                    ],
                    'warning': "Consult a doctor if fatigue persists."
                }
            elif hb_value > 16.0:
                recommendations['hemoglobin'] = {
                    'diet': [
                        "Hydration focus: 8-10 glasses of water daily",
                        "Limit iron-rich foods",
                        "Antioxidant-rich foods: Berries, nuts, dark chocolate"
                    ],
                    'exercise': [
                        "Moderate cardio 3-4x/week",
                        "Stay hydrated during workouts"
                    ],
                    'warning': "Elevated hemoglobin. Consult a doctor if symptoms occur."
                }
            else:
                recommendations['hemoglobin'] = {
                    'status': "Normal range",
                    'advice': "Maintain a balanced, iron-rich diet."
                }
        except (ValueError, IndexError) as e:
            recommendations['hemoglobin'] = f"Analysis error: {str(e)}"

    if wbc != "Data not found":
        try:
            wbc_value = float(wbc.split()[0])

            if wbc_value < 4000:
                recommendations['wbc'] = {
                    'diet': [
                        "Immune-boosting foods: Citrus fruits, garlic, ginger",
                        "Protein-rich foods: Eggs, lean meat, legumes"
                    ],
                    'exercise': [
                        "Light to moderate activity, avoid overexertion"
                    ],
                    'warning': "Low WBC count. Consult a doctor, especially if you feel unwell."
                }
            elif wbc_value > 11000:
                recommendations['wbc'] = {
                    'diet': [
                        "Anti-inflammatory foods: Leafy greens, turmeric, berries",
                        "Stay hydrated"
                    ],
                    'exercise': [
                        "Rest and avoid strenuous exercise"
                    ],
                    'warning': "Elevated WBC count may indicate infection or inflammation. Consult a doctor."
                }
            else:
                recommendations['wbc'] = {
                    'status': "Normal range",
                    'advice': "Maintain a balanced diet and regular exercise."
                }
        except (ValueError, IndexError) as e:
            recommendations['wbc'] = f"Analysis error: {str(e)}"

    if rbc != "Data not found":
        try:
            rbc_value = float(rbc.split()[0])

            if rbc_value < 4.5:
                recommendations['rbc'] = {
                    'diet': [
                        "B12 sources: Eggs, salmon, nutritional yeast",
                        "Folate-rich foods: Asparagus, avocado, fortified grains"
                    ],
                    'exercise': [
                        "Moderate cycling 3x/week",
                        "Breathing exercises for oxygenation"
                    ],
                    'warning': "Possible anemia. Check iron/B12 levels."
                }
            elif rbc_value > 5.5:
                recommendations['rbc'] = {
                    'diet': [
                        "Stay hydrated: 2-3L water daily",
                        "Limit iron supplements"
                    ],
                    'activity': [
                        "Low-impact workouts: Swimming, elliptical",
                        "Avoid blood-thickening: Saunas, dehydration"
                    ],
                    'warning': "May indicate polycythemia. Doctor consultation needed."
                }
            else:
                recommendations['rbc'] = {
                    'status': "Normal range",
                    'advice': "Maintain iron-rich diet with vitamin C pairing."
                }
        except (ValueError, IndexError) as e:
            recommendations['rbc'] = f"Analysis error: {str(e)}"

    return recommendations


# --------------------------- Authentication Routes ---------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').strip()

        app.logger.debug(f"Login attempt for {email}")

        user = get_user_by_email(email)

        if not user:
            return "Invalid credentials", 401

        password_valid = check_password_hash(user['password_hash'], password)

        if password_valid:
            session['user'] = user['email']
            return redirect(url_for('index'))

        return "Invalid credentials", 401

    return render_template('login.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').strip()
        username = request.form.get('username', '').strip()

        if not all([email, password, username]):
            return "All fields are required", 400

        app.logger.debug(f"Signup attempt for {email}")

        if get_user_by_email(email):
            return "User already exists", 400

        if create_user(username, email, password):
            return redirect(url_for('login'))

        return "Registration failed", 500

    return render_template('signup.html')


@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('index'))


@app.route('/submit_contact', methods=['POST'])
def submit_contact():
    try:
        data = {
            'name': request.form.get('name', '').strip(),
            'address': request.form.get('address', '').strip(),
            'phone': request.form.get('phone', '').strip(),
            'email': request.form.get('email', '').strip().lower(),
            'message': request.form.get('message', '').strip()
        }

        if not all(data.values()):
            return jsonify({'error': 'All fields are required'}), 400

        if store_contact_message(**data):
            return jsonify({'message': 'Message sent successfully!'}), 200

        return jsonify({'error': 'Database operation failed'}), 500

    except Exception as e:
        app.logger.error(f"Unexpected error: {e}")
        return jsonify({'error': 'An unexpected error occurred'}), 500


@app.route('/register_donor', methods=['POST'])
def register_donor():
    data = request.json or {}
    name = data.get('name')
    age = data.get('age')
    phone = data.get('phone')
    district = data.get('district')
    bloodGroup = data.get('bloodGroup')

    app.logger.debug(f"Received registration data: {data}")

    if not all([name, age, phone, district, bloodGroup]):
        return jsonify({'error': 'All fields are required'}), 400

    conn = create_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500

    cursor = None
    try:
        cursor = conn.cursor()
        query = """
            INSERT INTO donors (name, age, phone, district, bloodGroup)
            VALUES (%s, %s, %s, %s, %s)
        """
        cursor.execute(query, (name, age, phone, district, bloodGroup))
        conn.commit()
        return jsonify({'message': 'Donor registered successfully'}), 201
    except Error as e:
        app.logger.error(f"Database error during registration: {e}")
        return jsonify({'error': 'Database operation failed'}), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route('/find_donor', methods=['GET'])
def find_donor():
    district = request.args.get('district')
    bloodGroup = request.args.get('bloodGroup')

    if not district or not bloodGroup:
        return jsonify({'error': 'District and blood group are required'}), 400

    conn = create_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500

    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        query = """
            SELECT name, age, phone, district, bloodGroup
            FROM donors
            WHERE district = %s AND bloodGroup = %s
        """
        cursor.execute(query, (district, bloodGroup))
        donors = cursor.fetchall()
        return jsonify(donors), 200
    except Error as e:
        app.logger.error(f"Database error during find donor: {e}")
        return jsonify({'error': 'Database operation failed'}), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 3000))
    app.run(debug=os.environ.get('FLASK_DEBUG', 'true').lower() == 'true', port=port)
