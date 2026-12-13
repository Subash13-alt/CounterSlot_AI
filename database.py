import json
import os
import sqlite3
from datetime import date, datetime, timedelta

from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DATABASE_PATH") or os.path.join(BASE_DIR, "counterslot.db")

ALL_SLOTS = ["09:30", "10:00", "10:30", "11:00", "11:30", "12:00", "12:30",
             "14:00", "14:30", "15:00", "15:30", "16:00", "16:30", "17:00"]
DEFAULT_SLOTS = ",".join(ALL_SLOTS)

DOC_TYPES = {
    "Aadhaar Card": "Identity",
    "Identity Proof": "Identity",
    "Address Proof": "Address",
    "Residence Proof (Years of Stay)": "Address",
    "Income Proof": "Income",
    "Ration Card": "Family",
    "Passport Size Photo": "Photo",
    "Birth Proof": "Civil",
    "Date of Birth Proof": "Civil",
    "School Certificate / TC": "Education",
    "Parent's Community Certificate": "Certificate",
    "Bank Passbook": "Financial",
    "Hospital Record": "Medical",
    "Cremation / Burial Receipt": "Civil",
}
CATEGORIES = ["Identity", "Address", "Income", "Family", "Photo", "Civil",
              "Education", "Certificate", "Financial", "Medical", "Other"]

SCHEMA = """
CREATE TABLE service_centres (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('e-Sevai Maiyam', 'CSC', 'Bank Branch')),
    address TEXT NOT NULL,
    lat REAL NOT NULL,
    lng REAL NOT NULL,
    phone TEXT NOT NULL,
    whatsapp TEXT NOT NULL,
    opening_hours TEXT NOT NULL,
    open_status TEXT NOT NULL DEFAULT 'Open' CHECK (open_status IN ('Open', 'Busy', 'Closed')),
    operator_available INTEGER NOT NULL DEFAULT 1,
    wait_minutes INTEGER NOT NULL DEFAULT 15,
    services TEXT NOT NULL DEFAULT '',
    paused_services TEXT NOT NULL DEFAULT '',
    slots TEXT NOT NULL DEFAULT '',
    updated_at TEXT
);

CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    mobile TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('citizen', 'operator')),
    centre_id INTEGER REFERENCES service_centres(id),
    address TEXT NOT NULL DEFAULT '',
    language TEXT NOT NULL DEFAULT 'English',
    created_at TEXT
);

CREATE TABLE services (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    name_ta TEXT NOT NULL,
    icon TEXT NOT NULL,
    keywords TEXT NOT NULL,
    description TEXT NOT NULL,
    eligibility TEXT NOT NULL,
    procedure TEXT NOT NULL,
    documents TEXT NOT NULL,
    charges TEXT NOT NULL,
    processing_time TEXT NOT NULL,
    online_available INTEGER NOT NULL,
    online_url TEXT NOT NULL,
    online_note TEXT NOT NULL,
    next_step TEXT NOT NULL,
    portal_status TEXT NOT NULL DEFAULT 'Operational',
    confirm_fields TEXT NOT NULL DEFAULT 'charges,processing_time'
);

CREATE TABLE documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    original_name TEXT NOT NULL DEFAULT '',
    stored_name TEXT NOT NULL DEFAULT '',
    available INTEGER NOT NULL DEFAULT 1,
    uploaded_at TEXT
);

CREATE TABLE appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    appt_code TEXT NOT NULL UNIQUE,
    user_id INTEGER REFERENCES users(id),
    citizen_name TEXT NOT NULL,
    citizen_mobile TEXT NOT NULL,
    service_id INTEGER NOT NULL REFERENCES services(id),
    centre_id INTEGER NOT NULL REFERENCES service_centres(id),
    appt_date TEXT NOT NULL,
    appt_time TEXT NOT NULL,
    requirements TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'Pending'
        CHECK (status IN ('Pending', 'Accepted', 'Rejected', 'Completed', 'Cancelled')),
    created_at TEXT,
    updated_at TEXT
);
CREATE UNIQUE INDEX one_booking_per_slot ON appointments (centre_id, appt_date, appt_time)
    WHERE status IN ('Pending', 'Accepted');

CREATE TABLE applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    app_ref TEXT NOT NULL,
    service_name TEXT NOT NULL,
    submitted_date TEXT NOT NULL,
    centre_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Submitted'
        CHECK (status IN ('Submitted', 'Under Verification', 'Documents Required',
                          'Processing', 'Approved', 'Rejected')),
    expected_date TEXT NOT NULL,
    updated_at TEXT,
    UNIQUE (user_id, app_ref)
);

CREATE TABLE notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'info',
    is_read INTEGER NOT NULL DEFAULT 0,
    created_at TEXT
);
"""


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def doc(name, optional=False):
    return {"name": name, "optional": optional}


