"""
AarogyaNet Configuration
========================
Central configuration for all agents, scoring, and system constants.
"""

import os

# ─── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(
    BASE_DIR,
    "VF_Hackathon_Dataset_India_Large.xlsx - VF_Hackathon_Dataset_India_Larg.csv",
)

# ─── Server ───────────────────────────────────────────────────────────────────
HOST = "0.0.0.0"
PORT = 5000
DEBUG = True

# ─── Trust Score Weights ──────────────────────────────────────────────────────
TRUST_WEIGHT_EVIDENCE = 0.30      # How many expected fields are filled
TRUST_WEIGHT_CONSISTENCY = 0.30   # Do claims match equipment/staff
TRUST_WEIGHT_DIGITAL = 0.20      # Website, social media presence
TRUST_WEIGHT_FRESHNESS = 0.20    # Recency of updates

# ─── Trust Score Thresholds ───────────────────────────────────────────────────
TRUST_CRITICAL = 30    # Below this = critical trust issue
TRUST_LOW = 50         # Below this = low trust
TRUST_MEDIUM = 70      # Below this = medium trust
TRUST_HIGH = 85        # Above this = high trust

# ─── Routing Agent Weights ────────────────────────────────────────────────────
ROUTE_WEIGHT_DISTANCE = 0.40
ROUTE_WEIGHT_CAPABILITY = 0.30
ROUTE_WEIGHT_TRUST = 0.20
ROUTE_WEIGHT_AVAILABILITY = 0.10

# ─── Prediction Agent ────────────────────────────────────────────────────────
DEFAULT_BED_CAPACITY = {
    "hospital": 100,
    "clinic": 5,
    "dentist": 2,
    "pharmacy": 0,
    "laboratory": 0,
    "nursing_home": 30,
    "community_health_center": 30,
    "primary_health_center": 6,
    "district_hospital": 200,
    "medical_college": 500,
    "specialty_hospital": 150,
}

AVERAGE_OCCUPANCY_RATE = 0.72  # India average
PEAK_OCCUPANCY_RATE = 0.92

# ─── Alert Thresholds ────────────────────────────────────────────────────────
ALERT_CAPACITY_WARNING = 0.80    # 80% capacity → warning
ALERT_CAPACITY_CRITICAL = 0.95   # 95% capacity → critical
ALERT_MIN_DOCTORS_HOSPITAL = 3   # Hospitals need at least 3 doctors
ALERT_MIN_DOCTORS_CLINIC = 1     # Clinics need at least 1 doctor

# ─── Medical Standards ───────────────────────────────────────────────────────
# Specialties that require specific staff/equipment
SPECIALTY_REQUIREMENTS = {
    "surgery": {
        "required_staff": ["anesthesiologist", "surgeon"],
        "required_equipment": ["ventilator", "anesthesia_machine", "operation_theater"],
        "min_doctors": 3,
    },
    "cardiology": {
        "required_staff": ["cardiologist"],
        "required_equipment": ["ecg", "echocardiography"],
        "min_doctors": 2,
    },
    "oncology": {
        "required_staff": ["oncologist"],
        "required_equipment": ["chemotherapy_unit"],
        "min_doctors": 2,
    },
    "dialysis": {
        "required_staff": ["nephrologist"],
        "required_equipment": ["dialysis_machine"],
        "min_doctors": 1,
    },
    "neonatal": {
        "required_staff": ["neonatologist", "pediatrician"],
        "required_equipment": ["nicu", "incubator", "ventilator"],
        "min_doctors": 2,
    },
    "emergency": {
        "required_staff": ["emergency_physician"],
        "required_equipment": ["ventilator", "defibrillator"],
        "min_doctors": 2,
    },
    "icu": {
        "required_staff": ["intensivist", "anesthesiologist"],
        "required_equipment": ["ventilator", "monitor", "defibrillator"],
        "min_doctors": 3,
    },
    "orthopedics": {
        "required_staff": ["orthopedic_surgeon"],
        "required_equipment": ["xray", "operation_theater"],
        "min_doctors": 2,
    },
    "ophthalmology": {
        "required_staff": ["ophthalmologist"],
        "required_equipment": ["slit_lamp", "ophthalmoscope"],
        "min_doctors": 1,
    },
    "dentistry": {
        "required_staff": ["dentist"],
        "required_equipment": ["dental_chair", "xray"],
        "min_doctors": 1,
    },
}

# ─── High-Acuity Specialties (for desert detection) ─────────────────────────
CRITICAL_SPECIALTIES = [
    "oncology",
    "dialysis",
    "emergency",
    "neonatal",
    "icu",
    "cardiology",
    "surgery",
    "orthopedics",
    "neurology",
    "trauma",
]

# ─── Indian State Normalization ──────────────────────────────────────────────
STATE_ALIASES = {
    "up": "Uttar Pradesh",
    "u.p.": "Uttar Pradesh",
    "uttar pradesh": "Uttar Pradesh",
    "mp": "Madhya Pradesh",
    "m.p.": "Madhya Pradesh",
    "madhya pradesh": "Madhya Pradesh",
    "ap": "Andhra Pradesh",
    "a.p.": "Andhra Pradesh",
    "andhra pradesh": "Andhra Pradesh",
    "tn": "Tamil Nadu",
    "t.n.": "Tamil Nadu",
    "tamil nadu": "Tamil Nadu",
    "tamilnadu": "Tamil Nadu",
    "ka": "Karnataka",
    "karnataka": "Karnataka",
    "mh": "Maharashtra",
    "maharashtra": "Maharashtra",
    "wb": "West Bengal",
    "west bengal": "West Bengal",
    "rj": "Rajasthan",
    "rajasthan": "Rajasthan",
    "gj": "Gujarat",
    "gujarat": "Gujarat",
    "dl": "Delhi",
    "delhi": "Delhi",
    "new delhi": "Delhi",
    "nct of delhi": "Delhi",
    "hr": "Haryana",
    "haryana": "Haryana",
    "pb": "Punjab",
    "punjab": "Punjab",
    "jk": "Jammu and Kashmir",
    "jammu and kashmir": "Jammu and Kashmir",
    "j&k": "Jammu and Kashmir",
    "br": "Bihar",
    "bihar": "Bihar",
    "jh": "Jharkhand",
    "jharkhand": "Jharkhand",
    "od": "Odisha",
    "odisha": "Odisha",
    "orissa": "Odisha",
    "ck": "Chhattisgarh",
    "chhattisgarh": "Chhattisgarh",
    "chattisgarh": "Chhattisgarh",
    "as": "Assam",
    "assam": "Assam",
    "kl": "Kerala",
    "kerala": "Kerala",
    "ts": "Telangana",
    "telangana": "Telangana",
    "hp": "Himachal Pradesh",
    "himachal pradesh": "Himachal Pradesh",
    "uk": "Uttarakhand",
    "uttarakhand": "Uttarakhand",
    "uttaranchal": "Uttarakhand",
    "ga": "Goa",
    "goa": "Goa",
    "tr": "Tripura",
    "tripura": "Tripura",
    "mn": "Manipur",
    "manipur": "Manipur",
    "ml": "Meghalaya",
    "meghalaya": "Meghalaya",
    "mz": "Mizoram",
    "mizoram": "Mizoram",
    "nl": "Nagaland",
    "nagaland": "Nagaland",
    "sk": "Sikkim",
    "sikkim": "Sikkim",
    "ar": "Arunachal Pradesh",
    "arunachal pradesh": "Arunachal Pradesh",
    "py": "Puducherry",
    "puducherry": "Puducherry",
    "pondicherry": "Puducherry",
    "ch": "Chandigarh",
    "chandigarh": "Chandigarh",
    "dn": "Dadra and Nagar Haveli",
    "dadra and nagar haveli": "Dadra and Nagar Haveli",
    "dd": "Daman and Diu",
    "daman and diu": "Daman and Diu",
    "an": "Andaman and Nicobar Islands",
    "andaman and nicobar islands": "Andaman and Nicobar Islands",
    "ld": "Lakshadweep",
    "lakshadweep": "Lakshadweep",
    "la": "Ladakh",
    "ladakh": "Ladakh",
}

# ─── India Geographic Bounds ─────────────────────────────────────────────────
INDIA_LAT_MIN = 6.5
INDIA_LAT_MAX = 37.5
INDIA_LNG_MIN = 68.0
INDIA_LNG_MAX = 97.5
INDIA_CENTER_LAT = 22.5
INDIA_CENTER_LNG = 82.0