# All fees, timelines and rules below are SAMPLE information for the demo.
# Fields listed in confirm_fields are shown to citizens as "needs confirmation".
SERVICES = [
    dict(
        slug="income-certificate", name="Income Certificate", name_ta="வருமானச் சான்றிதழ்", icon="bi-cash-coin",
        keywords="income certificate,income cert,income,annual income,varumana,varumanam,வருமான,வருமானச் சான்றிதழ்,आय प्रमाण,आय प्रमाणपत्र,आय",
        description="Official proof of a family's annual income, used for scholarships, fee concessions and welfare schemes.",
        eligibility="Resident of Tamil Nadu who needs proof of annual family income. Applicant must be an adult or a parent/guardian of the student.",
        procedure=["Keep Aadhaar, address proof and income proof ready.",
                   "Apply online on the TN e-Sevai portal or visit an e-Sevai Maiyam / CSC.",
                   "The Village Administrative Officer / revenue staff verifies the details.",
                   "Certificate is approved and can be downloaded or collected."],
        documents=[doc("Aadhaar Card"), doc("Address Proof"), doc("Income Proof"), doc("Ration Card", True)],
        charges="Nominal e-Sevai service fee (about Rs. 60 at centres)", processing_time="Around 7 to 15 working days",
        online_available=1, online_url="https://www.tnesevai.tn.gov.in", online_note="Can be applied online with a registered mobile number.",
        next_step="Check your documents, then book a slot at a nearby e-Sevai Maiyam.",
        portal_status="Operational", confirm_fields="charges,processing_time,eligibility"),
    dict(
        slug="community-certificate", name="Community Certificate", name_ta="சாதிச் சான்றிதழ்", icon="bi-people",
        keywords="community certificate,community,caste certificate,jathi,jaathi,jati,caste,சாதிச் சான்றிதழ்,சாதி,சமூக சான்றிதழ்,जाति प्रमाणपत्र,जाति",
        description="Certificate stating the community of the applicant, needed for education, jobs and reservation benefits.",
        eligibility="Applicant belongs to a community listed by the Tamil Nadu government. Parent's community certificate is usually needed for first-time applicants.",
        procedure=["Collect school certificate and parent's community certificate.",
                   "Apply on the TN e-Sevai portal or at an e-Sevai Maiyam.",
                   "Revenue officials verify the records and may make an enquiry.",
                   "Certificate is issued digitally."],
        documents=[doc("Aadhaar Card"), doc("Address Proof"), doc("School Certificate / TC"),
                   doc("Parent's Community Certificate"), doc("Ration Card", True)],
        charges="Nominal e-Sevai service fee (about Rs. 60 at centres)", processing_time="Around 7 to 15 working days",
        online_available=1, online_url="https://www.tnesevai.tn.gov.in", online_note="Online application is possible; field verification may still happen.",
        next_step="Check your documents, then book an e-Sevai Maiyam slot.",
        portal_status="Operational", confirm_fields="charges,processing_time,eligibility"),
    dict(
        slug="nativity-certificate", name="Nativity Certificate", name_ta="பூர்வீகச் சான்றிதழ்", icon="bi-house-heart",
        keywords="nativity certificate,nativity,native certificate,native place,residence certificate,பூர்வீக,பூர்வீகச் சான்றிதழ்,मूल निवास",
        description="Proves that the applicant belongs to Tamil Nadu by birth or long-term residence.",
        eligibility="Person born in or living in Tamil Nadu for the required number of years.",
        procedure=["Collect proof of residence and school records.",
                   "Apply on the TN e-Sevai portal or at an e-Sevai Maiyam.",
                   "Revenue officials verify residence details.",
                   "Certificate is issued after approval."],
        documents=[doc("Aadhaar Card"), doc("Address Proof"), doc("Residence Proof (Years of Stay)"),
                   doc("School Certificate / TC"), doc("Ration Card", True)],
        charges="Nominal e-Sevai service fee (about Rs. 60 at centres)", processing_time="Around 7 to 15 working days",
        online_available=1, online_url="https://www.tnesevai.tn.gov.in", online_note="Online application is possible.",
        next_step="Check your documents, then book a slot at an e-Sevai Maiyam.",
        portal_status="Operational", confirm_fields="charges,processing_time,eligibility"),
    dict(
        slug="ration-card", name="Ration Card", name_ta="குடும்ப அட்டை", icon="bi-basket",
        keywords="ration card,ration,family card,smart card,new ration,ரேஷன்,குடும்ப அட்டை,राशन कार्ड,राशन",
        description="Family card used to buy subsidised food grains and as address proof.",
        eligibility="Resident of Tamil Nadu who does not already hold a ration card in another household.",
        procedure=["Keep Aadhaar of all family members and address proof ready.",
                   "Apply on the TNPDS portal or at an e-Sevai Maiyam.",
                   "Officials verify the household details.",
                   "Smart card is issued and sent to the address or collected."],
        documents=[doc("Aadhaar Card"), doc("Address Proof"), doc("Passport Size Photo"), doc("Birth Proof", True)],
        charges="Usually no government fee; centre service fee may apply", processing_time="Around 15 to 30 working days",
        online_available=1, online_url="https://www.tnpds.gov.in", online_note="Applications can be made on the TNPDS portal.",
        next_step="Collect Aadhaar of every member and book a centre slot.",
        portal_status="Operational", confirm_fields="charges,processing_time,eligibility"),
    dict(
        slug="aadhaar-update", name="Aadhaar Update", name_ta="ஆதார் புதுப்பிப்பு", icon="bi-fingerprint",
        keywords="aadhaar update,aadhaar,aadhar,adhar,uidai,ஆதார்,आधार",
        description="Update the address, name, date of birth or mobile number linked to your Aadhaar.",
        eligibility="Any Aadhaar holder. Mobile number and biometric updates must be done at an Aadhaar centre.",
        procedure=["Decide what to update (address, name, date of birth or mobile).",
                   "Address updates can be started on the myAadhaar portal with a valid address proof.",
                   "For biometric or mobile updates visit an Aadhaar-enabled centre.",
                   "Note the update request number and check the status on the UIDAI portal."],
        documents=[doc("Aadhaar Card"), doc("Address Proof"), doc("Date of Birth Proof", True)],
        charges="About Rs. 50 for an update at a centre", processing_time="Typically 7 to 30 days",
        online_available=1, online_url="https://myaadhaar.uidai.gov.in", online_note="Address update is possible online. Biometric updates need a visit.",
        next_step="Try the online address update, or book a visit if you need biometrics.",
        portal_status="Operational", confirm_fields="charges,processing_time"),
    dict(
        slug="voter-id", name="Voter ID", name_ta="வாக்காளர் அடையாள அட்டை", icon="bi-card-checklist",
        keywords="voter id,voter card,voter,votar,epic,election card,வாக்காளர்,வாக்காளர் அட்டை,मतदाता",
        description="Register as a voter or correct details on your Voter ID (EPIC) card.",
        eligibility="Indian citizen aged 18 or above who lives in the constituency.",
        procedure=["Keep age proof, address proof and a photo ready.",
                   "Apply on the Voters' Service Portal (Form 6 for new voters).",
                   "A booth level officer may visit to verify.",
                   "Voter ID is issued after approval."],
        documents=[doc("Aadhaar Card"), doc("Address Proof"), doc("Date of Birth Proof"), doc("Passport Size Photo")],
        charges="No government fee for new registration", processing_time="Around 2 to 4 weeks",
        online_available=1, online_url="https://voters.eci.gov.in", online_note="Fully online application is possible.",
        next_step="Apply on the voter portal, or ask a nearby centre to help you.",
        portal_status="Operational", confirm_fields="processing_time"),
    dict(
        slug="pan-card", name="PAN Card", name_ta="பான் கார்டு", icon="bi-credit-card-2-front",
        keywords="pan card,pan,permanent account number,pancard,பான்,பான் கார்டு,पैन कार्ड,पैन",
        description="Permanent Account Number card used for income tax and financial transactions.",
        eligibility="Any Indian citizen. Minors can apply through a parent or guardian.",
        procedure=["Keep Aadhaar and date of birth proof ready.",
                   "Apply on the NSDL or UTIITSL PAN portal, or at an authorised centre.",
                   "Pay the fee and complete the Aadhaar e-KYC or document upload.",
                   "e-PAN is emailed and the physical card is posted."],
        documents=[doc("Aadhaar Card"), doc("Date of Birth Proof"), doc("Address Proof"), doc("Passport Size Photo", True)],
        charges="About Rs. 107 for a physical card to an Indian address", processing_time="e-PAN in a few days; physical card in about 15 days",
        online_available=1, online_url="https://www.onlineservices.nsdl.com/paam/endUserRegisterContact.html", online_note="Online application is possible.",
        next_step="Apply online or book a centre slot for assisted application.",
        portal_status="Degraded", confirm_fields="charges,processing_time"),
    dict(
        slug="birth-certificate", name="Birth Certificate", name_ta="பிறப்புச் சான்றிதழ்", icon="bi-balloon-heart",
        keywords="birth certificate,birth cert,birth,pirappu,pirappu sandrithal,பிறப்பு,பிறப்புச் சான்றிதழ்,जन्म प्रमाणपत्र,जन्म",
        description="Official record of a birth, issued by the local registrar.",
        eligibility="Birth must be registered with the local body. Late registration after 21 days needs extra documents.",
        procedure=["Collect the hospital birth record and parents' Aadhaar.",
                   "Register on the Tamil Nadu Civil Registration portal or at the local body office.",
                   "Registrar verifies the details.",
                   "Certificate is issued and can be downloaded."],
        documents=[doc("Hospital Record"), doc("Aadhaar Card"), doc("Address Proof")],
        charges="Free if registered within 21 days; late fee applies later", processing_time="Same day to 7 working days",
        online_available=1, online_url="https://www.crstn.org", online_note="Registration can be done on the civil registration portal.",
        next_step="Get the hospital record and apply on the portal or at a centre.",
        portal_status="Operational", confirm_fields="charges,processing_time,eligibility"),
    dict(
        slug="death-certificate", name="Death Certificate", name_ta="இறப்புச் சான்றிதழ்", icon="bi-journal-text",
        keywords="death certificate,death cert,death,irappu,இறப்பு,இறப்புச் சான்றிதழ்,मृत्यु प्रमाणपत्र,मृत्यु",
        description="Official record of a death, needed for legal and property matters.",
        eligibility="Death must be registered with the local registrar by a family member or informant.",
        procedure=["Collect the hospital or cremation record and the applicant's Aadhaar.",
                   "Register on the Tamil Nadu Civil Registration portal or at the local body office.",
                   "Registrar verifies the details.",
                   "Certificate is issued and can be downloaded."],
        documents=[doc("Hospital Record"), doc("Aadhaar Card"), doc("Address Proof"), doc("Cremation / Burial Receipt", True)],
        charges="Free if registered within 21 days; late fee applies later", processing_time="Same day to 7 working days",
        online_available=1, online_url="https://www.crstn.org", online_note="Registration can be done on the civil registration portal.",
        next_step="Gather the records and apply on the portal or visit a centre.",
        portal_status="Down", confirm_fields="charges,processing_time,eligibility"),
    dict(
        slug="bank-passbook", name="Bank Passbook Services", name_ta="வங்கி பாஸ்புக் சேவைகள்", icon="bi-bank",
        keywords="bank passbook,passbook,pass book,bank account,bank,savings account,பாஸ்புக்,வங்கி,पासबुक,बैंक",
        description="Passbook printing, duplicate passbook and account detail updates at your bank branch.",
        eligibility="Account holder of that bank, with a valid identity proof.",
        procedure=["Carry your passbook or ATM card and an identity proof.",
                   "Visit your home branch and ask for passbook printing or a duplicate.",
                   "Fill the request form if needed.",
                   "Collect the updated passbook."],
        documents=[doc("Bank Passbook"), doc("Identity Proof")],
        charges="Printing is usually free; duplicate passbook fee varies by bank", processing_time="Same day for printing; a few days for duplicates",
        online_available=0, online_url="", online_note="Needs a branch visit. Net banking only shows statements.",
        next_step="Visit your bank branch. Book a slot to avoid queues.",
        portal_status="Operational", confirm_fields="charges,processing_time"),
]

CENTRES = [
    # name, type, address, lat, lng, phone, status, operator, wait, offered service ids, paused ids, hours
    ("T. Nagar e-Sevai Maiyam", "e-Sevai Maiyam", "12, Usman Road, T. Nagar, Chennai 600017", 13.0418, 80.2341,
     "044 2434 0001", "Open", 1, 15, "1,2,3,4,5,6,7,8,9", "", "9:30 AM - 5:30 PM"),
    ("Anna Nagar e-Sevai Maiyam", "e-Sevai Maiyam", "2nd Avenue, Anna Nagar, Chennai 600040", 13.0850, 80.2101,
     "044 2626 0002", "Open", 1, 25, "1,2,3,4,5,6,7,8,9", "8", "9:30 AM - 5:30 PM"),
    ("Adyar CSC", "CSC", "LB Road, Adyar, Chennai 600020", 13.0012, 80.2565,
     "044 2441 0003", "Open", 1, 10, "1,2,3,5,6,7,8", "", "10:00 AM - 5:00 PM"),
    ("Velachery CSC", "CSC", "100 Feet Bypass Road, Velachery, Chennai 600042", 12.9815, 80.2180,
     "044 2243 0004", "Busy", 1, 40, "1,2,3,4,5,6,7", "5", "10:00 AM - 5:00 PM"),
    ("Tambaram e-Sevai Maiyam", "e-Sevai Maiyam", "GST Road, Tambaram, Chennai 600045", 12.9249, 80.1000,
     "044 2226 0005", "Open", 0, 20, "1,2,3,4,5,6,8,9", "", "9:30 AM - 5:30 PM"),
    ("Guindy Indian Bank Branch", "Bank Branch", "Anna Salai, Guindy, Chennai 600032", 13.0067, 80.2206,
     "044 2250 0006", "Open", 1, 30, "7,10", "", "10:00 AM - 4:00 PM"),
    ("Perambur CSC", "CSC", "Paper Mills Road, Perambur, Chennai 600011", 13.1186, 80.2330,
     "044 2662 0007", "Closed", 0, 0, "1,2,3,4,5,6,8", "", "10:00 AM - 5:00 PM"),
    ("Egmore SBI Branch", "Bank Branch", "Pantheon Road, Egmore, Chennai 600008", 13.0732, 80.2609,
     "044 2819 0008", "Open", 1, 35, "7,10", "", "10:00 AM - 4:00 PM"),
]


def seed(conn):
    today = date.today()
    d = lambda n: (today + timedelta(days=n)).isoformat()
    stamp = now()

    for s in SERVICES:
        conn.execute(
            """INSERT INTO services (slug, name, name_ta, icon, keywords, description, eligibility, procedure,
               documents, charges, processing_time, online_available, online_url, online_note, next_step,
               portal_status, confirm_fields) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (s["slug"], s["name"], s["name_ta"], s["icon"], s["keywords"], s["description"], s["eligibility"],
             json.dumps(s["procedure"]), json.dumps(s["documents"]), s["charges"], s["processing_time"],
             s["online_available"], s["online_url"], s["online_note"], s["next_step"], s["portal_status"],
             s["confirm_fields"]))

    for i, c in enumerate(CENTRES, start=1):
        name, ctype, address, lat, lng, phone, status, op, wait, offered, paused, hours = c
        whatsapp = "91987650%04d" % i
        conn.execute(
            """INSERT INTO service_centres (name, type, address, lat, lng, phone, whatsapp, opening_hours, open_status,
               operator_available, wait_minutes, services, paused_services, slots, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (name, ctype, address, lat, lng, phone, whatsapp, hours, status, op, wait, offered, paused,
             DEFAULT_SLOTS, stamp))

    conn.execute("INSERT INTO users (name, mobile, password_hash, role, address, language, created_at) VALUES (?,?,?,?,?,?,?)",
                 ("Priya Raman", "9876543210", generate_password_hash("citizen123"), "citizen",
                  "45, Gandhi Street, Mylapore, Chennai 600004", "English", stamp))
    conn.execute("INSERT INTO users (name, mobile, password_hash, role, centre_id, address, language, created_at) VALUES (?,?,?,?,?,?,?,?)",
                 ("Murugan K", "9876543211", generate_password_hash("operator123"), "operator", 1,
                  "T. Nagar e-Sevai Maiyam", "English", stamp))

    for name, cat, avail, orig in [("Aadhaar Card", "Identity", 1, ""),
                                   ("Address Proof", "Address", 1, ""),
                                   ("Bank Passbook", "Financial", 1, "")]:
        conn.execute("INSERT INTO documents (user_id, name, category, original_name, stored_name, available, uploaded_at) VALUES (1,?,?,?,?,?,?)",
                     (name, cat, orig, "", avail, stamp))

    # service ids: 1 Income, 2 Community, 3 Nativity, 4 Ration, 5 Aadhaar, 6 Voter, 7 PAN, 8 Birth, 9 Death, 10 Bank
    appts = [
        # code, user, name, mobile, service, centre, date, time, requirements, status
        ("CS-DEMO-0001", 1, "Priya Raman", "9876543210", 1, 1, d(1), "10:30", "Need income certificate for scholarship application.", "Accepted"),
        ("CS-DEMO-0002", 1, "Priya Raman", "9876543210", 5, 3, d(3), "11:00", "Update address after moving house.", "Pending"),
        ("CS-DEMO-0003", 1, "Priya Raman", "9876543210", 10, 6, d(-2), "15:00", "Passbook printing.", "Completed"),
        ("CS-DEMO-0004", None, "Ravi Kumar", "9840011111", 2, 1, d(0), "11:00", "College admission, first-time applicant.", "Pending"),
        ("CS-DEMO-0005", None, "Meena S", "9840022222", 3, 1, d(0), "14:30", "Nativity certificate for a job application.", "Accepted"),
        ("CS-DEMO-0006", None, "Arun V", "9840033333", 6, 1, d(0), "09:30", "New voter registration.", "Completed"),
        ("CS-DEMO-0007", None, "Lakshmi N", "9840044444", 4, 1, d(1), "12:00", "Add a new member to the ration card.", "Pending"),
        ("CS-DEMO-0008", None, "Karthik R", "9840055555", 7, 2, d(1), "10:00", "New PAN card.", "Pending"),
        ("CS-DEMO-0009", None, "Divya M", "9840066666", 1, 5, d(2), "14:00", "Income certificate for bank loan.", "Pending"),
        ("CS-DEMO-0010", None, "Suresh P", "9840077777", 10, 8, d(2), "11:30", "Duplicate passbook.", "Accepted"),
    ]
    for a in appts:
        conn.execute(
            """INSERT INTO appointments (appt_code, user_id, citizen_name, citizen_mobile, service_id, centre_id,
               appt_date, appt_time, requirements, status, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            a + (stamp, stamp))

    apps = [
        ("CC-2612-11025", "Community Certificate", d(-10), "T. Nagar e-Sevai Maiyam", "Processing", d(2)),
        ("RC-2612-77310", "Ration Card (Add Member)", d(-20), "Anna Nagar e-Sevai Maiyam", "Documents Required", d(5)),
        ("AU-2612-30991", "Aadhaar Address Update", d(-3), "Adyar CSC", "Submitted", d(25)),
        ("VT-2612-55402", "Voter ID", d(-30), "Velachery CSC", "Approved", d(-2)),
        ("NC-2612-90277", "Nativity Certificate", d(-14), "T. Nagar e-Sevai Maiyam", "Under Verification", d(1)),
    ]
    for a in apps:
        conn.execute(
            """INSERT INTO applications (user_id, app_ref, service_name, submitted_date, centre_name, status,
               expected_date, updated_at) VALUES (1,?,?,?,?,?,?,?)""", a + (stamp,))

    notes = [
        (1, "Appointment accepted", "Your Income Certificate appointment at T. Nagar e-Sevai Maiyam is confirmed.", "success"),
        (1, "Documents required", "Ration Card (Add Member): the centre needs additional documents. Please upload them.", "warning"),
        (1, "Deadline reminder", "Community Certificate is expected within 2 days.", "info"),
        (1, "Welcome to CounterSlot AI", "Ask the AI assistant about any government service to get started.", "info"),
        (2, "New appointment request", "Ravi Kumar requested a Community Certificate slot today at 11:00.", "info"),
    ]
    for u, t, m, k in notes:
        conn.execute("INSERT INTO notifications (user_id, title, message, kind, is_read, created_at) VALUES (?,?,?,?,0,?)",
                     (u, t, m, k, stamp))
    conn.commit()


def init_db(reset=False):
    if reset and os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    if os.path.exists(DB_PATH):
        return False
    conn = get_db()
    conn.executescript(SCHEMA)
    seed(conn)
    conn.close()
    return True


if __name__ == "__main__":
    init_db(reset=True)
    print("Database created with demo data at", DB_PATH)
