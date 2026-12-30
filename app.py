import os, re, json, hmac, secrets, sqlite3, shutil, time, threading, zipfile, csv, math, socket, ipaddress, urllib.request, urllib.error, xml.etree.ElementTree as ET
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse, quote_plus, urljoin, unquote
from html.parser import HTMLParser
from html import unescape
import html
from xml.sax.saxutils import escape as xml_escape
from flask import Flask, render_template, request, redirect, url_for, session, send_from_directory, send_file, abort, make_response, has_request_context, jsonify
from flask_compress import Compress
from flask_session import Session
from dotenv import load_dotenv
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.utils import secure_filename
from werkzeug.middleware.proxy_fix import ProxyFix
import bcrypt, qrcode
from io import BytesIO
from hashlib import sha256
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

BASE=Path(__file__).resolve().parent
APP_RELEASE='ks-2026-12-30-data-vault-first-party-57'
load_dotenv(BASE/'.env')
PROD=os.environ.get('RENDER')=='true' or bool(os.environ.get('RENDER_EXTERNAL_URL')) or os.environ.get('FLASK_ENV')=='production'
# Public launch tariff (KES). Keep this table as the single source of truth for
# the advertiser form, referral conversions, payment validation and admin views.
PROMOTION_PRICES = {
 'vip': {30: 3000, 60: 5500, 90: 7500},
 'vvip': {30: 6000, 60: 11000, 90: 15000},
}
PROMOTION_DURATIONS = (30, 60, 90)

# Global Opportunities is initially a supervised discovery and interest service.
# Pathways are opened or paused by the administrator using simple operating switches.
# Opportunity-source verification and applicant-facing review remain separate controls.
GLOBAL_DESTINATIONS = [
 {'name':'United Kingdom','slug':'united-kingdom','group':'English-speaking','hint':'Universities, colleges and scholarship routes.','lat':54.5,'lon':-3.2},
 {'name':'United States','slug':'united-states','group':'English-speaking','hint':'Universities, colleges and funded programmes.','lat':39.5,'lon':-98.35},
 {'name':'Canada','slug':'canada','group':'English-speaking','hint':'Study pathways, institutions and funding options.','lat':56.1,'lon':-106.3},
 {'name':'Australia','slug':'australia','group':'English-speaking','hint':'International study and eligible scholarship options.','lat':-25.3,'lon':133.8},
 {'name':'New Zealand','slug':'new-zealand','group':'English-speaking','hint':'Study programmes and institution information.','lat':-41.2,'lon':174.8},
 {'name':'Ireland','slug':'ireland','group':'English-speaking','hint':'Higher education and scholarship opportunities.','lat':53.4,'lon':-8.2},
 {'name':'South Africa','slug':'south-africa','group':'English-speaking','hint':'Universities and regional study opportunities.','lat':-29.0,'lon':24.0},
 {'name':'Germany','slug':'germany','group':'Additional destinations','hint':'Check each programme’s language and entry requirements.','lat':51.2,'lon':10.4},
 {'name':'France','slug':'france','group':'Additional destinations','hint':'Check programme language and admission requirements.','lat':46.2,'lon':2.2},
 {'name':'Italy','slug':'italy','group':'Additional destinations','hint':'Review course language, costs and entry criteria.','lat':41.9,'lon':12.6},
 {'name':'Türkiye','slug':'turkiye','group':'Additional destinations','hint':'Compare programmes and the language of instruction.','lat':39.0,'lon':35.0},
 {'name':'Global / multiple destinations','slug':'global-multiple-destinations','group':'International opportunities','hint':'Opportunities available across more than one country. Check each listing for its eligible locations.'},
]
GLOBAL_DESTINATION_BY_SLUG = {item['slug']: item for item in GLOBAL_DESTINATIONS}

# Curated specialist groups for the public hiring centre. Medical, veterinary,
# clinical and other life-critical regulated occupations are deliberately excluded.
SPECIALIST_GROUPS = [
 {'slug':'technology-and-digital','label':'Technology & Digital','description':'Cybersecurity, software, AI, networking, cloud and IT services.','examples':['Cybersecurity','Software engineering','Machine learning','Networking','Cloud engineering']},
 {'slug':'architecture-and-design','label':'Architecture & Design','description':'Built-environment design and creative spatial services.','examples':['Architects','Interior designers','Landscape designers','CAD technicians']},
 {'slug':'creative-media','label':'Creative & Media','description':'Visual storytelling, production and digital creative work.','examples':['Photographers','Videographers','Graphic designers','Editors','Animators']},
 {'slug':'marketing-and-communications','label':'Marketing & Communications','description':'Brand growth, communications and audience development.','examples':['Digital marketers','SEO specialists','PR professionals','Copywriters','Content strategists']},
 {'slug':'project-and-operations','label':'Project & Operations','description':'Planning, delivery, business analysis and operations.','examples':['Project managers','Operations managers','Business analysts','Process coordinators']},
 {'slug':'human-resources','label':'Human Resources & Talent','description':'People operations, recruitment and workplace support.','examples':['HR officers','Recruiters','Talent specialists','HR consultants']},
 {'slug':'finance-and-accounting','label':'Finance & Accounting','description':'Business finance, bookkeeping and accounting support.','examples':['Accountants','Bookkeepers','Finance analysts','Payroll specialists']},
 {'slug':'procurement-and-supply-chain','label':'Procurement & Supply Chain','description':'Sourcing, logistics, stores and supply-chain operations.','examples':['Procurement officers','Logistics coordinators','Supply-chain analysts','Inventory managers']},
 {'slug':'data-and-research','label':'Data & Research','description':'Research, analysis, measurement and reporting.','examples':['Data analysts','Researchers','Monitoring specialists','Statistical analysts']},
 {'slug':'customer-support-and-administration','label':'Customer Support & Administration','description':'Customer experience and non-clinical office operations.','examples':['Customer support','Office administrators','Executive assistants','Service coordinators']},
]
SPECIALIST_GROUP_BY_SLUG = {item['slug']: item for item in SPECIALIST_GROUPS}

# Official starting points for international applicants. These are links to the
# authorities or national education portals; current eligibility and deadlines
# must always be confirmed on the linked provider page.
GLOBAL_COUNTRY_RESOURCES = {
 'united-kingdom': [
  {'name':'Study UK · British Council','url':'https://study-uk.britishcouncil.org/','kind':'Study guidance','note':'Course discovery, application guidance and funding information.'},
  {'name':'UCAS','url':'https://www.ucas.com/','kind':'Applications','note':'Undergraduate course search and application information.'},
  {'name':'GREAT Scholarships for Kenya','url':'https://study-uk.britishcouncil.org/scholarships-funding/great-scholarships/kenya','kind':'Kenya scholarship route','note':'Check participating universities, courses and each institution’s deadline.'},
 ],
 'united-states': [
  {'name':'EducationUSA','url':'https://educationusa.state.gov/','kind':'Official advising network','note':'Guidance on U.S. university selection, funding, applications and student visas.'},
  {'name':'Study in the States','url':'https://studyinthestates.dhs.gov/','kind':'Student visa information','note':'U.S. government information for international students and schools.'},
 ],
 'canada': [
  {'name':'EduCanada · Find programmes and costs','url':'https://www.educanada.ca/programs-programmes/index.aspx?lang=eng','kind':'Official study search','note':'Explore Canadian colleges, universities, programmes and study costs.'},
  {'name':'Immigration, Refugees and Citizenship Canada','url':'https://www.canada.ca/en/immigration-refugees-citizenship/services/study-canada.html','kind':'Study permit information','note':'Check current study permit rules and requirements with the Canadian government.'},
 ],
 'australia': [
  {'name':'Study Australia','url':'https://www.studyaustralia.gov.au/','kind':'Official study portal','note':'Explore Australian education, student life and study pathways.'},
  {'name':'Australia Awards Scholarships','url':'https://www.dfat.gov.au/people-to-people/australia-awards/australia-awards-scholarships','kind':'Government scholarships','note':'Check country eligibility, award coverage and the current application round.'},
 ],
 'new-zealand': [
  {'name':'Study with New Zealand','url':'https://www.studywithnewzealand.govt.nz/','kind':'Official study portal','note':'Explore providers, study options and information for international students.'},
  {'name':'Scholarships for international students','url':'https://www.studywithnewzealand.govt.nz/en/international-students/scholarships','kind':'Scholarship search','note':'Search scholarships by nationality and study provider.'},
  {'name':'Manaaki New Zealand Scholarships','url':'https://www.nzscholarships.govt.nz/','kind':'Government scholarships','note':'Check eligible countries, qualifications and the current application round.'},
 ],
 'ireland': [
  {'name':'Education in Ireland','url':'https://www.educationinireland.com/en/','kind':'Official study portal','note':'Explore higher education, institutions and guidance for international students.'},
 ],
 'south-africa': [
  {'name':'Department of Higher Education and Training','url':'https://www.dhet.gov.za/','kind':'Government education authority','note':'Use official government information to check the higher education framework and recognised institutions.'},
 ],
 'germany': [
  {'name':'DAAD · Study in Germany','url':'https://www.daad.de/en/studying-in-germany/','kind':'Official academic exchange service','note':'Explore German study options, international programmes and application guidance.'},
  {'name':'DAAD Scholarship Database','url':'https://www.daad.de/en/studying-in-germany/scholarships/','kind':'Scholarship search','note':'Search funding options by applicant profile, subject and study level.'},
 ],
 'france': [
  {'name':'Campus France Kenya','url':'https://www.kenya.campusfrance.org/','kind':'Official national agency','note':'Find programmes, scholarships and guidance for applicants in Kenya.'},
  {'name':'Campus France · Study in France','url':'https://www.campusfrance.org/en','kind':'Study guidance','note':'Explore French higher education and international student procedures.'},
 ],
 'italy': [
  {'name':'Universitaly · Find a programme','url':'https://www.universitaly.it/en/cerca-corsi?lingua=EN','kind':'Official programme search','note':'Search Italian higher education courses by subject, university, degree level and language.'},
  {'name':'Universitaly · First steps in Italy','url':'https://www.universitaly.it/en/first-steps','kind':'Application guidance','note':'Review programme selection, entry requirements and pre-enrolment steps.'},
 ],
 'turkiye': [
  {'name':'Study in Türkiye','url':'https://www.studyinturkiye.gov.tr/','kind':'Study portal','note':'Explore higher education institutions and study opportunities in Türkiye.'},
  {'name':'Türkiye Scholarships','url':'https://www.turkiyeburslari.gov.tr/','kind':'Government scholarships','note':'Check current scholarship levels, eligibility and application announcements.'},
 ],
 'global-multiple-destinations': [
  {'name':'Erasmus+ opportunities','url':'https://erasmus-plus.ec.europa.eu/opportunities','kind':'International programme','note':'Explore education, training and mobility opportunities supported by the European Union.'},
  {'name':'Erasmus Mundus Joint Masters','url':'https://erasmus-plus.ec.europa.eu/opportunities/individuals/students/erasmus-mundus-joint-masters','kind':'Joint masters scholarships','note':'Check participating programmes, scholarship conditions and application links.'},
 ],
}

GLOBAL_EMPLOYMENT_RESOURCES = [
 {'name':'EURES — European Job Mobility Portal','url':'https://eures.europa.eu/index_en','kind':'European public employment network','note':'Search published vacancies and check each vacancy’s work-authorisation requirements.'},
 {'name':'United Nations Careers','url':'https://careers.un.org/','kind':'International organisation careers','note':'Review each position’s nationality, education, experience and duty-station requirements.'},
 {'name':'WHO Careers','url':'https://www.who.int/careers','kind':'International organisation careers','note':'Check current job descriptions, contract types and eligibility on the official vacancy.'},
 {'name':'EURAXESS Jobs & Opportunities','url':'https://euraxess.ec.europa.eu/jobs','kind':'Research and academic careers','note':'Explore research roles and fellowship opportunities; verify host-country work rules.'},
]

GLOBAL_GUIDES = {
 'study-abroad-for-kenyans': {
  'title':'Study Abroad for Kenyans','kicker':'KENYAN APPLICANT GUIDE',
  'description':'A practical guide for Kenyan students comparing overseas universities, courses, admission requirements, scholarships, funding and student visa steps.',
  'intro':'Compare a course and destination, confirm the entry rules with the university, then prepare your funding and application documents.',
  'steps':[
   ('Choose a course and level','Decide whether you are applying for a diploma, undergraduate degree, postgraduate degree, doctorate, exchange or short programme.'),
   ('Check academic eligibility','Compare your KCSE, diploma, degree or other qualifications with the exact university entry requirements. Ask the admissions office when equivalency is unclear.'),
   ('Compare the full cost','Check tuition, accommodation, living expenses, insurance, travel, application charges and proof-of-funds requirements.'),
   ('Find funding','Check university awards, government scholarships, foundations and subject-specific funding. Confirm whether Kenyan applicants are eligible.'),
   ('Apply through the official route','Submit through the university or recognised national application portal. Keep copies of every submission and deadline.'),
   ('Arrange immigration and travel','After an offer, follow the destination government’s current student visa process and confirm health, housing and arrival requirements.'),
  ],
  'notes':['A Kenya Schools interest profile is not an admission or visa application.','Never pay a personal account for a promised admission, scholarship or visa. Verify the provider and official payment instructions.'],
 },
 'scholarships-for-kenyan-students': {
  'title':'Scholarships for Kenyan Students','kicker':'FUNDING DISCOVERY',
  'description':'Find official scholarship routes for Kenyan students considering undergraduate, masters, PhD and other international study programmes.',
  'intro':'Start with funding providers that publish their own eligibility, award coverage and deadlines. Then compare the award with your chosen course and university.',
  'steps':[
   ('Select your study level','Undergraduate, postgraduate, doctoral, research, exchange or professional development.'),
   ('Match the country and subject','Some awards are limited by nationality, degree level, academic field or development priority.'),
   ('Check what the award covers','Separate full funding from tuition discounts. Confirm whether travel, accommodation, insurance and living costs are included.'),
   ('Prepare evidence early','Typical requirements can include academic transcripts, certificates, references, a CV, a statement of purpose and proof of language ability. The provider’s list is final.'),
   ('Submit before the official deadline','Use the scholarship provider’s own application portal and save the confirmation.'),
  ],
  'notes':['Scholarship conditions and deadlines change between application rounds. Confirm the current round on the official provider website.'],
 },
 'study-abroad-courses': {
  'title':'Study Abroad Courses and Programmes','kicker':'COURSE DISCOVERY',
  'description':'Explore overseas university courses for Kenyan applicants, compare degree levels and check programme language, entry requirements, costs and accreditation.',
  'intro':'Choose the subject first, then compare the programme content and entry requirements at each institution.',
  'steps':[
   ('Choose a subject','Compare computing and information technology, engineering, business, health sciences, education, law, agriculture, arts and social sciences.'),
   ('Choose a qualification','Check diploma, bachelor’s, master’s, doctoral, foundation and short-course routes.'),
   ('Compare the actual curriculum','Read modules, practical components, placements, research requirements and teaching language—not only the course title.'),
   ('Confirm recognition and progression','Ask the relevant professional or academic body in Kenya whether the qualification meets your intended recognition or registration route.'),
   ('Check cost and funding','Compare tuition, living costs and eligible scholarships for the exact intake and course.'),
  ],
  'notes':['A course appearing in a search portal does not itself confirm admission, professional recognition or a student visa.'],
 },
 'study-abroad-universities': {
  'title':'Universities Abroad for Kenyan Students','kicker':'UNIVERSITY DISCOVERY',
  'description':'Discover overseas universities and official national course portals, then compare recognition, campus, course requirements, tuition and scholarships.',
  'intro':'Use recognised national portals and university admissions pages to build a shortlist based on your course, budget and entry qualifications.',
  'steps':[
   ('Shortlist by course','Start with your intended subject and qualification level; then compare programmes at institutions in your preferred countries.'),
   ('Check recognition','Confirm that the institution and programme are recognised by the relevant authority in the destination country and, where needed, in Kenya.'),
   ('Check the campus and delivery','Confirm the teaching campus, full-time or online delivery, teaching language and any compulsory placements.'),
   ('Contact admissions directly','Ask the university to assess your Kenyan qualifications and provide a written fee and entry requirement breakdown.'),
  ],
  'notes':['Use the official university website to confirm campus, accreditation, fees, admissions and the exact programme before paying any application fee.'],
 },
 'international-opportunities-for-kenyans': {
  'title':'International Opportunities for Kenyans','kicker':'GLOBAL OPPORTUNITY DISCOVERY','pathway':'study',
  'description':'Explore verified study, scholarship, fellowship, internship and international opportunity listings for eligible Kenyan applicants.',
  'intro':'Choose your goal, review opportunities that match your profile and apply through the original provider.',
  'steps':[
   ('Choose your pathway','Select study, scholarship, research, internship or overseas employment.'),
   ('Check eligibility','Review nationality, qualifications, experience, age limits, funding and destination requirements.'),
   ('Apply with the provider','Use the official application route and confirm deadlines, fees and documents before submitting.'),
  ],
  'notes':['Only listings marked verified have passed the platform’s source review. The final provider decides eligibility and selection.'],
 },
 'overseas-jobs-for-kenyans': {
  'title':'Overseas Jobs for Kenyans','kicker':'INTERNATIONAL CAREER DISCOVERY','pathway':'employment',
  'description':'Find verified international employment opportunities and official career resources for Kenyan applicants, including vacancy, employer and work-authorisation checks.',
  'intro':'Search real vacancies, confirm the employer and work-authorisation route, then apply through the official employer channel.',
  'steps':[
   ('Choose your profession','Set your occupation, qualifications, experience and target countries.'),
   ('Verify the employer and vacancy','Check the original employer website, contract, salary, location and recruitment status.'),
   ('Confirm work permission','Check the destination government’s current visa and work-permit route before accepting an offer.'),
  ],
  'notes':['Never pay a personal account for a promised job, visa or work permit. Verify any recruiter and vacancy before sharing documents or money.'],
 },
}
GLOBAL_PLANS = {
 'basic': {'label':'BASIC','price':600,'countries':1,'scope':'One selected country','credits':5},
 'vip': {'label':'VIP','price':1500,'countries':3,'scope':'Up to three selected countries','credits':5},
 'vvip': {'label':'VVIP','price':2500,'countries':len(GLOBAL_DESTINATIONS),'scope':'All listed destinations','credits':5},
}
GLOBAL_PARTNER_FEES = {
 'institution': {'label':'Universities, colleges & learning institutions','price':30000},
 'sponsor': {'label':'Scholarship sponsors & foundations','price':25000},
 'employer': {'label':'International employers','price':35000},
 'licensed_agency': {'label':'Licensed recruitment agencies','price':50000},
}
GLOBAL_PATHWAYS = {'study':'Study abroad','scholarship':'Scholarship seeker','employment':'Overseas work interest'}

PORTAL_PACKAGES = {
 'basic': {'label':'Essential Website','description':'A professional school website with core information pages.'},
 'standard': {'label':'School Portal','description':'A fuller website with content management and admissions tools.'},
 'advanced': {'label':'Advanced School Portal','description':'A tailored platform with expanded parent, student and operational features.'},
}
PORTAL_FEATURES = [
 ('admissions','Admissions and application forms'),
 ('gallery','Photo and video gallery'),
 ('staff','Staff and teacher directory'),
 ('news','News, notices and events manager'),
 ('downloads','Downloads and document centre'),
 ('parent_login','Parent login area'),
 ('student_login','Student login area'),
 ('results','Results and academic records'),
 ('fees','Fee statements and payment integration'),
 ('sms_whatsapp','SMS / WhatsApp notifications'),
 ('multi_campus','Multi-campus support'),
 ('content_migration','Migration of existing website content'),
]
PORTAL_STATUS = {
 'new':'Request received', 'awaiting_quote':'Quotation being prepared', 'requirements':'Requirements reviewed',
 'approved':'Project approved', 'awaiting_payment':'Awaiting initial deposit',
 'design':'Design and planning', 'development':'Development in progress', 'testing':'Client review and testing',
 'completed':'Completed and handed over', 'on_hold':'Temporarily on hold'
}
# Editable starter estimates, seeded only when a database has never had portal pricing.
# These are initial business estimates, not a payment-provider or signed-quote integration.
PORTAL_STARTER_PRICES = {
 'portal_base_basic':25000, 'portal_base_standard':55000, 'portal_base_advanced':95000,
 'portal_annual_hosting':9000,
 'portal_feature_admissions':6000, 'portal_feature_gallery':3500,
 'portal_feature_staff':3000, 'portal_feature_news':4000,
 'portal_feature_downloads':2500, 'portal_feature_parent_login':12000,
 'portal_feature_student_login':12000, 'portal_feature_results':15000,
 'portal_feature_fees':18000, 'portal_feature_sms_whatsapp':6000,
 'portal_feature_multi_campus':12000, 'portal_feature_content_migration':5000,
 'portal_deposit_percent':50,
}
PORTAL_PRICE_KEYS = {
 'basic':'portal_base_basic','standard':'portal_base_standard','advanced':'portal_base_advanced',
 **{key:'portal_feature_'+key for key,_label in PORTAL_FEATURES},
 'annual_hosting':'portal_annual_hosting'
}
def promotion_price(tier, duration_days):
 try: return PROMOTION_PRICES[tier][int(duration_days)]
 except (KeyError, TypeError, ValueError): return None

# Production must use durable storage. Never silently fall back to the code
# checkout for the database, uploads, backups or session key: that would make
# data appear to vanish on a later deploy/restart. Development may use ./storage.
def _writable_directory(path):
 try:
  path.mkdir(parents=True,exist_ok=True)
  probe=path/f'.schools-write-check-{os.getpid()}'
  fd=os.open(str(probe),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  os.close(fd)
  probe.unlink(missing_ok=True)
  return True
 except OSError:
  return False

configured_data=os.environ.get('DATA_DIR','').strip()
_candidates=[]
if configured_data:
 _configured=Path(configured_data).expanduser().resolve()
 # A previous deployment may have left DATA_DIR=/var/data in Render's
 # environment. On the Free plan this is not a mounted disk, so ignore it.
 if _configured == Path('/var/data') and not _configured.is_mount():
  print('SCHOOLS storage: /var/data is not mounted; using the local application data folder and downloadable backups.')
 else:
  _candidates.append(_configured)
if PROD:
 # Use /var/data only when Render has actually mounted a persistent disk.
 if Path('/var/data').is_mount():
  _candidates.append(Path('/var/data'))
 _candidates.extend([BASE/'storage', Path('/tmp/schools-data')])
else:
 _candidates.append(BASE/'storage')
DATA=None
for _candidate in _candidates:
 _candidate=_candidate.resolve()
 if _writable_directory(_candidate):
  DATA=_candidate
  if _candidate == Path('/var/data'):
   print('SCHOOLS storage: using the mounted Render data disk at /var/data.')
  else:
   print(f'SCHOOLS storage: using the writable local data folder at {_candidate}. Download SQLite, JSON and ZIP backups to keep copies outside Render.')
  break
if DATA is None:
 raise RuntimeError('SCHOOLS cannot find a writable data directory. Check DATA_DIR and the application filesystem permissions.')
UPLOAD=DATA/'uploads'; BACKUP=DATA/'backups'
for folder in (UPLOAD,BACKUP):
 folder.mkdir(parents=True,exist_ok=True)
for folder in (UPLOAD,BACKUP):
 folder.mkdir(parents=True,exist_ok=True)
PORT=int(os.environ.get('PORT','10000'))
# The custom domain is the public canonical origin. Override only when deploying a deliberate staging copy.
SITE=(os.environ.get('CANONICAL_SITE_URL') or ('https://kenyanschools.co.ke' if PROD else f'http://localhost:{PORT}')).rstrip('/')
# Separate commercial site for school websites, portals and custom digital systems.
PORTALS_SITE_URL='https://portal.kenyanschools.co.ke'
PORTALS_SCHOOL_PORTALS_URL=PORTALS_SITE_URL+'/school-portals'
ADMIN_USERNAME=os.environ.get('ADMIN_USERNAME','admin')
ADMIN_PASSWORD=os.environ.get('ADMIN_PASSWORD','')
if PROD and (not ADMIN_USERNAME or not ADMIN_PASSWORD):
 raise RuntimeError('Set ADMIN_USERNAME and ADMIN_PASSWORD in Render environment variables.')
ADMIN_PASSWORD_HASH=bcrypt.hashpw(ADMIN_PASSWORD.encode(),bcrypt.gensalt()) if ADMIN_PASSWORD else None

def load_persistent_session_key(path):
 key_path=path/'.schools-session-key'
 try:
  fd=os.open(str(key_path),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  key=secrets.token_bytes(64)
  with os.fdopen(fd,'wb') as handle:
   handle.write(key); handle.flush(); os.fsync(handle.fileno())
  return key
 except FileExistsError:
  key=key_path.read_bytes()
  if len(key)<32:
   raise RuntimeError('The stored session key is invalid. Restore a valid session key in the active data folder.')
  return key

app=Flask(__name__,static_folder='static',static_url_path='')
# Compress HTML, CSS, JavaScript, JSON and XML responses to reduce mobile data use.
# Gzip is universally supported; immutable versioned assets remain cacheable.
app.config.update(COMPRESS_ALGORITHM=['gzip'],COMPRESS_MIN_SIZE=500,COMPRESS_LEVEL=6)
Compress(app)
def current_site():
 # Never emit Render's generated hostname or the www alias into canonical tags,
 # JSON-LD, QR codes, Open Graph URLs or sitemaps in production.
 return SITE if PROD else (request.host_url.rstrip('/') if has_request_context() else SITE)
app.wsgi_app=ProxyFix(app.wsgi_app,x_for=1,x_proto=1,x_host=1)
app.secret_key=load_persistent_session_key(DATA)
referral_serializer=URLSafeTimedSerializer(app.secret_key,salt='kenya-schools-referral-v1')
app.config.update(SESSION_TYPE='filesystem',SESSION_FILE_DIR=str(DATA/'flask_sessions'),SESSION_PERMANENT=True,PERMANENT_SESSION_LIFETIME=timedelta(hours=8),SESSION_COOKIE_NAME='schools.admin',SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax',SESSION_COOKIE_SECURE=PROD,SESSION_USE_SIGNER=True,MAX_CONTENT_LENGTH=800*1024*1024)
Path(app.config['SESSION_FILE_DIR']).mkdir(parents=True,exist_ok=True)
Session(app)
limiter=Limiter(get_remote_address,app=app,default_limits=[])
DB=DATA/'schools.sqlite'
print(f'SCHOOLS database path: {DB}')
# Serialize database connections with a restore swap. Render is configured with
# one Gunicorn worker; the re-entrant lock also protects the eight request threads.
DB_LOCK=threading.RLock()

@contextmanager
def conn():
 with DB_LOCK:
  c=sqlite3.connect(DB,timeout=30)
  c.row_factory=sqlite3.Row
  c.execute('PRAGMA foreign_keys=ON')
  c.execute('PRAGMA busy_timeout=30000')
  try:
   yield c
   c.commit()
  except Exception:
   c.rollback()
   raise
  finally:
   c.close()
SCHEMA=r'''
  CREATE TABLE IF NOT EXISTS schools (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    slug TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL DEFAULT 'school',
    ownership TEXT DEFAULT '',
    levels TEXT DEFAULT '',
    county TEXT DEFAULT '',
    sub_county TEXT DEFAULT '',
    constituency TEXT DEFAULT '',
    town TEXT DEFAULT '',
    accommodation TEXT DEFAULT '',
    gender TEXT DEFAULT '',
    curriculum TEXT DEFAULT '',
    senior_school_cluster TEXT DEFAULT '',
    fees_range TEXT DEFAULT '',
    fees_min_kes INTEGER NOT NULL DEFAULT 0,
    fees_max_kes INTEGER NOT NULL DEFAULT 0,
    fee_period TEXT DEFAULT '',
    fees_source_url TEXT DEFAULT '',
    fees_updated_at TEXT DEFAULT '',
    student_teacher_ratio TEXT DEFAULT '',
    transport_routes TEXT DEFAULT '',
    pathways TEXT DEFAULT '',
    address TEXT DEFAULT '',
    latitude REAL,
    longitude REAL,
    phone TEXT DEFAULT '',
    whatsapp TEXT DEFAULT '',
    email TEXT DEFAULT '',
    website TEXT DEFAULT '',
    description TEXT DEFAULT '',
    logo_path TEXT DEFAULT '',
    cover_path TEXT DEFAULT '',
    video_url TEXT DEFAULT '',
    trust_status TEXT NOT NULL DEFAULT 'unverified',
    profile_verified_at TEXT DEFAULT '',
    promotion_tier TEXT NOT NULL DEFAULT 'none',
    status TEXT NOT NULL DEFAULT 'pending',
    source_note TEXT DEFAULT '',
    is_seeded INTEGER NOT NULL DEFAULT 0,
    views INTEGER NOT NULL DEFAULT 0,
    posted_at TEXT DEFAULT '',
    expires_at TEXT DEFAULT '',
    last_renewed_at TEXT DEFAULT '',
    last_featured_at TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
  );

  CREATE TABLE IF NOT EXISTS properties (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    property_type TEXT DEFAULT 'Hostel',
    institution TEXT DEFAULT '',
    county TEXT DEFAULT '',
    town TEXT DEFAULT '',
    price TEXT DEFAULT '',
    contact TEXT DEFAULT '',
    description TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL
  );

  CREATE TABLE IF NOT EXISTS enquiries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    school_id INTEGER,
    name TEXT NOT NULL,
    email TEXT DEFAULT '',
    phone TEXT DEFAULT '',
    message TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (school_id) REFERENCES schools(id)
  );

  CREATE TABLE IF NOT EXISTS admin_errors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    level TEXT NOT NULL DEFAULT 'error',
    message TEXT NOT NULL,
    route TEXT DEFAULT '',
    stack TEXT DEFAULT '',
    created_at TEXT NOT NULL
  );

  CREATE TABLE IF NOT EXISTS audit_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action TEXT NOT NULL,
    record_type TEXT DEFAULT '',
    record_id INTEGER,
    detail TEXT DEFAULT '',
    created_at TEXT NOT NULL
  );

  CREATE TABLE IF NOT EXISTS sessions (
    sid TEXT PRIMARY KEY,
    sess TEXT NOT NULL,
    expires_at INTEGER NOT NULL
  );

  CREATE TABLE IF NOT EXISTS visitor_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    path TEXT NOT NULL,
    visitor_key TEXT NOT NULL,
    user_agent TEXT DEFAULT '',
    referrer TEXT DEFAULT '',
    created_at TEXT NOT NULL
  );
  CREATE TABLE IF NOT EXISTS site_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL DEFAULT ''
  );
  CREATE TABLE IF NOT EXISTS contact_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT DEFAULT '',
    phone TEXT DEFAULT '',
    subject TEXT DEFAULT '',
    message TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'new',
    created_at TEXT NOT NULL
  );
  CREATE TABLE IF NOT EXISTS message_replies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_type TEXT NOT NULL CHECK(message_type IN ('enquiry','portal','contact')),
    message_id INTEGER NOT NULL,
    channel TEXT NOT NULL CHECK(channel IN ('email','whatsapp')),
    recipient TEXT NOT NULL DEFAULT '',
    reply_text TEXT NOT NULL,
    created_at TEXT NOT NULL
  );
  CREATE INDEX IF NOT EXISTS idx_message_replies_lookup ON message_replies(message_type,message_id,created_at);
  CREATE TABLE IF NOT EXISTS customer_accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT DEFAULT '',
    phone TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(phone)
  );
  CREATE TABLE IF NOT EXISTS payment_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id INTEGER,
    purpose TEXT NOT NULL,
    tier TEXT DEFAULT '',
    duration_days INTEGER NOT NULL DEFAULT 30,
    amount TEXT DEFAULT '',
    reference TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',
    paid_at TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY(account_id) REFERENCES customer_accounts(id)
  );

  CREATE TABLE IF NOT EXISTS portal_enquiries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    contact_name TEXT NOT NULL,
    institution TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT DEFAULT '',
    message TEXT DEFAULT '',
    created_at TEXT NOT NULL
  );


  CREATE TABLE IF NOT EXISTS message_thread_replies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_type TEXT NOT NULL CHECK(message_type IN ('enquiry','portal','contact')),
    message_id INTEGER NOT NULL,
    sender_type TEXT NOT NULL CHECK(sender_type IN ('admin','visitor')),
    reply_text TEXT NOT NULL,
    edited_at TEXT DEFAULT '',
    created_at TEXT NOT NULL
  );
  CREATE INDEX IF NOT EXISTS idx_message_thread_lookup ON message_thread_replies(message_type,message_id,created_at);
  CREATE TABLE IF NOT EXISTS message_access (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_type TEXT NOT NULL CHECK(message_type IN ('enquiry','portal','contact')),
    message_id INTEGER NOT NULL,
    token_hash TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    UNIQUE(message_type,message_id)
  );
  CREATE TABLE IF NOT EXISTS site_ads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    subtitle TEXT DEFAULT '',
    image_path TEXT DEFAULT '',
    target_url TEXT NOT NULL,
    slot TEXT NOT NULL CHECK(slot IN ('left','right')),
    sort_order INTEGER NOT NULL DEFAULT 0,
    active INTEGER NOT NULL DEFAULT 1,
    starts_at TEXT DEFAULT '',
    ends_at TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
  );
  CREATE TABLE IF NOT EXISTS site_ad_clicks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ad_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(ad_id) REFERENCES site_ads(id) ON DELETE CASCADE
  );
  CREATE INDEX IF NOT EXISTS idx_site_ad_clicks_ad ON site_ad_clicks(ad_id,created_at);
  CREATE TABLE IF NOT EXISTS site_ad_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ad_id INTEGER NOT NULL,
    action TEXT NOT NULL,
    before_json TEXT DEFAULT '',
    after_json TEXT DEFAULT '',
    changed_by TEXT DEFAULT 'admin',
    created_at TEXT NOT NULL
  );
  CREATE INDEX IF NOT EXISTS idx_site_ad_versions_ad ON site_ad_versions(ad_id,created_at DESC);
  CREATE TABLE IF NOT EXISTS site_ad_impressions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ad_id INTEGER NOT NULL,
    slot TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
  );
  CREATE INDEX IF NOT EXISTS idx_site_ad_impressions_ad ON site_ad_impressions(ad_id,created_at);
  CREATE TABLE IF NOT EXISTS site_ad_scenes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ad_id INTEGER NOT NULL,
    title TEXT DEFAULT '',
    subtitle TEXT DEFAULT '',
    image_path TEXT DEFAULT '',
    video_path TEXT DEFAULT '',
    target_url TEXT DEFAULT '',
    duration_seconds INTEGER NOT NULL DEFAULT 8,
    sort_order INTEGER NOT NULL DEFAULT 0,
    transition TEXT NOT NULL DEFAULT 'fade',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(ad_id) REFERENCES site_ads(id) ON DELETE CASCADE
  );
  CREATE INDEX IF NOT EXISTS idx_site_ad_scenes_order ON site_ad_scenes(ad_id,sort_order,id);
  CREATE TABLE IF NOT EXISTS school_claim_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    school_id INTEGER NOT NULL,
    contact_name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL,
    email TEXT DEFAULT '',
    evidence_url TEXT DEFAULT '',
    message TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')),
    created_at TEXT NOT NULL,
    reviewed_at TEXT DEFAULT '',
    FOREIGN KEY(school_id) REFERENCES schools(id) ON DELETE CASCADE
  );
  CREATE INDEX IF NOT EXISTS idx_school_claim_status ON school_claim_requests(status,created_at);
  CREATE TABLE IF NOT EXISTS school_claim_passwords (
    claim_id INTEGER PRIMARY KEY, password_hash TEXT NOT NULL, created_at TEXT NOT NULL,
    FOREIGN KEY(claim_id) REFERENCES school_claim_requests(id) ON DELETE CASCADE
  );
  CREATE TABLE IF NOT EXISTS school_owner_accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT, school_id INTEGER NOT NULL UNIQUE,
    phone TEXT NOT NULL, email TEXT DEFAULT '', password_hash TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL, last_login_at TEXT DEFAULT '',
    FOREIGN KEY(school_id) REFERENCES schools(id) ON DELETE CASCADE
  );
  CREATE INDEX IF NOT EXISTS idx_school_owner_phone ON school_owner_accounts(phone,active);
  CREATE TABLE IF NOT EXISTS school_owner_update_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT, school_id INTEGER NOT NULL, owner_id INTEGER NOT NULL,
    changes_json TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL,
    reviewed_at TEXT DEFAULT '', FOREIGN KEY(school_id) REFERENCES schools(id) ON DELETE CASCADE,
    FOREIGN KEY(owner_id) REFERENCES school_owner_accounts(id) ON DELETE CASCADE
  );
  CREATE TABLE IF NOT EXISTS school_intake_notices (
    id INTEGER PRIMARY KEY AUTOINCREMENT, school_id INTEGER NOT NULL, owner_id INTEGER NOT NULL,
    title TEXT NOT NULL, body TEXT NOT NULL, start_date TEXT DEFAULT '', end_date TEXT DEFAULT '',
    application_url TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL,
    reviewed_at TEXT DEFAULT '', FOREIGN KEY(school_id) REFERENCES schools(id) ON DELETE CASCADE,
    FOREIGN KEY(owner_id) REFERENCES school_owner_accounts(id) ON DELETE CASCADE
  );

  CREATE TABLE IF NOT EXISTS institution_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    school_id INTEGER NOT NULL,
    reviewer_name TEXT NOT NULL,
    relationship TEXT NOT NULL DEFAULT 'Other',
    rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
    review_text TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')),
    created_at TEXT NOT NULL,
    moderated_at TEXT DEFAULT '',
    FOREIGN KEY (school_id) REFERENCES schools(id) ON DELETE CASCADE
  );
  CREATE TABLE IF NOT EXISTS referral_partners (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    phone TEXT NOT NULL UNIQUE,
    email TEXT DEFAULT '',
    code TEXT NOT NULL UNIQUE,
    dashboard_token_hash TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','paused')),
    created_at TEXT NOT NULL
  );

  CREATE TABLE IF NOT EXISTS school_referrals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    referrer_id INTEGER NOT NULL,
    school_id INTEGER NOT NULL UNIQUE,
    account_id INTEGER UNIQUE,
    referral_code TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'registered' CHECK(status IN ('registered','converted','disqualified')),
    created_at TEXT NOT NULL,
    converted_at TEXT DEFAULT '',
    FOREIGN KEY(referrer_id) REFERENCES referral_partners(id),
    FOREIGN KEY(school_id) REFERENCES schools(id) ON DELETE CASCADE,
    FOREIGN KEY(account_id) REFERENCES customer_accounts(id)
  );

  CREATE TABLE IF NOT EXISTS referral_rewards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    referral_id INTEGER NOT NULL UNIQUE,
    payment_record_id INTEGER NOT NULL UNIQUE,
    amount_kes INTEGER NOT NULL DEFAULT 1000 CHECK(amount_kes=1000),
    status TEXT NOT NULL DEFAULT 'pending_clearance' CHECK(status IN ('pending_clearance','payable','paid','void','reversal_review')),
    earned_at TEXT NOT NULL,
    available_at TEXT NOT NULL,
    paid_at TEXT DEFAULT '',
    payout_reference TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    FOREIGN KEY(referral_id) REFERENCES school_referrals(id),
    FOREIGN KEY(payment_record_id) REFERENCES payment_records(id)
  );
'''
def migrate_schema(c):
 # This helper is local because the schema migration runs during module import,
 # before the general now() helper is defined below.
 migration_timestamp=datetime.now(timezone.utc).isoformat()
 c.execute('PRAGMA journal_mode=WAL')
 c.executescript(SCHEMA)
 # One-time style uplift for the requested Screen 01 global-opportunity messages.
 # Only legacy fade-up/default rows are changed; deliberate editor choices remain intact.
 # Global Opportunities tables are additive. Existing school, photo, advert,
 # owner and payment tables are deliberately left untouched.
 c.executescript("""
 CREATE TABLE IF NOT EXISTS global_applicant_intakes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  reference TEXT NOT NULL UNIQUE,
  full_name TEXT NOT NULL,
  email TEXT NOT NULL,
  phone TEXT NOT NULL,
  pathway TEXT NOT NULL,
  highest_qualification TEXT DEFAULT '',
  qualification_subject TEXT DEFAULT '',
  target_course_or_role TEXT DEFAULT '',
  experience_level TEXT DEFAULT '',
  english_level TEXT DEFAULT '',
  funding_need TEXT DEFAULT '',
  preferred_start TEXT DEFAULT '',
  preferred_countries_json TEXT NOT NULL DEFAULT '[]',
  plan_interest TEXT DEFAULT '',
  consent_at TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'new',
  admin_note TEXT DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  acquisition_source TEXT DEFAULT '',
  acquisition_landing_path TEXT DEFAULT '',
  acquisition_referrer_host TEXT DEFAULT '',
  acquisition_utm_source TEXT DEFAULT '',
  acquisition_utm_medium TEXT DEFAULT '',
  acquisition_utm_campaign TEXT DEFAULT '',
  acquisition_recorded_at TEXT DEFAULT ''
 );
 CREATE INDEX IF NOT EXISTS idx_global_applicants_status ON global_applicant_intakes(status,created_at);
 CREATE INDEX IF NOT EXISTS idx_global_applicants_pathway ON global_applicant_intakes(pathway,created_at);
 CREATE TABLE IF NOT EXISTS global_provider_requests (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  reference TEXT NOT NULL UNIQUE,
  organisation_name TEXT NOT NULL,
  provider_type TEXT NOT NULL,
  country TEXT NOT NULL,
  contact_name TEXT NOT NULL,
  official_email TEXT NOT NULL,
  official_phone TEXT NOT NULL,
  website TEXT DEFAULT '',
  registration_reference TEXT DEFAULT '',
  offer_type TEXT NOT NULL,
  offer_summary TEXT NOT NULL,
  consent_at TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'pending',
  admin_note TEXT DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
 );
 CREATE INDEX IF NOT EXISTS idx_global_providers_status ON global_provider_requests(status,created_at);
 CREATE TABLE IF NOT EXISTS global_provider_accounts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  provider_request_id INTEGER NOT NULL UNIQUE,
  email TEXT NOT NULL UNIQUE COLLATE NOCASE,
  password_hash BLOB NOT NULL,
  active INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL,
  last_login_at TEXT DEFAULT '',
  FOREIGN KEY(provider_request_id) REFERENCES global_provider_requests(id) ON DELETE CASCADE
 );
 CREATE INDEX IF NOT EXISTS idx_global_provider_accounts_email ON global_provider_accounts(email);
 CREATE TABLE IF NOT EXISTS global_opportunities (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  provider_request_id INTEGER,
  provider_name TEXT NOT NULL,
  title TEXT NOT NULL,
  opportunity_type TEXT NOT NULL,
  country TEXT NOT NULL,
  institution_or_employer TEXT NOT NULL,
  programme_or_role TEXT DEFAULT '',
  study_level TEXT DEFAULT '',
  field_or_sector TEXT DEFAULT '',
  funding_or_salary TEXT DEFAULT '',
  eligibility_summary TEXT NOT NULL,
  deadline TEXT DEFAULT '',
  official_url TEXT NOT NULL,
  summary TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'draft',
  verified_by TEXT DEFAULT '',
  verified_at TEXT DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  FOREIGN KEY(provider_request_id) REFERENCES global_provider_requests(id) ON DELETE SET NULL
 );
 CREATE INDEX IF NOT EXISTS idx_global_opportunities_public ON global_opportunities(status,country,opportunity_type,deadline);
 CREATE TABLE IF NOT EXISTS global_service_audit (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  action TEXT NOT NULL,
  record_type TEXT NOT NULL,
  record_id INTEGER,
  detail TEXT DEFAULT '',
  created_at TEXT NOT NULL
 );
 CREATE INDEX IF NOT EXISTS idx_global_service_audit_created ON global_service_audit(created_at);
 """)
 # Release 22: additive global-opportunities engine and applicant account security.
 c.executescript("""
 CREATE TABLE IF NOT EXISTS global_matches (
  id INTEGER PRIMARY KEY AUTOINCREMENT, applicant_id INTEGER NOT NULL, opportunity_id INTEGER NOT NULL,
  match_score INTEGER NOT NULL DEFAULT 0, match_reason TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'pending_review', created_at TEXT NOT NULL, reviewed_at TEXT DEFAULT '', notified_at TEXT DEFAULT '',
  UNIQUE(applicant_id,opportunity_id),
  FOREIGN KEY(applicant_id) REFERENCES global_applicant_intakes(id) ON DELETE CASCADE,
  FOREIGN KEY(opportunity_id) REFERENCES global_opportunities(id) ON DELETE CASCADE
 );
 CREATE INDEX IF NOT EXISTS idx_global_matches_review ON global_matches(status,created_at);
 CREATE INDEX IF NOT EXISTS idx_global_matches_applicant ON global_matches(applicant_id,status);
 CREATE TABLE IF NOT EXISTS global_payment_requests (
  id INTEGER PRIMARY KEY AUTOINCREMENT, applicant_id INTEGER NOT NULL, request_reference TEXT NOT NULL UNIQUE,
  plan_code TEXT NOT NULL, amount_kes INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'requested',
  payment_method TEXT NOT NULL DEFAULT 'manual', submitted_reference TEXT DEFAULT '', applicant_note TEXT DEFAULT '',
  admin_note TEXT DEFAULT '', created_at TEXT NOT NULL, submitted_at TEXT DEFAULT '', confirmed_at TEXT DEFAULT '', reviewed_by TEXT DEFAULT '',
  FOREIGN KEY(applicant_id) REFERENCES global_applicant_intakes(id) ON DELETE CASCADE
 );
 CREATE INDEX IF NOT EXISTS idx_global_payments_status ON global_payment_requests(status,created_at);
 CREATE TABLE IF NOT EXISTS global_feed_sources (
  id INTEGER PRIMARY KEY AUTOINCREMENT, source_name TEXT NOT NULL, feed_url TEXT NOT NULL, country TEXT NOT NULL,
  opportunity_type TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, last_checked_at TEXT DEFAULT '',
  last_success_at TEXT DEFAULT '', last_error TEXT DEFAULT '', items_imported INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL
 );
 CREATE TABLE IF NOT EXISTS global_notifications (
  id INTEGER PRIMARY KEY AUTOINCREMENT, applicant_id INTEGER NOT NULL, match_id INTEGER, channel TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'queued', recipient TEXT DEFAULT '', subject TEXT DEFAULT '', detail TEXT DEFAULT '',
  created_at TEXT NOT NULL, sent_at TEXT DEFAULT '',
  FOREIGN KEY(applicant_id) REFERENCES global_applicant_intakes(id) ON DELETE CASCADE,
  FOREIGN KEY(match_id) REFERENCES global_matches(id) ON DELETE SET NULL
 );
 CREATE INDEX IF NOT EXISTS idx_global_notifications_status ON global_notifications(status,created_at);
 CREATE TABLE IF NOT EXISTS institution_discovery_sources (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, url TEXT NOT NULL UNIQUE, source_type TEXT NOT NULL DEFAULT 'official_register', status TEXT NOT NULL DEFAULT 'active', last_checked TEXT DEFAULT '', last_success TEXT DEFAULT '', last_error TEXT DEFAULT '', created_at TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS institution_discovery_candidates (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, slug TEXT DEFAULT '', category TEXT NOT NULL DEFAULT 'school', county TEXT DEFAULT '', town TEXT DEFAULT '', website TEXT DEFAULT '', source_url TEXT DEFAULT '', source_name TEXT DEFAULT '', confidence INTEGER NOT NULL DEFAULT 30, status TEXT NOT NULL DEFAULT 'new', discovered_at TEXT NOT NULL, last_seen_at TEXT NOT NULL, review_note TEXT DEFAULT '', published_school_id INTEGER, UNIQUE(name,source_url));
 CREATE INDEX IF NOT EXISTS idx_institution_candidates_status ON institution_discovery_candidates(status,discovered_at);
 CREATE TABLE IF NOT EXISTS institution_discovery_searches (query TEXT PRIMARY KEY, last_started_at TEXT NOT NULL, last_finished_at TEXT DEFAULT '', found_count INTEGER NOT NULL DEFAULT 0, error_count INTEGER NOT NULL DEFAULT 0);
 CREATE TABLE IF NOT EXISTS global_engine_runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT, run_type TEXT NOT NULL DEFAULT 'scheduled', status TEXT NOT NULL DEFAULT 'running',
  feeds_checked INTEGER NOT NULL DEFAULT 0, items_imported INTEGER NOT NULL DEFAULT 0, matches_created INTEGER NOT NULL DEFAULT 0,
  errors_count INTEGER NOT NULL DEFAULT 0, summary TEXT DEFAULT '', started_at TEXT NOT NULL, finished_at TEXT DEFAULT ''
 );
 CREATE TABLE IF NOT EXISTS global_recovery_tokens (
  id INTEGER PRIMARY KEY AUTOINCREMENT, applicant_id INTEGER NOT NULL, token_hash TEXT NOT NULL UNIQUE,
  purpose TEXT NOT NULL, expires_at TEXT NOT NULL, used_at TEXT DEFAULT '', created_at TEXT NOT NULL,
  FOREIGN KEY(applicant_id) REFERENCES global_applicant_intakes(id) ON DELETE CASCADE
 );
 CREATE INDEX IF NOT EXISTS idx_global_recovery_applicant ON global_recovery_tokens(applicant_id,expires_at);
 CREATE TABLE IF NOT EXISTS global_application_requests (
  id INTEGER PRIMARY KEY AUTOINCREMENT, applicant_id INTEGER NOT NULL, match_id INTEGER NOT NULL,
  request_reference TEXT NOT NULL UNIQUE, status TEXT NOT NULL DEFAULT 'received', applicant_note TEXT DEFAULT '',
  admin_note TEXT DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  UNIQUE(applicant_id,match_id),
  FOREIGN KEY(applicant_id) REFERENCES global_applicant_intakes(id) ON DELETE CASCADE,
  FOREIGN KEY(match_id) REFERENCES global_matches(id) ON DELETE CASCADE
 );
 CREATE INDEX IF NOT EXISTS idx_global_application_requests_status ON global_application_requests(status,created_at);
 CREATE TABLE IF NOT EXISTS institution_suggestions (
  id INTEGER PRIMARY KEY AUTOINCREMENT, institution_name TEXT NOT NULL, category TEXT NOT NULL,
  ownership TEXT DEFAULT 'Unconfirmed', county TEXT NOT NULL, town TEXT DEFAULT '',
  website TEXT DEFAULT '', source_url TEXT DEFAULT '', details TEXT DEFAULT '',
  submitter_name TEXT DEFAULT '', submitter_email TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'pending',
  admin_note TEXT DEFAULT '', created_at TEXT NOT NULL, reviewed_at TEXT DEFAULT '', published_school_id INTEGER
 );
 CREATE INDEX IF NOT EXISTS idx_institution_suggestions_status ON institution_suggestions(status,created_at);
 CREATE TABLE IF NOT EXISTS institution_update_suggestions (
  id INTEGER PRIMARY KEY AUTOINCREMENT, school_id INTEGER NOT NULL, submitter_name TEXT DEFAULT '',
  submitter_email TEXT DEFAULT '', changes_json TEXT NOT NULL, evidence_url TEXT DEFAULT '',
  source_note TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')),
  admin_note TEXT DEFAULT '', created_at TEXT NOT NULL, reviewed_at TEXT DEFAULT '',
  FOREIGN KEY(school_id) REFERENCES schools(id) ON DELETE CASCADE
 );
 CREATE INDEX IF NOT EXISTS idx_institution_update_suggestions_status ON institution_update_suggestions(status,created_at);
 CREATE TABLE IF NOT EXISTS leadership_authority_references (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  organisation_name TEXT NOT NULL,
  organisation_type TEXT NOT NULL CHECK(organisation_type IN ('school','university','education_organisation','publisher','other')),
  reference_type TEXT NOT NULL CHECK(reference_type IN ('website_link','citation','partnership','media_mention','event_or_membership','other')),
  reference_title TEXT NOT NULL,
  reference_url TEXT NOT NULL UNIQUE,
  status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','verified','rejected')),
  evidence_note TEXT DEFAULT '',
  admin_note TEXT DEFAULT '',
  added_at TEXT NOT NULL,
  verified_at TEXT DEFAULT ''
 );
 CREATE INDEX IF NOT EXISTS idx_leadership_authority_status ON leadership_authority_references(status,organisation_type,added_at);
 """)
 c.execute("INSERT OR IGNORE INTO institution_discovery_sources(name,url,source_type,status,created_at) VALUES(?,?,?,?,?)",('TVETA official accredited institutions register','https://tveta.go.ke/accredited-institutions','official_register','active',migration_timestamp))
 c.execute("INSERT OR IGNORE INTO institution_discovery_sources(name,url,source_type,status,created_at) VALUES(?,?,?,?,?)",('Commission for University Education — university status register','https://www.cue.or.ke/index.php?Itemid=189&id=21&option=com_content&view=article','official_register','active',migration_timestamp))
 c.execute("INSERT OR IGNORE INTO institution_discovery_sources(name,url,source_type,status,created_at) VALUES(?,?,?,?,?)",('Commission for University Education — approved university list (November 2026)','https://www.cue.or.ke/index.php?Itemid=492&id=81&option=com_phocadownload&view=category','official_register','active',migration_timestamp))
 _global_additions={
  'global_applicant_intakes': {
   'account_id': "TEXT DEFAULT ''", 'password_hash': "BLOB", 'security_question': "TEXT DEFAULT ''",
   'security_answer_hash': "BLOB", 'login_failed_attempts': "INTEGER NOT NULL DEFAULT 0",
   'login_locked_until': "TEXT DEFAULT ''", 'recovery_failed_attempts': "INTEGER NOT NULL DEFAULT 0",
   'recovery_locked_until': "TEXT DEFAULT ''", 'admin_recovery_hash': "TEXT DEFAULT ''",
   'admin_recovery_expires_at': "TEXT DEFAULT ''", 'grade_or_result': "TEXT DEFAULT ''",
   'budget_range': "TEXT DEFAULT ''", 'budget_comfort_kes': "INTEGER NOT NULL DEFAULT 0", 'budget_max_kes': "INTEGER NOT NULL DEFAULT 0", 'budget_basis': "TEXT NOT NULL DEFAULT 'annual'", 'monitoring_status': "TEXT NOT NULL DEFAULT 'awaiting_review'",
   'plan_code': "TEXT DEFAULT ''", 'payment_state': "TEXT NOT NULL DEFAULT 'not_requested'",
   'monitoring_starts_at': "TEXT DEFAULT ''", 'monitoring_ends_at': "TEXT DEFAULT ''",
   'credits_total': "INTEGER NOT NULL DEFAULT 0", 'credits_used': "INTEGER NOT NULL DEFAULT 0",
   'last_match_check_at': "TEXT DEFAULT ''", 'admin_approved_at': "TEXT DEFAULT ''",
   'acquisition_source': "TEXT DEFAULT ''", 'acquisition_landing_path': "TEXT DEFAULT ''",
   'acquisition_referrer_host': "TEXT DEFAULT ''", 'acquisition_utm_source': "TEXT DEFAULT ''",
   'acquisition_utm_medium': "TEXT DEFAULT ''", 'acquisition_utm_campaign': "TEXT DEFAULT ''",
   'acquisition_recorded_at': "TEXT DEFAULT ''"
  },
  'global_provider_requests': {'membership_fee_kes': "INTEGER NOT NULL DEFAULT 0"},
  'global_opportunities': {
   'source_feed_id': "INTEGER", 'source_guid': "TEXT DEFAULT ''", 'source_url': "TEXT DEFAULT ''",
   'external_published_at': "TEXT DEFAULT ''", 'estimated_cost_kes': "INTEGER NOT NULL DEFAULT 0", 'cost_basis': "TEXT NOT NULL DEFAULT 'unknown'", 'confirmed_funding_kes': "INTEGER NOT NULL DEFAULT 0", 'funding_status': "TEXT NOT NULL DEFAULT 'none'"
  },
  'global_matches': {
   'budget_fit': "TEXT NOT NULL DEFAULT 'unknown'", 'net_cost_kes': "INTEGER NOT NULL DEFAULT 0", 'budget_basis': "TEXT NOT NULL DEFAULT 'unknown'"
  },
  'global_feed_sources': {
   'source_category': "TEXT NOT NULL DEFAULT 'other'", 'source_kind': "TEXT NOT NULL DEFAULT 'auto'",
   'failure_streak': "INTEGER NOT NULL DEFAULT 0", 'last_error_at': "TEXT DEFAULT ''",
   'last_item_seen_at': "TEXT DEFAULT ''", 'last_http_status': "INTEGER NOT NULL DEFAULT 0"
  }
 }
 for _table,_cols in _global_additions.items():
  _existing={r['name'] for r in c.execute(f'PRAGMA table_info({_table})').fetchall()}
  for _col,_definition in _cols.items():
   if _col not in _existing:c.execute(f'ALTER TABLE {_table} ADD COLUMN {_col} {_definition}')
 c.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_global_applicant_account_id ON global_applicant_intakes(account_id) WHERE account_id IS NOT NULL AND account_id<>''")
 c.execute("CREATE INDEX IF NOT EXISTS idx_global_applicant_acquisition ON global_applicant_intakes(acquisition_source,created_at)")
 c.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_global_feed_item_unique ON global_opportunities(source_feed_id,source_guid) WHERE source_feed_id IS NOT NULL AND source_guid<>''")
 c.execute("CREATE INDEX IF NOT EXISTS idx_global_feed_health ON global_feed_sources(active,last_checked_at,failure_streak)")
 for _key,_value in [
  ('global_study_authorized','1'),
  ('global_employment_authorized','1'),
  ('global_plans_active','1'),('global_plan_basic_price','600'),('global_plan_vip_price','1500'),
  ('global_plan_vvip_price','2500'),('global_monitoring_days','180'),('global_engine_interval_minutes','60'),
  ('global_partner_institution_fee','30000'),('global_partner_sponsor_fee','25000'),
  ('global_partner_employer_fee','35000'),('global_partner_licensed_agency_fee','50000')]:
  c.execute('INSERT OR IGNORE INTO site_settings(key,value) VALUES(?,?)',(_key,_value))
 c.execute("DELETE FROM site_settings WHERE key IN ('global_study_authorization_reference','global_employment_authorization_reference')")
 controls_migrated=c.execute("SELECT value FROM site_settings WHERE key='global_operating_controls_v1'").fetchone()
 if not controls_migrated:
  # These controls previously defaulted to off unless licence references were entered.
  # Enable them once so the administrator can test immediately; future manual off/on choices persist.
  for _control in ('global_study_authorized','global_employment_authorized','global_plans_active'):
   c.execute("UPDATE site_settings SET value='1' WHERE key=? AND value='0'",(_control,))
  c.execute("INSERT INTO site_settings(key,value) VALUES('global_operating_controls_v1','done')")
 # Start with a few official scholarship, study and employer portals. Each discovered
 # link is inserted as a private draft; it is never published without admin review.
 starter_sources=(
  ('DAAD Scholarships','https://www.daad.de/en/studying-in-germany/scholarships/','Germany','scholarship','scholarship_organisation'),
  ('Chevening Kenya','https://www.chevening.org/scholarship/kenya/','United Kingdom','scholarship','scholarship_organisation'),
  ('Commonwealth Scholarship Commission','https://cscuk.fcdo.gov.uk/about-us/scholarships','United Kingdom','scholarship','scholarship_organisation'),
  ('Erasmus Mundus Joint Masters','https://erasmus-plus.ec.europa.eu/opportunities/individuals/students/erasmus-mundus-joint-masters','Global / multiple destinations','scholarship','scholarship_organisation'),
  ('United Nations Careers','https://careers.un.org/jobsearch?language=en','Global / multiple destinations','employment','employer'),
  ('WHO Careers','https://www.who.int/careers/apply-for-a-position','Global / multiple destinations','employment','employer'),
  ('EURAXESS Jobs & Opportunities','https://euraxess.ec.europa.eu/jobs','Global / multiple destinations','employment','approved_recruiter'),
  ('Australia Awards Scholarships','https://www.dfat.gov.au/people-to-people/australia-awards/australia-awards-scholarships','Australia','scholarship','government_portal'),
  ('Manaaki New Zealand Scholarships','https://www.nzscholarships.govt.nz/','New Zealand','scholarship','government_portal'),
  ('Oxford Graduate Scholarships','https://www.ox.ac.uk/admissions/graduate/fees-and-funding/funding/scholarships','United Kingdom','scholarship','official_university'),
  ('Cambridge Postgraduate Funding','https://www.postgraduate.study.cam.ac.uk/funding','United Kingdom','scholarship','official_university'),
 )
 for _source in starter_sources:
  if not c.execute('SELECT 1 FROM global_feed_sources WHERE lower(feed_url)=lower(?)',(_source[1],)).fetchone():
   c.execute("INSERT INTO global_feed_sources(source_name,feed_url,country,opportunity_type,source_category,source_kind,active,created_at) VALUES(?,?,?,?,?,'auto',1,?)",(*_source, migration_timestamp))
 school_cols=[r['name'] for r in c.execute('PRAGMA table_info(schools)')]
 for _column,_definition in (('senior_school_cluster',"TEXT DEFAULT ''"),('sub_county',"TEXT DEFAULT ''"),('constituency',"TEXT DEFAULT ''"),('profile_verified_at',"TEXT DEFAULT ''"),('fees_min_kes','INTEGER NOT NULL DEFAULT 0'),('fees_max_kes','INTEGER NOT NULL DEFAULT 0'),('fee_period',"TEXT DEFAULT ''"),('fees_source_url',"TEXT DEFAULT ''"),('fees_updated_at',"TEXT DEFAULT ''"),('student_teacher_ratio',"TEXT DEFAULT ''"),('transport_routes',"TEXT DEFAULT ''"),('pathways',"TEXT DEFAULT ''")):
  if _column not in school_cols:c.execute(f'ALTER TABLE schools ADD COLUMN {_column} {_definition}')
 c.execute("CREATE INDEX IF NOT EXISTS idx_schools_constituency ON schools(county,constituency,status)")
 c.execute("CREATE INDEX IF NOT EXISTS idx_schools_subcounty ON schools(county,sub_county,status)")
 c.execute("CREATE INDEX IF NOT EXISTS idx_schools_fee_filter ON schools(fee_period,fees_max_kes,status)")
 # Recover the cluster from the existing imported C1 source records without
 # changing any school profile's other curriculum information.
 c.execute("UPDATE schools SET senior_school_cluster='C1' WHERE COALESCE(senior_school_cluster,'')='' AND (curriculum LIKE '%Senior School (C1)%' OR levels='C1 Senior Secondary')")
 # Admin inbox read markers are additive. Seed existing conversations as already
 # seen so a deployment does not suddenly report historic messages as new.
 c.execute("""CREATE TABLE IF NOT EXISTS admin_message_reads (
  message_type TEXT NOT NULL, message_id INTEGER NOT NULL,
  last_seen_reply_id INTEGER NOT NULL DEFAULT 0, last_seen_at TEXT NOT NULL DEFAULT '',
  PRIMARY KEY(message_type,message_id))""")
 reply_cols=[r['name'] for r in c.execute('PRAGMA table_info(message_thread_replies)')]
 if 'edited_at' not in reply_cols:
  c.execute("ALTER TABLE message_thread_replies ADD COLUMN edited_at TEXT DEFAULT ''")
 reads_seeded=c.execute("SELECT value FROM site_settings WHERE key='admin_message_reads_seed_v1'").fetchone()
 if not reads_seeded:
  for kind,table in [('enquiry','enquiries'),('portal','portal_enquiries'),('contact','contact_messages')]:
   for source in c.execute(f'SELECT id FROM {table}').fetchall():
    last_visitor=c.execute("SELECT COALESCE(MAX(id),0) FROM message_thread_replies WHERE message_type=? AND message_id=? AND sender_type='visitor'",(kind,source['id'])).fetchone()[0]
    c.execute('INSERT OR IGNORE INTO admin_message_reads(message_type,message_id,last_seen_reply_id,last_seen_at) VALUES(?,?,?,?)',(kind,source['id'],last_visitor,migration_timestamp))
  c.execute("INSERT OR REPLACE INTO site_settings(key,value) VALUES('admin_message_reads_seed_v1','done')")
 for table,col,definition in [('schools','photos_json',"TEXT DEFAULT '[]'"),('schools','whatsapp',"TEXT DEFAULT ''"),('schools','latitude','REAL'),('schools','longitude','REAL'),('schools','campus_name',"TEXT DEFAULT ''"),('schools','parent_institution_id','INTEGER'),('schools','promotion_expires_at',"TEXT DEFAULT ''"),('schools','requested_tier',"TEXT DEFAULT 'none'"),('schools','requested_duration_days','INTEGER NOT NULL DEFAULT 30'),('schools','owner_account_id',"INTEGER"),('schools','manual_featured_rank','INTEGER NOT NULL DEFAULT 0'),('properties','owner_account_id',"INTEGER"),('payment_records','school_id',"INTEGER"),('payment_records','referral_id',"INTEGER"),('payment_records','duration_days','INTEGER NOT NULL DEFAULT 30'),('payment_records','paid_at',"TEXT DEFAULT ''"),('payment_records','portal_enquiry_id','INTEGER'),('portal_enquiries','tracking_code',"TEXT DEFAULT ''"),('portal_enquiries','access_token_hash',"TEXT DEFAULT ''"),('portal_enquiries','requirements_json',"TEXT DEFAULT '{}'"),('portal_enquiries','quote_breakdown_json',"TEXT DEFAULT '{}'"),('portal_enquiries','quote_total','INTEGER'),('portal_enquiries','deposit_amount','INTEGER'),('portal_enquiries','deposit_paid_at',"TEXT DEFAULT ''"),('portal_enquiries','portal_status',"TEXT NOT NULL DEFAULT 'new'"),('portal_enquiries','progress_note',"TEXT DEFAULT ''"),('portal_enquiries','portal_url',"TEXT DEFAULT ''"),('portal_enquiries','updated_at',"TEXT DEFAULT ''"),('portal_enquiries','deleted_at',"TEXT DEFAULT ''"),('enquiries','deleted_at',"TEXT DEFAULT ''"),('contact_messages','deleted_at',"TEXT DEFAULT ''"),('site_ads','subtitle',"TEXT DEFAULT ''"),('site_ads','image_path',"TEXT DEFAULT ''"),('site_ads','video_path',"TEXT DEFAULT ''"),('site_ads','target_url',"TEXT DEFAULT ''"),('site_ads','slot',"TEXT NOT NULL DEFAULT 'left'"),('site_ads','placement',"TEXT NOT NULL DEFAULT ''"),('site_ads','sort_order','INTEGER NOT NULL DEFAULT 0'),('site_ads','active','INTEGER NOT NULL DEFAULT 1'),('site_ads','starts_at',"TEXT DEFAULT ''"),('site_ads','ends_at',"TEXT DEFAULT ''"),('site_ads','created_at',"TEXT DEFAULT ''"),('site_ads','updated_at',"TEXT DEFAULT ''")]:
  cols=[r['name'] for r in c.execute(f'PRAGMA table_info({table})')]
  if col not in cols: c.execute(f'ALTER TABLE {table} ADD COLUMN {col} {definition}')
 c.execute("CREATE INDEX IF NOT EXISTS idx_schools_parent_institution ON schools(parent_institution_id,status)")
 # Add a third advert placement without rebuilding the legacy site_ads table.
 # The original slot column remains left/right for backwards compatibility;
 # placement independently identifies four public advertising screens.
 c.execute("UPDATE site_ads SET placement=CASE WHEN slot='left' THEN 'screen1' ELSE 'screen2' END WHERE COALESCE(placement,'')=''")
 c.execute("CREATE INDEX IF NOT EXISTS idx_site_ads_placement ON site_ads(placement,active,sort_order)")
 c.execute("""CREATE TABLE IF NOT EXISTS site_ad_scenes (
  id INTEGER PRIMARY KEY AUTOINCREMENT, ad_id INTEGER NOT NULL, title TEXT DEFAULT '', subtitle TEXT DEFAULT '',
  image_path TEXT DEFAULT '', video_path TEXT DEFAULT '', target_url TEXT DEFAULT '',
  duration_seconds INTEGER NOT NULL DEFAULT 8, sort_order INTEGER NOT NULL DEFAULT 0,
  transition TEXT NOT NULL DEFAULT 'fade', font_family TEXT NOT NULL DEFAULT 'modern', text_animation TEXT NOT NULL DEFAULT 'fade-up', layout_style TEXT NOT NULL DEFAULT 'cinematic', text_position TEXT NOT NULL DEFAULT 'left', text_color TEXT NOT NULL DEFAULT '#ffffff', title_size INTEGER NOT NULL DEFAULT 38, subtitle_size INTEGER NOT NULL DEFAULT 18, background_color TEXT NOT NULL DEFAULT '#10283f', text_delay INTEGER NOT NULL DEFAULT 0, title_x INTEGER NOT NULL DEFAULT 8, title_y INTEGER NOT NULL DEFAULT 38, subtitle_x INTEGER NOT NULL DEFAULT 8, subtitle_y INTEGER NOT NULL DEFAULT 57, qr_url TEXT NOT NULL DEFAULT '', qr_x INTEGER NOT NULL DEFAULT 88, qr_y INTEGER NOT NULL DEFAULT 82, media_fit TEXT NOT NULL DEFAULT 'cover', media_x INTEGER NOT NULL DEFAULT 50, media_y INTEGER NOT NULL DEFAULT 50, text_alignment TEXT NOT NULL DEFAULT 'left', cta_text TEXT NOT NULL DEFAULT 'Discover this school', created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  FOREIGN KEY(ad_id) REFERENCES site_ads(id) ON DELETE CASCADE)""")
 c.execute("CREATE INDEX IF NOT EXISTS idx_site_ad_scenes_order ON site_ad_scenes(ad_id,sort_order,id)")
 # Visual creative controls are additive; existing adverts keep safe defaults.
 for col,definition in [('font_family',"TEXT NOT NULL DEFAULT 'modern'"),('text_animation',"TEXT NOT NULL DEFAULT 'fade-up'"),('layout_style',"TEXT NOT NULL DEFAULT 'cinematic'"),('text_position',"TEXT NOT NULL DEFAULT 'left'"),('text_color',"TEXT NOT NULL DEFAULT '#ffffff'"),('title_color',"TEXT NOT NULL DEFAULT '#ffffff'"),('subtitle_color',"TEXT NOT NULL DEFAULT '#ffffff'"),('cta_color',"TEXT NOT NULL DEFAULT '#17232d'"),('title_size','INTEGER NOT NULL DEFAULT 38'),('subtitle_size','INTEGER NOT NULL DEFAULT 18'),('background_color',"TEXT NOT NULL DEFAULT '#10283f'"),('text_delay','INTEGER NOT NULL DEFAULT 0'),('title_x','INTEGER NOT NULL DEFAULT 8'),('title_y','INTEGER NOT NULL DEFAULT 38'),('subtitle_x','INTEGER NOT NULL DEFAULT 8'),('subtitle_y','INTEGER NOT NULL DEFAULT 57'),('qr_url',"TEXT NOT NULL DEFAULT ''"),('qr_x','INTEGER NOT NULL DEFAULT 88'),('qr_y','INTEGER NOT NULL DEFAULT 82'),('media_fit',"TEXT NOT NULL DEFAULT 'cover'"),('media_x','INTEGER NOT NULL DEFAULT 50'),('media_y','INTEGER NOT NULL DEFAULT 50'),('text_alignment',"TEXT NOT NULL DEFAULT 'left'"),('cta_text',"TEXT NOT NULL DEFAULT 'Discover this school'")]:
  cols=[r['name'] for r in c.execute('PRAGMA table_info(site_ad_scenes)')]
  if col not in cols: c.execute(f'ALTER TABLE site_ad_scenes ADD COLUMN {col} {definition}')
 c.execute("UPDATE site_ad_scenes SET text_animation='type' WHERE lower(trim(COALESCE(title,''))) IN ('global opportunities','study abroad','your next chapter','about us') AND COALESCE(text_animation,'fade-up') IN ('','fade-up')")
 # Retire legacy first-party demo campaigns from public rotation. Keep every
 # campaign row and uploaded asset for audit/history; never delete advertiser data.
 # Only known Kenya Schools sample titles that still point to the advertising page
 # are paused. Real advertiser campaigns and their media remain untouched.
 c.execute("""UPDATE site_ads SET active=0, updated_at=?
  WHERE COALESCE(active,1)<>0
    AND lower(COALESCE(target_url,'')) LIKE '%kenyanschools.co.ke/advertise%'
    AND (title LIKE 'Kenya Schools · Screen %'
      OR title IN ('Kenya Schools · VVIP spotlight','Kenya Schools · VIP discovery'))""",(migration_timestamp,))
 # Vacant screens intentionally remain blank until an administrator publishes a
 # real campaign. Do not insert sample creatives into empty placements.
 c.execute("CREATE INDEX IF NOT EXISTS idx_school_manual_featured ON schools(manual_featured_rank,status)")
 c.execute("CREATE INDEX IF NOT EXISTS idx_portal_tracking ON portal_enquiries(tracking_code)")
 c.execute("""UPDATE payment_records
  SET amount=CASE tier
    WHEN 'vip' THEN CASE duration_days WHEN 30 THEN '3000' WHEN 60 THEN '5500' WHEN 90 THEN '7500' END
    WHEN 'vvip' THEN CASE duration_days WHEN 30 THEN '6000' WHEN 60 THEN '11000' WHEN 90 THEN '15000' END
    ELSE amount END,
   status='awaiting_payment',
   notes=COALESCE(notes,'') || ' Updated to the published fixed advertising tariff.'
  WHERE purpose='Institution promotion' AND tier IN ('vip','vvip') AND status='awaiting_quote' AND (amount IS NULL OR TRIM(amount)='')""")
 # One-time clean-up: keep one copy of each exact duplicate public review.
 # Extra copies are hidden, never deleted; the admin can restore them later.
 duplicate_cleanup_done=c.execute("SELECT value FROM site_settings WHERE key='review_duplicate_cleanup_v1'").fetchone()
 if not duplicate_cleanup_done:
  c.execute("UPDATE institution_reviews SET status='rejected',moderated_at=? WHERE status='approved' AND id NOT IN (SELECT MIN(id) FROM institution_reviews WHERE status='approved' GROUP BY school_id,lower(trim(reviewer_name)),lower(trim(review_text)),rating)",(datetime.now(timezone.utc).isoformat(),))
  c.execute("INSERT INTO site_settings(key,value) VALUES('review_duplicate_cleanup_v1','done')")
 c.execute("DELETE FROM admin_errors WHERE route='/pulse_receiver' AND message LIKE '%405 Method Not Allowed%'")
 # These are known stale log entries for the sitemap connection bug just fixed,
 # and for unsupported-method probes now handled as ordinary HTTP 405 responses.
 c.execute("DELETE FROM admin_errors WHERE route='/sitemap.xml' AND message LIKE 'Cannot operate on a closed database%'")
 c.execute("DELETE FROM admin_errors WHERE route='/' AND message LIKE '405 Method Not Allowed%'")
 c.executescript("CREATE INDEX IF NOT EXISTS idx_visitors_created ON visitor_events(created_at); CREATE INDEX IF NOT EXISTS idx_visitors_path ON visitor_events(path); CREATE INDEX IF NOT EXISTS idx_schools_status_category ON schools(status, category); CREATE INDEX IF NOT EXISTS idx_schools_county ON schools(county); CREATE INDEX IF NOT EXISTS idx_schools_promotions ON schools(promotion_tier, promotion_expires_at); CREATE INDEX IF NOT EXISTS idx_reviews_school_status ON institution_reviews(school_id,status,created_at); CREATE INDEX IF NOT EXISTS idx_referral_code ON referral_partners(code); CREATE INDEX IF NOT EXISTS idx_school_referrals_referrer ON school_referrals(referrer_id,status); CREATE INDEX IF NOT EXISTS idx_referral_rewards_status ON referral_rewards(status,available_at);")
 existing_portal_prices=c.execute("SELECT COUNT(*) FROM site_settings WHERE key LIKE 'portal_%'").fetchone()[0]
 seeded=c.execute("SELECT value FROM site_settings WHERE key='portal_pricing_starter_seed_v1'").fetchone()
 if not seeded and not existing_portal_prices:
  for setting_key,amount in PORTAL_STARTER_PRICES.items():
   c.execute('INSERT OR IGNORE INTO site_settings(key,value) VALUES(?,?)',(setting_key,str(amount)))
  c.execute("INSERT OR REPLACE INTO site_settings(key,value) VALUES('portal_pricing_starter_seed_v1','done')")

 # Additive workforce and digital-learning schema. Existing directory, review,
 # advertising, payment and international-opportunity records are not altered.
 c.executescript("""
 CREATE TABLE IF NOT EXISTS workforce_accounts (
   id INTEGER PRIMARY KEY AUTOINCREMENT,
   role TEXT NOT NULL CHECK(role IN ('teacher','ict_professional','education_professional','employer','parent')),
   full_name TEXT NOT NULL,
   email TEXT NOT NULL COLLATE NOCASE UNIQUE,
   phone TEXT NOT NULL UNIQUE,
   password_hash TEXT NOT NULL,
   account_status TEXT NOT NULL DEFAULT 'active' CHECK(account_status IN ('active','suspended','closed')),
   created_at TEXT NOT NULL,
   last_login_at TEXT DEFAULT ''
 );
 CREATE TABLE IF NOT EXISTS workforce_profiles (
   id INTEGER PRIMARY KEY AUTOINCREMENT,
   account_id INTEGER NOT NULL UNIQUE,
   headline TEXT DEFAULT '', bio TEXT DEFAULT '', county TEXT DEFAULT '', town TEXT DEFAULT '',
   public_slug TEXT UNIQUE, portfolio_url TEXT DEFAULT '', experience_years INTEGER NOT NULL DEFAULT 0,
   public_visible INTEGER NOT NULL DEFAULT 0,
   review_status TEXT NOT NULL DEFAULT 'pending' CHECK(review_status IN ('pending','approved','rejected','suspended')),
   admin_note TEXT DEFAULT '', updated_at TEXT NOT NULL,
   FOREIGN KEY(account_id) REFERENCES workforce_accounts(id) ON DELETE CASCADE
 );
 CREATE TABLE IF NOT EXISTS teacher_profiles (
   account_id INTEGER PRIMARY KEY,
   tsc_number TEXT DEFAULT '', qualification_summary TEXT DEFAULT '',
   subjects_json TEXT NOT NULL DEFAULT '[]', curricula_json TEXT NOT NULL DEFAULT '[]',
   levels_json TEXT NOT NULL DEFAULT '[]', teaching_modes_json TEXT NOT NULL DEFAULT '["online"]',
   special_needs_json TEXT NOT NULL DEFAULT '[]', verification_status TEXT NOT NULL DEFAULT 'pending',
   FOREIGN KEY(account_id) REFERENCES workforce_accounts(id) ON DELETE CASCADE
 );
 CREATE TABLE IF NOT EXISTS ict_profiles (
   account_id INTEGER PRIMARY KEY,
   specialisations_json TEXT NOT NULL DEFAULT '[]', skills_json TEXT NOT NULL DEFAULT '[]',
   is_ict_educator INTEGER NOT NULL DEFAULT 0,
   verification_status TEXT NOT NULL DEFAULT 'pending',
   FOREIGN KEY(account_id) REFERENCES workforce_accounts(id) ON DELETE CASCADE
 );
 CREATE TABLE IF NOT EXISTS education_profiles (
   account_id INTEGER PRIMARY KEY,
   categories_json TEXT NOT NULL DEFAULT '[]',
   skills_json TEXT NOT NULL DEFAULT '[]',
   qualification_summary TEXT DEFAULT '',
   verification_status TEXT NOT NULL DEFAULT 'pending',
   FOREIGN KEY(account_id) REFERENCES workforce_accounts(id) ON DELETE CASCADE
 );
 CREATE TABLE IF NOT EXISTS specialist_profiles (
   account_id INTEGER PRIMARY KEY,
   group_slug TEXT NOT NULL DEFAULT '',
   specialisations_json TEXT NOT NULL DEFAULT '[]',
   skills_json TEXT NOT NULL DEFAULT '[]',
   qualification_summary TEXT DEFAULT '',
   registration_reference TEXT DEFAULT '',
   verification_status TEXT NOT NULL DEFAULT 'pending',
   FOREIGN KEY(account_id) REFERENCES workforce_accounts(id) ON DELETE CASCADE
 );
 CREATE INDEX IF NOT EXISTS idx_specialist_profiles_public ON specialist_profiles(group_slug,verification_status);
 CREATE TABLE IF NOT EXISTS employer_profiles (
   account_id INTEGER PRIMARY KEY,
   organisation_name TEXT NOT NULL,
   registration_reference TEXT DEFAULT '', website TEXT DEFAULT '', county TEXT DEFAULT '',
   industry TEXT DEFAULT '', verification_status TEXT NOT NULL DEFAULT 'pending',
   admin_note TEXT DEFAULT '',
   FOREIGN KEY(account_id) REFERENCES workforce_accounts(id) ON DELETE CASCADE
 );
 CREATE TABLE IF NOT EXISTS tutor_services (
   id INTEGER PRIMARY KEY AUTOINCREMENT,
   provider_account_id INTEGER NOT NULL,
   title TEXT NOT NULL, subject TEXT NOT NULL, curriculum TEXT DEFAULT '', level TEXT DEFAULT '',
   delivery_mode TEXT NOT NULL DEFAULT 'online' CHECK(delivery_mode IN ('online','in_person','both')),
   county TEXT DEFAULT '', town TEXT DEFAULT '', hourly_rate_kes INTEGER NOT NULL DEFAULT 0,
   group_rate_kes INTEGER NOT NULL DEFAULT 0, description TEXT DEFAULT '',
   status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','published','rejected','paused')),
   created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
   FOREIGN KEY(provider_account_id) REFERENCES workforce_accounts(id) ON DELETE CASCADE
 );
 CREATE TABLE IF NOT EXISTS workforce_jobs (
   id INTEGER PRIMARY KEY AUTOINCREMENT,
   employer_account_id INTEGER NOT NULL,
   title TEXT NOT NULL, slug TEXT NOT NULL UNIQUE,
   category TEXT NOT NULL CHECK(category IN ('teaching','ict','education_support')),
   specialisation TEXT DEFAULT '', education_related INTEGER NOT NULL DEFAULT 0,
   employment_type TEXT NOT NULL DEFAULT 'Full-time', workplace_type TEXT NOT NULL DEFAULT 'On-site',
   county TEXT DEFAULT '', town TEXT DEFAULT '', country TEXT NOT NULL DEFAULT 'Kenya',
   description TEXT NOT NULL, responsibilities TEXT DEFAULT '', qualifications TEXT DEFAULT '',
   salary_min_kes INTEGER NOT NULL DEFAULT 0, salary_max_kes INTEGER NOT NULL DEFAULT 0,
   salary_period TEXT DEFAULT 'month', application_deadline TEXT DEFAULT '',
   listing_plan TEXT NOT NULL DEFAULT 'basic', listing_fee_kes INTEGER NOT NULL DEFAULT 0,
   payment_status TEXT NOT NULL DEFAULT 'awaiting_payment',
   status TEXT NOT NULL DEFAULT 'pending_review' CHECK(status IN ('draft','pending_payment','pending_review','published','rejected','closed','expired')),
   admin_note TEXT DEFAULT '', published_at TEXT DEFAULT '', expires_at TEXT DEFAULT '',
   created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
   FOREIGN KEY(employer_account_id) REFERENCES workforce_accounts(id) ON DELETE CASCADE
 );
 CREATE TABLE IF NOT EXISTS workforce_applications (
   id INTEGER PRIMARY KEY AUTOINCREMENT,
   job_id INTEGER NOT NULL, applicant_account_id INTEGER NOT NULL,
   cover_note TEXT DEFAULT '', portfolio_url TEXT DEFAULT '',
   status TEXT NOT NULL DEFAULT 'submitted' CHECK(status IN ('submitted','reviewing','shortlisted','interview','offered','rejected','withdrawn')),
   employer_note TEXT DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
   UNIQUE(job_id,applicant_account_id),
   FOREIGN KEY(job_id) REFERENCES workforce_jobs(id) ON DELETE CASCADE,
   FOREIGN KEY(applicant_account_id) REFERENCES workforce_accounts(id) ON DELETE CASCADE
 );
 CREATE TABLE IF NOT EXISTS workforce_tutor_bookings (
   id INTEGER PRIMARY KEY AUTOINCREMENT,
   reference TEXT NOT NULL UNIQUE, service_id INTEGER NOT NULL,
   tutor_account_id INTEGER NOT NULL, parent_account_id INTEGER NOT NULL,
   learner_label TEXT NOT NULL, learner_grade TEXT DEFAULT '', subject TEXT NOT NULL,
   lesson_mode TEXT NOT NULL DEFAULT 'online', preferred_at TEXT DEFAULT '',
   duration_minutes INTEGER NOT NULL DEFAULT 60,
   parent_amount_kes INTEGER NOT NULL, platform_fee_kes INTEGER NOT NULL, teacher_amount_kes INTEGER NOT NULL,
   status TEXT NOT NULL DEFAULT 'requested' CHECK(status IN ('requested','accepted','declined','scheduled','completed','cancelled','disputed')),
   payment_status TEXT NOT NULL DEFAULT 'awaiting_payment', parent_note TEXT DEFAULT '',
   created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
   FOREIGN KEY(service_id) REFERENCES tutor_services(id),
   FOREIGN KEY(tutor_account_id) REFERENCES workforce_accounts(id),
   FOREIGN KEY(parent_account_id) REFERENCES workforce_accounts(id)
 );
 CREATE TABLE IF NOT EXISTS workforce_payments (
   id INTEGER PRIMARY KEY AUTOINCREMENT,
   reference TEXT NOT NULL UNIQUE,
   payer_account_id INTEGER NOT NULL,
   purpose TEXT NOT NULL CHECK(purpose IN ('tutor_booking','job_listing','profile_promotion')),
   target_id INTEGER NOT NULL, amount_kes INTEGER NOT NULL,
   payment_method TEXT NOT NULL DEFAULT 'M-Pesa', mpesa_reference TEXT DEFAULT '',
   status TEXT NOT NULL DEFAULT 'awaiting_reference' CHECK(status IN ('awaiting_reference','submitted','confirmed','rejected','refunded')),
   admin_note TEXT DEFAULT '', created_at TEXT NOT NULL, submitted_at TEXT DEFAULT '', confirmed_at TEXT DEFAULT '',
   FOREIGN KEY(payer_account_id) REFERENCES workforce_accounts(id)
 );
 CREATE UNIQUE INDEX IF NOT EXISTS idx_workforce_payment_mpesa_ref ON workforce_payments(mpesa_reference) WHERE mpesa_reference<>'';
 CREATE TABLE IF NOT EXISTS workforce_ledger_entries (
   id INTEGER PRIMARY KEY AUTOINCREMENT,
   entry_key TEXT NOT NULL UNIQUE,
   account_id INTEGER,
   source_type TEXT NOT NULL, source_id INTEGER NOT NULL,
   entry_type TEXT NOT NULL, amount_kes INTEGER NOT NULL,
   memo TEXT DEFAULT '', created_at TEXT NOT NULL,
   FOREIGN KEY(account_id) REFERENCES workforce_accounts(id)
 );
 CREATE TABLE IF NOT EXISTS workforce_payout_requests (
   id INTEGER PRIMARY KEY AUTOINCREMENT,
   teacher_account_id INTEGER NOT NULL, amount_kes INTEGER NOT NULL,
   payout_method TEXT NOT NULL DEFAULT 'M-Pesa', payout_phone TEXT NOT NULL,
   status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','paid','rejected')),
   payout_reference TEXT DEFAULT '', admin_note TEXT DEFAULT '', created_at TEXT NOT NULL, paid_at TEXT DEFAULT '',
   FOREIGN KEY(teacher_account_id) REFERENCES workforce_accounts(id)
 );
 CREATE TABLE IF NOT EXISTS learning_classrooms (
   id INTEGER PRIMARY KEY AUTOINCREMENT,
   teacher_account_id INTEGER NOT NULL,
   title TEXT NOT NULL, subject TEXT NOT NULL, curriculum TEXT DEFAULT '', level TEXT DEFAULT '',
   description TEXT DEFAULT '', mode TEXT NOT NULL DEFAULT 'online',
   join_code TEXT NOT NULL UNIQUE, capacity INTEGER NOT NULL DEFAULT 30,
   status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','paused','completed')),
   created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
   FOREIGN KEY(teacher_account_id) REFERENCES workforce_accounts(id) ON DELETE CASCADE
 );
 CREATE TABLE IF NOT EXISTS learning_enrolments (
   id INTEGER PRIMARY KEY AUTOINCREMENT,
   classroom_id INTEGER NOT NULL, parent_account_id INTEGER NOT NULL,
   learner_label TEXT NOT NULL, learner_grade TEXT DEFAULT '',
   guardian_consent_at TEXT NOT NULL,
   status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','active','declined','completed')),
   created_at TEXT NOT NULL,
   UNIQUE(classroom_id,parent_account_id,learner_label),
   FOREIGN KEY(classroom_id) REFERENCES learning_classrooms(id) ON DELETE CASCADE,
   FOREIGN KEY(parent_account_id) REFERENCES workforce_accounts(id) ON DELETE CASCADE
 );
 CREATE TABLE IF NOT EXISTS learning_assignments (
   id INTEGER PRIMARY KEY AUTOINCREMENT,
   classroom_id INTEGER NOT NULL, teacher_account_id INTEGER NOT NULL,
   title TEXT NOT NULL, instructions TEXT NOT NULL, due_at TEXT DEFAULT '',
   created_at TEXT NOT NULL,
   FOREIGN KEY(classroom_id) REFERENCES learning_classrooms(id) ON DELETE CASCADE,
   FOREIGN KEY(teacher_account_id) REFERENCES workforce_accounts(id)
 );
 CREATE TABLE IF NOT EXISTS learning_submissions (
   id INTEGER PRIMARY KEY AUTOINCREMENT,
   assignment_id INTEGER NOT NULL, enrolment_id INTEGER NOT NULL, parent_account_id INTEGER NOT NULL,
   work_text TEXT NOT NULL, attachment_url TEXT DEFAULT '',
   grade TEXT DEFAULT '', feedback TEXT DEFAULT '',
   status TEXT NOT NULL DEFAULT 'submitted' CHECK(status IN ('submitted','marked','returned')),
   submitted_at TEXT NOT NULL, marked_at TEXT DEFAULT '',
   UNIQUE(assignment_id,enrolment_id),
   FOREIGN KEY(assignment_id) REFERENCES learning_assignments(id) ON DELETE CASCADE,
   FOREIGN KEY(enrolment_id) REFERENCES learning_enrolments(id) ON DELETE CASCADE,
   FOREIGN KEY(parent_account_id) REFERENCES workforce_accounts(id)
 );
 CREATE TABLE IF NOT EXISTS learning_sessions (
   id INTEGER PRIMARY KEY AUTOINCREMENT,
   classroom_id INTEGER NOT NULL, teacher_account_id INTEGER NOT NULL,
   title TEXT NOT NULL, scheduled_at TEXT NOT NULL, meeting_url TEXT DEFAULT '',
   created_at TEXT NOT NULL,
   FOREIGN KEY(classroom_id) REFERENCES learning_classrooms(id) ON DELETE CASCADE,
   FOREIGN KEY(teacher_account_id) REFERENCES workforce_accounts(id)
 );
 CREATE TABLE IF NOT EXISTS workforce_talent_requests (
   id INTEGER PRIMARY KEY AUTOINCREMENT,
   professional_account_id INTEGER NOT NULL,
   employer_account_id INTEGER NOT NULL,
   role_title TEXT DEFAULT '',
   message TEXT NOT NULL,
   status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','accepted','declined','closed')),
   created_at TEXT NOT NULL,
   updated_at TEXT NOT NULL,
   UNIQUE(professional_account_id,employer_account_id),
   FOREIGN KEY(professional_account_id) REFERENCES workforce_accounts(id) ON DELETE CASCADE,
   FOREIGN KEY(employer_account_id) REFERENCES workforce_accounts(id) ON DELETE CASCADE
 );
 CREATE INDEX IF NOT EXISTS idx_workforce_talent_inbox ON workforce_talent_requests(professional_account_id,status,created_at);
 CREATE INDEX IF NOT EXISTS idx_workforce_talent_employer ON workforce_talent_requests(employer_account_id,status,created_at);
 CREATE TABLE IF NOT EXISTS workforce_support_tickets (
   id INTEGER PRIMARY KEY AUTOINCREMENT,
   ticket_code TEXT NOT NULL UNIQUE, account_id INTEGER,
   name TEXT NOT NULL, email TEXT NOT NULL, topic TEXT NOT NULL, message TEXT NOT NULL,
   status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','in_progress','resolved','closed')),
   created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
   FOREIGN KEY(account_id) REFERENCES workforce_accounts(id) ON DELETE SET NULL
 );
 CREATE INDEX IF NOT EXISTS idx_workforce_accounts_role ON workforce_accounts(role,account_status,created_at);
 CREATE INDEX IF NOT EXISTS idx_workforce_profiles_public ON workforce_profiles(review_status,public_visible,county);
 CREATE INDEX IF NOT EXISTS idx_tutor_services_public ON tutor_services(status,subject,county,delivery_mode);
 CREATE INDEX IF NOT EXISTS idx_workforce_jobs_public ON workforce_jobs(status,category,expires_at,county);
 CREATE INDEX IF NOT EXISTS idx_workforce_jobs_employer ON workforce_jobs(employer_account_id,created_at);
 CREATE INDEX IF NOT EXISTS idx_workforce_applications_employer ON workforce_applications(job_id,status,created_at);
 CREATE INDEX IF NOT EXISTS idx_workforce_applications_applicant ON workforce_applications(applicant_account_id,created_at);
 CREATE INDEX IF NOT EXISTS idx_workforce_bookings_tutor ON workforce_tutor_bookings(tutor_account_id,status,created_at);
 CREATE INDEX IF NOT EXISTS idx_workforce_bookings_parent ON workforce_tutor_bookings(parent_account_id,status,created_at);
 CREATE INDEX IF NOT EXISTS idx_workforce_payments_status ON workforce_payments(status,created_at);
 CREATE INDEX IF NOT EXISTS idx_workforce_ledger_account ON workforce_ledger_entries(account_id,created_at);
 CREATE INDEX IF NOT EXISTS idx_learning_class_teacher ON learning_classrooms(teacher_account_id,status);
 CREATE INDEX IF NOT EXISTS idx_learning_enrolment_parent ON learning_enrolments(parent_account_id,status);
 CREATE INDEX IF NOT EXISTS idx_learning_assignment_class ON learning_assignments(classroom_id,created_at);
 CREATE INDEX IF NOT EXISTS idx_learning_submission_parent ON learning_submissions(parent_account_id,submitted_at);
 CREATE INDEX IF NOT EXISTS idx_workforce_tickets_status ON workforce_support_tickets(status,created_at);
 """)
 _workforce_payment_columns={r['name'] for r in c.execute('PRAGMA table_info(workforce_payments)').fetchall()}
 for _column,_definition in [('refund_reference',"TEXT DEFAULT ''"),('refunded_at',"TEXT DEFAULT ''")]:
  if _column not in _workforce_payment_columns:c.execute(f'ALTER TABLE workforce_payments ADD COLUMN {_column} {_definition}')
 for _key,_value in [
  ('workforce_enabled','1'),
  ('workforce_teacher_commission_percent','15'),
  ('workforce_job_basic_fee_kes','1000'),
  ('workforce_job_featured_fee_kes','2000'),
  ('workforce_job_specialist_fee_kes','3500'),
  ('workforce_payout_minimum_kes','500'),
 ]:
  c.execute('INSERT OR IGNORE INTO site_settings(key,value) VALUES(?,?)',(_key,_value))
 c.execute('DROP TABLE IF EXISTS google_indexing_queue')


with conn() as c:
 migrate_schema(c)

def portal_pricing():
    with conn() as c:
        stored={row['key']:row['value'] for row in c.execute("SELECT key,value FROM site_settings WHERE key LIKE 'portal_%'")}
    result={}; configured=[]
    for key,setting_key in PORTAL_PRICE_KEYS.items():
        raw=stored.get(setting_key,'')
        if setting_key in stored and str(raw).strip()!='': configured.append(key)
        try: result[key]=max(0,int(float(raw or 0)))
        except (TypeError,ValueError): result[key]=0
    try: result['deposit_percent']=max(10,min(100,int(float(stored.get('portal_deposit_percent',50) or 50))))
    except (TypeError,ValueError): result['deposit_percent']=50
    # A configured KES 0 is a deliberate free item; a blank setting means unknown.
    result['_configured']=configured
    return result

def calculate_portal_quote(package, selected_features, pricing=None):
    pricing=pricing or portal_pricing()
    if package not in PORTAL_PACKAGES: raise ValueError('Choose a valid portal package.')
    selected=[key for key,_label in PORTAL_FEATURES if key in set(selected_features or [])]
    base=pricing.get(package,0)
    add_ons=[{'key':key,'label':label,'amount':pricing.get(key,0)} for key,label in PORTAL_FEATURES if key in selected]
    one_time=base+sum(item['amount'] for item in add_ons)
    annual=pricing.get('annual_hosting',0)
    configured=set(pricing.get('_configured',[]))
    ready=package in configured and 'annual_hosting' in configured and all(item['key'] in configured for item in add_ons)
    deposit_percent=max(10,min(100,int(pricing.get('deposit_percent',50) or 50)))
    deposit_amount=math.ceil(one_time*deposit_percent/100) if ready else None
    return {'package':package,'package_label':PORTAL_PACKAGES[package]['label'],'base_amount':base,'features':add_ons,'one_time_total':one_time,'annual_hosting':annual,'first_year_total':one_time+annual,'deposit_percent':deposit_percent,'deposit_amount':deposit_amount,'balance_after_deposit':max(0,one_time-(deposit_amount or 0))+annual if ready else None,'pricing_configured':ready,'unconfigured_items':[key for key in [package,'annual_hosting']+[item['key'] for item in add_ons] if key not in configured]}

def issue_message_access(c, message_type, message_id):
    token=secrets.token_urlsafe(32)
    c.execute('INSERT INTO message_access(message_type,message_id,token_hash,created_at) VALUES(?,?,?,?)',(message_type,message_id,sha256(token.encode()).hexdigest(),now()))
    return token

def message_source(message_type, message_id):
    specs={'enquiry':('enquiries','name','email','phone','message',''), 'portal':('portal_enquiries','contact_name','email','phone','message',''), 'contact':('contact_messages','name','email','phone','message','subject')}
    if message_type not in specs: return None
    table,name_col,email_col,phone_col,message_col,subject_col=specs[message_type]
    with conn() as c:
        row=c.execute(f'SELECT * FROM {table} WHERE id=?',(message_id,)).fetchone()
    return dict(row) if row else None

def normalise_whatsapp(value):
    digits=re.sub(r'\D','',str(value or ''))
    if digits.startswith('0') and len(digits)==10: digits='254'+digits[1:]
    elif len(digits)==9: digits='254'+digits
    elif digits.startswith('00'): digits=digits[2:]
    return digits if 9 <= len(digits) <= 15 else ''

def active_side_ads():
    """Return scheduled campaigns with their ordered TV-style scenes for each screen."""
    t=now()
    with conn() as c:
        rows=[dict(x) for x in c.execute("SELECT * FROM site_ads WHERE COALESCE(active,1)=1 AND (COALESCE(starts_at,'')='' OR starts_at<=?) AND (COALESCE(ends_at,'')='' OR ends_at>=?) ORDER BY CASE COALESCE(NULLIF(placement,''),slot) WHEN 'screen1' THEN 1 WHEN 'left' THEN 1 WHEN 'screen2' THEN 2 WHEN 'right' THEN 2 WHEN 'screen3' THEN 3 WHEN 'screen4' THEN 4 ELSE 5 END,sort_order ASC,id DESC",(t,t)).fetchall()]
        result={'screen1':[],'screen2':[],'screen3':[],'screen4':[]}
        for row in rows:
            placement=row.get('placement') or ('screen1' if row.get('slot')=='left' else 'screen2')
            if placement not in result: continue
            scenes=[dict(x) for x in c.execute('SELECT * FROM site_ad_scenes WHERE ad_id=? ORDER BY sort_order,id',(row['id'],)).fetchall()]
            # Pre-studio adverts continue to play as a single scene without requiring a data rewrite.
            if not scenes:
                scenes=[{'id':0,'title':row.get('title',''),'subtitle':row.get('subtitle',''),'image_path':row.get('image_path',''),'video_path':row.get('video_path',''),'target_url':'','duration_seconds':8,'sort_order':0,'transition':'fade','text_animation':'type','layout_style':'overlay','text_color':'#ffffff','title_color':'#ffffff','subtitle_color':'#ffffff','cta_color':'#17232d'}]
            row['placement']=placement
            row['scenes']=scenes
            result[placement].append(row)
    return result

def site_ad_snapshot(row, c=None):
    if not row: return None
    data=dict(row)
    snapshot={key:data.get(key,'') for key in ('id','title','subtitle','image_path','video_path','target_url','slot','placement','sort_order','active','starts_at','ends_at','created_at','updated_at')}
    if 'scenes' in data:
        snapshot['scenes']=data['scenes']
    elif c is not None and data.get('id'):
        snapshot['scenes']=[dict(x) for x in c.execute('SELECT id,title,subtitle,image_path,video_path,target_url,duration_seconds,sort_order,transition FROM site_ad_scenes WHERE ad_id=? ORDER BY sort_order,id',(data['id'],)).fetchall()]
    return snapshot

def store_ad_version(c, ad_id, action, before=None, after=None):
    c.execute('INSERT INTO site_ad_versions(ad_id,action,before_json,after_json,changed_by,created_at) VALUES(?,?,?,?,?,?)',
              (ad_id,action,json.dumps(site_ad_snapshot(before,c),ensure_ascii=False) if before else '',json.dumps(site_ad_snapshot(after,c),ensure_ascii=False) if after else '',safe(session.get('adminUsername') or 'admin',100),now()))

def parse_ad_datetime(value):
    """Convert a datetime-local control value (Africa/Nairobi) to UTC ISO."""
    value=safe(value,40)
    if not value:
        return ''
    try:
        parsed=datetime.fromisoformat(value)
    except ValueError:
        raise ValueError('Enter a valid advert start/end date and time.')
    # datetime-local has no offset; interpret it as Kenya time (UTC+3).
    if parsed.tzinfo is None:
        parsed=parsed.replace(tzinfo=timezone(timedelta(hours=3)))
    return parsed.astimezone(timezone.utc).isoformat(timespec='seconds')


def ad_datetime_input(value):
    value=safe(value,60)
    if not value:
        return ''
    try:
        parsed=datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            parsed=parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone(timedelta(hours=3))).strftime('%Y-%m-%dT%H:%M')
    except ValueError:
        return ''
def now(): return datetime.now(timezone.utc).isoformat()
def safe(v,n=5000): return str(v or '').strip()[:n]
def slugify(v):
 import unicodedata
 v=''.join(ch for ch in unicodedata.normalize('NFKD',str(v or '')) if not unicodedata.combining(ch)).lower()
 return re.sub(r'-+','-',re.sub(r'[^a-z0-9]+','-',v)).strip('-')[:75]
def safe_coordinate(value, minimum, maximum):
 try: number=float(str(value).strip())
 except (TypeError,ValueError): return None
 return number if minimum <= number <= maximum else None
def public_image_url(path, origin=None):
 path=safe(path,1200)
 if not path: return ''
 if path.startswith(('https://','http://')): return path
 origin=(origin or current_site()).rstrip('/')
 return origin + ('/' if not path.startswith('/') else '') + path
def safe_url(v):
 v=safe(v,500)
 if not v:return ''
 if not v.startswith(('http://','https://')):v='https://'+v
 return v if urlparse(v).scheme in ('http','https') and urlparse(v).netloc else ''
def school_whatsapp_url(phone, school_name='the institution'):
 digits=re.sub(r'\D','',str(phone or ''))
 if digits.startswith('2540') and len(digits)==13:
  digits='254'+digits[4:]
 elif len(digits)==10 and digits.startswith('0'):
  digits='254'+digits[1:]
 elif len(digits)==9 and digits.startswith(('7','1')):
  digits='254'+digits
 elif digits.startswith('00'):
  digits=digits[2:]
 if not (10 <= len(digits) <= 15):return ''
 message=quote_plus(f'Hello {school_name}, I found your contact on Kenya Schools and would like to make an enquiry.')
 return f'https://wa.me/{digits}?text={message}'
def support_whatsapp_url(phone):
  digits=re.sub(r'\D','',str(phone or ''))
  if digits.startswith('2540') and len(digits)==13:
   digits='254'+digits[4:]
  elif len(digits)==10 and digits.startswith('0'):
   digits='254'+digits[1:]
  elif len(digits)==9 and digits.startswith(('7','1')):
   digits='254'+digits
  elif digits.startswith('00'):
   digits=digits[2:]
  if not (10 <= len(digits) <= 15):return ''
  message=quote_plus('Hello Kenya Schools team. I found your directory and would like assistance.')
  return f'https://wa.me/{digits}?text={message}'
def get_or_create_customer(name,phone,email=''):
 name=safe(name,160); phone=safe(phone,60); email=safe(email,160)
 if not name or not phone: raise ValueError('A contact name and phone number are required to create a customer account.')
 with conn() as c:
  row=c.execute('SELECT id FROM customer_accounts WHERE phone=?',(phone,)).fetchone()
  if row:
   c.execute('UPDATE customer_accounts SET full_name=?,email=? WHERE id=?',(name,email,row['id']))
   return row['id']
  cur=c.execute('INSERT INTO customer_accounts(full_name,email,phone,created_at) VALUES(?,?,?,?)',(name,email,phone,now()))
  return cur.lastrowid

def normalise_contact(value):
 digits=re.sub(r'\D','',str(value or ''))
 if len(digits)==12 and digits.startswith('254'):return digits[-9:]
 if len(digits)==10 and digits.startswith('0'):return digits[-9:]
 return digits

def current_referral_partner():
 raw=request.cookies.get('schools_referral','')
 if not raw:return None
 try: code=referral_serializer.loads(raw,max_age=30*24*60*60)
 except (BadSignature,SignatureExpired,ValueError,TypeError):return None
 with conn() as c:
  row=c.execute("SELECT id,full_name,phone,email,code,status FROM referral_partners WHERE code=? AND status='active'",(code,)).fetchone()
 return dict(row) if row else None

def referral_reward_summary(partner_id):
 with conn() as c:
  row=c.execute("SELECT COUNT(*) AS referrals, SUM(CASE WHEN status='converted' THEN 1 ELSE 0 END) AS converted FROM school_referrals WHERE referrer_id=?",(partner_id,)).fetchone()
  rewards=c.execute("SELECT COALESCE(SUM(amount_kes),0) AS total, COALESCE(SUM(CASE WHEN status IN ('pending_clearance','payable') THEN amount_kes ELSE 0 END),0) AS outstanding, COALESCE(SUM(CASE WHEN status='paid' THEN amount_kes ELSE 0 END),0) AS paid FROM referral_rewards r JOIN school_referrals sr ON sr.id=r.referral_id WHERE sr.referrer_id=?",(partner_id,)).fetchone()
 return {'referrals':row['referrals'] or 0,'converted':row['converted'] or 0,'total':rewards['total'] or 0,'outstanding':rewards['outstanding'] or 0,'paid':rewards['paid'] or 0}

def audit(action,typ='',rid=None,detail=''):
 with conn() as c:c.execute('INSERT INTO audit_events(action,record_type,record_id,detail,created_at) VALUES(?,?,?,?,?)',(action,typ,rid,safe(detail,1000),now()))
def log_error(err,route=''):
 try:
  with conn() as c:c.execute('INSERT INTO admin_errors(level,message,route,stack,created_at) VALUES(?,?,?,?,?)',('error',safe(err,1000),route,safe(repr(err),6000),now()))
 except Exception:pass
 app.logger.exception('Application error')
def format_date(v):
 try:return datetime.fromisoformat(v.replace('Z','+00:00')).strftime('%-d %b %Y')
 except:return ''
def join_nonempty(items,sep=', '):return sep.join(str(x) for x in items if x)
def filter_nonempty(items):return [x for x in items if x]
COUNTIES=['Baringo','Bomet','Bungoma','Busia','Elgeyo-Marakwet','Embu','Garissa','Homa Bay','Isiolo','Kajiado','Kakamega','Kericho','Kiambu','Kilifi','Kirinyaga','Kisii','Kisumu','Kitui','Kwale','Laikipia','Lamu','Machakos','Makueni','Mandera','Marsabit','Meru','Migori','Mombasa','Murang’a','Nairobi','Nakuru','Nandi','Narok','Nyamira','Nyandarua','Nyeri','Samburu','Siaya','Taita-Taveta','Tana River','Tharaka-Nithi','Trans Nzoia','Turkana','Uasin Gishu','Vihiga','Wajir','West Pokot']

# Approximate county-seat reference positions for map discovery. These markers show a
# county's general reference town only; they are NOT school locations or verified campus pins.
COUNTY_MAP_REFERENCES={
 'Baringo':('Kabarnet',-0.4911,35.7434),'Bomet':('Bomet',-0.7813,35.3416),
 'Bungoma':('Bungoma',0.5635,34.5606),'Busia':('Busia',0.4608,34.1115),
 'Elgeyo-Marakwet':('Iten',0.6703,35.5081),'Embu':('Embu',-0.5389,37.4596),
 'Garissa':('Garissa',-0.4532,39.6461),'Homa Bay':('Homa Bay',-0.5273,34.4571),
 'Isiolo':('Isiolo',0.3546,37.5822),'Kajiado':('Kajiado',-1.8524,36.7768),
 'Kakamega':('Kakamega',0.2827,34.7519),'Kericho':('Kericho',-0.3676,35.2831),
 'Kiambu':('Kiambu',-1.1714,36.8356),'Kilifi':('Kilifi',-3.6305,39.8499),
 'Kirinyaga':('Kerugoya',-0.4989,37.2803),'Kisii':('Kisii',-0.6817,34.7667),
 'Kisumu':('Kisumu',-0.0917,34.7680),'Kitui':('Kitui',-1.3667,38.0106),
 'Kwale':('Kwale',-4.1737,39.4521),'Laikipia':('Rumuruti',0.2642,36.5385),
 'Lamu':('Lamu',-2.2717,40.9020),'Machakos':('Machakos',-1.5177,37.2634),
 'Makueni':('Wote',-1.7808,37.6288),'Mandera':('Mandera',3.9366,41.8670),
 'Marsabit':('Marsabit',2.3347,37.9899),'Meru':('Meru',0.0463,37.6559),
 'Migori':('Migori',-1.0634,34.4731),'Mombasa':('Mombasa',-4.0435,39.6682),
 'Murang’a':('Murang’a',-0.7210,37.1526),'Nairobi':('Nairobi',-1.2864,36.8172),
 'Nakuru':('Nakuru',-0.3031,36.0800),'Nandi':('Kapsabet',0.2039,35.1050),
 'Narok':('Narok',-1.0783,35.8601),'Nyamira':('Nyamira',-0.5633,34.9358),
 'Nyandarua':('Ol Kalou',-0.2700,36.3798),'Nyeri':('Nyeri',-0.4167,36.9500),
 'Samburu':('Maralal',1.0960,36.6980),'Siaya':('Siaya',0.0607,34.2881),
 'Taita-Taveta':('Mwatate',-3.5050,38.3770),'Tana River':('Hola',-1.4820,40.0334),
 'Tharaka-Nithi':('Kathwana',-0.3104,37.7700),'Trans Nzoia':('Kitale',1.0157,35.0062),
 'Turkana':('Lodwar',3.1190,35.5973),'Uasin Gishu':('Eldoret',0.5143,35.2698),
 'Vihiga':('Mbale',0.0810,34.7239),'Wajir':('Wajir',1.7471,40.0573),
 'West Pokot':('Kapenguria',1.2389,35.1110)
}

# Institution-specific photographs with source and reuse metadata.
# Only records with the matching institution slug are eligible; no institution is added or recategorised.
CC_BY_SA='https://creativecommons.org/licenses/by-sa/4.0/'
def commons_file(filename):
 from urllib.parse import quote
 return 'https://commons.wikimedia.org/wiki/Special:FilePath/'+quote(filename,safe='')+'?width=1280'
PHOTO_ASSETS={
 'alliance-high-school':[
  {'url':'https://upload.wikimedia.org/wikipedia/commons/thumb/8/8f/New_Complex_at_Alliance_High_School.jpg/1280px-New_Complex_at_Alliance_High_School.jpg','title':'New Complex at Alliance High School','author':'Hansie453','source':'https://commons.wikimedia.org/wiki/File:New_Complex_at_Alliance_High_School.jpg','license':'CC BY-SA 4.0','license_url':CC_BY_SA},
  {'url':'https://thumb.wikimedia.org/wikipedia/commons/thumb/0/0f/Alliance_High_School_Administration_Block_-_Back_View.jpg/1280px-Alliance_High_School_Administration_Block_-_Back_View.jpg','title':'Alliance High School Administration Block, rear view','author':'NevilleOmangi','source':'https://commons.wikimedia.org/wiki/File:Alliance_High_School_Administration_Block_-_Back_View.jpg','license':'CC BY-SA 4.0','license_url':CC_BY_SA}
 ],
 'university-of-nairobi':[
  {'url':commons_file('University of Nairobi, 2025 (01).jpg'),'title':'University of Nairobi: Gandhi Wing and University Towers','author':'Bahnfrend','source':'https://commons.wikimedia.org/wiki/File:University_of_Nairobi,_2025_(01).jpg','license':'CC BY-SA 4.0','license_url':CC_BY_SA},
  {'url':'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f3/University_of_Nairobi_Entrance.jpg/1280px-University_of_Nairobi_Entrance.jpg','title':'University of Nairobi Entrance','author':'EstherWikipedian','source':'https://commons.wikimedia.org/wiki/File:University_of_Nairobi_Entrance.jpg'},
  {'url':'https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b6/University_of_Nairobi_Tower.jpg/1280px-University_of_Nairobi_Tower.jpg','title':'University of Nairobi Tower','author':'EstherWikipedian','source':'https://commons.wikimedia.org/wiki/File:University_of_Nairobi_Tower.jpg'},
  {'url':'https://thumb.wikimedia.org/wikipedia/commons/thumb/2/28/University_of_Nairobi_Mahatma_Gandhi_Memorial_Library.jpg/1280px-University_of_Nairobi_Mahatma_Gandhi_Memorial_Library.jpg','title':'University of Nairobi Mahatma Gandhi Memorial Library','author':'EstherWikipedian','source':'https://commons.wikimedia.org/wiki/File:University_of_Nairobi_Mahatma_Gandhi_Memorial_Library.jpg'},
  {'url':commons_file('University of Nairobi, Kenya.jpg'),'title':'University of Nairobi, outside view','author':'EstherWikipedian','source':'https://commons.wikimedia.org/wiki/File:University_of_Nairobi,_Kenya.jpg'}
 ],
 'kenyatta-university':[
  {'url':commons_file('Kenyatta University Library View from the Central Adminstration Complex.jpg'),'title':'Kenyatta University Library and Central Administration Complex','author':'Endesia94','source':'https://commons.wikimedia.org/wiki/File:Kenyatta_University_Library_View_from_the_Central_Adminstration_Complex.jpg','license':'CC BY-SA 4.0','license_url':CC_BY_SA},
  {'url':'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e7/Kenyatta_University_Entrance.jpg/1280px-Kenyatta_University_Entrance.jpg','title':'Kenyatta University Entrance','author':'Thorkild Tylleskar','source':'https://commons.wikimedia.org/wiki/File:Kenyatta_University_Entrance.jpg'},
  {'url':'https://thumb.wikimedia.org/wikipedia/commons/thumb/2/2f/KenyattaUnivAdmin.jpg/960px-KenyattaUnivAdmin.jpg','title':'Kenyatta University Central Administration Complex','author':'Thorkild Tylleskar','source':'https://commons.wikimedia.org/wiki/File:KenyattaUnivAdmin.jpg'},
  {'url':'https://thumb.wikimedia.org/wikipedia/commons/thumb/2/2b/KenyattaUnivLibrary.jpg/960px-KenyattaUnivLibrary.jpg','title':'Kenyatta University Library','author':'Thorkild Tylleskar','source':'https://commons.wikimedia.org/wiki/File:KenyattaUnivLibrary.jpg'},
  {'url':'https://thumb.wikimedia.org/wikipedia/commons/thumb/7/7f/KenyattaUnivCampanile.jpg/960px-KenyattaUnivCampanile.jpg','title':'Kenyatta University Campanile','author':'Thorkild Tylleskar','source':'https://commons.wikimedia.org/wiki/File:KenyattaUnivCampanile.jpg'},
  {'url':commons_file('KenyattaUnivComputerCentre.jpg'),'title':'Kenyatta University Computer Centre','author':'Thorkild Tylleskar','source':'https://commons.wikimedia.org/wiki/File:KenyattaUnivComputerCentre.jpg'}
 ],
 'strathmore-university':[
  {'url':commons_file('Strathmore-University-Management-science-building.jpg'),'title':'Strathmore University Management Science Building','author':'Strathmore University Kenya','source':'https://commons.wikimedia.org/wiki/File:Strathmore-University-Management-science-building.jpg','license':'CC BY-SA 4.0','license_url':CC_BY_SA},
  {'url':commons_file('Strathmore University Student Centre.jpg'),'title':'Strathmore University Student Centre','author':'Strathmore University Kenya','source':'https://commons.wikimedia.org/wiki/File:Strathmore_University_Student_Centre.jpg'},
  {'url':commons_file('Strathmore University Library by night.jpg'),'title':'Strathmore University Library','author':'Strathmore University Kenya','source':'https://commons.wikimedia.org/wiki/File:Strathmore_University_Library_by_night.jpg'},
  {'url':commons_file('Strathmore-University.jpg'),'title':'Strathmore University students walking to class','author':'Strathmore University Kenya','source':'https://commons.wikimedia.org/wiki/File:Strathmore-University.jpg'}
 ],
 'mangu-high-school':[
  {'url':commons_file("Mang'u High School.png"),'title':"Mang'u High School administration block",'author':'Anthony Mudhoka','source':"https://commons.wikimedia.org/wiki/File:Mang%27u_High_School.png",'license':'CC BY-SA 4.0','license_url':'https://creativecommons.org/licenses/by-sa/4.0/'}
 ],
 'kenya-high-school':[
  {'url':'https://upload.wikimedia.org/wikipedia/commons/thumb/c/cb/The_Kenya_High_School_Main_Gate.jpg/1280px-The_Kenya_High_School_Main_Gate.jpg','title':'The Kenya High School Main Gate','author':'Lilly Stein','source':'https://commons.wikimedia.org/wiki/File:The_Kenya_High_School_Main_Gate.jpg'}
 ],
 'kenya-medical-training-college-karen':[
  {'url':commons_file('Kenya Medical Training College Karen Campus entrance.jpg'),'title':'Kenya Medical Training College Karen Campus entrance','author':'Sdkb','source':'https://commons.wikimedia.org/wiki/File:Kenya_Medical_Training_College_Karen_Campus_entrance.jpg'}
 ],
 'jomo-kenyatta-university-of-agriculture-and-technology':[
  {'url':commons_file('New Science Complex Building JKUAT.JPG'),'title':'JKUAT Main Campus — New Science Complex','author':'Stephenwanjau','source':'https://commons.wikimedia.org/wiki/File:New_Science_Complex_Building_JKUAT.JPG','license':'CC BY-SA 3.0','license_url':'https://creativecommons.org/licenses/by-sa/3.0/'},
  {'url':commons_file('JKUAT-Main-Campus-Gate-A.jpg'),'title':'JKUAT Main Campus Gate A','author':'Onsomu','source':'https://commons.wikimedia.org/wiki/File:JKUAT-Main-Campus-Gate-A.jpg'}
 ],
 'alupe-university':[
  {'url':commons_file('Alupe University Administration Block.jpg'),'title':'Alupe University Administration Block','author':'Totibine','source':'https://commons.wikimedia.org/wiki/File:Alupe_University_Administration_Block.jpg'}
 ],
 'maseno-school':[
  {'url':commons_file('Maseno School Photo.jpg'),'title':'Maseno School group photograph beside the dining hall','author':'Ajwoga','source':'https://commons.wikimedia.org/wiki/File:Maseno_School_Photo.jpg','license':'CC BY-SA 3.0','license_url':'https://creativecommons.org/licenses/by-sa/3.0/'}
 ],
 'mount-kenya-university':[
  {'url':commons_file('CT MKU.png'),'title':'Mount Kenya University Thika Main Campus','author':'Jwkoigi','source':'https://commons.wikimedia.org/wiki/File:CT_MKU.png','license':'CC BY-SA 4.0','license_url':CC_BY_SA}
 ],
 'pwani-university':[
  {'url':commons_file('Pwani University Gate signage.jpg'),'title':'Pwani University main gate','author':'Queen Asali','source':'https://commons.wikimedia.org/wiki/File:Pwani_University_Gate_signage.jpg','license':'CC BY-SA 4.0','license_url':CC_BY_SA}
 ],
 'brookhouse-school':[
  {'url':commons_file('Brook House School.jpg'),'title':'Brookhouse School entrance, Nairobi','author':'safaritravelplus','source':'https://commons.wikimedia.org/wiki/File:Brook_House_School.jpg','license':'CC0 1.0','license_url':'https://creativecommons.org/publicdomain/zero/1.0/'}
 ],
 # No image is assigned to SPU Limuru yet: the accessible official-campus photograph
 # found during this release has no stated reuse licence. Do not substitute its
 # Nairobi Church House campus or an unrelated Limuru building.
 'st-pauls-university':[],
 'kenya-utalii-college':[
  {'url':commons_file('Utalii Hotel.jpg'),'title':'Utalii Hotel — Kenya Utalii College training hotel','author':'Stephen wanjau','source':'https://commons.wikimedia.org/wiki/File:Utalii_Hotel.jpg','license':'CC BY-SA 3.0','license_url':'https://creativecommons.org/licenses/by-sa/3.0/'}
 ],
 'machakos-university':[
  {'url':commons_file('Machakos University gate.jpg'),'title':'Machakos University main gate','author':'Giovanni Cerretani','source':'https://commons.wikimedia.org/wiki/File:Machakos_University_gate.jpg','license':'CC BY-SA 4.0','license_url':CC_BY_SA}
 ],
 'kca-university':[
  {'url':commons_file('KCA University.jpg'),'title':'KCA University main campus, Ruaraka','author':'Eddie Ogyner','source':'https://commons.wikimedia.org/wiki/File:KCA_University.jpg','license':'CC BY-SA 4.0','license_url':CC_BY_SA}
 ],
 'aga-khan-academy-mombasa':[
  {'url':commons_file('Aga Khan Academy, Mombasa.JPG'),'title':'Aga Khan Academy Mombasa campus','author':'Danish Dhamani','source':'https://commons.wikimedia.org/wiki/File:Aga_Khan_Academy,_Mombasa.JPG','license':'CC BY-SA 3.0','license_url':'https://creativecommons.org/licenses/by-sa/3.0/'}
 ],
 'technical-university-of-kenya':[
  {'url':commons_file('The Technical University of Kenya.jpg'),'title':'Technical University of Kenya landmark building','author':'Harryamwayi','source':'https://commons.wikimedia.org/wiki/File:The_Technical_University_of_Kenya.jpg','license':'CC BY-SA 4.0','license_url':CC_BY_SA}
 ]
}
HERO_PHOTO=PHOTO_ASSETS['university-of-nairobi'][0]
PHOTO_CREDITS={item['url']:item for group in PHOTO_ASSETS.values() for item in group}
# Migrate only exact URLs previously assigned by this app as default images.
# User-uploaded and owner-selected media is never replaced by these rules.
RELEASE14_DEFAULT_PHOTO_REPLACEMENTS = {
 commons_file('Mount Kenya University, Nakuru.jpg'): commons_file('CT MKU.png'),
 commons_file('Pwani University grounds.jpg'): commons_file('Pwani University Gate signage.jpg'),
 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f3/University_of_Nairobi_Entrance.jpg/1280px-University_of_Nairobi_Entrance.jpg': commons_file('University of Nairobi, 2025 (01).jpg'),
 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e7/Kenyatta_University_Entrance.jpg/1280px-Kenyatta_University_Entrance.jpg': commons_file('Kenyatta University Library View from the Central Adminstration Complex.jpg'),
 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e1/Mang%27u_High_School.png/500px-Mang%27u_High_School.png': commons_file("Mang'u High School.png"),
 'https://upload.wikimedia.org/wikipedia/commons/1/17/Mang%27uhigh.jpg': commons_file("Mang'u High School.png"),
 commons_file("Mang'uhigh.jpg"): commons_file("Mang'u High School.png"),
 commons_file('JKUAT-Main-Campus-Gate-A.jpg'): commons_file('New Science Complex Building JKUAT.JPG'),
 # This former default showed SPU's Nairobi Church House site, not the Limuru main campus.
 # Retire that incorrect default instead of implying it is the Limuru campus.
 commons_file('Church house.jpg'): '',
}
def apply_real_photo_defaults():
 # Remove the retired generic hero, preserve owner media, and migrate only exact
 # historical default URLs listed above. Empty mapping values retire a wrong default.
 with conn() as c:
  rows=c.execute('SELECT id,slug,cover_path,photos_json FROM schools').fetchall()
  for row in rows:
   old_cover=(row['cover_path'] or '').strip()
   cover=RELEASE14_DEFAULT_PHOTO_REPLACEMENTS.get(old_cover,old_cover)
   raw=(row['photos_json'] or '').strip()
   try:
    gallery=json.loads(raw) if raw else []
    if not isinstance(gallery,list): gallery=[]
   except Exception:
    gallery=[]
   cleaned_gallery=[]
   for item in gallery:
    if not isinstance(item,str) or not item.strip():
     continue
    item=item.strip()
    if item=='/images/school-hero.webp' or item.endswith('/school-hero.webp'):
     continue
    item=RELEASE14_DEFAULT_PHOTO_REPLACEMENTS.get(item,item)
    if not item:
     continue
    if item not in cleaned_gallery:
     cleaned_gallery.append(item)
   cover_is_placeholder=(not cover or cover=='/images/school-hero.webp' or cover.endswith('/school-hero.webp'))
   assets=PHOTO_ASSETS.get(row['slug'],[])
   if cover_is_placeholder:
    cover=cleaned_gallery[0] if cleaned_gallery else (assets[0]['url'] if assets else '')
   # Keep the historical behaviour of adding a default gallery only when there
   # is no gallery at all. Never append to or replace an existing user gallery.
   if not cleaned_gallery and assets:
    cleaned_gallery=[item['url'] for item in assets]
   new_gallery=json.dumps(cleaned_gallery,ensure_ascii=False)
   if cover!=(row['cover_path'] or '').strip() or new_gallery!=(raw or '[]'):
    c.execute('UPDATE schools SET cover_path=?,photos_json=? WHERE id=?',(cover,new_gallery,row['id']))

def photo_attribution(url):
 item=PHOTO_CREDITS.get(str(url or '').strip())
 if not item:return None
 result=dict(item)
 result['licenseLabel']=item.get('license','CC BY-SA 4.0')
 result['licenseUrl']=item.get('license_url',CC_BY_SA)
 return result
def institution_initials(name):
 words=[x for x in re.split(r'\s+',str(name or '').strip()) if x]
 if not words:return 'SC'
 return ''.join(word[0] for word in words[:2]).upper()
app.jinja_env.globals.update(formatDate=format_date,join_nonempty=join_nonempty,filter_nonempty=filter_nonempty,phone_digits=lambda value: re.sub(r'[^0-9]','',str(value or '')),current_year=datetime.now().year,photoAttribution=photo_attribution,institutionInitials=institution_initials)
SEED=[('Alliance High School','alliance-high-school','school','Public','Secondary','Kiambu','Kikuyu','Boarding','Boys','Secondary education','https://www.alliancehighschool.ac.ke/','A recognised Kenyan secondary school in Kikuyu, Kiambu County. This directory profile is an introductory listing; contact the school directly for current admissions, fees and requirements.'),('Strathmore School','strathmore-school','school','Private','Primary, Junior, Secondary','Nairobi','Lavington','Day','','Contact institution for current curriculum details','https://www.strathmore.ac.ke/','A private school located in Lavington, Nairobi. Explore its official website for current school-life, admissions and transfer information.'),('University of Nairobi','university-of-nairobi','university','Public','University','Nairobi','Nairobi','','Mixed','Degree and postgraduate programmes','https://www.uonbi.ac.ke/','A public university based in Nairobi with multiple campuses and academic programmes. Visit the official website for current courses, admissions and campus information.'),('Kenyatta University','kenyatta-university','university','Public','University','Nairobi','Kahawa','','Mixed','Degree and postgraduate programmes','https://www.ku.ac.ke/','A public university whose main campus is in Kahawa, Nairobi County. Visit the official university website for current programmes, admissions and campus details.'),('Kenya Utalii College','kenya-utalii-college','college','Public','College / TVET','Nairobi','Off Thika Road','','Mixed','Hospitality and tourism training','https://utalii.ac.ke/','A hospitality and tourism training institution with its main campus off Thika Road in Nairobi. Visit the official website for current programmes, admissions and campus information.')]
with conn() as c:
 if c.execute('SELECT COUNT(*) FROM schools').fetchone()[0]==0:
  for r in SEED:
   name,slug,cat,own,levels,county,town,accom,gender,curr,web,desc=r; t=now()
   c.execute("INSERT INTO schools(name,slug,category,ownership,levels,county,sub_county,constituency,town,accommodation,gender,curriculum,website,description,trust_status,promotion_tier,status,source_note,is_seeded,posted_at,expires_at,last_renewed_at,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,'recognised','none','published',?,1,?,'',?,?,?)",(name,slug,cat,own,levels,county,'','',town,accom,gender,curr,web,desc,'Recognised public-information listing. The institution has not yet claimed or confirmed this profile on SCHOOLS.',t,t,t,t))


# Additional institution records for the national showcase. Existing records are
# never overwritten; institution confirmation remains separate from listing status.
FEATURED_INSTITUTIONS = [
 ('Mang’u High School','mangu-high-school','school','Public','Secondary','Kiambu','Thika','Boarding','Boys','Secondary education','https://www.manguhigh.sc.ke/','A national boys’ boarding school in Thika, Kiambu County. Explore the institution profile and contact the school directly for current admissions and reporting information.'),
 ('Alliance High School','alliance-high-school','school','Public','Secondary','Kiambu','Kikuyu','Boarding','Boys','Secondary education','https://www.alliancehighschool.ac.ke/','A long-established national boys’ boarding school in Kikuyu, Kiambu County. Confirm current admissions and reporting information directly with the school.'),
 ('Kenyatta University','kenyatta-university','university','Public','University','Nairobi','Kahawa','','Mixed','Degree and postgraduate programmes','https://www.ku.ac.ke/','A public university with its main campus in Kahawa, Nairobi County. Confirm current programmes and admissions directly with the university.'),
 ('University of Nairobi','university-of-nairobi','university','Public','University','Nairobi','Nairobi','','Mixed','Degree and postgraduate programmes','https://www.uonbi.ac.ke/','A public university based in Nairobi with multiple campuses and academic programmes. Confirm current programmes and admissions directly with the university.'),
 ('Strathmore University','strathmore-university','university','Private','University','Nairobi','Madaraka','','Mixed','Degree and postgraduate programmes','https://strathmore.edu/','A private university in Nairobi. Explore its official website for current programmes, admissions and campus information.'),
 ('Kenya Medical Training College – Karen Campus','kenya-medical-training-college-karen','college','Public','College / TVET','Nairobi','Karen','','Mixed','Medical and health training','https://kmtc.ac.ke/','A Kenya Medical Training College campus in Karen, Nairobi. Confirm current courses and admissions directly with KMTC.'),
 ('Jomo Kenyatta University of Agriculture and Technology','jomo-kenyatta-university-of-agriculture-and-technology','university','Public','University','Kiambu','Juja','','Mixed','Agriculture, engineering, technology and applied sciences','https://www.jkuat.ac.ke/','A public university based in Juja, Kiambu County. Visit the official university website for programmes and admissions.'),
 ('Alupe University','alupe-university','university','Public','University','Busia','Busia','','Mixed','University programmes','https://au.ac.ke/','A public university in Busia County, with its main campus along the Busia–Malaba Road.'),
 ('Mount Kenya University','mount-kenya-university','university','Private','University','Kiambu','Thika','','Mixed','Degree, diploma and certificate programmes','https://mku.ac.ke/','A private university with its main campus in Thika, Kiambu County. Confirm current programmes and campus details with the university.'),
 ('Potterhouse School','potterhouse-school','school','Private','International school; Kindergarten to Key Stage 5','Nairobi','Runda / Kiambu Road','Day','Mixed','International school; British National Curriculum','https://potterhouseschool.ac.ke/','Potterhouse School operates junior and senior school campuses in Runda and off Kiambu Road, Nairobi.'),
 ('SABIS International School – Runda','sabis-international-school-runda','school','Private','International school','Nairobi','Runda','Day','Mixed','SABIS system; IGCSE, AS and A Levels, AP and SAT','https://sabisrunda.sabis.net/','An international school in Runda, Nairobi, and a member of the SABIS Network.'),
 ('Pwani University','pwani-university','university','Public','University','Kilifi','Kilifi','','Mixed','University programmes','https://pu.ac.ke/','A public university situated in Kilifi County, in the coastal town of Kilifi.'),
 ('Brookhouse School','brookhouse-school','school','Private','International school; Kindergarten, Primary, Secondary and Sixth Form','Nairobi','Karen and Runda','Day and boarding','Mixed','British National Curriculum; IGCSE; A-levels','https://www.brookhouse.ac.ke/','A private international school with campuses in Karen and Runda, Nairobi. Boarding is available at the Karen campus.'),
 ('St. Paul’s University','st-pauls-university','university','Private','University','Kiambu','Limuru','','Mixed','Undergraduate and postgraduate programmes','https://spu.ac.ke/','A private chartered university with its main campus in Limuru and additional campuses in Nairobi and Nakuru.'),
 ('Kenya Utalii College','kenya-utalii-college','college','Public','College / TVET','Nairobi','Off Thika Road','','Mixed','Hospitality and tourism training','https://utalii.ac.ke/','A public hospitality and tourism training college with its main campus off Thika Road in Nairobi.'),
 ('Machakos University','machakos-university','university','Public','University','Machakos','Machakos','','Mixed','University programmes','https://mksu.ac.ke/','A public university in Machakos County. This directory profile helps learners discover the campus and its available information.'),
 ('KCA University','kca-university','university','Private','University','Nairobi','Ruaraka','','Mixed','University programmes','https://www.kcau.ac.ke/','A private university with its main campus in Ruaraka, Nairobi County.'),
 ('Aga Khan Academy Mombasa','aga-khan-academy-mombasa','school','Private','International school','Mombasa','Mombasa','','Mixed','International education','https://www.agakhanacademies.org/mombasa','An international school campus in Mombasa County.'),
 ('Chuka University','chuka-university','university','Public','University','Tharaka-Nithi','Chuka','','Mixed','University programmes','https://www.chuka.ac.ke/','A public university based in Chuka, Tharaka-Nithi County.'),
 ('Technical University of Kenya','technical-university-of-kenya','university','Public','University','Nairobi','Nairobi CBD','','Mixed','Technical and applied university programmes','https://tukenya.ac.ke/','A public technical university in Nairobi’s central business district.')
]
# Expanded public university and TVET directory seed. Names and primary locations are
# drawn from the Universities Fund / CUE and Ministry of Education / TVET directories.
# These are directory entries, not a promise that every course or current intake is licensed.
FEATURED_INSTITUTIONS.extend([
 ('University of Nairobi','university-of-nairobi-main','university','Public','University','Nairobi','Nairobi','','Mixed','Degree and postgraduate programmes','https://www.uonbi.ac.ke/','Public chartered university. Confirm current programmes and admissions with the university.'),
 ('Moi University','moi-university','university','Public','University','Uasin Gishu','Eldoret','','Mixed','Degree and postgraduate programmes','https://www.mu.ac.ke/','Public chartered university. Confirm current programmes, campus and admissions details directly.'),
 ('Kenyatta University','kenyatta-university-main','university','Public','University','Nairobi','Kahawa','','Mixed','Degree and postgraduate programmes','https://www.ku.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Egerton University','egerton-university','university','Public','University','Nakuru','Njoro','','Mixed','Degree and postgraduate programmes','https://www.egerton.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Maseno University','maseno-university','university','Public','University','Kisumu','Maseno','','Mixed','Degree and postgraduate programmes','https://www.maseno.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Masinde Muliro University of Science and Technology','masinde-muliro-university','university','Public','University','Kakamega','Kakamega','','Mixed','Science, technology and other university programmes','https://www.mmust.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Dedan Kimathi University of Technology','dedan-kimathi-university','university','Public','University','Nyeri','Nyeri','','Mixed','Technology, engineering and applied programmes','https://www.dkut.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Kisii University','kisii-university','university','Public','University','Kisii','Kisii','','Mixed','Degree and postgraduate programmes','https://www.kisiiuniversity.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('University of Eldoret','university-of-eldoret','university','Public','University','Uasin Gishu','Eldoret','','Mixed','Degree and postgraduate programmes','https://www.uoeld.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Maasai Mara University','maasai-mara-university','university','Public','University','Narok','Narok','','Mixed','Degree and postgraduate programmes','https://www.mmarau.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Jaramogi Oginga Odinga University of Science and Technology','jooust','university','Public','University','Siaya','Bondo','','Mixed','Science, technology and applied programmes','https://www.jooust.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Laikipia University','laikipia-university','university','Public','University','Laikipia','Nyahururu','','Mixed','Degree and postgraduate programmes','https://www.laikipia.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Garissa University','garissa-university','university','Public','University','Garissa','Garissa','','Mixed','Degree and postgraduate programmes','https://www.gau.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Karatina University','karatina-university','university','Public','University','Nyeri','Karatina','','Mixed','Degree and postgraduate programmes','https://www.karu.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Kibabii University','kibabii-university','university','Public','University','Bungoma','Bungoma','','Mixed','Degree and postgraduate programmes','https://www.kibu.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Kirinyaga University','kirinyaga-university','university','Public','University','Kirinyaga','Kutus','','Mixed','Degree and postgraduate programmes','https://www.kyu.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Meru University of Science and Technology','meru-university-science-technology','university','Public','University','Meru','Meru','','Mixed','Science, technology and applied programmes','https://www.must.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Multimedia University of Kenya','multimedia-university','university','Public','University','Nairobi','Ongata Rongai','','Mixed','Media, technology and university programmes','https://www.mmu.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ("Murang’a University of Technology",'muranga-university-technology','university','Public','University','Murang’a','Murang’a','','Mixed','Technology and applied university programmes','https://www.mut.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Rongo University','rongo-university','university','Public','University','Migori','Rongo','','Mixed','Degree and postgraduate programmes','https://www.rongovarsity.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('South Eastern Kenya University','south-eastern-kenya-university','university','Public','University','Kitui','Kitui','','Mixed','Degree and postgraduate programmes','https://www.seku.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Taita Taveta University','taita-taveta-university','university','Public','University','Taita-Taveta','Voi','','Mixed','Science, engineering and university programmes','https://www.ttu.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Technical University of Mombasa','technical-university-mombasa','university','Public','University','Mombasa','Mombasa Island','','Mixed','Technical and applied university programmes','https://www.tum.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('University of Embu','university-of-embu','university','Public','University','Embu','Embu','','Mixed','Degree and postgraduate programmes','https://www.embuni.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('University of Kabianga','university-of-kabianga','university','Public','University','Kericho','Kabianga','','Mixed','Degree and postgraduate programmes','https://www.kabianga.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Co-operative University of Kenya','co-operative-university-kenya','university','Public','University','Nairobi','Karen','','Mixed','Co-operative, business and university programmes','https://www.cuk.ac.ke/','Public chartered university. Confirm current programmes and admissions directly.'),
 ('Kaimosi Friends University','kaimosi-friends-university','university','Public','University','Vihiga','Kaimosi','','Mixed','Degree and postgraduate programmes','https://www.kafu.ac.ke/','Public university. Confirm current programmes and admissions directly.'),
 ('Open University of Kenya','open-university-of-kenya','university','Public','University','Nairobi','Konza / online','','Mixed','Open and distance learning programmes','https://ouk.ac.ke/','Public specialised degree-awarding institution. Confirm current programmes and admissions directly.'),
 ('Bomet University College','bomet-university-college','university','Public','University College','Bomet','Bomet','','Mixed','University programmes','https://www.buc.ac.ke/','Public university college listed by the Universities Fund. Confirm current programme approvals and admissions.'),
 ('Alupe University College','alupe-university-college','university','Public','University College','Busia','Busia','','Mixed','University programmes','https://www.auc.ac.ke/','Public university college listed by the Universities Fund. Confirm current programme approvals and admissions.'),
 ('Tom Mboya University','tom-mboya-university','university','Public','University','Homa Bay','Homa Bay','','Mixed','University programmes','https://www.tmu.ac.ke/','Public university institution. Confirm current programme approvals and admissions.'),
 ('Tharaka University','tharaka-university','university','Public','University','Tharaka-Nithi','Marimanti','','Mixed','University programmes','https://tharaka.ac.ke/','University institution listed by the Universities Fund. Confirm current programme approvals and admissions.'),
 ('Kisumu National Polytechnic','kisumu-national-polytechnic','college','Public','College / TVET','Kisumu','Kisumu','','Mixed','Technical and vocational training','https://kisumupoly.ac.ke/','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Kabete National Polytechnic','kabete-national-polytechnic','college','Public','College / TVET','Nairobi','Kabete','','Mixed','Technical and vocational training','https://kabetepoly.ac.ke/','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('The Nairobi National Polytechnic','nairobi-national-polytechnic','college','Public','College / TVET','Nairobi','Nairobi CBD','','Mixed','Technical and vocational training','https://nairobipoly.ac.ke/','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('The Eldoret National Polytechnic','eldoret-national-polytechnic','college','Public','College / TVET','Uasin Gishu','Eldoret','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('The Kenya Coast National Polytechnic','kenya-coast-national-polytechnic','college','Public','College / TVET','Mombasa','Mombasa','','Mixed','Technical and vocational training','https://kenyacoastpoly.ac.ke/','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Kisii National Polytechnic','kisii-national-polytechnic','college','Public','College / TVET','Kisii','Kisii','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Kitale National Polytechnic','kitale-national-polytechnic','college','Public','College / TVET','Trans Nzoia','Kitale','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Meru National Polytechnic','meru-national-polytechnic','college','Public','College / TVET','Meru','Meru','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('North Eastern National Polytechnic','north-eastern-national-polytechnic','college','Public','College / TVET','Garissa','Garissa','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Nyeri National Polytechnic','nyeri-national-polytechnic','college','Public','College / TVET','Nyeri','Nyeri','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Sigalagala National Polytechnic','sigalagala-national-polytechnic','college','Public','College / TVET','Kakamega','Sigalagala','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Nyandarua National Polytechnic','nyandarua-national-polytechnic','college','Public','College / TVET','Nyandarua','Ol Kalau','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Tseikuru National Polytechnic','tseikuru-national-polytechnic','college','Public','College / TVET','Kitui','Tseikuru','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Kajiado National Polytechnic','kajiado-national-polytechnic','college','Public','College / TVET','Kajiado','Kajiado','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Kaiboi National Polytechnic','kaiboi-national-polytechnic','college','Public','College / TVET','Nandi','Kaiboi','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Jeremiah Nyagah National Polytechnic','jeremiah-nyagah-national-polytechnic','college','Public','College / TVET','Embu','Embu','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Bungoma National Polytechnic','bungoma-national-polytechnic','college','Public','College / TVET','Bungoma','Bungoma','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Shamberere National Polytechnic','shamberere-national-polytechnic','college','Public','College / TVET','Kakamega','Shamberere','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Kericho National Polytechnic','kericho-national-polytechnic','college','Public','College / TVET','Kericho','Kericho','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Baringo National Polytechnic','baringo-national-polytechnic','college','Public','College / TVET','Baringo','Kabarnet','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Rift Valley National Polytechnic','rift-valley-national-polytechnic','college','Public','College / TVET','Nakuru','Nakuru','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Kiambu National Polytechnic','kiambu-national-polytechnic','college','Public','College / TVET','Kiambu','Kiambu','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Taita Taveta National Polytechnic','taita-taveta-national-polytechnic','college','Public','College / TVET','Taita-Taveta','Voi','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Michuki National Polytechnic','michuki-national-polytechnic','college','Public','College / TVET','Murang’a','Kangema','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Mawego National Polytechnic','mawego-national-polytechnic','college','Public','College / TVET','Homa Bay','Mawego','','Mixed','Technical and vocational training','','National Polytechnic listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Bondo Technical Training Institute','bondo-technical-training-institute','college','Public','College / TVET','Siaya','Bondo','','Mixed','Technical and vocational training','','Technical training institute listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Njoro Technical Training Institute','njoro-technical-training-institute','college','Public','College / TVET','Nakuru','Njoro','','Mixed','Technical and vocational training','','Technical training institute listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Aldai Technical Training Institute','aldai-technical-training-institute','college','Public','College / TVET','Nandi','Aldai','','Mixed','Technical and vocational training','','Technical training institute listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Nkabune Technical Training Institute','nkabune-technical-training-institute','college','Public','College / TVET','Meru','Meru','','Mixed','Technical and vocational training','','Technical training institute listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
 ('Musakasa Technical Training Institute','musakasa-technical-training-institute','college','Public','College / TVET','Bungoma','Musakasa','','Mixed','Technical and vocational training','','Technical training institute listed by the Ministry of Education / TVET. Check the current TVETA register and course approval before enrolling.'),
])

def import_featured_institutions():
 timestamp=now(); added=0
 with conn() as c:
  for row in FEATURED_INSTITUTIONS:
   name,slug,category,ownership,levels,county,town,accommodation,gender,curriculum,website,description=row
   if c.execute('SELECT 1 FROM schools WHERE slug=? OR (lower(name)=lower(?) AND lower(county)=lower(?))',(slug,name,county)).fetchone():
    continue
   c.execute("""INSERT INTO schools(name,slug,category,ownership,levels,county,town,accommodation,gender,curriculum,website,description,trust_status,promotion_tier,status,source_note,is_seeded,posted_at,expires_at,last_renewed_at,created_at,updated_at)
    VALUES(?,?,?,?,?,?,?,?,?,?,?,?, 'recognised','none','published',?,1,?,'','',?,?)""",
    (name,slug,category,ownership,levels,county,town,accommodation,gender,curriculum,website,description,
     'Introductory directory profile based on the institution website. The institution has not yet claimed or confirmed this profile on Kenya Schools.',timestamp,timestamp,timestamp))
   added+=1
 if added: app.logger.info('Added %s researched institution profiles without changing existing records.',added)
import_featured_institutions()
# Clarify source provenance for legacy seeded profiles from this public-directory import.
with conn() as _institution_conn:
 _institution_conn.execute("""UPDATE schools SET source_note=CASE
  WHEN category='university' THEN 'Listed in a public higher-education directory (Universities Fund / CUE). This is a directory listing, not an institution-claimed profile. Confirm current programme approval and admissions directly with the institution.'
  WHEN category='college' THEN 'Listed in Ministry of Education / TVET public institution sources. This is a directory listing, not an institution-claimed profile. Confirm current TVETA registration and course approval directly before enrolling.'
  ELSE source_note END
  WHERE is_seeded=1 AND COALESCE(source_note,'') LIKE 'Introductory directory profile based on the institution website.%'""")


# Additive Phase 1 national public senior-school directory import.
# The source list is an independently published 2026 C1 school list; entries are
# marked unverified until each institution claims or confirms its profile.
C1_SOURCE_NOTE = (
 "Directory data transcribed from CBC Teachers Online, '2026 C1 Senior Schools: "
 "Complete List of National Schools by County', published 29 September 2026. "
 "County and sub-county are reproduced from that published list. This listing "
 "has not been individually confirmed by the institution on SCHOOLS."
)
def import_public_senior_schools():
 source_file=BASE/'public_senior_schools_2026.csv'
 if not source_file.is_file():
  app.logger.warning('Public C1 school seed file missing; existing directory left unchanged.')
  return
 added=0
 with source_file.open('r',encoding='utf-8-sig',newline='') as handle:
  entries=list(csv.DictReader(handle))
 with conn() as c:
  for item in entries:
   name=safe(item.get('name'),180)
   county=safe(item.get('county'),80)
   subcounty=safe(item.get('subcounty'),100)
   gender=safe(item.get('gender'),20)
   if not name or county not in COUNTIES:
    continue
   slug=slugify(name)
   existing=c.execute('SELECT id FROM schools WHERE slug=? OR (lower(name)=lower(?) AND lower(county)=lower(?))',(slug,name,county)).fetchone()
   if existing:
    continue
   base_slug=slug
   suffix=slugify(county) or 'public'
   candidate=f'{base_slug}-{suffix}'[:75]
   counter=2
   while c.execute('SELECT 1 FROM schools WHERE slug=?',(candidate,)).fetchone():
    candidate=f'{base_slug}-{suffix}-{counter}'[:75]
    counter+=1
   slug=candidate if slug!=base_slug else base_slug
   timestamp=now()
   description=(
    f"Listed as a C1 senior secondary school in the 2026 county directory. "
    f"The published source places it in {subcounty}, {county} County. "
    "Confirm current admissions, programmes, boarding availability and requirements directly with the school."
   )
   c.execute("""INSERT INTO schools
    (name,slug,category,ownership,levels,county,sub_county,constituency,town,gender,curriculum,senior_school_cluster,description,
     trust_status,promotion_tier,status,source_note,is_seeded,posted_at,expires_at,
     last_renewed_at,created_at,updated_at)
    VALUES(?,?,'school','Public','C1 Senior Secondary',?,?, '', '',?, 'CBC Senior School','C1',?,
     'unverified','none','published',?,1,?,'','',?,?)""",
    (name,slug,county,subcounty,gender,description,C1_SOURCE_NOTE,timestamp,timestamp,timestamp))
   added+=1
 if added:
  app.logger.info('Added %s sourced C1 public senior-school profiles; existing records were not overwritten.',added)

import_public_senior_schools()

apply_real_photo_defaults()

# These two SPU Limuru photographs were supplied directly by the Kenya Schools
# administrator. They are first-party project assets, not scraped or hotlinked.
SPU_LIMURU_GATE_PHOTO='/images/institutions/spu-limuru-main-gate.png'
SPU_LIMURU_BUILDING_PHOTO='/images/institutions/spu-limuru-campus-building.webp'
def apply_spu_supplied_photos():
 with conn() as c:
  row=c.execute("SELECT id,cover_path,photos_json,campus_name FROM schools WHERE slug='st-pauls-university' OR lower(name)='st. paul’s university' LIMIT 1").fetchone()
  if not row:return
  cover=(row['cover_path'] or '').strip()
  try: gallery=json.loads(row['photos_json'] or '[]')
  except Exception: gallery=[]
  if not isinstance(gallery,list):gallery=[]
  gallery=[item for item in gallery if isinstance(item,str) and item.strip() and 'church house.jpg' not in item.lower()]
  # Never replace an administrator/institution-uploaded cover. Fill the blank
  # SPU cover left by retiring the incorrect Nairobi Church House campus default.
  wrong_previous_campus='church house.jpg' in cover.lower() or 'church_house' in cover.lower()
  if not cover or wrong_previous_campus:
   cover=SPU_LIMURU_GATE_PHOTO
  for photo in (SPU_LIMURU_GATE_PHOTO,SPU_LIMURU_BUILDING_PHOTO):
   if photo not in gallery:gallery.append(photo)
  campus_name=(row['campus_name'] or '').strip() or 'Limuru Main Campus'
  c.execute('UPDATE schools SET cover_path=?,photos_json=?,campus_name=?,updated_at=? WHERE id=?',(cover,json.dumps(gallery),campus_name,datetime.now(timezone.utc).isoformat(),row['id']))
apply_spu_supplied_photos()


def active_schools(where='',params=()):
 t=now()
 with conn() as c:return [dict(x) for x in c.execute(f"SELECT *, CASE WHEN promotion_tier <> 'none' AND promotion_expires_at > ? THEN promotion_tier ELSE 'none' END AS active_promotion_tier, COALESCE((SELECT ROUND(AVG(r.rating),1) FROM institution_reviews r WHERE r.school_id=schools.id AND r.status='approved'),0) AS average_rating, (SELECT COUNT(*) FROM institution_reviews r WHERE r.school_id=schools.id AND r.status='approved') AS review_count FROM schools WHERE status='published' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) {where} ORDER BY CASE WHEN manual_featured_rank>0 THEN 0 ELSE 1 END, CASE WHEN manual_featured_rank>0 THEN manual_featured_rank ELSE 999999 END, CASE WHEN promotion_tier='vvip' AND promotion_expires_at>? THEN 0 WHEN promotion_tier='vip' AND promotion_expires_at>? THEN 1 ELSE 2 END, CASE WHEN cover_path IS NOT NULL AND TRIM(cover_path)<>'' THEN 0 ELSE 1 END, COALESCE(last_featured_at,'') ASC, name COLLATE NOCASE ASC",(t,t,*params,t,t)).fetchall()]
def feature_rotation(rows,limit=4):
 picked=rows[:limit]; stamp=datetime.now(timezone.utc)
 with conn() as c:
  for i,row in enumerate(picked):
   if row.get('active_promotion_tier',row.get('promotion_tier'))!='none':c.execute('UPDATE schools SET last_featured_at=? WHERE id=?',((stamp+timedelta(seconds=len(picked)-i)).isoformat(),row['id']))
 return picked
@lru_cache(maxsize=4)
def signature_qr_data(site):
 qrurl=site+'/?source=toror-signature-qr'
 qr=qrcode.QRCode(box_size=3,border=1); qr.add_data(qrurl); qr.make(fit=True)
 im=qr.make_image(fill_color='#17324d',back_color='white'); bio=BytesIO(); im.save(bio,format='PNG')
 from base64 import b64encode
 return 'data:image/png;base64,'+b64encode(bio.getvalue()).decode()

def base_context():
 t=now(); path=request.path
 promos=[]
 if not path.startswith('/admin') and path!='/':
  with conn() as c: rows=[dict(x) for x in c.execute("SELECT * FROM schools WHERE status='published' AND promotion_tier='vvip' AND promotion_expires_at>? AND (expires_at='' OR expires_at IS NULL OR expires_at>?) ORDER BY COALESCE(last_featured_at,'') ASC LIMIT 8",(t,t)).fetchall()]
  promos=feature_rotation(rows,3)
 with conn() as c: public_settings={r['key']:r['value'] for r in c.execute("SELECT key,value FROM site_settings WHERE key IN ('business_name','contact_email','contact_phone','whatsapp','payment_instructions','mpesa_paybill','mpesa_till','mpesa_account','public_address','screen_recorder_enabled','ad_stage_heading','screen1_mode','social_facebook','social_instagram','social_tiktok','social_youtube','social_x','social_linkedin','social_threads')")}
 screen_recorder_value=str(public_settings.pop('screen_recorder_enabled','0') or '0').strip().lower()
 screen_recorder_enabled=screen_recorder_value in ('1','true','yes','on','enabled')
 if not public_settings.get('contact_email'):public_settings['contact_email']='tororinnovations@gmail.com'
 site=current_site()
 return dict(assistantAiEnabled=bool(os.environ.get('OPENAI_API_KEY')),specialistGroups=SPECIALIST_GROUPS,current_year=datetime.now().year,publicSettings=public_settings,supportWhatsappUrl=support_whatsapp_url(public_settings.get('whatsapp')),siteName='Kenya Schools',siteUrl=site,companyName='Toror Technology and Innovations Limited',portalsBusinessUrl=PORTALS_SITE_URL,portalsSchoolPortalsUrl=PORTALS_SCHOOL_PORTALS_URL,qrData=signature_qr_data(site),metaTitle='Kenyan Schools Directory | Find Schools Across Kenya',metaDescription='Find schools in Kenya by name, county and level. Explore nursery, primary, junior, secondary, boarding and private schools, plus colleges, TVET institutions and universities.',canonical=site+('/' if path=='/' else path),pageImage=site+'/images/kenya-schools-profile.jpg?v=ks-brand-20261229',pageImageAlt='Kenya Schools education directory',heroCredit=photo_attribution(HERO_PHOTO['url']),isAdmin=bool(session.get('admin')),screenRecorderEnabled=screen_recorder_enabled,csrfToken=session.get('csrfToken',''),robots='index,follow',globalPromos=promos,structured_data={'@context':'https://schema.org','@graph':[
  {'@type':'Organization','@id':site+'/#organization','name':'Kenya Schools','url':site,'description':'An independent Kenyan education discovery platform for finding, comparing and exploring schools, colleges, TVET institutions and universities, with campus information and global opportunity guidance.','logo':{'@type':'ImageObject','url':site+'/images/schools-icon-512.png?v=ks-brand-20261229'},'areaServed':{'@type':'Country','name':'Kenya'},'parentOrganization':{'@type':'Organization','name':'Toror Technology and Innovations Limited'}},
  {'@type':'WebSite','@id':site+'/#website','name':'Kenya Schools','alternateName':'kenyanschools.co.ke','url':site,'inLanguage':'en-KE','description':'Find, filter, save and compare Kenyan schools, colleges, TVET institutions and universities. Explore campus profiles, maps, reviews and international opportunities.','publisher':{'@id':site+'/#organization'},'potentialAction':{'@type':'SearchAction','target':site+'/schools?q={search_term_string}','query-input':'required name=search_term_string'}}
 ]})
def page(template,**kwargs):
 ctx=base_context(); ctx.update(kwargs)
 if template=='directory':
  with conn() as c:
   ctx.setdefault('clusterOptions',[r['senior_school_cluster'] for r in c.execute("SELECT DISTINCT senior_school_cluster FROM schools WHERE status='published' AND COALESCE(senior_school_cluster,'')<>'' ORDER BY senior_school_cluster").fetchall()])
  ctx.setdefault('metaTitle', (kwargs.get('title') or 'Explore institutions')+' | Kenya Schools')
  ctx.setdefault('metaDescription', (kwargs.get('intro') or 'Explore schools, colleges and universities across Kenya.')+' Compare institution profiles, locations, programmes and contact information.')
  ctx.setdefault('canonical', current_site()+request.path)
  if request.args: ctx['robots']='noindex,follow'
  if len(kwargs.get('schools',[]))<3: ctx['robots']='noindex,follow'
  directory_rows=kwargs.get('schools',[]) or []
  directory_url=ctx.get('canonical',current_site()+request.path)
  list_items=[{'@type':'ListItem','position':i+1,'name':row.get('name','Institution'),'url':current_site()+'/school/'+row.get('slug','')} for i,row in enumerate(directory_rows[:100]) if row.get('slug')]
  ctx['structured_data']={'@context':'https://schema.org','@graph':[
   {'@type':'CollectionPage','@id':directory_url+'#collection','name':ctx.get('metaTitle'),'description':ctx.get('metaDescription'),'url':directory_url,'numberOfItems':len(directory_rows),'mainEntity':{'@type':'ItemList','numberOfItems':len(directory_rows),'itemListElement':list_items}},
   {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Home','item':current_site()+'/'},{'@type':'ListItem','position':2,'name':'Schools directory','item':current_site()+'/schools'},{'@type':'ListItem','position':3,'name':ctx.get('title') or 'Institutions','item':directory_url}]}
  ]}
 elif template=='home':
  ctx.update(metaTitle='Find Schools in Kenya | Compare Schools, Colleges & Universities | Kenya Schools',
   metaDescription='Discover and compare Kenyan schools, colleges, TVETs and universities. Explore campus profiles, maps, reviews, filters and global study opportunities.')
 elif template=='about':
  ctx.update(metaTitle='About Kenya Schools | Education Discovery, Comparison & Opportunities',
   metaDescription='Learn how Kenya Schools helps families and learners discover, filter, save and compare Kenyan schools, colleges, TVET institutions and universities, explore campuses and global opportunities.',
   canonical=current_site()+'/about')
  ctx['structured_data']={'@context':'https://schema.org','@graph':[
   {'@type':'AboutPage','@id':current_site()+'/about#about','name':ctx['metaTitle'],'description':ctx['metaDescription'],'url':current_site()+'/about','isPartOf':{'@id':current_site()+'/#website'},'about':{'@id':current_site()+'/#organization'}},
   {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Home','item':current_site()+'/'},{'@type':'ListItem','position':2,'name':'About Kenya Schools','item':current_site()+'/about'}]}
  ]}
 elif template=='find-school':
  ctx.setdefault('canonical',current_site()+'/find-school')
  ctx['structured_data']={'@context':'https://schema.org','@graph':[
   {'@type':'WebPage','@id':current_site()+'/find-school#webpage','name':ctx.get('metaTitle'),'description':ctx.get('metaDescription'),'url':current_site()+'/find-school','isPartOf':{'@id':current_site()+'/#website'},'about':[{'@type':'Thing','name':'School selection in Kenya'},{'@type':'Thing','name':'Education institution comparison'}]},
   {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Home','item':current_site()+'/'},{'@type':'ListItem','position':2,'name':'Guided School Finder','item':current_site()+'/find-school'}]}
  ]}
 elif template=='contact':
  ctx.update(metaTitle='Contact Kenya Schools',metaDescription='Contact the Kenya Schools team about institution listings, education information, school portals and campus accommodation.')
 elif template=='services':
  ctx.update(metaTitle='Education & School Services in Kenya | Kenya Schools',metaDescription='Explore Kenya Schools services: school discovery and comparison, institution advertising, school websites and portals, study abroad guidance, jobs, tutors, specialist hiring, campus living, school travel and uniforms.',canonical=current_site()+'/services',pageImage=current_site()+'/images/kenya-schools-profile.jpg?v=ks-brand-20261229',pageImageAlt='Kenya Schools connected education and school services')
 elif template=='advertise':
  ctx.update(metaTitle='List Your Institution | Kenya Schools',metaDescription='Create a school listing, showcase your campus, publish admissions information and reach parents and learners searching for institutions in Kenya.')
 elif template=='portal':
  ctx.update(metaTitle='School Websites & Management Portals in Kenya | Kenya Schools',metaDescription='Explore school website design and management portal options in Kenya. Compare portal packages, admissions features, parent and student access, academic reporting and integrations, then request an itemised estimate.')
 elif template=='campus':
  ctx.update(metaTitle='Student Accommodation, Hostels & Rentals in Kenya | Kenya Schools',metaDescription='Explore student hostels, rental accommodation and campus-area services. Find places near colleges and universities.')
 elif template=='opportunities-abroad':
  ctx.update(metaTitle='Study Abroad for Kenyans | Scholarships & Overseas Work | Kenya Schools',
   metaDescription='Study abroad from Kenya, scholarships and overseas work information. Explore Canada, the UK, USA, Australia and Europe, compare requirements and register interest.',
   pageImage=current_site()+'/images/kenya-schools-profile.jpg?v=ks-brand-20261229',
   pageImageAlt='Kenya Schools — study abroad, scholarship and overseas opportunity information for Kenyans')
  hub_url=current_site()+'/opportunities-abroad'
  destination_items=[{'@type':'ListItem','position':i+1,'name':d['name'],'url':hub_url+'/'+d['slug']} for i,d in enumerate(GLOBAL_DESTINATIONS)]
  faq_items=[
   {'@type':'Question','name':'Can Kenya Schools guarantee admission, a scholarship, a job or a visa?','acceptedAnswer':{'@type':'Answer','text':'No. Kenya Schools provides destination information and a supervised interest and opportunity discovery service. Admissions, funding, employment and visa decisions are made by the relevant institutions, employers and authorities.'}},
   {'@type':'Question','name':'Are all overseas study and work opportunities already verified and available?','acceptedAnswer':{'@type':'Answer','text':'No. Public opportunity listings appear after an administrator has checked the original source and verified the listing details. If no verified listing is available, you can register your interest for review.'}},
   {'@type':'Question','name':'Where should I confirm course requirements, costs and application deadlines?','acceptedAnswer':{'@type':'Answer','text':'Confirm current requirements, tuition and living costs, deadlines and application procedures directly with the official university, scholarship provider, employer or government authority.'}},
   {'@type':'Question','name':'Can Kenyan applicants register interest in study abroad or overseas work information?','acceptedAnswer':{'@type':'Answer','text':'Yes. Applicants can privately submit their study, scholarship or overseas-work interests for review. Submitting an interest profile is not an admission, job or visa application.'}}
  ]
  ctx['structured_data']={'@context':'https://schema.org','@graph':[
   {'@type':'CollectionPage','@id':hub_url+'#webpage','name':ctx['metaTitle'],'description':ctx['metaDescription'],'url':hub_url,'inLanguage':'en-KE','isPartOf':{'@type':'WebSite','@id':current_site()+'/#website'},'about':[{'@type':'Thing','name':'Study abroad for Kenyan students'},{'@type':'Thing','name':'Scholarships for Kenyan applicants'},{'@type':'Thing','name':'Overseas work information'}],'mainEntity':{'@type':'ItemList','name':'Study abroad destination guides','numberOfItems':len(destination_items),'itemListElement':destination_items}},
   {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Home','item':current_site()+'/'},{'@type':'ListItem','position':2,'name':'Study and Work Abroad','item':hub_url}]},
   {'@type':'FAQPage','mainEntity':faq_items}
  ]}
 elif template=='global-country':
  country_name=kwargs.get('destination',{}).get('name','your destination')
  ctx.update(metaTitle='Study in '+country_name+' from Kenya | Scholarships & Universities | Kenya Schools',
   metaDescription='Explore study in '+country_name+' from Kenya. Compare university routes, entry requirements, scholarships and current verified opportunities for Kenyan students.',
   pageImage=current_site()+'/images/kenya-schools-profile.jpg?v=ks-brand-20261229',pageImageAlt='Kenya Schools study abroad destination guide for '+country_name)
 elif template=='study-abroad-guide':
  guide=kwargs.get('guide',{}); guide_slug=kwargs.get('guideSlug','study-abroad-for-kenyans'); guide_url=current_site()+'/'+guide_slug
  ctx.update(metaTitle=guide.get('title','Study Abroad for Kenyans')+' | Kenya Schools',metaDescription=guide.get('description','Explore study abroad information and verified opportunities for Kenyan applicants.'),canonical=guide_url,pageImage=current_site()+'/images/kenya-schools-profile.jpg?v=ks-brand-20261229',pageImageAlt='Kenya Schools international education and scholarship guide')
  ctx['structured_data']={'@context':'https://schema.org','@graph':[
   {'@type':'CollectionPage','@id':guide_url+'#page','name':ctx['metaTitle'],'description':ctx['metaDescription'],'url':guide_url,'inLanguage':'en-KE','isPartOf':{'@id':current_site()+'/#website'},'about':[{'@type':'Thing','name':guide.get('title','Study abroad')},{'@type':'Thing','name':'Kenyan international students'}]},
   {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Home','item':current_site()+'/'},{'@type':'ListItem','position':2,'name':'Study and Work Abroad','item':current_site()+'/opportunities-abroad'},{'@type':'ListItem','position':3,'name':guide.get('title','Study Abroad'),'item':guide_url}]}
  ]}
 elif template=='global-world-map':
  map_url=current_site()+'/opportunities-abroad/map'
  items=[{'@type':'ListItem','position':i+1,'name':d['name'],'url':current_site()+'/opportunities-abroad/'+d['slug']} for i,d in enumerate(kwargs.get('destinations',[])) if d.get('slug')!='global-multiple-destinations']
  ctx.update(metaTitle='Study Abroad Countries Map for Kenyans | Kenya Schools',metaDescription='Explore overseas study destinations for Kenyan students on an interactive country map. Open destination guides and official scholarship, university and course resources.',canonical=map_url)
  ctx['structured_data']={'@context':'https://schema.org','@graph':[
   {'@type':'CollectionPage','@id':map_url+'#page','name':ctx['metaTitle'],'description':ctx['metaDescription'],'url':map_url,'inLanguage':'en-KE','mainEntity':{'@type':'ItemList','name':'Study abroad destinations','numberOfItems':len(items),'itemListElement':items}},
   {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Home','item':current_site()+'/'},{'@type':'ListItem','position':2,'name':'Study and Work Abroad','item':current_site()+'/opportunities-abroad'},{'@type':'ListItem','position':3,'name':'World destination map','item':map_url}]}
  ]}
 elif template=='global-listings':
  ctx.update(metaTitle='Verified Study, Scholarship & Global Opportunity Listings | Kenya Schools',metaDescription='Browse manually reviewed opportunity information and open official institution or employer application pages.')
 elif template=='global-offer':
  ctx.setdefault('metaTitle', kwargs.get('offer',{}).get('title','Global Opportunity')+' | Kenya Schools')
  ctx.setdefault('metaDescription', kwargs.get('offer',{}).get('summary','Review opportunity eligibility and official application details.'))
 return render_template(template+'.html',**ctx)
def error_page(title,message,status=400):return page('error',title=title,message=message),status
def admin_required():
 if not session.get('admin'):return redirect('/admin/login')
 return None
def csrf_ok():
 a=safe(request.form.get('_csrf')); b=safe(session.get('csrfToken'))
 return bool(a and b and hmac.compare_digest(a,b))
def admin_guard():
 r=admin_required()
 if r:return r
 if not csrf_ok():return error_page('Session check failed','Please reload the admin page and try again.',403)
 return None
def expire_listings():
 stamp=now()
 with conn() as c:
  c.execute("UPDATE schools SET status='expired',updated_at=? WHERE status='published' AND is_seeded=0 AND expires_at<>'' AND expires_at<?",(stamp,stamp))
  expired_jobs=[dict(r) for r in c.execute("SELECT id,slug FROM workforce_jobs WHERE status='published' AND ((expires_at<>'' AND expires_at<?) OR (application_deadline<>'' AND application_deadline<date('now'))) ORDER BY id LIMIT 100",(stamp,)).fetchall()]
  if expired_jobs:c.executemany("UPDATE workforce_jobs SET status='expired',updated_at=? WHERE id=?",[(stamp,r['id']) for r in expired_jobs])
 # Expired listings are discoverable through the normal sitemap refresh.
expire_listings()

def create_backup():
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 dest=BACKUP/f'schools-{stamp}-{secrets.token_hex(3)}.sqlite'
 try:
  with conn() as live:
   target=sqlite3.connect(dest,timeout=30)
   try: live.backup(target)
   finally: target.close()
  check=sqlite3.connect(f'file:{dest}?mode=ro',uri=True,timeout=30)
  try:
   if check.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
    raise RuntimeError('The SQLite safety backup failed its integrity check.')
   if check.execute('PRAGMA foreign_key_check').fetchone() is not None:
    raise RuntimeError('The SQLite safety backup contains a foreign-key conflict.')
  finally: check.close()
  for old in sorted(BACKUP.glob('schools-*.sqlite'),key=lambda item:item.stat().st_mtime,reverse=True)[15:]:
   old.unlink(missing_ok=True)
  return dest
 except Exception:
  dest.unlink(missing_ok=True)
  raise


# Full archive recovery is additive. The live database is always the primary
# copy: an imported row may fill a gap, but it can never replace an existing
# live row. Event/history tables are deduplicated by their contents so a
# backup that contains the same earlier events plus newer events adds only
# the missing activity.
MERGE_RESTORE_SKIP_TABLES = {'sessions'}  # Short-lived authentication sessions are intentionally not restored.
MERGE_RESTORE_IMMUTABLE_TABLES = {
 'visitor_events','audit_events','admin_errors','global_engine_runs','global_service_audit',
 'site_ad_clicks','site_ad_impressions','site_ad_versions','message_replies',
 'institution_review_import_sources','institution_review_import_map','workforce_ledger_entries',
}
MERGE_RESTORE_MAX_COUNTER_COLUMNS = {
 'views','view_count','profile_views','visit_count','visits','click_count','clicks',
 'impression_count','impressions','pageviews','page_views','session_count','sessions_count',
}
MERGE_RESTORE_STABLE_IDENTITY_COLUMNS = {
 'schools':('slug',),
 'visitor_events':('path','visitor_key','user_agent','referrer','created_at'),
 'audit_events':('action','record_type','record_id','detail','created_at'),
 'admin_errors':('level','message','route','stack','created_at'),
 'global_engine_runs':('run_type','status','feeds_checked','items_imported','matches_created','errors_count','summary','started_at','finished_at'),
 'global_service_audit':('action','record_type','record_id','detail','created_at'),
 'message_replies':('message_type','message_id','channel','recipient','reply_text','created_at'),
 'message_thread_replies':('message_type','message_id','sender_type','reply_text','created_at'),
 'institution_review_import_sources':('review_id','source_import_batch','source_review_number','source_school_name','source_school_context','topic_tag','imported_at'),
 'enquiries':('school_id','name','email','phone','created_at'),
 'portal_enquiries':('contact_name','institution','phone','email','created_at'),
 'contact_messages':('name','email','phone','subject','created_at'),
 'site_ads':('target_url','slot','placement','created_at'),
 'site_ad_scenes':('ad_id','sort_order','created_at'),
 'site_ad_versions':('ad_id','action','before_json','after_json','changed_by','created_at'),
 'site_ad_clicks':('ad_id','created_at'),
 'site_ad_impressions':('ad_id','slot','created_at'),
 'institution_reviews':('school_id','reviewer_name','review_text','rating','created_at'),
}
MERGE_RESTORE_IDENTITY_COLUMNS = {
 'enquiries': ('school_id','name','email','phone','message','created_at'),
 'portal_enquiries': ('contact_name','institution','phone','email','message','created_at'),
 'contact_messages': ('name','email','phone','subject','message','created_at'),
 'site_ads': ('title','target_url','slot','placement','created_at'),
 'site_ad_scenes': ('ad_id','sort_order','created_at'),
 'site_ad_versions': ('ad_id','action','before_json','after_json','changed_by','created_at'),
 'site_ad_clicks': ('ad_id','created_at'),
 'site_ad_impressions': ('ad_id','slot','created_at'),
 'institution_reviews': ('school_id','reviewer_name','review_text','rating','created_at'),
}
MERGE_RESTORE_MANUAL_RELATIONS = {
 'site_ad_scenes': {'ad_id': ('site_ads','id')},
 'site_ad_versions': {'ad_id': ('site_ads','id')},
 'site_ad_clicks': {'ad_id': ('site_ads','id')},
 'site_ad_impressions': {'ad_id': ('site_ads','id')},
 'message_replies': {'message_id': ('@message_type','id')},
 'message_thread_replies': {'message_id': ('@message_type','id')},
 'message_access': {'message_id': ('@message_type','id')},
 'admin_message_reads': {
  'message_id': ('@message_type','id'),
  'last_seen_reply_id': ('message_thread_replies','id'),
 },
 'global_opportunities': {'source_feed_id': ('global_feed_sources','id')},
 'institution_discovery_candidates': {'published_school_id': ('schools','id')},
 'institution_suggestions': {'published_school_id': ('schools','id')},
 'payment_records': {
  'school_id': ('schools','id'),
  'referral_id': ('school_referrals','id'),
  'portal_enquiry_id': ('portal_enquiries','id'),
 },
 'properties': {'owner_account_id': ('customer_accounts','id')},
 'schools': {
  'owner_account_id': ('customer_accounts','id'),
  'parent_institution_id': ('schools','id'),
 },
 'audit_events': {'record_id': ('@record_type','id')},
}
MERGE_RESTORE_MESSAGE_TABLES = {'enquiry':'enquiries','portal':'portal_enquiries','contact':'contact_messages'}
MERGE_RESTORE_AUDIT_RECORD_TABLES = {
 'advert':'site_ads',
 'contact':'contact_messages',
 'enquiry':'enquiries',
 'portal':'portal_enquiries',
 'payment':'payment_records',
 'school':'schools',
 'institution_review_batch':'institution_review_import_sources',
}


def _merge_restore_quote(name):
 return '"' + str(name).replace('"','""') + '"'


def _merge_restore_table_exists(database, table):
 return database.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone() is not None


def _merge_restore_table_meta(database, table):
 info=database.execute(f'PRAGMA table_info({_merge_restore_quote(table)})').fetchall()
 columns={row['name'] for row in info}
 primary= [row['name'] for row in sorted(info,key=lambda r:r['pk']) if row['pk']]
 unique=[]
 for index in database.execute(f'PRAGMA index_list({_merge_restore_quote(table)})').fetchall():
  if not index['unique'] or ('partial' in index.keys() and index['partial']): continue
  names=[row['name'] for row in database.execute(f'PRAGMA index_info({_merge_restore_quote(index["name"])})').fetchall()]
  if names: unique.append(tuple(names))
 return {'columns':columns,'primary':primary,'unique':unique,'info':{row['name']:dict(row) for row in info}}


def _merge_restore_pk_key(data, primary):
 if not primary: return None
 values=tuple(data.get(name) for name in primary)
 return values[0] if len(values)==1 else values


def _merge_restore_find_row(target, table, meta, data):
 primary=meta['primary']
 lookups=[]
 # Prefer declared unique business keys first. They allow a record to be
 # matched even when two database snapshots assigned it different IDs.
 for signature in meta['unique']:
  if all(name in data for name in signature) and not any(data.get(name) is None for name in signature):
   lookups.append(signature)
 custom=MERGE_RESTORE_IDENTITY_COLUMNS.get(table,())
 if custom and all(name in data for name in custom) and any(data.get(name) not in (None,'') for name in custom):
  lookups.append(tuple(custom))
 if primary and all(name in data for name in primary) and not any(data.get(name) is None for name in primary):
  lookups.append(tuple(primary))
 if primary == ['id']:
  exact=tuple(name for name in data if name!='id')
  if exact and any(data.get(name) not in (None,'') for name in exact):
   lookups.append(exact)
 seen=set()
 for signature in lookups:
  if signature in seen: continue
  seen.add(signature)
  where=' AND '.join(f'{_merge_restore_quote(name)} IS ?' for name in signature)
  values=[data.get(name) for name in signature]
  row=target.execute(f'SELECT * FROM {_merge_restore_quote(table)} WHERE {where} LIMIT 1',values).fetchone()
  if row is None: continue
  if primary == ['id'] and signature == ('id',):
   existing=dict(row)
   if table in MERGE_RESTORE_IMMUTABLE_TABLES:
    # Append-only history is a duplicate only when every stored field matches.
    # IDs can collide across database branches, even within the same second.
    comparable=[name for name in data if name not in primary and name in existing]
    if any(data.get(name)!=existing.get(name) for name in comparable):
     continue
   stable=MERGE_RESTORE_STABLE_IDENTITY_COLUMNS.get(table,())
   distinct=False
   if stable and all(name in data and name in existing for name in stable):
    for name in stable:
     left=data.get(name); right=existing.get(name)
     if left not in (None,'') and right not in (None,'') and left != right:
      distinct=True; break
   source_created=next((data.get(name) for name in ('created_at','started_at','occurred_at','imported_at') if data.get(name) not in (None,'')),None)
   target_created=next((existing.get(name) for name in ('created_at','started_at','occurred_at','imported_at') if existing.get(name) not in (None,'')),None)
   if source_created is not None and target_created is not None:
    source_stamp=_merge_restore_timestamp(source_created)
    target_stamp=_merge_restore_timestamp(target_created)
    if source_stamp is not None and target_stamp is not None and abs(source_stamp-target_stamp)>1.0:
     distinct=True
   if distinct:
    # Same integer ID, different creation/identity: import as a separate row
    # with a fresh destination ID and remap child records to it.
    continue
  return row
 return None


def _merge_restore_timestamp(value):
 if value in (None,''): return None
 try:
  return float(value)
 except (TypeError,ValueError):
  pass
 try:
  from datetime import datetime, timezone
  raw=str(value).strip().replace('Z','+00:00')
  parsed=datetime.fromisoformat(raw)
  if parsed.tzinfo is None: parsed=parsed.replace(tzinfo=timezone.utc)
  return parsed.timestamp()
 except Exception:
  return None


def _merge_restore_update_matched(target, table, meta, existing, data):
 # Append-only activity is retained as an event, not rewritten by a restore.
 if table in MERGE_RESTORE_IMMUTABLE_TABLES:
  return False
 existing_data=dict(existing)
 primary=set(meta['primary'])
 stamp_columns=('updated_at','modified_at','edited_at','reviewed_at','moderated_at',
                'last_checked_at','last_success_at','last_login_at','confirmed_at',
                'paid_at','submitted_at','last_seen_at')
 source_stamp=next((_merge_restore_timestamp(data.get(name)) for name in stamp_columns
                    if data.get(name) not in (None,'') and name in meta['columns']),None)
 target_stamp=next((_merge_restore_timestamp(existing_data.get(name)) for name in stamp_columns
                    if existing_data.get(name) not in (None,'') and name in meta['columns']),None)
 source_is_older=source_stamp is not None and target_stamp is not None and source_stamp < target_stamp
 has_ordered_timestamp=source_stamp is not None and target_stamp is not None
 updates=[]; values=[]
 for name,source_value in data.items():
  if name in primary or name not in meta['columns']:
   continue
  current=existing_data.get(name)
  value=source_value
  # Cumulative metrics must never roll backwards. Events are deduplicated in
  # their history tables; these denormalised counters retain the highest
  # known total rather than adding overlapping snapshots twice.
  if name in MERGE_RESTORE_MAX_COUNTER_COLUMNS and current is not None and source_value is not None:
   try: value=max(float(current),float(source_value))
   except (TypeError,ValueError): value=source_value
   if isinstance(current,int) and float(value).is_integer(): value=int(value)
  elif source_is_older:
   continue
  elif not has_ordered_timestamp and source_value in (None,'') and current not in (None,''):
   # Without update times, a blank live field is not evidence that a value in
   # the restore snapshot should be erased.
   continue
  if value != current:
   updates.append(f'{_merge_restore_quote(name)}=?')
   values.append(value)
 if not updates:
  return False
 where=' AND '.join(f'{_merge_restore_quote(name)} IS ?' for name in meta['primary'])
 values.extend(existing_data.get(name) for name in meta['primary'])
 target.execute(f'UPDATE {_merge_restore_quote(table)} SET {", ".join(updates)} WHERE {where}',values)
 return True


def _merge_restore_table_order(source, tables):
 dependencies={table:set() for table in tables}
 for table in tables:
  for fk in source.execute(f'PRAGMA foreign_key_list({_merge_restore_quote(table)})').fetchall():
   parent=fk['table']
   if parent in dependencies and parent!=table: dependencies[table].add(parent)
  for _column,(parent,_parent_key) in MERGE_RESTORE_MANUAL_RELATIONS.get(table,{}).items():
   if parent=='@message_type':
    dependencies[table].update(name for name in ('enquiries','portal_enquiries','contact_messages') if name in dependencies)
   elif parent=='@record_type':
    dependencies[table].update(name for name in MERGE_RESTORE_AUDIT_RECORD_TABLES.values() if name in dependencies and name!=table)
   elif parent in dependencies and parent!=table:
    dependencies[table].add(parent)
 ordered=[]; remaining=set(tables)
 while remaining:
  ready=sorted(table for table in remaining if dependencies[table].issubset(set(ordered)))
  if not ready:
   # Break only a cyclic dependency; deferred FK checks validate the final graph.
   ready=[sorted(remaining)[0]]
  for table in ready:
   if table in remaining:
    ordered.append(table); remaining.remove(table)
 return ordered


def _merge_restore_create_missing_tables(source, target, tables):
 created=[]
 for table in tables:
  if _merge_restore_table_exists(target,table): continue
  if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,127}',table):
   raise ValueError('The backup contains an unsupported table name.')
  row=source.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone()
  ddl=(row['sql'] if row else '') or ''
  if not re.match(r'^\s*CREATE\s+TABLE\b',ddl,re.I):
   raise ValueError(f'The backup table {table} has no safe table definition.')
  target.execute(ddl)
  created.append(table)
 # Keep unique constraints and lookup indexes for tables that existed only in
 # the uploaded archive. Never import triggers or executable views.
 for table in created:
  for item in source.execute("SELECT sql FROM sqlite_master WHERE type='index' AND tbl_name=? AND sql IS NOT NULL",(table,)).fetchall():
   ddl=item['sql'] or ''
   index_name=source.execute("SELECT name FROM sqlite_master WHERE type='index' AND tbl_name=? AND sql=? LIMIT 1",(table,ddl)).fetchone()
   if re.match(r'^\s*CREATE\s+(?:UNIQUE\s+)?INDEX\b',ddl,re.I) and index_name and not target.execute("SELECT 1 FROM sqlite_master WHERE type='index' AND name=?",(index_name['name'],)).fetchone(): target.execute(ddl)
 return created


def _merge_restore_mapped_relation(table, column, data, id_maps, target):
 value=data.get(column)
 if value in (None,'',0,'0'): return True
 relation=MERGE_RESTORE_MANUAL_RELATIONS.get(table,{}).get(column)
 if not relation: return True
 parent, parent_key=relation
 if parent=='@message_type':
  parent=MERGE_RESTORE_MESSAGE_TABLES.get(str(data.get('message_type') or ''))
  if not parent: return False
 elif parent=='@record_type':
  # Audit events also contain non-record events (for example database or
  # settings actions). Preserve those scalar IDs without inventing a parent.
  parent=MERGE_RESTORE_AUDIT_RECORD_TABLES.get(str(data.get('record_type') or ''))
  if not parent: return True
 if parent not in id_maps and not _merge_restore_table_exists(target,parent): return False
 mapped=id_maps.get(parent,{}).get(value)
 if mapped is not None:
  data[column]=mapped
  return True
 # The backup may refer to a record that is already live and therefore did
 # not need importing. Keep its key only when that parent really exists.
 if _merge_restore_table_exists(target,parent):
  parent_meta=_merge_restore_table_meta(target,parent)
  check_col=parent_key if parent_key in parent_meta['columns'] else (parent_meta['primary'][0] if parent_meta['primary'] else parent_key)
  if target.execute(f'SELECT 1 FROM {_merge_restore_quote(parent)} WHERE {_merge_restore_quote(check_col)}=? LIMIT 1',(value,)).fetchone(): return True
 # Historical audit entries should never be discarded simply because their
 # referenced item was later deleted or was not included in an older backup.
 # Keep the event and clear only its now-unresolvable pointer.
 if table=='audit_events':
  data[column]=None
  return True
 return False


def merge_database_backup(source, target, media_path_map=None):
 """Merge the live database into a restored-backup database without dropping records."""
 media_path_map=media_path_map or {}
 tables=[row['name'] for row in source.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").fetchall()]
 created=_merge_restore_create_missing_tables(source,target,tables)
 meta={table:_merge_restore_table_meta(target,table) for table in tables if _merge_restore_table_exists(target,table)}
 id_maps={table:{} for table in tables}
 totals={table:{'source':0,'added':0,'matched':0,'updated':0,'skipped':0} for table in tables}
 unresolved_relations=0
 target.execute('PRAGMA defer_foreign_keys=ON')
 for table in _merge_restore_table_order(source,tables):
  if table in MERGE_RESTORE_SKIP_TABLES or table not in meta:
   continue
  table_meta=meta[table]
  source_info=source.execute(f'PRAGMA table_info({_merge_restore_quote(table)})').fetchall()
  source_columns={row['name'] for row in source_info}
  missing_columns=source_columns-table_meta['columns']
  if missing_columns:
   raise ValueError(f'Cannot restore every field in {table}; the destination schema is missing: {", ".join(sorted(missing_columns))}.')
  columns=sorted(table_meta['columns'] & source_columns)
  if not columns:
   count=source.execute(f'SELECT COUNT(*) FROM {_merge_restore_quote(table)}').fetchone()[0]
   if count: raise ValueError(f'The destination has no compatible columns for populated table {table}.')
   continue
  primary=table_meta['primary']
  fks=source.execute(f'PRAGMA foreign_key_list({_merge_restore_quote(table)})').fetchall()
  order_by=','.join(_merge_restore_quote(name) for name in primary) if primary else 'rowid'
  rows=source.execute(f'SELECT * FROM {_merge_restore_quote(table)} ORDER BY {order_by}').fetchall()
  totals[table]['source']=len(rows)
  for source_row in rows:
   data={name:source_row[name] for name in columns}
   source_key=_merge_restore_pk_key(data,primary)
   # Rewrite declared foreign keys using the source->restored ID map.
   for fk in fks:
    column=fk['from']; parent=fk['table']; parent_column=fk['to'] or 'id'
    value=data.get(column)
    if value is None: continue
    mapped=id_maps.get(parent,{}).get(value)
    if mapped is not None:
     data[column]=mapped
    elif _merge_restore_table_exists(target,parent):
     parent_meta=meta.get(parent) or _merge_restore_table_meta(target,parent)
     check_column=parent_column if parent_column in parent_meta['columns'] else (parent_meta['primary'][0] if parent_meta['primary'] else parent_column)
     if not target.execute(f'SELECT 1 FROM {_merge_restore_quote(parent)} WHERE {_merge_restore_quote(check_column)}=? LIMIT 1',(value,)).fetchone():
      raise ValueError(f'Cannot restore {table}: its {column} value {value} has no matching {parent} record.')
    else:
     raise ValueError(f'Cannot restore {table}: required parent table {parent} is missing.')
   # Resolve polymorphic and legacy relationships that pre-date declared FKs.
   for column in MERGE_RESTORE_MANUAL_RELATIONS.get(table,{}):
    if not _merge_restore_mapped_relation(table,column,data,id_maps,target):
     unresolved_relations+=1
     # Preserve the actual record even when an old polymorphic pointer has no
     # surviving parent. Clear only a nullable pointer; otherwise retain its
     # scalar value because no SQL foreign key constraint exists for it.
     column_info=table_meta['info'].get(column,{})
     if not column_info.get('notnull'):
      data[column]=None
   if media_path_map:
    for name,value in tuple(data.items()):
     if isinstance(value,str):
      for old_path,new_path in media_path_map.items():
       if old_path in value: value=value.replace(old_path,new_path)
      data[name]=value
   existing=_merge_restore_find_row(target,table,table_meta,data)
   if existing is not None:
    if primary:
     id_maps[table][source_key]=_merge_restore_pk_key(dict(existing),primary)
    totals[table]['matched']+=1
    if _merge_restore_update_matched(target,table,table_meta,existing,data):
     totals[table]['updated']+=1
    continue
   names=list(data)
   quoted=','.join(_merge_restore_quote(name) for name in names)
   placeholders=','.join('?' for _ in names)
   try:
    cursor=target.execute(f'INSERT INTO {_merge_restore_quote(table)} ({quoted}) VALUES ({placeholders})',[data[name] for name in names])
    inserted_key=_merge_restore_pk_key(data,primary)
    if primary==['id'] and inserted_key is not None and cursor.lastrowid:
     inserted_key=cursor.lastrowid
    elif primary and len(primary)==1 and primary[0] not in data:
     inserted_key=cursor.lastrowid
    if primary: id_maps[table][source_key]=inserted_key
    totals[table]['added']+=1
   except sqlite3.IntegrityError as exc:
    # An overlapping ID caused by independently-created snapshots is assigned
    # a fresh ID. A natural-key collision is then matched to its existing row.
    if primary==['id'] and 'id' in data:
     retry=dict(data); retry.pop('id',None)
     try:
      cursor=target.execute(
       f'INSERT INTO {_merge_restore_quote(table)} ({",".join(_merge_restore_quote(name) for name in retry)}) VALUES ({",".join("?" for _ in retry)})',
       [retry[name] for name in retry])
      if primary: id_maps[table][source_key]=cursor.lastrowid
      totals[table]['added']+=1
     except sqlite3.IntegrityError:
      existing=_merge_restore_find_row(target,table,table_meta,data)
      if existing is None: raise ValueError(f'Could not reconcile a record in {table}: {exc}') from exc
      if primary: id_maps[table][source_key]=_merge_restore_pk_key(dict(existing),primary)
      totals[table]['matched']+=1
      if _merge_restore_update_matched(target,table,table_meta,existing,data):
       totals[table]['updated']+=1
    else:
     existing=_merge_restore_find_row(target,table,table_meta,data)
     if existing is None: raise ValueError(f'Could not reconcile a record in {table}: {exc}') from exc
     if primary: id_maps[table][source_key]=_merge_restore_pk_key(dict(existing),primary)
     totals[table]['matched']+=1
     if _merge_restore_update_matched(target,table,table_meta,existing,data):
      totals[table]['updated']+=1
  if totals[table]['added']+totals[table]['matched'] != totals[table]['source']:
   raise ValueError(f'Incomplete restore for {table}: {totals[table]["added"]} added, {totals[table]["matched"]} matched, {totals[table]["source"]} in the live database.')
 # Preserve self-referential links after every parent ID has a destination map.
 for table, relations in MERGE_RESTORE_MANUAL_RELATIONS.items():
  if table not in id_maps or not _merge_restore_table_exists(source,table): continue
  primary=meta.get(table,{}).get('primary',[])
  if not primary: continue
  for column,(parent,parent_key) in relations.items():
   if parent != table: continue
   for source_row in source.execute(f'SELECT * FROM {_merge_restore_quote(table)}').fetchall():
    child_source_key=_merge_restore_pk_key(dict(source_row),primary)
    child_target_key=id_maps.get(table,{}).get(child_source_key)
    parent_source_value=source_row[column] if column in source_row.keys() else None
    parent_target_value=id_maps.get(table,{}).get(parent_source_value)
    if child_target_key is None or parent_target_value is None: continue
    where=' AND '.join(f'{_merge_restore_quote(name)} IS ?' for name in primary)
    target.execute(f'UPDATE {_merge_restore_quote(table)} SET {_merge_restore_quote(column)}=? WHERE {where}',
                   [parent_target_value]+list(child_target_key if isinstance(child_target_key,tuple) else (child_target_key,)))
 # Every source record in every persistent table must be accounted for.
 for table,counts in totals.items():
  if table in MERGE_RESTORE_SKIP_TABLES: continue
  if counts['added']+counts['matched'] != counts['source']:
   raise ValueError(f'Not all records from {table} were reconciled.')
 violation=target.execute('PRAGMA foreign_key_check').fetchone()
 if violation:
  raise ValueError(f'The merged restored database has a relationship conflict in {violation[0]}. No records were committed.')
 return {'tables_created':created,'tables':totals,
         'rows_added':sum(item['added'] for item in totals.values()),
         'rows_matched':sum(item['matched'] for item in totals.values()),
         'rows_updated':sum(item['updated'] for item in totals.values()),
         'rows_skipped':sum(item['skipped'] for item in totals.values()),
         'unresolved_relations':unresolved_relations,
         'tables_merged':sum(1 for table,item in totals.items() if item['source']>0)}


def _data_vault_sha256(path):
 digest=sha256()
 with Path(path).open('rb') as handle:
  for chunk in iter(lambda:handle.read(1024*1024),b''):
   digest.update(chunk)
 return digest.hexdigest()


def _data_vault_database_copy(prefix='vault'):
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 path=BACKUP/f'{prefix}-{stamp}-{secrets.token_hex(3)}.sqlite'
 with conn() as live:
  target=sqlite3.connect(path,timeout=30)
  try: live.backup(target)
  finally: target.close()
 check=sqlite3.connect(f'file:{path}?mode=ro',uri=True)
 try:
  if check.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or check.execute('PRAGMA foreign_key_check').fetchone() is not None:
   raise RuntimeError('The live database did not pass backup integrity checks.')
  counts={}
  for row in check.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
   table=row[0]
   counts[table]=check.execute('SELECT COUNT(*) FROM "'+table.replace('"','""')+'"').fetchone()[0]
 finally: check.close()
 return path,counts


def _data_vault_media_files():
 files=[]
 for base,namespace in ((UPLOAD,'uploads'),(BASE/'static'/'images','static/images'),(BASE/'static'/'media','static/media'),(BASE/'static'/'videos','static/videos')):
  if not base.exists(): continue
  for item in sorted(base.rglob('*')):
   if item.is_file():
    relative=item.relative_to(base).as_posix()
    files.append((f'{namespace}/{relative}',item))
 return files


def create_data_vault_zip():
 db_copy,counts=_data_vault_database_copy('vault-archive-db')
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 dest=BACKUP/f'kenya-schools-project-{stamp}-{secrets.token_hex(3)}.zip'
 media_manifest=[]
 total_media_bytes=0
 try:
  media_files=_data_vault_media_files()
  # Include the application source and deployment files, but never secrets,
  # Git history, temporary folders or stale database copies.
  excluded_dirs={'.git','.venv','venv','env','node_modules','__pycache__','.pytest_cache','.mypy_cache','.ruff_cache','storage','backups','flask_sessions','instance'}
  media_roots=('uploads/','static/images/','static/media/','static/videos/')
  project_files=[]
  for item in sorted(BASE.rglob('*')):
   if not item.is_file(): continue
   relative=item.relative_to(BASE)
   parts=relative.parts
   if any(part in excluded_dirs for part in parts): continue
   name=relative.name.lower()
   if name=='.env' or name.startswith('.env.') or name in ('manifest.json','backup-manifest.json','database.sqlite'):
    continue
   if name.endswith(('.sqlite','.sqlite3','.db','.pyc','.pyo','.log','.pem','.key')):
    continue
   rel=relative.as_posix()
   if any(rel.startswith(prefix) for prefix in media_roots): continue
   project_files.append((rel,item))
  with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as archive:
   archive.write(db_copy,'database.sqlite')
   for relative,file_path in project_files:
    archive.write(file_path,relative)
   archive.writestr('manifest.json',json.dumps({
    'format':'kenya-schools-full-archive','version':2,'created_at':now(),
    'includes':['application source and templates','deployment configuration and required assets','complete live SQLite database','all uploaded files','site-managed static images and media'],
    'excludes':['.env and other local secrets','Git history','temporary files and cached database copies'],
    'source_release':APP_RELEASE
   },ensure_ascii=False,indent=2))
   for relative,file_path in media_files:
    digest=_data_vault_sha256(file_path)
    size=file_path.stat().st_size
    archive.write(file_path,relative)
    media_manifest.append({'path':relative,'sha256':digest,'size_bytes':size})
    total_media_bytes+=size
   archive.writestr('backup-manifest.json',json.dumps({
    'format':'kenya-schools-data-vault','version':2,
    'database':{'sha256':_data_vault_sha256(db_copy),'size_bytes':db_copy.stat().st_size,'table_count':len(counts),'record_counts':counts},
    'media_file_count':len(media_manifest),'media_total_bytes':total_media_bytes,
    'media_files':[item['path'] for item in media_manifest],
    'media_checksums':{item['path']:item['sha256'] for item in media_manifest},
    'created_at':now()
   },ensure_ascii=False,indent=2))
  return dest,counts,len(media_manifest)
 except Exception:
  dest.unlink(missing_ok=True)
  raise
 finally:
  db_copy.unlink(missing_ok=True)


def create_data_vault_json():
 from base64 import b64encode
 db_copy,counts=_data_vault_database_copy('vault-json-db')
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 dest=BACKUP/f'kenya-schools-data-vault-{stamp}-{secrets.token_hex(3)}.json'
 files=[]
 total_bytes=0
 try:
  for relative,file_path in _data_vault_media_files():
   size=file_path.stat().st_size
   total_bytes+=size
   if total_bytes>300*1024*1024:
    raise ValueError('This site has more than 300 MB of media. Use the complete ZIP format for this backup; it preserves the same files without JSON base64 expansion.')
   files.append({'path':relative,'size_bytes':size,'sha256':_data_vault_sha256(file_path),'base64':b64encode(file_path.read_bytes()).decode('ascii')})
  payload={'format':'kenya-schools-backup','version':2,'created_at':now(),'database_sha256':_data_vault_sha256(db_copy),
           'database_base64':b64encode(db_copy.read_bytes()).decode('ascii'),'table_count':len(counts),
           'record_counts':counts,'files':files,
           'note':'Contains the full SQLite database and all uploads/static media in this application data snapshot. Application source code remains in GitHub.'}
  dest.write_text(json.dumps(payload,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
  return dest,counts,len(files)
 except Exception:
  dest.unlink(missing_ok=True)
  raise
 finally:
  db_copy.unlink(missing_ok=True)


def _data_vault_safe_relative(raw):
 raw=str(raw or '').replace('\\','/')
 candidate=Path(raw)
 if not raw or raw.startswith('/') or ':' in raw or candidate.is_absolute() or any(part in ('','.','..') for part in candidate.parts):
  raise ValueError('The backup contains an unsafe media path.')
 return candidate


def _data_vault_stage_file(relative, source_stream, media_root, namespace):
 relative=_data_vault_safe_relative(relative)
 parts=relative.parts
 if namespace=='uploads':
  staged_relative=relative
  destination=media_root/'uploads'/staged_relative
  destination.parent.mkdir(parents=True,exist_ok=True)
  with open(destination,'wb') as output: shutil.copyfileobj(source_stream,output)
  return ('uploads',staged_relative,destination)
 if namespace=='static':
  if len(parts)<3 or parts[0]!='static' or parts[1] not in ('images','media','videos'):
   return None
  destination=media_root/Path(*parts)
  destination.parent.mkdir(parents=True,exist_ok=True)
  with open(destination,'wb') as output: shutil.copyfileobj(source_stream,output)
  return ('static',Path(*parts),destination)
 return None


def _data_vault_extract_json(payload, staged_db, media_root):
 from base64 import b64decode
 encoded=payload.get('database_base64')
 if not isinstance(encoded,str): raise ValueError('The JSON backup has no database_base64 snapshot.')
 try: database_bytes=b64decode(encoded,validate=True)
 except Exception as exc: raise ValueError('The JSON database snapshot is not valid base64.') from exc
 if payload.get('database_sha256') and sha256(database_bytes).hexdigest()!=payload.get('database_sha256'):
  raise ValueError('The JSON database checksum does not match its manifest.')
 staged_db.write_bytes(database_bytes)
 media_files=[]; static_media_files=[]
 records=payload.get('files')
 if isinstance(records,list):
  iterable=[]
  for item in records:
   if not isinstance(item,dict) or not isinstance(item.get('path'),str) or not isinstance(item.get('base64'),str):
    raise ValueError('A JSON media file entry is malformed.')
   iterable.append((item['path'],item['base64'],item.get('sha256')))
  for name,encoded_file,expected_hash in iterable:
   try:data=b64decode(encoded_file,validate=True)
   except Exception as exc:raise ValueError(f'Invalid media encoding for {name}.') from exc
   if expected_hash and sha256(data).hexdigest()!=expected_hash:raise ValueError(f'Media checksum failed for {name}.')
   from io import BytesIO as _BytesIO
   staged=_data_vault_stage_file(name,_BytesIO(data),media_root,'uploads' if name.startswith('uploads/') else 'static')
   if staged:
    kind,relative,path=staged
    (media_files if kind=='uploads' else static_media_files).append((relative,path))
 else:
  # Version 1 JSON backups stored only a flat uploads filename dictionary.
  legacy=payload.get('uploads') or {}
  if not isinstance(legacy,dict): raise ValueError('The legacy uploads section is invalid.')
  for name,encoded_file in legacy.items():
   try:data=b64decode(encoded_file,validate=True)
   except Exception as exc:raise ValueError(f'Invalid legacy upload encoding for {name}.') from exc
   from io import BytesIO as _BytesIO
   staged=_data_vault_stage_file('uploads/'+str(name),_BytesIO(data),media_root,'uploads')
   if staged:
    kind,relative,path=staged; media_files.append((relative,path))
 return media_files,static_media_files


def _data_vault_extract_zip(zip_path, staged_db, media_root):
 media_files=[]; static_media_files=[]; archive_media_names=set()
 with zipfile.ZipFile(zip_path,'r') as archive:
  infos=[]; database_candidates=[]; manifest_candidates=[]; total=0
  if len(archive.infolist())>50000: raise ValueError('The ZIP contains too many entries to process safely.')
  for info in archive.infolist():
   if info.is_dir(): continue
   relative=_data_vault_safe_relative(info.filename)
   if getattr(info,'flag_bits',0)&0x1: raise ValueError('Encrypted ZIP backups are not supported.')
   total+=info.file_size
   if total>1500*1024*1024: raise ValueError('The expanded ZIP exceeds the 1.5 GB safety limit.')
   infos.append((info,relative))
   if relative.name.lower()=='database.sqlite': database_candidates.append((info,relative))
   elif relative.name.lower()=='manifest.json': manifest_candidates.append((info,relative))
  matches=[]
  for db_info,db_path in database_candidates:
   for manifest_info,manifest_path in manifest_candidates:
    if manifest_path.parent==db_path.parent:
     try: data=json.loads(archive.read(manifest_info).decode('utf-8'))
     except Exception: continue
     if isinstance(data,dict) and data.get('format')=='kenya-schools-full-archive' and data.get('version') in (1,2):
      matches.append((db_info,db_path,manifest_info,data)); break
  if len(matches)>1:
   raise ValueError('The ZIP contains more than one recognised Kenya Schools backup. Keep only one database snapshot in the archive.')
  if len(matches)==1:
   db_info,db_path,manifest_info,manifest=matches[0]
  elif len(database_candidates)==1:
   # Compatibility mode for a project/source ZIP: accept one uniquely named
   # database.sqlite and validate its schema/integrity in the restore handler.
   # Code, templates and scripts in that archive are never extracted or run.
   db_info,db_path=database_candidates[0]
   manifest_info=None; manifest={}
  else:
   raise ValueError('The ZIP must contain exactly one database.sqlite. A recognised Kenya Schools backup manifest is optional for project/source archives; ambiguous ZIPs are rejected.')
  backup_manifest_info=None; backup_manifest=None
  for info,relative in infos:
   if relative.parent==db_path.parent and relative.name.lower()=='backup-manifest.json':
    backup_manifest_info=info
    try: backup_manifest=json.loads(archive.read(info).decode('utf-8'))
    except Exception as exc: raise ValueError('The backup-manifest.json file is unreadable.') from exc
    if not isinstance(backup_manifest,dict) or backup_manifest.get('format') not in ('kenya-schools-data-vault','kenya-schools-backup-manifest'):
     raise ValueError('The backup manifest format is not supported.')
    break
  with archive.open(db_info) as source, open(staged_db,'wb') as output: shutil.copyfileobj(source,output)
  for info,relative in infos:
   if info is db_info or info is manifest_info or info is backup_manifest_info: continue
   parts=relative.parts
   if 'uploads' in parts:
    index=parts.index('uploads')
    inside=Path(*parts[index+1:])
    if not inside.parts: raise ValueError('The ZIP has an empty upload path.')
    with archive.open(info) as source:
     staged=_data_vault_stage_file(inside.as_posix(),source,media_root,'uploads')
    if staged:
     _kind,child,path=staged; media_files.append((child,path)); archive_media_names.add('uploads/'+child.as_posix())
   elif 'static' in parts:
    index=parts.index('static')
    child=Path(*parts[index:])
    if len(child.parts)>=3 and child.parts[1] in ('images','media','videos'):
     with archive.open(info) as source: staged=_data_vault_stage_file(child.as_posix(),source,media_root,'static')
     if staged:
      _kind,relative_path,path=staged; static_media_files.append((relative_path,path)); archive_media_names.add(relative_path.as_posix())
  if backup_manifest:
   database_meta=backup_manifest.get('database') or {}
   if database_meta.get('size_bytes') is not None and int(database_meta['size_bytes'])!=staged_db.stat().st_size:
    raise ValueError('The database file size does not match the backup manifest.')
   expected_hash=database_meta.get('sha256')
   if expected_hash and _data_vault_sha256(staged_db)!=expected_hash:
    raise ValueError('The database checksum does not match the backup manifest.')
   record_counts=database_meta.get('record_counts') or {}
   check=sqlite3.connect(f'file:{staged_db}?mode=ro',uri=True)
   try:
    for table,expected in record_counts.items():
     if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,127}',str(table)):
      raise ValueError('The backup manifest contains an invalid table name.')
     exists=check.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone()
     if not exists: raise ValueError(f'The database is missing manifest table {table}.')
     actual=check.execute('SELECT COUNT(*) FROM "'+table.replace('"','""')+'"').fetchone()[0]
     if actual!=int(expected): raise ValueError(f'Table {table} count mismatch: expected {expected}, found {actual}.')
   finally: check.close()
   expected_media=backup_manifest.get('media_files')
   if isinstance(expected_media,list):
    missing=sorted(set(expected_media)-archive_media_names)
    if missing: raise ValueError(f'The ZIP is missing {len(missing)} manifest-listed media files; first: {missing[0]}.')
    if backup_manifest.get('media_file_count') is not None and int(backup_manifest['media_file_count'])!=len(archive_media_names):
     raise ValueError('The ZIP media file count does not match its backup manifest.')
   expected_media_hashes=backup_manifest.get('media_checksums') or {}
   if not isinstance(expected_media_hashes,dict): raise ValueError('The media checksum manifest is malformed.')
   for relative,expected_hash in expected_media_hashes.items():
    safe_path=_data_vault_safe_relative(relative)
    candidate=media_root/safe_path
    if not candidate.is_file() or _data_vault_sha256(candidate)!=str(expected_hash):
     raise ValueError(f'Media checksum validation failed for {relative}.')
 return media_files,static_media_files


def _data_vault_storage_status():
 stat=os.statvfs(DATA)
 with conn() as c:
  tables=[row['name'] for row in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
  counts={table:c.execute('SELECT COUNT(*) FROM "'+table.replace('"','""')+'"').fetchone()[0] for table in tables}
  latest=c.execute("SELECT detail,created_at FROM audit_events WHERE action='database_restored' ORDER BY id DESC LIMIT 1").fetchone()
 return {
  'data_path':str(DATA),'database_path':str(DB),'persistent_mount':bool(DATA.is_mount()),'local_storage':not bool(DATA.is_mount()),
  'database_exists':DB.is_file(),'database_bytes':DB.stat().st_size if DB.is_file() else 0,
  'disk_free_bytes':stat.f_bavail*stat.f_frsize,'disk_total_bytes':stat.f_blocks*stat.f_frsize,
  'table_count':len(tables),'record_total':sum(counts.values()),'counts':counts,
  'latest_restore':dict(latest) if latest else None,
  'backup_count':len(list(BACKUP.glob('schools-*.sqlite')))
 }


@app.get('/admin/data-vault')
def admin_data_vault():
 r=admin_required()
 if r:return r
 try: status=_data_vault_storage_status()
 except Exception as exc:
  log_error(exc,'/admin/data-vault/status')
  return error_page('Storage health check failed','The live database could not be inspected. Check the system error log.',500)
 context=base_context()
 errors=[]
 with conn() as c: errors=[dict(row) for row in c.execute('SELECT level,message,route,created_at FROM admin_errors ORDER BY id DESC LIMIT 8').fetchall()]
 backups=[]
 for item in sorted(BACKUP.glob('schools-*.sqlite'),key=lambda f:f.stat().st_mtime,reverse=True)[:12]:
  backups.append({'name':item.name,'size_kb':round(item.stat().st_size/1024),'modified':datetime.fromtimestamp(item.stat().st_mtime,timezone.utc).strftime('%d %b %Y · %H:%M UTC')})
 context.update(robots='noindex,nofollow',metaTitle='Data Vault | Kenya Schools',activeAdminPage='data-vault',vault=status,vaultErrors=errors,vaultBackups=backups)
 return render_template('admin-data-vault.html',**context)


@app.post('/admin/data-vault/backup/sqlite')
def admin_data_vault_backup_sqlite():
 r=admin_guard()
 if r:return r
 try:
  path=create_backup()
  audit('data_vault_sqlite_export','database',None,path.name)
  return send_file(path,as_attachment=True,download_name=path.name,mimetype='application/vnd.sqlite3')
 except Exception as exc:
  log_error(exc,'/admin/data-vault/backup/sqlite')
  return error_page('SQLite export failed','The database snapshot failed validation and was not offered for download.',500)


@app.post('/admin/data-vault/backup/json')
def admin_data_vault_backup_json():
 r=admin_guard()
 if r:return r
 try:
  path,counts,media_count=create_data_vault_json()
  audit('data_vault_json_export','database',None,f'{path.name}; {sum(counts.values())} rows; {media_count} media files')
  return send_file(path,as_attachment=True,download_name=path.name,mimetype='application/json')
 except Exception as exc:
  log_error(exc,'/admin/data-vault/backup/json')
  return error_page('JSON export failed',safe(str(exc),350),500)


@app.post('/admin/data-vault/backup/zip')
def admin_data_vault_backup_zip():
 r=admin_guard()
 if r:return r
 try:
  path,counts,media_count=create_data_vault_zip()
  audit('data_vault_zip_export','database',None,f'{path.name}; {sum(counts.values())} rows; {media_count} media files')
  return send_file(path,as_attachment=True,download_name=path.name,mimetype='application/zip')
 except Exception as exc:
  log_error(exc,'/admin/data-vault/backup/zip')
  return error_page('Complete ZIP export failed',safe(str(exc),350),500)


def _restore_media_sha256(path):
 digest=sha256()
 with Path(path).open('rb') as file_handle:
  for chunk in iter(lambda:file_handle.read(1024*1024),b''):
   digest.update(chunk)
 return digest.hexdigest()


def prepare_restore_media(media_files):
 """Plan an additive media copy; never overwrite a live upload."""
 path_map={}; copies=[]
 for original_relative,source_path in media_files:
  original_relative=Path(original_relative)
  if not original_relative.parts or any(part in ('','.','..') for part in original_relative.parts):
   raise ValueError('The backup contains an invalid uploaded-media path.')
  destination=UPLOAD/original_relative
  final_relative=original_relative
  source_path=Path(source_path)
  source_hash=_restore_media_sha256(source_path)
  if destination.is_file():
   try: existing_hash=_restore_media_sha256(destination)
   except OSError: existing_hash=''
   if existing_hash==source_hash:
    path_map['/uploads/'+original_relative.as_posix()]='/uploads/'+original_relative.as_posix()
    path_map['uploads/'+original_relative.as_posix()]='uploads/'+original_relative.as_posix()
    continue
   stem=destination.stem; suffix=destination.suffix
   alternative=destination.with_name(f'{stem}-imported-{source_hash[:10]}{suffix}')
   counter=2
   while alternative.exists():
    try:
     if _restore_media_sha256(alternative)==source_hash: break
    except OSError: pass
    alternative=destination.with_name(f'{stem}-imported-{source_hash[:10]}-{counter}{suffix}'); counter+=1
   destination=alternative
   final_relative=destination.relative_to(UPLOAD)
  path_map['/uploads/'+original_relative.as_posix()]='/uploads/'+final_relative.as_posix()
  path_map['uploads/'+original_relative.as_posix()]='uploads/'+final_relative.as_posix()
  copies.append((final_relative,source_path,destination))
 return path_map,copies


def apply_restore_media_path_map(database, path_map):
 """Rewrite paths in the uploaded backup DB only, before live rows are merged."""
 if not path_map: return 0
 changed=0
 tables=[row[0] for row in database.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()]
 for table in tables:
  info=database.execute(f'PRAGMA table_info({_merge_restore_quote(table)})').fetchall()
  for column in info:
   name=column['name']
   for old_path,new_path in path_map.items():
    if old_path==new_path: continue
    cursor=database.execute(
     f'UPDATE {_merge_restore_quote(table)} SET {_merge_restore_quote(name)}=replace({_merge_restore_quote(name)},?,?) '
     f'WHERE typeof({_merge_restore_quote(name)})="text" AND instr({_merge_restore_quote(name)},?)>0',
     (old_path,new_path,old_path))
    changed+=max(cursor.rowcount,0)
 return changed


def prepare_restore_static_media(static_media_files):
 """Plan additive static-media restore; retain colliding live files by renaming imports."""
 copies=[]; already_present=0; path_map={}
 allowed_extensions={'.png','.jpg','.jpeg','.webp','.gif','.svg','.mp4','.webm','.avif'}
 for relative,source_path in static_media_files:
  relative=Path(relative)
  if not relative.parts or any(part in ('','.','..') for part in relative.parts):
   raise ValueError('The backup contains an invalid static-media path.')
  if relative.parts[0] != 'static' or len(relative.parts)<3 or relative.parts[1] not in ('images','media','videos'):
   continue
  if relative.suffix.lower() not in allowed_extensions:
   continue
  destination=BASE/relative
  source_path=Path(source_path)
  source_hash=_restore_media_sha256(source_path)
  final_relative=relative
  if destination.is_file():
   try: existing_hash=_restore_media_sha256(destination)
   except OSError: existing_hash=''
   if existing_hash==source_hash:
    already_present+=1
    continue
   stem=destination.stem; suffix=destination.suffix
   destination=destination.with_name(f'{stem}-imported-{source_hash[:10]}{suffix}')
   final_relative=destination.relative_to(BASE)
   counter=2
   while destination.exists():
    try:
     if _restore_media_sha256(destination)==source_hash: break
    except OSError: pass
    destination=destination.with_name(f'{stem}-imported-{source_hash[:10]}-{counter}{suffix}')
    final_relative=destination.relative_to(BASE)
    counter+=1
  path_map['/'+relative.as_posix()]='/'+final_relative.as_posix()
  path_map[relative.as_posix()]=final_relative.as_posix()
  copies.append((final_relative,source_path,destination))
 return copies,already_present,path_map


def copy_restore_media_safely(media_copies, path_map, namespace):
 """Create restore media files exclusively, re-planning names if a live upload races the restore."""
 created=[]
 for relative,source_path,destination in media_copies:
  relative=Path(relative); source_path=Path(source_path); destination=Path(destination)
  source_hash=_restore_media_sha256(source_path)
  original_relative=relative
  while True:
   destination.parent.mkdir(parents=True,exist_ok=True)
   if destination.exists():
    try: existing_hash=_restore_media_sha256(destination) if destination.is_file() else ''
    except OSError: existing_hash=''
    if existing_hash==source_hash:
     break
    stem=original_relative.stem; suffix=original_relative.suffix
    base=destination.parent/(f'{stem}-imported-{source_hash[:10]}{suffix}')
    candidate=base; counter=2
    while candidate.exists():
     try:
      if _restore_media_sha256(candidate)==source_hash:
       destination=candidate
       break
     except OSError: pass
     candidate=destination.parent/(f'{stem}-imported-{source_hash[:10]}-{counter}{suffix}')
     counter+=1
    else:
     destination=candidate
    if destination.is_file() and _restore_media_sha256(destination)==source_hash:
     break
   try:
    descriptor=os.open(destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o644)
   except FileExistsError:
    # Another live request created this path after our existence check.
    continue
   try:
    with os.fdopen(descriptor,'wb') as output, source_path.open('rb') as input_file:
     shutil.copyfileobj(input_file,output)
    try: shutil.copystat(source_path,destination,follow_symlinks=True)
    except OSError: pass
    created.append(destination)
    break
   except Exception:
    destination.unlink(missing_ok=True)
    raise
  final_relative=destination.relative_to(UPLOAD if namespace=='uploads' else BASE)
  old_value=(('uploads/' if namespace=='uploads' else 'static/')+original_relative.as_posix() if namespace=='uploads' else original_relative.as_posix())
  new_value=(('uploads/' if namespace=='uploads' else '')+final_relative.as_posix())
  old_url='/'+old_value; new_url='/'+new_value
  for key,value in list(path_map.items()):
   if value in (old_value,old_url):
    path_map[key]=new_value if not key.startswith('/') else new_url
 return created


# Selective content restore is intentionally allow-listed. These are customer
# conversations, advertisement creative/history and basic public business details.
# Directory, accounts, payments, orders, pricing, global controls and UI settings
# are never imported by this feature.
SELECTIVE_RESTORE_SETTINGS_KEYS = {
 'business_name','contact_email','contact_phone','whatsapp','mpesa_paybill',
 'mpesa_till','mpesa_account','payment_instructions','public_address'
}
SELECTIVE_RESTORE_MESSAGE_TABLES = (
 'enquiries','portal_enquiries','contact_messages',
 'message_replies','message_thread_replies','message_access'
)
SELECTIVE_RESTORE_AD_TABLES = (
 'site_ads','site_ad_scenes','site_ad_versions','site_ad_clicks','site_ad_impressions'
)
SELECTIVE_RESTORE_MAX_BYTES = 120 * 1024 * 1024


def preserve_live_advertising(current, staged):
 # A full database restore may reset the directory/application records, but it
 # must never roll back the owner's current ad campaigns or creative work.
 # Copy every shared column (including newer scene-editor fields) and retain
 # IDs so scene relationships, edit history and analytics remain consistent.
 tables = ('site_ad_scenes','site_ad_versions','site_ad_clicks','site_ad_impressions','site_ads')
 for table in tables:
  if not (selective_restore_table_exists(current, table) and selective_restore_table_exists(staged, table)):
   continue
  staged.execute(f'DELETE FROM "{table}"')
 for table in reversed(tables):
  if not (selective_restore_table_exists(current, table) and selective_restore_table_exists(staged, table)):
   continue
  source_columns = selective_restore_table_columns(current, table)
  target_columns = selective_restore_table_columns(staged, table)
  columns = sorted(source_columns & target_columns)
  if not columns:
   continue
  quoted = ','.join('"' + name.replace('"','""') + '"' for name in columns)
  rows = current.execute(f'SELECT {quoted} FROM "{table}" ORDER BY id').fetchall()
  if rows:
   placeholders = ','.join('?' for _ in columns)
   staged.executemany(f'INSERT INTO "{table}" ({quoted}) VALUES ({placeholders})', [tuple(row) for row in rows])
 return {table: current.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
         for table in tables if selective_restore_table_exists(current, table) and selective_restore_table_exists(staged, table)}


def selective_restore_table_exists(database, table):
 return database.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone() is not None


def selective_restore_table_columns(database, table):
 return {row['name'] for row in database.execute(f'PRAGMA table_info("{table}")').fetchall()}


def selective_restore_source_summary(source):
 summary={'messages':{},'ads':{},'settings':0,'missing_media':[]}
 for table in SELECTIVE_RESTORE_MESSAGE_TABLES:
  if selective_restore_table_exists(source,table):
   summary['messages'][table]=source.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
  else: summary['messages'][table]=0
 for table in SELECTIVE_RESTORE_AD_TABLES:
  if selective_restore_table_exists(source,table):
   summary['ads'][table]=source.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
  else: summary['ads'][table]=0
 if selective_restore_table_exists(source,'site_settings'):
  placeholders=','.join('?' for _ in SELECTIVE_RESTORE_SETTINGS_KEYS)
  summary['settings']=source.execute(f'SELECT COUNT(*) FROM site_settings WHERE key IN ({placeholders})',tuple(SELECTIVE_RESTORE_SETTINGS_KEYS)).fetchone()[0]
 # An SQLite-only backup contains paths, not uploaded image/video bytes.
 paths=set()
 for table in ('site_ads','site_ad_scenes'):
  if not selective_restore_table_exists(source,table): continue
  cols=selective_restore_table_columns(source,table)
  for field in ('image_path','video_path'):
   if field in cols:
    for row in source.execute(f'SELECT DISTINCT "{field}" FROM "{table}" WHERE COALESCE("{field}",\'\') LIKE \'/uploads/%\''):
     value=row[0]
     if value: paths.add(value)
 summary['missing_media']=sorted(path for path in paths if not (UPLOAD / Path(path).name).is_file())
 summary['message_total']=sum(summary['messages'].values())
 summary['ad_total']=summary['ads'].get('site_ads',0)
 summary['scene_total']=summary['ads'].get('site_ad_scenes',0)
 return summary


def _selective_restore_find_match(target, table, data, signature_columns):
 cols=selective_restore_table_columns(target,table)
 signature=[col for col in signature_columns if col in cols and col in data]
 if not signature: return None
 where=' AND '.join(f'"{col}" IS ?' for col in signature)
 values=[data.get(col) for col in signature]
 return target.execute(f'SELECT id FROM "{table}" WHERE {where} ORDER BY id LIMIT 1',values).fetchone()


def _selective_restore_insert(target, table, source_row, signature_columns, overrides=None):
 if not selective_restore_table_exists(target,table): return None,False
 data=dict(source_row)
 data.pop('id',None)
 if overrides: data.update(overrides)
 cols=selective_restore_table_columns(target,table)
 data={key:value for key,value in data.items() if key in cols and key!='id'}
 match=_selective_restore_find_match(target,table,data,signature_columns)
 if match: return match['id'],False
 if not data: return None,False
 names=list(data)
 sql=f'INSERT INTO "{table}" ({",".join(chr(34)+name+chr(34) for name in names)}) VALUES ({",".join("?" for _ in names)})'
 cur=target.execute(sql,[data[name] for name in names])
 return cur.lastrowid,True


def _selective_restore_message_rows(source,target):
 added={table:0 for table in SELECTIVE_RESTORE_MESSAGE_TABLES}
 message_maps={}
 # Map source school IDs to current live school IDs by slug; never import a school.
 current_school_ids={}
 if selective_restore_table_exists(target,'schools') and 'slug' in selective_restore_table_columns(target,'schools'):
  current_school_ids={row['slug']:row['id'] for row in target.execute('SELECT id,slug FROM schools').fetchall()}
 source_school_slugs={}
 if selective_restore_table_exists(source,'schools'):
  source_cols=selective_restore_table_columns(source,'schools')
  if {'id','slug'}.issubset(source_cols):
   source_school_slugs={row['id']:row['slug'] for row in source.execute('SELECT id,slug FROM schools').fetchall()}
 elif selective_restore_table_exists(source,'ks_source_school_map'):
  source_school_slugs={row['id']:row['slug'] for row in source.execute('SELECT id,slug FROM ks_source_school_map').fetchall()}
 parent_specs={
  'enquiries':['school_id','name','email','phone','message','created_at'],
  'portal_enquiries':['contact_name','institution','phone','email','message','created_at'],
  'contact_messages':['name','email','phone','subject','message','created_at']
 }
 for table,signature in parent_specs.items():
  if not selective_restore_table_exists(source,table): continue
  for row in source.execute(f'SELECT * FROM "{table}" ORDER BY id').fetchall():
   overrides={}
   if table=='enquiries':
    slug=source_school_slugs.get(row['school_id'])
    overrides['school_id']=current_school_ids.get(slug) if slug else None
   new_id,was_added=_selective_restore_insert(target,table,row,signature,overrides)
   if new_id is not None:
    message_maps.setdefault(table,{})[row['id']]=new_id
    added[table]+=int(was_added)
 # Replies are restored only when their parent conversation was mapped.
 for table in ('message_replies','message_thread_replies','message_access'):
  if not selective_restore_table_exists(source,table): continue
  for row in source.execute(f'SELECT * FROM "{table}" ORDER BY id').fetchall():
   kind=row['message_type'] if 'message_type' in row.keys() else ''
   old_parent=row['message_id'] if 'message_id' in row.keys() else None
   new_parent=message_maps.get(kind+'s' if kind=='enquiry' else ('portal_enquiries' if kind=='portal' else 'contact_messages'),{}).get(old_parent)
   # message_type maps to table names with irregular pluralisation.
   if new_parent is None:
    table_key={'enquiry':'enquiries','portal':'portal_enquiries','contact':'contact_messages'}.get(kind)
    new_parent=message_maps.get(table_key,{}).get(old_parent) if table_key else None
   if new_parent is None: continue
   overrides={'message_id':new_parent}
   if table=='message_replies': signature=['message_type','message_id','channel','recipient','reply_text','created_at']
   elif table=='message_thread_replies': signature=['message_type','message_id','sender_type','reply_text','created_at']
   else: signature=['message_type','message_id']
   _new_id,was_added=_selective_restore_insert(target,table,row,signature,overrides)
   added[table]+=int(was_added)
 return added


def _selective_restore_ad_rows(source,target):
 added={table:0 for table in SELECTIVE_RESTORE_AD_TABLES}
 ad_map={}
 if selective_restore_table_exists(source,'site_ads') and selective_restore_table_exists(target,'site_ads'):
  signature=['title','subtitle','image_path','video_path','target_url','slot','placement','sort_order','active','starts_at','ends_at','created_at','updated_at']
  for row in source.execute('SELECT * FROM site_ads ORDER BY id').fetchall():
   new_id,was_added=_selective_restore_insert(target,'site_ads',row,signature)
   if new_id is not None:
    ad_map[row['id']]=new_id
    added['site_ads']+=int(was_added)
 # Child creative scenes and audit/analytics rows are remapped to the new ad IDs.
 child_specs={
  'site_ad_scenes':['title','subtitle','image_path','video_path','target_url','duration_seconds','sort_order','transition','created_at','updated_at','font_family','text_animation','layout_style','text_position','text_color','title_size','subtitle_size','background_color','text_delay','title_x','title_y','subtitle_x','subtitle_y','qr_url','qr_x','qr_y','media_fit','media_x','media_y','text_alignment','cta_text'],
  'site_ad_versions':['action','before_json','after_json','changed_by','created_at'],
  'site_ad_clicks':['created_at'],
  'site_ad_impressions':['slot','created_at']
 }
 for table,signature in child_specs.items():
  if not selective_restore_table_exists(source,table) or not selective_restore_table_exists(target,table): continue
  for row in source.execute(f'SELECT * FROM "{table}" ORDER BY id').fetchall():
   mapped=ad_map.get(row['ad_id'])
   if mapped is None: continue
   _new_id,was_added=_selective_restore_insert(target,table,row,signature,{'ad_id':mapped})
   added[table]+=int(was_added)
 return added


def _selective_restore_settings(source,target,mode):
 added=0
 if not selective_restore_table_exists(source,'site_settings') or not selective_restore_table_exists(target,'site_settings'): return 0
 placeholders=','.join('?' for _ in SELECTIVE_RESTORE_SETTINGS_KEYS)
 rows=source.execute(f'SELECT key,value FROM site_settings WHERE key IN ({placeholders})',tuple(SELECTIVE_RESTORE_SETTINGS_KEYS)).fetchall()
 for row in rows:
  key=row['key']; value=safe(row['value'],1500)
  if not value: continue
  current=target.execute('SELECT value FROM site_settings WHERE key=?',(key,)).fetchone()
  if current is None:
   target.execute('INSERT INTO site_settings(key,value) VALUES(?,?)',(key,value)); added+=1
  elif mode=='replace' and current['value']!=value:
   target.execute('UPDATE site_settings SET value=? WHERE key=?',(value,key)); added+=1
  # Default mode fills blanks only and never overwrites a non-empty live value.
  elif mode=='fill_missing' and not safe(current['value']):
   target.execute('UPDATE site_settings SET value=? WHERE key=?',(value,key)); added+=1
 return added


def selective_restore_page(preview=None, error=''):
 ctx=base_context()
 ctx.update(robots='noindex,nofollow',metaTitle='Selective Content Restore | Kenya Schools',activeAdminPage='selective-restore',selectivePreview=preview,selectiveError=error)
 return render_template('admin-selective-restore.html',**ctx)

@app.get('/admin/selective-restore')
def admin_selective_restore():
 r=admin_required()
 if r:return r
 return redirect('/admin/data-vault')

@app.post('/admin/selective-restore/preview')
def admin_selective_restore_preview():
 r=admin_guard()
 if r:return r
 uploaded=request.files.get('backup_file')
 if not uploaded or not uploaded.filename: return selective_restore_page(error='Choose a backup file first.')
 filename=safe(uploaded.filename,180)
 suffix=Path(filename).suffix.lower()
 if suffix not in ('.sqlite','.db','.json','.zip'):
  return selective_restore_page(error='Choose a complete ZIP backup, a SQLite .sqlite/.db backup, or a supported JSON backup.')
 token=secrets.token_hex(20)
 staged=BACKUP/f'selective-restore-{token}.sqlite'
 try:
  raw=uploaded.read(SELECTIVE_RESTORE_MAX_BYTES+1)
  if len(raw)>SELECTIVE_RESTORE_MAX_BYTES:
   return selective_restore_page(error='The uploaded backup is larger than the 120 MB upload limit.')
  if suffix in ('.sqlite','.db'):
   if not raw.startswith(b'SQLite format 3\x00'):
    raise ValueError('This file is not a valid SQLite database.')
   staged.write_bytes(raw)
  elif suffix=='.json':
   from base64 import b64decode
   payload=json.loads(raw.decode('utf-8'))
   if not isinstance(payload,dict) or payload.get('format')!='kenya-schools-backup' or payload.get('version')!=1:
    raise ValueError('Unrecognised JSON backup format. Use a Kenya Schools JSON backup.')
   database_encoded=payload.get('database_base64')
   if not isinstance(database_encoded,str):
    raise ValueError('The JSON backup does not contain its database snapshot.')
   staged.write_bytes(b64decode(database_encoded,validate=True))
  else:
   # Locate the database and its matching full-backup manifest without
   # extracting templates, source code, CSS, JavaScript or other app files.
   with zipfile.ZipFile(BytesIO(raw),'r') as archive:
    candidates=[]; manifests=[]; total_uncompressed=0
    for info in archive.infolist():
     if info.is_dir(): continue
     member=Path(info.filename)
     if member.is_absolute() or not member.parts or '..' in member.parts or '\\' in info.filename or ':' in info.filename:
      raise ValueError('The ZIP backup contains an unsafe file path.')
     if getattr(info,'flag_bits',0)&0x1:
      raise ValueError('Encrypted ZIP backups are not supported.')
     total_uncompressed+=info.file_size
     if total_uncompressed>1500*1024*1024:
      raise ValueError('The expanded ZIP backup exceeds the 1.5 GB safety limit.')
     if member.name.lower()=='database.sqlite': candidates.append((info,member))
     elif member.name.lower()=='manifest.json': manifests.append((info,member))
    valid=[]
    for db_info,db_name in candidates:
     for manifest_info,manifest_name in manifests:
      if manifest_name.parent==db_name.parent:
       try: manifest_data=json.loads(archive.read(manifest_info).decode('utf-8'))
       except Exception: continue
       if isinstance(manifest_data,dict) and manifest_data.get('format')=='kenya-schools-full-archive' and manifest_data.get('version')==1:
        valid.append(db_info); break
    if len(valid)!=1:
     raise ValueError('The ZIP must contain exactly one database.sqlite with a matching Kenya Schools full-backup manifest.')
    with archive.open(valid[0]) as source_file, open(staged,'wb') as target_file:
     shutil.copyfileobj(source_file,target_file)
  source=sqlite3.connect(f'file:{staged}?mode=ro',uri=True,timeout=30); source.row_factory=sqlite3.Row
  try:
   integrity=source.execute('PRAGMA integrity_check').fetchone()[0]
   if integrity!='ok': raise ValueError('The uploaded database failed SQLite integrity validation.')
   accepted=any(selective_restore_table_exists(source,table) for table in (*SELECTIVE_RESTORE_MESSAGE_TABLES,*SELECTIVE_RESTORE_AD_TABLES,'site_settings'))
   if not accepted: raise ValueError('This database does not contain any supported messages, advertisements or business settings.')
   summary=selective_restore_source_summary(source)
  finally: source.close()
  for old in BACKUP.glob('selective-restore-*.sqlite'):
   if old!=staged and time.time()-old.stat().st_mtime>6*60*60: old.unlink(missing_ok=True)
  previous=session.get('selective_restore_token')
  if previous and re.fullmatch(r'[a-f0-9]{40}',str(previous)):
   (BACKUP/f'selective-restore-{previous}.sqlite').unlink(missing_ok=True)
  session['selective_restore_token']=token
  session['selective_restore_filename']=filename
  preview={'summary':summary,'filename':filename}
  return selective_restore_page(preview=preview)
 except Exception as exc:
  staged.unlink(missing_ok=True)
  return selective_restore_page(error=safe(str(exc),500))

@app.post('/admin/selective-restore/apply')
def admin_selective_restore_apply():
 r=admin_guard()
 if r:return r
 token=str(session.get('selective_restore_token') or '')
 if not re.fullmatch(r'[a-f0-9]{40}',token): return selective_restore_page(error='Your preview has expired. Upload the backup again.')
 staged=BACKUP/f'selective-restore-{token}.sqlite'
 if not staged.is_file(): return selective_restore_page(error='The staged backup is no longer available. Upload it again.')
 selected={key for key in ('messages','ads','settings') if request.form.get(key)=='1'}
 if not selected:return selective_restore_page(error='Select at least one category to restore.')
 settings_mode=request.form.get('settings_mode') if request.form.get('settings_mode') in ('fill_missing','replace') else 'fill_missing'
 rollback=None
 try:
  source=sqlite3.connect(f'file:{staged}?mode=ro',uri=True,timeout=30); source.row_factory=sqlite3.Row
  try:
   if source.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise ValueError('The staged backup failed integrity validation.')
   rollback=create_backup()
   results={'messages':{},'ads':{},'settings':0,'safety_backup':rollback.name}
   with DB_LOCK:
    with conn() as target:
     target.execute('BEGIN IMMEDIATE')
     if 'messages' in selected: results['messages']=_selective_restore_message_rows(source,target)
     if 'ads' in selected: results['ads']=_selective_restore_ad_rows(source,target)
     if 'settings' in selected: results['settings']=_selective_restore_settings(source,target,settings_mode)
     target.execute('INSERT INTO audit_events(action,record_type,record_id,detail,created_at) VALUES(?,?,?,?,?)',('selective_content_restore','database',None,'Imported only '+', '.join(sorted(selected))+' from '+safe(session.get('selective_restore_filename'),180),now()))
  finally: source.close()
  staged.unlink(missing_ok=True)
  session.pop('selective_restore_token',None); session.pop('selective_restore_filename',None)
  # Count imported items for the administrator's confirmation screen.
  flat={'messages':sum(results['messages'].values()),'campaigns':results['ads'].get('site_ads',0),'scenes':results['ads'].get('site_ad_scenes',0),'ad_edits':results['ads'].get('site_ad_versions',0),'ad_clicks':results['ads'].get('site_ad_clicks',0),'ad_impressions':results['ads'].get('site_ad_impressions',0),'settings':results['settings'],'safety_backup':results['safety_backup'],'selected':sorted(selected)}
  return selective_restore_page(preview={'result':flat})
 except Exception as exc:
  log_error(exc,'/admin/selective-restore/apply')
  return selective_restore_page(error='Nothing was intentionally deleted or replaced. Restore did not finish. '+safe(str(exc),350))

def import_repository_database_seed(force=False):
 # Merge the committed recovery database once without deleting live records.
 seed_path=BASE/'database.sqlite'
 if not seed_path.is_file():
  return {'status':'missing','detail':'No repository database.sqlite was found.'}
 with conn() as current:
  marker=current.execute("SELECT value FROM site_settings WHERE key='repo_database_seed_imported_at'").fetchone()
  if marker and not force:
   return {'status':'already_imported','imported_at':marker['value']}
 # Work on a temporary copy so schema upgrades never mutate the committed seed.
 seed_copy=BACKUP/f'repository-seed-{secrets.token_hex(5)}.sqlite'
 shutil.copy2(seed_path,seed_copy)
 source=None
 try:
  source=sqlite3.connect(seed_copy,timeout=30)
  source.row_factory=sqlite3.Row
  source.execute('PRAGMA foreign_keys=ON')
  if source.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
   raise RuntimeError('The repository database failed SQLite integrity_check.')
  if source.execute('PRAGMA foreign_key_check').fetchone() is not None:
   raise RuntimeError('The repository database contains a foreign-key conflict.')
  migrate_schema(source)
  source.commit()
  if source.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or source.execute('PRAGMA foreign_key_check').fetchone() is not None:
   raise RuntimeError('The repository database did not pass validation after schema migration.')
  # Copy missing upload assets from the committed recovery package before recording
  # the one-time seed marker. Never overwrite a file already present on the live disk.
  seeded_media=0
  seed_uploads=BASE/'uploads'
  if seed_uploads.is_dir():
   for source_file in seed_uploads.rglob('*'):
    if not source_file.is_file(): continue
    relative=source_file.relative_to(seed_uploads)
    destination=UPLOAD/relative
    if not destination.exists():
     destination.parent.mkdir(parents=True,exist_ok=True)
     shutil.copy2(source_file,destination)
     seeded_media+=1
  with DB_LOCK:
   with conn() as target:
    target.execute('BEGIN IMMEDIATE')
    result=merge_database_backup(source,target)
    stamp=now()
    target.execute("INSERT INTO site_settings(key,value) VALUES('repo_database_seed_imported_at',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(stamp,))
    target.execute("INSERT INTO audit_events(action,record_type,record_id,detail,created_at) VALUES(?,?,?,?,?)",(
     'repository_database_seed_imported','database',None,
     f"One-time GitHub seed merge: {result['rows_added']} added, {result['rows_matched']} matched, {result['rows_updated']} updated.",stamp))
    target.execute('PRAGMA foreign_key_check')
    violation=target.execute('PRAGMA foreign_key_check').fetchone()
    if violation: raise RuntimeError(f'Repository seed merge has a foreign-key conflict in {violation[0]}.')
    target.commit()
  return {'status':'imported','imported_at':stamp,'media_files_seeded':seeded_media,**result}
 finally:
  if source is not None: source.close()
  seed_copy.unlink(missing_ok=True)



# The committed database.sqlite is a one-time recovery seed. Its contents are
# merged into the persistent live DB once; future builds never replay it.
try:
 _seed_result=import_repository_database_seed(force=False)
 print('SCHOOLS repository database seed:',_seed_result.get('status'),_seed_result.get('rows_added',0),'records added.')
except Exception as _seed_error:
 app.logger.exception('Repository database seed import failed; live database was not intentionally replaced')
 if PROD:
  raise RuntimeError('SCHOOLS could not safely import database.sqlite from the GitHub repository. Check the seed database and the writable local data folder; deployment stopped before serving requests.') from _seed_error

def _data_vault_sha256(path):
 digest=sha256()
 with Path(path).open('rb') as handle:
  for chunk in iter(lambda:handle.read(1024*1024),b''):
   digest.update(chunk)
 return digest.hexdigest()


def _data_vault_database_copy(prefix='vault'):
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 path=BACKUP/f'{prefix}-{stamp}-{secrets.token_hex(3)}.sqlite'
 with conn() as live:
  target=sqlite3.connect(path,timeout=30)
  try: live.backup(target)
  finally: target.close()
 check=sqlite3.connect(f'file:{path}?mode=ro',uri=True)
 try:
  if check.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or check.execute('PRAGMA foreign_key_check').fetchone() is not None:
   raise RuntimeError('The live database did not pass backup integrity checks.')
  counts={}
  for row in check.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
   table=row[0]
   counts[table]=check.execute('SELECT COUNT(*) FROM "'+table.replace('"','""')+'"').fetchone()[0]
 finally: check.close()
 return path,counts


def _data_vault_media_files():
 files=[]
 for base,namespace in ((UPLOAD,'uploads'),(BASE/'static'/'images','static/images'),(BASE/'static'/'media','static/media'),(BASE/'static'/'videos','static/videos')):
  if not base.exists(): continue
  for item in sorted(base.rglob('*')):
   if item.is_file():
    relative=item.relative_to(base).as_posix()
    files.append((f'{namespace}/{relative}',item))
 return files


def create_data_vault_zip():
 db_copy,counts=_data_vault_database_copy('vault-archive-db')
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 dest=BACKUP/f'kenya-schools-project-{stamp}-{secrets.token_hex(3)}.zip'
 media_manifest=[]
 total_media_bytes=0
 try:
  media_files=_data_vault_media_files()
  # Include the application source and deployment files, but never secrets,
  # Git history, temporary folders or stale database copies.
  excluded_dirs={'.git','.venv','venv','env','node_modules','__pycache__','.pytest_cache','.mypy_cache','.ruff_cache','storage','backups','flask_sessions','instance'}
  media_roots=('uploads/','static/images/','static/media/','static/videos/')
  project_files=[]
  for item in sorted(BASE.rglob('*')):
   if not item.is_file(): continue
   relative=item.relative_to(BASE)
   parts=relative.parts
   if any(part in excluded_dirs for part in parts): continue
   name=relative.name.lower()
   if name=='.env' or name.startswith('.env.') or name in ('manifest.json','backup-manifest.json','database.sqlite'):
    continue
   if name.endswith(('.sqlite','.sqlite3','.db','.pyc','.pyo','.log','.pem','.key')):
    continue
   rel=relative.as_posix()
   if any(rel.startswith(prefix) for prefix in media_roots): continue
   project_files.append((rel,item))
  with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as archive:
   archive.write(db_copy,'database.sqlite')
   for relative,file_path in project_files:
    archive.write(file_path,relative)
   archive.writestr('manifest.json',json.dumps({
    'format':'kenya-schools-full-archive','version':2,'created_at':now(),
    'includes':['application source and templates','deployment configuration and required assets','complete live SQLite database','all uploaded files','site-managed static images and media'],
    'excludes':['.env and other local secrets','Git history','temporary files and cached database copies'],
    'source_release':APP_RELEASE
   },ensure_ascii=False,indent=2))
   for relative,file_path in media_files:
    digest=_data_vault_sha256(file_path)
    size=file_path.stat().st_size
    archive.write(file_path,relative)
    media_manifest.append({'path':relative,'sha256':digest,'size_bytes':size})
    total_media_bytes+=size
   archive.writestr('backup-manifest.json',json.dumps({
    'format':'kenya-schools-data-vault','version':2,
    'database':{'sha256':_data_vault_sha256(db_copy),'size_bytes':db_copy.stat().st_size,'table_count':len(counts),'record_counts':counts},
    'media_file_count':len(media_manifest),'media_total_bytes':total_media_bytes,
    'media_files':[item['path'] for item in media_manifest],
    'media_checksums':{item['path']:item['sha256'] for item in media_manifest},
    'created_at':now()
   },ensure_ascii=False,indent=2))
  return dest,counts,len(media_manifest)
 except Exception:
  dest.unlink(missing_ok=True)
  raise
 finally:
  db_copy.unlink(missing_ok=True)


def create_data_vault_json():
 from base64 import b64encode
 db_copy,counts=_data_vault_database_copy('vault-json-db')
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 dest=BACKUP/f'kenya-schools-data-vault-{stamp}-{secrets.token_hex(3)}.json'
 files=[]
 total_bytes=0
 try:
  for relative,file_path in _data_vault_media_files():
   size=file_path.stat().st_size
   total_bytes+=size
   if total_bytes>300*1024*1024:
    raise ValueError('This site has more than 300 MB of media. Use the complete ZIP format for this backup; it preserves the same files without JSON base64 expansion.')
   files.append({'path':relative,'size_bytes':size,'sha256':_data_vault_sha256(file_path),'base64':b64encode(file_path.read_bytes()).decode('ascii')})
  payload={'format':'kenya-schools-backup','version':2,'created_at':now(),'database_sha256':_data_vault_sha256(db_copy),
           'database_base64':b64encode(db_copy.read_bytes()).decode('ascii'),'table_count':len(counts),
           'record_counts':counts,'files':files,
           'note':'Contains the full SQLite database and all uploads/static media in this application data snapshot. Application source code remains in GitHub.'}
  dest.write_text(json.dumps(payload,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
  return dest,counts,len(files)
 except Exception:
  dest.unlink(missing_ok=True)
  raise
 finally:
  db_copy.unlink(missing_ok=True)


def _data_vault_safe_relative(raw):
 raw=str(raw or '').replace('\\','/')
 candidate=Path(raw)
 if not raw or raw.startswith('/') or ':' in raw or candidate.is_absolute() or any(part in ('','.','..') for part in candidate.parts):
  raise ValueError('The backup contains an unsafe media path.')
 return candidate


def _data_vault_stage_file(relative, source_stream, media_root, namespace):
 relative=_data_vault_safe_relative(relative)
 parts=relative.parts
 if namespace=='uploads':
  staged_relative=relative
  destination=media_root/'uploads'/staged_relative
  destination.parent.mkdir(parents=True,exist_ok=True)
  with open(destination,'wb') as output: shutil.copyfileobj(source_stream,output)
  return ('uploads',staged_relative,destination)
 if namespace=='static':
  if len(parts)<3 or parts[0]!='static' or parts[1] not in ('images','media','videos'):
   return None
  destination=media_root/Path(*parts)
  destination.parent.mkdir(parents=True,exist_ok=True)
  with open(destination,'wb') as output: shutil.copyfileobj(source_stream,output)
  return ('static',Path(*parts),destination)
 return None


def _data_vault_extract_json(payload, staged_db, media_root):
 from base64 import b64decode
 encoded=payload.get('database_base64')
 if not isinstance(encoded,str): raise ValueError('The JSON backup has no database_base64 snapshot.')
 try: database_bytes=b64decode(encoded,validate=True)
 except Exception as exc: raise ValueError('The JSON database snapshot is not valid base64.') from exc
 if payload.get('database_sha256') and sha256(database_bytes).hexdigest()!=payload.get('database_sha256'):
  raise ValueError('The JSON database checksum does not match its manifest.')
 staged_db.write_bytes(database_bytes)
 media_files=[]; static_media_files=[]
 records=payload.get('files')
 if isinstance(records,list):
  iterable=[]
  for item in records:
   if not isinstance(item,dict) or not isinstance(item.get('path'),str) or not isinstance(item.get('base64'),str):
    raise ValueError('A JSON media file entry is malformed.')
   iterable.append((item['path'],item['base64'],item.get('sha256')))
  for name,encoded_file,expected_hash in iterable:
   try:data=b64decode(encoded_file,validate=True)
   except Exception as exc:raise ValueError(f'Invalid media encoding for {name}.') from exc
   if expected_hash and sha256(data).hexdigest()!=expected_hash:raise ValueError(f'Media checksum failed for {name}.')
   from io import BytesIO as _BytesIO
   staged=_data_vault_stage_file(name,_BytesIO(data),media_root,'uploads' if name.startswith('uploads/') else 'static')
   if staged:
    kind,relative,path=staged
    (media_files if kind=='uploads' else static_media_files).append((relative,path))
 else:
  # Version 1 JSON backups stored only a flat uploads filename dictionary.
  legacy=payload.get('uploads') or {}
  if not isinstance(legacy,dict): raise ValueError('The legacy uploads section is invalid.')
  for name,encoded_file in legacy.items():
   try:data=b64decode(encoded_file,validate=True)
   except Exception as exc:raise ValueError(f'Invalid legacy upload encoding for {name}.') from exc
   from io import BytesIO as _BytesIO
   staged=_data_vault_stage_file('uploads/'+str(name),_BytesIO(data),media_root,'uploads')
   if staged:
    kind,relative,path=staged; media_files.append((relative,path))
 return media_files,static_media_files


def _data_vault_extract_zip(zip_path, staged_db, media_root):
 media_files=[]; static_media_files=[]; archive_media_names=set()
 with zipfile.ZipFile(zip_path,'r') as archive:
  infos=[]; database_candidates=[]; manifest_candidates=[]; total=0
  if len(archive.infolist())>50000: raise ValueError('The ZIP contains too many entries to process safely.')
  for info in archive.infolist():
   if info.is_dir(): continue
   relative=_data_vault_safe_relative(info.filename)
   if getattr(info,'flag_bits',0)&0x1: raise ValueError('Encrypted ZIP backups are not supported.')
   total+=info.file_size
   if total>1500*1024*1024: raise ValueError('The expanded ZIP exceeds the 1.5 GB safety limit.')
   infos.append((info,relative))
   if relative.name.lower()=='database.sqlite': database_candidates.append((info,relative))
   elif relative.name.lower()=='manifest.json': manifest_candidates.append((info,relative))
  matches=[]
  for db_info,db_path in database_candidates:
   for manifest_info,manifest_path in manifest_candidates:
    if manifest_path.parent==db_path.parent:
     try: data=json.loads(archive.read(manifest_info).decode('utf-8'))
     except Exception: continue
     if isinstance(data,dict) and data.get('format')=='kenya-schools-full-archive' and data.get('version') in (1,2):
      matches.append((db_info,db_path,manifest_info,data)); break
  if len(matches)>1:
   raise ValueError('The ZIP contains more than one recognised Kenya Schools backup. Keep only one database snapshot in the archive.')
  if len(matches)==1:
   db_info,db_path,manifest_info,manifest=matches[0]
  elif len(database_candidates)==1:
   # Compatibility mode for a project/source ZIP: accept one uniquely named
   # database.sqlite and validate its schema/integrity in the restore handler.
   # Code, templates and scripts in that archive are never extracted or run.
   db_info,db_path=database_candidates[0]
   manifest_info=None; manifest={}
  else:
   raise ValueError('The ZIP must contain exactly one database.sqlite. A recognised Kenya Schools backup manifest is optional for project/source archives; ambiguous ZIPs are rejected.')
  backup_manifest_info=None; backup_manifest=None
  for info,relative in infos:
   if relative.parent==db_path.parent and relative.name.lower()=='backup-manifest.json':
    backup_manifest_info=info
    try: backup_manifest=json.loads(archive.read(info).decode('utf-8'))
    except Exception as exc: raise ValueError('The backup-manifest.json file is unreadable.') from exc
    if not isinstance(backup_manifest,dict) or backup_manifest.get('format') not in ('kenya-schools-data-vault','kenya-schools-backup-manifest'):
     raise ValueError('The backup manifest format is not supported.')
    break
  with archive.open(db_info) as source, open(staged_db,'wb') as output: shutil.copyfileobj(source,output)
  for info,relative in infos:
   if info is db_info or info is manifest_info or info is backup_manifest_info: continue
   parts=relative.parts
   if 'uploads' in parts:
    index=parts.index('uploads')
    inside=Path(*parts[index+1:])
    if not inside.parts: raise ValueError('The ZIP has an empty upload path.')
    with archive.open(info) as source:
     staged=_data_vault_stage_file(inside.as_posix(),source,media_root,'uploads')
    if staged:
     _kind,child,path=staged; media_files.append((child,path)); archive_media_names.add('uploads/'+child.as_posix())
   elif 'static' in parts:
    index=parts.index('static')
    child=Path(*parts[index:])
    if len(child.parts)>=3 and child.parts[1] in ('images','media','videos'):
     with archive.open(info) as source: staged=_data_vault_stage_file(child.as_posix(),source,media_root,'static')
     if staged:
      _kind,relative_path,path=staged; static_media_files.append((relative_path,path)); archive_media_names.add(relative_path.as_posix())
  if backup_manifest:
   database_meta=backup_manifest.get('database') or {}
   if database_meta.get('size_bytes') is not None and int(database_meta['size_bytes'])!=staged_db.stat().st_size:
    raise ValueError('The database file size does not match the backup manifest.')
   expected_hash=database_meta.get('sha256')
   if expected_hash and _data_vault_sha256(staged_db)!=expected_hash:
    raise ValueError('The database checksum does not match the backup manifest.')
   record_counts=database_meta.get('record_counts') or {}
   check=sqlite3.connect(f'file:{staged_db}?mode=ro',uri=True)
   try:
    for table,expected in record_counts.items():
     if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,127}',str(table)):
      raise ValueError('The backup manifest contains an invalid table name.')
     exists=check.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone()
     if not exists: raise ValueError(f'The database is missing manifest table {table}.')
     actual=check.execute('SELECT COUNT(*) FROM "'+table.replace('"','""')+'"').fetchone()[0]
     if actual!=int(expected): raise ValueError(f'Table {table} count mismatch: expected {expected}, found {actual}.')
   finally: check.close()
   expected_media=backup_manifest.get('media_files')
   if isinstance(expected_media,list):
    missing=sorted(set(expected_media)-archive_media_names)
    if missing: raise ValueError(f'The ZIP is missing {len(missing)} manifest-listed media files; first: {missing[0]}.')
    if backup_manifest.get('media_file_count') is not None and int(backup_manifest['media_file_count'])!=len(archive_media_names):
     raise ValueError('The ZIP media file count does not match its backup manifest.')
   expected_media_hashes=backup_manifest.get('media_checksums') or {}
   if not isinstance(expected_media_hashes,dict): raise ValueError('The media checksum manifest is malformed.')
   for relative,expected_hash in expected_media_hashes.items():
    safe_path=_data_vault_safe_relative(relative)
    candidate=media_root/safe_path
    if not candidate.is_file() or _data_vault_sha256(candidate)!=str(expected_hash):
     raise ValueError(f'Media checksum validation failed for {relative}.')
 return media_files,static_media_files


def _data_vault_storage_status():
 stat=os.statvfs(DATA)
 with conn() as c:
  tables=[row['name'] for row in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
  counts={table:c.execute('SELECT COUNT(*) FROM "'+table.replace('"','""')+'"').fetchone()[0] for table in tables}
  setting=c.execute("SELECT value FROM site_settings WHERE key='repo_database_seed_imported_at'").fetchone()
  latest=c.execute("SELECT detail,created_at FROM audit_events WHERE action IN ('database_restored','repository_database_seed_imported') ORDER BY id DESC LIMIT 1").fetchone()
 return {
  'data_path':str(DATA),'database_path':str(DB),'persistent_mount':bool(DATA.is_mount()),'local_storage':not bool(DATA.is_mount()),
  'database_exists':DB.is_file(),'database_bytes':DB.stat().st_size if DB.is_file() else 0,
  'disk_free_bytes':stat.f_bavail*stat.f_frsize,'disk_total_bytes':stat.f_blocks*stat.f_frsize,
  'table_count':len(tables),'record_total':sum(counts.values()),'counts':counts,
  'repo_seed_imported_at':setting['value'] if setting else '',
  'repo_seed_available':(BASE/'database.sqlite').is_file(),
  'latest_restore':dict(latest) if latest else None,
  'backup_count':len(list(BACKUP.glob('schools-*.sqlite')))
 }


@app.get('/admin/data-vault')
def admin_data_vault():
 r=admin_required()
 if r:return r
 try: status=_data_vault_storage_status()
 except Exception as exc:
  log_error(exc,'/admin/data-vault/status')
  return error_page('Storage health check failed','The live database could not be inspected. Check the system error log.',500)
 context=base_context()
 errors=[]
 with conn() as c: errors=[dict(row) for row in c.execute('SELECT level,message,route,created_at FROM admin_errors ORDER BY id DESC LIMIT 8').fetchall()]
 backups=[]
 for item in sorted(BACKUP.glob('schools-*.sqlite'),key=lambda f:f.stat().st_mtime,reverse=True)[:12]:
  backups.append({'name':item.name,'size_kb':round(item.stat().st_size/1024),'modified':datetime.fromtimestamp(item.stat().st_mtime,timezone.utc).strftime('%d %b %Y · %H:%M UTC')})
 context.update(robots='noindex,nofollow',metaTitle='Data Vault | Kenya Schools',activeAdminPage='data-vault',vault=status,vaultErrors=errors,vaultBackups=backups)
 return render_template('admin-data-vault.html',**context)


@app.post('/admin/data-vault/backup/sqlite')
def admin_data_vault_backup_sqlite():
 r=admin_guard()
 if r:return r
 try:
  path=create_backup()
  audit('data_vault_sqlite_export','database',None,path.name)
  return send_file(path,as_attachment=True,download_name=path.name,mimetype='application/vnd.sqlite3')
 except Exception as exc:
  log_error(exc,'/admin/data-vault/backup/sqlite')
  return error_page('SQLite export failed','The database snapshot failed validation and was not offered for download.',500)


@app.post('/admin/data-vault/backup/json')
def admin_data_vault_backup_json():
 r=admin_guard()
 if r:return r
 try:
  path,counts,media_count=create_data_vault_json()
  audit('data_vault_json_export','database',None,f'{path.name}; {sum(counts.values())} rows; {media_count} media files')
  return send_file(path,as_attachment=True,download_name=path.name,mimetype='application/json')
 except Exception as exc:
  log_error(exc,'/admin/data-vault/backup/json')
  return error_page('JSON export failed',safe(str(exc),350),500)


@app.post('/admin/data-vault/backup/zip')
def admin_data_vault_backup_zip():
 r=admin_guard()
 if r:return r
 try:
  path,counts,media_count=create_data_vault_zip()
  audit('data_vault_zip_export','database',None,f'{path.name}; {sum(counts.values())} rows; {media_count} media files')
  return send_file(path,as_attachment=True,download_name=path.name,mimetype='application/zip')
 except Exception as exc:
  log_error(exc,'/admin/data-vault/backup/zip')
  return error_page('Complete ZIP export failed',safe(str(exc),350),500)


@app.post('/admin/data-vault/import-repository-seed')
def admin_data_vault_import_repository_seed():
 r=admin_guard()
 if r:return r
 try:
  safety=create_backup()
  result=import_repository_database_seed(force=True)
  audit('repository_database_seed_imported_manually','database',None,f"{result.get('rows_added',0)} added; {result.get('rows_matched',0)} matched; safety copy {safety.name}")
  return redirect('/admin/data-vault?seeded=1&added='+str(result.get('rows_added',0))+'&matched='+str(result.get('rows_matched',0)))
 except Exception as exc:
  log_error(exc,'/admin/data-vault/import-repository-seed')
  return error_page('Repository import failed','The current database was retained. '+safe(str(exc),300),400)



@app.post('/admin/data-vault/restore')
def admin_data_vault_restore():
 r=admin_guard()
 if r:return r
 uploaded=request.files.get('backup_file')
 if not uploaded or not uploaded.filename:return error_page('Choose a backup','Select a .sqlite, .json or complete .zip backup first.')
 filename=safe(uploaded.filename,180)
 suffix=Path(filename).suffix.lower()
 if suffix not in ('.sqlite','.db','.json','.zip'):
  return error_page('Unsupported backup format','Accepted formats are SQLite (.sqlite/.db), JSON (.json), or a complete Data Vault ZIP (.zip).')
 token=secrets.token_hex(8)
 staged_db=DATA/f'data-vault-restore-{token}.sqlite'
 staged_media=DATA/f'data-vault-media-{token}'
 zip_path=DATA/f'data-vault-upload-{token}.zip'
 media_files=[]; static_media_files=[]; created_media=[]; rollback=None; swapped=False
 try:
  staged_media.mkdir(parents=True,exist_ok=True)
  if suffix in ('.sqlite','.db'):
   raw=uploaded.read()
   if not raw.startswith(b'SQLite format 3\x00'): raise ValueError('This file does not begin with a valid SQLite database signature.')
   staged_db.write_bytes(raw)
  elif suffix=='.json':
   from base64 import b64decode as _b64decode
   raw=uploaded.read()
   payload=json.loads(raw.decode('utf-8'))
   if not isinstance(payload,dict) or payload.get('format')!='kenya-schools-backup' or payload.get('version') not in (1,2):
    raise ValueError('Unrecognised JSON backup. Use a Kenya Schools Data Vault JSON export.')
   media_files,static_media_files=_data_vault_extract_json(payload,staged_db,staged_media)
  else:
   uploaded.save(zip_path)
   media_files,static_media_files=_data_vault_extract_zip(zip_path,staged_db,staged_media)
  if not staged_db.is_file() or staged_db.stat().st_size<100:
   raise ValueError('The uploaded file did not contain a usable SQLite database.')
  source=sqlite3.connect(staged_db,timeout=30)
  source.row_factory=sqlite3.Row
  source.execute('PRAGMA foreign_keys=ON')
  source.execute('PRAGMA busy_timeout=30000')
  try:
   integrity=source.execute('PRAGMA integrity_check').fetchone()[0]
   foreign=source.execute('PRAGMA foreign_key_check').fetchone()
   if integrity!='ok' or foreign is not None:
    raise ValueError('The uploaded database failed SQLite integrity or relationship validation.')
   required={'schools','properties','enquiries','institution_reviews','site_ads','payment_records','site_settings'}
   tables={row[0] for row in source.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
   missing=required-tables
   if missing: raise ValueError('The uploaded database is missing required Kenya Schools tables: '+', '.join(sorted(missing)))
   migrate_schema(source)
   source.commit()
   if source.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or source.execute('PRAGMA foreign_key_check').fetchone() is not None:
    raise ValueError('The backup did not pass validation after upgrading it to the current application schema.')
   table_counts={}
   for row in source.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
    table=row[0]
    table_counts[table]=source.execute('SELECT COUNT(*) FROM "'+table.replace('"','""')+'"').fetchone()[0]
   record_total=sum(table_counts.values())
  finally: source.close()
  media_path_map,media_copies=prepare_restore_media(media_files)
  static_copies,static_existing,static_path_map=prepare_restore_static_media(static_media_files)
  all_path_map={**media_path_map,**static_path_map}
  staged=sqlite3.connect(staged_db,timeout=30)
  try:
   staged.execute('PRAGMA foreign_keys=ON')
   apply_restore_media_path_map(staged,all_path_map)
   staged.commit()
   if staged.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or staged.execute('PRAGMA foreign_key_check').fetchone() is not None:
    raise ValueError('The prepared restore failed its final database checks.')
   staged.execute('PRAGMA journal_mode=DELETE')
   staged.commit()
  finally: staged.close()
  # Exact-snapshot restore: create a pre-restore rollback file, then atomically
  # swap the validated database. No table is selectively skipped or merged.
  with DB_LOCK:
   rollback=create_backup()
   created_media.extend(copy_restore_media_safely(media_copies,all_path_map,'uploads'))
   created_media.extend(copy_restore_media_safely(static_copies,all_path_map,'static'))
   Path(str(DB)+'-wal').unlink(missing_ok=True)
   Path(str(DB)+'-shm').unlink(missing_ok=True)
   os.replace(staged_db,DB)
   swapped=True
   with conn() as live:
    live.execute('PRAGMA journal_mode=WAL')
    check=live.execute('PRAGMA integrity_check').fetchone()[0]
    violation=live.execute('PRAGMA foreign_key_check').fetchone()
    if check!='ok' or violation is not None:
     raise RuntimeError('The activated database failed its post-swap integrity checks.')
    stamp=now()
    live.execute("INSERT INTO site_settings(key,value) VALUES('repo_database_seed_imported_at',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(stamp,))
    live.execute("INSERT INTO site_settings(key,value) VALUES('data_vault_last_restore_at',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(stamp,))
    live.execute('INSERT INTO audit_events(action,record_type,record_id,detail,created_at) VALUES(?,?,?,?,?)',(
     'database_restored','database',None,
     f'Exact Data Vault restore from {filename}; {record_total} records across {len(table_counts)} tables; pre-restore safety copy {rollback.name}; {len(created_media)} media files added.',stamp))
  return redirect('/admin/data-vault?restored=1&records='+str(record_total)+'&tables='+str(len(table_counts))+'&media='+str(len(created_media)))
 except Exception as exc:
  if swapped and rollback and rollback.is_file():
   try:
    with DB_LOCK:
     Path(str(DB)+'-wal').unlink(missing_ok=True); Path(str(DB)+'-shm').unlink(missing_ok=True)
     shutil.copy2(rollback,DB)
   except Exception as rollback_error:
    app.logger.exception('Data Vault rollback failed: %s',rollback_error)
  for item in created_media:
   try:item.unlink(missing_ok=True)
   except OSError:pass
  log_error(exc,'/admin/data-vault/restore')
  app.logger.exception('Data Vault restore failed; rollback copy: %s',rollback.name if rollback else 'not created')
  return error_page('Restore not completed','The upload was rejected and the previous database was retained. '+safe(str(exc),350),400)
 finally:
  staged_db.unlink(missing_ok=True)
  zip_path.unlink(missing_ok=True)
  shutil.rmtree(staged_media,ignore_errors=True)


def maintenance_loop():
 import time
 time.sleep(5)
 try: create_backup()
 except Exception as exc: log_error(exc, 'startup-backup')
 last_backup=time.monotonic()
 while True:
  try: expire_listings()
  except Exception as exc: log_error(exc, 'scheduled-expiry')
  try:
   engine_tick=globals().get('global_automation_tick')
   if callable(engine_tick): engine_tick(force=False)
  except Exception as exc: log_error(exc, 'global-opportunities-engine')
  if time.monotonic()-last_backup >= 86400:
   try: create_backup(); last_backup=time.monotonic()
   except Exception as exc: log_error(exc, 'scheduled-backup')
  time.sleep(60)
threading.Thread(target=maintenance_loop,daemon=True,name='schools-maintenance').start()

@app.before_request
def enforce_canonical_origin():
 if not PROD or request.path == '/healthz':
  return
 canonical_host=urlparse(SITE).netloc.lower()
 if request.host.lower()!=canonical_host or not request.is_secure:
  target=SITE+request.path
  if request.query_string:
   target+='?'+request.query_string.decode('utf-8','replace')
  return redirect(target,code=301)

@app.before_request
def record_public_visit():
 path=request.path or '/'
 if path.startswith(('/admin','/static','/css','/js','/images','/uploads','/healthz','/pulse_receiver','/track-portal','/ad-qr')) or path in ('/favicon.ico','/robots.txt','/sitemap.xml','/service-worker.js','/manifest.webmanifest','/offline.html','/llms.txt'):
  return
 # Optional analytics and attribution are off until the visitor opts in.
 if request.cookies.get('schools_analytics') != '1':
  session.pop('acq_first_touch',None)
  return
 if request.method != 'GET' or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
  return
 agent=safe(request.user_agent.string,300).lower()
 if any(token in agent for token in ('bot','crawler','spider','slurp','headless','uptime','monitoring')):
  return
 try:
  if not isinstance(session.get('acq_first_touch'),dict):
   captured={}
   raw_capture=request.cookies.get('schools_acq_first_touch','')
   if raw_capture:
    try:captured=json.loads(unquote(raw_capture))
    except Exception:captured={}
   if not isinstance(captured,dict):captured={}
   referrer_host=safe(captured.get('referrer_host'),160).lower() or ((urlparse(request.referrer).hostname or '').lower() if request.referrer else '')
   utm_source=safe(captured.get('utm_source'),100).lower() or safe(request.args.get('utm_source'),100).lower()
   utm_medium=safe(captured.get('utm_medium'),100).lower() or safe(request.args.get('utm_medium'),100).lower()
   utm_campaign=safe(captured.get('utm_campaign'),120) or safe(request.args.get('utm_campaign'),120)
   acquisition_source=safe(captured.get('source'),60).lower()
   if not acquisition_source:
    if utm_source: acquisition_source='google' if 'google' in utm_source else utm_source[:60]
    elif referrer_host and ('google.' in referrer_host): acquisition_source='google'
    elif referrer_host and ('bing.' in referrer_host): acquisition_source='bing'
    elif referrer_host and ('yahoo.' in referrer_host): acquisition_source='yahoo'
    elif referrer_host and ('duckduckgo.' in referrer_host): acquisition_source='duckduckgo'
    elif referrer_host: acquisition_source='referral'
    else: acquisition_source='direct'
   session['acq_first_touch']={'source':acquisition_source,'landing_path':safe(captured.get('landing_path'),240) or path[:240],
    'referrer_host':referrer_host[:160],'utm_source':utm_source,'utm_medium':utm_medium,
    'utm_campaign':utm_campaign,'recorded_at':safe(captured.get('recorded_at'),50) or now()}
  # Stable pseudonymous browser key; no IP address is stored.
  from hashlib import sha256
  raw=(request.cookies.get('schools_visit') or secrets.token_urlsafe(24))
  key=sha256(raw.encode()).hexdigest()
  with conn() as c:
   c.execute('INSERT INTO visitor_events(path,visitor_key,user_agent,referrer,created_at) VALUES(?,?,?,?,?)',
    (path[:300],key,safe(request.user_agent.string,300),safe(request.referrer,500),now()))
  request._visit_cookie=raw
 except Exception as exc:
  log_error(exc,'visitor-tracking')

@app.route('/pulse_receiver', methods=['GET','POST','OPTIONS'])
def pulse_receiver():
 # Compatibility endpoint for older installed PWA clients; telemetry must never block browsing.
 if request.method == 'OPTIONS':
  response=make_response('',204)
 else:
  response=make_response('',204)
 response.headers['Cache-Control']='no-store'
 return response

@app.after_request
def security_headers(resp):
 resp.headers.setdefault('X-Content-Type-Options','nosniff'); resp.headers.setdefault('Referrer-Policy','strict-origin-when-cross-origin'); resp.headers.setdefault('X-Frame-Options','SAMEORIGIN'); resp.headers.setdefault('Permissions-Policy','camera=(), microphone=(), geolocation=()')
 if hasattr(request,'_visit_cookie'):
  resp.set_cookie('schools_visit',request._visit_cookie,max_age=31536000,httponly=True,samesite='Lax',secure=PROD)
 if request.cookies.get('schools_analytics') != '1' and request.cookies.get('schools_visit'):
  resp.delete_cookie('schools_visit',path='/')
 if request.path.startswith(('/admin','/track-portal','/conversation','/jobs/account','/classroom/','/invite/dashboard/','/my-opportunities','/api/')):
  resp.headers['Cache-Control']='private, no-store, max-age=0'
  resp.headers['Pragma']='no-cache'
 if request.endpoint=='static':
  if request.args.get('v'):
   resp.headers['Cache-Control']='public, max-age=31536000, immutable'
  else:
   resp.headers.setdefault('Cache-Control','public, max-age=86400')
 if PROD:resp.headers.setdefault('Strict-Transport-Security','max-age=31536000; includeSubDomains')
 return resp
@app.get('/healthz')
def health():
 try:
  with conn() as c:c.execute('SELECT 1')
  return {'ok':True,'service':'kenya-schools-platform','release':APP_RELEASE,'time':now()}
 except Exception as e:return {'ok':False},503
@app.get('/')
def home():
 with conn() as c:
  counts={k:c.execute('SELECT COUNT(*) FROM schools WHERE status="published"'+(f' AND category="{cat}"' if cat else '')).fetchone()[0] for k,cat in [('allCount',''),('schoolCount','school'),('collegeCount','college'),('universityCount','university')]}
  county_rows=c.execute("SELECT county,COUNT(*) AS count FROM schools WHERE status='published' AND category='school' AND county<>'' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) GROUP BY county ORDER BY county COLLATE NOCASE",(now(),)).fetchall()
 countyDirectory=[{'name':r['county'],'count':r['count'],'slug':slugify(r['county'])} for r in county_rows]
 # The established institutions lead the same continuous card run; no separate image gallery.
 manual_featured=active_schools('AND manual_featured_rank>0')[:8]
 campus_priority=[
  'mangu-high-school',
  'alliance-high-school',
  'kenyatta-university',
  'university-of-nairobi',
  'st-pauls-university',
  'kenya-utalii-college',
  'strathmore-university',
  'jomo-kenyatta-university-of-agriculture-and-technology',
  'mount-kenya-university'
 ]
 photo_slugs=list(campus_priority)
 campus_placeholders=','.join(['?']*len(photo_slugs))
 campus_rows=active_schools(
  "AND manual_featured_rank=0 AND slug IN ("+campus_placeholders+") AND cover_path IS NOT NULL AND TRIM(cover_path)<>''",
  photo_slugs)
 campus_by_slug={x['slug']:x for x in campus_rows}
 photo_featured=[campus_by_slug[x] for x in campus_priority[:4] if x in campus_by_slug]
 photo_more=[]
 # SPU Limuru now has two administrator-supplied photographs and remains in this
 # continuous showcase after the four established lead institutions.
 if 'st-pauls-university' in campus_by_slug:
  photo_more.append(campus_by_slug['st-pauls-university'])
 photo_more.extend([campus_by_slug[x] for x in campus_priority[5:] if x in campus_by_slug])
 text_featured=active_schools("AND manual_featured_rank=0 AND (cover_path IS NULL OR TRIM(cover_path)='') AND slug NOT IN ('st-pauls-university','kenya-utalii-college','potterhouse-school','sabis-international-school-runda','mangu-high-school')")[:12]
 showcase_text=[]
 with conn() as c:
  for slug in ('kenya-utalii-college','potterhouse-school','sabis-international-school-runda'):
   row=c.execute("SELECT * FROM schools WHERE slug=? AND status='published'",(slug,)).fetchone()
   if row: showcase_text.append(dict(row))
 vvip=feature_rotation(active_schools("AND promotion_tier='vvip' AND promotion_expires_at>?",[now()]),3)
 return page('home',manual_featured=manual_featured,photo_featured=photo_featured,photo_more=photo_more,showcase_text=showcase_text,text_featured=text_featured,vvip=vvip,counts=counts,counties=COUNTIES,countyDirectory=countyDirectory,sideAds=active_side_ads())
_DISCOVERY_ACTIVE=set()
_DISCOVERY_ACTIVE_LOCK=threading.Lock()
def _queue_background_discovery(query):
 key=re.sub(r'\s+',' ',query.casefold()).strip()[:120]
 if len(key)<3:return
 with _DISCOVERY_ACTIVE_LOCK:
  if key in _DISCOVERY_ACTIVE:return
  with conn() as c:
   previous=c.execute('SELECT last_started_at FROM institution_discovery_searches WHERE query=?',(key,)).fetchone()
   if previous:
    try:
     age=(datetime.now(timezone.utc)-datetime.fromisoformat(previous['last_started_at'])).total_seconds()
     if age<1800:return
    except Exception:pass
   c.execute('INSERT INTO institution_discovery_searches(query,last_started_at) VALUES(?,?) ON CONFLICT(query) DO UPDATE SET last_started_at=excluded.last_started_at,last_finished_at=NULL,found_count=0,error_count=0',(key,datetime.now(timezone.utc).isoformat()))
  _DISCOVERY_ACTIVE.add(key)
 def worker():
  found=errors=0
  try:found,errors=_discover_from_approved_sources(query=query,max_sources=3)
  finally:
   with conn() as c:c.execute('UPDATE institution_discovery_searches SET last_finished_at=?,found_count=?,error_count=? WHERE query=?',(datetime.now(timezone.utc).isoformat(),found,errors,key))
   with _DISCOVERY_ACTIVE_LOCK:_DISCOVERY_ACTIVE.discard(key)
 threading.Thread(target=worker,name='institution-discovery',daemon=True).start()

@app.get('/schools')
def schools():
 fields={k:safe(request.args.get(k),n) for k,n in [('q',120),('county',80),('sub_county',100),('constituency',100),('ownership',40),('level',60),('accommodation',40),('category',30),('gender',40),('town',80),('curriculum',100),('cluster',4),('fee_period',20)]}
 try: fields['max_budget_kes']=str(max(0,min(10000000,int(request.args.get('max_budget_kes','0') or 0))))
 except (TypeError,ValueError): fields['max_budget_kes']='0'
 if fields['fee_period'] not in ('','term','year','month','course'):fields['fee_period']=''
 cond=[]; vals=[]; q=fields['q']
 if q:cond.append('(name LIKE ? OR description LIKE ? OR town LIKE ? OR county LIKE ? OR sub_county LIKE ? OR constituency LIKE ? OR ownership LIKE ? OR levels LIKE ? OR accommodation LIKE ? OR curriculum LIKE ? OR fees_range LIKE ? OR address LIKE ?)'); vals += [f'%{q}%']*12
 for k in ('county','ownership','category','gender'):
  if fields[k]:cond.append(k+'=?'); vals.append(fields[k])
 for k in ('sub_county','constituency','level','accommodation','town','curriculum'):
  if fields[k]:
   column='levels' if k=='level' else k
   cond.append(column+' LIKE ?'); vals.append('%'+fields[k]+'%')
 if fields['cluster'] in ('C1','C2','C3','C4'):
  cond.append('senior_school_cluster=?'); vals.append(fields['cluster'])
 if int(fields['max_budget_kes'] or 0)>0:
  if not fields['fee_period']:return error_page('Choose the fee period','Select whether your budget is per term, year, month or course so the comparison is fair.')
  cond.append('fees_max_kes>0 AND fees_max_kes<=?'); vals.append(int(fields['max_budget_kes']))
  cond.append('fee_period=?'); vals.append(fields['fee_period'])
 elif fields['fee_period']:
  cond.append('fee_period=?'); vals.append(fields['fee_period'])
 results=active_schools(('AND '+' AND '.join(cond)) if cond else '',vals)
 with conn() as county_conn:
  county_rows=[dict(x) for x in county_conn.execute("SELECT county,COUNT(*) AS count FROM schools WHERE status='published' AND category='school' AND COALESCE(county,'')<>'' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) GROUP BY county HAVING COUNT(*)>=3 ORDER BY county COLLATE NOCASE",(now(),)).fetchall()]
 ctx={'schools':results,'filters':fields,'title':'Explore schools, colleges & universities in Kenya','intro':'Search institutions by name, county, constituency, sub-county, town, level, ownership and C1–C4 cluster.','counties':COUNTIES,'countyDirectoryLinks':[{'name':r['county'],'count':r['count'],'href':'/schools-in-'+slugify(r['county'])} for r in county_rows]}
 if q and not results: _queue_background_discovery(q)
 with conn() as discovery_conn:
  query_terms=[t for t in re.findall(r'[a-z0-9]+',q.casefold()) if t not in {'the','and','for','in','of','school','schools','institution','institutions','kenya','near','find','search'} and len(t)>2] if q else []
  if q and not results and query_terms:
   match_clause=' OR '.join('lower(name) LIKE ?' for _ in query_terms)
   discovery_matches=[dict(x) for x in discovery_conn.execute("SELECT * FROM institution_discovery_candidates WHERE status IN ('new','reviewing','approved') AND ("+match_clause+") ORDER BY confidence DESC LIMIT 5",[f'%{t}%' for t in query_terms]).fetchall()]
  else: discovery_matches=[]
 ctx['discovery_matches']=discovery_matches
 out=page('directory',**ctx); return out

@app.get('/api/institution-discovery/status')
@limiter.limit('20 per minute')
def institution_discovery_status():
 query=safe(request.args.get('q'),120)
 key=re.sub(r'\s+',' ',query.casefold()).strip()[:120]
 if len(key)<3:return jsonify({'status':'idle','candidates':[]})
 terms=[t for t in re.findall(r'[a-z0-9]+',query.casefold()) if t not in {'the','and','for','in','of','school','schools','institution','institutions','kenya','near','find','search'} and len(t)>2]
 with conn() as c:
  search=c.execute('SELECT last_started_at,last_finished_at,found_count,error_count FROM institution_discovery_searches WHERE query=?',(key,)).fetchone()
  if terms:
   clause=' OR '.join('lower(name) LIKE ?' for _ in terms)
   rows=c.execute("SELECT name,category,county,town,source_name,source_url,status,confidence FROM institution_discovery_candidates WHERE status IN ('new','reviewing','approved') AND ("+clause+") ORDER BY confidence DESC,last_seen_at DESC LIMIT 8",[f'%{t}%' for t in terms]).fetchall()
  else: rows=[]
 candidates=[dict(x) for x in rows]
 state='found' if candidates else ('searching' if search and not search['last_finished_at'] else 'checked')
 return jsonify({'status':state,'candidates':candidates,'found':int(search['found_count'] or 0) if search else 0})

@app.get('/find-school')
def guided_school_finder():
 # This is a transparent preference-matching tool using published profile data.
 # It does not use a paid AI API and does not rank institutional quality.
 fields={key:safe(request.args.get(key),limit) for key,limit in [
  ('category',30),('county',80),('ownership',40),('level',60),('accommodation',60),
  ('gender',40),('curriculum',100),('cluster',4),('town',80),('fee_period',20)
 ]}
 try:fields['max_budget_kes']=str(max(0,min(10000000,int(request.args.get('max_budget_kes','0') or 0))))
 except (TypeError,ValueError):fields['max_budget_kes']='0'
 if fields['fee_period'] not in ('','term','year','month','course'):fields['fee_period']=''
 if fields['category'] not in ('','school','college','university'):fields['category']=''
 if fields['county'] not in COUNTIES:fields['county']=''
 if fields['ownership'] not in ('','Public','Private'):fields['ownership']=''
 if fields['level'] not in ('','Pre-primary','Primary','Junior','Secondary','University','College / TVET'):fields['level']=''
 if fields['accommodation'] not in ('','Day','Boarding','Day and boarding'):fields['accommodation']=''
 if fields['gender'] not in ('','Boys','Girls','Mixed'):fields['gender']=''
 if fields['cluster'] not in ('','C1','C2','C3','C4'):fields['cluster']=''
 criteria=[]
 criterion_defs=[
  ('category','Institution type','category','exact'),('county','County','county','exact'),
  ('ownership','Ownership','ownership','exact'),('level','Education level','levels','contains'),
  ('accommodation','Accommodation','accommodation','contains'),('gender','Gender','gender','contains'),
  ('curriculum','Curriculum / programme','curriculum','contains'),
  ('cluster','Senior school cluster','senior_school_cluster','exact'),('town','Town / area','town','contains')
 ]
 if int(fields['max_budget_kes'] or 0)>0:
  if not fields['fee_period']:return error_page('Choose the fee period','Select whether your budget is per term, year, month or course so the comparison is fair.')
  criteria.append(('max_budget_kes','Maximum published fee','fees_max_kes','budget',fields['max_budget_kes']))
 if fields['fee_period']:
  criteria.append(('fee_period','Fee period','fee_period','exact',fields['fee_period']))
 for key,label,column,mode in criterion_defs:
  if fields.get(key):criteria.append((key,label,column,mode,fields[key]))
 results=[]
 searched=request.args.get('search')=='1'
 if searched and criteria:
  candidates=active_schools()
  for school in candidates:
   matched=[]; different=[]; unconfirmed=[]
   for key,label,column,mode,wanted in criteria:
    actual=str(school.get(column) or '').strip()
    if not actual:
     unconfirmed.append(label)
    elif mode=='budget':
     try: fee_value=int(actual or 0)
     except (TypeError,ValueError): fee_value=0
     if fee_value>0 and fee_value<=int(wanted):matched.append(label)
     else:different.append(label)
    elif (actual.casefold()==wanted.casefold()) if mode=='exact' else (wanted.casefold() in actual.casefold()):
     matched.append(label)
    else:
     different.append(label)
   school['_finder']={'matched':matched,'different':different,'unconfirmed':unconfirmed,'matched_count':len(matched),'criteria_count':len(criteria)}
   if matched:results.append(school)
  # Sort by the number of confirmed preference matches; then prefer records
  # with fewer known differences and more complete information for the query.
  results.sort(key=lambda row:(-row['_finder']['matched_count'],len(row['_finder']['different']),len(row['_finder']['unconfirmed']),row['name'].casefold()))
  results=results[:30]
 with conn() as c:
  cluster_options=[r[0] for r in c.execute("SELECT DISTINCT senior_school_cluster FROM schools WHERE status='published' AND COALESCE(senior_school_cluster,'')<>'' ORDER BY senior_school_cluster").fetchall()]
 return page('find-school',filters=fields,criteria=criteria,results=results,searched=searched,countyOptions=COUNTIES,clusterOptions=cluster_options,
  metaTitle='Guided School Finder Kenya | Match Schools to Your Priorities | Kenya Schools',
  metaDescription='Find Kenyan schools using your priorities for county, education level, ownership, boarding, gender and curriculum. Compare published institution details transparently.',
  canonical=current_site()+'/find-school',robots='noindex,follow')

class _InstitutionPageParser(HTMLParser):
 def __init__(self):
  super().__init__(); self.title=False; self.heading=0; self.title_text=[]; self.heading_text=[]; self.links=[]; self.current_link=None; self.row_depth=0; self.cell_depth=0; self.row_cells=[]; self.cell_text=[]; self.table_rows=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='title': self.title=True
  if tag in ('h1','h2','h3'): self.heading+=1
  if tag=='a' and a.get('href'): self.current_link={'href':a['href'],'text':[]}
  if tag=='tr': self.row_depth=1; self.row_cells=[]
  if self.row_depth and tag in ('td','th'): self.cell_depth=1; self.cell_text=[]
 def handle_endtag(self,tag):
  if tag=='title': self.title=False
  if tag in ('h1','h2','h3') and self.heading: self.heading-=1
  if tag=='a' and self.current_link:
   self.current_link['text']=' '.join(self.current_link['text']).strip()
   if self.current_link['text']: self.links.append(self.current_link)
   self.current_link=None
  if self.row_depth and tag in ('td','th') and self.cell_depth:
   self.row_cells.append(' '.join(self.cell_text).strip()); self.cell_depth=0
  if tag=='tr' and self.row_depth:
   if self.row_cells:self.table_rows.append(self.row_cells)
   self.row_depth=0
 def handle_data(self,data):
  value=' '.join((data or '').split())
  if not value:return
  if self.title:self.title_text.append(value)
  if self.heading:self.heading_text.append(value)
  if self.current_link is not None:self.current_link['text'].append(value)
  if self.cell_depth:self.cell_text.append(value)

class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
 def redirect_request(self, req, fp, code, msg, headers, newurl):
  return None

def _discovery_public_url(url):
 try:
  parsed=urlparse(url)
  if parsed.scheme!='https' or not parsed.hostname or parsed.username or parsed.password:return False
  infos=socket.getaddrinfo(parsed.hostname,443,type=socket.SOCK_STREAM)
  for info in infos:
   ip=ipaddress.ip_address(info[4][0])
   if not ip.is_global:return False
  return True
 except Exception:return False

def _discovery_allowed(url, ua='KenyaSchoolsDirectoryBot'):
 # Respect robots.txt; failure to retrieve robots means do not crawl.
 try:
  parsed=urlparse(url); robots=f'{parsed.scheme}://{parsed.netloc}/robots.txt'
  req=urllib.request.Request(robots,headers={'User-Agent':ua})
  with urllib.request.build_opener(_NoRedirectHandler()).open(req,timeout=4) as response: body=response.read(100000).decode('utf-8','ignore')
  path=parsed.path or '/'; active=False
  for raw in body.splitlines():
   line=raw.split('#',1)[0].strip()
   if not line or ':' not in line:continue
   key,val=[x.strip() for x in line.split(':',1)]
   if key.lower()=='user-agent': active=(val=='*' or val.lower()==ua.lower())
   elif active and key.lower()=='disallow' and val and (path.startswith(val) or url.startswith(val)):return False
  return True
 except urllib.error.HTTPError as exc:
  return exc.code==404
 except Exception:return False

def _discover_from_approved_sources(query='', max_sources=5):
 """Fetch only administrator-approved HTTPS sources, respecting robots and low limits."""
 import time as _time
 found=0; errors=0
 with conn() as c:
  sources=[dict(x) for x in c.execute("SELECT * FROM institution_discovery_sources WHERE status='active' ORDER BY COALESCE(last_checked,'') ASC LIMIT ?",(max_sources,)).fetchall()]
 for source in sources:
  url=source['url']
  try:
   if not _discovery_public_url(url) or not _discovery_allowed(url):raise ValueError('Blocked by URL safety or robots.txt')
   req=urllib.request.Request(url,headers={'User-Agent':'KenyaSchoolsDirectoryBot/1.0 (+https://kenyanschools.co.ke/help)','Accept':'text/html,application/rss+xml,application/xml;q=0.9'})
   with urllib.request.build_opener(_NoRedirectHandler()).open(req,timeout=6) as response:
    content_type=response.headers.get('Content-Type','').lower(); data=response.read(1_500_000); final_url=response.geturl()
   if not _discovery_public_url(final_url):raise ValueError('Redirect destination not allowed')
   now_text=datetime.now(timezone.utc).isoformat(); rows=[]
   if 'xml' in content_type or data.lstrip().startswith(b'<?xml'):
    root=ET.fromstring(data)
    for item in root.findall('.//item')+root.findall('.//{*}entry'):
     title=(item.findtext('title') or item.findtext('{*}title') or '').strip()
     link=item.findtext('link') or ''
     if not link:
      node=item.find('{*}link'); link=node.attrib.get('href','') if node is not None else ''
     rows.append((title,urljoin(final_url,link)))
   else:
    parser=_InstitutionPageParser(); parser.feed(data.decode('utf-8','ignore'))
    for link in parser.links:
     label=link['text']; href=urljoin(final_url,link['href'])
     if re.search(r'\b(school|academy|college|university|polytechnic|institute|vocational|training centre|tv(et)?|secondary|primary)\b',label,re.I):rows.append((label,href))
    for heading in parser.heading_text:
     if re.search(r'\b(school|academy|college|university|polytechnic|institute|vocational|training centre|tv(et)?|secondary|primary)\b',heading,re.I):rows.append((heading,final_url))
    for cells in parser.table_rows:
     label=next((cell.strip() for cell in cells if re.search(r'\b(school|academy|college|university|polytechnic|institute|vocational|training centre|tv(et)?|secondary|primary)\b',cell,re.I)), '')
     if re.search(r'\b(school|academy|college|university|polytechnic|institute|vocational|training centre|tv(et)?|secondary|primary)\b',label,re.I):rows.append((label,final_url))
   for name,source_link in rows:
    name=safe(re.sub(r'\s+',' ',unescape(name)),180)
    normalised_name=re.sub(r'[^a-z0-9 ]+',' ',name.casefold())
    generic_labels={'approved universities','list of approved universities','universities','university register','approved institutions','accredited institutions','institutions register','list of institutions','download','view all','university list','list of universities'}
    if normalised_name.strip() in generic_labels or normalised_name.strip().startswith(('list of ','download ','approved univers','universities ','university register','approved institution','accredited institution','register of ')):continue
    query_terms=[t for t in re.findall(r'[a-z0-9]+',query.casefold()) if t not in {'the','and','for','in','of','school','schools','institution','institutions','kenya','near','find','search'} and len(t)>2]
    if len(name)<5 or (query_terms and not all(t in name.casefold() for t in query_terms)):continue
    if not re.search(r'\b(school|academy|college|university|polytechnic|institute|vocational|training centre|tv(et)?|secondary|primary)\b',name,re.I):continue
    category='university' if re.search(r'university',name,re.I) else ('college' if re.search(r'college|polytechnic|institute|tv(et)?',name,re.I) else 'school')
    with conn() as c:
     c.execute("INSERT INTO institution_discovery_candidates(name,category,source_url,source_name,confidence,status,discovered_at,last_seen_at) VALUES(?,?,?,?,?,'new',?,?) ON CONFLICT(name,source_url) DO UPDATE SET last_seen_at=excluded.last_seen_at,source_name=excluded.source_name",(name,category,source_link,source['name'],55,now_text,now_text))
    found+=1
   with conn() as c:c.execute("UPDATE institution_discovery_sources SET last_checked=?,last_success=?,last_error='' WHERE id=?",(now_text,now_text,source['id']))
   _time.sleep(0.8)
  except Exception as exc:
   errors+=1
   with conn() as c:c.execute("UPDATE institution_discovery_sources SET last_checked=?,last_error=? WHERE id=?",(datetime.now(timezone.utc).isoformat(),safe(str(exc),300),source['id']))
 return found,errors

@app.get('/discover-institutions')
@limiter.limit('3 per minute')
def discover_institutions():
 query=safe(request.args.get('q'),120)
 if query:
  found,errors=_discover_from_approved_sources(query=query,max_sources=5)
  with conn() as c:
   candidates=[dict(x) for x in c.execute("SELECT * FROM institution_discovery_candidates WHERE status IN ('new','reviewing','approved') AND (name LIKE ? OR source_name LIKE ?) ORDER BY confidence DESC,last_seen_at DESC LIMIT 8",(f'%{query}%',f'%{query}%')).fetchall()]
  return page('institution-discovery-results',query=query,candidates=candidates,found=found,errors=errors,robots='noindex,follow',metaTitle='Institution discovery | Kenya Schools',metaDescription='Search approved institution information sources.')
 return redirect('/suggest-institution')

@app.get('/admin/institution-discovery')
def admin_institution_discovery():
 r=admin_required()
 if r:return r
 query=safe(request.args.get('q'),120); status=safe(request.args.get('status'),20)
 where=[]; vals=[]
 if query:where.append('(name LIKE ? OR county LIKE ? OR source_name LIKE ?)');vals += [f'%{query}%']*3
 if status:where.append('status=?');vals.append(status)
 clause=(' WHERE '+' AND '.join(where)) if where else ''
 with conn() as c:
  sources=[dict(x) for x in c.execute('SELECT * FROM institution_discovery_sources ORDER BY name').fetchall()]
  candidates=[dict(x) for x in c.execute('SELECT * FROM institution_discovery_candidates'+clause+' ORDER BY CASE status WHEN \'new\' THEN 0 ELSE 1 END,discovered_at DESC LIMIT 500',vals).fetchall()]
 ctx=base_context(); ctx.update(activeAdminPage='institution-discovery',robots='noindex,nofollow',metaTitle='Institution Discovery Desk | Kenya Schools')
 return render_template('admin-institution-discovery.html',**ctx,sources=sources,candidates=candidates,query=query,status=status)

@app.post('/admin/institution-discovery/sources')
def admin_add_discovery_source():
 r=admin_guard()
 if r:return r
 url=safe_url(request.form.get('source_url')); name=safe(request.form.get('source_name'),160); kind=safe(request.form.get('source_type'),40)
 if not name or not url or not _discovery_public_url(url):return error_page('Source not accepted','Use a public HTTPS source URL and a clear source name. Private network addresses and non-HTTPS sources are blocked.')
 with conn() as c:c.execute("INSERT OR IGNORE INTO institution_discovery_sources(name,url,source_type,status,created_at) VALUES(?,?,?,'active',?)",(name,url,kind or 'official_register',datetime.now(timezone.utc).isoformat()))
 return redirect('/admin/institution-discovery?source_added=1')

@app.post('/admin/institution-discovery/sources/<int:source_id>/toggle')
def admin_toggle_discovery_source(source_id):
 r=admin_guard()
 if r:return r
 with conn() as c:
  row=c.execute('SELECT status FROM institution_discovery_sources WHERE id=?',(source_id,)).fetchone()
  if not row:return error_page('Source not found','This approved source no longer exists.')
  new_status='paused' if row['status']=='active' else 'active'
  c.execute('UPDATE institution_discovery_sources SET status=? WHERE id=?',(new_status,source_id))
 return redirect('/admin/institution-discovery')

@app.post('/admin/institution-discovery/run')
def admin_run_discovery():
 r=admin_guard()
 if r:return r
 found,errors=_discover_from_approved_sources(max_sources=12)
 return redirect(f'/admin/institution-discovery?run_found={found}&run_errors={errors}')

@app.post('/admin/institution-discovery/<int:candidate_id>/review')
def admin_review_discovery_candidate(candidate_id):
 r=admin_guard()
 if r:return r
 decision=safe(request.form.get('decision'),20); county=safe(request.form.get('county'),80); town=safe(request.form.get('town'),100)
 with conn() as c:
  row=c.execute('SELECT * FROM institution_discovery_candidates WHERE id=?',(candidate_id,)).fetchone()
  if not row:return error_page('Candidate not found','This discovery record no longer exists.')
  if decision=='reject':c.execute("UPDATE institution_discovery_candidates SET status='rejected',review_note='Rejected by administrator' WHERE id=?",(candidate_id,))
  elif decision=='approve':
   exists=c.execute('SELECT id FROM schools WHERE lower(name)=lower(?) OR (source_note<>\'\' AND source_note=?)',(row['name'],row['source_url'])).fetchone()
   if exists:
    c.execute("UPDATE institution_discovery_candidates SET status='duplicate',published_school_id=?,review_note='Matching institution already exists; existing profile preserved' WHERE id=?",(exists['id'],candidate_id))
   else:
    slug=re.sub(r'[^a-z0-9]+','-',row['name'].lower()).strip('-')[:90] or f'institution-{candidate_id}'
    base=slug; n=2
    while c.execute('SELECT 1 FROM schools WHERE slug=?',(slug,)).fetchone():slug=f'{base}-{n}';n+=1
    stamp=datetime.now(timezone.utc).isoformat()
    c.execute("INSERT INTO schools(name,slug,category,county,town,website,trust_status,status,source_note,is_seeded,created_at,updated_at) VALUES(?,?,?,?,?,?,'unverified','pending',?,0,?,?)",(row['name'],slug,row['category'],county or row['county'],town or row['town'],row['website'],row['source_url'],stamp,stamp))
    school_id=c.execute('SELECT last_insert_rowid()').fetchone()[0]
    c.execute("UPDATE institution_discovery_candidates SET status='approved',county=?,town=?,published_school_id=?,review_note='Added as pending profile; administrator must verify before publishing' WHERE id=?",(county or row['county'],town or row['town'],school_id,candidate_id))
  else:return error_page('Choose an action','Select approve or reject.')
 return redirect('/admin/institution-discovery')

@app.get('/admin/institution-discovery/export.csv')
def admin_export_discovery_csv():
 r=admin_required()
 if r:return r
 import io
 output=io.StringIO(); writer=csv.writer(output); writer.writerow(['name','category','county','town','website','source_url','source_name','status','confidence','discovered_at'])
 with conn() as c:
  for row in c.execute("SELECT name,category,county,town,website,source_url,source_name,status,confidence,discovered_at FROM institution_discovery_candidates WHERE status='approved' ORDER BY name"):
   writer.writerow(list(row))
 response=make_response('\ufeff'+output.getvalue());response.headers['Content-Type']='text/csv; charset=utf-8';response.headers['Content-Disposition']='attachment; filename=kenyanschools-approved-institutions.csv';return response

@app.get('/admin/institution-discovery/export.py')
def admin_export_discovery_seed():
 r=admin_required()
 if r:return r
 with conn() as c: rows=[dict(x) for x in c.execute("SELECT name,category,county,town,website,source_url FROM institution_discovery_candidates WHERE status='approved' ORDER BY name").fetchall()]
 payload=json.dumps(rows,ensure_ascii=False,indent=2)
 code="""\"\"\"Generated Kenya Schools institution seed data. Review before committing.\nOnly insert candidates after checking for duplicates and confirming sources.\n\"\"\"\nINSTITUTION_CANDIDATES = """+payload+'\n'
 response=make_response(code);response.headers['Content-Type']='text/x-python; charset=utf-8';response.headers['Content-Disposition']='attachment; filename=kenyanschools_institution_candidates.py';return response

@app.get('/saved-schools')
def saved_schools_page():
 return page('saved-schools',metaTitle='Saved Schools | Kenya Schools',metaDescription='Return to the schools and institutions you have saved on this device.',robots='noindex,follow')

@app.get('/compare-schools')
def compare_schools_page():
 raw=safe(request.args.get('schools'),500)
 slugs=list(dict.fromkeys([slug for slug in raw.split(',') if re.fullmatch(r'[a-z0-9-]{1,100}',slug)]))[:3]
 records=[]
 if slugs:
  placeholders=','.join('?' for _ in slugs)
  found=active_schools(f'AND slug IN ({placeholders})',slugs)
  by_slug={item['slug']:item for item in found}
  records=[by_slug[slug] for slug in slugs if slug in by_slug]
 return page('compare-schools',compareSchools=records,metaTitle='Compare Schools | Kenya Schools',metaDescription='Compare published school and institution profile information side by side.',robots='noindex,follow')

@app.route('/suggest-institution',methods=['GET','POST'])
@limiter.limit('5 per hour',methods=['POST'])
def suggest_institution():
 if request.method=='GET':
  return page('suggest-institution',sent=request.args.get('sent')=='1',counties=COUNTIES,robots='noindex,follow',metaTitle='Suggest an Institution | Kenya Schools',metaDescription='Suggest a school, college, TVET or university for review by Kenya Schools.')
 if safe(request.form.get('website_confirm'),180):return redirect('/suggest-institution?sent=1')
 name=safe(request.form.get('institution_name'),180)
 category=safe(request.form.get('category'),30)
 county=safe(request.form.get('county'),80)
 ownership=safe(request.form.get('ownership'),40) or 'Unconfirmed'
 town=safe(request.form.get('town'),100)
 website=safe_url(request.form.get('website'))
 source_url=safe_url(request.form.get('source_url'))
 details=safe(request.form.get('details'),1200)
 submitter=safe(request.form.get('submitter_name'),120)
 email=safe(request.form.get('submitter_email'),160)
 if not name or category not in ('school','college','university') or county not in COUNTIES or not details:
  return error_page('Complete the institution details','Enter the institution name, type, county and a short explanation so our team can check the listing.')
 if website and not website.startswith('https://'):return error_page('Use a secure website address','Institution website links must begin with https://.')
 if source_url and not source_url.startswith('https://'):return error_page('Use a secure source link','Evidence links must begin with https://.')
 with conn() as c:
  duplicate=c.execute("SELECT id FROM schools WHERE lower(name)=lower(?) AND lower(county)=lower(?) UNION SELECT id FROM institution_suggestions WHERE lower(institution_name)=lower(?) AND lower(county)=lower(?) AND status IN ('pending','approved') LIMIT 1",(name,county,name,county)).fetchone()
  if duplicate:return error_page('This institution may already be listed','Search the directory first. If the current profile is incomplete, use the profile feedback or contact route instead.')
  c.execute('INSERT INTO institution_suggestions(institution_name,category,ownership,county,town,website,source_url,details,submitter_name,submitter_email,status,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(name,category,ownership,county,town,website,source_url,details,submitter,email,'pending',now()))
 audit('institution_suggestion_received','institution_suggestion',None,name+' · '+county)
 return redirect('/suggest-institution?sent=1')

@app.post('/admin/institution-suggestions/<int:suggestion_id>/review')
def admin_institution_suggestion_review(suggestion_id):
 r=admin_guard()
 if r:return r
 decision=safe(request.form.get('decision'),30)
 note=safe(request.form.get('admin_note'),1000)
 if decision not in ('approve','reject','needs_info'):return error_page('Choose a review decision','Select approve, reject or request more information.',400)
 with conn() as c:
  row=c.execute('SELECT * FROM institution_suggestions WHERE id=?',(suggestion_id,)).fetchone()
  if not row:abort(404)
  school_id=None
  if decision=='approve':
   existing=c.execute('SELECT id FROM schools WHERE lower(name)=lower(?) AND lower(county)=lower(?)',(row['institution_name'],row['county'])).fetchone()
   if existing:school_id=existing['id']
   else:
    base=slugify(row['institution_name']); slug=base; suffix=2
    while c.execute('SELECT 1 FROM schools WHERE slug=?',(slug,)).fetchone():slug=f'{base}-{suffix}';suffix+=1
    timestamp=now()
    source_note='Community-submitted institution profile, reviewed by Kenya Schools before publication. Profile has not been independently confirmed by the institution.'
    if row['source_url']:source_note+=' Submitted evidence: '+row['source_url']
    c.execute("""INSERT INTO schools(name,slug,category,ownership,levels,county,town,website,description,trust_status,promotion_tier,status,source_note,is_seeded,posted_at,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,'unverified','none','published',?,0,?,?,?)""",(row['institution_name'],slug,row['category'],row['ownership'],('School' if row['category']=='school' else ('College / TVET' if row['category']=='college' else 'University')),row['county'],row['town'],row['website'],row['details'],source_note,timestamp,timestamp,timestamp))
    school_id=c.execute('SELECT id FROM schools WHERE slug=?',(slug,)).fetchone()['id']
   status='approved'
  else:status='rejected' if decision=='reject' else 'needs_info'
  c.execute('UPDATE institution_suggestions SET status=?,admin_note=?,reviewed_at=?,published_school_id=? WHERE id=?',(status,note,now(),school_id,suggestion_id))
 global_audit('institution_suggestion_reviewed','institution_suggestion',suggestion_id,decision)
 return redirect('/admin/institutions#institution-suggestions')

@app.get('/directory/<category>')
def directory(category):
 category=category if category in ('school','college','university') else 'school'; label={'school':'Schools','college':'Colleges & TVET institutions','university':'Universities'}[category]
 fields={'category':category,'q':safe(request.args.get('q'),120),'county':safe(request.args.get('county'),80),'sub_county':safe(request.args.get('sub_county'),100),'constituency':safe(request.args.get('constituency'),100),'ownership':safe(request.args.get('ownership'),40),'level':safe(request.args.get('level'),60),'accommodation':safe(request.args.get('accommodation'),40),'gender':'','town':safe(request.args.get('town'),80),'curriculum':''}
 cond=['AND category=?']; vals=[category]
 for k in ('ownership','county','sub_county','constituency'):
  if fields[k]:cond.append('AND '+k+'=?'); vals.append(fields[k])
 for k in ('level','accommodation'):
  if fields[k]:cond.append('AND '+k+' LIKE ?'); vals.append('%'+fields[k]+'%')
 return page('directory',schools=active_schools(' '.join(cond),vals),filters=fields,title=f"{fields['ownership']+' ' if fields['ownership'] else ''}{label}{' in '+fields['county'] if fields['county'] else ''}",intro=f"Discover {label.lower()} and explore institution profiles across {fields['county'] or 'Kenya'}.",counties=COUNTIES)
@app.get('/international-schools-in-kenya')
def international_schools_directory():
 records=active_schools("AND category='school' AND (lower(levels) LIKE '%international%' OR lower(curriculum) LIKE '%international%' OR lower(name) LIKE '%international%')")
 return page('directory',schools=records,filters={'category':'school','q':'','county':'','ownership':'','level':'','accommodation':'','gender':'','town':'','curriculum':'international','cluster':''},title='International Schools in Kenya',intro='Explore international and internationally oriented schools in Kenya. Check each institution’s official profile for curriculum, admissions and campus details.',counties=COUNTIES,metaTitle='International Schools in Kenya | Kenya Schools',metaDescription='Explore international schools in Kenya by location, school profile, campus information and official admissions links.',canonical=current_site()+'/international-schools-in-kenya',robots='index,follow' if len(records)>=3 else 'noindex,follow')

@app.get('/<schoolKind>-schools-in-<county>')
def county_kind(schoolKind,county):
 allowed=('private','public','boarding','pre-primary','primary','junior','secondary','senior','day','boys','girls','mixed','igcse','ib','cambridge','british')
 if schoolKind not in allowed:return error_page('Page not found','The requested education category was not found.',404)
 national=(county=='kenya')
 county= 'Kenya' if national else next((x for x in COUNTIES if slugify(x)==county),county.replace('-',' ').title())
 cond=['AND category=?']; vals=['school']
 if not national:cond.append('AND lower(county)=lower(?)'); vals.append(county)
 ownership=''; level=''; accommodation=''; gender=''
 if schoolKind in ('private','public'):
  ownership=schoolKind.title();cond.append('AND ownership=?');vals.append(ownership)
 elif schoolKind=='boarding':
  accommodation='Boarding';cond.append('AND lower(accommodation) LIKE ?');vals.append('%boarding%')
 elif schoolKind=='day':
  accommodation='Day';cond.append('AND lower(accommodation) LIKE ?');vals.append('%day%')
 elif schoolKind in ('pre-primary','primary','junior','secondary','senior'):
  level={'pre-primary':'Pre-primary','primary':'Primary','junior':'Junior','secondary':'Secondary','senior':'Senior'}[schoolKind]
  if schoolKind=='senior':cond.append("AND (COALESCE(senior_school_cluster,'') IN ('C1','C2','C3','C4') OR lower(levels) LIKE '%senior school%')")
  elif schoolKind=='pre-primary':cond.append("AND (lower(levels) LIKE '%pre-primary%' OR lower(levels) LIKE '%nursery%' OR lower(levels) LIKE '%early childhood%')")
  else:cond.append('AND lower(levels) LIKE ?');vals.append('%'+level.lower()+'%')
 elif schoolKind in ('boys','girls','mixed'):
  gender=schoolKind.title();cond.append('AND lower(gender) LIKE ?');vals.append('%'+gender.lower()+'%')
 elif schoolKind in ('igcse','ib','cambridge','british'):
  if schoolKind=='ib':
   cond.append("AND (lower(curriculum)='ib' OR lower(curriculum) LIKE 'ib %' OR lower(curriculum) LIKE '% ib %' OR lower(curriculum) LIKE '%international baccalaureate%' OR lower(levels) LIKE '%international baccalaureate%' OR lower(description) LIKE '%international baccalaureate%')")
  else:
   curriculum_term={'igcse':'%igcse%','cambridge':'%cambridge%','british':'%british%'}[schoolKind]
   cond.append('(lower(curriculum) LIKE ? OR lower(levels) LIKE ? OR lower(description) LIKE ?)')
   vals.extend([curriculum_term,curriculum_term,curriculum_term])
 labels={'private':'Private schools','public':'Public schools','boarding':'Boarding schools','pre-primary':'Pre-primary and nursery schools','primary':'Primary schools','junior':'Junior schools','secondary':'Secondary schools','senior':'Senior schools','day':'Day schools','boys':'Boys schools','girls':'Girls schools','mixed':'Mixed schools','igcse':'IGCSE schools','ib':'IB schools','cambridge':'Cambridge curriculum schools','british':'British curriculum schools'}
 label=labels[schoolKind]
 curriculum_filter={'igcse':'IGCSE','ib':'IB','cambridge':'Cambridge','british':'British'}.get(schoolKind,'')
 f={'category':'school','q':'','county':'' if national else county,'sub_county':'','constituency':'','ownership':ownership,'level':level,'accommodation':accommodation,'gender':gender,'town':'','curriculum':curriculum_filter,'cluster':''}
 records=active_schools(' '.join(cond),vals)
 canonical=current_site()+'/'+schoolKind+'-schools-in-'+slugify(county)
 area='Kenya' if national else county+' County, Kenya'
 return page('directory',schools=records,filters=f,title=f'{label} in {area}',intro=f'Explore published {label.lower()} in {area}. Compare actual institution profiles and confirm school details with the institution.',counties=COUNTIES,metaTitle=f'{label} in {area} | Kenya Schools',metaDescription=f'Find {label.lower()} in {area}. Explore published school profiles, education levels, locations and contacts.',canonical=canonical,robots='index,follow' if len(records)>=3 else 'noindex,follow')
@app.get('/schools-in-kenya')
def schools_in_kenya():
 results=active_schools("AND category='school'")
 fields={'category':'school','q':'','county':'','sub_county':'','constituency':'','ownership':'','level':'','accommodation':'','gender':'','town':'','curriculum':'','cluster':''}
 with conn() as c:
  county_rows=[dict(x) for x in c.execute("SELECT county,COUNT(*) AS count FROM schools WHERE status='published' AND category='school' AND COALESCE(county,'')<>'' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) GROUP BY county HAVING COUNT(*)>=3 ORDER BY county COLLATE NOCASE",(now(),)).fetchall()]
 links=[{'name':r['county'],'count':r['count'],'href':'/schools-in-'+slugify(r['county'])} for r in county_rows]
 return page('directory',schools=results,filters=fields,title='Schools in Kenya',intro='Discover primary, junior, secondary and senior schools across Kenya. Browse by county, constituency, sub-county, town, school type and C1–C4 cluster where records are available.',counties=COUNTIES,countyDirectoryLinks=links,metaTitle='Schools in Kenya | Primary, Junior, Secondary & Senior Schools | Kenya Schools',metaDescription='Find schools in Kenya by county, constituency, sub-county and town. Explore primary, junior, secondary, boarding, day, public and private school profiles.',canonical=current_site()+'/schools-in-kenya',robots='index,follow' if len(results)>=3 else 'noindex,follow')

@app.get('/schools-in-<county>')
def county_all(county):
 county=next((x for x in COUNTIES if slugify(x)==county),county.replace('-',' ').title()); results=active_schools('AND lower(county)=lower(?) AND category=?',[county,'school']); f={'category':'','q':'','county':county,'sub_county':'','constituency':'','ownership':'','level':'','accommodation':'','gender':'','town':'','curriculum':'','cluster':''}
 return page('directory',schools=results,filters=f,title=f'Schools in {county}, Kenya',intro=f'Explore published primary, junior and secondary school profiles in {county}, Kenya. Filter by ownership, education level, boarding and locality.',counties=COUNTIES,localSeoLinks=_county_local_seo_links(county),metaTitle=f'Schools in {county}, Kenya | Primary, Junior & Secondary | Kenya Schools',metaDescription=f'Find schools in {county} County, Kenya. Browse published primary, junior and secondary school profiles by location, ownership, education level and boarding options.',canonical=current_site()+'/schools-in-'+slugify(county),robots='index,follow' if len(results)>=3 else 'noindex,follow')
def _county_local_seo_links(county_name):
 with conn() as c:
  towns=[dict(r) for r in c.execute("SELECT town AS label,COUNT(*) AS count FROM schools WHERE status='published' AND category='school' AND lower(county)=lower(?) AND COALESCE(town,'')<>'' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) GROUP BY town HAVING COUNT(*)>=3 ORDER BY count DESC,town COLLATE NOCASE LIMIT 30",(county_name,now())).fetchall()]
  constituencies=[dict(r) for r in c.execute("SELECT constituency AS label,COUNT(*) AS count FROM schools WHERE status='published' AND category='school' AND lower(county)=lower(?) AND COALESCE(constituency,'')<>'' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) GROUP BY constituency HAVING COUNT(*)>=3 ORDER BY count DESC,constituency COLLATE NOCASE LIMIT 30",(county_name,now())).fetchall()]
  sub_counties=[dict(r) for r in c.execute("SELECT sub_county AS label,COUNT(*) AS count FROM schools WHERE status='published' AND category='school' AND lower(county)=lower(?) AND COALESCE(sub_county,'')<>'' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) GROUP BY sub_county HAVING COUNT(*)>=3 ORDER BY count DESC,sub_county COLLATE NOCASE LIMIT 30",(county_name,now())).fetchall()]
 county_slug=slugify(county_name)
 return ([{'label':'Schools in '+x['label'],'href':'/schools-in-town/'+county_slug+'/'+slugify(x['label']),'count':x['count']} for x in towns]+
         [{'label':x['label']+' Constituency schools','href':'/schools-in-constituency/'+county_slug+'/'+slugify(x['label']),'count':x['count']} for x in constituencies]+
         [{'label':'Schools in '+x['label']+' sub-county','href':'/schools-in-sub-county/'+county_slug+'/'+slugify(x['label']),'count':x['count']} for x in sub_counties])

@app.get('/schools-in-sub-county/<county_slug>/<subcounty_slug>')
def schools_in_sub_county(county_slug,subcounty_slug):
 county_name=next((x for x in COUNTIES if slugify(x)==county_slug),None)
 if not county_name:abort(404)
 with conn() as c:
  names=[r[0] for r in c.execute("SELECT DISTINCT sub_county FROM schools WHERE status='published' AND category='school' AND lower(county)=lower(?) AND COALESCE(sub_county,'')<>'' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) ORDER BY sub_county COLLATE NOCASE",(county_name,now())).fetchall()]
 subcounty_name=next((x for x in names if slugify(x)==subcounty_slug),None)
 if not subcounty_name:abort(404)
 rows=active_schools("AND category='school' AND lower(county)=lower(?) AND lower(sub_county)=lower(?)",[county_name,subcounty_name])
 fields={'category':'school','q':'','county':county_name,'sub_county':subcounty_name,'constituency':'','ownership':'','level':'','accommodation':'','gender':'','town':'','curriculum':'','cluster':''}
 return page('directory',schools=rows,filters=fields,title=f'Schools in {subcounty_name}, {county_name}',intro=f'Find published school profiles in {subcounty_name} Sub-County, {county_name} County, Kenya. Compare school levels, locations and available contact information.',counties=COUNTIES,metaTitle=f'Schools in {subcounty_name} Sub-County, {county_name} County | Kenya Schools',metaDescription=f'Explore schools in {subcounty_name}, {county_name} County, Kenya. Find available primary, junior and secondary school profiles and locations.',canonical=current_site()+'/schools-in-sub-county/'+county_slug+'/'+subcounty_slug,robots='index,follow' if len(rows)>=3 else 'noindex,follow')

@app.get('/senior-schools-in-kenya')
def senior_schools_in_kenya():
 rows=active_schools("AND category='school' AND (senior_school_cluster IN ('C1','C2','C3','C4') OR lower(levels) LIKE '%senior school%')")
 fields={'category':'school','q':'','county':'','sub_county':'','constituency':'','ownership':'','level':'Senior','accommodation':'','gender':'','town':'','curriculum':'','cluster':''}
 return page('directory',schools=rows,filters=fields,title='Senior Schools in Kenya',intro='Explore published Kenyan senior school profiles. Compare county, C1–C4 cluster where recorded, school type, boarding and campus information. Cluster and pathway information should be checked against current official placement records.',counties=COUNTIES,metaTitle='Senior Schools in Kenya | C1–C4 Directory | Kenya Schools',metaDescription='Find senior schools in Kenya by county and C1, C2, C3 or C4 cluster where published records are available. Compare school profiles and locations.',canonical=current_site()+'/senior-schools-in-kenya',robots='index,follow' if len(rows)>=3 else 'noindex,follow')

@app.get('/grade-10-schools-in-kenya')
def grade_10_schools_in_kenya():
 rows=active_schools("AND category='school' AND (senior_school_cluster IN ('C1','C2','C3','C4') OR lower(levels) LIKE '%grade 10%' OR lower(levels) LIKE '%senior school%')")
 fields={'category':'school','q':'','county':'','sub_county':'','constituency':'','ownership':'','level':'Senior','accommodation':'','gender':'','town':'','curriculum':'','cluster':''}
 return page('directory',schools=rows,filters=fields,title='Grade 10 Senior Schools in Kenya',intro='Find Kenyan schools with senior school information in the published directory. Use county and C1–C4 cluster details where recorded, then confirm current Grade 10 pathways and placement through official Ministry channels.',counties=COUNTIES,metaTitle='Grade 10 Schools in Kenya | Senior School Finder | Kenya Schools',metaDescription='Search Kenyan Grade 10 senior schools by county, school profile and C1–C4 cluster information where available. Confirm placements and pathways through official channels.',canonical=current_site()+'/grade-10-schools-in-kenya',robots='index,follow' if len(rows)>=3 else 'noindex,follow')

@app.get('/<cluster>-senior-schools-in-kenya')
def senior_schools_by_cluster(cluster):
 cluster=cluster.upper()
 if cluster not in ('C1','C2','C3','C4'):abort(404)
 rows=active_schools("AND category='school' AND senior_school_cluster=?",[cluster])
 fields={'category':'school','q':'','county':'','sub_county':'','constituency':'','ownership':'','level':'Senior','accommodation':'','gender':'','town':'','curriculum':'','cluster':cluster}
 return page('directory',schools=rows,filters=fields,title=f'{cluster} Senior Schools in Kenya',intro=f'Browse Kenyan schools with a published {cluster} senior school cluster record. Check the school profile and current official placement information before making a decision.',counties=COUNTIES,metaTitle=f'{cluster} Senior Schools in Kenya | Grade 10 School Directory | Kenya Schools',metaDescription=f'Find {cluster} senior schools in Kenya using published institution records. Explore school profiles and county locations, then verify current placement information.',canonical=current_site()+'/'+cluster.lower()+'-senior-schools-in-kenya',robots='index,follow' if len(rows)>=3 else 'noindex,follow')

@app.get('/<cluster>-senior-schools-in-<county>')
def senior_schools_cluster_county(cluster,county):
 cluster=cluster.upper()
 if cluster not in ('C1','C2','C3','C4'):abort(404)
 county_name=next((x for x in COUNTIES if slugify(x)==county),None)
 if not county_name:abort(404)
 rows=active_schools("AND category='school' AND senior_school_cluster=? AND lower(county)=lower(?)",[cluster,county_name])
 fields={'category':'school','q':'','county':county_name,'sub_county':'','constituency':'','ownership':'','level':'Senior','accommodation':'','gender':'','town':'','curriculum':'','cluster':cluster}
 return page('directory',schools=rows,filters=fields,title=f'{cluster} Senior Schools in {county_name}',intro=f'Explore published {cluster} senior school records in {county_name} County, Kenya. Confirm cluster, current pathways and placement details with official education sources.',counties=COUNTIES,metaTitle=f'{cluster} Senior Schools in {county_name}, Kenya | Kenya Schools',metaDescription=f'Find published {cluster} senior school profiles in {county_name} County, Kenya. Review locations and school details, then verify placement data officially.',canonical=current_site()+'/'+cluster.lower()+'-senior-schools-in-'+slugify(county_name),robots='index,follow' if len(rows)>=3 else 'noindex,follow')

@app.get('/colleges-in-<county>')
def colleges_in_county(county):
 county_name=next((x for x in COUNTIES if slugify(x)==county),None)
 if not county_name:abort(404)
 rows=active_schools("AND category='college' AND lower(county)=lower(?)",[county_name])
 fields={'category':'college','q':'','county':county_name,'sub_county':'','constituency':'','ownership':'','level':'','accommodation':'','gender':'','town':'','curriculum':'','cluster':''}
 return page('directory',schools=rows,filters=fields,title=f'Colleges and TVET institutions in {county_name}',intro=f'Find colleges, technical institutes and TVET institutions listed in {county_name} County, Kenya. Compare available profiles, programmes and published contact details.',counties=COUNTIES,metaTitle=f'Colleges and TVET Institutions in {county_name}, Kenya | Kenya Schools',metaDescription=f'Explore colleges and TVET institutions in {county_name} County, Kenya. Search published institution profiles, programmes and contact information.',canonical=current_site()+'/colleges-in-'+slugify(county_name),robots='index,follow' if len(rows)>=3 else 'noindex,follow')

@app.get('/universities-in-<county>')
def universities_in_county(county):
 county_name=next((x for x in COUNTIES if slugify(x)==county),None)
 if not county_name:abort(404)
 rows=active_schools("AND category='university' AND lower(county)=lower(?)",[county_name])
 fields={'category':'university','q':'','county':county_name,'sub_county':'','constituency':'','ownership':'','level':'','accommodation':'','gender':'','town':'','curriculum':'','cluster':''}
 return page('directory',schools=rows,filters=fields,title=f'Universities in {county_name}',intro=f'Explore university campuses and institutions listed in {county_name} County, Kenya. Check each profile for official programme and admissions links.',counties=COUNTIES,metaTitle=f'Universities in {county_name}, Kenya | Kenya Schools',metaDescription=f'Find university campuses and institutions in {county_name} County, Kenya, with profile information, location and official contacts.',canonical=current_site()+'/universities-in-'+slugify(county_name),robots='index,follow' if len(rows)>=3 else 'noindex,follow')

@app.get('/schools-in-constituency/<county_slug>/<constituency_slug>')
def schools_in_constituency_in_county(county_slug,constituency_slug):
 county_name=next((x for x in COUNTIES if slugify(x)==county_slug),None)
 if not county_name:abort(404)
 with conn() as c:
  names=[r[0] for r in c.execute("SELECT DISTINCT constituency FROM schools WHERE status='published' AND category='school' AND lower(county)=lower(?) AND COALESCE(constituency,'')<>'' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) ORDER BY constituency COLLATE NOCASE",(county_name,now())).fetchall()]
 constituency_name=next((n for n in names if slugify(n)==constituency_slug),None)
 if not constituency_name:abort(404)
 rows=active_schools("AND category='school' AND lower(county)=lower(?) AND lower(constituency)=lower(?)",[county_name,constituency_name])
 fields={'category':'school','q':'','county':county_name,'sub_county':'','constituency':constituency_name,'ownership':'','level':'','accommodation':'','gender':'','town':'','curriculum':'','cluster':''}
 canonical=current_site()+'/schools-in-constituency/'+county_slug+'/'+constituency_slug
 return page('directory',schools=rows,filters=fields,title=f'Schools in {constituency_name}, {county_name}',intro=f'Find school profiles in {constituency_name} Constituency, {county_name} County, Kenya. Compare verified directory details, locations and published institution contacts.',counties=COUNTIES,metaTitle=f'Schools in {constituency_name} Constituency, {county_name} County | Kenya Schools',metaDescription=f'Find schools in {constituency_name} Constituency, {county_name} County, Kenya. Explore available school profiles, education levels and contacts.',canonical=canonical,robots='index,follow' if len(rows)>=3 else 'noindex,follow')

@app.get('/schools-in-town/<county_slug>/<town_slug>')
def schools_in_town_in_county(county_slug,town_slug):
 county_name=next((x for x in COUNTIES if slugify(x)==county_slug),None)
 if not county_name:abort(404)
 with conn() as c:
  names=[r[0] for r in c.execute("SELECT DISTINCT town FROM schools WHERE status='published' AND category='school' AND lower(county)=lower(?) AND COALESCE(town,'')<>'' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) ORDER BY town COLLATE NOCASE",(county_name,now())).fetchall()]
 town_name=next((n for n in names if slugify(n)==town_slug),None)
 if not town_name:abort(404)
 rows=active_schools("AND category='school' AND lower(county)=lower(?) AND lower(town)=lower(?)",[county_name,town_name])
 fields={'category':'school','q':'','county':county_name,'sub_county':'','constituency':'','ownership':'','level':'','accommodation':'','gender':'','town':town_name,'curriculum':'','cluster':''}
 canonical=current_site()+'/schools-in-town/'+county_slug+'/'+town_slug
 return page('directory',schools=rows,filters=fields,title=f'Schools in {town_name}, {county_name}',intro=f'Explore school profiles in {town_name}, {county_name} County, Kenya. Compare available education levels, locations and current contact details.',counties=COUNTIES,metaTitle=f'Schools in {town_name}, {county_name} County | Kenya Schools',metaDescription=f'Find schools in {town_name}, {county_name} County, Kenya. Browse published school profiles, facilities, education levels and contacts.',canonical=canonical,robots='index,follow' if len(rows)>=3 else 'noindex,follow')

@app.get('/schools-in-constituency/<constituency_slug>')
def schools_in_constituency(constituency_slug):
 with conn() as c:
  names=[r[0] for r in c.execute("SELECT DISTINCT constituency FROM schools WHERE status='published' AND COALESCE(constituency,'')<>'' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) ORDER BY constituency COLLATE NOCASE",(now(),)).fetchall()]
 constituency_name=next((n for n in names if slugify(n)==constituency_slug),None)
 if not constituency_name:abort(404)
 rows=active_schools("AND category='school' AND lower(constituency)=lower(?)",[constituency_name])
 county_names=sorted({r.get('county','') for r in rows if r.get('county')})
 county_name=county_names[0] if len(county_names)==1 else ''
 if county_name:return redirect('/schools-in-constituency/'+slugify(county_name)+'/'+constituency_slug,code=301)
 fields={'category':'school','q':'','county':'','sub_county':'','constituency':constituency_name,'ownership':'','level':'','accommodation':'','gender':'','town':'','curriculum':'','cluster':''}
 return page('directory',schools=rows,filters=fields,title=f'Schools in {constituency_name} Constituency',intro=f'Browse school profiles recorded in {constituency_name} Constituency across the counties represented in the directory. Check each profile for its exact location and contact details.',counties=COUNTIES,metaTitle=f'Schools in {constituency_name} Constituency | Kenya Schools',metaDescription=f'Find school profiles recorded in {constituency_name} Constituency. Explore actual school locations, education levels and contacts.',canonical=current_site()+'/schools-in-constituency/'+constituency_slug,robots='noindex,follow')

@app.get('/schools-in-town/<town_slug>')
def schools_in_town(town_slug):
 with conn() as c:
  names=[r[0] for r in c.execute("SELECT DISTINCT town FROM schools WHERE status='published' AND COALESCE(town,'')<>'' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) ORDER BY town COLLATE NOCASE",(now(),)).fetchall()]
 matching=[n for n in names if slugify(n)==town_slug]
 if not matching:abort(404)
 placeholders=','.join('?' for _ in matching)
 rows=active_schools(f"AND category='school' AND lower(town) IN ({placeholders})",[x.lower() for x in matching])
 town_name=matching[0]
 county_names=sorted({r.get('county','') for r in rows if r.get('county')})
 county_name=county_names[0] if len(county_names)==1 else ''
 if county_name:return redirect('/schools-in-town/'+slugify(county_name)+'/'+town_slug,code=301)
 fields={'category':'school','q':'','county':'','sub_county':'','constituency':'','ownership':'','level':'','accommodation':'','gender':'','town':town_name,'curriculum':'','cluster':''}
 return page('directory',schools=rows,filters=fields,title=f'Schools in {town_name}',intro=f'Explore published school profiles in {town_name}, Kenya. Review school levels, locations, photos and the contact details available on each profile.',counties=COUNTIES,metaTitle=f'Schools in {town_name}, Kenya | Kenya Schools',metaDescription=f'Find schools in {town_name}, Kenya. Browse published school profiles, nearby options, education levels, campus photos and contacts.',canonical=current_site()+'/schools-in-town/'+town_slug,robots='noindex,follow')

@app.get('/shule-za-kenya')
def shule_za_kenya():
 results=active_schools("AND category='school'")
 fields={'category':'school','q':'','county':'','sub_county':'','constituency':'','ownership':'','level':'','accommodation':'','gender':'','town':'','curriculum':'','cluster':''}
 return page('directory',schools=results,filters=fields,title='Shule za Kenya',intro='Tafuta shule nchini Kenya kwa jina, kaunti na kiwango cha masomo. Angalia taarifa za shule, eneo na mawasiliano yaliyowasilishwa. Thibitisha ada, udahili na nafasi moja kwa moja na shule.',counties=COUNTIES,metaTitle='Shule za Kenya | Orodha ya Shule Nchini Kenya',metaDescription='Tafuta shule za Kenya kwa kaunti, jina na kiwango cha masomo. Vinjari profaili za shule, maeneo, picha na mawasiliano yaliyowasilishwa.')

@app.get('/shule-za-<county>')
def shule_za_county(county):
 match=next((x for x in COUNTIES if slugify(x)==county),None)
 if not match: abort(404)
 results=active_schools("AND category='school' AND lower(county)=lower(?)",[match])
 fields={'category':'school','q':'','county':match,'sub_county':'','constituency':'','ownership':'','level':'','accommodation':'','gender':'','town':'','curriculum':'','cluster':''}
 return page('directory',schools=results,filters=fields,title=f'Shule katika {match}',intro=f'Tafuta na vinjari shule zilizoorodheshwa katika Kaunti ya {match}, Kenya. Taarifa za ada, udahili na nafasi zinapaswa kuthibitishwa moja kwa moja na shule.',counties=COUNTIES,metaTitle=f'Shule katika {match}, Kenya | Kenya Schools',metaDescription=f'Orodha ya shule katika Kaunti ya {match}, Kenya. Tafuta profaili za shule, maeneo, picha na mawasiliano yaliyowasilishwa.')

@app.get('/map')
def school_map():
 county=safe(request.args.get('county'),80)
 category=safe(request.args.get('category'),30)
 query=safe(request.args.get('q'),120)
 filters=[]; filter_vals=[]
 if county: filters.append('lower(county)=lower(?)'); filter_vals.append(county)
 if category in ('school','college','university'): filters.append('category=?'); filter_vals.append(category)
 if query:
  filters.append('(name LIKE ? OR town LIKE ? OR county LIKE ? OR sub_county LIKE ? OR constituency LIKE ?)')
  filter_vals.extend([f'%{query}%']*5)
 filter_sql=(' AND '+' AND '.join(filters)) if filters else ''
 pin_where='latitude IS NOT NULL AND longitude IS NOT NULL AND latitude BETWEEN -5.0 AND 5.5 AND longitude BETWEEN 33.5 AND 42.5'
 with conn() as c:
  total=c.execute(f"SELECT COUNT(*) FROM schools WHERE status='published' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) AND {pin_where}{filter_sql}",(now(),*filter_vals)).fetchone()[0]
  rows=c.execute(f"SELECT id,name,slug,category,ownership,levels,county,sub_county,constituency,town,latitude,longitude,trust_status FROM schools WHERE status='published' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) AND {pin_where}{filter_sql} ORDER BY name COLLATE NOCASE LIMIT 2500",(now(),*filter_vals)).fetchall()
  county_rows=c.execute(f"SELECT county,COUNT(*) AS count FROM schools WHERE status='published' AND county<>'' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) {filter_sql} GROUP BY county ORDER BY county COLLATE NOCASE",(now(),*filter_vals)).fetchall()
 exact_points=[{'id':r['id'],'kind':'school','name':r['name'],'slug':r['slug'],'category':r['category'],'ownership':r['ownership'],'levels':r['levels'],'county':r['county'],'sub_county':r['sub_county'],'constituency':r['constituency'],'town':r['town'],'lat':r['latitude'],'lon':r['longitude'],'trust':r['trust_status']} for r in rows]
 county_points=[]
 for row in county_rows:
  reference=COUNTY_MAP_REFERENCES.get(row['county'])
  if not reference: continue
  town,lat,lon=reference
  county_slug=slugify(row['county'])
  if category in ('college','university'):
   county_href='/directory/'+category+'?county='+quote_plus(row['county'])
  elif category=='school':
   county_href='/schools-in-'+county_slug
  else:
   county_href='/schools?county='+quote_plus(row['county'])
  county_points.append({'id':'county-'+county_slug,'kind':'county','name':row['county'],'slug':county_slug,'town':town,'href':county_href,'lat':lat,'lon':lon})
 points=county_points+exact_points
 profiles=exact_points[:18]
 robots='noindex,follow' if request.args else 'index,follow'
 map_url=current_site()+'/map'
 schema_items=[]
 for item in county_points[:47]:
  schema_items.append({'@type':'ListItem','position':len(schema_items)+1,'name':item['name']+' County directory','url':current_site()+item['href'].split('?',1)[0]})
 for item in profiles[:100]:
  schema_items.append({'@type':'ListItem','position':len(schema_items)+1,'name':item['name'],'url':current_site()+'/school/'+item['slug']})
 schema={'@context':'https://schema.org','@type':'CollectionPage','name':'Map of Schools in Kenya','url':map_url,'description':'Explore Kenyan school and institution profiles by county, with exact campus pins shown separately from county reference locations.','mainEntity':{'@type':'ItemList','itemListElement':schema_items}}
 return page('map',includeLeaflet=True,mapSchools=points,mapSchoolProfiles=profiles,filters={'county':county,'category':category,'q':query},counties=COUNTIES,metaTitle='Map of Schools in Kenya | School Locations by County',metaDescription='Explore schools across Kenya on an interactive map. See county-level school coverage and separately identified campus locations where exact coordinates have been submitted.',canonical=map_url,robots=robots,structured_data=schema)

@app.get('/school/<slug>/claim')
def school_claim_page(slug):
 with conn() as c: row=c.execute("SELECT id,name,slug,county,town FROM schools WHERE slug=? AND status='published'",(slug,)).fetchone()
 if not row:abort(404)
 return page('claim-school',school=dict(row),sent=request.args.get('sent')=='1',metaTitle='Claim School Profile | Kenya Schools',robots='noindex,nofollow')

@app.post('/school/<slug>/claim')
@limiter.limit('5 per hour')
def school_claim_submit(slug):
 name=safe(request.form.get('contact_name'),120); role=safe(request.form.get('role'),100); phone=safe(request.form.get('phone'),60); email=safe(request.form.get('email'),160)
 message=safe(request.form.get('message'),1500); evidence=safe_url(request.form.get('evidence_url'))
 password=request.form.get('owner_password',''); password_confirm=request.form.get('owner_password_confirm','')
 if not name or not role or not phone:return error_page('Complete your claim request','Enter your name, role at the institution and phone number.')
 if len(password.encode())<10 or len(password.encode())>72 or password!=password_confirm:return error_page('Choose a secure password','Create a password between 10 and 72 bytes and enter it the same way twice.')
 if not email and not message and not evidence:return error_page('Add a way to verify your request','Provide an official email address, a public evidence link or explain how the team can verify your connection to the institution.')
 with conn() as c:
  school=c.execute("SELECT id,name FROM schools WHERE slug=? AND status='published'",(slug,)).fetchone()
  if not school:abort(404)
  duplicate=c.execute("SELECT id FROM school_claim_requests WHERE school_id=? AND phone=? AND status='pending' LIMIT 1",(school['id'],phone)).fetchone()
  if duplicate:return redirect('/school/'+slug+'/claim?sent=1')
  cur=c.execute('INSERT INTO school_claim_requests(school_id,contact_name,role,phone,email,evidence_url,message,created_at) VALUES(?,?,?,?,?,?,?,?)',(school['id'],name,role,phone,email,evidence,message,now()))
  password_hash=bcrypt.hashpw(password.encode(),bcrypt.gensalt()).decode()
  c.execute('INSERT INTO school_claim_passwords(claim_id,password_hash,created_at) VALUES(?,?,?)',(cur.lastrowid,password_hash,now()))
 audit('school_profile_claim_received','school_claim',cur.lastrowid,school['name']+' · '+name)
 return redirect('/school/'+slug+'/claim?sent=1')


def school_owner_required():
 if not session.get('schoolOwnerId') or not session.get('schoolOwnerSchoolId'):
  return redirect('/school-owner/login')
 with conn() as c:
  valid=c.execute('SELECT id FROM school_owner_accounts WHERE id=? AND school_id=? AND active=1',(session['schoolOwnerId'],session['schoolOwnerSchoolId'])).fetchone()
 if not valid:
  session.pop('schoolOwnerId',None); session.pop('schoolOwnerSchoolId',None); session.pop('ownerCsrfToken',None)
  return redirect('/school-owner/login?access=inactive')
 return None

def school_owner_guard():
 r=school_owner_required()
 if r:return r
 supplied=safe(request.form.get('_csrf'),100); expected=safe(session.get('ownerCsrfToken'),100)
 if not supplied or not expected or not hmac.compare_digest(supplied,expected):
  return error_page('Session check failed','Reload your school workspace and try again.',403)
 return None

@app.route('/school-owner/login',methods=['GET','POST'])
@limiter.limit('8 per hour',methods=['POST'])
def school_owner_login():
 if request.method=='GET':
  return page('school-owner-login',error='',inactive=request.args.get('access')=='inactive',metaTitle='School Owner Sign In | Kenya Schools',metaDescription='Sign in to manage your institution profile on Kenya Schools.',robots='noindex,nofollow')
 phone=safe(request.form.get('phone'),60); password=request.form.get('password','')
 digits=normalise_contact(phone)
 with conn() as c:
  rows=c.execute('SELECT * FROM school_owner_accounts WHERE active=1').fetchall()
 candidates=[dict(x) for x in rows if normalise_contact(x['phone'])==digits or (x['email'] and x['email'].lower()==phone.lower())]
 account=next((item for item in candidates if bcrypt.checkpw(password.encode(),item['password_hash'].encode())),None)
 if not account:
  return page('school-owner-login',error='Those sign-in details did not match an approved school owner account.',inactive=False,metaTitle='School Owner Sign In | Kenya Schools',metaDescription='Sign in to manage your institution profile.',robots='noindex,nofollow'),401
 session.clear()
 try: app.session_interface.regenerate(session)
 except Exception: pass
 session['schoolOwnerId']=account['id']; session['schoolOwnerSchoolId']=account['school_id']; session['ownerCsrfToken']=secrets.token_hex(32); session.permanent=True
 with conn() as c:c.execute('UPDATE school_owner_accounts SET last_login_at=? WHERE id=?',(now(),account['id']))
 return redirect('/school-owner')

@app.post('/school-owner/logout')
def school_owner_logout():
 if not session.get('schoolOwnerId'):return redirect('/school-owner/login')
 r=school_owner_guard()
 if r:return r
 session.clear(); return redirect('/school-owner/login')

@app.get('/school-owner')
def school_owner_dashboard():
 r=school_owner_required()
 if r:return r
 with conn() as c:
  school=c.execute("SELECT * FROM schools WHERE id=? AND status='published'",(session['schoolOwnerSchoolId'],)).fetchone()
  if not school:abort(404)
  updates=[dict(x) for x in c.execute('SELECT * FROM school_owner_update_requests WHERE owner_id=? ORDER BY id DESC LIMIT 8',(session['schoolOwnerId'],)).fetchall()]
  notices=[dict(x) for x in c.execute('SELECT * FROM school_intake_notices WHERE owner_id=? ORDER BY id DESC LIMIT 12',(session['schoolOwnerId'],)).fetchall()]
 if not school:abort(404)
 return page('school-owner-dashboard',school=dict(school),updates=updates,notices=notices,ownerCsrfToken=session.get('ownerCsrfToken',''),metaTitle='School Owner Workspace | Kenya Schools',metaDescription='Manage your institution profile and submit admissions updates.',robots='noindex,nofollow')

@app.post('/school-owner/profile')
@limiter.limit('10 per hour')
def school_owner_profile_submit():
 r=school_owner_guard()
 if r:return r
 allowed={'description':2500,'website':500,'email':160,'phone':60,'whatsapp':60,'curriculum':200,'levels':500,'fees_range':180,'fees_source_url':500,'fee_period':20,'student_teacher_ratio':40,'transport_routes':500,'pathways':500,'video_url':500}
 changes={key:(safe_url(request.form.get(key)) if key in ('website','video_url','fees_source_url') else safe(request.form.get(key),limit)) for key,limit in allowed.items()}
 for key in ('fee_period',):
  if changes.get(key) not in ('','term','year','month','course'):return error_page('Invalid fee period','Choose per term, per year, per month or per course.')
 for key in ('fees_min_kes','fees_max_kes'):
  raw=safe(request.form.get(key),20).replace(',','').replace(' ','')
  if key in request.form:
   if raw and (not raw.isdigit() or int(raw)>10000000):return error_page('Invalid fee amount','Enter a valid fee amount in Kenyan shillings, up to KES 10,000,000.')
   changes[key]=int(raw or 0)
 if changes.get('fees_min_kes') and changes.get('fees_max_kes') and changes['fees_min_kes']>changes['fees_max_kes']:
  return error_page('Check the fee range','The minimum fee cannot be higher than the maximum fee.')
 for key in ('website','video_url','fees_source_url'):
  if safe(request.form.get(key),500) and not changes[key]:return error_page('Invalid website link','Enter a complete https:// or http:// address.')
 with conn() as c:
  current_school=c.execute('SELECT * FROM schools WHERE id=?',(session['schoolOwnerSchoolId'],)).fetchone()
 if not current_school:abort(404)
 if (changes.get('fees_min_kes',0) or changes.get('fees_max_kes',0)) and not (changes.get('fee_period') or current_school['fee_period']):
  return error_page('Choose the fee period','Choose whether the fee is per term, year, month or course.')
 changes={key:value for key,value in changes.items() if str(value or '')!=str(current_school[key] or '')}
 image=request.files.get('cover_photo')
 if image and image.filename:
  ext=Path(secure_filename(image.filename)).suffix.lower()
  mime_ext={'image/jpeg':('.jpg','.jpeg'),'image/png':('.png',),'image/webp':('.webp',)}
  if image.mimetype not in mime_ext or ext not in mime_ext.get(image.mimetype,()):return error_page('Unsupported photo','Upload a JPG, PNG or WebP campus photograph.')
  image.seek(0,2); size=image.tell(); image.seek(0)
  if size>8*1024*1024:return error_page('Photo too large','The campus photograph must be 8 MB or smaller.')
  filename='owner-school-'+str(session['schoolOwnerSchoolId'])+'-'+secrets.token_hex(6)+ext
  image.save(UPLOAD/filename); changes['cover_path']='/uploads/'+filename
 if not changes:return error_page('No profile changes','The information is already up to date. Make a change or upload a new photograph before submitting.')
 with conn() as c:
  pending=c.execute("SELECT id FROM school_owner_update_requests WHERE owner_id=? AND status='pending' LIMIT 1",(session['schoolOwnerId'],)).fetchone()
  if pending:return error_page('Update awaiting review','Your previous profile update is still awaiting admin review.')
  c.execute("INSERT INTO school_owner_update_requests(school_id,owner_id,changes_json,status,created_at) VALUES(?,?,?,'pending',?)",(session['schoolOwnerSchoolId'],session['schoolOwnerId'],json.dumps(changes,ensure_ascii=False),now()))
 audit('school_owner_profile_update_submitted','school',session['schoolOwnerSchoolId'],'Owner submitted profile changes for review')
 return redirect('/school-owner?submitted=1')

@app.post('/school-owner/intakes')
@limiter.limit('8 per hour')
def school_owner_intake_submit():
 r=school_owner_guard()
 if r:return r
 title=safe(request.form.get('title'),140); body=safe(request.form.get('body'),1800)
 start=safe(request.form.get('start_date'),20); end=safe(request.form.get('end_date'),20); raw_link=safe(request.form.get('application_url'),500); link=safe_url(raw_link)
 if raw_link and not link:return error_page('Invalid application link','Use a complete https:// or http:// link.')
 if not title or len(body)<20:return error_page('Complete the intake notice','Add a clear title and at least 20 characters of useful admissions information.')
 for date_value in (start,end):
  if date_value:
   try:datetime.strptime(date_value,'%Y-%m-%d')
   except ValueError:return error_page('Invalid intake date','Use a valid calendar date.')
 if start and end and end<start:return error_page('Check the intake dates','The closing date cannot be earlier than the start date.')
 if link and urlparse(link).scheme not in ('http','https'):return error_page('Invalid application link','Use a complete https:// or http:// link.')
 with conn() as c:
  c.execute("INSERT INTO school_intake_notices(school_id,owner_id,title,body,start_date,end_date,application_url,status,created_at) VALUES(?,?,?,?,?,?,?,'pending',?)",(session['schoolOwnerSchoolId'],session['schoolOwnerId'],title,body,start,end,link,now()))
 audit('school_owner_intake_submitted','school',session['schoolOwnerSchoolId'],title)
 return redirect('/school-owner?intake=1')

@app.post('/admin/owner-updates/<int:update_id>/review')
def admin_owner_update_review(update_id):
 r=admin_guard()
 if r:return r
 decision=safe(request.form.get('decision'),20)
 if decision not in ('approved','rejected'):return error_page('Choose a decision','Select approve or reject.',400)
 with conn() as c:
  item=c.execute('SELECT * FROM school_owner_update_requests WHERE id=?',(update_id,)).fetchone()
  if not item:abort(404)
  if item['status']!='pending':return redirect('/admin/claims')
  if decision=='approved':
   changes=json.loads(item['changes_json'] or '{}')
   allowed={'description','website','email','phone','whatsapp','curriculum','levels','fees_range','fees_source_url','fee_period','fees_min_kes','fees_max_kes','student_teacher_ratio','transport_routes','pathways','video_url','cover_path'}
   changes={k:v for k,v in changes.items() if k in allowed}
   if changes:
    if any(k in changes for k in ('fees_range','fees_source_url','fee_period','fees_min_kes','fees_max_kes')):changes['fees_updated_at']=now()
    sets=','.join(f'{k}=?' for k in changes)
    stamp=now()
    c.execute(f'UPDATE schools SET {sets},updated_at=? WHERE id=?',(*changes.values(),stamp,item['school_id']))
    # An approved update from an institution's authorised owner refreshes the
    # confirmation date only when an administrator has designated the profile official.
    c.execute("UPDATE schools SET profile_verified_at=? WHERE id=? AND trust_status='official'",(stamp,item['school_id']))
  c.execute('UPDATE school_owner_update_requests SET status=?,reviewed_at=? WHERE id=?',(decision,now(),update_id))
 audit('school_owner_update_'+decision,'school_owner_update',update_id,'Owner profile update '+decision)
 return redirect('/admin/claims')

@app.post('/admin/intakes/<int:intake_id>/review')
def admin_intake_review(intake_id):
 r=admin_guard()
 if r:return r
 decision=safe(request.form.get('decision'),20)
 if decision not in ('approved','rejected'):return error_page('Choose a decision','Select approve or reject.',400)
 with conn() as c:
  item=c.execute('SELECT * FROM school_intake_notices WHERE id=?',(intake_id,)).fetchone()
  if not item:abort(404)
  c.execute('UPDATE school_intake_notices SET status=?,reviewed_at=? WHERE id=?',(decision,now(),intake_id))
 audit('school_intake_'+decision,'school_intake',intake_id,'School intake notice '+decision)
 return redirect('/admin/claims')

@app.post('/admin/owners/<int:owner_id>/toggle')
def admin_owner_toggle(owner_id):
 r=admin_guard()
 if r:return r
 with conn() as c:
  account=c.execute('SELECT * FROM school_owner_accounts WHERE id=?',(owner_id,)).fetchone()
  if not account:abort(404)
  active=0 if account['active'] else 1
  c.execute('UPDATE school_owner_accounts SET active=? WHERE id=?',(active,owner_id))
 audit('school_owner_access_changed','school_owner',owner_id,'Owner access '+('enabled' if active else 'disabled'))
 return redirect('/admin/claims')

@app.get('/school/<slug>')
def school_profile(slug):
 t=now()
 with conn() as c:
  row=c.execute("SELECT *,CASE WHEN promotion_tier<>'none' AND promotion_expires_at>? THEN promotion_tier ELSE 'none' END AS active_promotion_tier, COALESCE((SELECT ROUND(AVG(r.rating),1) FROM institution_reviews r WHERE r.school_id=schools.id AND r.status='approved'),0) AS average_rating, (SELECT COUNT(*) FROM institution_reviews r WHERE r.school_id=schools.id AND r.status='approved') AS review_count FROM schools WHERE slug=?",(t,slug)).fetchone()
  if not row or row['status']!='published' or (not row['is_seeded'] and row['expires_at'] and row['expires_at']<=t):abort(404)
  c.execute('UPDATE schools SET views=views+1 WHERE id=?',(row['id'],)); school=dict(row)
  if school.get('fees_min_kes') and school.get('fees_max_kes'):school['fee_display']=f"KES {int(school['fees_min_kes']):,}–{int(school['fees_max_kes']):,}"
  elif school.get('fees_min_kes'):school['fee_display']=f"From KES {int(school['fees_min_kes']):,}"
  elif school.get('fees_max_kes'):school['fee_display']=f"Up to KES {int(school['fees_max_kes']):,}"
  elif school.get('fees_range'):school['fee_display']=school['fees_range']
  else:school['fee_display']=''
  public_reviews=[dict(x) for x in c.execute("SELECT reviewer_name,relationship,rating,review_text,created_at FROM institution_reviews WHERE school_id=? AND status='approved' ORDER BY created_at DESC LIMIT 20",(row['id'],)).fetchall()]
  intake_notices=[dict(x) for x in c.execute("SELECT title,body,start_date,end_date,application_url,created_at FROM school_intake_notices WHERE school_id=? AND status='approved' AND (end_date='' OR end_date IS NULL OR end_date>=date('now')) ORDER BY id DESC LIMIT 8",(row['id'],)).fetchall()]
  campuses=[dict(x) for x in c.execute("SELECT id,name,slug,campus_name,town,county,category,trust_status FROM schools WHERE parent_institution_id=? AND status='published' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) ORDER BY COALESCE(NULLIF(campus_name,''),name) COLLATE NOCASE",(row['id'],t)).fetchall()]
  parent_institution=None
  if row['parent_institution_id']:
   parent_row=c.execute('SELECT name,slug,category FROM schools WHERE id=?',(row['parent_institution_id'],)).fetchone()
   parent_institution=dict(parent_row) if parent_row else None
 related=active_schools('AND id<>? AND (county=? OR category=?)',[school['id'],school['county'],school['category']])[:4]
 try:photos=json.loads(school.get('photos_json') or '[]')
 except:photos=[]
 if not photos and school.get('cover_path'):photos=[school['cover_path']]
 ctx=base_context()
 origin=current_site()
 location_text=', '.join(x for x in [school.get('address'),school.get('town'),school.get('county'),'Kenya'] if x)
 has_exact_pin=school.get('latitude') is not None and school.get('longitude') is not None
 map_query=f"{school['latitude']},{school['longitude']}" if has_exact_pin else location_text or school['name']+' Kenya'
 map_search_query=quote_plus(map_query)
 map_embed_url='https://maps.google.com/maps?q='+map_search_query+'&output=embed'
 map_directions_url='https://www.google.com/maps/dir/?api=1&destination='+map_search_query
 photo_paths=[]
 for item in [school.get('cover_path')]+photos:
  if item and item not in photo_paths and not str(item).endswith('/school-hero.webp'):
   photo_paths.append(item)
 photo_urls=[public_image_url(item,origin) for item in photo_paths]
 profile_location=', '.join(x for x in [school.get('town'),school.get('county'),'Kenya'] if x)
 profile_description=safe(school.get('description'),240)
 if not profile_description:
  parts=[school['name']]
  if school.get('ownership'): parts.append(school['ownership'].lower())
  if school.get('levels'): parts.append(school['levels'].lower())
  parts.append('institution in '+(profile_location or 'Kenya'))
  profile_description='Explore '+', '.join(parts)+'. View the location map, campus photographs and available contact information.'
 schema_type='CollegeOrUniversity' if school['category']=='university' else ('EducationalOrganization' if school['category']=='college' else 'School')
 address_schema={'@type':'PostalAddress','addressLocality':school.get('town') or '', 'addressRegion':school.get('county') or '', 'addressCountry':'KE'}
 if school.get('address'): address_schema['streetAddress']=school['address']
 entity={'@id':origin+'/school/'+slug+'#institution','@type':schema_type,'name':school['name'],'url':origin+'/school/'+slug,'description':profile_description,'address':address_schema,'telephone':school.get('phone') or None,'email':school.get('email') or None,'hasMap':map_directions_url}
 if photo_urls: entity['image']=photo_urls
 if has_exact_pin: entity['geo']={'@type':'GeoCoordinates','latitude':school['latitude'],'longitude':school['longitude']}
 if school.get('website') and safe_url(school.get('website')):entity['sameAs']=[safe_url(school.get('website'))]
 webpage_schema={'@type':'WebPage','@id':origin+'/school/'+slug+'#webpage','url':origin+'/school/'+slug,'name':school['name']+' Fees, Admissions & Reviews | Kenya Schools','dateModified':school.get('updated_at') or None,'mainEntity':{'@id':origin+'/school/'+slug+'#institution'}}
 if photo_urls: webpage_schema['primaryImageOfPage']=photo_urls[0]
 structured_profile={'@context':'https://schema.org','@graph':[entity,webpage_schema,{'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Home','item':origin+'/'},{'@type':'ListItem','position':2,'name':'Schools','item':origin+'/schools'},{'@type':'ListItem','position':3,'name':school['name'],'item':origin+'/school/'+slug}]}]}
 ctx.update(metaTitle=f"{school['name']} Fees & Admissions | Kenya Schools",metaDescription=(f"Explore {school['name']} in {profile_location or 'Kenya'}: fees, admissions information, curriculum, campus details, contacts and visitor reviews.")[:160],canonical=origin+'/school/'+slug,school=school,related=related,photos=photos,campuses=campuses,parentInstitution=parent_institution,publicReviews=public_reviews,intakeNotices=intake_notices,enquirySent=request.args.get('enquiry')=='sent',reviewSent=request.args.get('review')=='published',reviewPending=request.args.get('review')=='check',reviewDuplicate=request.args.get('review')=='duplicate',pageImage=photo_urls[0] if photo_urls else '',pageImageAlt=f"{school['name']} campus in {profile_location}",mapEmbedUrl=map_embed_url,mapDirectionsUrl=map_directions_url,hasExactPin=has_exact_pin,schoolWhatsappUrl=school_whatsapp_url(school.get('whatsapp'),school['name']),schoolWhatsappNumber=normalise_whatsapp(school.get('whatsapp')),structured_data=structured_profile)

 return render_template('school.html',**ctx)
@app.post('/school/<slug>/enquiry')
@limiter.limit('8 per hour')
def enquiry(slug):
 with conn() as c:school=c.execute("SELECT id,slug FROM schools WHERE slug=? AND status='published' AND (expires_at='' OR expires_at IS NULL OR expires_at>?)",(slug,now())).fetchone()
 if not school:abort(404)
 if safe(request.form.get('website_url'),160):return redirect('/school/'+slug+'?enquiry=sent')
 name=safe(request.form.get('name'),120); msg=safe(request.form.get('message'),2000)
 if not name or len(msg)<10:return error_page('Please complete the enquiry','Enter your name and a message of at least 10 characters.')
 with conn() as c:
  cur=c.execute('INSERT INTO enquiries(school_id,name,email,phone,message,created_at) VALUES(?,?,?,?,?,?)',(school['id'],name,safe(request.form.get('email'),160),safe(request.form.get('phone'),60),msg,now()))
  token=issue_message_access(c,'enquiry',cur.lastrowid)
 audit('parent_enquiry_received','school',school['id'],name); return redirect('/conversation/'+token)

@app.post('/school/<slug>/suggest-update')
@limiter.limit('4 per hour')
def suggest_school_update(slug):
 with conn() as c:
  school=c.execute("SELECT id,slug,name FROM schools WHERE slug=? AND status='published' AND (expires_at='' OR expires_at IS NULL OR expires_at>?)",(slug,now())).fetchone()
 if not school:abort(404)
 if safe(request.form.get('website_url'),200):return redirect('/school/'+slug+'#profile-update')
 changes={}
 text_fields={'fees_range':180,'curriculum':180,'levels':500,'accommodation':60,'gender':40,'student_teacher_ratio':40,'transport_routes':500,'pathways':500,'phone':60,'whatsapp':60,'email':160,'website':500}
 for key,limit in text_fields.items():
  value=safe(request.form.get(key),limit)
  if value:
   if key in ('website',):
    value=safe_url(value)
    if not value:return error_page('Invalid website link','Enter a complete public institution website URL.')
   changes[key]=value
 fee_period=safe(request.form.get('fee_period'),20)
 if fee_period:
  if fee_period not in ('term','year','month','course'):return error_page('Invalid fee period','Choose per term, per year, per month or per course.')
  changes['fee_period']=fee_period
 for key in ('fees_min_kes','fees_max_kes'):
  raw=safe(request.form.get(key),20).replace(',','').replace(' ','')
  if raw:
   if not raw.isdigit() or int(raw)>10000000:return error_page('Invalid fee amount','Enter a fee amount in KES, up to 10,000,000.')
   changes[key]=int(raw)
 if (changes.get('fees_min_kes') or changes.get('fees_max_kes')) and not changes.get('fee_period'):
  return error_page('Choose the fee period','Choose whether the submitted fee is per term, year, month or course.')
 if changes.get('fees_min_kes') and changes.get('fees_max_kes') and changes['fees_min_kes']>changes['fees_max_kes']:
  return error_page('Check the fee range','The minimum fee cannot be higher than the maximum fee.')
 if not changes:return error_page('No update supplied','Enter at least one correction or new piece of information.')
 submitter=safe(request.form.get('submitter_name'),100); email=safe(request.form.get('submitter_email'),160)
 if email and not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$',email):return error_page('Check your email','Enter a valid email address or leave it blank.')
 if changes.get('email') and not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$',changes['email']):return error_page('Check the institution email','Enter a valid official email address or leave it blank.')
 evidence=safe_url(request.form.get('evidence_url'))
 if safe(request.form.get('evidence_url'),500) and not evidence:return error_page('Invalid source link','Enter a public https:// or http:// source link.')
 source_note=safe(request.form.get('source_note'),600)
 with conn() as c:
  c.execute("INSERT INTO institution_update_suggestions(school_id,submitter_name,submitter_email,changes_json,evidence_url,source_note,status,created_at) VALUES(?,?,?,?,?,?,'pending',?)",(school['id'],submitter,email,json.dumps(changes,ensure_ascii=False),evidence,source_note,now()))
 audit('institution_update_suggested','school',school['id'],'Public profile correction submitted for '+school['name'])
 return redirect('/school/'+slug+'?update=submitted#profile-update')

@app.get('/admin/institution-updates')
def admin_institution_updates():
 r=admin_required()
 if r:return r
 with conn() as c:
  rows=[dict(x) for x in c.execute("SELECT u.*,s.name AS school_name,s.slug AS school_slug,s.county,s.town FROM institution_update_suggestions u JOIN schools s ON s.id=u.school_id ORDER BY CASE u.status WHEN 'pending' THEN 0 ELSE 1 END,u.id DESC LIMIT 200").fetchall()]
 labels={'fees_range':'Fee guidance','fees_min_kes':'Minimum fee (KES)','fees_max_kes':'Maximum fee (KES)','fee_period':'Fee period','curriculum':'Curriculum / programme','levels':'Education levels','accommodation':'Accommodation','gender':'Gender intake','student_teacher_ratio':'Student–teacher ratio','transport_routes':'Transport / bus routes','pathways':'Pathways / subjects','phone':'Phone','whatsapp':'WhatsApp','email':'Email','website':'Website'}
 for item in rows:
  try:changes=json.loads(item.get('changes_json') or '{}')
  except Exception:changes={}
  item['change_items']=[{'label':labels.get(k,k.replace('_',' ').title()),'value':str(v)} for k,v in changes.items() if k in labels]
 ctx=base_context();ctx.update(robots='noindex,nofollow',metaTitle='Institution Information Updates | Kenya Schools',activeAdminPage='institution-updates',suggestedInstitutionUpdates=rows)
 return render_template('admin-institution-updates.html',**ctx)

@app.post('/admin/institution-updates/<int:update_id>/review')
def admin_institution_update_review(update_id):
 r=admin_guard()
 if r:return r
 decision=safe(request.form.get('decision'),20)
 if decision not in ('approved','rejected'):return error_page('Choose a decision','Select approve or reject.',400)
 note=safe(request.form.get('admin_note'),500)
 with conn() as c:
  item=c.execute('SELECT * FROM institution_update_suggestions WHERE id=?',(update_id,)).fetchone()
  if not item:abort(404)
  if item['status']!='pending':return redirect('/admin/institution-updates')
  if decision=='approved':
   try:changes=json.loads(item['changes_json'] or '{}')
   except Exception:changes={}
   allowed={'fees_range','fees_min_kes','fees_max_kes','fee_period','curriculum','levels','accommodation','gender','student_teacher_ratio','transport_routes','pathways','phone','whatsapp','email','website'}
   changes={k:v for k,v in changes.items() if k in allowed}
   # Validate approved values again at the trust boundary.
   for key in ('fees_min_kes','fees_max_kes'):
    if key in changes:
     try:changes[key]=max(0,min(10000000,int(changes[key])))
     except (TypeError,ValueError):changes.pop(key,None)
   if changes.get('fees_min_kes') and changes.get('fees_max_kes') and changes['fees_min_kes']>changes['fees_max_kes']:
    return error_page('Fee range needs review','The submitted minimum fee is higher than its maximum. Reject this suggestion or correct it before approval.')
   for key in ('website',):
    if key in changes:changes[key]=safe_url(changes[key])
   if 'fee_period' in changes and changes['fee_period'] not in ('term','year','month','course'):changes.pop('fee_period',None)
   if any(k in changes for k in ('fees_range','fees_min_kes','fees_max_kes','fee_period')):
    changes['fees_updated_at']=now()
    if item['evidence_url']:changes['fees_source_url']=item['evidence_url']
   if changes:
    sets=','.join(f'{k}=?' for k in changes)
    c.execute(f'UPDATE schools SET {sets},updated_at=? WHERE id=?',(*changes.values(),now(),item['school_id']))
  c.execute('UPDATE institution_update_suggestions SET status=?,admin_note=?,reviewed_at=? WHERE id=?',(decision,note,now(),update_id))
 audit('institution_update_'+decision,'institution_update',update_id,'Public institution update '+decision)
 return redirect('/admin/institution-updates')

@app.post('/school/<slug>/review')
@limiter.limit('3 per hour')
def submit_review(slug):
 with conn() as c:
  school=c.execute("SELECT id,slug FROM schools WHERE slug=? AND status='published' AND (expires_at='' OR expires_at IS NULL OR expires_at>?)",(slug,now())).fetchone()
 if not school:abort(404)
 # A hidden honeypot field catches basic automated spam without collecting extra personal data.
 if safe(request.form.get('website_url'),200):return redirect('/school/'+slug+'#reviews')
 name=safe(request.form.get('reviewer_name'),100)
 relationship=safe(request.form.get('relationship'),40)
 try: rating=int(request.form.get('rating','0'))
 except (TypeError,ValueError): rating=0
 message=safe(request.form.get('review_text'),1200)
 allowed_relationships=('Parent / guardian','Current student','Former student','Staff member','Other')
 if not name or relationship not in allowed_relationships or rating not in (1,2,3,4,5) or len(message)<20:
  return error_page('Please check your review','Enter your name, choose how you know the institution, select a 1–5 rating and write at least 20 characters.')
 status='approved'
 review_time=now()
 looks_spam=bool(re.search(r'(https?://|www\.)',message,re.I)) or len(set(message.lower().split()))<=2
 duplicate=False
 with conn() as c:
  duplicate=bool(c.execute("SELECT id FROM institution_reviews WHERE school_id=? AND lower(trim(reviewer_name))=lower(trim(?)) AND lower(trim(review_text))=lower(trim(?)) AND created_at>=? LIMIT 1",(school['id'],name,message,(datetime.now(timezone.utc)-timedelta(days=90)).isoformat())).fetchone())
  if duplicate:status='duplicate'
  elif looks_spam:status='pending'
  else:
   status='approved'
   c.execute('INSERT INTO institution_reviews(school_id,reviewer_name,relationship,rating,review_text,status,created_at,moderated_at) VALUES(?,?,?,?,?,?,?,?)',(school['id'],name,relationship,rating,message,status,review_time,review_time))
  if not duplicate and status=='pending':
   c.execute('INSERT INTO institution_reviews(school_id,reviewer_name,relationship,rating,review_text,status,created_at) VALUES(?,?,?,?,?,?,?)',(school['id'],name,relationship,rating,message,status,review_time))
 if duplicate:
  audit('duplicate_review_blocked','review',None,f"Repeated review blocked for school {school['id']}")
  return redirect('/school/'+slug+'?review=duplicate#reviews')
 audit('institution_review_submitted','review',None,f"Review submitted for school {school['id']}; status={status}")
 return redirect('/school/'+slug+('?review=check' if status=='pending' else '?review=published')+'#reviews')

@app.get('/r/<code>')
def referral_redirect(code):
 # The public referral programme has been retired; historical referral records remain preserved.
 return redirect('/advertise',code=301)

@app.route('/invite-and-earn',methods=['GET','POST'])
def invite_and_earn():
 return redirect('/',code=301)

@app.get('/invite/dashboard/<token>')
def invite_dashboard(token):
 return redirect('/jobs',code=301)

@app.get('/advertise')
def advertise():
 tier=request.args.get('tier','none')
 tier=tier if tier in ('none','vip','vvip') else 'none'
 try: days=int(request.args.get('days','30'))
 except (TypeError,ValueError): days=30
 days=days if days in PROMOTION_DURATIONS else 30
 return page('advertise',sent=request.args.get('sent')=='1',referralApplied=bool(current_referral_partner()),
  packagePrices=PROMOTION_PRICES,selectedTier=tier,selectedDuration=days,
  submittedPrice=promotion_price(tier,days) if tier!='none' and request.args.get('sent')=='1' else None)
@app.post('/advertise')
@limiter.limit('8 per hour')
def advertise_post():
 if safe(request.form.get('website_confirm'),150):return redirect('/advertise?sent=1')
 name=safe(request.form.get('name'),160)
 owner_name=safe(request.form.get('contact_name'),120); owner_phone=safe(request.form.get('phone'),60); owner_email=safe(request.form.get('account_email'),160)
 if not name:return error_page('School name required','Please enter the institution name and submit again.')
 if not owner_name or not owner_phone:return error_page('Contact details required','Enter the account holder name and phone number so the submission can be linked to a customer record.')
 lat_raw=safe(request.form.get('latitude'),40); lon_raw=safe(request.form.get('longitude'),40)
 latitude=safe_coordinate(lat_raw,-5.0,5.5) if lat_raw else None
 longitude=safe_coordinate(lon_raw,33.5,42.5) if lon_raw else None
 if bool(lat_raw)!=bool(lon_raw) or (lat_raw and latitude is None) or (lon_raw and longitude is None):return error_page('Invalid map coordinates','Enter both a valid latitude and longitude for the campus, or leave both fields blank.')
 slug=slugify(name)+'-'+secrets.token_hex(2)
 photos=[]; files=request.files.getlist('photos')
 if len(files)>6:return error_page('Too many photos','Please upload no more than six photos.')
 for f in files:
  if not f.filename:continue
  ext=Path(secure_filename(f.filename)).suffix.lower()
  allowed_mimes={'image/jpeg':('.jpg','.jpeg'),'image/png':('.png',),'image/webp':('.webp',)}
  if f.mimetype not in allowed_mimes or ext not in allowed_mimes.get(f.mimetype,()):return error_page('Unsupported image','Please upload JPG, PNG or WebP images only.')
  f.seek(0,2); size=f.tell(); f.seek(0)
  if size>8*1024*1024:return error_page('Image too large','Each photo must be 8MB or smaller.')
  fn=f"{slug}-campus-photo-{len(photos)+1}-{secrets.token_hex(3)}{ext}"; f.save(UPLOAD/fn); photos.append('/uploads/'+fn)
 with conn() as c:account_rows=c.execute('SELECT id,phone FROM customer_accounts').fetchall()
 existing_account=next((row for row in account_rows if normalise_contact(row['phone'])==normalise_contact(owner_phone)),None)
 account_id=existing_account['id'] if existing_account else get_or_create_customer(owner_name,owner_phone,owner_email)
 tier=request.form.get('requested_tier','none'); tier=tier if tier in ('none','vip','vvip') else 'none'
 try: duration_days=int(request.form.get('promotion_duration_days','30'))
 except (TypeError,ValueError): duration_days=30
 duration_days=duration_days if duration_days in PROMOTION_DURATIONS else 30
 package_amount=promotion_price(tier,duration_days) if tier!='none' else 0
 t=now()
 vals=[name,slug,safe(request.form.get('category'),30) or 'school',safe(request.form.get('ownership'),40),safe(request.form.get('levels'),150),safe(request.form.get('county'),80),safe(request.form.get('town'),80),safe(request.form.get('accommodation'),40),safe(request.form.get('gender'),40),safe(request.form.get('curriculum'),100),safe(request.form.get('fees_range'),100),safe(request.form.get('address'),250),latitude,longitude,safe(request.form.get('school_phone'),60),safe(request.form.get('whatsapp'),60),safe(request.form.get('email'),160),safe_url(request.form.get('website')),safe(request.form.get('description'),2500),photos[0] if photos else '',json.dumps(photos),safe_url(request.form.get('video_url')),tier,duration_days,t,t,account_id]
 partner=current_referral_partner(); referral_id=None
 # Only a genuinely new customer account can be attributed. Self-referrals are excluded.
 self_referral=bool(partner and (normalise_contact(partner['phone'])==normalise_contact(owner_phone) or (partner['email'] and partner['email'].lower()==owner_email.lower())))
 with conn() as c:
  cur=c.execute("INSERT INTO schools(name,slug,category,ownership,levels,county,town,accommodation,gender,curriculum,fees_range,address,latitude,longitude,phone,whatsapp,email,website,description,cover_path,photos_json,video_url,trust_status,promotion_tier,requested_tier,requested_duration_days,status,source_note,is_seeded,created_at,updated_at,owner_account_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'unverified','none',?,?,'pending','',0,?,?,?)",vals)
  school_id=cur.lastrowid
  prior_same_partner_account=False
  if partner and existing_account:
   prior_same_partner_account=bool(c.execute('SELECT id FROM school_referrals WHERE account_id=? AND referrer_id=? LIMIT 1',(account_id,partner['id'])).fetchone())
  # A contact that was created by this same partner's first referral may submit
  # another distinct institution. Existing accounts from before the programme
  # are not eligible, and a contact can never be attributed to a second partner.
  if partner and (not existing_account or prior_same_partner_account) and not self_referral:
   duplicate=c.execute("SELECT id FROM schools WHERE id<>? AND lower(name)=lower(?) AND lower(county)=lower(?) AND status IN ('published','pending') LIMIT 1",(school_id,name,safe(request.form.get('county'),80))).fetchone()
   if not duplicate:
    # account_id is unique in this anti-abuse table. Link the first institution;
    # further distinct schools from the same referred customer use NULL here.
    prior_account_referral=c.execute('SELECT id FROM school_referrals WHERE account_id=? LIMIT 1',(account_id,)).fetchone()
    referral_account_id=None if prior_account_referral else account_id
    cur_ref=c.execute('INSERT INTO school_referrals(referrer_id,school_id,account_id,referral_code,status,created_at) VALUES(?,?,?,?,?,?)',(partner['id'],school_id,referral_account_id,partner['code'],'registered',now()))
    referral_id=cur_ref.lastrowid
  if tier in ('vip','vvip'):
   package_label=f'{tier.upper()} · {duration_days} days · KES {package_amount:,}'
   c.execute('INSERT INTO payment_records(account_id,school_id,referral_id,purpose,tier,duration_days,amount,status,notes,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',
    (account_id,school_id,referral_id,'Institution promotion',tier,duration_days,str(package_amount),'awaiting_payment',
     f'{package_label}. Confirm the exact payment and M-PESA reference. Promotion activates after payment is confirmed and the institution profile is published.',now()))
 audit('school_submitted','school',school_id,name)
 response=redirect(f'/advertise?sent=1&tier={tier}&days={duration_days}')
 response.delete_cookie('schools_referral',path='/')
 return response
@app.route('/school-portal',methods=['GET','POST'])
def portal():
 # Legacy estimator URLs now lead to the dedicated portal service subdomain.
 return redirect(PORTALS_SCHOOL_PORTALS_URL,code=301)

@app.get('/track-portal/<tracking_code>')
def track_portal(tracking_code):
 key=safe(request.args.get('key'),120)
 if not key:return error_page('Tracking link required','Open the private tracking link sent when the portal request was submitted.',403)
 digest=sha256(key.encode()).hexdigest()
 with conn() as c:
  row=c.execute('SELECT * FROM portal_enquiries WHERE tracking_code=? AND access_token_hash=?',(tracking_code,digest)).fetchone()
  if not row:abort(404)
  updates=[dict(x) for x in c.execute("SELECT * FROM message_thread_replies WHERE message_type='portal' AND message_id=? ORDER BY id ASC",(row['id'],)).fetchall()]
 try: quote=json.loads(row['quote_breakdown_json'] or '{}')
 except Exception: quote={}
 try: reqs=json.loads(row['requirements_json'] or '{}')
 except Exception: reqs={}
 return page('track-portal',portalRequest=dict(row),trackingKey=key,portalQuote=quote,portalRequirements=reqs,portalUpdates=updates,portalStatuses=PORTAL_STATUS,metaTitle='Track Your School Portal | Kenya Schools',robots='noindex,nofollow')

@app.post('/track-portal/<tracking_code>/reply')
@limiter.limit('12 per hour')
def track_portal_reply(tracking_code):
 key=safe(request.form.get('key'),120); text_value=safe(request.form.get('reply_text'),2000)
 if not key or len(text_value)<2:return error_page('Reply not ready','Enter a message before submitting.')
 digest=sha256(key.encode()).hexdigest()
 with conn() as c:
  row=c.execute('SELECT id FROM portal_enquiries WHERE tracking_code=? AND access_token_hash=?',(tracking_code,digest)).fetchone()
  if not row:abort(404)
  c.execute("INSERT INTO message_thread_replies(message_type,message_id,sender_type,reply_text,created_at) VALUES('portal',?,'visitor',?,?)",(row['id'],text_value,now()))
 audit('portal_client_update','portal',row['id'],'Client replied through private tracking page')
 return redirect('/track-portal/'+tracking_code+'?key='+key+'#conversation')

@app.get('/portal-demo')
def portal_demo(): return redirect(PORTALS_SCHOOL_PORTALS_URL,code=301)
@app.get('/campus-living')
def campus():
 # This legacy local marketplace route previously showed an empty-state page.
 # Public Campus Living navigation now consistently opens the dedicated hub.
 return redirect('https://trorinovationstech.co.ke/',code=302)
@app.post('/campus-living')
@limiter.limit('8 per hour')
def campus_post():
 if safe(request.form.get('website_confirm'),150):return redirect('/campus-living?sent=1')
 title=safe(request.form.get('title'),160)
 if not title:return error_page('Listing title required','Please enter a title for the accommodation listing.')
 contact_name=safe(request.form.get('contact_name'),120)
 if not contact_name or not safe(request.form.get('contact'),60):return error_page('Contact details required','Enter the advertiser name and phone number so this listing can be linked to a customer record.')
 account_id=get_or_create_customer(contact_name,request.form.get('contact'),request.form.get('email',''))
 vals=[title,safe(request.form.get('property_type'),80),safe(request.form.get('institution'),160),safe(request.form.get('county'),80),safe(request.form.get('town'),80),safe(request.form.get('price'),80),safe(request.form.get('contact'),80),safe(request.form.get('description'),1500),'pending',now(),account_id]
 with conn() as c:c.execute('INSERT INTO properties(title,property_type,institution,county,town,price,contact,description,status,created_at,owner_account_id) VALUES(?,?,?,?,?,?,?,?,?,?,?)',vals)
 audit('property_submitted','property',None,title); return redirect('/campus-living?sent=1')
# -----------------------------------------------------------------------------
# Global Opportunities — supervised intake and verified information directory
# -----------------------------------------------------------------------------
def global_setting(key, default=''):
 with conn() as c:row=c.execute('SELECT value FROM site_settings WHERE key=?',(key,)).fetchone()
 return row['value'] if row else default

def global_service_flags():
 with conn() as c:
  values={r['key']:r['value'] for r in c.execute("SELECT key,value FROM site_settings WHERE key LIKE 'global_%'")}
 study_on=values.get('global_study_authorized','1')=='1'
 work_on=values.get('global_employment_authorized','1')=='1'
 plans_on=values.get('global_plans_active','1')=='1'
 return {'study_active':study_on,'employment_active':work_on,'plans_active':plans_on}

def public_global_offers(country='', offer_type=''):
 flags=global_service_flags()
 conditions=["status='verified'"]
 params=[]
 if country:
  conditions.append("(lower(country)=lower(?) OR lower(country)='global / multiple destinations')"); params.append(country)
 if offer_type:
  conditions.append('opportunity_type=?'); params.append(offer_type)
 # Public listings respect only the administrator's pathway on/off controls.
 with conn() as c:
  rows=[dict(r) for r in c.execute('SELECT * FROM global_opportunities WHERE '+' AND '.join(conditions)+" AND (deadline='' OR date(deadline)>=date('now')) ORDER BY CASE WHEN deadline<>'' THEN deadline ELSE '9999-12-31' END,created_at DESC LIMIT 120",params).fetchall()]
 filtered=[]
 for row in rows:
  if row['opportunity_type'] in ('study','scholarship') and flags['study_active']:
   filtered.append(row)
  elif row['opportunity_type']=='employment' and flags['employment_active']:
   filtered.append(row)
 return filtered

def global_intake_reference(prefix='GO'):
 return prefix+'-'+datetime.now(timezone.utc).strftime('%y%m')+'-'+secrets.token_hex(3).upper()

def global_audit(action, record_type, record_id=None, detail=''):
 with conn() as c:
  c.execute('INSERT INTO global_service_audit(action,record_type,record_id,detail,created_at) VALUES(?,?,?,?,?)',
            (safe(action,80),safe(record_type,50),record_id,safe(detail,1000),now()))

@app.get('/admin/growth')
def admin_growth():
 r=admin_required()
 if r:return r
 # First-party analytics are sourced only from the local visitor_events and business tables.
 # All calendar periods are interpreted in Kenya time (UTC+3).
 local_today=datetime.now(timezone(timedelta(hours=3))).date()
 preset=request.args.get('range','30d')
 allowed={'today','7d','30d','90d','6m','12m','3y','month','year','all','custom'}
 if preset not in allowed:preset='30d'
 group=request.args.get('group','day')
 if group not in {'day','week','month','quarter','year'}:group='day'
 date_from=request.args.get('date_from','').strip()
 date_to=request.args.get('date_to','').strip()
 try:
  if preset=='custom':
   start_date=datetime.strptime(date_from,'%Y-%m-%d').date()
   end_date=datetime.strptime(date_to,'%Y-%m-%d').date()
   if end_date<start_date or (end_date-start_date).days>3650:raise ValueError()
  elif preset=='today':start_date=end_date=local_today
  elif preset=='7d':end_date=local_today;start_date=end_date-timedelta(days=6)
  elif preset=='30d':end_date=local_today;start_date=end_date-timedelta(days=29)
  elif preset=='90d':end_date=local_today;start_date=end_date-timedelta(days=89)
  elif preset=='6m':end_date=local_today;start_date=end_date-timedelta(days=182)
  elif preset=='12m':end_date=local_today;start_date=end_date-timedelta(days=364)
  elif preset=='3y':end_date=local_today;start_date=end_date-timedelta(days=1095)
  elif preset=='month':end_date=local_today;start_date=local_today.replace(day=1)
  elif preset=='year':end_date=local_today;start_date=local_today.replace(month=1,day=1)
  else:start_date=None;end_date=local_today
 except (TypeError,ValueError):
  preset='30d';end_date=local_today;start_date=end_date-timedelta(days=29)
  date_from=start_date.isoformat();date_to=end_date.isoformat()
 if preset=='custom':
  date_from=start_date.isoformat();date_to=end_date.isoformat()
 else:
  date_from=start_date.isoformat() if start_date else ''
  date_to=end_date.isoformat()
 if start_date:
  visitor_where="date(datetime(created_at,'+3 hours')) BETWEEN ? AND ?"
  visitor_params=(start_date.isoformat(),end_date.isoformat())
 else:
  visitor_where="date(datetime(created_at,'+3 hours'))<=?"
  visitor_params=(end_date.isoformat(),)
 # Keep raw events permanently, but exclude technical PWA, tracking and image endpoints from page-view analytics.
 visitor_where += " AND path NOT IN ('/service-worker.js','/manifest.webmanifest','/offline.html','/llms.txt') AND path NOT LIKE '/ad-qr/%' AND path NOT LIKE '/track-portal/%'"
 visitor_where_v=visitor_where.replace('created_at','v.created_at').replace('path','v.path')
 group_expr={
  'day':"date(datetime(created_at,'+3 hours'))",
  'week':"strftime('%Y-W%W',datetime(created_at,'+3 hours'))",
  'month':"strftime('%Y-%m',datetime(created_at,'+3 hours'))",
  'quarter':"(strftime('%Y',datetime(created_at,'+3 hours')) || '-Q' || CAST(((CAST(strftime('%m',datetime(created_at,'+3 hours')) AS INTEGER)-1)/3)+1 AS INTEGER))",
  'year':"strftime('%Y',datetime(created_at,'+3 hours'))"
 }[group]
 with conn() as c:
  totals=c.execute(f'''WITH ordered AS (
    SELECT visitor_key,created_at,LAG(created_at) OVER(PARTITION BY visitor_key ORDER BY datetime(created_at),id) AS previous_at
    FROM visitor_events WHERE {visitor_where}
   ) SELECT COUNT(*) AS pageviews,COUNT(DISTINCT visitor_key) AS visitors,
    COALESCE(SUM(CASE WHEN previous_at IS NULL OR (julianday(datetime(created_at))-julianday(datetime(previous_at)))>(30.0/1440.0) THEN 1 ELSE 0 END),0) AS sessions
   FROM ordered''',visitor_params).fetchone()
  history=[dict(row) for row in c.execute(f'''WITH ordered AS (
    SELECT visitor_key,created_at,LAG(created_at) OVER(PARTITION BY visitor_key ORDER BY datetime(created_at),id) AS previous_at
    FROM visitor_events WHERE {visitor_where}
   ), periods AS (
    SELECT {group_expr} AS period,visitor_key,created_at,
     CASE WHEN previous_at IS NULL OR (julianday(datetime(created_at))-julianday(datetime(previous_at)))>(30.0/1440.0) THEN 1 ELSE 0 END AS session_start
    FROM ordered
   ) SELECT period,COUNT(DISTINCT visitor_key) AS visitors,COUNT(*) AS pageviews,SUM(session_start) AS sessions
     FROM periods GROUP BY period ORDER BY period''',visitor_params).fetchall()]
  top_pages=[dict(row) for row in c.execute(f'''SELECT path,COUNT(*) AS pageviews,COUNT(DISTINCT visitor_key) AS visitors
    FROM visitor_events WHERE {visitor_where} GROUP BY path ORDER BY pageviews DESC LIMIT 12''',visitor_params).fetchall()]

  # Comparable previous period: immediately preceding window of the same duration.
  previous_totals=None
  comparison_label=''
  if start_date:
   period_days=(end_date-start_date).days+1
   previous_end=start_date-timedelta(days=1)
   previous_start=previous_end-timedelta(days=period_days-1)
   prev_where="date(datetime(created_at,'+3 hours')) BETWEEN ? AND ? AND path NOT IN ('/service-worker.js','/manifest.webmanifest','/offline.html','/llms.txt') AND path NOT LIKE '/ad-qr/%' AND path NOT LIKE '/track-portal/%'"
   prev_params=(previous_start.isoformat(),previous_end.isoformat())
   previous_totals=c.execute(f'''WITH ordered AS (
     SELECT visitor_key,created_at,LAG(created_at) OVER(PARTITION BY visitor_key ORDER BY datetime(created_at),id) AS previous_at
     FROM visitor_events WHERE {prev_where}
    ) SELECT COUNT(*) AS pageviews,COUNT(DISTINCT visitor_key) AS visitors,
     COALESCE(SUM(CASE WHEN previous_at IS NULL OR (julianday(datetime(created_at))-julianday(datetime(previous_at)))>(30.0/1440.0) THEN 1 ELSE 0 END),0) AS sessions
    FROM ordered''',prev_params).fetchone()
   previous_totals=dict(previous_totals);comparison_label=f'{previous_start.isoformat()} to {previous_end.isoformat()}'

  # Top institution profiles combine historic profile counters with consented period traffic.
  institutions=[dict(row) for row in c.execute(f'''SELECT s.id,s.name,s.slug,s.county,s.category,s.views,
      COUNT(v.id) AS period_pageviews,COUNT(DISTINCT v.visitor_key) AS period_visitors,
      (SELECT COUNT(*) FROM enquiries e WHERE e.school_id=s.id AND date(datetime(e.created_at,'+3 hours')) BETWEEN ? AND ?) AS enquiries,
      (SELECT COUNT(*) FROM institution_reviews ir WHERE ir.school_id=s.id AND date(datetime(ir.created_at,'+3 hours')) BETWEEN ? AND ?) AS reviews
    FROM schools s LEFT JOIN visitor_events v ON v.path='/school/'||s.slug AND {visitor_where_v}
    WHERE s.status='published' GROUP BY s.id ORDER BY period_pageviews DESC,s.views DESC LIMIT 80''',
    (start_date.isoformat() if start_date else '0001-01-01',end_date.isoformat(),start_date.isoformat() if start_date else '0001-01-01',end_date.isoformat(),*visitor_params)).fetchall()]
  needs_attention=[dict(row) for row in c.execute("""SELECT id,name,slug,county,views,cover_path,website,description,
    CASE WHEN COALESCE(cover_path,'')='' THEN 'Add a clear campus or institution image'
         WHEN COALESCE(website,'')='' THEN 'Add the official website'
         WHEN COALESCE(description,'')='' THEN 'Complete the profile description'
         ELSE 'Low lifetime profile visits — improve discovery and internal links' END AS improvement
    FROM schools WHERE status='published' AND (COALESCE(views,0)<10 OR COALESCE(cover_path,'')='' OR COALESCE(website,'')='' OR COALESCE(description,'' )='')
    ORDER BY COALESCE(views,0),name COLLATE NOCASE LIMIT 12""").fetchall()]

  # Engagement outcomes are reported from their actual business records, not inferred from page views.
  outcome_start=start_date.isoformat() if start_date else '0001-01-01'
  outcomes={
   'enquiries':c.execute("SELECT COUNT(*) FROM enquiries WHERE date(datetime(created_at,'+3 hours')) BETWEEN ? AND ?",(outcome_start,end_date.isoformat())).fetchone()[0],
   'claims':c.execute("SELECT COUNT(*) FROM school_claim_requests WHERE date(datetime(created_at,'+3 hours')) BETWEEN ? AND ?",(outcome_start,end_date.isoformat())).fetchone()[0],
   'profile_corrections':c.execute("SELECT COUNT(*) FROM school_owner_update_requests WHERE date(datetime(created_at,'+3 hours')) BETWEEN ? AND ?",(outcome_start,end_date.isoformat())).fetchone()[0],
   'institution_suggestions':c.execute("SELECT COUNT(*) FROM institution_suggestions WHERE date(datetime(created_at,'+3 hours')) BETWEEN ? AND ?",(outcome_start,end_date.isoformat())).fetchone()[0],
   'owner_registrations':c.execute("SELECT COUNT(*) FROM school_owner_accounts WHERE date(datetime(created_at,'+3 hours')) BETWEEN ? AND ?",(outcome_start,end_date.isoformat())).fetchone()[0],
   'customer_registrations':c.execute("SELECT COUNT(*) FROM customer_accounts WHERE date(datetime(created_at,'+3 hours')) BETWEEN ? AND ?",(outcome_start,end_date.isoformat())).fetchone()[0],
   'workforce_registrations':c.execute("SELECT COUNT(*) FROM workforce_accounts WHERE date(datetime(created_at,'+3 hours')) BETWEEN ? AND ?",(outcome_start,end_date.isoformat())).fetchone()[0],
   'global_profiles':c.execute("SELECT COUNT(*) FROM global_applicant_intakes WHERE date(datetime(created_at,'+3 hours')) BETWEEN ? AND ?",(outcome_start,end_date.isoformat())).fetchone()[0],
   'global_applications':c.execute("SELECT COUNT(*) FROM global_application_requests WHERE date(datetime(created_at,'+3 hours')) BETWEEN ? AND ?",(outcome_start,end_date.isoformat())).fetchone()[0],
   'workforce_applications':c.execute("SELECT COUNT(*) FROM workforce_applications WHERE date(datetime(created_at,'+3 hours')) BETWEEN ? AND ?",(outcome_start,end_date.isoformat())).fetchone()[0],
   'portal_enquiries':c.execute("SELECT COUNT(*) FROM portal_enquiries WHERE date(datetime(created_at,'+3 hours')) BETWEEN ? AND ?",(outcome_start,end_date.isoformat())).fetchone()[0],
   'comparison_pageviews':c.execute(f"SELECT COUNT(*) FROM visitor_events WHERE {visitor_where} AND (path LIKE '/compare-schools%' OR path LIKE '/compare%')",visitor_params).fetchone()[0],
   'paid_directory_payments':c.execute("SELECT COUNT(*) FROM payment_records WHERE status='paid' AND date(datetime(CASE WHEN COALESCE(paid_at,'')<>'' THEN paid_at ELSE created_at END,'+3 hours')) BETWEEN ? AND ?",(outcome_start,end_date.isoformat())).fetchone()[0],
  }
  revenue_row=c.execute("SELECT COALESCE(SUM(CAST(amount AS REAL)),0) FROM payment_records WHERE status='paid' AND date(datetime(CASE WHEN COALESCE(paid_at,'')<>'' THEN paid_at ELSE created_at END,'+3 hours')) BETWEEN ? AND ?",(outcome_start,end_date.isoformat())).fetchone()
  outcomes['directory_revenue_kes']=round(float(revenue_row[0] or 0))
  acquisition=[dict(row) for row in c.execute("SELECT COALESCE(NULLIF(acquisition_source,''),'not_measured') AS source,COUNT(*) AS applicants FROM global_applicant_intakes WHERE date(datetime(created_at,'+3 hours')) BETWEEN ? AND ? GROUP BY COALESCE(NULLIF(acquisition_source,''),'not_measured') ORDER BY applicants DESC LIMIT 8",(outcome_start,end_date.isoformat())).fetchall()]
  # Referrer and device summaries are based only on available opt-in records.
  referrer_rows=c.execute(f"SELECT referrer,visitor_key,COUNT(*) AS pageviews FROM visitor_events WHERE {visitor_where} GROUP BY referrer,visitor_key ORDER BY pageviews DESC LIMIT 20000",visitor_params).fetchall()
  device_rows=c.execute(f"SELECT user_agent,visitor_key FROM visitor_events WHERE {visitor_where} GROUP BY visitor_key ORDER BY MAX(id) DESC LIMIT 2000",visitor_params).fetchall()

 # Collapse referrer URLs to hostnames. This is directional only; it is not a full attribution model.
 source_map={}
 for row in referrer_rows:
  ref=(row['referrer'] or '').strip()
  host=(urlparse(ref).hostname or '').lower() if ref else ''
  key=host.replace('www.','',1) if host else 'Direct / no referrer'
  bucket=source_map.setdefault(key,{'source':key,'pageviews':0,'visitor_keys':set()})
  bucket['pageviews']+=int(row['pageviews'] or 0)
  if row['visitor_key']:bucket['visitor_keys'].add(row['visitor_key'])
 sources=sorted([{'source':item['source'],'pageviews':item['pageviews'],'visitors':len(item['visitor_keys'])} for item in source_map.values()],key=lambda row:row['pageviews'],reverse=True)[:10]
 devices={'Mobile':0,'Desktop':0,'Tablet':0,'Other':0}
 for row in device_rows:
  ua=(row['user_agent'] or '').lower()
  if any(token in ua for token in ('ipad','tablet')):devices['Tablet']+=1
  elif any(token in ua for token in ('mobile','android','iphone')):devices['Mobile']+=1
  elif any(token in ua for token in ('windows','macintosh','linux','x11')):devices['Desktop']+=1
  else:devices['Other']+=1
 period_label=(f'{start_date.isoformat()} to {end_date.isoformat()}' if start_date else f'All recorded history through {end_date.isoformat()}')
 ctx=base_context();ctx.update(robots='noindex,nofollow',metaTitle='Growth & Audience | Kenya Schools',activeAdminPage='growth',
  growthRange=preset,growthGroup=group,growthStart=date_from,growthEnd=date_to,growthPeriodLabel=period_label,
  growthTotals=dict(totals),growthPrevious=previous_totals,growthComparisonLabel=comparison_label,
  growthHistory=history,growthTopPages=top_pages,growthInstitutions=institutions,growthNeedsAttention=needs_attention,
  growthOutcomes=outcomes,growthSources=sources,growthDevices=devices,growthAcquisition=acquisition,
  growthGroupLabel={'day':'Daily','week':'Weekly','month':'Monthly','quarter':'Quarterly','year':'Yearly'}[group])
 return render_template('admin-growth.html',**ctx)

@app.get('/admin/search')
def admin_global_search():
 r=admin_required()
 if r:return r
 query=safe(request.args.get('q'),120).strip()
 results={'institutions':[],'enquiries':[],'messages':[],'opportunities':[],'jobs':[]}
 if len(query)>=2:
  like='%'+query.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%'
  with conn() as c:
   results['institutions']=[dict(row) for row in c.execute("SELECT id,name,slug,county,status,category FROM schools WHERE name LIKE ? ESCAPE '\\' OR slug LIKE ? ESCAPE '\\' OR county LIKE ? ESCAPE '\\' ORDER BY CASE status WHEN 'published' THEN 0 ELSE 1 END,name COLLATE NOCASE LIMIT 15",(like,like,like)).fetchall()]
   results['enquiries']=[dict(row) for row in c.execute("SELECT e.id,e.name,e.email,e.message,e.created_at,s.name AS school_name FROM enquiries e LEFT JOIN schools s ON s.id=e.school_id WHERE e.name LIKE ? ESCAPE '\\' OR e.email LIKE ? ESCAPE '\\' OR e.message LIKE ? ESCAPE '\\' ORDER BY e.id DESC LIMIT 12",(like,like,like)).fetchall()]
   results['messages']=[dict(row) for row in c.execute("SELECT id,name,email,subject,message,created_at FROM contact_messages WHERE name LIKE ? ESCAPE '\\' OR email LIKE ? ESCAPE '\\' OR subject LIKE ? ESCAPE '\\' OR message LIKE ? ESCAPE '\\' ORDER BY id DESC LIMIT 12",(like,like,like,like)).fetchall()]
   results['opportunities']=[dict(row) for row in c.execute("SELECT id,title,country,status,opportunity_type FROM global_opportunities WHERE title LIKE ? ESCAPE '\\' OR country LIKE ? ESCAPE '\\' ORDER BY id DESC LIMIT 10",(like,like)).fetchall()]
   results['jobs']=[dict(row) for row in c.execute("SELECT id,title,county||' · '||town AS location,status FROM workforce_jobs WHERE title LIKE ? ESCAPE '\\' OR county LIKE ? ESCAPE '\\' OR town LIKE ? ESCAPE '\\' ORDER BY id DESC LIMIT 10",(like,like,like)).fetchall()]
 result_count=sum(len(items) for items in results.values())
 ctx=base_context();ctx.update(robots='noindex,nofollow',metaTitle='Admin Search | Kenya Schools',activeAdminPage='global-search',globalSearchQuery=query,globalSearchResults=results,globalSearchCount=result_count)
 return render_template('admin-global-search.html',**ctx)

@app.get('/admin/search-performance')
def admin_search_performance():
 r=admin_required()
 if r:return r
 # Legacy external Search Console reports are retired. Search and visitor
 # reporting now uses the site's own first-party records and sitemap outputs.
 return redirect('/admin/growth?source=first-party')

@app.post('/admin/search-performance/refresh')
def admin_search_performance_refresh():
 r=admin_guard()
 if r:return r
 return redirect('/admin/growth?source=first-party')

@app.post('/admin/search-performance/inspect')
def admin_search_performance_inspect():
 r=admin_guard()
 if r:return r
 return redirect('/admin/growth?source=first-party')

@app.get('/admin/leadership-scorecard')
def admin_leadership_scorecard():
 r=admin_required()
 if r:return r
 since=(datetime.now(timezone.utc)-timedelta(days=30)).isoformat()
 with conn() as c:
  school=c.execute("""SELECT COUNT(*) AS published,
    COUNT(DISTINCT NULLIF(TRIM(county),'')) AS counties,
    SUM(CASE WHEN TRIM(COALESCE(county,''))<>'' AND
      (TRIM(COALESCE(town,''))<>'' OR TRIM(COALESCE(address,''))<>'') AND
      (TRIM(COALESCE(phone,''))<>'' OR TRIM(COALESCE(whatsapp,''))<>'' OR TRIM(COALESCE(email,''))<>'' OR TRIM(COALESCE(website,''))<>'') AND
      LENGTH(TRIM(COALESCE(description,'')))>=40 THEN 1 ELSE 0 END) AS complete_profiles,
    SUM(CASE WHEN LOWER(TRIM(COALESCE(trust_status,'')))='recognised' THEN 1 ELSE 0 END) AS recognised_profiles,
    SUM(CASE WHEN LOWER(TRIM(COALESCE(trust_status,'')))='official' THEN 1 ELSE 0 END) AS official_profiles,
    SUM(CASE WHEN TRIM(COALESCE(fees_range,''))<>'' OR COALESCE(fees_min_kes,0)>0 OR COALESCE(fees_max_kes,0)>0 THEN 1 ELSE 0 END) AS fee_profiles,
    SUM(CASE WHEN TRIM(COALESCE(fees_updated_at,''))<>'' THEN 1 ELSE 0 END) AS dated_fee_profiles,
    SUM(CASE WHEN TRIM(COALESCE(profile_verified_at,''))<>'' THEN 1 ELSE 0 END) AS timestamped_profiles
    FROM schools WHERE status='published'""").fetchone()
  categories=[dict(x) for x in c.execute("SELECT category,COUNT(*) AS count FROM schools WHERE status='published' GROUP BY category ORDER BY count DESC").fetchall()]
  clusters=[dict(x) for x in c.execute("SELECT UPPER(TRIM(senior_school_cluster)) AS cluster,COUNT(*) AS count FROM schools WHERE status='published' AND TRIM(COALESCE(senior_school_cluster,''))<>'' GROUP BY UPPER(TRIM(senior_school_cluster)) ORDER BY cluster").fetchall()]
  reviews=c.execute("SELECT COUNT(*) AS count,ROUND(AVG(rating),2) AS average FROM institution_reviews WHERE status='approved'").fetchone()
  pending_updates=c.execute("SELECT COUNT(*) FROM institution_update_suggestions WHERE status='pending'").fetchone()[0]
  owner_profiles=c.execute("SELECT COUNT(*) FROM school_owner_accounts WHERE active=1").fetchone()[0]
  # 30-day engagement uses the site's existing pseudonymous, consent-aware analytics.
  visits=c.execute("""SELECT COUNT(*) AS pageviews,COUNT(DISTINCT visitor_key) AS browsers,
      SUM(CASE WHEN path LIKE '/compare%' THEN 1 ELSE 0 END) AS compare_pageviews
      FROM visitor_events WHERE datetime(created_at)>=datetime(?)""",(since,)).fetchone()
  repeat_browsers=c.execute("SELECT COUNT(*) FROM (SELECT visitor_key FROM visitor_events WHERE datetime(created_at)>=datetime(?) GROUP BY visitor_key HAVING COUNT(*)>1)",(since,)).fetchone()[0]
  def count_recent(table, extra='1=1'):
   return c.execute(f"SELECT COUNT(*) FROM {table} WHERE datetime(created_at)>=datetime(?) AND {extra}",(since,)).fetchone()[0]
  school_enquiries=count_recent('enquiries',"COALESCE(deleted_at,'')=''")
  portal_enquiries=count_recent('portal_enquiries',"COALESCE(deleted_at,'')=''")
  contact_messages=count_recent('contact_messages',"COALESCE(deleted_at,'')=''")
  global_applicants=count_recent('global_applicant_intakes')
  global_applications=count_recent('global_application_requests')
  authority_rows=[dict(x) for x in c.execute("SELECT * FROM leadership_authority_references ORDER BY CASE status WHEN 'pending' THEN 0 WHEN 'verified' THEN 1 ELSE 2 END,added_at DESC LIMIT 100").fetchall()]
  authority_stats=c.execute("""SELECT COUNT(*) AS total,
    SUM(CASE WHEN status='verified' THEN 1 ELSE 0 END) AS verified,
    SUM(CASE WHEN status='pending' THEN 1 ELSE 0 END) AS pending,
    COUNT(DISTINCT CASE WHEN status='verified' THEN LOWER(TRIM(organisation_name)) END) AS verified_organisations
    FROM leadership_authority_references""").fetchone()
  county_values={str(x['county']).strip().casefold() for x in c.execute("SELECT DISTINCT county FROM schools WHERE status='published' AND TRIM(COALESCE(county,''))<>''").fetchall()}
 # Use the canonical county list; do not infer missing records from county population totals.
 missing_counties=[county for county in COUNTIES if county.strip().casefold() not in county_values]
 school_dict=dict(school)
 published=max(0,int(school_dict.get('published') or 0))
 complete=max(0,int(school_dict.get('complete_profiles') or 0))
 school_dict['complete_percent']=round(complete*100/published,1) if published else 0
 school_dict['county_target']=47
 school_dict['county_percent']=round(min(47,int(school_dict.get('counties') or 0))*100/47,1)
 ctx=base_context();ctx.update(robots='noindex,nofollow',metaTitle='Leadership Scorecard | Kenya Schools',activeAdminPage='leadership-scorecard',
  leadershipSchools=school_dict,leadershipCategories=categories,leadershipClusters=clusters,leadershipMissingCounties=missing_counties,
  leadershipApprovedReviews=dict(reviews),leadershipPendingUpdates=pending_updates,leadershipClaimedProfiles=owner_profiles,
  leadershipVisits=dict(visits),leadershipRepeatBrowsers=repeat_browsers,leadershipSchoolEnquiries=school_enquiries,
  leadershipPortalEnquiries=portal_enquiries,leadershipContactMessages=contact_messages,leadershipGlobalApplicants=global_applicants,
  leadershipGlobalApplications=global_applications,leadershipSince=since[:10],
  leadershipAuthorityRows=authority_rows,leadershipAuthorityStats=dict(authority_stats),
  leadershipAuthorityTypes=[('school','School'),('university','University'),('education_organisation','Education organisation'),('publisher','Publisher'),('other','Other')],
  leadershipReferenceTypes=[('website_link','Website link'),('citation','Citation in a report or article'),('partnership','Partnership'),('media_mention','Media mention'),('event_or_membership','Event or membership reference'),('other','Other')])
 return render_template('admin-leadership-scorecard.html',**ctx)

@app.post('/admin/leadership-scorecard/authority')
def admin_leadership_authority_add():
 r=admin_guard()
 if r:return r
 organisation=safe(request.form.get('organisation_name'),180)
 organisation_type=safe(request.form.get('organisation_type'),40)
 reference_type=safe(request.form.get('reference_type'),40)
 title=safe(request.form.get('reference_title'),220)
 raw_url=safe(request.form.get('reference_url'),500)
 url=safe_url(raw_url)
 note=safe(request.form.get('evidence_note'),800)
 if not organisation or not title or not url:
  return error_page('Complete the reference details','Enter the organisation, reference title and public evidence URL.')
 if organisation_type not in ('school','university','education_organisation','publisher','other'):
  return error_page('Choose an organisation type','Select a valid organisation type.')
 if reference_type not in ('website_link','citation','partnership','media_mention','event_or_membership','other'):
  return error_page('Choose a reference type','Select a valid reference type.')
 external_host=(urlparse(url).hostname or '').lower().strip('.')
 own_host=(urlparse(current_site()).hostname or '').lower().strip('.')
 if not external_host or external_host==own_host or external_host.endswith('.'+own_host):
  return error_page('Use an external evidence page','Add a public page hosted outside Kenya Schools that demonstrates the reference.')
 try:
  with conn() as c:
   cur=c.execute("INSERT INTO leadership_authority_references(organisation_name,organisation_type,reference_type,reference_title,reference_url,evidence_note,status,added_at) VALUES(?,?,?,?,?,?,'pending',?)",(organisation,organisation_type,reference_type,title,url,note,now()))
   reference_id=cur.lastrowid
  audit('leadership_authority_reference_added','authority_reference',reference_id,'Added evidence from '+organisation)
 except sqlite3.IntegrityError:
  return error_page('Reference already recorded','That external URL has already been added to the authority evidence register.')
 return redirect('/admin/leadership-scorecard?authority=added#authority')

@app.post('/admin/leadership-scorecard/authority/<int:reference_id>')
def admin_leadership_authority_review(reference_id):
 r=admin_guard()
 if r:return r
 decision=safe(request.form.get('decision'),20)
 if decision not in ('verified','rejected'):
  return error_page('Choose a valid decision','Select verify or reject for this reference.')
 note=safe(request.form.get('admin_note'),600)
 with conn() as c:
  item=c.execute('SELECT * FROM leadership_authority_references WHERE id=?',(reference_id,)).fetchone()
  if not item:abort(404)
  verified_at=now() if decision=='verified' else ''
  c.execute('UPDATE leadership_authority_references SET status=?,admin_note=?,verified_at=? WHERE id=?',(decision,note,verified_at,reference_id))
 audit('leadership_authority_reference_'+decision,'authority_reference',reference_id,'External reference '+decision+' for '+item['organisation_name'])
 return redirect('/admin/leadership-scorecard#authority')

@app.get('/study-abroad-for-kenyans')
def study_abroad_for_kenyans():
 return _study_abroad_guide('study-abroad-for-kenyans')

@app.get('/scholarships-for-kenyan-students')
def scholarships_for_kenyan_students():
 return _study_abroad_guide('scholarships-for-kenyan-students')

@app.get('/study-abroad-courses')
def study_abroad_courses():
 return _study_abroad_guide('study-abroad-courses')

@app.get('/study-abroad-universities')
def study_abroad_universities():
 return _study_abroad_guide('study-abroad-universities')

@app.get('/international-opportunities-for-kenyans')
def international_opportunities_for_kenyans():
 return _study_abroad_guide('international-opportunities-for-kenyans')

@app.get('/overseas-jobs-for-kenyans')
def overseas_jobs_for_kenyans():
 return _study_abroad_guide('overseas-jobs-for-kenyans')

def _study_abroad_guide(slug):
 guide=GLOBAL_GUIDES[slug]
 destinations=[dict(d) for d in GLOBAL_DESTINATIONS if d['slug']!='global-multiple-destinations']
 resources=[]
 if slug=='overseas-jobs-for-kenyans':
  resources=[dict(x,country='Multiple destinations') for x in GLOBAL_EMPLOYMENT_RESOURCES]
 else:
  for d in destinations:
   resources.extend([dict(x, country=d['name'], country_slug=d['slug']) for x in GLOBAL_COUNTRY_RESOURCES.get(d['slug'],[])])
 if slug=='scholarships-for-kenyan-students':
  resources=[x for x in resources if any(word in (x['name']+' '+x['kind']).lower() for word in ('scholarship','funding','award'))]
 elif slug=='study-abroad-courses':
  resources=[x for x in resources if any(word in (x['name']+' '+x['kind']).lower() for word in ('programme','program','course','study portal'))]
 elif slug=='study-abroad-universities':
  resources=[x for x in resources if any(word in (x['name']+' '+x['kind']).lower() for word in ('university','official study portal','programme search','study portal','education authority'))]
 offer_type='scholarship' if slug=='scholarships-for-kenyan-students' else ('employment' if slug=='overseas-jobs-for-kenyans' else ('study' if slug in ('study-abroad-courses','study-abroad-universities') else ''))
 guide_offers=public_global_offers(offer_type=offer_type)[:8] if offer_type else public_global_offers()[:8]
 return page('study-abroad-guide',guide=guide,guideSlug=slug,destinations=destinations,resources=resources,guideOffers=guide_offers,canonical=current_site()+'/'+slug,robots='index,follow')

@app.get('/opportunities-abroad/map')
def global_destination_map():
 points=[{'name':d['name'],'slug':d['slug'],'lat':d['lat'],'lon':d['lon'],'group':d['group']} for d in GLOBAL_DESTINATIONS if 'lat' in d and 'lon' in d]
 resources={d['slug']:GLOBAL_COUNTRY_RESOURCES.get(d['slug'],[]) for d in GLOBAL_DESTINATIONS}
 return page('global-world-map',destinations=GLOBAL_DESTINATIONS,mapPoints=points,countryResources=resources,includeLeaflet=True,
  canonical=current_site()+'/opportunities-abroad/map',robots='index,follow',
  metaTitle='Study Abroad Destinations Map | Countries for Kenyan Students | Kenya Schools',
  metaDescription='Explore study abroad destinations for Kenyan students on an interactive world map. Open country guides, official education portals and scholarship resources.')

@app.get('/opportunities-abroad')
def global_opportunities_home():
 flags=global_service_flags()
 offers=public_global_offers()[:6]
 with conn() as c:
  counts={
   'applicants':c.execute('SELECT COUNT(*) FROM global_applicant_intakes').fetchone()[0],
   'providers':c.execute("SELECT COUNT(*) FROM global_provider_requests WHERE status='approved'").fetchone()[0],
   'offers':len(offers),
  }
 return page('opportunities-abroad',destinations=GLOBAL_DESTINATIONS,plans=global_plan_catalog(),
             offers=offers,flags=flags,counts=counts,
             canonical=current_site()+'/opportunities-abroad',robots='index,follow')

@app.get('/opportunities-abroad/<country_slug>')
def global_country_page(country_slug):
 destination=GLOBAL_DESTINATION_BY_SLUG.get(country_slug)
 if not destination: abort(404)
 offers=public_global_offers(country=destination['name'])
 return page('global-country',destination=destination,offers=offers,flags=global_service_flags(),countryResources=GLOBAL_COUNTRY_RESOURCES.get(country_slug,[]),
             destinations=GLOBAL_DESTINATIONS,canonical=current_site()+'/opportunities-abroad/'+country_slug,
             robots='index,follow')

@app.get('/opportunities-abroad/listings')
def global_opportunity_listings():
 offer_type=safe(request.args.get('type'),20)
 if offer_type not in ('','study','scholarship','employment'): offer_type=''
 country=safe(request.args.get('country'),80)
 offers=public_global_offers(country=country,offer_type=offer_type)
 return page('global-listings',offers=offers,destinations=GLOBAL_DESTINATIONS,
             selectedCountry=country,selectedType=offer_type,flags=global_service_flags(),
             canonical=current_site()+'/opportunities-abroad/listings',robots='index,follow')

@app.get('/opportunities-abroad/type/<offer_type>')
def seo_abroad_type(offer_type):
 type_map={'scholarships':('scholarship','Scholarships for Kenyan Students','Explore verified scholarship and funding opportunities relevant to Kenyan students. Review eligibility, official provider details and deadlines before applying.'),'study':('study','Study Abroad Opportunities for Kenyans','Explore reviewed overseas study opportunities, courses and institutions for Kenyan applicants.'),'overseas-jobs':('employment','Overseas Jobs for Kenyans','Explore verified overseas employment opportunities that are open to Kenyan applicants. Check eligibility, employer details and official requirements.')}
 config=type_map.get(offer_type)
 if not config:abort(404)
 kind,title,description=config
 offers=public_global_offers(offer_type=kind)
 items=[{**offer,'title':offer['title'],'url':current_site()+'/global-opportunity/'+str(offer['id']),'summary':offer.get('country','')+' · '+offer.get('institution_or_employer','')} for offer in offers]
 return render_workforce_seo_collection(kind='opportunities',title=title,description=description,canonical=current_site()+'/opportunities-abroad/type/'+offer_type,items=items,keywords=[title.lower(),'verified '+title.lower(),'international opportunities for Kenyans'],related=[('All opportunities abroad','/opportunities-abroad'),('Explore destinations','/opportunities-abroad/map')])

@app.get('/global-opportunity/<int:offer_id>')
def global_opportunity_detail(offer_id):
 offers=public_global_offers()
 offer=next((row for row in offers if int(row['id'])==offer_id),None)
 if not offer: abort(404)
 return page('global-offer',offer=offer,flags=global_service_flags(),
             canonical=current_site()+'/global-opportunity/'+str(offer_id),robots='index,follow')

@app.get('/opportunities-abroad/apply')
def global_applicant_form():
 pathway=safe(request.args.get('pathway'),30)
 if pathway not in GLOBAL_PATHWAYS:pathway='study'
 return page('global-apply',destinations=GLOBAL_DESTINATIONS,plans=global_plan_catalog(),
             selectedPathway=pathway,flags=global_service_flags(),
             metaTitle='Register Interest in Global Opportunities | Kenya Schools',
             metaDescription='Share your study, scholarship or overseas-work interests with the Kenya Schools Global Opportunities team.',
             canonical=current_site()+'/opportunities-abroad/apply',robots='noindex,nofollow')

@app.post('/opportunities-abroad/apply')
@limiter.limit('5 per hour')
def global_applicant_submit():
 if safe(request.form.get('company_website'),180):return redirect('/opportunities-abroad/thanks')
 full_name=safe(request.form.get('full_name'),120); email=safe(request.form.get('email'),160).lower()
 phone=safe(request.form.get('phone'),40); pathway=safe(request.form.get('pathway'),30)
 qualification=safe(request.form.get('highest_qualification'),100); grade=safe(request.form.get('grade_or_result'),100); budget=safe(request.form.get('budget_range'),100); subject=safe(request.form.get('qualification_subject'),120)
 try: budget_comfort=max(0,min(100000000,int(request.form.get('budget_comfort_kes') or 0)))
 except (TypeError,ValueError): budget_comfort=0
 try: budget_max=max(0,min(100000000,int(request.form.get('budget_max_kes') or 0)))
 except (TypeError,ValueError): budget_max=0
 budget_basis=safe(request.form.get('budget_basis'),30) or 'annual'
 target=safe(request.form.get('target_course_or_role'),160); experience=safe(request.form.get('experience_level'),80)
 english=safe(request.form.get('english_level'),80); funding=safe(request.form.get('funding_need'),80)
 start=safe(request.form.get('preferred_start'),40); plan=safe(request.form.get('plan_interest'),20)
 chosen=[x for x in request.form.getlist('preferred_countries') if x in {d['name'] for d in GLOBAL_DESTINATIONS}]
 consent=request.form.get('consent')=='1'; password=request.form.get('account_password') or ''
 confirm=request.form.get('account_password_confirm') or ''; question=safe(request.form.get('security_question'),180)
 answer=safe(request.form.get('security_answer'),180).casefold()
 valid_questions={'What was the name of your first school?','What was the name of your first teacher?','What was the first town you lived in?','What was the name of your childhood best friend?','What was your first memorable nickname?'}
 if pathway not in GLOBAL_PATHWAYS:return error_page('Choose a pathway','Select study, scholarships or overseas work before submitting.')
 if not full_name or not email or '@' not in email or not phone or len(phone)<7:return error_page('Check your contact details','Enter your name, a valid email address and a phone number.')
 if budget_basis not in ('annual','full_programme','semester'):return error_page('Check your budget period','Choose whether your budget is per year, per semester or for the full programme.')
 if budget_comfort and budget_max and budget_max < budget_comfort:return error_page('Check your budget limits','Your maximum budget must be equal to or higher than your comfortable budget.')
 if not chosen:return error_page('Choose a destination','Select at least one country that interests you.')
 if not consent:return error_page('Consent is required','Please agree to the privacy and contact statement before submitting.')
 if len(password)<12 or password!=confirm:return error_page('Create a stronger password','Use at least 12 characters and enter the same password twice.')
 if question not in valid_questions or len(answer)<4:return error_page('Set your recovery question','Choose a security question and give an answer of at least four characters. Keep it memorable but hard to guess.')
 if pathway in ('study','scholarship'):
  if plan not in GLOBAL_PLANS:plan='basic'
 else:plan=''
 ref=global_intake_reference('GO'); stamp=now(); account_id='KS-GO-'+secrets.token_hex(4).upper()
 first_touch=session.get('acq_first_touch') if isinstance(session.get('acq_first_touch'),dict) else {}
 acquisition=(safe(first_touch.get('source'),60),safe(first_touch.get('landing_path'),240),safe(first_touch.get('referrer_host'),160),safe(first_touch.get('utm_source'),100),safe(first_touch.get('utm_medium'),100),safe(first_touch.get('utm_campaign'),120),safe(first_touch.get('recorded_at'),50))
 with conn() as c:
  if c.execute('SELECT 1 FROM global_applicant_intakes WHERE email=?',(email,)).fetchone():
   return error_page('Email already registered','Sign in with your existing Global Opportunities ID, or use Forgot password.')
  c.execute('''INSERT INTO global_applicant_intakes
   (reference,full_name,email,phone,pathway,highest_qualification,grade_or_result,budget_range,budget_comfort_kes,budget_max_kes,budget_basis,qualification_subject,target_course_or_role,experience_level,english_level,funding_need,preferred_start,preferred_countries_json,plan_interest,consent_at,status,created_at,updated_at,account_id,password_hash,security_question,security_answer_hash,acquisition_source,acquisition_landing_path,acquisition_referrer_host,acquisition_utm_source,acquisition_utm_medium,acquisition_utm_campaign,acquisition_recorded_at)
   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
   (ref,full_name,email,phone,pathway,qualification,grade,budget,budget_comfort,budget_max,budget_basis,subject,target,experience,english,funding,start,json.dumps(chosen,ensure_ascii=False),plan,stamp,'new',stamp,stamp,account_id,global_password_hash(password),question,global_security_answer_hash(answer),*acquisition))
  applicant_id=c.execute('SELECT last_insert_rowid()').fetchone()[0]
 global_audit('applicant_account_created','applicant',applicant_id,account_id+' · '+pathway)
 session['global_new_account_id']=account_id
 return redirect('/my-opportunities/welcome?ref='+quote_plus(ref))

@app.get('/opportunities-abroad/thanks')
def global_applicant_thanks():
 ref=safe(request.args.get('ref'),40)
 return page('global-thanks',reference=ref,flags=global_service_flags(),
             metaTitle='Interest Received | Global Opportunities',robots='noindex,nofollow')

@app.get('/opportunities-abroad/partner')
def global_partner_form():
 return page('global-partner',destinations=GLOBAL_DESTINATIONS,partnerFees=global_partner_fee_catalog(),
             metaTitle='Partner with Global Opportunities | Kenya Schools',
             metaDescription='Institutions, scholarship sponsors and employers can request verification before publishing opportunities.',
             canonical=current_site()+'/opportunities-abroad/partner',robots='noindex,nofollow')

@app.post('/opportunities-abroad/partner')
@limiter.limit('4 per hour')
def global_partner_submit():
 if safe(request.form.get('company_website'),180): return redirect('/opportunities-abroad/partner?sent=1')
 organisation=safe(request.form.get('organisation_name'),180)
 provider_type=safe(request.form.get('provider_type'),30)
 country=safe(request.form.get('country'),80)
 contact=safe(request.form.get('contact_name'),120)
 email=safe(request.form.get('official_email'),160).lower()
 phone=safe(request.form.get('official_phone'),50)
 website=safe_url(request.form.get('website'))
 registration=safe(request.form.get('registration_reference'),150)
 offer_type=safe(request.form.get('offer_type'),30)
 summary=safe(request.form.get('offer_summary'),1800)
 password=request.form.get('account_password') or ''
 password_confirm=request.form.get('account_password_confirm') or ''
 consent=request.form.get('consent')=='1'
 allowed_provider={'institution','employer','sponsor','licensed_agency'}
 provider_offer_types={'institution':{'study'},'employer':{'employment'},'sponsor':{'study','scholarship'},'licensed_agency':{'employment'}}
 if not all((organisation,provider_type in allowed_provider,country,contact,email,'@' in email,phone,offer_type in provider_offer_types.get(provider_type,set()),len(summary)>=20,consent)):
  return error_page('Check the partner details','Choose an offer type that matches your organisation, and complete the official contact and consent fields.')
 if len(password)<12 or password!=password_confirm:
  return error_page('Check your account password','Use at least 12 characters and enter the same password twice.')
 ref=global_intake_reference('PR'); stamp=now()
 fee_catalog=global_partner_fee_catalog()
 membership_fee=int(fee_catalog.get(provider_type,{}).get('price',0))
 with conn() as c:
  if c.execute('SELECT 1 FROM global_provider_accounts WHERE email=?',(email,)).fetchone():
   return error_page('Account email already registered','Use the existing provider sign-in or contact support about your organisation.')
  c.execute('''INSERT INTO global_provider_requests
   (reference,organisation_name,provider_type,country,contact_name,official_email,official_phone,website,
    registration_reference,offer_type,offer_summary,membership_fee_kes,consent_at,status,created_at,updated_at)
   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
   (ref,organisation,provider_type,country,contact,email,phone,website,registration,offer_type,summary,membership_fee,stamp,'pending',stamp,stamp))
  provider_request_id=c.execute('SELECT last_insert_rowid()').fetchone()[0]
  c.execute('''INSERT INTO global_provider_accounts(provider_request_id,email,password_hash,created_at)
               VALUES(?,?,?,?)''',(provider_request_id,email,bcrypt.hashpw(password.encode(),bcrypt.gensalt()),stamp))
 global_audit('provider_verification_requested','provider',provider_request_id,ref+' · '+organisation)
 return redirect('/opportunities-abroad/partner?sent=1&ref='+quote_plus(ref))

def current_global_provider():
 account_id=session.get('global_provider_account_id')
 if not account_id:return None
 with conn() as c:
  row=c.execute('''SELECT a.id AS account_id,a.email,a.active,r.*
                   FROM global_provider_accounts a JOIN global_provider_requests r ON r.id=a.provider_request_id
                   WHERE a.id=?''',(account_id,)).fetchone()
 if not row or not row['active'] or row['status']!='approved':return None
 return dict(row)

def provider_csrf_ok():
 submitted=safe(request.form.get('_provider_csrf'),120)
 expected=safe(session.get('globalProviderCSRF'),120)
 return bool(submitted and expected and hmac.compare_digest(submitted,expected))

@app.route('/partner/login',methods=['GET','POST'])
@limiter.limit('8 per 15 minutes',methods=['POST'])
def global_provider_login():
 if request.method=='GET':
  if current_global_provider():return redirect('/partner/workspace')
  return page('global-provider-login',error='',metaTitle='Verified Partner Sign In | Global Opportunities',robots='noindex,nofollow')
 email=safe(request.form.get('email'),160).lower()
 password=request.form.get('password') or ''
 with conn() as c:
  account=c.execute('''SELECT a.*,r.status AS provider_status,r.organisation_name
                       FROM global_provider_accounts a JOIN global_provider_requests r ON r.id=a.provider_request_id
                       WHERE a.email=? AND a.active=1''',(email,)).fetchone()
 if not account or not bcrypt.checkpw(password.encode(),account['password_hash']):
  return page('global-provider-login',error='Email or password was not recognised.',metaTitle='Verified Partner Sign In | Global Opportunities',robots='noindex,nofollow'),401
 if account['provider_status']!='approved':
  message='Your verification request is still under review.' if account['provider_status'] in ('pending','needs_info') else 'This provider account is not approved for access. Contact support if you believe this is an error.'
  return page('global-provider-login',error=message,metaTitle='Verified Partner Sign In | Global Opportunities',robots='noindex,nofollow'),403
 session['global_provider_account_id']=account['id']
 session['globalProviderCSRF']=secrets.token_urlsafe(32)
 with conn() as c:c.execute('UPDATE global_provider_accounts SET last_login_at=? WHERE id=?',(now(),account['id']))
 global_audit('provider_account_login','provider',account['provider_request_id'],account['email'])
 return redirect('/partner/workspace')

@app.get('/partner/workspace')
def global_provider_workspace():
 provider=current_global_provider()
 if not provider:return redirect('/partner/login')
 with conn() as c:
  offers=[dict(r) for r in c.execute('SELECT * FROM global_opportunities WHERE provider_request_id=? ORDER BY id DESC LIMIT 100',(provider['id'],)).fetchall()]
 return page('global-provider-workspace',provider=provider,offers=offers,destinations=GLOBAL_DESTINATIONS,
             providerCSRF=session.get('globalProviderCSRF',''),robots='noindex,nofollow',
             metaTitle='Partner Workspace | Global Opportunities')

@app.post('/partner/opportunities')
def global_provider_submit_opportunity():
 provider=current_global_provider()
 if not provider:return redirect('/partner/login')
 if not provider_csrf_ok():return error_page('Session check failed','Reload your partner workspace and try again.',403)
 title=safe(request.form.get('title'),180)
 typ=safe(request.form.get('opportunity_type'),30)
 country=safe(request.form.get('country'),80)
 organisation=safe(request.form.get('institution_or_employer'),180)
 programme=safe(request.form.get('programme_or_role'),180)
 level=safe(request.form.get('study_level'),100)
 field=safe(request.form.get('field_or_sector'),120)
 funding=safe(request.form.get('funding_or_salary'),120)
 try: estimated_cost, cost_basis, confirmed_funding, funding_status = global_cost_fields_from_form(request.form)
 except ValueError as exc: return error_page('Check the cost details',str(exc),400)
 eligibility=safe(request.form.get('eligibility_summary'),1200)
 deadline=safe(request.form.get('deadline'),20)
 official=safe_url(request.form.get('official_url'))
 summary=safe(request.form.get('summary'),1600)
 allowed_types={'institution':{'study'},'sponsor':{'scholarship','study'},'employer':{'employment'},'licensed_agency':{'employment'}}
 if not all((title,typ in allowed_types.get(provider['provider_type'],set()),country in {d['name'] for d in GLOBAL_DESTINATIONS},organisation,eligibility,official.startswith('https://'),len(summary)>=20)):
  return error_page('Check the opportunity details','Complete all required details and use an official HTTPS application page for an opportunity type allowed for your organisation.',400)
 if deadline:
  try:datetime.strptime(deadline,'%Y-%m-%d')
  except ValueError:return error_page('Check the deadline','Choose a valid deadline date.',400)
 stamp=now()
 with conn() as c:
  c.execute('''INSERT INTO global_opportunities
   (provider_request_id,provider_name,title,opportunity_type,country,institution_or_employer,programme_or_role,study_level,field_or_sector,
    funding_or_salary,estimated_cost_kes,cost_basis,confirmed_funding_kes,funding_status,eligibility_summary,deadline,official_url,summary,status,created_at,updated_at)
   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'draft',?,?)''',
   (provider['id'],provider['organisation_name'],title,typ,country,organisation,programme,level,field,funding,estimated_cost,cost_basis,confirmed_funding,funding_status,eligibility,deadline,official,summary,stamp,stamp))
  offer_id=c.execute('SELECT last_insert_rowid()').fetchone()[0]
 global_audit('provider_opportunity_submitted','opportunity',offer_id,provider['organisation_name'])
 return redirect('/partner/workspace?submitted=1')

@app.post('/partner/logout')
def global_provider_logout():
 if not provider_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 session.pop('global_provider_account_id',None);session.pop('globalProviderCSRF',None)
 return redirect('/partner/login')

def global_traffic_summary():
 # Uses the site's existing opt-in analytics. A unique visitor is a distinct
 # first-party browser cookie, not a guaranteed one-human/one-device identity.
 with conn() as c:
  where="(path LIKE '/opportunities-abroad%' OR path LIKE '/partner/%')"
  total=c.execute(f'SELECT COUNT(*) FROM visitor_events WHERE {where}').fetchone()[0]
  unique=c.execute(f'SELECT COUNT(DISTINCT visitor_key) FROM visitor_events WHERE {where}').fetchone()[0]
  views7=c.execute(f"SELECT COUNT(*) FROM visitor_events WHERE {where} AND datetime(created_at)>=datetime('now','-7 days')").fetchone()[0]
  unique7=c.execute(f"SELECT COUNT(DISTINCT visitor_key) FROM visitor_events WHERE {where} AND datetime(created_at)>=datetime('now','-7 days')").fetchone()[0]
  views30=c.execute(f"SELECT COUNT(*) FROM visitor_events WHERE {where} AND datetime(created_at)>=datetime('now','-30 days')").fetchone()[0]
  unique30=c.execute(f"SELECT COUNT(DISTINCT visitor_key) FROM visitor_events WHERE {where} AND datetime(created_at)>=datetime('now','-30 days')").fetchone()[0]
  top=[dict(r) for r in c.execute(f"SELECT path,COUNT(*) AS views,COUNT(DISTINCT visitor_key) AS unique_browsers FROM visitor_events WHERE {where} GROUP BY path ORDER BY views DESC LIMIT 8").fetchall()]
  daily=[dict(r) for r in c.execute(f"SELECT date(created_at) AS day,COUNT(*) AS views,COUNT(DISTINCT visitor_key) AS unique_browsers FROM visitor_events WHERE {where} AND datetime(created_at)>=datetime('now','-13 days') GROUP BY date(created_at) ORDER BY day").fetchall()]
  agents=[r['user_agent'] or '' for r in c.execute(f"SELECT user_agent FROM visitor_events WHERE {where} GROUP BY visitor_key ORDER BY MAX(id) DESC LIMIT 500").fetchall()]
 devices={'Mobile':0,'Desktop':0,'Tablet':0,'Other':0}
 for ua in agents:
  u=ua.lower()
  if any(x in u for x in ('ipad','tablet')): devices['Tablet']+=1
  elif any(x in u for x in ('mobile','android','iphone')): devices['Mobile']+=1
  elif any(x in u for x in ('windows','macintosh','linux','x11')): devices['Desktop']+=1
  else: devices['Other']+=1
 return {'views_total':total,'unique_total':unique,'views_7d':views7,'unique_7d':unique7,
         'views_30d':views30,'unique_30d':unique30,'top_pages':top,'daily':daily,'devices_sample':devices,
         'tracked_note':'Counts include only visitors who accepted the site analytics cookie. Unique browsers are an estimate, not verified people.'}

@app.get('/admin/global-opportunities')
def admin_global_opportunities():
 r=admin_required()
 if r:return r
 with conn() as c:
  applicants=[dict(x) for x in c.execute('SELECT * FROM global_applicant_intakes ORDER BY CASE status WHEN \'new\' THEN 0 WHEN \'reviewing\' THEN 1 ELSE 2 END,id DESC LIMIT 150').fetchall()]
  for item in applicants:
   try:item['preferred_countries']=json.loads(item.get('preferred_countries_json') or '[]')
   except Exception:item['preferred_countries']=[]
  providers=[dict(x) for x in c.execute('SELECT * FROM global_provider_requests ORDER BY CASE status WHEN \'pending\' THEN 0 WHEN \'needs_info\' THEN 1 ELSE 2 END,id DESC LIMIT 100').fetchall()]
  for item in providers:item['whatsapp_digits']=normalise_whatsapp(item.get('official_phone',''))
  opportunities=[dict(x) for x in c.execute('SELECT * FROM global_opportunities ORDER BY id DESC LIMIT 100').fetchall()]
  stats={
   'applicants_new':c.execute("SELECT COUNT(*) FROM global_applicant_intakes WHERE status='new'").fetchone()[0],
   'applicants_total':c.execute('SELECT COUNT(*) FROM global_applicant_intakes').fetchone()[0],
   'providers_pending':c.execute("SELECT COUNT(*) FROM global_provider_requests WHERE status='pending'").fetchone()[0],
   'providers_total':c.execute('SELECT COUNT(*) FROM global_provider_requests').fetchone()[0],
   'offers_draft':c.execute("SELECT COUNT(*) FROM global_opportunities WHERE status='draft'").fetchone()[0],
   'offers_verified':c.execute("SELECT COUNT(*) FROM global_opportunities WHERE status='verified'").fetchone()[0],
  }
  settings={r['key']:r['value'] for r in c.execute("SELECT key,value FROM site_settings WHERE key LIKE 'global_%'")}
  globalMatches=[dict(x) for x in c.execute("SELECT m.*,a.full_name,a.account_id,a.email,a.phone,o.title,o.country,o.opportunity_type,o.estimated_cost_kes,o.cost_basis,o.confirmed_funding_kes,o.funding_status FROM global_matches m JOIN global_applicant_intakes a ON a.id=m.applicant_id JOIN global_opportunities o ON o.id=m.opportunity_id ORDER BY CASE m.status WHEN 'pending_review' THEN 0 ELSE 1 END,m.match_score DESC LIMIT 150").fetchall()]
  globalPayments=[dict(x) for x in c.execute("SELECT p.*,a.full_name,a.account_id,a.email,a.phone FROM global_payment_requests p JOIN global_applicant_intakes a ON a.id=p.applicant_id ORDER BY CASE p.status WHEN 'submitted' THEN 0 WHEN 'requested' THEN 1 ELSE 2 END,p.id DESC LIMIT 100").fetchall()]
  globalFeeds=[dict(x) for x in c.execute('SELECT * FROM global_feed_sources ORDER BY id DESC').fetchall()]
  deadlineAlerts=[dict(x) for x in c.execute("SELECT id,title,country,opportunity_type,provider_name,deadline FROM global_opportunities WHERE status='verified' AND deadline<>'' AND date(deadline)>=date('now') AND date(deadline)<=date('now','+14 days') ORDER BY date(deadline),id DESC LIMIT 100").fetchall()]
  expiredOpportunityCount=c.execute("SELECT COUNT(*) FROM global_opportunities WHERE status='expired'").fetchone()[0]
  feedFailureCount=c.execute("SELECT COUNT(*) FROM global_feed_sources WHERE active=1 AND failure_streak>0").fetchone()[0]
  feedNeverCheckedCount=c.execute("SELECT COUNT(*) FROM global_feed_sources WHERE active=1 AND COALESCE(last_checked_at,'')=''").fetchone()[0]
  globalAccounts=[dict(x) for x in c.execute("SELECT id,reference,account_id,full_name,email,phone,pathway,status,monitoring_status,payment_state,created_at FROM global_applicant_intakes ORDER BY id DESC LIMIT 150").fetchall()]
  globalRuns=[dict(x) for x in c.execute('SELECT * FROM global_engine_runs ORDER BY id DESC LIMIT 10').fetchall()]
  globalApplications=[dict(x) for x in c.execute("SELECT ar.*,a.full_name,a.account_id,a.email,a.phone,o.title,o.country FROM global_application_requests ar JOIN global_applicant_intakes a ON a.id=ar.applicant_id JOIN global_matches m ON m.id=ar.match_id JOIN global_opportunities o ON o.id=m.opportunity_id ORDER BY ar.id DESC LIMIT 150").fetchall()]
 for item in applicants:
  item['whatsapp_digits']=normalise_whatsapp(item.get('phone',''))
 flags=global_service_flags()
 # Compute source health in Python so timestamps from older database versions remain safe.
 interval=max(15,int(global_setting('global_engine_interval_minutes','60')))
 now_utc=datetime.now(timezone.utc)
 for feed in globalFeeds:
  if not feed.get('active'):feed['health_status']='paused'
  elif not feed.get('last_checked_at'):feed['health_status']='never checked'
  elif int(feed.get('failure_streak') or 0)>0 or feed.get('last_error'):feed['health_status']='failing'
  else:
   try:
    checked_at=datetime.fromisoformat(feed['last_checked_at'].replace('Z','+00:00'))
    if checked_at.tzinfo is None:checked_at=checked_at.replace(tzinfo=timezone.utc)
    feed['health_status']='overdue' if (now_utc-checked_at).total_seconds()>max(interval*2,interval+15)*60 else 'healthy'
   except Exception:feed['health_status']='check timestamp'
 healthSummary={'failures':feedFailureCount,'never_checked':feedNeverCheckedCount,'overdue':sum(1 for f in globalFeeds if f.get('health_status')=='overdue'),'upcoming_deadlines':len(deadlineAlerts),'expired':expiredOpportunityCount}
 traffic=global_traffic_summary()
 ctx=base_context()
 ctx.update(robots='noindex,nofollow',metaTitle='Global Opportunities Admin | Kenya Schools',activeAdminPage='global-opportunities',
            applicants=applicants,providers=providers,globalOffers=opportunities,globalStats=stats,globalFlags=flags,globalSettings=settings,
            plans=global_plan_catalog(),partnerFees=global_partner_fee_catalog(),traffic=traffic,destinations=GLOBAL_DESTINATIONS,globalMatches=globalMatches,globalPayments=globalPayments,
            globalFeeds=globalFeeds,globalAccounts=globalAccounts,globalRuns=globalRuns,globalApplications=globalApplications,deadlineAlerts=deadlineAlerts,expiredOpportunityCount=expiredOpportunityCount,globalHealth=healthSummary,engineFlash=session.pop('global_engine_flash',''),
            recoveryCodeFlash=session.pop('global_recovery_code_flash',None))
 return render_template('admin-global-opportunities.html',**ctx)

@app.post('/admin/global-opportunities/applicants/<int:applicant_id>/review')
def admin_global_applicant_review(applicant_id):
 r=admin_guard()
 if r:return r
 status=safe(request.form.get('status'),30)
 note=safe(request.form.get('admin_note'),1200)
 if status not in ('new','reviewing','contacted','needs_info','not_suitable','closed'):
  return error_page('Invalid review status','Choose a valid applicant review status.',400)
 with conn() as c:
  cur=c.execute('UPDATE global_applicant_intakes SET status=?,admin_note=?,updated_at=? WHERE id=?',(status,note,now(),applicant_id))
  if cur.rowcount!=1:abort(404)
 global_audit('applicant_review_updated','applicant',applicant_id,status)
 return redirect('/admin/global-opportunities#applicants')

@app.post('/admin/global-opportunities/providers/<int:provider_id>/review')
def admin_global_provider_review(provider_id):
 r=admin_guard()
 if r:return r
 status=safe(request.form.get('status'),30)
 note=safe(request.form.get('admin_note'),1200)
 if status not in ('pending','needs_info','approved','rejected'):
  return error_page('Invalid provider status','Choose a valid provider decision.',400)
 with conn() as c:
  cur=c.execute('UPDATE global_provider_requests SET status=?,admin_note=?,updated_at=? WHERE id=?',(status,note,now(),provider_id))
  if cur.rowcount!=1:abort(404)
 global_audit('provider_verification_decision','provider',provider_id,status)
 return redirect('/admin/global-opportunities#providers')

@app.post('/admin/global-opportunities/offers/create')
def admin_global_offer_create():
 r=admin_guard()
 if r:return r
 provider=safe(request.form.get('provider_name'),180)
 title=safe(request.form.get('title'),180)
 typ=safe(request.form.get('opportunity_type'),30)
 country=safe(request.form.get('country'),80)
 organisation=safe(request.form.get('institution_or_employer'),180)
 programme=safe(request.form.get('programme_or_role'),180)
 level=safe(request.form.get('study_level'),100)
 field=safe(request.form.get('field_or_sector'),120)
 funding=safe(request.form.get('funding_or_salary'),120)
 try: estimated_cost, cost_basis, confirmed_funding, funding_status = global_cost_fields_from_form(request.form)
 except ValueError as exc: return error_page('Check the cost details',str(exc),400)
 eligibility=safe(request.form.get('eligibility_summary'),1200)
 deadline=safe(request.form.get('deadline'),20)
 official=safe_url(request.form.get('official_url'))
 summary=safe(request.form.get('summary'),1600)
 if not all((provider,title,typ in ('study','scholarship','employment'),country,organisation,eligibility,official.startswith('https://'),len(summary)>=20)):
  return error_page('Complete the opportunity','Enter the provider, title, type, country, official HTTPS link, eligibility and summary.',400)
 if country not in {d['name'] for d in GLOBAL_DESTINATIONS}:
  return error_page('Choose a supported destination','Select one of the supported destinations.',400)
 stamp=now()
 with conn() as c:
  c.execute('''INSERT INTO global_opportunities
   (provider_name,title,opportunity_type,country,institution_or_employer,programme_or_role,study_level,field_or_sector,
    funding_or_salary,estimated_cost_kes,cost_basis,confirmed_funding_kes,funding_status,eligibility_summary,deadline,official_url,summary,status,created_at,updated_at)
   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'draft',?,?)''',
   (provider,title,typ,country,organisation,programme,level,field,funding,estimated_cost,cost_basis,confirmed_funding,funding_status,eligibility,deadline,official,summary,stamp,stamp))
  offer_id=c.execute('SELECT last_insert_rowid()').fetchone()[0]
 global_audit('opportunity_record_created','opportunity',offer_id,title)
 return redirect('/admin/global-opportunities#opportunities')

@app.post('/admin/global-opportunities/offers/<int:offer_id>/edit')
def admin_global_offer_edit(offer_id):
 r=admin_guard()
 if r:return r
 title=safe(request.form.get('title'),180);typ=safe(request.form.get('opportunity_type'),30);country=safe(request.form.get('country'),80)
 provider=safe(request.form.get('provider_name'),180);organisation=safe(request.form.get('institution_or_employer'),180)
 programme=safe(request.form.get('programme_or_role'),180);level=safe(request.form.get('study_level'),100);field=safe(request.form.get('field_or_sector'),120)
 funding=safe(request.form.get('funding_or_salary'),120)
 try: estimated_cost,cost_basis,confirmed_funding,funding_status=global_cost_fields_from_form(request.form)
 except ValueError as exc: return error_page('Check the cost details',str(exc),400)
 eligibility=safe(request.form.get('eligibility_summary'),1200)
 deadline=safe(request.form.get('deadline'),20);official=safe_url(request.form.get('official_url'));summary=safe(request.form.get('summary'),1600)
 if not all((title,typ in ('study','scholarship','employment'),country in {d['name'] for d in GLOBAL_DESTINATIONS},provider,organisation,eligibility,official.startswith('https://'),len(summary)>=20)):
  return error_page('Complete the opportunity details','Check the title, provider, type, country, organisation, eligibility, official HTTPS link and summary.',400)
 if deadline:
  try:datetime.strptime(deadline,'%Y-%m-%d')
  except ValueError:return error_page('Check the deadline','Choose a valid date.',400)
 with conn() as c:
  cur=c.execute('''UPDATE global_opportunities SET provider_name=?,title=?,opportunity_type=?,country=?,institution_or_employer=?,programme_or_role=?,study_level=?,field_or_sector=?,funding_or_salary=?,estimated_cost_kes=?,cost_basis=?,confirmed_funding_kes=?,funding_status=?,eligibility_summary=?,deadline=?,official_url=?,summary=?,updated_at=? WHERE id=?''',(provider,title,typ,country,organisation,programme,level,field,funding,estimated_cost,cost_basis,confirmed_funding,funding_status,eligibility,deadline,official,summary,now(),offer_id))
  if not cur.rowcount:return error_page('Opportunity not found','This opportunity no longer exists.',404)
 global_audit('opportunity_details_edited','opportunity',offer_id,title)
 return redirect('/admin/global-opportunities#opportunities')

@app.post('/admin/global-opportunities/offers/<int:offer_id>/status')
def admin_global_offer_status(offer_id):
 r=admin_guard()
 if r:return r
 status=safe(request.form.get('status'),30)
 if status not in ('draft','verified','expired','rejected'):
  return error_page('Invalid opportunity status','Choose a valid opportunity status.',400)
 # Administrator review is the publication control; pathway switches only pause or resume visibility.
 flags=global_service_flags()
 with conn() as c:
  row=c.execute('SELECT * FROM global_opportunities WHERE id=?',(offer_id,)).fetchone()
  if not row:abort(404)
  if status=='verified' and row['opportunity_type'] in ('study','scholarship') and not flags['study_active']:
   return error_page('Study pathway is disabled','Enable the study pathway in Settings & systems before publishing study opportunities.',400)
  if status=='verified' and row['opportunity_type']=='employment' and not flags['employment_active']:
   return error_page('Employment pathway is disabled','Enable the employment pathway in Settings & systems before publishing employment opportunities.',400)
  c.execute('UPDATE global_opportunities SET status=?,verified_by=?,verified_at=?,updated_at=? WHERE id=?',
            (status,safe(session.get('adminUsername') or 'admin',100) if status=='verified' else '',now() if status=='verified' else '',now(),offer_id))
 global_audit('opportunity_status_changed','opportunity',offer_id,status)
 return redirect('/admin/global-opportunities#opportunities')

@app.post('/admin/global-opportunities/compliance')
def admin_global_compliance_save():
 r=admin_guard()
 if r:return r
 study_enabled='1' if request.form.get('study_enabled')=='1' else '0'
 work_enabled='1' if request.form.get('employment_enabled')=='1' else '0'
 plans_enabled='1' if request.form.get('plans_enabled')=='1' else '0'
 with conn() as c:
  for key,value in [('global_study_authorized',study_enabled),
                    ('global_employment_authorized',work_enabled),
                    ('global_plans_active',plans_enabled)]:
   c.execute('INSERT INTO site_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,value))
 global_audit('global_operating_controls_updated','settings',None,'study='+study_enabled+'; employment='+work_enabled+'; plans='+plans_enabled)
 return redirect('/admin/global-opportunities#settings')


@app.post('/internal/global-opportunities/engine')
def global_engine_cron_endpoint():
 expected=os.environ.get('GLOBAL_ENGINE_CRON_TOKEN','').strip()
 supplied=request.headers.get('Authorization','')
 if len(expected)<32 or not hmac.compare_digest(supplied,'Bearer '+expected):abort(404)
 result=global_automation_tick(force=True,run_type='external_cron')
 return jsonify(result),200

@app.post('/admin/global-opportunities/engine/run')
def admin_global_engine_run():
 r=admin_guard()
 if r:return r
 result=global_automation_tick(force=True,run_type='manual_admin')
 session['global_engine_flash']=result.get('summary') or result.get('error') or 'Engine run completed.'
 return redirect('/admin/global-opportunities#engine')

@app.post('/admin/global-opportunities/feeds/add')
def admin_global_feed_add():
 r=admin_guard()
 if r:return r
 name=safe(request.form.get('source_name'),160);url=safe(request.form.get('feed_url'),500);country=safe(request.form.get('country'),80);typ=safe(request.form.get('opportunity_type'),30)
 category=safe(request.form.get('source_category'),40) or 'other'
 categories={'official_university','scholarship_organisation','government_portal','employer','approved_recruiter','other'}
 if not name or country not in {d['name'] for d in GLOBAL_DESTINATIONS} or typ not in ('study','scholarship','employment') or category not in categories or not global_safe_feed_url(url):return error_page('Check the source details','Use a public HTTPS RSS / Atom feed or official webpage, a supported destination, a source category and a valid opportunity type.',400)
 with conn() as c:
  if c.execute('SELECT 1 FROM global_feed_sources WHERE lower(feed_url)=lower(?)',(url,)).fetchone():return error_page('Source already added','This source URL is already monitored. Open the existing source and activate it if it is paused.',400)
  c.execute('INSERT INTO global_feed_sources(source_name,feed_url,country,opportunity_type,source_category,source_kind,created_at) VALUES(?,?,?,?,?,?,?)',(name,url,country,typ,category,'auto',now()))
 global_audit('global_feed_source_added','feed',None,name+' · '+url)
 return redirect('/admin/global-opportunities#sources')

@app.post('/admin/global-opportunities/feeds/<int:feed_id>/toggle')
def admin_global_feed_toggle(feed_id):
 r=admin_guard()
 if r:return r
 with conn() as c:
  row=c.execute('SELECT active FROM global_feed_sources WHERE id=?',(feed_id,)).fetchone()
  if not row:abort(404)
  if row['active']:
   c.execute('UPDATE global_feed_sources SET active=0 WHERE id=?',(feed_id,))
   action='paused'
  else:
   c.execute("UPDATE global_feed_sources SET active=1,failure_streak=0,last_error='',last_http_status=0,last_checked_at='' WHERE id=?",(feed_id,))
   action='reactivated; retry backoff cleared'
 global_audit('global_feed_source_toggled','feed',feed_id,action)
 return redirect('/admin/global-opportunities#sources')

@app.post('/admin/global-opportunities/matches/<int:match_id>/release')
def admin_global_match_release(match_id):
 r=admin_guard()
 if r:return r
 with conn() as c:
  row=c.execute("SELECT m.*,a.email,a.phone,a.full_name,a.pathway,o.title,o.opportunity_type FROM global_matches m JOIN global_applicant_intakes a ON a.id=m.applicant_id JOIN global_opportunities o ON o.id=m.opportunity_id WHERE m.id=?",(match_id,)).fetchone()
  if not row:return error_page('Match not found','This match no longer exists.',404)
  if row['budget_fit']=='over_budget' and request.form.get('confirm_over_budget')!='1':return error_page('Budget confirmation required','This opportunity exceeds the applicant maximum budget. Contact the applicant and explicitly confirm they wish to consider it before release.',400)
  flags=global_service_flags()
  if row['pathway'] in ('study','scholarship') and (not flags.get('study_active') or not flags.get('plans_active')):return error_page('Study matching is paused','Switch the study pathway and applicant plans back on in Settings & systems to release this match.',400)
  if row['pathway']=='employment' and not flags.get('employment_active'):return error_page('Employment pathway is paused','Switch the employment pathway back on in Settings & systems to release this match.',400)
  c.execute("UPDATE global_matches SET status='released',reviewed_at=?,notified_at=? WHERE id=?",(now(),now(),match_id))
  c.execute("INSERT INTO global_notifications(applicant_id,match_id,channel,status,recipient,subject,detail,created_at) VALUES(?,?, 'dashboard','available',?,?,?,?)",(row['applicant_id'],match_id,row['email'],'A potential opportunity match is ready',row['title'],now()))
 global_audit('global_match_released','match',match_id,row['title'])
 return redirect('/admin/global-opportunities#matches')

@app.post('/admin/global-opportunities/payments/<int:payment_id>/review')
def admin_global_payment_review(payment_id):
 r=admin_guard()
 if r:return r
 decision=safe(request.form.get('decision'),20);note=safe(request.form.get('admin_note'),500)
 if decision not in ('confirm','reject'):return error_page('Choose a payment decision','Select confirm or reject.',400)
 with conn() as c:
  payment=c.execute('SELECT * FROM global_payment_requests WHERE id=?',(payment_id,)).fetchone()
  if not payment:return error_page('Payment not found','This payment request no longer exists.',404)
  if decision=='confirm':
   if not safe(payment['submitted_reference'],100):return error_page('Payment reference required','Ask the applicant to submit the transaction reference before confirming payment.',400)
   days=max(30,min(365,int(global_setting('global_monitoring_days','180'))));start=datetime.now(timezone.utc);end=start+timedelta(days=days)
   applicant_state=c.execute('SELECT * FROM global_applicant_intakes WHERE id=?',(payment['applicant_id'],)).fetchone()
   if not applicant_state or applicant_state['pathway'] not in ('study','scholarship'):
    return error_page('Applicant pathway mismatch','This payment request is not linked to a study applicant.',400)
   if applicant_state['monitoring_status']=='active' and applicant_state['monitoring_ends_at']:
    try:end=max(end,datetime.fromisoformat(applicant_state['monitoring_ends_at'])+timedelta(days=days))
    except Exception:pass
    credits=int(applicant_state['credits_total'] or 0)+5
   else:credits=5
   c.execute("UPDATE global_payment_requests SET status='confirmed',confirmed_at=?,reviewed_by=?,admin_note=? WHERE id=?",(now(),safe(session.get('adminUsername') or 'admin',100),note,payment_id))
   c.execute("UPDATE global_applicant_intakes SET payment_state='confirmed',monitoring_status='active',monitoring_starts_at=CASE WHEN monitoring_starts_at='' THEN ? ELSE monitoring_starts_at END,monitoring_ends_at=?,plan_code=?,credits_total=?,admin_approved_at=? WHERE id=?",(start.isoformat(),end.isoformat(),payment['plan_code'],credits,now(),payment['applicant_id']))
  else:
   c.execute("UPDATE global_payment_requests SET status='rejected',reviewed_by=?,admin_note=? WHERE id=?",(safe(session.get('adminUsername') or 'admin',100),note,payment_id))
   c.execute("UPDATE global_applicant_intakes SET payment_state='rejected' WHERE id=?",(payment['applicant_id'],))
 global_audit('global_payment_reviewed','payment',payment_id,decision)
 return redirect('/admin/global-opportunities#payments')

@app.post('/admin/global-opportunities/applicants/<int:applicant_id>/reset-code')
def admin_global_applicant_reset_code(applicant_id):
 r=admin_guard()
 if r:return r
 code=secrets.token_urlsafe(9);expiry=(datetime.now(timezone.utc)+timedelta(hours=24)).isoformat()
 with conn() as c:
  target=c.execute('SELECT account_id FROM global_applicant_intakes WHERE id=?',(applicant_id,)).fetchone()
  if not target:return error_page('Applicant not found','This applicant account no longer exists.',404)
  if not target['account_id']:return error_page('No applicant account ID','This is a legacy enquiry without a login account.',400)
  cur=c.execute('UPDATE global_applicant_intakes SET admin_recovery_hash=?,admin_recovery_expires_at=? WHERE id=?',(global_account_hash(code),expiry,applicant_id))
 global_audit('admin_recovery_code_issued','applicant',applicant_id,'24-hour single-use code')
 session['global_recovery_code_flash']={'applicant_id':applicant_id,'code':code}
 return redirect('/admin/global-opportunities#accounts')

@app.post('/admin/global-opportunities/applicants/<int:applicant_id>/approve')
def admin_global_applicant_approve(applicant_id):
 r=admin_guard()
 if r:return r
 with conn() as c:row=c.execute('SELECT * FROM global_applicant_intakes WHERE id=?',(applicant_id,)).fetchone()
 if not row:return error_page('Applicant not found','This applicant account no longer exists.',404)
 if row['pathway']=='employment':
  days=max(30,min(365,int(global_setting('global_monitoring_days','180'))));start=datetime.now(timezone.utc);end=start+timedelta(days=days)
  with conn() as c:c.execute("UPDATE global_applicant_intakes SET monitoring_status='active',monitoring_starts_at=?,monitoring_ends_at=?,credits_total=0,admin_approved_at=?,status='approved',updated_at=? WHERE id=?",(start.isoformat(),end.isoformat(),now(),now(),applicant_id))
 else:
  with conn() as c:c.execute("UPDATE global_applicant_intakes SET monitoring_status='awaiting_payment',admin_approved_at=?,status='approved',updated_at=? WHERE id=?",(now(),now(),applicant_id))
 global_audit('applicant_approved_for_service','applicant',applicant_id,row['pathway'])
 return redirect('/admin/global-opportunities#applicants')


# ---- Release 22: applicant accounts, recovery, payments, feed discovery and matching ----
GLOBAL_SECURITY_QUESTIONS = (
 'What was the name of your first school?',
 'What was the name of your first teacher?',
 'What was the first town you lived in?',
 'What was the name of your childhood best friend?',
 'What was your first memorable nickname?'
)

def global_account_hash(value):
 return sha256((str(value or '')+'|'+app.secret_key).encode()).hexdigest()

def global_account_row(account_id):
 with conn() as c:row=c.execute('SELECT * FROM global_applicant_intakes WHERE account_id=?',(safe(account_id,40).upper(),)).fetchone()
 return dict(row) if row else None

def current_global_applicant():
 aid=session.get('global_applicant_id')
 if not aid:return None
 with conn() as c:row=c.execute('SELECT * FROM global_applicant_intakes WHERE id=?',(aid,)).fetchone()
 return dict(row) if row else None

def global_applicant_csrf_ok():
 submitted=safe(request.form.get('_applicant_csrf'),120);expected=safe(session.get('globalApplicantCSRF'),120)
 return bool(submitted and expected and hmac.compare_digest(submitted,expected))

def global_password_hash(password):
 return bcrypt.hashpw(sha256(password.encode()).digest(),bcrypt.gensalt())

def global_password_check(password,stored):
 try:return bool(stored) and bcrypt.checkpw(sha256(password.encode()).digest(),stored)
 except Exception:return False

def global_security_answer_hash(answer):
 return bcrypt.hashpw(sha256(answer.casefold().strip().encode()).digest(),bcrypt.gensalt())

def global_security_answer_check(answer,stored):
 try:return bool(stored) and bcrypt.checkpw(sha256(answer.casefold().strip().encode()).digest(),stored)
 except Exception:return False

def global_plan_catalog():
 return {key:{**value,'price':max(0,int(global_setting('global_plan_'+key+'_price',str(value['price']))))} for key,value in GLOBAL_PLANS.items()}

def global_partner_fee_catalog():
 return {key:{**value,'price':max(0,int(global_setting('global_partner_'+key+'_fee',str(value['price']))))} for key,value in GLOBAL_PARTNER_FEES.items()}

def global_password_valid(password):
 return isinstance(password,str) and len(password)>=12 and len(password)<=128

def global_issue_recovery_token(applicant_id,purpose='security_question',minutes=20):
 token=secrets.token_urlsafe(32); stamp=datetime.now(timezone.utc); expiry=(stamp+timedelta(minutes=minutes)).isoformat()
 with conn() as c:
  c.execute('UPDATE global_recovery_tokens SET used_at=? WHERE applicant_id=? AND used_at=\'\' AND expires_at<?',(now(),applicant_id,now()))
  c.execute('INSERT INTO global_recovery_tokens(applicant_id,token_hash,purpose,expires_at,created_at) VALUES(?,?,?,?,?)',(applicant_id,global_account_hash(token),purpose,expiry,now()))
 return token

def global_cost_fields_from_form(form):
 try: estimated=max(0,min(100000000,int(form.get('estimated_cost_kes') or 0)))
 except (TypeError,ValueError): estimated=0
 try: confirmed=max(0,min(100000000,int(form.get('confirmed_funding_kes') or 0)))
 except (TypeError,ValueError): confirmed=0
 basis=safe(form.get('cost_basis'),30) or 'unknown'
 funding_status=safe(form.get('funding_status'),30) or 'none'
 if basis not in ('annual','full_programme','semester','unknown'): basis='unknown'
 if funding_status not in ('none','unconfirmed','confirmed'): funding_status='none'
 if estimated<=0: basis='unknown'
 if confirmed<=0 and funding_status=='confirmed': funding_status='unconfirmed'
 if funding_status!='confirmed': confirmed=0
 if estimated>0 and basis=='unknown': raise ValueError('Select whether the cost is per year, per semester or for the full programme.')
 if confirmed>estimated: raise ValueError('Confirmed funding cannot exceed the estimated total cost.')
 return estimated,basis,confirmed,funding_status

def global_match_score(applicant,offer):
 reasons=[];score=0;budget_fit='unknown';net_cost=0;budget_basis=applicant.get('budget_basis') or 'annual'
 pathway=applicant.get('pathway','');typ=offer.get('opportunity_type','')
 if pathway=='study' and typ in ('study','scholarship'):score+=25;reasons.append('study pathway')
 elif pathway=='scholarship' and typ in ('scholarship','study'):score+=25;reasons.append('scholarship pathway')
 elif pathway=='employment' and typ=='employment':score+=25;reasons.append('employment pathway')
 else:return 0,'','unknown',0,'unknown'
 try:countries=json.loads(applicant.get('preferred_countries_json') or '[]')
 except Exception:countries=[]
 if offer.get('country') not in countries and offer.get('country')!='Global / multiple destinations':return 0,'','unknown',0,'unknown'
 score+=25;reasons.append('selected country' if offer.get('country') in countries else 'global destination')
 field=(applicant.get('qualification_subject') or '')+' '+(applicant.get('target_course_or_role') or '')
 target=' '.join([offer.get('field_or_sector') or '',offer.get('programme_or_role') or '',offer.get('summary') or '',offer.get('eligibility_summary') or ''])
 stop={'with','from','course','role','study','work','your','that','this','and','the','for','level','degree'}
 words={w for w in re.findall(r'[a-z]{4,}',field.lower()) if w not in stop}
 overlap=words.intersection(set(re.findall(r'[a-z]{4,}',target.lower())))
 if overlap:score+=min(30,10*len(overlap));reasons.append('related field: '+', '.join(sorted(overlap)[:4]))
 else:score-=15
 level=(applicant.get('highest_qualification') or '').lower();offer_level=(offer.get('study_level') or '').lower()
 if level and offer_level:
  if level in offer_level or offer_level in level:score+=15;reasons.append('qualification level appears compatible')
  else:score-=10;reasons.append('qualification level needs manual checking')
 elif offer_level:score+=3
 if applicant.get('funding_need')=='Fully funded required':
  funding=(offer.get('funding_or_salary') or '').lower()
  if ('fully funded' in funding or 'full scholarship' in funding or 'full tuition' in funding) and offer.get('funding_status')=='confirmed':score+=10;reasons.append('full funding recorded as confirmed')
  else:score-=5;reasons.append('full funding requirement needs verification')
 # Compare costs only for study pathways and only when the periods match.
 if pathway in ('study','scholarship'):
  est=int(offer.get('estimated_cost_kes') or 0);confirmed=int(offer.get('confirmed_funding_kes') or 0)
  applicant_comfort=int(applicant.get('budget_comfort_kes') or 0);applicant_max=int(applicant.get('budget_max_kes') or 0)
  if est>0 and offer.get('cost_basis')==budget_basis and (applicant_comfort or applicant_max):
   net_cost=max(0,est-(confirmed if offer.get('funding_status')=='confirmed' else 0));max_budget=applicant_max or applicant_comfort
   if net_cost<=applicant_comfort and applicant_comfort>0:
    budget_fit='within_budget';score+=10;reasons.append('estimated net cost is within comfortable budget')
   elif net_cost<=max_budget:
    budget_fit='stretch';score+=5;reasons.append('estimated net cost is above preferred budget but within maximum')
   else:
    budget_fit='over_budget';score-=20;reasons.append('estimated net cost exceeds stated maximum budget; owner confirmation required')
   if offer.get('funding_status')=='unconfirmed':reasons.append('additional funding is unconfirmed and was not deducted')
   if offer.get('funding_status')=='confirmed' and confirmed:reasons.append('confirmed funding deducted from estimated cost')
  elif est>0 and offer.get('cost_basis')!=budget_basis:
   budget_fit='period_mismatch';reasons.append('cost and applicant budget use different periods; manual comparison required')
  elif est<=0:
   budget_fit='cost_unknown';reasons.append('opportunity cost not supplied; affordability must be checked')
  else:
   budget_fit='budget_unspecified';reasons.append('applicant budget not supplied')
 if applicant.get('grade_or_result'):reasons.append('grade/result requires manual eligibility check')
 return max(0,min(score,100)),'; '.join(reasons),budget_fit,net_cost,budget_basis

def global_safe_feed_url(url):
 parsed=urlparse(url or '')
 if parsed.scheme!='https' or not parsed.hostname or parsed.username or parsed.password:return False
 try:
  addresses=socket.getaddrinfo(parsed.hostname,443,type=socket.SOCK_STREAM)
  for item in addresses:
   ip=ipaddress.ip_address(item[4][0])
   if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified:return False
 except Exception:return False
 return True

class _DiscoveryLinkParser(HTMLParser):
 def __init__(self):
  super().__init__(); self.items=[]; self._href=''; self._parts=[]; self._inside=False
 def handle_starttag(self,tag,attrs):
  if tag.lower()=='a':
   attrs=dict(attrs); self._href=attrs.get('href',''); self._parts=[]; self._inside=True
 def handle_data(self,data):
  if self._inside:self._parts.append(data)
 def handle_endtag(self,tag):
  if tag.lower()=='a' and self._inside:
   label=' '.join(' '.join(self._parts).split())
   if self._href:self.items.append((self._href,label))
   self._href='';self._parts=[];self._inside=False

def global_extract_deadline(value):
 text=unescape(re.sub(r'<[^>]+>', ' ', str(value or '')))
 text=' '.join(text.split())
 date_pattern=r'(?:\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[/-]\d{1,2}[/-]\d{4}|\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s*,?\s*\d{4}|(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2},?\s+\d{4})'
 pattern=re.compile(r'(?:deadline|closing date|application deadline|apply by|applications close|closes on|closing on|last date to apply)\s*[:\-]?\s*('+date_pattern+')',re.I)
 formats=('%Y-%m-%d','%d/%m/%Y','%d-%m-%Y','%d %B %Y','%d %b %Y','%B %d, %Y','%b %d, %Y','%B %d %Y','%b %d %Y')
 for match in pattern.finditer(text):
  candidate=match.group(1).strip().replace(',', '')
  for fmt in formats:
   try:return datetime.strptime(candidate,fmt).date().isoformat()
   except ValueError:continue
 return ''

def global_fetch_feed(feed):
 url=feed['feed_url']
 if not global_safe_feed_url(url):raise ValueError('Source URL must be a public HTTPS address.')
 class SafeRedirect(urllib.request.HTTPRedirectHandler):
  def redirect_request(self,req,fp,code,msg,headers,newurl):
   absolute=urljoin(req.full_url,newurl)
   if not global_safe_feed_url(absolute):raise urllib.error.HTTPError(absolute,code,'Unsafe redirect blocked',headers,fp)
   return super().redirect_request(req,fp,code,msg,headers,absolute)
 opener=urllib.request.build_opener(SafeRedirect())
 req=urllib.request.Request(url,headers={'User-Agent':'KenyaSchools-GlobalOpportunities/2.0 (+https://kenyanschools.co.ke)','Accept':'application/rss+xml, application/atom+xml, application/xml, text/xml, text/html;q=0.9,*/*;q=0.5'})
 with opener.open(req,timeout=10) as response:
  data=response.read(2_000_000)
  http_status=getattr(response,'status',200)
 if b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper():
  # HTML pages often begin with a doctype; XML entities are rejected below.
  is_html=b'<html' in data[:1200].lower() or b'<!doctype html' in data[:1200].lower()
  if not is_html:raise ValueError('XML document types and entities are not accepted.')
 items=[]
 try:
  root=ET.fromstring(data)
  for node in root.findall('.//item')[:60]:
   def txt(tag):return (node.findtext(tag) or '').strip()
   items.append({'title':txt('title'),'link':urljoin(url,txt('link')),'guid':txt('guid') or txt('link') or txt('title'),'description':re.sub(r'<[^>]+>',' ',txt('description'))[:1600],'published':txt('pubDate')})
  if not items:
   ns={'a':'http://www.w3.org/2005/Atom'}
   for node in root.findall('.//a:entry',ns)[:60]:
    title=node.findtext('a:title',default='',namespaces=ns); summary=node.findtext('a:summary',default='',namespaces=ns) or node.findtext('a:content',default='',namespaces=ns)
    link_node=node.find('a:link',ns); link=link_node.get('href','') if link_node is not None else ''
    guid=node.findtext('a:id',default='',namespaces=ns) or link
    pub=node.findtext('a:published',default='',namespaces=ns) or node.findtext('a:updated',default='',namespaces=ns)
    items.append({'title':title.strip(),'link':urljoin(url,link.strip()),'guid':guid.strip() or link.strip(),'description':re.sub(r'<[^>]+>',' ',summary)[:1600],'published':pub.strip()})
 except ET.ParseError:
  pass
 if items:return items[:60],http_status
 # Some official universities, government portals and employers publish notices as web pages, not feeds.
 parser=_DiscoveryLinkParser(); parser.feed(data.decode('utf-8','replace'))
 signals=re.compile(r'(scholarship|scholarships|fellowship|grant|funding|admission|apply|application|vacanc|career|job|recruit|graduate|programme|program|intake|internship|studentship)',re.I)
 for href,label in parser.items:
  absolute=urljoin(url,href)
  if not label or not signals.search(label+' '+absolute):continue
  if not absolute.startswith('https://') or absolute.rstrip('/')==url.rstrip('/'):continue
  items.append({'title':label[:180],'link':absolute,'guid':absolute,'description':'Discovered on an administrator-configured official source page. Open the source and verify the full requirements, eligibility and deadline before publication.','published':''})
  if len(items)>=60:break
 return items,http_status

def global_feed_retry_delay_seconds(feed):
 # Keep unreliable external sources from slowing the scheduled engine or
 # flooding the administrator's error log. A manual off/on toggle retries now.
 streak=max(1,int(feed.get('failure_streak') or 1))
 status=int(feed.get('last_http_status') or 0)
 if status in (401,403,404,410):
  return 7*24*60*60
 if status==429:
  return 6*60*60
 if 500<=status<=599:
  return min(24*60*60,15*60*(2**min(streak,7)))
 return min(24*60*60,15*60*(2**min(streak,7)))

def global_feed_is_due(feed, now_dt=None):
 last=feed.get('last_checked_at') or ''
 if not last or not int(feed.get('failure_streak') or 0):return True
 try:
  checked=datetime.fromisoformat(last.replace('Z','+00:00'))
  if checked.tzinfo is None:checked=checked.replace(tzinfo=timezone.utc)
  current=now_dt or datetime.now(timezone.utc)
  return (current-checked).total_seconds()>=global_feed_retry_delay_seconds(feed)
 except Exception:
  return True

def global_run_feed_sources():
 with conn() as c:feeds=[dict(r) for r in c.execute('SELECT * FROM global_feed_sources WHERE active=1 ORDER BY id').fetchall()]
 imported=checked=errors=0
 current_dt=datetime.now(timezone.utc)
 for feed in feeds:
  if not global_feed_is_due(feed,current_dt):continue
  checked+=1; stamp=now(); count=0; err=''; http_status=200
  try:
   entries,http_status=global_fetch_feed(feed)
   for item in entries:
    title=safe(item['title'],180); link=safe_url(item['link']); guid=safe(item['guid'],500)
    if not title or not link.startswith('https://') or not guid:continue
    summary=safe(item['description'],1600) or 'Imported from an administrator-configured source. Review the official listing and eligibility before publication.'
    deadline=global_extract_deadline(title+' '+summary)
    with conn() as c:
     exists=c.execute("""SELECT 1 FROM global_opportunities
      WHERE (source_feed_id=? AND source_guid=?)
         OR (COALESCE(official_url,'')<>'' AND lower(official_url)=lower(?))
         OR (lower(title)=lower(?) AND lower(country)=lower(?) AND lower(provider_name)=lower(?))
      LIMIT 1""",(feed['id'],guid,link,title,feed['country'],feed['source_name'])).fetchone()
     if exists:continue
     c.execute('''INSERT INTO global_opportunities(source_feed_id,source_guid,source_url,external_published_at,provider_name,title,opportunity_type,country,institution_or_employer,eligibility_summary,deadline,official_url,summary,status,created_at,updated_at)
      VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,'draft',?,?)''',(feed['id'],guid,link,item['published'],feed['source_name'],title,feed['opportunity_type'],feed['country'],feed['source_name'],'Imported feed item — administrator must verify eligibility and details.',deadline,link,summary,stamp,stamp))
     count+=1;imported+=1
  except Exception as exc:
   err=safe(str(exc),500);errors+=1
   http_status=getattr(exc,'code',0) or 0
   previous_streak=int(feed.get('failure_streak') or 0)
   previous_status=int(feed.get('last_http_status') or 0)
   previous_error=safe(feed.get('last_error') or '',500)
   # Log the first failure and changes in failure type/message, not every retry.
   if previous_streak==0 or previous_status!=int(http_status) or previous_error!=err:
    log_error(exc,'global-feed-'+str(feed['id']))
  with conn() as c:
   c.execute("UPDATE global_feed_sources SET last_checked_at=?,last_success_at=CASE WHEN ?='' THEN ? ELSE last_success_at END,last_error=?,items_imported=items_imported+?,failure_streak=CASE WHEN ?='' THEN 0 ELSE failure_streak+1 END,last_error_at=CASE WHEN ?='' THEN last_error_at ELSE ? END,last_item_seen_at=CASE WHEN ?>0 THEN ? ELSE last_item_seen_at END,last_http_status=? WHERE id=?",(stamp,err,stamp,err,count,err,err,stamp,count,stamp,int(http_status or 0),feed['id']))
 return checked,imported,errors

def global_run_matching():
 flags=global_service_flags()
 if not flags.get('plans_active') and not flags.get('employment_active'):return 0
 stamp=now(); created=0
 with conn() as c:
  applicants=[dict(r) for r in c.execute("SELECT * FROM global_applicant_intakes WHERE monitoring_status='active' AND monitoring_ends_at>? AND (payment_state='confirmed' OR pathway='employment')",(stamp,)).fetchall()]
  offers=[dict(r) for r in c.execute("SELECT * FROM global_opportunities WHERE status='verified' AND (deadline='' OR deadline IS NULL OR date(deadline)>=date('now'))").fetchall()]
  for applicant in applicants:
   if applicant.get('pathway') in ('study','scholarship') and (not flags.get('study_active') or not flags.get('plans_active')):continue
   if applicant.get('pathway')=='employment' and not flags.get('employment_active'):continue
   for offer in offers:
    score,reason,budget_fit,net_cost,budget_basis=global_match_score(applicant,offer)
    if score<60:continue
    cur=c.execute("INSERT OR IGNORE INTO global_matches(applicant_id,opportunity_id,match_score,match_reason,budget_fit,net_cost_kes,budget_basis,status,created_at,reviewed_at,notified_at) VALUES(?,?,?,?,?,?,?, 'released',?,?,?)",(applicant['id'],offer['id'],score,reason,budget_fit,net_cost,budget_basis,stamp,stamp,stamp))
    match_id=cur.lastrowid if cur.rowcount else None
    if cur.rowcount:created+=1
    else:
     existing=c.execute('SELECT id,status FROM global_matches WHERE applicant_id=? AND opportunity_id=?',(applicant['id'],offer['id'])).fetchone()
     if existing and existing['status']=='pending_review':
      match_id=existing['id']
      c.execute("UPDATE global_matches SET status='released',reviewed_at=?,notified_at=? WHERE id=?",(stamp,stamp,match_id))
    if match_id and not c.execute("SELECT 1 FROM global_notifications WHERE applicant_id=? AND match_id=? AND channel='dashboard' LIMIT 1",(applicant['id'],match_id)).fetchone():
     c.execute("INSERT INTO global_notifications(applicant_id,match_id,channel,status,recipient,subject,detail,created_at) VALUES(?,?, 'dashboard','available',?,?,?,?)",(applicant['id'],match_id,applicant.get('email',''),'A potential opportunity match is ready',offer['title'],stamp))
   c.execute('UPDATE global_applicant_intakes SET last_match_check_at=? WHERE id=?',(stamp,applicant['id']))
 return created

def global_expire_opportunities():
 with conn() as c:
  cur=c.execute("UPDATE global_opportunities SET status='expired',updated_at=? WHERE status='verified' AND COALESCE(deadline,'')<>'' AND date(deadline)<date('now')",(now(),))
  return cur.rowcount

def global_automation_tick(force=False,run_type='scheduled'):
 with conn() as c:
  last=c.execute('SELECT started_at FROM global_engine_runs ORDER BY id DESC LIMIT 1').fetchone()
 if not force and last:
  try:
   mins=max(15,int(global_setting('global_engine_interval_minutes','60'))); last_dt=datetime.fromisoformat(last['started_at'])
   if (datetime.now(timezone.utc)-last_dt).total_seconds()<mins*60:return {'skipped':True}
  except Exception:pass
 started=now(); checked=imported=matches=errors=expired=0
 with conn() as c:cur=c.execute("INSERT INTO global_engine_runs(run_type,status,started_at) VALUES(?,'running',?)",(run_type,started)); run_id=cur.lastrowid
 try:
  checked,imported,errors=global_run_feed_sources(); expired=global_expire_opportunities(); matches=global_run_matching()
  summary=f'{checked} sources checked; {imported} new draft items; {matches} potential matches; {expired} expired offers marked; {errors} source errors.'
  with conn() as c:c.execute("UPDATE global_engine_runs SET status='completed',feeds_checked=?,items_imported=?,matches_created=?,errors_count=?,summary=?,finished_at=? WHERE id=?",(checked,imported,matches,errors,summary,now(),run_id))
  global_audit('automation_engine_run','engine',run_id,summary)
  return {'run_id':run_id,'feeds_checked':checked,'items_imported':imported,'matches_created':matches,'expired':expired,'errors':errors,'summary':summary}
 except Exception as exc:
  log_error(exc,'global-engine-run')
  with conn() as c:c.execute("UPDATE global_engine_runs SET status='failed',errors_count=1,summary=?,finished_at=? WHERE id=?",(safe(str(exc),500),now(),run_id))
  return {'run_id':run_id,'error':safe(str(exc),500)}

@app.get('/my-opportunities/welcome')
def global_account_welcome():
 response=make_response(page('global-account-welcome',reference=safe(request.args.get('ref'),40),accountId=session.get('global_new_account_id',''),robots='noindex,nofollow',metaTitle='Your Global Opportunities Account'))
 response.headers['Cache-Control']='private, no-store, max-age=0'
 response.headers['Pragma']='no-cache'
 return response

@app.route('/my-opportunities/login',methods=['GET','POST'])
@limiter.limit('8 per 15 minutes',methods=['POST'])
def global_applicant_login():
 if request.method=='GET':
   response=make_response(page('global-account-login',error='',robots='noindex,nofollow',metaTitle='Applicant Sign In'))
   response.headers['Cache-Control']='private, no-store, max-age=0'
   response.headers['Pragma']='no-cache'
   return response
 account_id=safe(request.form.get('account_id'),40).upper(); password=request.form.get('password') or ''; applicant=global_account_row(account_id)
 if not applicant or not applicant.get('password_hash'):
  return page('global-account-login',error='Account ID or password was not recognised.',robots='noindex,nofollow',metaTitle='Applicant Sign In'),401
 if applicant.get('login_locked_until') and applicant['login_locked_until']>now():return page('global-account-login',error='Sign-in is temporarily locked. Try again later or use account recovery.',robots='noindex,nofollow',metaTitle='Applicant Sign In'),429
 if not global_password_check(password,applicant['password_hash']):
  attempts=int(applicant.get('login_failed_attempts') or 0)+1; lock=(datetime.now(timezone.utc)+timedelta(minutes=20)).isoformat() if attempts>=6 else ''
  with conn() as c:c.execute('UPDATE global_applicant_intakes SET login_failed_attempts=?,login_locked_until=? WHERE id=?',(attempts,lock,applicant['id']))
  return page('global-account-login',error='Account ID or password was not recognised.',robots='noindex,nofollow',metaTitle='Applicant Sign In'),401
 with conn() as c:c.execute('UPDATE global_applicant_intakes SET login_failed_attempts=0,login_locked_until=\'\' WHERE id=?',(applicant['id'],))
 session.clear();session['global_applicant_id']=applicant['id'];session['globalApplicantCSRF']=secrets.token_urlsafe(32)
 global_audit('applicant_account_login','applicant',applicant['id'],account_id)
 return redirect('/my-opportunities/dashboard')

@app.get('/my-opportunities/dashboard')
def global_applicant_dashboard():
 applicant=current_global_applicant()
 if not applicant:return redirect('/my-opportunities/login')
 try:applicant['countries']=json.loads(applicant.get('preferred_countries_json') or '[]')
 except Exception:applicant['countries']=[]
 with conn() as c:
  matches=[dict(r) for r in c.execute("SELECT m.*,o.title,o.country,o.opportunity_type,o.institution_or_employer,o.programme_or_role,o.eligibility_summary,o.deadline,o.official_url,o.summary,o.estimated_cost_kes,o.cost_basis,o.confirmed_funding_kes,o.funding_status FROM global_matches m JOIN global_opportunities o ON o.id=m.opportunity_id WHERE m.applicant_id=? AND m.status='released' ORDER BY m.match_score DESC,m.created_at DESC",(applicant['id'],)).fetchall()]
  payments=[dict(r) for r in c.execute('SELECT * FROM global_payment_requests WHERE applicant_id=? ORDER BY id DESC LIMIT 8',(applicant['id'],)).fetchall()]
  notifications=[dict(r) for r in c.execute('SELECT * FROM global_notifications WHERE applicant_id=? ORDER BY id DESC LIMIT 15',(applicant['id'],)).fetchall()]
  applications=[dict(r) for r in c.execute('SELECT * FROM global_application_requests WHERE applicant_id=? ORDER BY id DESC',(applicant['id'],)).fetchall()]
  used_match_ids={r['match_id'] for r in applications}
  pending=c.execute("SELECT COUNT(*) FROM global_matches WHERE applicant_id=? AND status='pending_review'",(applicant['id'],)).fetchone()[0]
 response=make_response(page('global-account-dashboard',applicant=applicant,matches=matches,payments=payments,notifications=notifications,applications=applications,usedMatchIds=used_match_ids,pendingMatches=pending,monitoringExpired=bool(applicant.get('monitoring_ends_at') and applicant.get('monitoring_ends_at')<=now()),plans=global_plan_catalog(),destinations=GLOBAL_DESTINATIONS,flags=global_service_flags(),applicantCSRF=session.get('globalApplicantCSRF',''),robots='noindex,nofollow',metaTitle='My Global Opportunities Dashboard'))
 response.headers['Cache-Control']='private, no-store, max-age=0'
 response.headers['Pragma']='no-cache'
 response.headers['Vary']='Cookie'
 return response

@app.post('/my-opportunities/profile/countries')
def global_applicant_update_countries():
 applicant=current_global_applicant()
 if not applicant:return redirect('/my-opportunities/login')
 if not global_applicant_csrf_ok():return error_page('Session check failed','Reload your dashboard and try again.',403)
 chosen=[x for x in request.form.getlist('preferred_countries') if x in {d['name'] for d in GLOBAL_DESTINATIONS}]
 if not chosen:return error_page('Choose at least one country','Keep at least one preferred destination in your profile.',400)
 if applicant.get('payment_state')=='confirmed' and applicant.get('plan_code') in GLOBAL_PLANS and int(applicant.get('credits_used') or 0)<int(applicant.get('credits_total') or 0) and applicant.get('monitoring_ends_at','')>now() and len(chosen)>GLOBAL_PLANS[applicant['plan_code']]['countries']:
  return error_page('Your current plan has a country limit','Choose fewer countries or wait until your current credits or monitoring period end before switching to a wider plan.',400)
 with conn() as c:c.execute('UPDATE global_applicant_intakes SET preferred_countries_json=?,updated_at=? WHERE id=?',(json.dumps(chosen,ensure_ascii=False),now(),applicant['id']))
 global_audit('applicant_country_preferences_updated','applicant',applicant['id'],', '.join(chosen))
 return redirect('/my-opportunities/dashboard')

@app.post('/my-opportunities/matches/<int:match_id>/request')
def global_applicant_request_application(match_id):
 applicant=current_global_applicant()
 if not applicant:return redirect('/my-opportunities/login')
 if not global_applicant_csrf_ok():return error_page('Session check failed','Reload your dashboard and try again.',403)
 if applicant.get('pathway') not in ('study','scholarship') or applicant.get('payment_state')!='confirmed' or applicant.get('monitoring_status')!='active' or applicant.get('monitoring_ends_at','')<=now():return error_page('Application support unavailable','Application support credits are available only on an active study or scholarship plan.',403)
 with conn() as c:
  match=c.execute("SELECT * FROM global_matches WHERE id=? AND applicant_id=? AND status='released'",(match_id,applicant['id'])).fetchone()
  if not match:return error_page('Match unavailable','This opportunity is no longer available in your account.',404)
  if int(applicant.get('credits_used') or 0)>=int(applicant.get('credits_total') or 0):return error_page('No application credits remaining','Request a new five-credit package from your dashboard.',403)
  ref=global_intake_reference('APP')
  try:c.execute("INSERT INTO global_application_requests(applicant_id,match_id,request_reference,status,created_at,updated_at) VALUES(?,?,?,'received',?,?)",(applicant['id'],match_id,ref,now(),now()))
  except sqlite3.IntegrityError:return error_page('Already requested','You have already requested assistance for this opportunity.',409)
  c.execute('UPDATE global_applicant_intakes SET credits_used=credits_used+1 WHERE id=?',(applicant['id'],))
 global_audit('application_assistance_requested','application_request',None,ref)
 return redirect('/my-opportunities/dashboard?application='+quote_plus(ref))

@app.post('/my-opportunities/logout')
def global_applicant_logout():
 if safe(session.get('globalApplicantCSRF'),120)!=safe(request.form.get('_applicant_csrf'),120):return error_page('Session check failed','Reload your dashboard and try again.',403)
 session.pop('global_applicant_id',None);session.pop('globalApplicantCSRF',None);return redirect('/my-opportunities/login')

@app.route('/my-opportunities/forgot',methods=['GET','POST'])
@limiter.limit('5 per hour',methods=['POST'])
def global_applicant_forgot():
 if request.method=='GET':return page('global-account-forgot',stage='account',error='',robots='noindex,nofollow',metaTitle='Recover Global Opportunities Account')
 account_id=safe(request.form.get('account_id'),40).upper(); applicant=global_account_row(account_id)
 if not applicant:return page('global-account-forgot',stage='account',error='We could not verify those details.',robots='noindex,nofollow',metaTitle='Recover Account'),404
 if applicant.get('recovery_locked_until') and applicant['recovery_locked_until']>now():return page('global-account-forgot',stage='account',error='Recovery is temporarily locked. Contact the site administrator.',robots='noindex,nofollow',metaTitle='Recover Account'),429
 session['global_recovery_applicant_id']=applicant['id']
 return page('global-account-forgot',stage='question',question=applicant.get('security_question',''),error='',robots='noindex,nofollow',metaTitle='Recover Account')

@app.post('/my-opportunities/forgot/verify')
@limiter.limit('5 per hour')
def global_applicant_forgot_verify():
 aid=session.get('global_recovery_applicant_id'); answer=safe(request.form.get('security_answer'),180).casefold()
 with conn() as c:applicant=c.execute('SELECT * FROM global_applicant_intakes WHERE id=?',(aid,)).fetchone() if aid else None
 if not applicant:return redirect('/my-opportunities/forgot')
 if applicant['recovery_locked_until'] and applicant['recovery_locked_until']>now():return page('global-account-forgot',stage='question',question=applicant['security_question'],error='Recovery is temporarily locked.',robots='noindex,nofollow'),429
 good=bool(applicant['security_answer_hash']) and global_security_answer_check(answer,applicant['security_answer_hash'])
 if not good:
  attempts=int(applicant['recovery_failed_attempts'] or 0)+1;lock=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat() if attempts>=5 else ''
  with conn() as c:c.execute('UPDATE global_applicant_intakes SET recovery_failed_attempts=?,recovery_locked_until=? WHERE id=?',(attempts,lock,aid))
  return page('global-account-forgot',stage='question',question=applicant['security_question'],error='The answer did not match. Try again or contact the administrator.',robots='noindex,nofollow'),401
 with conn() as c:c.execute('UPDATE global_applicant_intakes SET recovery_failed_attempts=0,recovery_locked_until=\'\' WHERE id=?',(aid,))
 token=global_issue_recovery_token(aid,'security_question',20);session.pop('global_recovery_applicant_id',None)
 return redirect('/my-opportunities/reset/'+quote_plus(token))

@app.get('/my-opportunities/reset/<token>')
def global_applicant_reset_form(token):
 with conn() as c:row=c.execute('SELECT applicant_id FROM global_recovery_tokens WHERE token_hash=? AND purpose IN (\'security_question\',\'admin\') AND used_at=\'\' AND expires_at>?',(global_account_hash(token),now())).fetchone()
 if not row:return error_page('Recovery link expired','Start account recovery again or request a new administrator recovery code.',400)
 return page('global-account-reset',token=token,error='',robots='noindex,nofollow',metaTitle='Set a New Password')

@app.post('/my-opportunities/reset/<token>')
@limiter.limit('6 per hour')
def global_applicant_reset_password(token):
 password=request.form.get('password') or '';confirm=request.form.get('password_confirm') or ''
 if not global_password_valid(password) or password!=confirm:return page('global-account-reset',token=token,error='Use at least 12 characters and enter the same password twice.',robots='noindex,nofollow'),400
 with conn() as c:row=c.execute('SELECT * FROM global_recovery_tokens WHERE token_hash=? AND used_at=\'\' AND expires_at>?',(global_account_hash(token),now())).fetchone()
 if not row:return error_page('Recovery link expired','Start account recovery again.',400)
 with conn() as c:
  c.execute('UPDATE global_applicant_intakes SET password_hash=?,admin_recovery_hash=\'\',admin_recovery_expires_at=\'\',login_failed_attempts=0,login_locked_until=\'\' WHERE id=?',(global_password_hash(password),row['applicant_id']))
  c.execute('UPDATE global_recovery_tokens SET used_at=? WHERE id=?',(now(),row['id']))
 global_audit('applicant_password_reset','applicant',row['applicant_id'],row['purpose'])
 return redirect('/my-opportunities/login?reset=1')

@app.route('/my-opportunities/admin-recovery',methods=['GET','POST'])
@limiter.limit('5 per hour',methods=['POST'])
def global_applicant_admin_recovery():
 if request.method=='GET':return page('global-account-admin-recovery',error='',robots='noindex,nofollow',metaTitle='Administrator Recovery Code')
 account_id=safe(request.form.get('account_id'),40).upper();code=safe(request.form.get('recovery_code'),40);password=request.form.get('password') or '';confirm=request.form.get('password_confirm') or ''
 applicant=global_account_row(account_id)
 if not applicant or not applicant.get('admin_recovery_hash') or applicant.get('admin_recovery_expires_at','')<now() or not hmac.compare_digest(global_account_hash(code),applicant.get('admin_recovery_hash','')):return page('global-account-admin-recovery',error='The account ID or recovery code is invalid or expired.',robots='noindex,nofollow'),400
 if not global_password_valid(password) or password!=confirm:return page('global-account-admin-recovery',error='Use at least 12 characters and enter the same password twice.',robots='noindex,nofollow'),400
 with conn() as c:c.execute("UPDATE global_applicant_intakes SET password_hash=?,admin_recovery_hash='',admin_recovery_expires_at='',login_failed_attempts=0,login_locked_until='' WHERE id=?",(global_password_hash(password),applicant['id']))
 global_audit('applicant_password_reset','applicant',applicant['id'],'administrator-issued recovery code')
 return redirect('/my-opportunities/login?reset=1')

@app.post('/my-opportunities/payments/request')
def global_applicant_payment_request():
 applicant=current_global_applicant()
 if not applicant:return redirect('/my-opportunities/login')
 if not global_applicant_csrf_ok():return error_page('Session check failed','Reload your dashboard and try again.',403)
 plan=safe(request.form.get('plan_code'),20);flags=global_service_flags()
 first_activation=applicant.get('monitoring_status')=='awaiting_payment' and bool(applicant.get('admin_approved_at'))
 renewal=applicant.get('monitoring_status')=='active' and applicant.get('payment_state')=='confirmed' and (int(applicant.get('credits_used') or 0)>=int(applicant.get('credits_total') or 0) or applicant.get('monitoring_ends_at','')<=now())
 if plan not in GLOBAL_PLANS or not flags.get('plans_active') or not flags.get('study_active') or applicant.get('pathway') not in ('study','scholarship') or not (first_activation or renewal):
  return error_page('Plan activation unavailable','Your profile must be approved, or your current application credits must be used, before requesting another plan.',403)
 try:chosen=json.loads(applicant.get('preferred_countries_json') or '[]')
 except Exception:chosen=[]
 if len(chosen)>GLOBAL_PLANS[plan]['countries']:return error_page('Country selection exceeds this plan','Update your country preferences or choose a wider plan.',400)
 amount=int(global_setting('global_plan_'+plan+'_price',str(GLOBAL_PLANS[plan]['price'])))
 with conn() as c:
  existing=c.execute("SELECT request_reference FROM global_payment_requests WHERE applicant_id=? AND status IN ('requested','submitted') ORDER BY id DESC LIMIT 1",(applicant['id'],)).fetchone()
  if existing:return redirect('/my-opportunities/dashboard?payment='+quote_plus(existing['request_reference']))
 ref=global_intake_reference('PAY')
 with conn() as c:
  c.execute("INSERT INTO global_payment_requests(applicant_id,request_reference,plan_code,amount_kes,status,created_at) VALUES(?,?,?,?, 'requested',?)",(applicant['id'],ref,plan,amount,now()))
  c.execute("UPDATE global_applicant_intakes SET payment_state='requested',plan_code=? WHERE id=?",(plan,applicant['id']))
 global_audit('global_payment_request_created','payment',None,ref+' · '+str(amount))
 return redirect('/my-opportunities/dashboard?payment='+quote_plus(ref))

@app.post('/my-opportunities/payments/<int:payment_id>/submit-reference')
def global_applicant_payment_reference(payment_id):
 applicant=current_global_applicant()
 if not applicant:return redirect('/my-opportunities/login')
 if not global_applicant_csrf_ok():return error_page('Session check failed','Reload your dashboard and try again.',403)
 ref=safe(request.form.get('submitted_reference'),100);note=safe(request.form.get('applicant_note'),300)
 if len(ref)<4:return error_page('Enter your payment reference','Enter the transaction reference supplied by your payment provider.',400)
 with conn() as c:
  cur=c.execute("UPDATE global_payment_requests SET submitted_reference=?,applicant_note=?,status='submitted',submitted_at=? WHERE id=? AND applicant_id=? AND status IN ('requested','submitted')",(ref,note,now(),payment_id,applicant['id']))
  if not cur.rowcount:return error_page('Payment request unavailable','This payment request cannot be updated.',404)
 return redirect('/my-opportunities/dashboard?payment=submitted')

@app.post('/admin/global-opportunities/pricing')
def admin_global_pricing_save():
 r=admin_guard()
 if r:return r
 values={}
 for key,field,default in [('global_plan_basic_price','basic_price',600),('global_plan_vip_price','vip_price',1500),('global_plan_vvip_price','vvip_price',2500)]:
  try:values[key]=str(max(0,min(50000,int(request.form.get(field,default)))))
  except Exception:return error_page('Invalid plan price','Enter valid whole-number prices in Kenyan shillings.',400)
 try:values['global_monitoring_days']=str(max(30,min(365,int(request.form.get('monitoring_days','180')))));values['global_engine_interval_minutes']=str(max(15,min(1440,int(request.form.get('engine_interval','60')))))
 except Exception:return error_page('Invalid schedule','Enter valid monitoring days and engine interval.',400)
 with conn() as c:
  for key,value in values.items():c.execute('INSERT INTO site_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,value))
 global_audit('global_pricing_settings_updated','settings',None,json.dumps(values))
 return redirect('/admin/global-opportunities#settings')

@app.post('/admin/global-opportunities/partner-pricing')
def admin_global_partner_pricing_save():
 r=admin_guard()
 if r:return r
 values={}
 for key,field,default in [('global_partner_institution_fee','institution_fee',30000),('global_partner_sponsor_fee','sponsor_fee',25000),('global_partner_employer_fee','employer_fee',35000),('global_partner_licensed_agency_fee','licensed_agency_fee',50000)]:
  try: values[key]=str(max(0,min(1000000,int(request.form.get(field,default)))) )
  except Exception:return error_page('Invalid partner fee','Enter whole-number fees in Kenyan shillings.',400)
 with conn() as c:
  for key,value in values.items(): c.execute('INSERT INTO site_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,value))
 global_audit('partner_membership_pricing_updated','settings',None,json.dumps(values))
 return redirect('/admin/global-opportunities#settings')

@app.post('/admin/global-opportunities/applications/<int:request_id>/status')
def admin_global_application_status(request_id):
 r=admin_guard()
 if r:return r
 status=safe(request.form.get('status'),30);note=safe(request.form.get('admin_note'),500)
 if status not in ('received','reviewing','contacted','completed','declined'):return error_page('Invalid application request status','Choose a valid status.',400)
 with conn() as c:
  existing=c.execute('SELECT applicant_id,status FROM global_application_requests WHERE id=?',(request_id,)).fetchone()
  if not existing:return error_page('Request not found','This application assistance request does not exist.',404)
  cur=c.execute('UPDATE global_application_requests SET status=?,admin_note=?,updated_at=? WHERE id=?',(status,note,now(),request_id))
  if existing['status']!='declined' and status=='declined':c.execute('UPDATE global_applicant_intakes SET credits_used=MAX(0,credits_used-1) WHERE id=?',(existing['applicant_id'],))
  elif existing['status']=='declined' and status!='declined':c.execute('UPDATE global_applicant_intakes SET credits_used=credits_used+1 WHERE id=?',(existing['applicant_id'],))
 global_audit('application_assistance_status_changed','application_request',request_id,status)
 return redirect('/admin/global-opportunities#applications')

# -----------------------------------------------------------------------------
# Jobs, tutoring, digital classrooms and the KenyaSchools Assistant
# -----------------------------------------------------------------------------
def workforce_setting(key, fallback='0'):
 with conn() as c:
  row=c.execute('SELECT value FROM site_settings WHERE key=?',(key,)).fetchone()
 return str(row['value']) if row else str(fallback)

def workforce_json_list(value):
 try:
  data=json.loads(value or '[]')
  if isinstance(data,list): return [safe(x,100) for x in data if safe(x,100)]
 except Exception: pass
 return []

def workforce_list_input(value, maximum=16):
 values=[]
 for item in re.split(r'[,\n;|]+',safe(value,1600)):
  item=safe(item,100)
  if item and item.casefold() not in {x.casefold() for x in values}: values.append(item)
 return values[:maximum]

def workforce_account():
 account_id=session.get('workforceAccountId')
 if not account_id:return None
 with conn() as c:
  row=c.execute('SELECT * FROM workforce_accounts WHERE id=? AND account_status=\'active\'',(account_id,)).fetchone()
 if not row:
  session.pop('workforceAccountId',None); session.pop('workforceCsrfToken',None)
  return None
 return dict(row)

def workforce_csrf_ok():
 supplied=safe(request.form.get('_work_csrf'),100)
 expected=safe(session.get('workforceCsrfToken'),100)
 return bool(supplied and expected and hmac.compare_digest(supplied,expected))

def workforce_require(roles=None):
 account=workforce_account()
 if not account:
  return None,redirect('/jobs/account/login?next='+quote_plus(request.path))
 if roles and account['role'] not in roles:
  return account,error_page('This workspace is not available','Sign in with the account type that matches this service.',403)
 return account,None

def workforce_role_can_teach(account):
 if not account or account.get('role') not in ('teacher','ict_professional'):return False
 with conn() as c:
  profile=c.execute('SELECT review_status FROM workforce_profiles WHERE account_id=?',(account['id'],)).fetchone()
  teacher=c.execute('SELECT verification_status FROM teacher_profiles WHERE account_id=?',(account['id'],)).fetchone()
  if account['role']=='teacher':
   return bool(profile and profile['review_status']=='approved' and teacher and teacher['verification_status']=='approved')
  ict=c.execute('SELECT is_ict_educator,verification_status FROM ict_profiles WHERE account_id=?',(account['id'],)).fetchone()
 return bool(profile and profile['review_status']=='approved' and teacher and teacher['verification_status']=='approved' and ict and ict['is_ict_educator'] and ict['verification_status']=='approved')

def workforce_candidate_verified(account):
 if not account or account.get('role') not in ('teacher','ict_professional','education_professional'):
  return False
 with conn() as c:
  profile=c.execute('SELECT review_status FROM workforce_profiles WHERE account_id=?',(account['id'],)).fetchone()
  if not profile or profile['review_status']!='approved':return False
  if account['role']=='teacher':
   row=c.execute('SELECT verification_status FROM teacher_profiles WHERE account_id=?',(account['id'],)).fetchone()
  elif account['role']=='ict_professional':
   row=c.execute('SELECT verification_status FROM ict_profiles WHERE account_id=?',(account['id'],)).fetchone()
  else:
   row=c.execute('SELECT verification_status,group_slug FROM specialist_profiles WHERE account_id=?',(account['id'],)).fetchone()
   if not row or not row['group_slug']:
    row=c.execute('SELECT verification_status,NULL AS group_slug FROM education_profiles WHERE account_id=?',(account['id'],)).fetchone()
 return bool(row and row['verification_status']=='approved')

def workforce_slug_unique(base, table='workforce_profiles', column='public_slug'):
 base=slugify(base) or 'professional'
 candidate=base
 with conn() as c:
  counter=2
  while c.execute(f'SELECT 1 FROM {table} WHERE {column}=?',(candidate,)).fetchone():
   candidate=f'{base}-{counter}'; counter+=1
 return candidate

def workforce_job_slug(title):
 base=slugify(title) or 'job-opportunity'
 candidate=base
 with conn() as c:
  counter=2
  while c.execute('SELECT 1 FROM workforce_jobs WHERE slug=?',(candidate,)).fetchone():
   candidate=f'{base}-{counter}'; counter+=1
 return candidate

def workforce_profile_dict(account_id):
 with conn() as c:
  row=c.execute("""SELECT a.id,a.role,a.full_name,a.email,a.phone,a.created_at,
   p.headline,p.bio,p.county,p.town,p.public_slug,p.portfolio_url,p.experience_years,p.public_visible,p.review_status,
   tp.tsc_number,tp.qualification_summary,tp.subjects_json,tp.curricula_json,tp.levels_json,tp.teaching_modes_json,tp.special_needs_json,
   ip.specialisations_json,ip.skills_json,ip.is_ict_educator,
   edu.categories_json AS education_categories_json,edu.skills_json AS education_skills_json,edu.qualification_summary AS education_qualification_summary,edu.verification_status AS education_verification_status,
   sp.group_slug AS specialist_group_slug,sp.specialisations_json AS specialist_specialisations_json,sp.skills_json AS specialist_skills_json,sp.qualification_summary AS specialist_qualification_summary,sp.registration_reference AS specialist_registration_reference,sp.verification_status AS specialist_verification_status,
   ep.organisation_name,ep.website AS employer_website,ep.verification_status AS employer_verification
   FROM workforce_accounts a LEFT JOIN workforce_profiles p ON p.account_id=a.id
   LEFT JOIN teacher_profiles tp ON tp.account_id=a.id LEFT JOIN ict_profiles ip ON ip.account_id=a.id LEFT JOIN education_profiles edu ON edu.account_id=a.id LEFT JOIN specialist_profiles sp ON sp.account_id=a.id
   LEFT JOIN employer_profiles ep ON ep.account_id=a.id WHERE a.id=?""",(account_id,)).fetchone()
 return dict(row) if row else None

def workforce_settle_booking(c, booking_id):
 booking=c.execute("SELECT * FROM workforce_tutor_bookings WHERE id=? AND status='completed' AND payment_status='confirmed'",(booking_id,)).fetchone()
 if not booking:return
 c.execute("INSERT OR IGNORE INTO workforce_ledger_entries(entry_key,account_id,source_type,source_id,entry_type,amount_kes,memo,created_at) VALUES(?,?,?,?,?,?,?,?)",
  (f"booking:{booking_id}:teacher",booking['tutor_account_id'],'booking',booking_id,'teacher_earning',booking['teacher_amount_kes'],'Completed tutoring lesson',now()))
 c.execute("INSERT OR IGNORE INTO workforce_ledger_entries(entry_key,account_id,source_type,source_id,entry_type,amount_kes,memo,created_at) VALUES(?,?,?,?,?,?,?,?)",
  (f"booking:{booking_id}:platform",None,'booking',booking_id,'platform_commission',booking['platform_fee_kes'],'KenyaSchools tutoring commission',now()))

def workforce_job_public_row(row):
 item=dict(row)
 item['salary_label']=''
 if item.get('salary_min_kes') or item.get('salary_max_kes'):
  lo=item.get('salary_min_kes') or 0; hi=item.get('salary_max_kes') or 0
  if lo and hi:item['salary_label']=f"KES {lo:,}–{hi:,} per {item.get('salary_period') or 'month'}"
  elif lo:item['salary_label']=f"From KES {lo:,} per {item.get('salary_period') or 'month'}"
  elif hi:item['salary_label']=f"Up to KES {hi:,} per {item.get('salary_period') or 'month'}"
 return item

def workforce_active_jobs(where='', params=(), limit=60):
 with conn() as c:
  rows=c.execute("""SELECT j.*,e.organisation_name,e.website AS employer_website
   FROM workforce_jobs j JOIN employer_profiles e ON e.account_id=j.employer_account_id
   JOIN workforce_accounts a ON a.id=j.employer_account_id
   WHERE j.status='published' AND j.payment_status='confirmed'
   AND (j.expires_at='' OR j.expires_at>?) AND (j.application_deadline='' OR j.application_deadline>=date('now'))
   AND e.verification_status='verified' AND a.account_status='active' """+where+" ORDER BY CASE WHEN j.listing_plan='specialist' THEN 0 WHEN j.listing_plan='featured' THEN 1 ELSE 2 END,j.published_at DESC,j.id DESC LIMIT ?",(now(),*params,limit)).fetchall()
 return [workforce_job_public_row(r) for r in rows]

def workforce_public_tutors(where='',params=(),limit=60):
 with conn() as c:
  rows=c.execute("""SELECT a.id AS account_id,a.full_name,p.headline,p.bio,p.county,p.town,p.public_slug,p.portfolio_url,p.experience_years,
   tp.qualification_summary,tp.subjects_json,tp.curricula_json,tp.levels_json,tp.teaching_modes_json,tp.special_needs_json,
   GROUP_CONCAT(DISTINCT ts.subject) AS subjects_label,MIN(NULLIF(ts.hourly_rate_kes,0)) AS starting_rate_kes,
   COUNT(DISTINCT ts.id) AS services_count
   FROM tutor_services ts JOIN workforce_accounts a ON a.id=ts.provider_account_id
   JOIN workforce_profiles p ON p.account_id=a.id JOIN teacher_profiles tp ON tp.account_id=a.id
   WHERE a.account_status='active' AND p.review_status='approved' AND p.public_visible=1 AND tp.verification_status='approved' AND ts.status='published' """+where+" GROUP BY a.id ORDER BY p.experience_years DESC,a.full_name COLLATE NOCASE LIMIT ?",(*params,limit)).fetchall()
 return [dict(r) for r in rows]

@app.route('/jobs/account/register',methods=['GET','POST'])
@limiter.limit('6 per hour',methods=['POST'])
def workforce_register():
 if workforce_account():return redirect('/jobs/account')
 role=safe(request.values.get('role'),30)
 if role not in ('teacher','ict_professional','education_professional','employer','parent'):role='teacher'
 error=''
 if request.method=='POST':
  role=safe(request.form.get('role'),30)
  name=safe(request.form.get('full_name'),140); email=safe(request.form.get('email'),180).lower(); phone=safe(request.form.get('phone'),50)
  password=request.form.get('password') or ''; confirm=request.form.get('confirm_password') or ''
  if role not in ('teacher','ict_professional','education_professional','employer','parent'):error='Choose a valid account type.'
  elif len(name)<2 or '@' not in email or len(phone)<9:error='Enter your name, a valid email address and phone number.'
  elif len(password)<10:error='Use a password with at least 10 characters.'
  elif len(password.encode('utf-8'))>72:error='Use a password no longer than 72 UTF-8 bytes.'
  elif password!=confirm:error='The passwords do not match.'
  elif role=='parent' and request.form.get('guardian_consent')!='yes':error='Confirm that you are the parent or legal guardian managing this account.'
  elif role=='employer' and len(safe(request.form.get('organisation_name'),180))<2:error='Enter the organisation name.'
  else:
   try:
    with conn() as c:
     cur=c.execute('INSERT INTO workforce_accounts(role,full_name,email,phone,password_hash,created_at) VALUES(?,?,?,?,?,?)',(role,name,email,phone,bcrypt.hashpw(password.encode(),bcrypt.gensalt()).decode(),now()))
     account_id=cur.lastrowid
     if role in ('teacher','ict_professional','education_professional'):
      slug=workforce_slug_unique(name)
      c.execute("INSERT INTO workforce_profiles(account_id,headline,public_slug,updated_at) VALUES(?,?,?,?)",(account_id,'',slug,now()))
     if role=='teacher':c.execute('INSERT INTO teacher_profiles(account_id) VALUES(?)',(account_id,))
     if role=='ict_professional':c.execute('INSERT INTO ict_profiles(account_id) VALUES(?)',(account_id,))
     if role=='education_professional':
      c.execute('INSERT INTO education_profiles(account_id) VALUES(?)',(account_id,))
      c.execute('INSERT INTO specialist_profiles(account_id) VALUES(?)',(account_id,))
     if role=='employer':
      c.execute('INSERT INTO employer_profiles(account_id,organisation_name,registration_reference,website,county,industry) VALUES(?,?,?,?,?,?)',(account_id,safe(request.form.get('organisation_name'),180),safe(request.form.get('registration_reference'),120),safe_url(request.form.get('website')),safe(request.form.get('county'),80),safe(request.form.get('industry'),100)))
    try:app.session_interface.regenerate(session)
    except Exception:pass
    session['workforceAccountId']=account_id; session['workforceCsrfToken']=secrets.token_hex(32); session.permanent=True
    audit('workforce_account_created','workforce_account',account_id,role)
    return redirect('/jobs/account?welcome=1')
   except sqlite3.IntegrityError:
    error='An account already uses that email address or phone number. Sign in instead.'
 return page('workforce-auth',mode='register',role=role,error=error,robots='noindex,nofollow',metaTitle='Create a KenyaSchools Jobs Account',metaDescription='Register as a teacher, ICT professional, employer or parent on KenyaSchools.',canonical=current_site()+'/jobs/account/register')

@app.route('/jobs/account/login',methods=['GET','POST'])
@limiter.limit('8 per hour',methods=['POST'])
def workforce_login():
 if workforce_account():return redirect('/jobs/account')
 error=''
 if request.method=='POST':
  email=safe(request.form.get('email'),180).lower(); password=request.form.get('password') or ''
  if len(password.encode('utf-8'))>72: password=''
  with conn() as c:row=c.execute("SELECT * FROM workforce_accounts WHERE lower(email)=? AND account_status='active'",(email,)).fetchone()
  if row and bcrypt.checkpw(password.encode(),row['password_hash'].encode() if isinstance(row['password_hash'],str) else row['password_hash']):
   try:app.session_interface.regenerate(session)
   except Exception:pass
   session['workforceAccountId']=row['id']; session['workforceCsrfToken']=secrets.token_hex(32); session.permanent=True
   with conn() as c:c.execute('UPDATE workforce_accounts SET last_login_at=? WHERE id=?',(now(),row['id']))
   target=safe(request.form.get('next') or request.args.get('next'),300)
   if not target.startswith('/') or target.startswith('//'):target='/jobs/account'
   return redirect(target)
  error='Those sign-in details did not match an active account.'
 return page('workforce-auth',mode='login',role='teacher',error=error,next=safe(request.values.get('next'),300),robots='noindex,nofollow',metaTitle='Sign in | KenyaSchools Jobs & Learning',metaDescription='Sign in to your KenyaSchools employment and learning workspace.',canonical=current_site()+'/jobs/account/login')

@app.post('/jobs/account/logout')
def workforce_logout():
 account=workforce_account()
 if not account:return redirect('/jobs/account/login')
 if not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 session.pop('workforceAccountId',None); session.pop('workforceCsrfToken',None)
 return redirect('/jobs')

@app.get('/jobs/account')
def workforce_dashboard():
 account,denied=workforce_require()
 if denied:return denied
 profile=workforce_profile_dict(account['id'])
 if profile:
  for _source,_target in [('subjects_json','subjects_form'),('curricula_json','curricula_form'),('levels_json','levels_form'),('teaching_modes_json','teaching_modes_form'),('special_needs_json','special_needs_form'),('specialisations_json','specialisations_form'),('skills_json','skills_form'),('education_categories_json','education_categories_form'),('education_skills_json','education_skills_form'),('specialist_specialisations_json','specialist_specialisations_form'),('specialist_skills_json','specialist_skills_form')]:
   profile[_target]=', '.join(workforce_json_list(profile.get(_source)))
 with conn() as c:
  own_jobs=[dict(r) for r in c.execute('SELECT j.*, (SELECT COUNT(*) FROM workforce_applications x WHERE x.job_id=j.id) AS application_count FROM workforce_jobs j WHERE j.employer_account_id=? ORDER BY j.id DESC LIMIT 30',(account['id'],)).fetchall()] if account['role']=='employer' else []
  own_apps=[dict(r) for r in c.execute("SELECT a.*,j.title AS job_title,j.slug AS job_slug,j.category FROM workforce_applications a JOIN workforce_jobs j ON j.id=a.job_id WHERE a.applicant_account_id=? ORDER BY a.id DESC LIMIT 30",(account['id'],)).fetchall()] if account['role'] in ('teacher','ict_professional','education_professional') else []
  employer_apps=[dict(r) for r in c.execute("SELECT a.id,a.status,a.cover_note,a.portfolio_url,a.created_at,w.title AS job_title,w.id AS job_id,u.id AS candidate_id,u.full_name,u.email,u.phone,u.role AS candidate_role,p.headline,p.county,p.town,ip.specialisations_json,tp.subjects_json FROM workforce_applications a JOIN workforce_jobs w ON w.id=a.job_id JOIN workforce_accounts u ON u.id=a.applicant_account_id LEFT JOIN workforce_profiles p ON p.account_id=u.id LEFT JOIN ict_profiles ip ON ip.account_id=u.id LEFT JOIN teacher_profiles tp ON tp.account_id=u.id WHERE w.employer_account_id=? ORDER BY a.id DESC LIMIT 100",(account['id'],)).fetchall()] if account['role']=='employer' else []
  services=[dict(r) for r in c.execute('SELECT * FROM tutor_services WHERE provider_account_id=? ORDER BY id DESC',(account['id'],)).fetchall()] if account['role'] in ('teacher','ict_professional') else []
  bookings=[dict(r) for r in c.execute("SELECT b.*,a.full_name AS parent_name,a.phone AS parent_phone,s.title AS service_title FROM workforce_tutor_bookings b JOIN workforce_accounts a ON a.id=b.parent_account_id JOIN tutor_services s ON s.id=b.service_id WHERE b.tutor_account_id=? ORDER BY b.id DESC LIMIT 30",(account['id'],)).fetchall()] if account['role'] in ('teacher','ict_professional') else []
  parent_bookings=[dict(r) for r in c.execute("SELECT b.*,a.full_name AS tutor_name,s.title AS service_title FROM workforce_tutor_bookings b JOIN workforce_accounts a ON a.id=b.tutor_account_id JOIN tutor_services s ON s.id=b.service_id WHERE b.parent_account_id=? ORDER BY b.id DESC LIMIT 30",(account['id'],)).fetchall()] if account['role']=='parent' else []
  classrooms=[dict(r) for r in c.execute('SELECT cl.*,(SELECT COUNT(*) FROM learning_enrolments e WHERE e.classroom_id=cl.id AND e.status=\'active\') AS learner_count,(SELECT COUNT(*) FROM learning_assignments x WHERE x.classroom_id=cl.id) AS assignment_count FROM learning_classrooms cl WHERE cl.teacher_account_id=? ORDER BY cl.id DESC',(account['id'],)).fetchall()] if workforce_role_can_teach(account) else []
  parent_classes=[dict(r) for r in c.execute("SELECT e.*,cl.title,cl.subject,cl.level,cl.join_code,cl.teacher_account_id,a.full_name AS teacher_name FROM learning_enrolments e JOIN learning_classrooms cl ON cl.id=e.classroom_id JOIN workforce_accounts a ON a.id=cl.teacher_account_id WHERE e.parent_account_id=? ORDER BY e.id DESC",(account['id'],)).fetchall()] if account['role']=='parent' else []
  payouts=[dict(r) for r in c.execute('SELECT * FROM workforce_payout_requests WHERE teacher_account_id=? ORDER BY id DESC LIMIT 20',(account['id'],)).fetchall()] if account['role'] in ('teacher','ict_professional') else []
  earned=c.execute("SELECT COALESCE(SUM(amount_kes),0) FROM workforce_ledger_entries WHERE account_id=?",(account['id'],)).fetchone()[0] if account['role'] in ('teacher','ict_professional') else 0
  reserved=c.execute("SELECT COALESCE(SUM(amount_kes),0) FROM workforce_payout_requests WHERE teacher_account_id=? AND status IN ('pending','approved')",(account['id'],)).fetchone()[0] if account['role'] in ('teacher','ict_professional') else 0
  payments=[dict(r) for r in c.execute("SELECT * FROM workforce_payments WHERE payer_account_id=? ORDER BY id DESC LIMIT 20",(account['id'],)).fetchall()]
  employer=c.execute('SELECT * FROM employer_profiles WHERE account_id=?',(account['id'],)).fetchone() if account['role']=='employer' else None
  employer=dict(employer) if employer else None
  talent_received=[dict(r) for r in c.execute("SELECT tr.*,a.full_name AS employer_name,a.email AS employer_email,a.phone AS employer_phone,e.organisation_name FROM workforce_talent_requests tr JOIN workforce_accounts a ON a.id=tr.employer_account_id JOIN employer_profiles e ON e.account_id=a.id WHERE tr.professional_account_id=? ORDER BY tr.id DESC LIMIT 40",(account['id'],)).fetchall()] if account['role'] in ('ict_professional','education_professional') else []
  talent_sent=[dict(r) for r in c.execute("SELECT tr.*,p.headline,p.county,p.town,a.full_name AS professional_name,COALESCE(ip.specialisations_json,sp.specialisations_json,'[]') AS specialisations_json,COALESCE(sp.group_slug,'technology-and-digital') AS specialist_group_slug,a.email AS professional_email,a.phone AS professional_phone FROM workforce_talent_requests tr JOIN workforce_accounts a ON a.id=tr.professional_account_id JOIN workforce_profiles p ON p.account_id=a.id LEFT JOIN ict_profiles ip ON ip.account_id=a.id LEFT JOIN specialist_profiles sp ON sp.account_id=a.id WHERE tr.employer_account_id=? ORDER BY tr.id DESC LIMIT 40",(account['id'],)).fetchall()] if account['role']=='employer' else []
  for item in talent_received:
   if item['status']!='accepted':item['employer_email']='';item['employer_phone']=''
  for item in talent_sent:
   if item['status']!='accepted':item['professional_email']='';item['professional_phone']=''
 can_offer_tutoring=bool(account['role']=='teacher' or (profile and profile.get('is_ict_educator')))
 can_teach=workforce_role_can_teach(account)
 return page('workforce-dashboard',account=account,profile=profile,ownJobs=own_jobs,ownApplications=own_apps,employerApplications=employer_apps,services=services,bookings=bookings,parentBookings=parent_bookings,classrooms=classrooms,parentClasses=parent_classes,payouts=payouts,earned=max(0,int(earned or 0)),available=max(0,int(earned or 0)-int(reserved or 0)),payments=payments,employer=employer,talentReceived=talent_received,talentSent=talent_sent,canOfferTutoring=can_offer_tutoring,canTeach=can_teach,workCsrfToken=session.get('workforceCsrfToken',''),jobPrices={'basic':int(workforce_setting('workforce_job_basic_fee_kes','1000')),'featured':int(workforce_setting('workforce_job_featured_fee_kes','2000')),'specialist':int(workforce_setting('workforce_job_specialist_fee_kes','3500'))},specialistGroups=SPECIALIST_GROUPS,robots='noindex,nofollow',metaTitle='My KenyaSchools Workspace',metaDescription='Private employment, tutoring and learning workspace.',canonical=current_site()+'/jobs/account')

@app.post('/jobs/account/profile')
def workforce_profile_submit():
 account,denied=workforce_require(('teacher','ict_professional','education_professional'))
 if denied:return denied
 if not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 headline=safe(request.form.get('headline'),160); bio=safe(request.form.get('bio'),2400)
 county=safe(request.form.get('county'),80); town=safe(request.form.get('town'),100)
 portfolio=safe_url(request.form.get('portfolio_url'))
 try:experience=max(0,min(60,int(request.form.get('experience_years','0') or 0)))
 except ValueError:experience=0
 subjects=workforce_list_input(request.form.get('subjects')); curricula=workforce_list_input(request.form.get('curricula')); levels=workforce_list_input(request.form.get('levels'))
 modes=[m for m in workforce_list_input(request.form.get('teaching_modes')) if m in ('online','in_person')]
 if not modes:modes=['online']
 special_needs=workforce_list_input(request.form.get('special_needs'))
 is_educator=request.form.get('is_ict_educator')=='1'
 public_visible=1 if request.form.get('public_visible')=='1' else 0
 tsc=safe(request.form.get('tsc_number'),80); qualification=safe(request.form.get('qualification_summary'),500)
 specialisations=workforce_list_input(request.form.get('specialisations')); skills=workforce_list_input(request.form.get('skills'))
 education_categories=workforce_list_input(request.form.get('education_categories')); education_skills=workforce_list_input(request.form.get('education_skills'))
 specialist_group=safe(request.form.get('specialist_group'),80); specialist_specialisations=workforce_list_input(request.form.get('specialist_specialisations')); specialist_skills=workforce_list_input(request.form.get('specialist_skills')); specialist_registration=safe(request.form.get('specialist_registration_reference'),120)
 if len(bio)<40 or len(headline)<4:return redirect('/jobs/account?profile_error=1')
 if account['role']=='teacher' and (not subjects or not qualification):return redirect('/jobs/account?profile_error=2')
 if account['role']=='ict_professional' and is_educator and (not subjects or not qualification):return redirect('/jobs/account?profile_error=4')
 if account['role']=='ict_professional' and not specialisations:return redirect('/jobs/account?profile_error=3')
 if account['role']=='education_professional' and (specialist_group not in SPECIALIST_GROUP_BY_SLUG or specialist_group=='technology-and-digital' or not specialist_specialisations or not qualification):return redirect('/jobs/account?profile_error=5')
 if account['role']=='education_professional' and specialist_group=='architecture-and-design' and len(specialist_registration)<4:return redirect('/jobs/account?profile_error=6')
 profile=workforce_profile_dict(account['id']) or {}
 public_slug=profile.get('public_slug') or workforce_slug_unique(account['full_name'])
 with conn() as c:
  c.execute("""INSERT INTO workforce_profiles(account_id,headline,bio,county,town,public_slug,portfolio_url,experience_years,public_visible,review_status,updated_at)
   VALUES(?,?,?,?,?,?,?,?,?,'pending',?) ON CONFLICT(account_id) DO UPDATE SET headline=excluded.headline,bio=excluded.bio,county=excluded.county,town=excluded.town,portfolio_url=excluded.portfolio_url,experience_years=excluded.experience_years,review_status='pending',public_visible=excluded.public_visible,updated_at=excluded.updated_at""",
   (account['id'],headline,bio,county,town,public_slug,portfolio,experience,public_visible,now()))
  if account['role']=='teacher' or (account['role']=='ict_professional' and is_educator):
   c.execute("""INSERT INTO teacher_profiles(account_id,tsc_number,qualification_summary,subjects_json,curricula_json,levels_json,teaching_modes_json,special_needs_json,verification_status)
    VALUES(?,?,?,?,?,?,?,?, 'pending') ON CONFLICT(account_id) DO UPDATE SET tsc_number=excluded.tsc_number,qualification_summary=excluded.qualification_summary,subjects_json=excluded.subjects_json,curricula_json=excluded.curricula_json,levels_json=excluded.levels_json,teaching_modes_json=excluded.teaching_modes_json,special_needs_json=excluded.special_needs_json,verification_status='pending'""",
    (account['id'],tsc,qualification,json.dumps(subjects),json.dumps(curricula),json.dumps(levels),json.dumps(modes),json.dumps(special_needs)))
  if account['role']=='ict_professional':
   c.execute("""INSERT INTO ict_profiles(account_id,specialisations_json,skills_json,is_ict_educator,verification_status)
    VALUES(?,?,?,?, 'pending') ON CONFLICT(account_id) DO UPDATE SET specialisations_json=excluded.specialisations_json,skills_json=excluded.skills_json,is_ict_educator=excluded.is_ict_educator,verification_status='pending'""",
    (account['id'],json.dumps(specialisations),json.dumps(skills),1 if is_educator else 0))
   if account['role']=='ict_professional' and not is_educator:
    c.execute("UPDATE teacher_profiles SET verification_status='suspended' WHERE account_id=?",(account['id'],))
    c.execute("UPDATE tutor_services SET status='paused',updated_at=? WHERE provider_account_id=?",(now(),account['id']))
  if account['role']=='education_professional':
   c.execute("""INSERT INTO education_profiles(account_id,categories_json,skills_json,qualification_summary,verification_status)
    VALUES(?,?,?,?, 'pending') ON CONFLICT(account_id) DO UPDATE SET categories_json=excluded.categories_json,skills_json=excluded.skills_json,qualification_summary=excluded.qualification_summary,verification_status='pending'""",(account['id'],json.dumps(education_categories),json.dumps(education_skills),qualification))
   c.execute("""INSERT INTO specialist_profiles(account_id,group_slug,specialisations_json,skills_json,qualification_summary,registration_reference,verification_status)
    VALUES(?,?,?,?,?,?, 'pending') ON CONFLICT(account_id) DO UPDATE SET group_slug=excluded.group_slug,specialisations_json=excluded.specialisations_json,skills_json=excluded.skills_json,qualification_summary=excluded.qualification_summary,registration_reference=excluded.registration_reference,verification_status='pending'""",(account['id'],specialist_group,json.dumps(specialist_specialisations),json.dumps(specialist_skills or education_skills),qualification,specialist_registration))
  # Each listed tutoring subject becomes its own reviewed service.
  service_subjects=workforce_list_input(request.form.get('service_subject')) if (account['role']=='teacher' or is_educator) else []
  service_subjects=[x for x in service_subjects if len(x)<=100][:20]
  if account['role']=='teacher' or is_educator:
   if service_subjects:
    try:rate=max(0,min(50000,int(request.form.get('hourly_rate_kes','0') or 0)))
    except ValueError:rate=0
    try:group_rate=max(0,min(100000,int(request.form.get('group_rate_kes','0') or 0)))
    except ValueError:group_rate=0
    mode=safe(request.form.get('service_mode'),20)
    if mode not in ('online','in_person','both'):mode='online'
    service_title=safe(request.form.get('service_title'),140)
    service_description=safe(request.form.get('service_description'),800)
    for service_subject in service_subjects:
     service_title_for_subject=service_title or service_subject+' tutoring'
     existing_service=c.execute('SELECT id FROM tutor_services WHERE provider_account_id=? AND lower(subject)=lower(?) ORDER BY id DESC LIMIT 1',(account['id'],service_subject)).fetchone()
     values=(service_title_for_subject,service_subject,safe(request.form.get('service_curriculum'),100),safe(request.form.get('service_level'),100),mode,county,town,rate,group_rate,service_description,now())
     if existing_service:
      c.execute("UPDATE tutor_services SET title=?,subject=?,curriculum=?,level=?,delivery_mode=?,county=?,town=?,hourly_rate_kes=?,group_rate_kes=?,description=?,status='pending',updated_at=? WHERE id=?",values+(existing_service['id'],))
     else:
      c.execute("INSERT INTO tutor_services(provider_account_id,title,subject,curriculum,level,delivery_mode,county,town,hourly_rate_kes,group_rate_kes,description,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,'pending',?,?)",(account['id'],service_title_for_subject,service_subject,safe(request.form.get('service_curriculum'),100),safe(request.form.get('service_level'),100),mode,county,town,rate,group_rate,service_description,now(),now()))
    placeholders=','.join('?' for _ in service_subjects)
    c.execute(f"UPDATE tutor_services SET status='paused',updated_at=? WHERE provider_account_id=? AND lower(subject) NOT IN ({placeholders}) AND status IN ('published','pending')",(now(),account['id'],*[x.lower() for x in service_subjects]))
   else:
    c.execute("UPDATE tutor_services SET status='paused',updated_at=? WHERE provider_account_id=? AND status IN ('published','pending')",(now(),account['id']))
 audit('workforce_profile_submitted','workforce_account',account['id'],'Profile and qualifications submitted for review')
 return redirect('/jobs/account?profile_submitted=1')

@app.post('/jobs/account/payment-reference')
def workforce_payment_reference():
 account,denied=workforce_require()
 if denied:return denied
 if not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 try:payment_id=int(request.form.get('payment_id','0'))
 except ValueError:payment_id=0
 reference=safe(request.form.get('mpesa_reference'),80).upper().replace(' ','')
 if not payment_id or len(reference)<6:return redirect('/jobs/account?payment_error=1')
 with conn() as c:
  payment=c.execute("SELECT * FROM workforce_payments WHERE id=? AND payer_account_id=? AND status IN ('awaiting_reference','rejected')",(payment_id,account['id'])).fetchone()
  if not payment:abort(404)
  duplicate=c.execute('SELECT id FROM workforce_payments WHERE mpesa_reference=? AND id<>?',(reference,payment_id)).fetchone()
  if duplicate:return redirect('/jobs/account?payment_duplicate=1')
  c.execute("UPDATE workforce_payments SET mpesa_reference=?,status='submitted',submitted_at=? WHERE id=?",(reference,now(),payment_id))
 audit('workforce_payment_reference_submitted','workforce_payment',payment_id,reference)
 return redirect('/jobs/account?payment_submitted=1')

@app.post('/jobs/post')
@limiter.limit('10 per hour')
def workforce_post_job():
 account,denied=workforce_require(('employer',))
 if denied:return denied
 if not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 with conn() as c:employer=c.execute('SELECT * FROM employer_profiles WHERE account_id=?',(account['id'],)).fetchone()
 if not employer or employer['verification_status']!='verified':return redirect('/jobs/account?employer_verification=needed')
 title=safe(request.form.get('title'),150); category=safe(request.form.get('category'),30)
 description=safe(request.form.get('description'),5000)
 if category not in ('teaching','ict','education_support') or len(title)<5 or len(description)<80:return redirect('/jobs/account?job_error=1')
 plan=safe(request.form.get('listing_plan'),20)
 if plan not in ('basic','featured','specialist'):plan='basic'
 fee=int(workforce_setting({'basic':'workforce_job_basic_fee_kes','featured':'workforce_job_featured_fee_kes','specialist':'workforce_job_specialist_fee_kes'}[plan],{'basic':'1000','featured':'2000','specialist':'3500'}))
 try:
  salary_min=max(0,min(10000000,int(request.form.get('salary_min_kes','0') or 0)))
  salary_max=max(0,min(10000000,int(request.form.get('salary_max_kes','0') or 0)))
 except ValueError:return redirect('/jobs/account?job_error=1')
 if salary_min and salary_max and salary_max<salary_min:return redirect('/jobs/account?job_error=1')
 employment_type=safe(request.form.get('employment_type'),30)
 if employment_type not in ('Full-time','Part-time','Contract','Temporary','Internship','Freelance'):employment_type='Full-time'
 workplace=safe(request.form.get('workplace_type'),30)
 if workplace not in ('On-site','Hybrid','Remote'):workplace='On-site'
 county=safe(request.form.get('county'),80); town=safe(request.form.get('town'),100)
 if workplace!='Remote' and not (county or town):return redirect('/jobs/account?job_error=location')
 specialisation=safe(request.form.get('specialisation'),120)
 education_related=request.form.get('education_related')=='1'
 if category=='teaching':education_related=True
 slug=workforce_job_slug(title)
 try:
  with conn() as c:
   cur=c.execute("""INSERT INTO workforce_jobs(employer_account_id,title,slug,category,specialisation,education_related,employment_type,workplace_type,county,town,description,responsibilities,qualifications,salary_min_kes,salary_max_kes,salary_period,application_deadline,listing_plan,listing_fee_kes,payment_status,status,created_at,updated_at)
    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'awaiting_reference','pending_payment',?,?)""",
    (account['id'],title,slug,category,specialisation,1 if education_related else 0,employment_type,workplace,county,town,description,safe(request.form.get('responsibilities'),3000),safe(request.form.get('qualifications'),3000),salary_min,salary_max,safe(request.form.get('salary_period'),20) or 'month',safe(request.form.get('application_deadline'),20),plan,fee,now(),now()))
   job_id=cur.lastrowid
   payment_ref='KSJ'+secrets.token_hex(5).upper()
   c.execute("INSERT INTO workforce_payments(reference,payer_account_id,purpose,target_id,amount_kes,status,created_at) VALUES(?,?,'job_listing',?,?,'awaiting_reference',?)",(payment_ref,account['id'],job_id,fee,now()))
 except sqlite3.IntegrityError:
  return redirect('/jobs/account?job_error=1')
 audit('workforce_job_submitted','workforce_job',job_id,title+' · '+plan)
 return redirect('/jobs/account?job_submitted=1')

def render_workforce_seo_collection(*, kind, title, description, canonical, items, keywords=None, intro=None, min_indexable=3, related=None, as_of=None, category_label='', force_noindex=False, metrics=None):
 """Render a useful, server-side collection page from approved live inventory only."""
 items=list(items or [])
 indexable=(len(items)>=min_indexable and not force_noindex)
 schema_items=[]
 for item in items[:50]:
  label=item.get('title') or item.get('full_name') or item.get('name') or 'Listing'
  url=item.get('url') or item.get('profile_url') or item.get('href') or ''
  if url:schema_items.append({'@type':'ListItem','position':len(schema_items)+1,'name':label,'url':url})
 canonical_url=canonical.rstrip('/')
 data={'@context':'https://schema.org','@graph':[
  {'@type':'CollectionPage','@id':canonical_url+'#page','name':title,'description':description,'url':canonical_url,'numberOfItems':len(items),'mainEntity':{'@type':'ItemList','numberOfItems':len(schema_items),'itemListElement':schema_items}},
  {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Home','item':current_site()+'/'},{'@type':'ListItem','position':2,'name':title,'item':canonical_url}]}
 ]}
 return page('seo-collection',seoKind=kind,seoTitle=title,seoDescription=description,seoIntro=intro or description,
  seoItems=items,seoKeywords=keywords or [],seoRelated=related or [],seoCount=len(items),seoMetrics=metrics or [],seoAsOf=as_of or datetime.now(timezone.utc).date().isoformat(),
  canonical=canonical_url,robots='index,follow' if indexable else 'noindex,follow',structured_data=data,
  metaTitle=(title+' | KenyaSchools')[:65],metaDescription=(description+' Browse current reviewed listings on KenyaSchools.')[:160])

def workforce_county_by_slug(slug, source='profiles'):
 """Resolve a county slug against real approved public records; never trust arbitrary slugs."""
 if source=='jobs':
  sql="SELECT DISTINCT j.county AS county FROM workforce_jobs j JOIN employer_profiles e ON e.account_id=j.employer_account_id JOIN workforce_accounts a ON a.id=j.employer_account_id WHERE j.status='published' AND j.payment_status='confirmed' AND e.verification_status='verified' AND a.account_status='active' AND (j.expires_at='' OR j.expires_at>?) AND (j.application_deadline='' OR j.application_deadline>=date('now')) AND COALESCE(j.county,'')<>''"
  args=(now(),)
 elif source=='teachers':
  sql="SELECT DISTINCT p.county AS county FROM tutor_services ts JOIN workforce_profiles p ON p.account_id=ts.provider_account_id JOIN workforce_accounts a ON a.id=p.account_id JOIN teacher_profiles tp ON tp.account_id=a.id WHERE ts.status='published' AND p.review_status='approved' AND p.public_visible=1 AND tp.verification_status='approved' AND a.account_status='active' AND COALESCE(p.county,'')<>''"
  args=()
 else:
  sql="SELECT DISTINCT p.county AS county FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id LEFT JOIN ict_profiles ip ON ip.account_id=a.id LEFT JOIN specialist_profiles sp ON sp.account_id=a.id WHERE a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND COALESCE(p.county,'')<>'' AND ((a.role='ict_professional' AND ip.verification_status='approved') OR (a.role='education_professional' AND sp.verification_status='approved'))"
  args=()
 with conn() as c:
  rows=c.execute(sql,args).fetchall()
 for row in rows:
  name=row['county'] if isinstance(row,dict) or hasattr(row,'keys') else row[0]
  if slugify(name)==slug:return name
 return ''

SEO_JOB_CATEGORY_META={
 'teaching':{'label':'Teaching jobs','phrase':'teaching jobs in Kenya','desc':'Find current teaching vacancies in Kenyan schools and education organisations, including subject teaching, class teaching and education roles.'},
 'ict':{'label':'ICT jobs','phrase':'ICT jobs in Kenya','desc':'Find current ICT jobs in Kenya, including cybersecurity, software engineering, networking, cloud, data, IT support and digital technology roles.'},
 'education-support':{'label':'Education support jobs','phrase':'education support jobs in Kenya','desc':'Find current school and education support vacancies in administration, libraries, laboratories, counselling and school operations.'},
}

@app.get('/jobs')
def jobs_home():
 jobs=workforce_active_jobs(limit=40)
 counts={}
 with conn() as c:
  for category in ('teaching','ict','education_support'):
   counts[category]=c.execute("SELECT COUNT(*) FROM workforce_jobs j JOIN employer_profiles e ON e.account_id=j.employer_account_id JOIN workforce_accounts a ON a.id=j.employer_account_id WHERE j.status='published' AND j.payment_status='confirmed' AND (j.expires_at='' OR j.expires_at>?) AND (j.application_deadline='' OR j.application_deadline>=date('now')) AND e.verification_status='verified' AND a.account_status='active' AND j.category=?",(now(),category)).fetchone()[0]
  employers=c.execute("SELECT COUNT(*) FROM employer_profiles WHERE verification_status='verified'").fetchone()[0]
  job_county_links=[dict(r) for r in c.execute("""SELECT j.county,COUNT(*) AS n FROM workforce_jobs j JOIN employer_profiles e ON e.account_id=j.employer_account_id JOIN workforce_accounts a ON a.id=j.employer_account_id WHERE j.status='published' AND j.payment_status='confirmed' AND (j.expires_at='' OR j.expires_at>?) AND (j.application_deadline='' OR j.application_deadline>=date('now')) AND e.verification_status='verified' AND a.account_status='active' AND COALESCE(j.county,'')<>'' GROUP BY j.county HAVING COUNT(*)>=3 ORDER BY n DESC,j.county LIMIT 15""",(now(),)).fetchall()]
  for item in job_county_links:item['slug']=slugify(item['county'])
  job_type_links=[]
  for type_slug,type_label,type_value in [('internships','Internships','Internship'),('part-time','Part-time','Part-time'),('contract','Contract','Contract'),('freelance','Freelance','Freelance')]:
   n=c.execute("""SELECT COUNT(*) FROM workforce_jobs j JOIN employer_profiles e ON e.account_id=j.employer_account_id JOIN workforce_accounts a ON a.id=j.employer_account_id WHERE lower(j.employment_type)=lower(?) AND j.status='published' AND j.payment_status='confirmed' AND (j.expires_at='' OR j.expires_at>?) AND (j.application_deadline='' OR j.application_deadline>=date('now')) AND e.verification_status='verified' AND a.account_status='active'""",(type_value,now())).fetchone()[0]
   if n>=3:job_type_links.append({'label':type_label,'slug':type_slug,'count':n})
 data={'@context':'https://schema.org','@graph':[
  {'@type':'CollectionPage','name':'Jobs in Kenya | Teaching, ICT & Education Careers','url':current_site()+'/jobs','description':'Explore reviewed teaching, ICT and education-sector vacancies in Kenya. Apply directly through KenyaSchools.'},
  {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Home','item':current_site()+'/'},{'@type':'ListItem','position':2,'name':'Jobs','item':current_site()+'/jobs'}]}
 ]}
 return page('jobs-home',jobs=jobs,counts=counts,verifiedEmployers=employers,jobCountyLinks=job_county_links,jobTypeLinks=job_type_links,structured_data=data,canonical=current_site()+'/jobs',metaTitle='Jobs in Kenya | Teaching, ICT & Education Careers | KenyaSchools',metaDescription='Find teaching jobs, ICT vacancies and education-sector careers in Kenya. Explore verified employer listings and apply free.')

@app.get('/jobs/category/<category_slug>')
def jobs_category(category_slug):
 mapping={'teaching':'teaching','ict':'ict','education-support':'education_support'}
 category=mapping.get(category_slug)
 if not category:abort(404)
 filters=[]; params=[]
 county=safe(request.args.get('county'),80); q=safe(request.args.get('q'),100)
 if county:filters.append('j.county=?');params.append(county)
 if q:filters.append('(j.title LIKE ? OR j.specialisation LIKE ? OR j.description LIKE ?)');params.extend([f'%{q}%']*3)
 where=' AND '+' AND '.join(filters) if filters else ''
 jobs=workforce_active_jobs('AND j.category=?'+where,[category,*params],100)
 count=len(jobs); noindex=bool(request.args) or count<3
 labels={'teaching':'Teaching jobs in Kenya','ict':'ICT jobs in Kenya','education-support':'Education support jobs in Kenya'}
 titles={'teaching':'Teaching Jobs in Kenya | KenyaSchools','ict':'ICT Jobs in Kenya | KenyaSchools','education-support':'Education Support Jobs in Kenya | KenyaSchools'}
 description={'teaching':'Find reviewed teaching vacancies for teachers and education professionals in Kenya.','ict':'Explore cybersecurity, software engineering, networking, data, cloud and other ICT vacancies in Kenya.','education-support':'Find school administration, laboratory, library, counselling and other education-sector vacancies in Kenya.'}
 canonical=current_site()+'/jobs/category/'+category_slug
 schema={'@context':'https://schema.org','@graph':[
  {'@type':'CollectionPage','@id':canonical+'#page','name':labels[category_slug],'description':description[category_slug],'url':canonical,'numberOfItems':len(jobs),'mainEntity':{'@type':'ItemList','numberOfItems':len(jobs),'itemListElement':[{'@type':'ListItem','position':i+1,'name':job['title'],'url':current_site()+'/jobs/'+job['slug']} for i,job in enumerate(jobs[:50])]}},
  {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Home','item':current_site()+'/'},{'@type':'ListItem','position':2,'name':'Jobs','item':current_site()+'/jobs'},{'@type':'ListItem','position':3,'name':labels[category_slug],'item':canonical}]}
 ]}
 return page('jobs-category',jobs=jobs,category=category,label=labels[category_slug],county=county,q=q,robots='noindex,follow' if noindex else 'index,follow',structured_data=schema,canonical=canonical,metaTitle=titles[category_slug],metaDescription=description[category_slug])

@app.get('/jobs/teaching-jobs-kenya')
def seo_jobs_teaching_alias():
 return seo_jobs_category_alias('teaching')

@app.get('/jobs/ict-jobs-kenya')
def seo_jobs_ict_alias():
 return seo_jobs_category_alias('ict')

@app.get('/jobs/education-support-jobs-kenya')
def seo_jobs_education_alias():
 return seo_jobs_category_alias('education-support')

def seo_jobs_category_alias(category_slug):
 return redirect('/jobs/category/'+category_slug,301)

@app.get('/jobs/remote-jobs-kenya')
def seo_remote_jobs_kenya():
 jobs=workforce_active_jobs("AND (lower(j.workplace_type) LIKE '%remote%' OR lower(j.workplace_type) LIKE '%hybrid%')",[],100)
 items=[{**job,'url':current_site()+'/jobs/'+job['slug'],'summary':(job.get('organisation_name') or 'Verified employer')+' · '+(job.get('employment_type') or 'Role')} for job in jobs]
 return render_workforce_seo_collection(kind='jobs',title='Remote Jobs in Kenya',description='Explore currently published remote and hybrid vacancies open to Kenyan applicants. Review each employer, work arrangement and application deadline.',canonical=current_site()+'/jobs/remote-jobs-kenya',items=items,keywords=['remote jobs in Kenya','work from home jobs Kenya','hybrid jobs Kenya','online jobs in Kenya'],related=[('All ICT jobs','/jobs/category/ict'),('All jobs','/jobs')])

@app.get('/jobs/type/<type_slug>')
def seo_jobs_employment_type(type_slug):
 type_map={'internships':('Internship','Internship Opportunities in Kenya','Find current verified internship opportunities across teaching, ICT and education support.'),'part-time':('Part-time','Part-time Jobs in Kenya','Browse current verified part-time vacancies in teaching, ICT and education support.'),'contract':('Contract','Contract Jobs in Kenya','Find current fixed-term and contract vacancies from reviewed employers.'),'freelance':('Freelance','Freelance Jobs in Kenya','Explore current freelance and project-based roles published by verified employers.')}
 config=type_map.get(type_slug)
 if not config:abort(404)
 employment_type,title,description=config
 jobs=workforce_active_jobs('AND lower(j.employment_type)=lower(?)',[employment_type],100)
 items=[{**job,'title':job['title'],'url':current_site()+'/jobs/'+job['slug'],'summary':(job.get('organisation_name') or 'Verified employer')+' · '+(job.get('county') or job.get('workplace_type') or 'Kenya')} for job in jobs]
 return render_workforce_seo_collection(kind='jobs',title=title,description=description,canonical=current_site()+'/jobs/type/'+type_slug,items=items,keywords=[title.lower(),employment_type.lower()+' vacancies Kenya','apply for '+employment_type.lower()+' jobs Kenya'],related=[('All jobs','/jobs'),('ICT jobs','/jobs/category/ict'),('Teaching jobs','/jobs/category/teaching')])

@app.get('/jobs/<category_slug>/in/<county_slug>')
def seo_jobs_category_county(category_slug,county_slug):
 meta=SEO_JOB_CATEGORY_META.get(category_slug)
 if not meta:abort(404)
 county=workforce_county_by_slug(county_slug,'jobs')
 if not county:abort(404)
 category={'teaching':'teaching','ict':'ict','education-support':'education_support'}[category_slug]
 jobs=workforce_active_jobs('AND j.category=? AND lower(j.county)=lower(?)',[category,county],100)
 items=[{**job,'url':current_site()+'/jobs/'+job['slug'],'summary':(job.get('organisation_name') or 'Verified employer')+' · '+(job.get('employment_type') or 'Role')} for job in jobs]
 title=f"{meta['label']} in {county}, Kenya"
 return render_workforce_seo_collection(kind='jobs',title=title,description=f"Browse current verified {meta['label'].lower()} in {county}, Kenya. Review role requirements, employer details, work arrangements and application deadlines before applying.",canonical=current_site()+f'/jobs/{category_slug}/in/{county_slug}',items=items,keywords=[title,f'{meta["label"]} {county}',f'{meta["label"]} vacancies in {county}'],related=[('All '+meta['label'],'/jobs/category/'+category_slug),('Jobs in Kenya','/jobs')])

@app.get('/jobs/county/<county_slug>')
def seo_jobs_county(county_slug):
 county=workforce_county_by_slug(county_slug,'jobs')
 if not county:abort(404)
 jobs=workforce_active_jobs('AND lower(j.county)=lower(?)',[county],100)
 items=[{**job,'url':current_site()+'/jobs/'+job['slug'],'summary':(job.get('organisation_name') or 'Verified employer')+' · '+(job.get('employment_type') or 'Role')} for job in jobs]
 return render_workforce_seo_collection(kind='jobs',title=f'Jobs in {county}, Kenya',description=f'Explore current verified job vacancies in {county}, Kenya, including teaching, ICT and education support opportunities.',canonical=current_site()+f'/jobs/county/{county_slug}',items=items,keywords=[f'jobs in {county}',f'vacancies in {county}',f'careers in {county}'],related=[('Teaching jobs','/jobs/teaching-jobs-kenya'),('ICT jobs','/jobs/ict-jobs-kenya'),('All jobs','/jobs')])

@app.get('/jobs/<slug>')
def job_detail(slug):
 with conn() as c:
  row=c.execute("""SELECT j.*,e.organisation_name,e.website AS employer_website
   FROM workforce_jobs j JOIN employer_profiles e ON e.account_id=j.employer_account_id
   JOIN workforce_accounts a ON a.id=j.employer_account_id
   WHERE j.slug=? AND j.status='published' AND j.payment_status='confirmed' AND e.verification_status='verified' AND a.account_status='active' AND (j.expires_at='' OR j.expires_at>?) AND (j.application_deadline='' OR j.application_deadline>=date('now'))""",(slug,now())).fetchone()
 if not row:abort(404)
 item=workforce_job_public_row(row)
 detail_url=current_site()+'/jobs/'+slug
 description_parts=[]
 for section_title,section_text in [('About the role',item.get('description') or ''),('Responsibilities',item.get('responsibilities') or ''),('Qualifications',item.get('qualifications') or '')]:
  if section_text.strip():
   safe_text=html.escape(section_text).replace('\n','<br>')
   description_parts.append('<p><strong>'+section_title+'</strong><br>'+safe_text+'</p>')
 description_html=''.join(description_parts) or '<p>View the vacancy details and application requirements.</p>'
 employment_schema={'Full-time':'FULL_TIME','Part-time':'PART_TIME','Contract':'CONTRACTOR','Temporary':'TEMPORARY','Internship':'INTERN','Freelance':'CONTRACTOR'}
 schema_job={'@type':'JobPosting','title':item['title'],'description':description_html,'datePosted':(item.get('published_at') or item.get('created_at') or now())[:10],
  'employmentType':employment_schema.get(item.get('employment_type'), 'FULL_TIME'),'identifier':{'@type':'PropertyValue','name':item['organisation_name'],'value':str(item['id'])},
  'hiringOrganization':{'@type':'Organization','name':item['organisation_name']},
  'url':detail_url}
 valid_through=item.get('application_deadline') or item.get('expires_at') or ''
 if item.get('application_deadline') and item.get('expires_at'):
  try:
   valid_through=min(item['application_deadline'][:10],item['expires_at'][:10])
  except Exception:pass
 if valid_through:
  schema_job['validThrough']=valid_through[:10]
 schema_job['directApply']=True
 if item.get('employer_website'):
  schema_job['hiringOrganization']['sameAs']=item['employer_website']
 if item.get('workplace_type')=='Remote':
  schema_job['jobLocationType']='TELECOMMUTE'; schema_job['applicantLocationRequirements']={'@type':'Country','name':'Kenya'}
 else:
  schema_job['jobLocation']={'@type':'Place','address':{'@type':'PostalAddress','addressLocality':item.get('town') or item.get('county') or 'Kenya','addressRegion':item.get('county') or 'Kenya','addressCountry':'KE'}}
 if item.get('salary_min_kes') or item.get('salary_max_kes'):
  salary_value={'@type':'QuantitativeValue','unitText':{'hour':'HOUR','month':'MONTH','year':'YEAR'}.get(item.get('salary_period'),'MONTH')}
  if item.get('salary_min_kes'):salary_value['minValue']=item['salary_min_kes']
  if item.get('salary_max_kes'):salary_value['maxValue']=item['salary_max_kes']
  schema_job['baseSalary']={'@type':'MonetaryAmount','currency':'KES','value':salary_value}
 data={'@context':'https://schema.org','@graph':[schema_job,{'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Home','item':current_site()+'/'},{'@type':'ListItem','position':2,'name':'Jobs','item':current_site()+'/jobs'},{'@type':'ListItem','position':3,'name':item['title'],'item':detail_url}]}]}
 account=workforce_account(); can_apply=False
 if account and workforce_candidate_verified(account):
  if account['role']=='teacher':can_apply=item['category'] in ('teaching','education_support')
  elif account['role']=='education_professional':can_apply=item['category']=='education_support'
  elif account['role']=='ict_professional':
   with conn() as c:ict=c.execute('SELECT is_ict_educator FROM ict_profiles WHERE account_id=?',(account['id'],)).fetchone()
   can_apply=item['category']=='ict' and (not bool(ict and ict['is_ict_educator']) or bool(item.get('education_related')))
 return page('job-detail',job=item,descriptionHtml=description_html,account=account,canApply=can_apply,structured_data=data,canonical=detail_url,metaTitle=item['title']+' | '+item['organisation_name']+' | KenyaSchools',metaDescription=(item['description'][:150]+'…') if len(item['description'])>150 else item['description'])

@app.post('/jobs/<slug>/apply')
@limiter.limit('12 per hour')
def workforce_apply_job(slug):
 account,denied=workforce_require(('teacher','ict_professional','education_professional'))
 if denied:return denied
 if not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 if not workforce_candidate_verified(account):return error_page('Profile verification required','Complete your professional profile and wait for KenyaSchools verification before applying.',403)
 with conn() as c:
  job=c.execute("SELECT * FROM workforce_jobs WHERE slug=? AND status='published' AND payment_status='confirmed' AND (expires_at='' OR expires_at>?) AND (application_deadline='' OR application_deadline>=date('now'))",(slug,now())).fetchone()
  if not job:abort(404)
  allowed=(job['category'] in ('teaching','education_support') and account['role']=='teacher') or (job['category']=='education_support' and account['role']=='education_professional')
  if account['role']=='ict_professional':
   ict=c.execute('SELECT is_ict_educator FROM ict_profiles WHERE account_id=?',(account['id'],)).fetchone()
   is_educator=bool(ict and ict['is_ict_educator'])
   allowed=(job['category']=='ict' and (bool(job['education_related']) if is_educator else True))
  if not allowed:return error_page('This vacancy does not match your account','Review the vacancy category and your professional account type.',403)
  note=safe(request.form.get('cover_note'),1800); portfolio=safe_url(request.form.get('portfolio_url'))
  try:
   c.execute('INSERT INTO workforce_applications(job_id,applicant_account_id,cover_note,portfolio_url,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)',(job['id'],account['id'],note,portfolio,'submitted',now(),now()))
  except sqlite3.IntegrityError:return redirect('/jobs/'+slug+'?applied=already')
  application_id=c.execute('SELECT id FROM workforce_applications WHERE job_id=? AND applicant_account_id=?',(job['id'],account['id'])).fetchone()['id']
 audit('workforce_job_application','workforce_application',application_id,slug)
 return redirect('/jobs/'+slug+'?applied=1')

@app.post('/jobs/account/applications/<int:application_id>/status')
def workforce_application_status(application_id):
 account,denied=workforce_require(('employer',))
 if denied:return denied
 if not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 status=safe(request.form.get('status'),30)
 if status not in ('reviewing','shortlisted','interview','offered','rejected'):return error_page('Invalid application status','Choose a valid hiring status.')
 with conn() as c:
  row=c.execute('SELECT a.id,j.title FROM workforce_applications a JOIN workforce_jobs j ON j.id=a.job_id WHERE a.id=? AND j.employer_account_id=?',(application_id,account['id'])).fetchone()
  if not row:abort(404)
  c.execute('UPDATE workforce_applications SET status=?,updated_at=? WHERE id=?',(status,now(),application_id))
 audit('workforce_application_status','workforce_application',application_id,status)
 return redirect('/jobs/account#applications')

@app.get('/professionals/ict')
def ict_professionals_home():
 q=safe(request.args.get('q'),100); specialisation=safe(request.args.get('specialisation'),100); county=safe(request.args.get('county'),80)
 filters=[];params=[]
 if q:filters.append('(a.full_name LIKE ? OR p.headline LIKE ? OR ip.specialisations_json LIKE ? OR ip.skills_json LIKE ?)');params.extend([f'%{q}%']*4)
 if specialisation:filters.append('ip.specialisations_json LIKE ?');params.append(f'%{specialisation}%')
 if county:filters.append('p.county=?');params.append(county)
 where=' AND '+' AND '.join(filters) if filters else ''
 base="""FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id JOIN ict_profiles ip ON ip.account_id=a.id
  WHERE a.role='ict_professional' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND ip.verification_status='approved' """
 with conn() as c:
  professionals=[dict(r) for r in c.execute("SELECT a.id AS account_id,a.full_name,p.headline,p.bio,p.county,p.town,p.public_slug,p.experience_years,p.portfolio_url,ip.specialisations_json,ip.skills_json "+base+where+" ORDER BY p.experience_years DESC,a.full_name COLLATE NOCASE LIMIT 100",params).fetchall()]
  for person in professionals: person['specialisations']=workforce_json_list(person.get('specialisations_json'))
  specialisations=[r['specialisation'] for r in c.execute("SELECT DISTINCT value AS specialisation FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id JOIN ict_profiles ip ON ip.account_id=a.id JOIN json_each(ip.specialisations_json) WHERE a.role='ict_professional' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND ip.verification_status='approved' ORDER BY value COLLATE NOCASE").fetchall()]
  counties=[r['county'] for r in c.execute("SELECT DISTINCT p.county FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id JOIN ict_profiles ip ON ip.account_id=a.id WHERE a.role='ict_professional' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND ip.verification_status='approved' AND COALESCE(p.county,'')<>'' ORDER BY p.county").fetchall()]
 data={'@context':'https://schema.org','@type':'CollectionPage','name':'ICT Professionals in Kenya','url':current_site()+'/professionals/ict','description':'Discover approved, public ICT professional profiles in Kenya by specialisation and location.'}
 noindex=bool(request.args) or len(professionals)==0
 return page('ict-professionals-home',professionals=professionals,q=q,specialisation=specialisation,county=county,specialisations=specialisations,counties=counties,structured_data=data,robots='noindex,follow' if noindex else 'index,follow',canonical=current_site()+'/professionals/ict',metaTitle='Find ICT Professionals in Kenya | KenyaSchools',metaDescription='Discover reviewed cybersecurity, software engineering, AI, networking, data and cloud professionals in Kenya.')

@app.get('/professionals/ict/<slug>')
def ict_professional_detail(slug):
 with conn() as c:
  row=c.execute("""SELECT a.id AS account_id,a.full_name,p.headline,p.bio,p.county,p.town,p.public_slug,p.experience_years,p.portfolio_url,ip.specialisations_json,ip.skills_json
   FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id JOIN ict_profiles ip ON ip.account_id=a.id
   WHERE p.public_slug=? AND a.role='ict_professional' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND ip.verification_status='approved'""",(slug,)).fetchone()
 if not row:abort(404)
 profile=dict(row);profile['specialisations']=workforce_json_list(profile['specialisations_json']);profile['skills']=workforce_json_list(profile['skills_json'])
 account=workforce_account(); employer_verified=False
 if account and account['role']=='employer':
  with conn() as c:employer_verified=bool(c.execute("SELECT 1 FROM employer_profiles WHERE account_id=? AND verification_status='verified'",(account['id'],)).fetchone())
 person={'@type':'Person','name':profile['full_name'],'jobTitle':profile.get('headline') or 'ICT professional','description':profile.get('bio',''),'url':current_site()+'/professionals/ict/'+slug,'knowsAbout':profile['specialisations']+profile['skills']}
 data={'@context':'https://schema.org','@graph':[person,{'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Home','item':current_site()+'/'},{'@type':'ListItem','position':2,'name':'ICT professionals','item':current_site()+'/professionals/ict'},{'@type':'ListItem','position':3,'name':profile['full_name'],'item':current_site()+'/professionals/ict/'+slug}]}]}
 return page('ict-professional-detail',profile=profile,account=account,employerVerified=employer_verified,structured_data=data,canonical=current_site()+'/professionals/ict/'+slug,metaTitle=profile['full_name']+' | '+', '.join(profile['specialisations'][:2])+' | KenyaSchools',metaDescription=(profile.get('headline') or 'ICT professional')+' · '+', '.join(profile['specialisations'][:4])+' · '+(profile.get('county') or 'Kenya'))

@app.post('/professionals/ict/<slug>/contact')
@limiter.limit('8 per hour')
def ict_professional_contact(slug):
 account,denied=workforce_require(('employer',))
 if denied:return denied
 if not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 with conn() as c:
  employer=c.execute("SELECT verification_status FROM employer_profiles WHERE account_id=?",(account['id'],)).fetchone()
  if not employer or employer['verification_status']!='verified':return error_page('Employer verification required','Verify your organisation before contacting professionals.',403)
  professional=c.execute("SELECT a.id FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id JOIN ict_profiles ip ON ip.account_id=a.id WHERE p.public_slug=? AND a.role='ict_professional' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND ip.verification_status='approved'",(slug,)).fetchone()
  if not professional:abort(404)
  role_title=safe(request.form.get('role_title'),140);message=safe(request.form.get('message'),1200)
  if len(message)<20:return redirect('/professionals/ict/'+slug+'?request_error=1')
  c.execute("INSERT INTO workforce_talent_requests(professional_account_id,employer_account_id,role_title,message,status,created_at,updated_at) VALUES(?,?,?,?, 'pending',?,?) ON CONFLICT(professional_account_id,employer_account_id) DO UPDATE SET role_title=excluded.role_title,message=excluded.message,status='pending',updated_at=excluded.updated_at",(professional['id'],account['id'],role_title,message,now(),now()))
  request_id=c.execute('SELECT id FROM workforce_talent_requests WHERE professional_account_id=? AND employer_account_id=?',(professional['id'],account['id'])).fetchone()['id']
 audit('ict_talent_contact_requested','workforce_talent_request',request_id,slug)
 return redirect('/jobs/account?talent_request=sent')

@app.post('/jobs/account/talent-requests/<int:request_id>/status')
def workforce_talent_request_status(request_id):
 account,denied=workforce_require(('ict_professional','education_professional'))
 if denied:return denied
 if not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 status=safe(request.form.get('status'),20)
 if status not in ('accepted','declined'):return error_page('Invalid request status','Choose accept or decline.')
 with conn() as c:
  row=c.execute('SELECT id,employer_account_id FROM workforce_talent_requests WHERE id=? AND professional_account_id=?',(request_id,account['id'])).fetchone()
  if not row:abort(404)
  c.execute('UPDATE workforce_talent_requests SET status=?,updated_at=? WHERE id=?',(status,now(),request_id))
 audit('ict_talent_request_response','workforce_talent_request',request_id,status)
 return redirect('/jobs/account#talent-requests')

@app.get('/specialist-hiring')
def specialist_hiring_home():
 q=safe(request.args.get('q'),100); county=safe(request.args.get('county'),80)
 cards=[]; total=0
 with conn() as c:
  for group in SPECIALIST_GROUPS:
   if group['slug']=='technology-and-digital':
    count=c.execute("SELECT COUNT(DISTINCT p.account_id) FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id JOIN ict_profiles ip ON ip.account_id=a.id WHERE a.role='ict_professional' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND ip.verification_status='approved'").fetchone()[0]
    href='/professionals/ict'
   else:
    count=c.execute("SELECT COUNT(DISTINCT p.account_id) FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id JOIN specialist_profiles sp ON sp.account_id=a.id WHERE a.role='education_professional' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND sp.verification_status='approved' AND sp.group_slug=?",(group['slug'],)).fetchone()[0]
    href='/specialist-hiring/'+group['slug']
   cards.append({**group,'count':count,'href':href}); total+=count
 profiles=[]
 if q or county:
  # Search across both ICT and specialist professionals, but never expose contact fields.
  with conn() as c:
   rows=c.execute("""SELECT a.id AS account_id,a.role AS candidate_role,a.full_name,p.headline,p.bio,p.county,p.town,p.public_slug,p.experience_years,
    COALESCE(sp.group_slug,'technology-and-digital') AS group_slug,COALESCE(ip.specialisations_json,sp.specialisations_json,'[]') AS specialisations_json,
    COALESCE(ip.skills_json,sp.skills_json,'[]') AS skills_json
    FROM workforce_accounts a JOIN workforce_profiles p ON p.account_id=a.id
    LEFT JOIN ict_profiles ip ON ip.account_id=a.id LEFT JOIN specialist_profiles sp ON sp.account_id=a.id
    WHERE a.account_status='active' AND p.public_visible=1 AND p.review_status='approved'
    AND ((a.role='ict_professional' AND ip.verification_status='approved') OR (a.role='education_professional' AND sp.verification_status='approved' AND sp.group_slug<>'technology-and-digital'))
    AND (?='' OR p.county=?) AND (?='' OR a.full_name LIKE ? OR p.headline LIKE ? OR COALESCE(ip.specialisations_json,sp.specialisations_json,'') LIKE ? OR COALESCE(ip.skills_json,sp.skills_json,'') LIKE ?)
    ORDER BY p.experience_years DESC,a.full_name COLLATE NOCASE LIMIT 80""",(county,county,q,f'%{q}%',f'%{q}%',f'%{q}%',f'%{q}%')).fetchall()
   profiles=[dict(r) for r in rows]
  for profile in profiles:
   profile['specialisations']=workforce_json_list(profile.get('specialisations_json'))
   profile['group_label']=SPECIALIST_GROUP_BY_SLUG.get(profile.get('group_slug'),{'label':'Technology & Digital'})['label'];profile['profile_url']=('/professionals/ict/' if profile.get('candidate_role')=='ict_professional' else '/specialist-hiring/profile/')+profile['public_slug']
  counts_count=len(profiles)
 else:counts_count=0
 with conn() as c:
  county_links=[dict(r) for r in c.execute("""SELECT p.county,COUNT(DISTINCT p.account_id) AS n FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id LEFT JOIN ict_profiles ip ON ip.account_id=a.id LEFT JOIN specialist_profiles sp ON sp.account_id=a.id WHERE a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND COALESCE(p.county,'')<>'' AND ((a.role='ict_professional' AND ip.verification_status='approved') OR (a.role='education_professional' AND sp.verification_status='approved')) GROUP BY p.county HAVING COUNT(DISTINCT p.account_id)>=3 ORDER BY n DESC,p.county LIMIT 15""",).fetchall()]
  for item in county_links:item['slug']=slugify(item['county'])
  counties=[r['county'] for r in county_links]
 data={'@context':'https://schema.org','@type':'CollectionPage','name':'Find Approved Specialists in Kenya','url':current_site()+'/specialist-hiring','description':'Discover reviewed professionals in technology, architecture, creative media, marketing, management, finance, procurement and other specialist fields.'}
 return page('specialist-hiring-home',groups=cards,profiles=profiles,q=q,county=county,counties=counties,countyLinks=county_links,total=total,robots='noindex,follow' if request.args or total<3 else 'index,follow',structured_data=data,canonical=current_site()+'/specialist-hiring',metaTitle='Specialist Hiring in Kenya | Find Approved Professionals | KenyaSchools',metaDescription='Find reviewed ICT, architecture, creative media, marketing, project, HR, finance, procurement and data professionals in Kenya.')

@app.get('/specialist-hiring/<category_slug>')
def specialist_hiring_category(category_slug):
 group=SPECIALIST_GROUP_BY_SLUG.get(category_slug)
 if not group:abort(404)
 if category_slug=='technology-and-digital':return redirect('/professionals/ict',301)
 q=safe(request.args.get('q'),100); county=safe(request.args.get('county'),80)
 with conn() as c:
  rows=c.execute("""SELECT a.id AS account_id,a.full_name,p.headline,p.bio,p.county,p.town,p.public_slug,p.experience_years,p.portfolio_url,
   sp.specialisations_json,sp.skills_json,sp.qualification_summary
   FROM workforce_accounts a JOIN workforce_profiles p ON p.account_id=a.id JOIN specialist_profiles sp ON sp.account_id=a.id
   WHERE a.role='education_professional' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved'
   AND sp.verification_status='approved' AND sp.group_slug=? AND (?='' OR p.county=?)
   AND (?='' OR a.full_name LIKE ? OR p.headline LIKE ? OR sp.specialisations_json LIKE ? OR sp.skills_json LIKE ?)
   ORDER BY p.experience_years DESC,a.full_name COLLATE NOCASE LIMIT 100""",(category_slug,county,county,q,f'%{q}%',f'%{q}%',f'%{q}%',f'%{q}%')).fetchall()
  profiles=[dict(r) for r in rows]
  counties=[r[0] for r in c.execute("SELECT DISTINCT p.county FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id JOIN specialist_profiles sp ON sp.account_id=a.id WHERE a.role='education_professional' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND sp.verification_status='approved' AND sp.group_slug=? AND COALESCE(p.county,'')<>'' ORDER BY p.county",(category_slug,)).fetchall()]
 for profile in profiles:
  profile['specialisations']=workforce_json_list(profile.get('specialisations_json'));profile['skills']=workforce_json_list(profile.get('skills_json'))
 canonical=current_site()+'/specialist-hiring/'+category_slug
 structured={'@context':'https://schema.org','@type':'CollectionPage','name':group['label']+' Professionals in Kenya','description':group['description'],'url':canonical}
 return page('specialist-hiring-category',group=group,profiles=profiles,q=q,county=county,counties=counties,robots='noindex,follow' if request.args or len(profiles)<3 else 'index,follow',structured_data=structured,canonical=canonical,metaTitle=group['label']+' Professionals in Kenya | KenyaSchools',metaDescription='Find reviewed '+group['label'].lower()+' professionals in Kenya. Browse specialisations, skills and locations.')

@app.get('/specialist-hiring/county/<county_slug>')
def seo_specialist_county_all(county_slug):
 county=workforce_county_by_slug(county_slug,'specialists')
 if not county:abort(404)
 with conn() as c:
  rows=c.execute("""SELECT a.full_name,a.role AS candidate_role,p.headline,p.county,p.public_slug,p.experience_years,
   COALESCE(sp.group_slug,'technology-and-digital') AS group_slug,
   COALESCE(ip.specialisations_json,sp.specialisations_json,'[]') AS specialisations_json
   FROM workforce_accounts a JOIN workforce_profiles p ON p.account_id=a.id
   LEFT JOIN ict_profiles ip ON ip.account_id=a.id LEFT JOIN specialist_profiles sp ON sp.account_id=a.id
   WHERE a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND lower(p.county)=lower(?)
   AND ((a.role='ict_professional' AND ip.verification_status='approved') OR (a.role='education_professional' AND sp.verification_status='approved'))
   ORDER BY p.experience_years DESC,a.full_name COLLATE NOCASE LIMIT 100""",(county,)).fetchall()
 items=[]
 for row in rows:
  person=dict(row); group=SPECIALIST_GROUP_BY_SLUG.get(person['group_slug'],{'label':'Technology & Digital'})
  profile_url=('/professionals/ict/' if person['candidate_role']=='ict_professional' else '/specialist-hiring/profile/')+person['public_slug']
  skills=workforce_json_list(person.get('specialisations_json'))
  items.append({**person,'title':person['full_name'],'url':current_site()+profile_url,'summary':group['label']+' · '+', '.join(skills[:3])})
 title=f'Approved Specialists and Professionals in {county}'
 return render_workforce_seo_collection(kind='specialists',title=title,description=f'Find reviewed, opted-in professionals in {county}, Kenya across technology, architecture, design, media, marketing, finance, operations and other non-clinical specialist fields.',canonical=current_site()+'/specialist-hiring/county/'+county_slug,items=items,keywords=[f'specialists in {county}',f'professionals for hire {county}',f'hire a professional in {county}'],related=[('All specialist hiring','/specialist-hiring'),('ICT professionals','/professionals/ict')])

@app.get('/specialist-hiring/<category_slug>/in/<county_slug>')
def seo_specialist_county(category_slug,county_slug):
 group=SPECIALIST_GROUP_BY_SLUG.get(category_slug)
 if not group:abort(404)
 county=workforce_county_by_slug(county_slug,'specialists')
 if not county:abort(404)
 if category_slug=='technology-and-digital':
  with conn() as c:
   rows=c.execute("""SELECT a.full_name,p.headline,p.county,p.public_slug,p.experience_years,ip.specialisations_json AS specialisations_json
    FROM workforce_accounts a JOIN workforce_profiles p ON p.account_id=a.id JOIN ict_profiles ip ON ip.account_id=a.id
    WHERE a.role='ict_professional' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND ip.verification_status='approved' AND lower(p.county)=lower(?) ORDER BY p.experience_years DESC LIMIT 100""",(county,)).fetchall()
  profiles=[dict(r) for r in rows]; prefix='/professionals/ict/'
 else:
  with conn() as c:
   rows=c.execute("""SELECT a.full_name,p.headline,p.county,p.public_slug,p.experience_years,sp.specialisations_json
    FROM workforce_accounts a JOIN workforce_profiles p ON p.account_id=a.id JOIN specialist_profiles sp ON sp.account_id=a.id
    WHERE a.role='education_professional' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND sp.verification_status='approved' AND sp.group_slug=? AND lower(p.county)=lower(?) ORDER BY p.experience_years DESC LIMIT 100""",(category_slug,county)).fetchall()
  profiles=[dict(r) for r in rows]; prefix='/specialist-hiring/profile/'
 items=[]
 for person in profiles:
  specs=workforce_json_list(person.get('specialisations_json'))
  items.append({**person,'title':person['full_name'],'url':current_site()+prefix+person['public_slug'],'summary':(person.get('headline') or group['label'])+' · '+', '.join(specs[:3])})
 title=f'{group["label"]} in {county}, Kenya'
 return render_workforce_seo_collection(kind='specialists',title=title,description=f'Find reviewed {group["label"].lower()} professionals in {county}, Kenya. Browse opt-in profiles, specialisations and professional experience.',canonical=current_site()+f'/specialist-hiring/{category_slug}/in/{county_slug}',items=items,keywords=[title,f'hire {group["label"].lower()} {county}',f'{group["label"].lower()} professionals in {county}'],related=[('All '+group['label'],'/specialist-hiring/'+category_slug),('All specialist hiring','/specialist-hiring')])

@app.get('/specialist-hiring/profile/<slug>')
def specialist_hiring_profile(slug):
 with conn() as c:
  row=c.execute("""SELECT a.id AS account_id,a.full_name,p.headline,p.bio,p.county,p.town,p.public_slug,p.experience_years,p.portfolio_url,
   sp.group_slug,sp.specialisations_json,sp.skills_json,sp.qualification_summary
   FROM workforce_accounts a JOIN workforce_profiles p ON p.account_id=a.id JOIN specialist_profiles sp ON sp.account_id=a.id
   WHERE a.role='education_professional' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND sp.verification_status='approved' AND p.public_slug=?""",(slug,)).fetchone()
 if not row:abort(404)
 profile=dict(row);profile['specialisations']=workforce_json_list(profile.get('specialisations_json'));profile['skills']=workforce_json_list(profile.get('skills_json'));profile['group']=SPECIALIST_GROUP_BY_SLUG.get(profile['group_slug'],{'label':'Professional services'})
 account=workforce_account(); employer_verified=False
 if account and account['role']=='employer':
  with conn() as c:employer_verified=bool(c.execute("SELECT 1 FROM employer_profiles WHERE account_id=? AND verification_status='verified'",(account['id'],)).fetchone())
 canonical=current_site()+'/specialist-hiring/profile/'+slug
 data={'@context':'https://schema.org','@type':'Person','name':profile['full_name'],'jobTitle':profile.get('headline') or profile['group']['label'],'description':profile.get('bio',''),'url':canonical,'knowsAbout':profile['specialisations']+profile['skills']}
 return page('specialist-hiring-profile',profile=profile,account=account,employerVerified=employer_verified,structured_data=data,canonical=canonical,metaTitle=profile['full_name']+' | '+profile['group']['label']+' | KenyaSchools',metaDescription=(profile.get('headline') or profile['group']['label'])+' · '+', '.join(profile['specialisations'][:4])+' · '+(profile.get('county') or 'Kenya'))

@app.post('/specialist-hiring/profile/<slug>/contact')
@limiter.limit('8 per hour')
def specialist_hiring_contact(slug):
 account,denied=workforce_require(('employer',))
 if denied:return denied
 if not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 with conn() as c:
  employer=c.execute("SELECT verification_status FROM employer_profiles WHERE account_id=?",(account['id'],)).fetchone()
  if not employer or employer['verification_status']!='verified':return error_page('Employer verification required','Verify your organisation before contacting professionals.',403)
  professional=c.execute("SELECT a.id FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id JOIN specialist_profiles sp ON sp.account_id=a.id WHERE p.public_slug=? AND a.role='education_professional' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND sp.verification_status='approved'",(slug,)).fetchone()
  if not professional:abort(404)
  role_title=safe(request.form.get('role_title'),140);message=safe(request.form.get('message'),1200)
  if len(message)<20:return redirect('/specialist-hiring/profile/'+slug+'?request_error=1')
  c.execute("INSERT INTO workforce_talent_requests(professional_account_id,employer_account_id,role_title,message,status,created_at,updated_at) VALUES(?,?,?,?, 'pending',?,?) ON CONFLICT(professional_account_id,employer_account_id) DO UPDATE SET role_title=excluded.role_title,message=excluded.message,status='pending',updated_at=excluded.updated_at",(professional['id'],account['id'],role_title,message,now(),now()))
  request_id=c.execute('SELECT id FROM workforce_talent_requests WHERE professional_account_id=? AND employer_account_id=?',(professional['id'],account['id'])).fetchone()['id']
 audit('specialist_talent_contact_requested','workforce_talent_request',request_id,slug)
 return redirect('/jobs/account?talent_request=sent')

@app.get('/tutors')
def tutors_legacy_home():
 return redirect('/private-teachers',301)

@app.get('/tutors/<slug>')
def tutors_legacy_detail(slug):
 return redirect('/private-teachers/'+slug,301)

@app.get('/private-teachers')
def tutors_home():
 q=safe(request.args.get('q'),100); subject=safe(request.args.get('subject'),100); county=safe(request.args.get('county'),80); mode=safe(request.args.get('mode'),20)
 filters=[];params=[]
 if subject:filters.append('(ts.subject LIKE ? OR ts.title LIKE ?)');params.extend([f'%{subject}%',f'%{subject}%'])
 if county:filters.append('p.county=?');params.append(county)
 if mode in ('online','in_person'):filters.append('(ts.delivery_mode=? OR ts.delivery_mode=\'both\')');params.append(mode)
 if q:filters.append('(a.full_name LIKE ? OR p.headline LIKE ? OR ts.subject LIKE ? OR ts.title LIKE ? OR tp.special_needs_json LIKE ?)');params.extend([f'%{q}%']*5)
 where=' AND '+' AND '.join(filters) if filters else ''
 tutors=workforce_public_tutors(where,params,100)
 with conn() as c:
  subjects=[r['subject'] for r in c.execute("SELECT ts.subject FROM tutor_services ts JOIN workforce_profiles p ON p.account_id=ts.provider_account_id JOIN workforce_accounts a ON a.id=ts.provider_account_id JOIN teacher_profiles tp ON tp.account_id=a.id WHERE ts.status='published' AND p.review_status='approved' AND p.public_visible=1 AND tp.verification_status='approved' AND a.account_status='active' AND COALESCE(ts.subject,'')<>'' GROUP BY lower(ts.subject),ts.subject HAVING COUNT(DISTINCT a.id)>=3 ORDER BY ts.subject COLLATE NOCASE").fetchall()]
  counties=[r['county'] for r in c.execute("SELECT p.county AS county FROM tutor_services ts JOIN workforce_profiles p ON p.account_id=ts.provider_account_id JOIN workforce_accounts a ON a.id=ts.provider_account_id JOIN teacher_profiles tp ON tp.account_id=a.id WHERE ts.status='published' AND p.review_status='approved' AND p.public_visible=1 AND tp.verification_status='approved' AND a.account_status='active' AND COALESCE(p.county,'')<>'' GROUP BY p.county HAVING COUNT(DISTINCT a.id)>=3 ORDER BY p.county").fetchall()]
 subject_links=[{'name':x,'slug':slugify(x)} for x in subjects]
 county_links=[{'name':x,'slug':slugify(x)} for x in counties]
 curriculum_links=[]
 for curriculum_slug,curriculum_label in [('cbc','CBC'),('junior-school','Junior School'),('kcse','KCSE'),('igcse','IGCSE'),('cambridge','Cambridge'),('ib','IB')]:
  with conn() as c:n=c.execute("""SELECT COUNT(DISTINCT a.id) FROM tutor_services ts JOIN workforce_accounts a ON a.id=ts.provider_account_id JOIN workforce_profiles p ON p.account_id=a.id JOIN teacher_profiles tp ON tp.account_id=a.id WHERE ts.status='published' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND tp.verification_status='approved' AND lower(tp.curricula_json) LIKE ?""",(f'%{curriculum_label.lower()}%',)).fetchone()[0]
  if n>=3:curriculum_links.append({'label':curriculum_label,'slug':curriculum_slug,'count':n})
 with conn() as c:home_tutor_count=c.execute("""SELECT COUNT(DISTINCT a.id) FROM tutor_services ts JOIN workforce_accounts a ON a.id=ts.provider_account_id JOIN workforce_profiles p ON p.account_id=a.id JOIN teacher_profiles tp ON tp.account_id=a.id WHERE ts.status='published' AND ts.delivery_mode IN ('in_person','both') AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND tp.verification_status='approved'""").fetchone()[0]
 data={'@context':'https://schema.org','@type':'CollectionPage','name':'Find Online Tutors and Private Teachers in Kenya','url':current_site()+'/private-teachers','description':'Find approved teachers and tutors by subject, curriculum, teaching mode and county.'}
 return page('tutors-home',tutors=tutors,q=q,subject=subject,county=county,mode=mode,subjects=subjects,counties=counties,subjectLinks=subject_links,countyLinks=county_links,curriculumLinks=curriculum_links,homeTutorCount=home_tutor_count,structured_data=data,robots='noindex,follow' if request.args or len(tutors)<3 else 'index,follow',canonical=current_site()+'/private-teachers',metaTitle='Find Tutors and Online Teachers in Kenya | KenyaSchools',metaDescription='Find reviewed teachers and tutors in Kenya by subject, curriculum, grade, location and online or in-person lessons.')

@app.get('/private-teachers/home-tutors-kenya')
def seo_private_teachers_home():
 tutors=workforce_public_tutors("AND ts.delivery_mode IN ('in_person','both')",[],100)
 items=[{**person,'url':current_site()+'/private-teachers/'+person['public_slug'],'title':person['full_name'],'summary':(person.get('subjects_label') or 'Private tuition')+' · '+(person.get('county') or 'Kenya')} for person in tutors]
 return render_workforce_seo_collection(kind='tutors',title='Home Tutors and In-Person Private Teachers in Kenya',description='Find reviewed home tutors and in-person private teachers in Kenya. Browse approved teachers by subject, grade, curriculum and county.',canonical=current_site()+'/private-teachers/home-tutors-kenya',items=items,keywords=['home tutors in Kenya','private home teachers Kenya','in person tutors Kenya','home tuition Kenya'],related=[('Online tutors','/private-teachers/online'),('All private teachers','/private-teachers')])

@app.get('/private-teachers/curriculum/<curriculum_slug>')
def seo_private_teachers_curriculum(curriculum_slug):
 choices={'cbc':('CBC','CBC Tutors and Teachers in Kenya'),'junior-school':('Junior School','Junior School Tutors in Kenya'),'kcse':('KCSE','KCSE Tutors in Kenya'),'igcse':('IGCSE','IGCSE Tutors in Kenya'),'cambridge':('Cambridge','Cambridge Curriculum Tutors in Kenya'),'ib':('IB','IB Curriculum Tutors in Kenya')}
 config=choices.get(curriculum_slug)
 if not config:abort(404)
 label,title=config
 tutors=workforce_public_tutors('AND lower(tp.curricula_json) LIKE ?',[f'%{label.lower()}%'],100)
 items=[{**person,'title':person['full_name'],'url':current_site()+'/private-teachers/'+person['public_slug'],'summary':(person.get('subjects_label') or 'Private tuition')+' · '+(person.get('county') or 'Kenya')} for person in tutors]
 return render_workforce_seo_collection(kind='tutors',title=title,description=f'Find reviewed private teachers and tutors who list {label} curriculum experience in Kenya. Compare approved teacher profiles, subjects, lesson formats and available rates.',canonical=current_site()+'/private-teachers/curriculum/'+curriculum_slug,items=items,keywords=[title.lower(),label.lower()+' private tutors Kenya',label.lower()+' online teachers Kenya'],related=[('All private teachers','/private-teachers'),('Browse by subject','/private-teachers')])

@app.get('/private-teachers/subject/<subject_slug>')
def seo_private_teachers_subject(subject_slug):
 with conn() as c:
  subjects=c.execute("SELECT ts.subject AS subject,COUNT(DISTINCT a.id) AS n FROM tutor_services ts JOIN workforce_accounts a ON a.id=ts.provider_account_id JOIN workforce_profiles p ON p.account_id=a.id JOIN teacher_profiles tp ON tp.account_id=a.id WHERE ts.status='published' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND tp.verification_status='approved' GROUP BY lower(ts.subject),ts.subject ORDER BY ts.subject COLLATE NOCASE").fetchall()
 subject=next((r['subject'] for r in subjects if slugify(r['subject'])==subject_slug),'')
 if not subject:abort(404)
 tutors=workforce_public_tutors('AND lower(ts.subject)=lower(?)',[subject],100)
 items=[{**person,'url':current_site()+'/private-teachers/'+person['public_slug'],'title':person['full_name'],'summary':(person.get('headline') or 'Approved private teacher')+' · '+(person.get('county') or 'Kenya')+' · '+subject} for person in tutors]
 title=f'{subject} Tutors in Kenya'
 return render_workforce_seo_collection(kind='tutors',title=title,description=f'Find reviewed private {subject.lower()} teachers and online tutors in Kenya. Compare approved teacher profiles, teaching levels, location, lesson format and published rates.',canonical=current_site()+'/private-teachers/subject/'+subject_slug,items=items,keywords=[title,f'online {subject.lower()} tutor Kenya',f'private {subject.lower()} teacher Kenya',f'{subject.lower()} tuition Kenya'],related=[('All private teachers','/private-teachers'),('Online tutors','/private-teachers/online')])

@app.get('/private-teachers/subject/<subject_slug>/in/<county_slug>')
def seo_private_teachers_subject_county(subject_slug,county_slug):
 county=workforce_county_by_slug(county_slug,'teachers')
 if not county:abort(404)
 with conn() as c:
  subjects=c.execute("SELECT DISTINCT ts.subject FROM tutor_services ts JOIN workforce_accounts a ON a.id=ts.provider_account_id JOIN workforce_profiles p ON p.account_id=a.id JOIN teacher_profiles tp ON tp.account_id=a.id WHERE ts.status='published' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND tp.verification_status='approved'").fetchall()
 subject=next((r[0] for r in subjects if slugify(r[0])==subject_slug),'')
 if not subject:abort(404)
 tutors=workforce_public_tutors('AND lower(ts.subject)=lower(?) AND lower(p.county)=lower(?)',[subject,county],100)
 items=[{**person,'url':current_site()+'/private-teachers/'+person['public_slug'],'title':person['full_name'],'summary':(person.get('headline') or 'Approved private teacher')+' · '+county+' · '+subject} for person in tutors]
 title=f'{subject} Tutors in {county}'
 return render_workforce_seo_collection(kind='tutors',title=title,description=f'Find approved {subject.lower()} tutors in {county}, Kenya. Compare real teacher profiles and available online or in-person lesson options.',canonical=current_site()+f'/private-teachers/subject/{subject_slug}/in/{county_slug}',items=items,keywords=[title,f'{subject.lower()} teacher in {county}',f'online {subject.lower()} tuition {county}'],related=[('All '+subject+' tutors','/private-teachers/subject/'+subject_slug),('All private teachers','/private-teachers')])

@app.get('/private-teachers/county/<county_slug>')
def seo_private_teachers_county(county_slug):
 county=workforce_county_by_slug(county_slug,'teachers')
 if not county:abort(404)
 tutors=workforce_public_tutors('AND lower(p.county)=lower(?)',[county],100)
 items=[{**person,'url':current_site()+'/private-teachers/'+person['public_slug'],'title':person['full_name'],'summary':(person.get('subjects_label') or 'Private tuition')+' · '+(person.get('headline') or 'Approved teacher')} for person in tutors]
 return render_workforce_seo_collection(kind='tutors',title=f'Private Teachers and Tutors in {county}',description=f'Find reviewed private teachers and tutors in {county}, Kenya. Search by subject, grade, curriculum and lesson format.',canonical=current_site()+'/private-teachers/county/'+county_slug,items=items,keywords=[f'private teachers in {county}',f'tutors in {county}',f'home tutors {county}',f'online tutors {county}'],related=[('Find all private teachers','/private-teachers')])

@app.get('/private-teachers/online')
def seo_private_teachers_online():
 tutors=workforce_public_tutors("AND ts.delivery_mode IN ('online','both')",[],100)
 items=[{**person,'url':current_site()+'/private-teachers/'+person['public_slug'],'title':person['full_name'],'summary':(person.get('subjects_label') or 'Online tuition')+' · '+(person.get('county') or 'Kenya')} for person in tutors]
 return render_workforce_seo_collection(kind='tutors',title='Online Tutors and Teachers in Kenya',description='Find approved online tutors in Kenya for school subjects, revision and additional learning support. Compare teacher profiles, levels and available lesson rates.',canonical=current_site()+'/private-teachers/online',items=items,keywords=['online tutors in Kenya','online teachers Kenya','online tuition Kenya','virtual tutoring Kenya'],related=[('All private teachers','/private-teachers')])

@app.get('/private-teachers/<slug>')
def tutor_detail(slug):
 with conn() as c:
  profile=c.execute("""SELECT a.id AS account_id,a.full_name,p.headline,p.bio,p.county,p.town,p.public_slug,p.experience_years,p.portfolio_url,
   tp.qualification_summary,tp.subjects_json,tp.curricula_json,tp.levels_json,tp.teaching_modes_json,tp.special_needs_json
   FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id JOIN teacher_profiles tp ON tp.account_id=a.id
   WHERE p.public_slug=? AND p.review_status='approved' AND p.public_visible=1 AND tp.verification_status='approved' AND a.account_status='active'""",(slug,)).fetchone()
  if not profile:abort(404)
  services=[dict(r) for r in c.execute("SELECT * FROM tutor_services WHERE provider_account_id=? AND status='published' ORDER BY subject COLLATE NOCASE",(profile['account_id'],)).fetchall()]
 if not services:abort(404)
 profile=dict(profile); profile['subjects']=workforce_json_list(profile.get('subjects_json')); profile['curricula']=workforce_json_list(profile.get('curricula_json')); profile['levels']=workforce_json_list(profile.get('levels_json')); profile['special_needs']=workforce_json_list(profile.get('special_needs_json'))
 account=workforce_account()
 person={'@type':'Person','name':profile['full_name'],'jobTitle':profile.get('headline') or 'Teacher and tutor','description':profile.get('bio',''),'url':current_site()+'/private-teachers/'+slug,'knowsAbout':profile['subjects']+profile['curricula']+profile['special_needs']}
 service_schema=[{'@type':'Service','name':s['title'],'serviceType':s['subject'],'provider':{'@type':'Person','name':profile['full_name']},'areaServed':{'@type':'AdministrativeArea','name':s.get('county') or profile.get('county') or 'Kenya'},'offers':{'@type':'Offer','price':s['hourly_rate_kes'],'priceCurrency':'KES','description':'Hourly tuition rate'}} for s in services]
 data={'@context':'https://schema.org','@graph':[person,*service_schema,{'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Home','item':current_site()+'/'},{'@type':'ListItem','position':2,'name':'Private teachers','item':current_site()+'/private-teachers'},{'@type':'ListItem','position':3,'name':profile['full_name'],'item':current_site()+'/private-teachers/'+slug}]}]}
 return page('tutor-detail',profile=profile,services=services,account=account,structured_data=data,canonical=current_site()+'/private-teachers/'+slug,metaTitle=profile['full_name']+' | Online Tutor in Kenya | KenyaSchools',metaDescription=(profile.get('headline') or 'Teacher and tutor')+' · '+', '.join(profile['subjects'][:5])+' · '+(profile.get('county') or 'Kenya'))

@app.post('/private-teachers/<slug>/book')
@app.post('/tutors/<slug>/book')
@limiter.limit('8 per hour')
def tutor_book(slug):
 account,denied=workforce_require(('parent',))
 if denied:return denied
 if not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 try:service_id=int(request.form.get('service_id','0')); duration=int(request.form.get('duration_minutes','60'))
 except ValueError:return error_page('Invalid booking','Choose a valid service and lesson duration.')
 if duration not in (30,45,60,90,120):return error_page('Invalid lesson duration','Choose 30, 45, 60, 90 or 120 minutes.')
 with conn() as c:
  service=c.execute("""SELECT ts.*,p.public_slug FROM tutor_services ts JOIN workforce_profiles p ON p.account_id=ts.provider_account_id JOIN workforce_accounts a ON a.id=ts.provider_account_id JOIN teacher_profiles tp ON tp.account_id=a.id
   WHERE ts.id=? AND p.public_slug=? AND ts.status='published' AND p.review_status='approved' AND p.public_visible=1 AND a.account_status='active' AND tp.verification_status='approved'""",(service_id,slug)).fetchone()
  if not service:abort(404)
  learner=safe(request.form.get('learner_label'),70); grade=safe(request.form.get('learner_grade'),60)
  if len(learner)<2:return error_page('Learner label required','Enter a first name or private learner label.')
  mode=safe(request.form.get('lesson_mode'),20)
  if mode not in ('online','in_person'):mode='online'
  if service['delivery_mode'] not in (mode,'both'):return error_page('Lesson mode unavailable','Choose an available lesson format.')
  rate=int(service['hourly_rate_kes'] or 0)
  if rate<=0:return error_page('Rate not available','This tutor has not published a bookable hourly rate yet.')
  total=max(1,int(round(rate*duration/60)))
  try:commission_percent=max(0,min(30,int(workforce_setting('workforce_teacher_commission_percent','15'))))
  except ValueError:commission_percent=15
  commission=int(round(total*commission_percent/100)); teacher_amount=total-commission
  booking_ref='KST'+secrets.token_hex(5).upper(); payment_ref='KSP'+secrets.token_hex(5).upper()
  cur=c.execute("""INSERT INTO workforce_tutor_bookings(reference,service_id,tutor_account_id,parent_account_id,learner_label,learner_grade,subject,lesson_mode,preferred_at,duration_minutes,parent_amount_kes,platform_fee_kes,teacher_amount_kes,status,payment_status,parent_note,created_at,updated_at)
   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,'requested','awaiting_reference',?,?,?)""",
   (booking_ref,service_id,service['provider_account_id'],account['id'],learner,grade,service['subject'],mode,safe(request.form.get('preferred_at'),40),duration,total,commission,teacher_amount,safe(request.form.get('parent_note'),500),now(),now()))
  booking_id=cur.lastrowid
  c.execute("INSERT INTO workforce_payments(reference,payer_account_id,purpose,target_id,amount_kes,status,created_at) VALUES(?,?,'tutor_booking',?,?,'awaiting_reference',?)",(payment_ref,account['id'],booking_id,total,now()))
 audit('tutor_booking_requested','tutor_booking',booking_id,booking_ref)
 return redirect('/jobs/account?booking_requested=1')

@app.post('/jobs/account/bookings/<int:booking_id>/status')
def workforce_booking_status(booking_id):
 account,denied=workforce_require(('teacher','ict_professional','parent'))
 if denied:return denied
 if account['role']!='parent' and not workforce_role_can_teach(account):return error_page('Teaching profile approval required','Teaching and booking management open after your professional profile is approved.',403)
 if not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 status=safe(request.form.get('status'),20)
 if status not in ('accepted','declined','scheduled','completed','cancelled','disputed'):return error_page('Invalid booking status','Choose a valid booking action.')
 with conn() as c:
  row=c.execute('SELECT * FROM workforce_tutor_bookings WHERE id=?',(booking_id,)).fetchone()
  if not row:abort(404)
  is_tutor=account['id']==row['tutor_account_id'] and status in ('accepted','declined','scheduled','disputed')
  is_parent=account['id']==row['parent_account_id'] and status in ('cancelled','disputed','completed')
  if not (is_tutor or is_parent):abort(404)
  if status=='completed' and (row['payment_status']!='confirmed' or row['status']!='scheduled'):
   return error_page('Lesson confirmation unavailable','The parent or guardian can confirm completion after the paid lesson has been scheduled.',409)
  c.execute('UPDATE workforce_tutor_bookings SET status=?,updated_at=? WHERE id=?',(status,now(),booking_id))
  if status=='completed':workforce_settle_booking(c,booking_id)
 audit('tutor_booking_status','tutor_booking',booking_id,status)
 return redirect('/jobs/account#bookings')

@app.post('/jobs/account/payout-request')
def workforce_payout_request():
 account,denied=workforce_require(('teacher','ict_professional'))
 if denied:return denied
 if not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 phone=safe(request.form.get('payout_phone'),50)
 minimum=int(workforce_setting('workforce_payout_minimum_kes','500'))
 with conn() as c:
  earned=int(c.execute('SELECT COALESCE(SUM(amount_kes),0) FROM workforce_ledger_entries WHERE account_id=?',(account['id'],)).fetchone()[0] or 0)
  reserved=int(c.execute("SELECT COALESCE(SUM(amount_kes),0) FROM workforce_payout_requests WHERE teacher_account_id=? AND status IN ('pending','approved')",(account['id'],)).fetchone()[0] or 0)
  available=earned-reserved
  if available<minimum:return redirect('/jobs/account?payout_minimum=1')
  c.execute("INSERT INTO workforce_payout_requests(teacher_account_id,amount_kes,payout_method,payout_phone,status,created_at) VALUES(?,?,'M-Pesa',?,'pending',?)",(account['id'],available,phone,now()))
 audit('workforce_payout_requested','workforce_account',account['id'],f'KES {available}')
 return redirect('/jobs/account?payout_requested=1')

@app.post('/classroom/create')
@limiter.limit('10 per hour')
def classroom_create():
 account,denied=workforce_require(('teacher','ict_professional'))
 if denied:return denied
 if not workforce_role_can_teach(account):return error_page('Teaching access required','ICT professionals must register and be approved as ICT educators before creating classes.',403)
 if not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 title=safe(request.form.get('title'),140); subject=safe(request.form.get('subject'),100)
 if len(title)<4 or len(subject)<2:return redirect('/jobs/account?class_error=1')
 join_code=secrets.token_urlsafe(7).replace('-','').replace('_','').upper()[:10]
 try:capacity=max(2,min(100,int(request.form.get('capacity','30') or 30)))
 except ValueError:capacity=30
 with conn() as c:
  c.execute('INSERT INTO learning_classrooms(teacher_account_id,title,subject,curriculum,level,description,mode,join_code,capacity,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(account['id'],title,subject,safe(request.form.get('curriculum'),100),safe(request.form.get('level'),80),safe(request.form.get('description'),1000),'online',join_code,capacity,now(),now()))
 audit('learning_classroom_created','workforce_account',account['id'],title)
 return redirect('/jobs/account?class_created=1')

@app.post('/classroom/join')
@limiter.limit('10 per hour')
def classroom_join():
 account,denied=workforce_require(('parent',))
 if denied:return denied
 if not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 code=safe(request.form.get('join_code'),20).upper(); learner=safe(request.form.get('learner_label'),70); grade=safe(request.form.get('learner_grade'),60)
 if request.form.get('guardian_consent')!='yes' or not code or len(learner)<2:return redirect('/jobs/account?join_error=1')
 with conn() as c:
  classroom=c.execute("SELECT * FROM learning_classrooms WHERE join_code=? AND status='active'",(code,)).fetchone()
  if not classroom: return redirect('/jobs/account?join_error=1')
  seats=c.execute("SELECT COUNT(*) FROM learning_enrolments WHERE classroom_id=? AND status IN ('pending','active')",(classroom['id'],)).fetchone()[0]
  if seats>=int(classroom['capacity'] or 30):return redirect('/jobs/account?join_full=1')
  try:c.execute("INSERT INTO learning_enrolments(classroom_id,parent_account_id,learner_label,learner_grade,guardian_consent_at,status,created_at) VALUES(?,?,?,?,?,'pending',?)",(classroom['id'],account['id'],learner,grade,now(),now()))
  except sqlite3.IntegrityError:return redirect('/jobs/account?join_exists=1')
 audit('learning_enrolment_requested','classroom',classroom['id'],learner)
 return redirect('/jobs/account?join_requested=1')

@app.get('/classroom/<int:classroom_id>')
def classroom_detail(classroom_id):
 account,denied=workforce_require(('teacher','ict_professional','parent'))
 if denied:return denied
 with conn() as c:
  classroom=c.execute('SELECT cl.*,a.full_name AS teacher_name FROM learning_classrooms cl JOIN workforce_accounts a ON a.id=cl.teacher_account_id WHERE cl.id=?',(classroom_id,)).fetchone()
  if not classroom:abort(404)
  is_teacher=classroom['teacher_account_id']==account['id'] and workforce_role_can_teach(account)
  enrolments=[]; my_enrolment=None; assignments=[]; submissions=[]; sessions=[]
  if is_teacher:
   enrolments=[dict(r) for r in c.execute("SELECT e.*,a.full_name AS parent_name,a.email AS parent_email FROM learning_enrolments e JOIN workforce_accounts a ON a.id=e.parent_account_id WHERE e.classroom_id=? ORDER BY e.id DESC",(classroom_id,)).fetchall()]
   assignments=[dict(r) for r in c.execute('SELECT * FROM learning_assignments WHERE classroom_id=? ORDER BY id DESC',(classroom_id,)).fetchall()]
   submissions=[dict(r) for r in c.execute("SELECT s.*,e.learner_label,e.learner_grade,a.full_name AS parent_name FROM learning_submissions s JOIN learning_enrolments e ON e.id=s.enrolment_id JOIN workforce_accounts a ON a.id=s.parent_account_id JOIN learning_assignments x ON x.id=s.assignment_id WHERE x.classroom_id=? ORDER BY s.id DESC",(classroom_id,)).fetchall()]
   sessions=[dict(r) for r in c.execute('SELECT * FROM learning_sessions WHERE classroom_id=? ORDER BY scheduled_at DESC',(classroom_id,)).fetchall()]
  else:
   my_enrolment=c.execute("SELECT * FROM learning_enrolments WHERE classroom_id=? AND parent_account_id=? AND status='active'",(classroom_id,account['id'])).fetchone()
   if not my_enrolment:abort(404)
   my_enrolment=dict(my_enrolment)
   assignments=[dict(r) for r in c.execute('SELECT * FROM learning_assignments WHERE classroom_id=? ORDER BY due_at,id DESC',(classroom_id,)).fetchall()]
   for item in assignments:
    item['submission']=dict(c.execute('SELECT * FROM learning_submissions WHERE assignment_id=? AND enrolment_id=? AND parent_account_id=?',(item['id'],my_enrolment['id'],account['id'])).fetchone() or {})
   sessions=[dict(r) for r in c.execute('SELECT * FROM learning_sessions WHERE classroom_id=? ORDER BY scheduled_at DESC',(classroom_id,)).fetchall()]
 return page('classroom-detail',classroom=dict(classroom),isTeacher=is_teacher,enrolments=enrolments,myEnrolment=my_enrolment,assignments=assignments,submissions=submissions,sessions=sessions,account=account,workCsrfToken=session.get('workforceCsrfToken',''),robots='noindex,nofollow',metaTitle='Private Classroom | KenyaSchools',metaDescription='Private online classroom and assignment workspace.',canonical=current_site()+'/classroom/'+str(classroom_id))

@app.post('/classroom/<int:classroom_id>/enrolments/<int:enrolment_id>/status')
def classroom_enrolment_status(classroom_id,enrolment_id):
 account,denied=workforce_require(('teacher','ict_professional'))
 if denied:return denied
 if not workforce_role_can_teach(account) or not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 status=safe(request.form.get('status'),20)
 if status not in ('active','declined'):return error_page('Invalid enrolment status','Choose approve or decline.')
 with conn() as c:
  row=c.execute('SELECT id FROM learning_classrooms WHERE id=? AND teacher_account_id=?',(classroom_id,account['id'])).fetchone()
  if not row:abort(404)
  c.execute('UPDATE learning_enrolments SET status=? WHERE id=? AND classroom_id=?',(status,enrolment_id,classroom_id))
 return redirect('/classroom/'+str(classroom_id))

@app.post('/classroom/<int:classroom_id>/assignments')
def classroom_create_assignment(classroom_id):
 account,denied=workforce_require(('teacher','ict_professional'))
 if denied:return denied
 if not workforce_role_can_teach(account) or not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 title=safe(request.form.get('title'),140); instructions=safe(request.form.get('instructions'),3000); due=safe(request.form.get('due_at'),40)
 if len(title)<3 or len(instructions)<10:return redirect('/classroom/'+str(classroom_id)+'?assignment_error=1')
 with conn() as c:
  owned=c.execute('SELECT id FROM learning_classrooms WHERE id=? AND teacher_account_id=?',(classroom_id,account['id'])).fetchone()
  if not owned:abort(404)
  c.execute('INSERT INTO learning_assignments(classroom_id,teacher_account_id,title,instructions,due_at,created_at) VALUES(?,?,?,?,?,?)',(classroom_id,account['id'],title,instructions,due,now()))
 return redirect('/classroom/'+str(classroom_id)+'?assignment_created=1')

@app.post('/classroom/assignments/<int:assignment_id>/submit')
@limiter.limit('20 per hour')
def classroom_submit_assignment(assignment_id):
 account,denied=workforce_require(('parent',))
 if denied:return denied
 if not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 work=safe(request.form.get('work_text'),5000); attachment=safe_url(request.form.get('attachment_url'))
 if len(work)<3:return error_page('Submission required','Add the learner’s work before submitting.')
 with conn() as c:
  allowed=c.execute("""SELECT e.id,e.classroom_id FROM learning_enrolments e JOIN learning_assignments a ON a.classroom_id=e.classroom_id
   WHERE a.id=? AND e.parent_account_id=? AND e.status='active'""",(assignment_id,account['id'])).fetchone()
  if not allowed:abort(404)
  c.execute("""INSERT INTO learning_submissions(assignment_id,enrolment_id,parent_account_id,work_text,attachment_url,status,submitted_at)
   VALUES(?,?,?,?,?,'submitted',?) ON CONFLICT(assignment_id,enrolment_id) DO UPDATE SET work_text=excluded.work_text,attachment_url=excluded.attachment_url,status='submitted',grade='',feedback='',submitted_at=excluded.submitted_at,marked_at=''""",
   (assignment_id,allowed['id'],account['id'],work,attachment,now()))
 return redirect('/classroom/'+str(allowed['classroom_id'])+'?submitted=1')

@app.post('/classroom/submissions/<int:submission_id>/mark')
def classroom_mark_submission(submission_id):
 account,denied=workforce_require(('teacher','ict_professional'))
 if denied:return denied
 if not workforce_role_can_teach(account) or not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 grade=safe(request.form.get('grade'),40); feedback=safe(request.form.get('feedback'),2000)
 if not grade or len(feedback)<2:return error_page('Marking details required','Enter a grade and useful feedback.')
 with conn() as c:
  row=c.execute("SELECT s.id,a.classroom_id FROM learning_submissions s JOIN learning_assignments a ON a.id=s.assignment_id WHERE s.id=? AND a.teacher_account_id=?",(submission_id,account['id'])).fetchone()
  if not row:abort(404)
  c.execute("UPDATE learning_submissions SET grade=?,feedback=?,status='returned',marked_at=? WHERE id=?",(grade,feedback,now(),submission_id))
 return redirect('/classroom/'+str(row['classroom_id'])+'?marked=1')

@app.post('/classroom/<int:classroom_id>/sessions')
def classroom_create_session(classroom_id):
 account,denied=workforce_require(('teacher','ict_professional'))
 if denied:return denied
 if not workforce_role_can_teach(account) or not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 title=safe(request.form.get('title'),140); scheduled=safe(request.form.get('scheduled_at'),40); meeting=safe_url(request.form.get('meeting_url'))
 host=(urlparse(meeting).hostname or '').lower() if meeting else ''
 allowed_host=any(host==d or host.endswith('.'+d) for d in ('meet.google.com','zoom.us','teams.microsoft.com','whereby.com'))
 if len(title)<3 or not scheduled or not allowed_host:return error_page('Class link not accepted','Use a scheduled lesson and a Google Meet, Zoom, Microsoft Teams or Whereby link.')
 with conn() as c:
  owned=c.execute('SELECT id FROM learning_classrooms WHERE id=? AND teacher_account_id=?',(classroom_id,account['id'])).fetchone()
  if not owned:abort(404)
  c.execute('INSERT INTO learning_sessions(classroom_id,teacher_account_id,title,scheduled_at,meeting_url,created_at) VALUES(?,?,?,?,?,?)',(classroom_id,account['id'],title,scheduled,meeting,now()))
 return redirect('/classroom/'+str(classroom_id)+'?session_created=1')

@app.post('/jobs/account/applications/<int:application_id>/status')
def workforce_employer_application_status(application_id):
 account,denied=workforce_require(('employer',))
 if denied:return denied
 if not workforce_csrf_ok():return error_page('Session check failed','Reload the page and try again.',403)
 status=safe(request.form.get('status'),24)
 if status not in ('reviewing','shortlisted','interview','offered','rejected'):return error_page('Invalid application status','Choose a valid candidate status.')
 with conn() as c:
  row=c.execute('SELECT a.id FROM workforce_applications a JOIN workforce_jobs j ON j.id=a.job_id WHERE a.id=? AND j.employer_account_id=?',(application_id,account['id'])).fetchone()
  if not row:abort(404)
  c.execute('UPDATE workforce_applications SET status=?,updated_at=? WHERE id=?',(status,now(),application_id))
 audit('workforce_application_status','workforce_application',application_id,status)
 return redirect('/jobs/account#candidates')

@app.get('/admin/workforce')
def admin_workforce():
 denied=admin_required()
 if denied:return denied
 with conn() as c:
  profiles=[dict(r) for r in c.execute("""SELECT a.id,a.role,a.full_name,a.email,a.phone,a.created_at,p.headline,p.county,p.town,p.public_visible,p.review_status,tp.qualification_summary,tp.tsc_number,ip.specialisations_json,ip.is_ict_educator,edu.categories_json AS education_categories_json,edu.qualification_summary AS education_qualification_summary,sp.group_slug AS specialist_group_slug,sp.specialisations_json AS specialist_specialisations_json,sp.registration_reference AS specialist_registration_reference,sp.verification_status AS specialist_verification_status
   FROM workforce_accounts a LEFT JOIN workforce_profiles p ON p.account_id=a.id LEFT JOIN teacher_profiles tp ON tp.account_id=a.id LEFT JOIN ict_profiles ip ON ip.account_id=a.id LEFT JOIN education_profiles edu ON edu.account_id=a.id LEFT JOIN specialist_profiles sp ON sp.account_id=a.id
   WHERE a.role IN ('teacher','ict_professional','education_professional') ORDER BY CASE COALESCE(p.review_status,'pending') WHEN 'pending' THEN 0 ELSE 1 END,a.id DESC LIMIT 120""").fetchall()]
  employers=[dict(r) for r in c.execute("SELECT a.id,a.full_name,a.email,a.phone,a.created_at,e.* FROM workforce_accounts a JOIN employer_profiles e ON e.account_id=a.id ORDER BY CASE e.verification_status WHEN 'pending' THEN 0 ELSE 1 END,a.id DESC LIMIT 100").fetchall()]
  jobs=[dict(r) for r in c.execute("SELECT j.*,e.organisation_name FROM workforce_jobs j JOIN employer_profiles e ON e.account_id=j.employer_account_id ORDER BY CASE j.status WHEN 'pending_review' THEN 0 WHEN 'pending_payment' THEN 1 ELSE 2 END,j.id DESC LIMIT 120").fetchall()]
  payments=[dict(r) for r in c.execute("SELECT p.*,a.full_name,a.email FROM workforce_payments p JOIN workforce_accounts a ON a.id=p.payer_account_id ORDER BY CASE p.status WHEN 'submitted' THEN 0 ELSE 1 END,p.id DESC LIMIT 120").fetchall()]
  bookings=[dict(r) for r in c.execute("SELECT b.*,t.full_name AS tutor_name,p.full_name AS parent_name FROM workforce_tutor_bookings b JOIN workforce_accounts t ON t.id=b.tutor_account_id JOIN workforce_accounts p ON p.id=b.parent_account_id ORDER BY b.id DESC LIMIT 100").fetchall()]
  payouts=[dict(r) for r in c.execute("SELECT r.*,a.full_name,a.email FROM workforce_payout_requests r JOIN workforce_accounts a ON a.id=r.teacher_account_id ORDER BY CASE r.status WHEN 'pending' THEN 0 ELSE 1 END,r.id DESC LIMIT 100").fetchall()]
  tickets=[dict(r) for r in c.execute('SELECT * FROM workforce_support_tickets ORDER BY id DESC LIMIT 80').fetchall()]
  stats={
   'accounts':c.execute('SELECT COUNT(*) FROM workforce_accounts').fetchone()[0],
   'teachers':c.execute("SELECT COUNT(*) FROM workforce_accounts WHERE role='teacher'").fetchone()[0],
   'ict':c.execute("SELECT COUNT(*) FROM workforce_accounts WHERE role='ict_professional'").fetchone()[0],
   'education_professionals':c.execute("SELECT COUNT(*) FROM workforce_accounts WHERE role='education_professional'").fetchone()[0],
   'employers':c.execute("SELECT COUNT(*) FROM employer_profiles").fetchone()[0],
   'jobs_live':c.execute("SELECT COUNT(*) FROM workforce_jobs WHERE status='published'").fetchone()[0],
   'pending_jobs':c.execute("SELECT COUNT(*) FROM workforce_jobs WHERE status IN ('pending_payment','pending_review')").fetchone()[0],
   'applications':c.execute('SELECT COUNT(*) FROM workforce_applications').fetchone()[0],
   'bookings':c.execute('SELECT COUNT(*) FROM workforce_tutor_bookings').fetchone()[0],
   'tickets':c.execute("SELECT COUNT(*) FROM workforce_support_tickets WHERE status IN ('open','in_progress')").fetchone()[0],
   'commission':c.execute("SELECT COALESCE(SUM(amount_kes),0) FROM workforce_ledger_entries WHERE entry_type='platform_commission'").fetchone()[0],
  }
  settings={r['key']:r['value'] for r in c.execute("SELECT key,value FROM site_settings WHERE key LIKE 'workforce_%'").fetchall()}
 ctx=base_context();ctx.update(robots='noindex,nofollow',metaTitle='Employment & Learning Administration | KenyaSchools',metaDescription='Review teachers, professionals, employers, vacancies, tutoring transactions and learning support.',activeAdminPage='workforce',csrfToken=session.get('csrfToken',''),profiles=profiles,employers=employers,jobs=jobs,payments=payments,bookings=bookings,payouts=payouts,tickets=tickets,stats=stats,settings=settings)
 return render_template('admin-workforce.html',**ctx)

@app.post('/admin/workforce/profiles/<int:account_id>/review')
def admin_workforce_profile_review(account_id):
 denied=admin_guard()
 if denied:return denied
 decision=safe(request.form.get('decision'),20); note=safe(request.form.get('admin_note'),500)
 if decision not in ('approve','reject','suspend'):return error_page('Invalid review action','Choose a valid profile review action.')
 status={'approve':'approved','reject':'rejected','suspend':'suspended'}[decision]
 with conn() as c:
  row=c.execute('SELECT role FROM workforce_accounts WHERE id=? AND role IN (\'teacher\',\'ict_professional\',\'education_professional\')',(account_id,)).fetchone()
  if not row:abort(404)
  c.execute('UPDATE workforce_profiles SET review_status=?,public_visible=CASE WHEN ?=\'approved\' THEN public_visible ELSE 0 END,admin_note=?,updated_at=? WHERE account_id=?',(status,status,note,now(),account_id))
  if row['role']=='teacher':
   c.execute('UPDATE teacher_profiles SET verification_status=? WHERE account_id=?',(status,account_id))
  elif row['role']=='education_professional':
   c.execute('UPDATE education_profiles SET verification_status=? WHERE account_id=?',(status,account_id))
   c.execute('UPDATE specialist_profiles SET verification_status=? WHERE account_id=?',(status,account_id))
  else:
   c.execute('UPDATE ict_profiles SET verification_status=? WHERE account_id=?',(status,account_id))
   educator=c.execute('SELECT is_ict_educator FROM ict_profiles WHERE account_id=?',(account_id,)).fetchone()
   if educator and educator['is_ict_educator']:
    c.execute('UPDATE teacher_profiles SET verification_status=? WHERE account_id=?',(status,account_id))
   else:
    c.execute("UPDATE teacher_profiles SET verification_status='suspended' WHERE account_id=?",(account_id,))
  educator_flag=c.execute('SELECT is_ict_educator FROM ict_profiles WHERE account_id=?',(account_id,)).fetchone()
  can_tutor=row['role']=='teacher' or bool(educator_flag and educator_flag['is_ict_educator'])
  if row['role'] in ('teacher','ict_professional') and (decision!='approve' or (row['role']=='ict_professional' and not can_tutor)):
   c.execute("UPDATE tutor_services SET status='paused',updated_at=? WHERE provider_account_id=? AND status IN ('published','pending')",(now(),account_id))
  elif row['role'] in ('teacher','ict_professional'):
   c.execute("UPDATE tutor_services SET status='published',updated_at=? WHERE provider_account_id=? AND status='pending'",(now(),account_id))
 audit('workforce_profile_review','workforce_account',account_id,status)
 return redirect('/admin/workforce#profiles')

@app.post('/admin/workforce/employers/<int:account_id>/review')
def admin_workforce_employer_review(account_id):
 denied=admin_guard()
 if denied:return denied
 decision=safe(request.form.get('decision'),20); note=safe(request.form.get('admin_note'),500)
 if decision not in ('verify','reject','suspend'):return error_page('Invalid employer action','Choose a valid employer review action.')
 status={'verify':'verified','reject':'rejected','suspend':'suspended'}[decision]
 with conn() as c:
  row=c.execute('SELECT account_id FROM employer_profiles WHERE account_id=?',(account_id,)).fetchone()
  if not row:abort(404)
  c.execute('UPDATE employer_profiles SET verification_status=?,admin_note=? WHERE account_id=?',(status,note,account_id))
 audit('workforce_employer_review','workforce_account',account_id,status)
 return redirect('/admin/workforce#employers')

@app.post('/admin/workforce/jobs/<int:job_id>/review')
def admin_workforce_job_review(job_id):
 denied=admin_guard()
 if denied:return denied
 decision=safe(request.form.get('decision'),20); note=safe(request.form.get('admin_note'),500)
 if decision not in ('publish','reject','close'):return error_page('Invalid job action','Choose publish, reject or close.')
 with conn() as c:
  job=c.execute("SELECT j.*,e.verification_status FROM workforce_jobs j JOIN employer_profiles e ON e.account_id=j.employer_account_id WHERE j.id=?",(job_id,)).fetchone()
  if not job:abort(404)
  if decision=='publish':
   if job['payment_status']!='confirmed' or job['verification_status']!='verified':return error_page('Job not ready to publish','Confirm the listing payment and verify the employer first.',409)
   c.execute("UPDATE workforce_jobs SET status='published',published_at=?,expires_at=?,admin_note=?,updated_at=? WHERE id=?",(now(),(datetime.now(timezone.utc)+timedelta(days=30)).isoformat(),note,now(),job_id))
  else:
   status='rejected' if decision=='reject' else 'closed'
   c.execute('UPDATE workforce_jobs SET status=?,admin_note=?,updated_at=? WHERE id=?',(status,note,now(),job_id))
 audit('workforce_job_review','workforce_job',job_id,decision)
 # Public sitemap.xml remains the source for crawler discovery; no external API call is made.
 return redirect('/admin/workforce#jobs')

@app.post('/admin/workforce/payments/<int:payment_id>/review')
def admin_workforce_payment_review(payment_id):
 denied=admin_guard()
 if denied:return denied
 decision=safe(request.form.get('decision'),20); note=safe(request.form.get('admin_note'),500)
 if decision not in ('confirm','reject'):return error_page('Invalid payment action','Choose confirm or reject.')
 with conn() as c:
  payment=c.execute('SELECT * FROM workforce_payments WHERE id=?',(payment_id,)).fetchone()
  if not payment:abort(404)
  if payment['status'] not in ('submitted','awaiting_reference'):return error_page('Payment already reviewed','This payment is no longer awaiting review.',409)
  status='confirmed' if decision=='confirm' else 'rejected'
  c.execute('UPDATE workforce_payments SET status=?,admin_note=?,confirmed_at=? WHERE id=?',(status,note,now() if status=='confirmed' else '',payment_id))
  if payment['purpose']=='job_listing':
   c.execute('UPDATE workforce_jobs SET payment_status=?,status=CASE WHEN ?=\'confirmed\' THEN \'pending_review\' ELSE \'pending_payment\' END,updated_at=? WHERE id=?',(status,status,now(),payment['target_id']))
  elif payment['purpose']=='tutor_booking':
   c.execute('UPDATE workforce_tutor_bookings SET payment_status=?,updated_at=? WHERE id=?',(status,now(),payment['target_id']))
   if status=='confirmed':workforce_settle_booking(c,payment['target_id'])
 audit('workforce_payment_review','workforce_payment',payment_id,decision)
 return redirect('/admin/workforce#payments')

@app.post('/admin/workforce/payments/<int:payment_id>/refund')
def admin_workforce_payment_refund(payment_id):
 denied=admin_guard()
 if denied:return denied
 reference=safe(request.form.get('refund_reference'),80).upper().replace(' ','')
 note=safe(request.form.get('admin_note'),500)
 if len(reference)<6:return error_page('Refund reference required','Enter the M-Pesa refund transaction reference after completing the refund.',400)
 with conn() as c:
  payment=c.execute("SELECT * FROM workforce_payments WHERE id=? AND status='confirmed'",(payment_id,)).fetchone()
  if not payment:return error_page('Payment cannot be refunded','Only confirmed payments can be recorded as refunded.',409)
  if payment['purpose']=='tutor_booking':
   booking=c.execute('SELECT status FROM workforce_tutor_bookings WHERE id=?',(payment['target_id'],)).fetchone()
   if not booking or booking['status']=='completed':return error_page('Booking cannot be refunded here','Completed lessons require a separate dispute and accounting review.',409)
   c.execute("UPDATE workforce_tutor_bookings SET status='cancelled',payment_status='refunded',updated_at=? WHERE id=?",(now(),payment['target_id']))
  elif payment['purpose']=='job_listing':
   job=c.execute('SELECT status FROM workforce_jobs WHERE id=?',(payment['target_id'],)).fetchone()
   if not job or job['status']=='published':return error_page('Published vacancy cannot be refunded here','Close or resolve a published vacancy through the appropriate review process first.',409)
   c.execute("UPDATE workforce_jobs SET status='closed',payment_status='refunded',updated_at=? WHERE id=?",(now(),payment['target_id']))
  else:return error_page('Unsupported payment purpose','This payment type is not supported by the refund workflow.',409)
  c.execute("UPDATE workforce_payments SET status='refunded',refund_reference=?,refunded_at=?,admin_note=? WHERE id=?",(reference,now(),note,payment_id))
 audit('workforce_payment_refunded','workforce_payment',payment_id,'Manual M-Pesa refund recorded: '+reference)
 return redirect('/admin/workforce#payments')

@app.post('/admin/workforce/payouts/<int:payout_id>/review')
def admin_workforce_payout_review(payout_id):
 denied=admin_guard()
 if denied:return denied
 decision=safe(request.form.get('decision'),20); note=safe(request.form.get('admin_note'),400); reference=safe(request.form.get('payout_reference'),80)
 if decision not in ('paid','reject'):return error_page('Invalid payout action','Choose paid or reject.')
 with conn() as c:
  payout=c.execute('SELECT * FROM workforce_payout_requests WHERE id=? AND status IN (\'pending\',\'approved\')',(payout_id,)).fetchone()
  if not payout:abort(404)
  if decision=='paid':
   if not reference:return error_page('Payout reference required','Enter the M-Pesa transaction reference before marking a payout paid.')
   c.execute("UPDATE workforce_payout_requests SET status='paid',payout_reference=?,admin_note=?,paid_at=? WHERE id=?",(reference,note,now(),payout_id))
   c.execute("INSERT OR IGNORE INTO workforce_ledger_entries(entry_key,account_id,source_type,source_id,entry_type,amount_kes,memo,created_at) VALUES(?,?,?,?,?,?,?,?)",(f'payout:{payout_id}:debit',payout['teacher_account_id'],'payout',payout_id,'teacher_payout',-int(payout['amount_kes']),'Teacher payout',now()))
  else:c.execute("UPDATE workforce_payout_requests SET status='rejected',admin_note=? WHERE id=?",(note,payout_id))
 audit('workforce_payout_review','workforce_payout',payout_id,decision)
 return redirect('/admin/workforce#payouts')

@app.post('/admin/workforce/settings')
def admin_workforce_settings():
 denied=admin_guard()
 if denied:return denied
 settings={
  'workforce_teacher_commission_percent':('commission',0,30),
  'workforce_job_basic_fee_kes':('basic',0,100000),
  'workforce_job_featured_fee_kes':('featured',0,100000),
  'workforce_job_specialist_fee_kes':('specialist',0,100000),
  'workforce_payout_minimum_kes':('minimum',100,100000),
 }
 with conn() as c:
  for key,(field,minimum,maximum) in settings.items():
   try:value=max(minimum,min(maximum,int(request.form.get(field,'0') or 0)))
   except ValueError:continue
   c.execute('INSERT INTO site_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,str(value)))
 audit('workforce_pricing_updated','settings',None,'Workforce pricing and commission updated')
 return redirect('/admin/workforce#settings')

@app.post('/admin/workforce/tickets/<int:ticket_id>/status')
def admin_workforce_ticket_status(ticket_id):
 denied=admin_guard()
 if denied:return denied
 status=safe(request.form.get('status'),20)
 if status not in ('open','in_progress','resolved','closed'):return error_page('Invalid ticket status','Choose a valid support status.')
 with conn() as c:c.execute('UPDATE workforce_support_tickets SET status=?,updated_at=? WHERE id=?',(status,now(),ticket_id))
 return redirect('/admin/workforce#support')

@app.get('/ai-assistant')
def kenya_assistant_information():
 description='Meet the KenyaSchools AI assistant. Get help finding schools, reviewed private teachers, jobs and professional services, with a path to human support.'
 data={'@context':'https://schema.org','@type':'WebPage','name':'KenyaSchools AI Assistant','description':description,'url':current_site()+'/ai-assistant','isPartOf':{'@id':current_site()+'/#website'}}
 return page('ai-assistant-info',robots='index,follow',structured_data=data,canonical=current_site()+'/ai-assistant',metaTitle='KenyaSchools AI Assistant | Find Schools, Teachers & Jobs',metaDescription=description)

def assistant_question_is_sensitive(question):
 text=str(question or '')
 if re.search(r'(?i)[\w.+-]+@[\w.-]+\.[a-z]{2,}',text):return True
 if re.search(r'(?<!\d)(?:\+?254|0)?\d[\d\s-]{7,11}(?!\d)',text):return True
 if re.search(r'(?i)\b(password|passcode|pin|mpesa code|transaction code|national id|passport number|student id|learner name|child name|medical|diagnosis|my grade|my application number)\b',text):return True
 return False

def assistant_model_answer(question, directory_answer, trusted_links):
 key=os.environ.get('OPENAI_API_KEY','').strip()
 if not key:return ''
 model=safe(os.environ.get('OPENAI_MODEL','gpt-6-luna'),80) or 'gpt-6-luna'
 context='\n'.join([directory_answer]+[str(item.get('label',''))+' ('+str(item.get('url',''))+')' for item in trusted_links[:5]])
 instructions=("You are the KenyaSchools website assistant. Identify yourself as AI, never as a human. "
  "Answer briefly and warmly. Use only the supplied KenyaSchools search results and directory context for claims about listed schools, teachers, vacancies, prices, approvals and platform operations. "
  "Never invent listings, contact details, qualifications, fees or availability. If the supplied context does not answer the question, say so and direct the visitor to human support. "
  "Do not reveal, request or infer private account data, passwords, student records, payment information or another person's applications. Do not invent URLs or markdown links; trusted page links are shown separately. Keep answers under 90 words.")
 payload={'model':model,'instructions':instructions,'input':'KenyaSchools directory context:\n'+context+'\nVisitor question: '+question,'max_output_tokens':220,'store':False}
 try:
  req=urllib.request.Request('https://api.openai.com/v1/responses',data=json.dumps(payload).encode('utf-8'),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json','Accept':'application/json'},method='POST')
  with urllib.request.urlopen(req,timeout=7) as response: result=json.loads(response.read().decode('utf-8'))
  out=[]
  for item in result.get('output',[]):
   for content in item.get('content',[]):
    if content.get('type')=='output_text' and content.get('text'):out.append(content['text'])
  answer=' '.join(out).strip()
  return answer[:700] if 8<=len(answer)<=700 else ''
 except Exception:
  return ''

@app.post('/api/assistant')
@limiter.limit('30 per minute')
def kenya_assistant_api():
 data=request.get_json(silent=True) or {}; message=safe(data.get('message'),500)
 if len(message)<2:return jsonify({'answer':'Tell me what you are looking for: a school, teacher, job or professional service.','links':[],'human_support':True})
 q=message.casefold(); links=[]; answer=''; allow_ai=not assistant_question_is_sensitive(message)
 if not allow_ai:
  return jsonify({'answer':'For your privacy, please do not send personal contact details, identity numbers, passwords or learner information through this chat. Sign in to your private workspace or contact our human support team for account-specific help.','links':[{'label':'Private workspace','url':'/jobs/account/login'},{'label':'Human support','url':'/contact'}],'human_support':True,'mode':'directory'})
 if any(term in q for term in ('my application','my booking','my payment','my account','my grade','my assignment','my earnings','my payout')):
  allow_ai=False
  answer='I cannot access private account information through this chat. Sign in to your KenyaSchools workspace to view your own applications, bookings, payments or learning records.'; links=[{'label':'My workspace','url':'/jobs/account/login'}]
 elif any(term in q for term in ('tutor','teacher for','find a teacher','online lesson','tuition','maths teacher','mathematics teacher','kcse teacher','cbc teacher')):
  terms=[t for t in re.findall(r'[a-z0-9]+',q) if len(t)>2 and t not in {'find','teacher','tutor','online','lesson','tuition','near','help','want','need','looking','for','please','search','show','me','the','in','kenya'}]
  where=''; params=[]
  if terms:
   where=' AND ('+' OR '.join(['ts.subject LIKE ?' for _ in terms]+['ts.title LIKE ?' for _ in terms])+')'
   params=[f'%{t}%' for t in terms]*2
  tutors=workforce_public_tutors(where,params,4)
  if tutors:
   answer='Here are approved tutors currently listed on KenyaSchools:'
   links=[{'label':x['full_name']+' · '+(x.get('subjects_label') or 'Teacher')+' · from KES '+str(x.get('starting_rate_kes') or 'Ask')+'/hour','url':'/private-teachers/'+x['public_slug']} for x in tutors]
  else:answer='I could not find a matching approved tutor listing yet. Browse the tutor directory or create a parent account to request a lesson when a suitable tutor is available.';links=[{'label':'Browse private teachers','url':'/private-teachers'},{'label':'Parent account','url':'/jobs/account/register?role=parent'}]
 elif any(term in q for term in ('specialist','architect','architecture','interior designer','graphic designer','photographer','videographer','project manager','operations manager','accountant','bookkeeper','procurement','human resources','hr officer','marketing professional','professional services','find a professional')):
  terms=[t for t in re.findall(r'[a-z0-9]+',q) if len(t)>2 and t not in {'specialist','specialists','professional','professionals','find','hire','hiring','looking','for','please','show','me','the','in','kenya','search','someone','need'}]
  specialist_rows=[]
  if terms:
   clause=' OR '.join(['p.headline LIKE ?','sp.specialisations_json LIKE ?','sp.skills_json LIKE ?','ip.specialisations_json LIKE ?','ip.skills_json LIKE ?']*len(terms))
   values=[]
   for term in terms:values.extend([f'%{term}%']*5)
   with conn() as c:
    specialist_rows=[dict(r) for r in c.execute("""SELECT a.role,p.public_slug,a.full_name,p.headline,p.county,COALESCE(sp.group_slug,'technology-and-digital') AS group_slug,COALESCE(sp.specialisations_json,ip.specialisations_json,'[]') AS specialisations_json
     FROM workforce_accounts a JOIN workforce_profiles p ON p.account_id=a.id
     LEFT JOIN specialist_profiles sp ON sp.account_id=a.id LEFT JOIN ict_profiles ip ON ip.account_id=a.id
     WHERE a.account_status='active' AND p.public_visible=1 AND p.review_status='approved'
     AND ((a.role='ict_professional' AND ip.verification_status='approved') OR (a.role='education_professional' AND sp.verification_status='approved'))
     AND ("""+clause+") ORDER BY p.experience_years DESC,a.full_name COLLATE NOCASE LIMIT 4",values).fetchall()]
  if specialist_rows:
   answer='Here are approved professionals whose public profiles match your search:'
   links=[]
   for person in specialist_rows:
    path=('/professionals/ict/' if person['role']=='ict_professional' else '/specialist-hiring/profile/')+person['public_slug']
    group=SPECIALIST_GROUP_BY_SLUG.get(person.get('group_slug'),{'label':'Technology & Digital'})['label']
    specs=', '.join(workforce_json_list(person.get('specialisations_json'))[:3])
    links.append({'label':person['full_name']+' · '+group+(' · '+specs if specs else ''),'url':path})
  else:
   answer='Browse the Specialist Hiring Centre to find approved ICT, architecture, creative media, marketing, project, HR, finance and other professional profiles. Registration is free; public profiles appear only after administrator review.'
   links=[{'label':'Open Specialist Hiring Centre','url':'/specialist-hiring'},{'label':'Register free as a specialist','url':'/jobs/account/register?role=education_professional'}]
 elif any(term in q for term in ('post a job','employer','recruit','advertise a vacancy')):
  answer='Employers can create an account, complete organisation verification and submit a paid vacancy for review. Candidate registration and job applications are free.'
  links=[{'label':'Employer registration','url':'/jobs/account/register?role=employer'},{'label':'Employer workspace','url':'/jobs/account/login'}]
 elif any(term in q for term in ('job','vacancy','career','employment','hire','hiring','cybersecurity','software engineer','ict professional','machine learning')):
  terms=[t for t in re.findall(r'[a-z0-9]+',q) if len(t)>2 and t not in {'jobs','job','vacancy','vacancies','career','careers','employment','hire','hiring','find','show','me','please','kenya','the','for','in','looking','search'}]
  where='';params=[]
  if terms:
   where=' AND ('+' OR '.join(['j.title LIKE ?' for _ in terms]+['j.specialisation LIKE ?' for _ in terms]+['j.description LIKE ?' for _ in terms])+')'
   params=[f'%{t}%' for t in terms]*3
  found=workforce_active_jobs(where,params,4)
  if found:
   answer='These are current published vacancies from verified employers:'
   links=[{'label':x['title']+' · '+x['organisation_name']+' · '+(x.get('county') or x.get('workplace_type') or 'Kenya'),'url':'/jobs/'+x['slug']} for x in found]
  else:answer='There are no matching published vacancies at the moment. You can browse the job categories, create a free professional account and check again as employers publish roles.';links=[{'label':'All jobs','url':'/jobs'},{'label':'Register as a professional','url':'/jobs/account/register?role=ict_professional'}]
 elif any(term in q for term in ('school','schools','college','university','institution','shule')):
  terms=[t for t in re.findall(r'[a-z0-9]+',q) if len(t)>2 and t not in {'school','schools','college','university','institution','institutions','shule','find','near','please','show','me','the','in','kenya','search'}]
  matches=[]
  if terms:
   cond=' OR '.join(['name LIKE ?' for _ in terms]+['county LIKE ?' for _ in terms]+['town LIKE ?' for _ in terms])
   vals=[f'%{x}%' for x in terms]*3
   with conn() as c:matches=[dict(x) for x in c.execute("SELECT name,slug,county,town FROM schools WHERE status='published' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) AND ("+cond+") ORDER BY name COLLATE NOCASE LIMIT 4",[now(),*vals]).fetchall()]
  if matches:
   answer='Here are published institution profiles that may match your search:'
   links=[{'label':x['name']+' · '+', '.join(v for v in (x.get('town'),x.get('county')) if v),'url':'/school/'+x['slug']} for x in matches]
  else:answer='You can search the national directory by institution name, level, county, town, ownership and other filters.';links=[{'label':'Explore Kenyan schools','url':'/schools'},{'label':'Guided school finder','url':'/find-school'}]
 else:
  answer='I can help you find schools, tutors, teaching and ICT vacancies, or explain how to register and use KenyaSchools. Tell me which one you need.'
  links=[{'label':'Find schools','url':'/schools'},{'label':'Find private teachers','url':'/private-teachers'},{'label':'Explore jobs','url':'/jobs'},{'label':'Create an account','url':'/jobs/account/register'}]
 if allow_ai:
  model_answer=assistant_model_answer(message,answer,links)
  if model_answer:answer=model_answer
 return jsonify({'answer':answer,'links':links,'human_support':True,'mode':'ai' if os.environ.get('OPENAI_API_KEY') else 'directory'})

@app.post('/api/assistant/support')
@limiter.limit('5 per hour')
def kenya_assistant_support():
 data=request.get_json(silent=True) or {}
 account=workforce_account()
 name=safe(data.get('name') or (account or {}).get('full_name'),120)
 email=safe(data.get('email') or (account or {}).get('email'),180).lower()
 topic=safe(data.get('topic') or 'Website assistance',100)
 message=safe(data.get('message'),1800)
 if len(name)<2 or '@' not in email or len(message)<15:return jsonify({'ok':False,'message':'Enter your name, email and a message of at least 15 characters.'}),400
 ticket='KSH'+secrets.token_hex(4).upper()
 with conn() as c:c.execute('INSERT INTO workforce_support_tickets(ticket_code,account_id,name,email,topic,message,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)',(ticket,account['id'] if account else None,name,email,topic,message,now(),now()))
 audit('assistant_support_ticket','workforce_ticket',None,ticket)
 response=jsonify({'ok':True,'ticket':ticket,'message':'Your message has been sent to the KenyaSchools support inbox.'})
 response.headers['Cache-Control']='no-store, no-cache, must-revalidate, max-age=0'
 return response


@app.get('/services')
def services_hub():
 origin=current_site()
 service_items=[
  {'name':'Find and compare schools','audience':'Parents, learners and families','description':'Discover schools, colleges, TVET institutions and universities by location, level and published profile details. Save options, compare institutions and explore campus maps.','url':origin+'/schools','action':'Explore institutions','kind':'internal','service_type':'Education institution discovery'},
  {'name':'Promote an institution','audience':'School owners and administrators','description':'Create an institution listing, present campus information and enquire about paid visibility options. Sponsored placement is distinct from institution verification.','url':origin+'/advertise','action':'List or promote a school','kind':'internal','service_type':'Institution listing and advertising'},
  {'name':'School websites and management portals','audience':'Schools and education providers','description':'Explore digital school presence and portal solutions from Toror Technology and Innovations Limited, including parent, learner and administration workflows.','url':PORTALS_SCHOOL_PORTALS_URL,'action':'Explore school portal solutions','kind':'external','service_type':'School website and portal development'},
  {'name':'Study and work abroad information','audience':'Kenyan students and applicants','description':'Explore destination guides, scholarship information and reviewed global opportunity listings. Confirm requirements and applications with the official institution, employer or authority.','url':origin+'/opportunities-abroad','action':'Explore global opportunities','kind':'internal','service_type':'International education and opportunity information'},
  {'name':'Education and specialist jobs','audience':'Job seekers and employers','description':'Browse published education, teaching, ICT and specialist opportunities, or explore professional and specialist hiring directories.','url':origin+'/jobs','action':'Explore jobs','kind':'internal','service_type':'Education employment discovery'},
  {'name':'Private teachers and tutors','audience':'Families, learners and teachers','description':'Find reviewed teacher and tutor profiles by subject, curriculum, location and lesson format. Check each profile for current availability and published details.','url':origin+'/private-teachers','action':'Find private teachers','kind':'internal','service_type':'Private tutoring discovery'},
  {'name':'Campus Living','audience':'Students and campus communities','description':'Explore accommodation and student-living services through the connected Campus Living hub. Confirm property details, terms and availability with the provider.','url':'https://trorinovationstech.co.ke/','action':'Visit Campus Living','kind':'external','service_type':'Student accommodation and campus living'},
  {'name':'School travel and trips','audience':'Schools, parents and trip organisers','description':'Connect with the school travel service for trip planning and travel enquiries. Confirm itineraries, costs, safety arrangements and booking terms directly.','url':'https://travel.trorinovationstech.co.ke/','action':'Explore school travel','kind':'external','service_type':'School travel and trip services'},
  {'name':'School uniforms and essentials','audience':'Schools, parents and learners','description':'Visit Luxhari for school uniforms and related essentials. Confirm sizing, stock, delivery and return terms with the seller.','url':'https://luxhari.co.ke/','action':'Visit Luxhari','kind':'external','service_type':'School uniforms and essentials'},
  {'name':'Specialist hiring','audience':'Schools and organisations','description':'Discover reviewed education specialists and professional profiles across relevant service categories.','url':origin+'/specialist-hiring','action':'Find specialists','kind':'internal','service_type':'Specialist recruitment discovery'},
 ]
 hub_url=origin+'/services'
 schema_items=[{'@type':'ListItem','position':i+1,'item':{'@type':'Service','name':item['name'],'serviceType':item['service_type'],'description':item['description'],'url':item['url'],'provider':{'@id':origin+'/#organization'}}} for i,item in enumerate(service_items)]
 schema={'@context':'https://schema.org','@graph':[
  {'@type':'CollectionPage','@id':hub_url+'#page','name':'Education and School Services in Kenya','description':'A directory of connected education, institution and student services offered through Kenya Schools and its named service partners.','url':hub_url,'inLanguage':'en-KE','isPartOf':{'@id':origin+'/#website'},'mainEntity':{'@type':'ItemList','name':'Kenya Schools services','numberOfItems':len(schema_items),'itemListElement':schema_items}},
  {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Home','item':origin+'/'},{'@type':'ListItem','position':2,'name':'Services','item':hub_url}]}
 ]}
 return page('services',services=service_items,structured_data=schema)

@app.get('/about')
def about():return page('about')
@app.get('/help')
def help_centre():return page('help',metaTitle='Help Centre | Kenya Schools',metaDescription='Simple guidance for searching institutions, understanding profiles, submitting reviews and contacting Kenya Schools.')
@app.get('/contact')
def contact():return page('contact',sent=request.args.get('sent')=='1',prefillSubject=safe(request.args.get('subject'),160))
@app.post('/contact')
@limiter.limit('8 per hour')
def contact_post():
 if safe(request.form.get('website_confirm'),150):return redirect('/contact?sent=1')
 name=safe(request.form.get('name'),120); message=safe(request.form.get('message'),2500)
 if not name or len(message)<8:return error_page('Complete your message','Enter your name and a message of at least 8 characters.')
 with conn() as c:
  cur=c.execute('INSERT INTO contact_messages(name,email,phone,subject,message,status,created_at) VALUES(?,?,?,?,?,?,?)',(name,safe(request.form.get('email'),160),safe(request.form.get('phone'),60),safe(request.form.get('subject'),160),message,'new',now()))
  token=issue_message_access(c,'contact',cur.lastrowid)
 audit('contact_message_received','contact',None,name)
 return redirect('/conversation/'+token)

@app.get('/conversation/<token>')
def public_conversation(token):
 digest=sha256(safe(token,160).encode()).hexdigest()
 with conn() as c:
  access=c.execute('SELECT message_type,message_id FROM message_access WHERE token_hash=?',(digest,)).fetchone()
  if not access:abort(404)
  kind=access['message_type']; mid=access['message_id']
  tables={'enquiry':('enquiries','name','email','phone','message'),'portal':('portal_enquiries','contact_name','email','phone','message'),'contact':('contact_messages','name','email','phone','message')}
  table,ncol,ecol,pcol,mcol=tables[kind]
  source=c.execute(f'SELECT * FROM {table} WHERE id=?',(mid,)).fetchone()
  if not source:abort(404)
  thread=[dict(x) for x in c.execute('SELECT * FROM message_thread_replies WHERE message_type=? AND message_id=? ORDER BY id ASC',(kind,mid)).fetchall()]
 return page('conversation',conversation=dict(source),conversationType=kind,conversationToken=token,conversationThread=thread,metaTitle='Your Kenya Schools Conversation',robots='noindex,nofollow')

@app.post('/conversation/<token>/reply')
@limiter.limit('12 per hour')
def public_conversation_reply(token):
 digest=sha256(safe(token,160).encode()).hexdigest(); reply=safe(request.form.get('reply_text'),2000)
 if len(reply)<2:return error_page('Message too short','Enter a message before sending.')
 with conn() as c:
  access=c.execute('SELECT message_type,message_id FROM message_access WHERE token_hash=?',(digest,)).fetchone()
  if not access:abort(404)
  c.execute('INSERT INTO message_thread_replies(message_type,message_id,sender_type,reply_text,created_at) VALUES(?,?,?,?,?)',(access['message_type'],access['message_id'],'visitor',reply,now()))
 audit('visitor_replied_in_thread',access['message_type'],access['message_id'],'Visitor replied through private conversation link')
 return redirect('/conversation/'+token+'#conversation')

def build_admin_inbox_threads(c, selected_type='', selected_id=0, mark_selected=False):
 specs=[
  ('enquiry',"SELECT e.id,e.name AS sender,e.email,e.phone,e.message,e.created_at,COALESCE(s.name,'Institution enquiry') AS subject FROM enquiries e LEFT JOIN schools s ON s.id=e.school_id WHERE COALESCE(e.deleted_at,'')=''"),
  ('portal',"SELECT id,contact_name AS sender,email,phone,message,created_at,institution AS subject FROM portal_enquiries WHERE COALESCE(deleted_at,'')=''"),
  ('contact',"SELECT id,name AS sender,email,phone,message,created_at,COALESCE(NULLIF(subject,''),'Website message') AS subject FROM contact_messages WHERE COALESCE(deleted_at,'')=''")]
 threads=[]
 reply_map={}
 for reply in c.execute('SELECT * FROM message_thread_replies ORDER BY id ASC').fetchall():
  reply_map.setdefault(f"{reply['message_type']}:{reply['message_id']}",[]).append(dict(reply))
 read_map={f"{row['message_type']}:{row['message_id']}":dict(row) for row in c.execute('SELECT * FROM admin_message_reads').fetchall()}
 for kind,query in specs:
  for raw in c.execute(query).fetchall():
   item=dict(raw); key=f"{kind}:{item['id']}"; replies=reply_map.get(key,[])
   visitor_ids=[int(reply['id']) for reply in replies if reply['sender_type']=='visitor']
   last_visitor_id=max(visitor_ids,default=0)
   read=read_map.get(key)
   unread=(read is None) or last_visitor_id>int((read or {}).get('last_seen_reply_id') or 0)
   latest_reply=replies[-1] if replies else None
   item.update(message_type=kind,kind_label={'enquiry':'Institution enquiry','portal':'School portal request','contact':'Website message'}[kind],replies=replies,unread=unread,last_message=(latest_reply['reply_text'] if latest_reply else item['message']),latest_at=(latest_reply['created_at'] if latest_reply else item['created_at']),last_sender=(latest_reply['sender_type'] if latest_reply else 'visitor'),visitor_last_reply_id=last_visitor_id,notification_key=f"{key}:{last_visitor_id if last_visitor_id else 'initial'}",url=f"/admin/inbox?type={kind}&id={item['id']}")
   threads.append(item)
 threads.sort(key=lambda item:(item.get('latest_at') or '',item['id']),reverse=True)
 if selected_type in ('enquiry','portal','contact') and not selected_id:
  threads=[item for item in threads if item['message_type']==selected_type]
 selected=None
 if selected_type in ('enquiry','portal','contact') and selected_id:
  selected=next((item for item in threads if item['message_type']==selected_type and item['id']==selected_id),None)
 if selected is None and threads: selected=threads[0]
 if selected and mark_selected:
  c.execute("""INSERT INTO admin_message_reads(message_type,message_id,last_seen_reply_id,last_seen_at)
   VALUES(?,?,?,?) ON CONFLICT(message_type,message_id) DO UPDATE SET
   last_seen_reply_id=excluded.last_seen_reply_id,last_seen_at=excluded.last_seen_at""",
   (selected['message_type'],selected['id'],selected['visitor_last_reply_id'],now()))
  selected['unread']=False
  selected_key=f"{selected['message_type']}:{selected['id']}"
  # Update the corresponding list item as well; this page is now viewing it.
  for item in threads:
   if f"{item['message_type']}:{item['id']}"==selected_key:item['unread']=False
 return threads,selected

@app.get('/admin/notifications')
def admin_notifications():
 r=admin_required()
 if r:return r
 with conn() as c: threads,_selected=build_admin_inbox_threads(c)
 unread=[item for item in threads if item['unread']]
 payload={'count':len(unread),'items':[{'key':item['notification_key'],'type':item['message_type'],'id':item['id'],'name':item['sender'],'subject':item['subject'],'snippet':(item['last_message'] or '')[:180],'url':item['url'],'created_at':item['latest_at']} for item in unread[:12]]}
 response=make_response(json.dumps(payload,ensure_ascii=False),200)
 response.headers['Content-Type']='application/json; charset=utf-8'; response.headers['Cache-Control']='no-store, no-cache, must-revalidate, max-age=0'
 return response

@app.post('/admin/messages/reply/<int:reply_id>/edit')
def admin_message_reply_edit(reply_id):
 r=admin_guard()
 if r:return r
 text_value=safe(request.form.get('reply_text'),3000)
 if len(text_value)<2:return error_page('Message too short','Enter a reply containing at least two characters.')
 with conn() as c:
  row=c.execute("SELECT message_type,message_id FROM message_thread_replies WHERE id=? AND sender_type='admin'",(reply_id,)).fetchone()
  if not row:abort(404)
  c.execute("UPDATE message_thread_replies SET reply_text=?,edited_at=? WHERE id=? AND sender_type='admin'",(text_value,now(),reply_id))
 kind=row['message_type']; mid=row['message_id']
 audit('inbox_admin_reply_edited',kind,mid,'Administrator edited a previously sent website reply')
 return redirect(f'/admin/inbox?type={kind}&id={mid}')

@app.post('/admin/messages/reply/<int:reply_id>/delete')
def admin_message_reply_delete(reply_id):
 r=admin_guard()
 if r:return r
 with conn() as c:
  row=c.execute("SELECT message_type,message_id FROM message_thread_replies WHERE id=? AND sender_type='admin'",(reply_id,)).fetchone()
  if not row:abort(404)
  kind=row['message_type']; mid=row['message_id']
  c.execute("DELETE FROM message_thread_replies WHERE id=? AND sender_type='admin'",(reply_id,))
 audit('inbox_admin_reply_deleted',kind,mid,'Administrator deleted one of their own website replies')
 return redirect(f'/admin/inbox?type={kind}&id={mid}')

@app.post('/admin/messages/reply')
def admin_message_reply():
 r=admin_guard()
 if r:return r
 message_type=safe(request.form.get('message_type'),20)
 # Accept the former single-channel field for compatibility with bookmarked/admin pages.
 channels=request.form.getlist('channels')
 if not channels and request.form.get('channel'):
  channels=[safe(request.form.get('channel'),20)]
 channels=[value for value in dict.fromkeys(channels) if value in ('website','email','whatsapp')]
 if not channels:channels=['website']
 # Every response is retained in the website conversation, even when one or
 # both external channels are also selected.
 channels=['website']+[value for value in channels if value in ('email','whatsapp')]
 try: message_id=int(request.form.get('message_id','0'))
 except (TypeError,ValueError): message_id=0
 reply_text=safe(request.form.get('reply_text'),3000)
 if message_type not in ('enquiry','portal','contact') or message_id<1 or len(reply_text)<2:
  return error_page('Reply not ready','Choose a valid conversation and enter a message before continuing.')
 tables={'enquiry':('enquiries','name','email','phone','message'), 'portal':('portal_enquiries','contact_name','email','phone','message'), 'contact':('contact_messages','name','email','phone','message')}
 table,name_col,email_col,phone_col,message_col=tables[message_type]
 with conn() as c:
  row=c.execute(f'SELECT id,{name_col} AS sender,{email_col} AS email,{phone_col} AS phone,{message_col} AS original_message FROM {table} WHERE id=?',(message_id,)).fetchone()
  if not row: abort(404)
  destinations=[]
  for channel in channels:
   if channel=='email':
    recipient=safe(row['email'],200)
    if not recipient:return error_page('No email address','This conversation does not contain an email address. Remove Email from the selected channels or update the contact details.')
    subject='Re: Kenya Schools message'
    if message_type=='contact':subject='Re: '+safe(request.form.get('subject') or 'Your message to Kenya Schools',160)
    destination='mailto:'+recipient+'?subject='+quote_plus(subject)+'&body='+quote_plus(reply_text)
    destinations.append({'channel':'Email','recipient':recipient,'url':destination})
   elif channel=='whatsapp':
    recipient=safe(row['phone'],200); digits=normalise_whatsapp(recipient)
    if not digits:return error_page('Invalid phone number','This conversation does not contain a valid WhatsApp number. Remove WhatsApp from the selected channels or update the contact details.')
    destination='https://wa.me/'+digits+'?text='+quote_plus(reply_text)
    destinations.append({'channel':'WhatsApp','recipient':recipient,'url':destination})
  duplicate=c.execute("SELECT id FROM message_thread_replies WHERE message_type=? AND message_id=? AND sender_type='admin' AND reply_text=? AND created_at>=? ORDER BY id DESC LIMIT 1",(message_type,message_id,reply_text,(datetime.now(timezone.utc)-timedelta(minutes=5)).isoformat())).fetchone()
  if not duplicate:
   c.execute('INSERT INTO message_thread_replies(message_type,message_id,sender_type,reply_text,created_at) VALUES(?,?,?,?,?)',(message_type,message_id,'admin',reply_text,now()))
  for destination in destinations:
   c.execute('INSERT INTO message_replies(message_type,message_id,channel,recipient,reply_text,created_at) VALUES(?,?,?,?,?,?)',(message_type,message_id,destination['channel'].lower(),destination['recipient'],reply_text,now()))
 audit('inbox_reply_multi_channel',message_type,message_id,'Website thread saved; external drafts prepared: '+(', '.join(item['channel'] for item in destinations) or 'none'))
 if not destinations:return redirect(f'/admin/inbox?type={message_type}&id={message_id}')
 return render_template('admin-reply-dispatch.html',destinations=destinations,replyText=reply_text,metaTitle='Send Kenya Schools Reply',robots='noindex,nofollow')

@app.post('/admin/messages/<message_type>/<int:message_id>/delete')
def admin_message_delete(message_type,message_id):
 r=admin_guard()
 if r:return r
 tables={'enquiry':'enquiries','portal':'portal_enquiries','contact':'contact_messages'}
 if message_type not in tables:abort(404)
 table=tables[message_type]
 with conn() as c:
  cur=c.execute(f'UPDATE {table} SET deleted_at=? WHERE id=?',(now(),message_id))
  if not cur.rowcount:abort(404)
 audit('inbox_item_archived',message_type,message_id,'Soft-deleted from active inbox; retained in database')
 return redirect('/admin/inbox')

@app.post('/admin/messages/<message_type>/<int:message_id>/restore')
def admin_message_restore(message_type,message_id):
 r=admin_guard()
 if r:return r
 tables={'enquiry':'enquiries','portal':'portal_enquiries','contact':'contact_messages'}
 if message_type not in tables:abort(404)
 table=tables[message_type]
 with conn() as c:
  cur=c.execute(f"UPDATE {table} SET deleted_at='' WHERE id=?",(message_id,))
  if not cur.rowcount:abort(404)
 audit('inbox_item_restored',message_type,message_id,'Restored to active inbox')
 return redirect('/admin/inbox')

@app.post('/admin/messages/<message_type>/<int:message_id>/purge')
def admin_message_purge(message_type,message_id):
 r=admin_guard()
 if r:return r
 tables={'enquiry':'enquiries','portal':'portal_enquiries','contact':'contact_messages'}
 if message_type not in tables:abort(404)
 table=tables[message_type]
 with conn() as c:
  row=c.execute(f"SELECT id FROM {table} WHERE id=? AND COALESCE(deleted_at,'')<>''",(message_id,)).fetchone()
  if not row:abort(404)
  c.execute('DELETE FROM message_thread_replies WHERE message_type=? AND message_id=?',(message_type,message_id))
  c.execute('DELETE FROM message_replies WHERE message_type=? AND message_id=?',(message_type,message_id))
  c.execute('DELETE FROM message_access WHERE message_type=? AND message_id=?',(message_type,message_id))
  if message_type=='portal':
   # Keep financial records for audit/accounting even when the conversation is purged.
   c.execute('UPDATE payment_records SET portal_enquiry_id=NULL WHERE portal_enquiry_id=?',(message_id,))
  c.execute(f'DELETE FROM {table} WHERE id=?',(message_id,))
 audit('inbox_item_permanently_deleted',message_type,message_id,'Permanently deleted from archived inbox by administrator')
 return redirect('/admin/archive')

@app.post('/admin/portal/<int:portal_id>/update')
def admin_portal_update(portal_id):
 r=admin_guard()
 if r:return r
 status=safe(request.form.get('portal_status'),30)
 if status not in PORTAL_STATUS:return error_page('Invalid portal stage','Choose a valid development stage.')
 note=safe(request.form.get('progress_note'),1200)
 portal_url=safe_url(request.form.get('portal_url'))
 if status=='completed' and not portal_url:return error_page('Portal link required','Add the final portal URL before marking the project completed.')
 with conn() as c:
  portal=c.execute('SELECT * FROM portal_enquiries WHERE id=?',(portal_id,)).fetchone()
  if not portal:abort(404)
  if status=='awaiting_payment' and portal['portal_status']!='approved':
   return error_page('Approve the project first','Move the request to Project approved before asking for the initial deposit.')
  if status in ('design','development','testing','completed'):
   paid=c.execute("SELECT id FROM payment_records WHERE portal_enquiry_id=? AND purpose='School portal development' AND status='paid' LIMIT 1",(portal_id,)).fetchone()
   if not paid:
    return error_page('Initial deposit not confirmed','Design and development stages unlock only after the administrator confirms the initial deposit and its payment reference.')
  cur=c.execute('UPDATE portal_enquiries SET portal_status=?,progress_note=?,portal_url=?,updated_at=? WHERE id=?',(status,note,portal_url,now(),portal_id))
  if not cur.rowcount:abort(404)
  c.execute('INSERT INTO message_thread_replies(message_type,message_id,sender_type,reply_text,created_at) VALUES(?,?,?,?,?)',('portal',portal_id,'admin',f'Progress update: {PORTAL_STATUS[status]}. '+note,now()))
 audit('portal_progress_updated','portal',portal_id,PORTAL_STATUS[status])
 return redirect('/admin/inbox')

@app.post('/admin/featured/reorder')
def admin_featured_reorder():
 r=admin_guard()
 if r:return r
 try: ids=json.loads(request.form.get('ordered_ids','[]'))
 except Exception: ids=[]
 ids=[int(x) for x in ids if str(x).isdigit()][:100]
 with conn() as c:
  c.execute('UPDATE schools SET manual_featured_rank=0')
  for position,school_id in enumerate(ids,1):
   c.execute("UPDATE schools SET manual_featured_rank=?,updated_at=? WHERE id=? AND status='published'",(position,now(),school_id))
 audit('featured_school_order_updated','school',None,f'{len(ids)} manual featured positions saved')
 return redirect('/admin/featured')

@app.post('/admin/ads/save')
def admin_ad_save():
 r=admin_guard()
 if r:return r
 title=safe(request.form.get('title'),120); subtitle=safe(request.form.get('subtitle'),180); target=safe_url(request.form.get('target_url')); placement=safe(request.form.get('placement'),12)
 screen_scope=safe(request.form.get('screen_scope') or placement,12)
 if not title or not target or placement not in ('screen1','screen2','screen3','screen4') or screen_scope not in ('screen1','screen2','screen3','screen4'):
  return error_page('Complete the campaign','Enter a campaign name, valid destination URL and one of the four screen positions.')
 if screen_scope != placement:
  return error_page('Screen selection mismatch','The campaign form does not match its selected screen. Reopen the campaign from the correct screen tab before saving.')
 slot='left' if placement=='screen1' else 'right'
 try:
  sort_order=max(0,min(10000,int(request.form.get('sort_order') or 0)))
  starts_at=parse_ad_datetime(request.form.get('starts_at'))
  ends_at=parse_ad_datetime(request.form.get('ends_at'))
 except (TypeError,ValueError) as exc:
  return error_page('Check campaign scheduling',str(exc))
 if starts_at and ends_at and starts_at>ends_at:
  return error_page('Invalid campaign schedule','The end time must be after the start time.')
 try: ad_id=int(request.form.get('ad_id','0'))
 except (TypeError,ValueError): ad_id=0
 active=1 if request.form.get('active')=='1' else 0
 scene_ids=request.form.getlist('scene_id[]')
 scene_titles=request.form.getlist('scene_title[]')
 scene_subtitles=request.form.getlist('scene_subtitle[]')
 scene_targets=request.form.getlist('scene_target_url[]')
 scene_durations=request.form.getlist('scene_duration[]')
 scene_transitions=request.form.getlist('scene_transition[]')
 scene_fonts=request.form.getlist('scene_font[]')
 scene_animations=request.form.getlist('scene_animation[]')
 scene_layouts=request.form.getlist('scene_layout[]')
 scene_positions=request.form.getlist('scene_position[]')
 scene_colors=request.form.getlist('scene_color[]')
 scene_title_colors=request.form.getlist('scene_title_color[]')
 scene_subtitle_colors=request.form.getlist('scene_subtitle_color[]')
 scene_cta_colors=request.form.getlist('scene_cta_color[]')
 scene_title_sizes=request.form.getlist('scene_title_size[]')
 scene_subtitle_sizes=request.form.getlist('scene_subtitle_size[]')
 scene_backgrounds=request.form.getlist('scene_background[]')
 scene_delays=request.form.getlist('scene_text_delay[]')
 scene_title_x=request.form.getlist('scene_title_x[]')
 scene_title_y=request.form.getlist('scene_title_y[]')
 scene_subtitle_x=request.form.getlist('scene_subtitle_x[]')
 scene_subtitle_y=request.form.getlist('scene_subtitle_y[]')
 scene_qr_urls=request.form.getlist('scene_qr_url[]')
 scene_qr_x=request.form.getlist('scene_qr_x[]')
 scene_qr_y=request.form.getlist('scene_qr_y[]')
 scene_fits=request.form.getlist('scene_media_fit[]')
 scene_media_x=request.form.getlist('scene_media_x[]')
 scene_media_y=request.form.getlist('scene_media_y[]')
 scene_alignments=request.form.getlist('scene_alignment[]')
 scene_ctas=request.form.getlist('scene_cta[]')
 scene_files=request.files.getlist('scene_media[]')
 scene_clear_media=request.form.getlist('scene_clear_media[]')
 # Accept the earlier single-media form during a rolling deployment.
 legacy_upload=request.files.get('media') or request.files.get('image')
 if not scene_ids:
  scene_ids=['0']; scene_titles=[title]; scene_subtitles=[subtitle]; scene_targets=['']; scene_durations=['8']; scene_transitions=['fade']; scene_fonts=['modern']; scene_animations=['fade-up']; scene_layouts=['cinematic']; scene_positions=['left']; scene_colors=['#ffffff']; scene_title_colors=['#ffffff']; scene_subtitle_colors=['#ffffff']; scene_cta_colors=['#17232d']; scene_title_sizes=['38']; scene_subtitle_sizes=['18']; scene_backgrounds=['#10283f']; scene_delays=['0']; scene_title_x=['8']; scene_title_y=['38']; scene_subtitle_x=['8']; scene_subtitle_y=['57']; scene_qr_urls=['']; scene_qr_x=['88']; scene_qr_y=['82']; scene_fits=['cover']; scene_media_x=['50']; scene_media_y=['50']; scene_alignments=['left']; scene_ctas=['']; scene_clear_media=['0']; scene_files=[legacy_upload]
 if not (1 <= len(scene_ids) <= 20):
  return error_page('Campaign scene limit','A campaign must contain between 1 and 20 scenes.')
 scene_payload=[]
 saved_files=[]
 with conn() as c:
  old=c.execute('SELECT * FROM site_ads WHERE id=?',(ad_id,)).fetchone() if ad_id else None
  if ad_id and not old: abort(404)
  if old:
   stored_placement=old['placement'] or ('screen1' if old['slot']=='left' else 'screen2')
   if stored_placement != screen_scope:
    return error_page('Campaign belongs to another screen',f'This campaign belongs to {stored_placement.replace("screen", "Screen ")}. It has not been changed. Open that screen and edit the campaign there.')
   # Keep an existing campaign pinned to its original screen. A save may
   # update this one campaign's content and publish state, never move siblings.
   placement=stored_placement
   slot='left' if placement=='screen1' else 'right'
  elif screen_scope != placement:
   return error_page('Campaign screen mismatch','A new campaign must be saved to the screen where it was created.')
  old_scenes={int(x['id']):dict(x) for x in c.execute('SELECT * FROM site_ad_scenes WHERE ad_id=?',(ad_id,)).fetchall()} if ad_id else {}
  before_snapshot=dict(old) if old else None
  if before_snapshot is not None: before_snapshot['_scene_snapshot']=[{k:v for k,v in item.items() if k not in ('ad_id','created_at','updated_at')} for item in old_scenes.values()]
  if len(scene_files)<len(scene_ids): scene_files += [None]*(len(scene_ids)-len(scene_files))
  for idx,raw_id in enumerate(scene_ids):
   try: scene_id=int(raw_id or 0)
   except (TypeError,ValueError): return error_page('Invalid scene','Refresh the Ad Studio and try again.')
   if scene_id and scene_id not in old_scenes:
    return error_page('Invalid scene','A scene could not be matched to this campaign. Refresh and try again.')
   previous=old_scenes.get(scene_id,{})
   # Legacy single-image/video adverts are wrapped as their first scene on first edit.
   fallback=old if old and scene_id==0 and idx==0 and not old_scenes else {}
   image_path=previous.get('image_path','') or fallback.get('image_path','')
   video_path=previous.get('video_path','') or fallback.get('video_path','')
   if idx < len(scene_clear_media) and scene_clear_media[idx] == '1':
    image_path=''; video_path=''
   uploaded=scene_files[idx]
   if uploaded and uploaded.filename:
    ext=Path(secure_filename(uploaded.filename)).suffix.lower()
    mime=(uploaded.mimetype or '').lower()
    uploaded.seek(0,2); size=uploaded.tell(); uploaded.seek(0)
    image_types={'image/jpeg':{'.jpg','.jpeg'},'image/png':{'.png'},'image/webp':{'.webp'}}
    video_types={'video/mp4':{'.mp4'},'video/webm':{'.webm'}}
    if mime in image_types and ext in image_types[mime] and size<=8*1024*1024:
     filename=f'ad-scene-{secrets.token_hex(8)}{ext}'; uploaded.save(UPLOAD/filename); image_path='/uploads/'+filename; video_path=''; saved_files.append(filename)
    elif mime in video_types and ext in video_types[mime] and size<=30*1024*1024:
     filename=f'ad-scene-{secrets.token_hex(8)}{ext}'; uploaded.save(UPLOAD/filename); video_path='/uploads/'+filename; image_path=''; saved_files.append(filename)
    else:
     return error_page('Unsupported scene media','Each scene accepts JPG, PNG or WebP up to 8MB, or MP4 / WebM video up to 30MB. The total request limit is 120MB.')
   scene_title=safe(scene_titles[idx] if idx<len(scene_titles) else '',120)
   scene_subtitle=safe(scene_subtitles[idx] if idx<len(scene_subtitles) else '',180)
   raw_scene_target=safe(scene_targets[idx] if idx<len(scene_targets) else '',500)
   scene_target=safe_url(raw_scene_target) if raw_scene_target else ''
   if raw_scene_target and not scene_target:return error_page('Invalid scene destination','Use a complete https:// destination or leave it blank to use the campaign destination.')
   try: duration=max(3,min(60,int(scene_durations[idx] if idx<len(scene_durations) else 8)))
   except (TypeError,ValueError): return error_page('Invalid scene duration','Set each image scene to show for 3–60 seconds.')
   transition=(scene_transitions[idx] if idx<len(scene_transitions) else 'fade')
   if transition not in ('fade','cut','slide'): transition='fade'
   font_family=(scene_fonts[idx] if idx<len(scene_fonts) else 'modern')
   if font_family not in ('modern','editorial','rounded','condensed','classic'): font_family='modern'
   text_animation=(scene_animations[idx] if idx<len(scene_animations) else 'fade-up')
   if text_animation not in ('fade-up','fade','zoom','type','none','color-cycle'): text_animation='fade-up'
   layout_style=(scene_layouts[idx] if idx<len(scene_layouts) else 'cinematic')
   if layout_style not in ('overlay','cinematic','clean','poster','minimal'): layout_style='cinematic'
   text_position=(scene_positions[idx] if idx<len(scene_positions) else 'left')
   if text_position not in ('left','center','right'): text_position='left'
   text_color=(scene_colors[idx] if idx<len(scene_colors) else '#ffffff')
   if not re.fullmatch(r'#[0-9a-fA-F]{6}',text_color): text_color='#ffffff'
   title_color=scene_title_colors[idx] if idx<len(scene_title_colors) else text_color
   subtitle_color=scene_subtitle_colors[idx] if idx<len(scene_subtitle_colors) else text_color
   cta_color=scene_cta_colors[idx] if idx<len(scene_cta_colors) else '#17232d'
   if not re.fullmatch(r'#[0-9a-fA-F]{6}',title_color): title_color=text_color
   if not re.fullmatch(r'#[0-9a-fA-F]{6}',subtitle_color): subtitle_color=text_color
   if not re.fullmatch(r'#[0-9a-fA-F]{6}',cta_color): cta_color='#17232d'
   background_color=(scene_backgrounds[idx] if idx<len(scene_backgrounds) else '#10283f')
   if not re.fullmatch(r'#[0-9a-fA-F]{6}',background_color): background_color='#10283f'
   def bounded_int(values, default, low, high):
    try:return max(low,min(high,int(values[idx] if idx<len(values) else default)))
    except (TypeError,ValueError):return default
   title_size=bounded_int(scene_title_sizes,38,18,100)
   subtitle_size=bounded_int(scene_subtitle_sizes,18,10,60)
   text_delay=bounded_int(scene_delays,0,0,30)
   title_x=bounded_int(scene_title_x,8,0,100); title_y=bounded_int(scene_title_y,38,0,100)
   subtitle_x=bounded_int(scene_subtitle_x,8,0,100); subtitle_y=bounded_int(scene_subtitle_y,57,0,100)
   qr_x=bounded_int(scene_qr_x,88,0,100); qr_y=bounded_int(scene_qr_y,82,0,100)
   media_x=bounded_int(scene_media_x,50,0,100); media_y=bounded_int(scene_media_y,50,0,100)
   text_alignment=(scene_alignments[idx] if idx<len(scene_alignments) else 'left')
   if text_alignment not in ('left','center','right'):text_alignment='left'
   raw_qr=safe(scene_qr_urls[idx] if idx<len(scene_qr_urls) else '',500)
   qr_url=safe_url(raw_qr) if raw_qr else ''
   if raw_qr and not qr_url:return error_page('Invalid QR destination','Use a complete https:// URL for the QR code, or leave it blank.')
   media_fit=(scene_fits[idx] if idx<len(scene_fits) else 'cover')
   if media_fit not in ('cover','contain'):media_fit='cover'
   cta_text=safe(scene_ctas[idx] if idx<len(scene_ctas) else '',60)
   if not image_path and not video_path and not any((scene_title,scene_subtitle,cta_text,qr_url)):
    return error_page('Scene is empty',f'Add an image, video, text or QR code to scene {idx+1} before saving.')
   scene_payload.append({'id':scene_id,'title':scene_title,'subtitle':scene_subtitle,'image_path':image_path,'video_path':video_path,'target_url':scene_target,'duration_seconds':duration,'sort_order':idx,'transition':transition,'font_family':font_family,'text_animation':text_animation,'layout_style':layout_style,'text_position':text_position,'text_color':text_color,'title_color':title_color,'subtitle_color':subtitle_color,'cta_color':cta_color,'title_size':title_size,'subtitle_size':subtitle_size,'background_color':background_color,'text_delay':text_delay,'title_x':title_x,'title_y':title_y,'subtitle_x':subtitle_x,'subtitle_y':subtitle_y,'qr_url':qr_url,'qr_x':qr_x,'qr_y':qr_y,'media_fit':media_fit,'media_x':media_x,'media_y':media_y,'text_alignment':text_alignment,'cta_text':cta_text})
  if ad_id:
   before=dict(old)
   before['scenes']=[dict(x) for x in old_scenes.values()]
   c.execute("UPDATE site_ads SET title=?,subtitle=?,target_url=?,sort_order=?,active=?,starts_at=?,ends_at=?,updated_at=? WHERE id=? AND COALESCE(NULLIF(placement,''),CASE WHEN slot='left' THEN 'screen1' ELSE 'screen2' END)=?",
    (title,subtitle,target,sort_order,active,starts_at,ends_at,now(),ad_id,placement))
   if c.execute('SELECT changes()').fetchone()[0] != 1:
    return error_page('Campaign was not saved','The selected campaign no longer belongs to this screen. No other adverts were changed. Refresh the Ad Studio and try again.')
  else:
   cur=c.execute('INSERT INTO site_ads(title,subtitle,image_path,video_path,target_url,slot,placement,sort_order,active,starts_at,ends_at,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
    (title,subtitle,'','',target,slot,placement,sort_order,active,starts_at,ends_at,now(),now()))
   ad_id=cur.lastrowid
  retained=[]
  for scene in scene_payload:
   values=(ad_id,scene['title'],scene['subtitle'],scene['image_path'],scene['video_path'],scene['target_url'],scene['duration_seconds'],scene['sort_order'],scene['transition'],now())
   if scene['id']:
    c.execute('UPDATE site_ad_scenes SET title=?,subtitle=?,image_path=?,video_path=?,target_url=?,duration_seconds=?,sort_order=?,transition=?,font_family=?,text_animation=?,layout_style=?,text_position=?,text_color=?,title_color=?,subtitle_color=?,cta_color=?,title_size=?,subtitle_size=?,background_color=?,text_delay=?,title_x=?,title_y=?,subtitle_x=?,subtitle_y=?,qr_url=?,qr_x=?,qr_y=?,media_fit=?,media_x=?,media_y=?,text_alignment=?,cta_text=?,updated_at=? WHERE id=? AND ad_id=?',
      (scene['title'],scene['subtitle'],scene['image_path'],scene['video_path'],scene['target_url'],scene['duration_seconds'],scene['sort_order'],scene['transition'],scene['font_family'],scene['text_animation'],scene['layout_style'],scene['text_position'],scene['text_color'],scene['title_color'],scene['subtitle_color'],scene['cta_color'],scene['title_size'],scene['subtitle_size'],scene['background_color'],scene['text_delay'],scene['title_x'],scene['title_y'],scene['subtitle_x'],scene['subtitle_y'],scene['qr_url'],scene['qr_x'],scene['qr_y'],scene['media_fit'],scene['media_x'],scene['media_y'],scene['text_alignment'],scene['cta_text'],now(),scene['id'],ad_id))
    retained.append(scene['id'])
   else:
    cur=c.execute('INSERT INTO site_ad_scenes(ad_id,title,subtitle,image_path,video_path,target_url,duration_seconds,sort_order,transition,font_family,text_animation,layout_style,text_position,text_color,title_color,subtitle_color,cta_color,title_size,subtitle_size,background_color,text_delay,title_x,title_y,subtitle_x,subtitle_y,qr_url,qr_x,qr_y,media_fit,media_x,media_y,text_alignment,cta_text,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(ad_id,scene['title'],scene['subtitle'],scene['image_path'],scene['video_path'],scene['target_url'],scene['duration_seconds'],scene['sort_order'],scene['transition'],scene['font_family'],scene['text_animation'],scene['layout_style'],scene['text_position'],scene['text_color'],scene['title_color'],scene['subtitle_color'],scene['cta_color'],scene['title_size'],scene['subtitle_size'],scene['background_color'],scene['text_delay'],scene['title_x'],scene['title_y'],scene['subtitle_x'],scene['subtitle_y'],scene['qr_url'],scene['qr_x'],scene['qr_y'],scene['media_fit'],scene['media_x'],scene['media_y'],scene['text_alignment'],scene['cta_text'],now(),now()))
    retained.append(cur.lastrowid)
  placeholders=','.join('?' for _ in retained)
  c.execute(f'DELETE FROM site_ad_scenes WHERE ad_id=? AND id NOT IN ({placeholders})',[ad_id,*retained])
  first=scene_payload[0]
  c.execute('UPDATE site_ads SET image_path=?,video_path=?,updated_at=? WHERE id=?',(first['image_path'],first['video_path'],now(),ad_id))
  after=c.execute('SELECT * FROM site_ads WHERE id=?',(ad_id,)).fetchone()
  store_ad_version(c,ad_id,'updated' if old else 'created',before if old else None,after)
 audit('tv_ad_campaign_saved','advert',ad_id,title+' · '+placement+' · '+str(len(scene_payload))+' scenes · this campaign only')
 return redirect(f'/admin/ad-studio?tier={placement}&ad_id={ad_id}&saved=1')

@app.post('/admin/ads/<int:ad_id>/delete')
def admin_ad_delete(ad_id):
 r=admin_guard()
 if r:return r
 with conn() as c:
  old=c.execute('SELECT * FROM site_ads WHERE id=?',(ad_id,)).fetchone()
  if not old:abort(404)
  store_ad_version(c,ad_id,'deleted',old,None)
  c.execute('DELETE FROM site_ads WHERE id=?',(ad_id,))
 audit('side_ad_deleted','advert',ad_id,'Advert removed from rotation; the edit history is retained')
 return redirect('/admin/ad-studio')

@app.post('/admin/portal-pricing')
def admin_portal_pricing_save():
 r=admin_guard()
 if r:return r
 # Validate every field before writing any of them, so one bad value cannot
 # leave the pricing table partially updated.
 parsed={}
 for key in PORTAL_PRICE_KEYS.values():
  raw=safe(request.form.get(key),40)
  if raw=='':
   parsed[key]=None
   continue
  try:
   numeric=float(raw)
   if not numeric.is_integer(): raise ValueError
   parsed[key]=max(0,min(100000000,int(numeric)))
  except (TypeError,ValueError):
   return error_page('Invalid portal price','Enter a whole-number KES amount, use 0 for a free item, or leave the field blank to mark it not configured.')
 try:
  deposit_percent=int(request.form.get('deposit_percent','50'))
  if not 10<=deposit_percent<=100: raise ValueError
 except (TypeError,ValueError):
  return error_page('Invalid deposit percentage','Set the initial deposit between 10% and 100%.')
 with conn() as c:
  for key,value in parsed.items():
   if value is None:
    c.execute('DELETE FROM site_settings WHERE key=?',(key,))
   else:
    c.execute('INSERT INTO site_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,str(value)))
  c.execute("INSERT INTO site_settings(key,value) VALUES('portal_deposit_percent',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(str(deposit_percent),))
 audit('portal_pricing_updated','settings',None,'Portal package pricing and '+str(deposit_percent)+'% initial deposit updated')
 return redirect('/admin/portal-pricing')
@app.post('/sponsored/<int:ad_id>/impression')
@limiter.limit('180 per minute')
def sponsored_ad_impression(ad_id):
 t=now()
 with conn() as c:
  ad=c.execute("SELECT id,COALESCE(NULLIF(placement,''),slot) AS placement FROM site_ads WHERE id=? AND COALESCE(active,1)=1 AND (COALESCE(starts_at,'')='' OR starts_at<=?) AND (COALESCE(ends_at,'')='' OR ends_at>=?)",(ad_id,t,t)).fetchone()
  if not ad:return {'ok':False},404
  c.execute('INSERT INTO site_ad_impressions(ad_id,slot,created_at) VALUES(?,?,?)',(ad_id,ad['placement'],t))
 return {'ok':True}

@app.get('/sponsored/<int:ad_id>/scene/<int:scene_id>')
def sponsored_ad_scene_click(ad_id, scene_id):
 t=now()
 with conn() as c:
  ad=c.execute("SELECT id,target_url FROM site_ads WHERE id=? AND COALESCE(active,1)=1 AND (COALESCE(starts_at,'')='' OR starts_at<=?) AND (COALESCE(ends_at,'')='' OR ends_at>=?)",(ad_id,t,t)).fetchone()
  if not ad: abort(404)
  scene=c.execute('SELECT target_url FROM site_ad_scenes WHERE id=? AND ad_id=?',(scene_id,ad_id)).fetchone() if scene_id else None
  c.execute('INSERT INTO site_ad_clicks(ad_id,created_at) VALUES(?,?)',(ad_id,t))
 destination=safe_url((scene['target_url'] if scene and scene['target_url'] else ad['target_url']))
 return redirect(destination or '/',code=302)

@app.get('/sponsored/<int:ad_id>')
def sponsored_ad_click(ad_id):
 t=now()
 with conn() as c:
  ad=c.execute("SELECT id,target_url FROM site_ads WHERE id=? AND COALESCE(active,1)=1 AND (COALESCE(starts_at,'')='' OR starts_at<=?) AND (COALESCE(ends_at,'')='' OR ends_at>=?)",(ad_id,t,t)).fetchone()
  if not ad:abort(404)
  c.execute('INSERT INTO site_ad_clicks(ad_id,created_at) VALUES(?,?)',(ad_id,t))
 destination=safe_url(ad['target_url'])
 return redirect(destination or '/',code=302)

@app.get('/privacy')
def privacy():return page('privacy')
@app.get('/admin/login')
def admin_login():
 if session.get('admin'):return redirect('/admin')
 session['csrfToken']=secrets.token_hex(32); response=page('admin-login',error=''); return response
@app.post('/admin/login')
@limiter.limit('8 per 15 minutes')
def admin_login_post():
 username=safe(request.form.get('username'),120); password=request.form.get('password','')
 valid_user=hmac.compare_digest(username.encode(),ADMIN_USERNAME.encode())
 valid_pw=bcrypt.checkpw(password.encode(),ADMIN_PASSWORD_HASH) if ADMIN_PASSWORD_HASH and password else (not PROD and password=='admin12345')
 if not(valid_user and valid_pw):audit('admin_login_failed','admin',None,username); return page('admin-login',error='Those login details did not match.'),401
 session.clear()
 try: app.session_interface.regenerate(session)
 except Exception: pass
 session['admin']=True; session['adminUsername']=username; session['csrfToken']=secrets.token_hex(32); session.permanent=True; audit('admin_login','admin',None,username); return redirect('/admin/institutions')
@app.post('/admin/logout')
def admin_logout():
 r=admin_guard()
 if r:return r
 session.clear(); return redirect('/admin/login')
@app.post('/admin/claims/<int:claim_id>/review')
def admin_claim_review(claim_id):
 r=admin_guard()
 if r:return r
 decision=safe(request.form.get('decision'),20)
 if decision not in ('approved','rejected'):return error_page('Choose a decision','Select approve or reject for this school profile claim.')
 with conn() as c: claim=c.execute('SELECT * FROM school_claim_requests WHERE id=?',(claim_id,)).fetchone()
 if not claim:abort(404)
 trust=safe(request.form.get('trust_status'),20)
 if trust not in ('recognised','official'):trust='recognised'
 account_id=None
 if decision=='approved':
  account_id=get_or_create_customer(claim['contact_name'],claim['phone'],claim['email'])
  with conn() as c:
   stamp=now(); verified_at=stamp if trust=='official' else ''
   c.execute("UPDATE schools SET owner_account_id=?,trust_status=?,profile_verified_at=?,updated_at=? WHERE id=?",(account_id,trust,verified_at,stamp,claim['school_id']))
   c.execute("UPDATE school_claim_requests SET status='approved',reviewed_at=? WHERE id=?",(now(),claim_id))
   credentials=c.execute('SELECT password_hash FROM school_claim_passwords WHERE claim_id=?',(claim_id,)).fetchone()
   if credentials:
    c.execute("INSERT INTO school_owner_accounts(school_id,phone,email,password_hash,active,created_at) VALUES(?,?,?,?,1,?) ON CONFLICT(school_id) DO UPDATE SET phone=excluded.phone,email=excluded.email,password_hash=excluded.password_hash,active=1",(claim['school_id'],claim['phone'],claim['email'],credentials['password_hash'],now()))
   c.execute('DELETE FROM school_claim_passwords WHERE claim_id=?',(claim_id,))
 else:
  with conn() as c:
   c.execute("UPDATE school_claim_requests SET status='rejected',reviewed_at=? WHERE id=?",(now(),claim_id))
   c.execute('DELETE FROM school_claim_passwords WHERE claim_id=?',(claim_id,))
 audit('school_profile_claim_'+decision,'school_claim',claim_id,('Linked customer record and marked '+trust) if decision=='approved' else 'Claim request rejected')
 return redirect('/admin/claims')

@app.get('/admin/recording-studio')
def admin_recording_studio():
 r=admin_required()
 if r:return r
 ctx=base_context()
 if not ctx.get('screenRecorderEnabled'):
  return redirect('/admin/settings#screen-recorder')
 ctx.update(robots='noindex,nofollow',activeAdminPage='recording-studio',metaTitle='Screen Recording Studio | Kenya Schools',metaDescription='Record the public Kenya Schools website locally on your computer.',canonical=current_site()+'/admin/recording-studio',isScreenRecorder=True)
 response=make_response(render_template('screen-recorder.html',**ctx))
 response.headers['Cache-Control']='no-store, no-cache, must-revalidate, max-age=0'
 response.headers['Pragma']='no-cache'
 return response

@app.get('/admin/screen-recorder/status')
def admin_screen_recorder_status():
 if not session.get('admin'):
  return jsonify({'enabled':False}),403
 with conn() as c:
  row=c.execute("SELECT value FROM site_settings WHERE key='screen_recorder_enabled'").fetchone()
 value=str(row['value'] if row else '0').strip().lower()
 response=make_response(jsonify({'enabled':value in ('1','true','yes','on','enabled')}))
 response.headers['Cache-Control']='no-store, no-cache, must-revalidate, max-age=0'
 return response

@app.get('/admin')
@app.get('/admin/<section>')
def admin_dashboard(section='overview'):
 allowed_sections={'overview','institutions','claims','reviews','marketplace','inbox','archive','portal-pricing','featured','referrals','visitors','payments','settings','system'}
 if section not in allowed_sections: abort(404)
 r=admin_required()
 if r:return r
 if section=='system':return redirect('/admin/data-vault')
 if section=='visitors':return redirect('/admin/growth')
 with conn() as c:
  schools=[dict(x) for x in c.execute("SELECT * FROM schools ORDER BY CASE status WHEN 'pending' THEN 0 WHEN 'expired' THEN 1 ELSE 2 END,created_at DESC LIMIT 100").fetchall()]
  institution_suggestions=[dict(x) for x in c.execute("SELECT * FROM institution_suggestions ORDER BY CASE status WHEN 'pending' THEN 0 WHEN 'needs_info' THEN 1 ELSE 2 END,id DESC LIMIT 150").fetchall()]
  props=[dict(x) for x in c.execute("SELECT * FROM properties ORDER BY CASE status WHEN 'pending' THEN 0 ELSE 1 END,created_at DESC LIMIT 30").fetchall()]
  errors=[dict(x) for x in c.execute('SELECT * FROM admin_errors ORDER BY id DESC LIMIT 12').fetchall()]
  enquiries=[dict(x) for x in c.execute("SELECT e.*,s.name AS school_name FROM enquiries e LEFT JOIN schools s ON s.id=e.school_id WHERE COALESCE(e.deleted_at,'')='' ORDER BY e.id DESC").fetchall()]
  portals=[dict(x) for x in c.execute("SELECT * FROM portal_enquiries WHERE COALESCE(deleted_at,'')='' ORDER BY id DESC").fetchall()]
  messages=[dict(x) for x in c.execute("SELECT * FROM contact_messages WHERE COALESCE(deleted_at,'')='' ORDER BY id DESC").fetchall()]
  archived_enquiries=[dict(x) for x in c.execute("SELECT e.*,s.name AS school_name FROM enquiries e LEFT JOIN schools s ON s.id=e.school_id WHERE COALESCE(e.deleted_at,'')<>'' ORDER BY e.id DESC LIMIT 100").fetchall()]
  archived_portals=[dict(x) for x in c.execute("SELECT * FROM portal_enquiries WHERE COALESCE(deleted_at,'')<>'' ORDER BY id DESC LIMIT 100").fetchall()]
  archived_messages=[dict(x) for x in c.execute("SELECT * FROM contact_messages WHERE COALESCE(deleted_at,'')<>'' ORDER BY id DESC LIMIT 100").fetchall()]
  message_replies={}
  for reply in c.execute('SELECT * FROM message_replies ORDER BY id DESC LIMIT 500').fetchall():
   key=f"{reply['message_type']}:{reply['message_id']}"
   message_replies.setdefault(key,[]).append(dict(reply))
  message_thread_replies={}
  for reply in c.execute('SELECT * FROM message_thread_replies ORDER BY id DESC LIMIT 1000').fetchall():
   key=f"{reply['message_type']}:{reply['message_id']}"
   message_thread_replies.setdefault(key,[]).append(dict(reply))
  site_ads=[dict(x) for x in c.execute("SELECT a.*, (SELECT COUNT(*) FROM site_ad_clicks sc WHERE sc.ad_id=a.id) AS clicks, (SELECT COUNT(*) FROM site_ad_impressions si WHERE si.ad_id=a.id) AS impressions, (SELECT COUNT(*) FROM site_ad_versions sv WHERE sv.ad_id=a.id) AS edit_count FROM site_ads a WHERE NOT (lower(COALESCE(a.target_url,'')) LIKE '%kenyanschools.co.ke/advertise%' AND (a.title LIKE 'Kenya Schools · Screen %' OR a.title IN ('Kenya Schools · VVIP spotlight','Kenya Schools · VIP discovery'))) ORDER BY CASE COALESCE(NULLIF(a.placement,''),a.slot) WHEN 'screen1' THEN 1 WHEN 'left' THEN 1 WHEN 'screen2' THEN 2 WHEN 'right' THEN 2 WHEN 'screen3' THEN 3 WHEN 'screen4' THEN 4 ELSE 5 END,a.sort_order,a.id DESC").fetchall()]
  for ad in site_ads:
   ad['scenes']=[dict(x) for x in c.execute('SELECT * FROM site_ad_scenes WHERE ad_id=? ORDER BY sort_order,id',(ad['id'],)).fetchall()]
   if not ad['scenes']:
    ad['scenes']=[{'id':0,'title':ad.get('title',''),'subtitle':ad.get('subtitle',''),'image_path':ad.get('image_path',''),'video_path':ad.get('video_path',''),'target_url':'','duration_seconds':8,'sort_order':0,'transition':'fade','text_animation':'type','layout_style':'overlay','text_color':'#ffffff','title_color':'#ffffff','subtitle_color':'#ffffff','cta_color':'#17232d'}]
   ad['versions']=[dict(v) for v in c.execute('SELECT action,created_at,changed_by,before_json,after_json FROM site_ad_versions WHERE ad_id=? ORDER BY id DESC LIMIT 8',(ad['id'],)).fetchall()]
   for version in ad['versions']:
    try: version['before_data']=json.loads(version.get('before_json') or '{}')
    except Exception: version['before_data']={}
    try: version['after_data']=json.loads(version.get('after_json') or '{}')
    except Exception: version['after_data']={}
  featured_schools=[dict(x) for x in c.execute("SELECT id,name,county,slug,manual_featured_rank FROM schools WHERE status='published' ORDER BY CASE WHEN manual_featured_rank>0 THEN 0 ELSE 1 END,manual_featured_rank,name COLLATE NOCASE LIMIT 80").fetchall()]
  school_claims=[dict(x) for x in c.execute("SELECT r.*,s.name AS school_name,s.slug AS school_slug,s.county,s.town,CASE WHEN cp.claim_id IS NULL THEN 0 ELSE 1 END AS owner_access_ready FROM school_claim_requests r JOIN schools s ON s.id=r.school_id LEFT JOIN school_claim_passwords cp ON cp.claim_id=r.id ORDER BY CASE r.status WHEN 'pending' THEN 0 ELSE 1 END,r.id DESC LIMIT 150").fetchall()]
  school_owner_updates=[dict(x) for x in c.execute("SELECT u.*,s.name AS school_name,o.phone,o.email FROM school_owner_update_requests u JOIN schools s ON s.id=u.school_id JOIN school_owner_accounts o ON o.id=u.owner_id ORDER BY CASE u.status WHEN 'pending' THEN 0 ELSE 1 END,u.id DESC LIMIT 100").fetchall()]
  for item in school_owner_updates:
   try:item['changes']=json.loads(item.get('changes_json') or '{}')
   except Exception:item['changes']={}
  school_intakes=[dict(x) for x in c.execute("SELECT i.*,s.name AS school_name,o.phone,o.email FROM school_intake_notices i JOIN schools s ON s.id=i.school_id JOIN school_owner_accounts o ON o.id=i.owner_id ORDER BY CASE i.status WHEN 'pending' THEN 0 ELSE 1 END,i.id DESC LIMIT 100").fetchall()]
  school_owners=[dict(x) for x in c.execute("SELECT o.*,s.name AS school_name FROM school_owner_accounts o JOIN schools s ON s.id=o.school_id ORDER BY o.id DESC LIMIT 100").fetchall()]
  reviews=[dict(x) for x in c.execute("SELECT r.*,s.name AS school_name,s.slug AS school_slug FROM institution_reviews r JOIN schools s ON s.id=r.school_id ORDER BY CASE r.status WHEN 'pending' THEN 0 WHEN 'approved' THEN 1 ELSE 2 END,r.created_at DESC LIMIT 80").fetchall()]
  recent_activity=[dict(x) for x in c.execute('SELECT action,record_type,record_id,detail,created_at FROM audit_events ORDER BY id DESC LIMIT 8').fetchall()]
  stats={k:c.execute(sql).fetchone()[0] for k,sql in [('schools',"SELECT COUNT(*) FROM schools WHERE status='published'"),('pending',"SELECT COUNT(*) FROM schools WHERE status='pending'"),('expired',"SELECT COUNT(*) FROM schools WHERE status='expired'"),('properties',"SELECT COUNT(*) FROM properties WHERE status='pending'"),('enquiries','SELECT COUNT(*) FROM enquiries'),('reviews_pending',"SELECT COUNT(*) FROM institution_reviews WHERE status='pending'"),('reviews_approved',"SELECT COUNT(*) FROM institution_reviews WHERE status='approved'"),('reviews_total',"SELECT COUNT(*) FROM institution_reviews"),('institution_suggestions_pending',"SELECT COUNT(*) FROM institution_suggestions WHERE status='pending'"),('claims_pending',"SELECT COUNT(*) FROM school_claim_requests WHERE status='pending'"),('corrections_pending',"SELECT COUNT(*) FROM school_owner_update_requests WHERE status='pending'"),('visitors_today',"SELECT COUNT(DISTINCT visitor_key) FROM visitor_events WHERE date(datetime(created_at,'+3 hours'))=date('now','+3 hours') AND path NOT IN ('/service-worker.js','/manifest.webmanifest','/offline.html','/llms.txt') AND path NOT LIKE '/ad-qr/%' AND path NOT LIKE '/track-portal/%'"),('visits_today',"SELECT COUNT(*) FROM visitor_events WHERE date(datetime(created_at,'+3 hours'))=date('now','+3 hours') AND path NOT IN ('/service-worker.js','/manifest.webmanifest','/offline.html','/llms.txt') AND path NOT LIKE '/ad-qr/%' AND path NOT LIKE '/track-portal/%'"),('visitors_7d',"SELECT COUNT(DISTINCT visitor_key) FROM visitor_events WHERE datetime(created_at)>=datetime('now','-7 days') AND path NOT IN ('/service-worker.js','/manifest.webmanifest','/offline.html','/llms.txt') AND path NOT LIKE '/ad-qr/%' AND path NOT LIKE '/track-portal/%'"),('visitors_30d',"SELECT COUNT(DISTINCT visitor_key) FROM visitor_events WHERE datetime(created_at)>=datetime('now','-30 days') AND path NOT IN ('/service-worker.js','/manifest.webmanifest','/offline.html','/llms.txt') AND path NOT LIKE '/ad-qr/%' AND path NOT LIKE '/track-portal/%'"),('views_7d',"SELECT COUNT(*) FROM visitor_events WHERE datetime(created_at)>=datetime('now','-7 days') AND path NOT IN ('/service-worker.js','/manifest.webmanifest','/offline.html','/llms.txt') AND path NOT LIKE '/ad-qr/%' AND path NOT LIKE '/track-portal/%'"),('views_30d',"SELECT COUNT(*) FROM visitor_events WHERE datetime(created_at)>=datetime('now','-30 days') AND path NOT IN ('/service-worker.js','/manifest.webmanifest','/offline.html','/llms.txt') AND path NOT LIKE '/ad-qr/%' AND path NOT LIKE '/track-portal/%'"),('visitors_total',"SELECT COUNT(DISTINCT visitor_key) FROM visitor_events WHERE path NOT IN ('/service-worker.js','/manifest.webmanifest','/offline.html','/llms.txt') AND path NOT LIKE '/ad-qr/%' AND path NOT LIKE '/track-portal/%'"),('accounts','SELECT COUNT(*) FROM customer_accounts')]}
  settings={r['key']:r['value'] for r in c.execute('SELECT key,value FROM site_settings')}
  if not settings.get('contact_email'):settings['contact_email']='tororinnovations@gmail.com'
  visitor_range_options=[('today','Today'),('7d','Last 7 days'),('30d','Last 30 days'),('3m','Last 3 months'),('6m','Last 6 months'),('1y','Last 12 months'),('3y','Last 3 years'),('all','All recorded history')]
  visitor_group_options=[('day','Daily'),('week','Weekly'),('month','Monthly'),('quarter','Quarterly'),('year','Yearly')]
  visitor_range=request.args.get('range','30d')
  if visitor_range not in {item[0] for item in visitor_range_options}: visitor_range='30d'
  visitor_group=request.args.get('group','day')
  if visitor_group not in {item[0] for item in visitor_group_options}: visitor_group='day'
  visitor_period_filters={
   'today':"date(datetime(created_at,'+3 hours'))=date('now','+3 hours')",
   '7d':"datetime(created_at,'+3 hours')>=datetime('now','+3 hours','-7 days')",
   '30d':"datetime(created_at,'+3 hours')>=datetime('now','+3 hours','-30 days')",
   '3m':"datetime(created_at,'+3 hours')>=datetime('now','+3 hours','-3 months')",
   '6m':"datetime(created_at,'+3 hours')>=datetime('now','+3 hours','-6 months')",
   '1y':"datetime(created_at,'+3 hours')>=datetime('now','+3 hours','-1 year')",
   '3y':"datetime(created_at,'+3 hours')>=datetime('now','+3 hours','-3 years')",
   'all':'1=1'
  }
  visitor_group_expressions={
   'day':"date(datetime(created_at,'+3 hours'))",
   'week':"strftime('%Y-W%W',datetime(created_at,'+3 hours'))",
   'month':"strftime('%Y-%m',datetime(created_at,'+3 hours'))",
   'quarter':"(strftime('%Y',datetime(created_at,'+3 hours')) || '-Q' || CAST(((CAST(strftime('%m',datetime(created_at,'+3 hours')) AS INTEGER)-1)/3)+1 AS INTEGER))",
   'year':"strftime('%Y',datetime(created_at,'+3 hours'))"
  }
  visitor_where=visitor_period_filters[visitor_range] + " AND path NOT IN ('/service-worker.js','/manifest.webmanifest','/offline.html','/llms.txt') AND path NOT LIKE '/ad-qr/%' AND path NOT LIKE '/track-portal/%'"
  visitor_group_expr=visitor_group_expressions[visitor_group]
  visitor_range_label=dict(visitor_range_options)[visitor_range]
  visitor_group_label=dict(visitor_group_options)[visitor_group]
  visitor_report_unique=c.execute(f"SELECT COUNT(DISTINCT visitor_key) FROM visitor_events WHERE {visitor_where}").fetchone()[0]
  visitor_report_views=c.execute(f"SELECT COUNT(*) FROM visitor_events WHERE {visitor_where}").fetchone()[0]
  visitor_paths=[dict(x) for x in c.execute(f"SELECT path,COUNT(*) AS hits,COUNT(DISTINCT visitor_key) AS visitors FROM visitor_events WHERE {visitor_where} GROUP BY path ORDER BY hits DESC LIMIT 12").fetchall()]
  visitor_history=[dict(x) for x in c.execute(f"SELECT {visitor_group_expr} AS period,COUNT(DISTINCT visitor_key) AS visitors,COUNT(*) AS views FROM visitor_events WHERE {visitor_where} GROUP BY period ORDER BY period DESC LIMIT 400").fetchall()]
  max_visitor_views=max((int(row['views'] or 0) for row in visitor_history),default=1) or 1
  for row in visitor_history: row['bar_width']=max(2,round((int(row['views'] or 0)/max_visitor_views)*100))
  visitor_history.reverse()
  visitor_days=visitor_history
  accounts=[dict(x) for x in c.execute('SELECT * FROM customer_accounts ORDER BY id DESC LIMIT 30').fetchall()]
  payments=[dict(x) for x in c.execute("SELECT p.*,a.full_name,a.phone,a.email,s.name AS school_name FROM payment_records p LEFT JOIN customer_accounts a ON a.id=p.account_id LEFT JOIN schools s ON s.id=p.school_id ORDER BY p.id DESC LIMIT 40").fetchall()]
  c.execute("UPDATE referral_rewards SET status='payable' WHERE status='pending_clearance' AND available_at<=?",(now(),))
  referrers=[dict(x) for x in c.execute("SELECT rp.*,COUNT(DISTINCT sr.id) AS referral_count,COUNT(DISTINCT CASE WHEN sr.status='converted' THEN sr.id END) AS converted_count,COALESCE(SUM(CASE WHEN rr.status IN ('pending_clearance','payable') THEN rr.amount_kes ELSE 0 END),0) AS unpaid_kes,COALESCE(SUM(CASE WHEN rr.status='paid' THEN rr.amount_kes ELSE 0 END),0) AS paid_kes FROM referral_partners rp LEFT JOIN school_referrals sr ON sr.referrer_id=rp.id LEFT JOIN referral_rewards rr ON rr.referral_id=sr.id GROUP BY rp.id ORDER BY rp.id DESC LIMIT 100").fetchall()]
  referral_items=[dict(x) for x in c.execute("SELECT rr.*,rp.full_name AS referrer_name,rp.phone AS referrer_phone,s.name AS school_name,p.amount AS advert_amount,p.reference AS advert_reference FROM referral_rewards rr JOIN school_referrals sr ON sr.id=rr.referral_id JOIN referral_partners rp ON rp.id=sr.referrer_id JOIN schools s ON s.id=sr.school_id JOIN payment_records p ON p.id=rr.payment_record_id ORDER BY rr.id DESC LIMIT 100").fetchall()]
  unconverted_referrals=[dict(x) for x in c.execute("SELECT sr.id,sr.created_at,rp.full_name AS referrer_name,rp.phone AS referrer_phone,s.name AS school_name,s.county FROM school_referrals sr JOIN referral_partners rp ON rp.id=sr.referrer_id JOIN schools s ON s.id=sr.school_id WHERE sr.status='registered' AND NOT EXISTS (SELECT 1 FROM payment_records p WHERE p.referral_id=sr.id AND p.purpose='Institution promotion' AND p.status NOT IN ('rejected','refunded')) ORDER BY sr.id DESC LIMIT 100").fetchall()]
  referral_stats={'partners':c.execute('SELECT COUNT(*) FROM referral_partners').fetchone()[0],'referrals':c.execute('SELECT COUNT(*) FROM school_referrals').fetchone()[0],'converted':c.execute("SELECT COUNT(*) FROM school_referrals WHERE status='converted'").fetchone()[0],'pending_kes':c.execute("SELECT COALESCE(SUM(amount_kes),0) FROM referral_rewards WHERE status IN ('pending_clearance','payable')").fetchone()[0],'paid_kes':c.execute("SELECT COALESCE(SUM(amount_kes),0) FROM referral_rewards WHERE status='paid'").fetchone()[0]}
  latest_restore=c.execute("SELECT detail FROM audit_events WHERE action='database_restored' ORDER BY id DESC LIMIT 1").fetchone()
 database_backups=[]
 restore_safety_backup=None
 if latest_restore:
  match=re.search(r'pre-restore copy (schools-\d{8}T\d{6}Z\.sqlite)',latest_restore['detail'] or '')
  if match:
   candidate=BACKUP/match.group(1)
   if candidate.is_file():restore_safety_backup={'name':candidate.name,'size_kb':round(candidate.stat().st_size/1024)}
 for backup_file in sorted(BACKUP.glob('schools-*.sqlite'),key=lambda f:f.stat().st_mtime,reverse=True)[:15]:
  try:
   database_backups.append({'name':backup_file.name,'size_kb':round(backup_file.stat().st_size/1024),'modified':datetime.fromtimestamp(backup_file.stat().st_mtime,timezone.utc).strftime('%d %b %Y · %H:%M UTC')})
  except OSError:pass

 ctx=base_context(); ctx.update(robots='noindex,nofollow',metaTitle='Admin Dashboard | Kenya Schools',activeAdminPage=section,schools=schools,institutionSuggestions=institution_suggestions,properties=props,errors=errors,enquiries=enquiries,portalEnquiries=portals,contactMessages=messages,archivedEnquiries=archived_enquiries,archivedPortalEnquiries=archived_portals,archivedContactMessages=archived_messages,messageReplies=message_replies,messageThreadReplies=message_thread_replies,siteAds=site_ads,adDatetime=ad_datetime_input,featuredSchools=featured_schools,schoolClaims=school_claims,schoolOwnerUpdates=school_owner_updates,schoolIntakes=school_intakes,schoolOwners=school_owners,portalPricing=portal_pricing(),portalStatuses=PORTAL_STATUS,reviews=reviews,stats=stats,recentActivity=recent_activity,settings=settings,visitorPaths=visitor_paths,visitorDays=visitor_days,visitorHistory=visitor_history,visitorRange=visitor_range,visitorRangeLabel=visitor_range_label,visitorGroup=visitor_group,visitorGroupLabel=visitor_group_label,visitorRangeOptions=visitor_range_options,visitorGroupOptions=visitor_group_options,visitorReportUnique=visitor_report_unique,visitorReportViews=visitor_report_views,payments=payments,accounts=accounts,referrers=referrers,referralItems=referral_items,unconvertedReferrals=unconverted_referrals,referralStats=referral_stats,databaseBackups=database_backups,restoreSafetyBackup=restore_safety_backup)
 if section=='inbox':
  try: selected_id=int(request.args.get('id','0') or 0)
  except (TypeError,ValueError): selected_id=0
  selected_type=safe(request.args.get('type'),20)
  with conn() as inbox_conn:
   inbox_threads,selected_thread=build_admin_inbox_threads(inbox_conn,selected_type,selected_id,mark_selected=True)
  inbox_unread_count=sum(1 for item in inbox_threads if item['unread'])
  inbox_notifications_view=request.args.get('view')=='notifications'
  if inbox_notifications_view:inbox_threads=[item for item in inbox_threads if item['unread']]
  ctx.update(inboxThreads=inbox_threads,selectedThread=selected_thread,inboxUnreadCount=inbox_unread_count,inboxNotificationsView=inbox_notifications_view)
  return render_template('admin-inbox.html',**ctx)
 return render_template('admin-dashboard.html',**ctx)
@app.get('/admin/directory')
def admin_directory_manager():
 r=admin_required()
 if r:return r
 query=safe(request.args.get('q'),120)
 category=safe(request.args.get('category'),30)
 status=safe(request.args.get('status'),30)
 if category not in ('','school','college','university'):category=''
 if status not in ('','published','pending','expired','rejected'):status=''
 try:page_number=max(1,int(request.args.get('page','1')))
 except (TypeError,ValueError):page_number=1
 page_size=30; conditions=[]; params=[]
 if query:
  conditions.append('(name LIKE ? OR slug LIKE ? OR campus_name LIKE ? OR town LIKE ? OR county LIKE ? OR sub_county LIKE ? OR constituency LIKE ?)')
  params.extend([f'%{query}%']*7)
 if category:conditions.append('category=?');params.append(category)
 if status:conditions.append('status=?');params.append(status)
 where=(' WHERE '+' AND '.join(conditions)) if conditions else ''
 with conn() as c:
  total=c.execute('SELECT COUNT(*) FROM schools'+where,params).fetchone()[0]
  pages=max(1,(total+page_size-1)//page_size)
  page_number=min(page_number,pages)
  rows=[dict(x) for x in c.execute("SELECT * FROM schools"+where+" ORDER BY CASE status WHEN 'pending' THEN 0 WHEN 'expired' THEN 1 ELSE 2 END, name COLLATE NOCASE LIMIT ? OFFSET ?",(*params,page_size,(page_number-1)*page_size)).fetchall()]
  for item in rows:
   try:item['gallery']=json.loads(item.get('photos_json') or '[]')
   except Exception:item['gallery']=[]
  parent_institutions=[dict(x) for x in c.execute("SELECT id,name,category,campus_name,county,town FROM schools WHERE category IN ('school','university','college') AND status='published' ORDER BY name COLLATE NOCASE LIMIT 1200").fetchall()]
 ctx=base_context()
 ctx.update(robots='noindex,nofollow',metaTitle='Directory Editor | Kenya Schools',activeAdminPage='directory-manager',directoryRecords=rows,directoryTotal=total,directoryQuery=query,directoryCategory=category,directoryStatus=status,directoryPage=page_number,directoryPages=pages,parentInstitutions=parent_institutions,counties=COUNTIES)
 return render_template('admin-directory-manager.html',**ctx)

@app.post('/admin/schools/create')
def admin_school_create():
 r=admin_guard()
 if r:return r
 name=safe(request.form.get('name'),180)
 if not name:return error_page('Institution name required','Enter the institution name before saving.')
 category=safe(request.form.get('category'),30) or 'school'
 if category not in ('school','college','university'):return error_page('Invalid institution type','Choose school, college / TVET or university.')
 parent_raw=safe(request.form.get('parent_institution_id'),20)
 try:parent_id=int(parent_raw) if parent_raw else None
 except ValueError:return error_page('Invalid parent institution','Choose an existing parent institution or leave it blank.')
 if parent_id:
  with conn() as c:
   if not c.execute('SELECT 1 FROM schools WHERE id=?',(parent_id,)).fetchone():return error_page('Parent institution not found','Choose an existing parent institution.')
 levels=safe(request.form.get('levels'),500)
 campus_name=safe(request.form.get('campus_name'),160)
 fields={
  'ownership':safe(request.form.get('ownership'),40),'county':safe(request.form.get('county'),80),'sub_county':safe(request.form.get('sub_county'),100),'constituency':safe(request.form.get('constituency'),100),'town':safe(request.form.get('town'),100),
  'accommodation':safe(request.form.get('accommodation'),60),'gender':safe(request.form.get('gender'),40),'curriculum':safe(request.form.get('curriculum'),150),
  'address':safe(request.form.get('address'),300),'phone':safe(request.form.get('phone'),60),'whatsapp':safe(request.form.get('whatsapp'),60),
  'email':safe(request.form.get('email'),160),'website':safe_url(request.form.get('website')),'description':safe(request.form.get('description'),3000),
  'video_url':safe_url(request.form.get('video_url'))
 }
 allowed_images={'image/jpeg':('.jpg','.jpeg'),'image/png':('.png',),'image/webp':('.webp',)}
 incoming=[]
 for key in ('cover_photo','logo_photo'):
  item=request.files.get(key)
  if item and item.filename:incoming.append((key,item))
 for item in request.files.getlist('gallery_photos'):
  if item and item.filename:incoming.append(('gallery',item))
 for key,item in incoming:
  ext=Path(secure_filename(item.filename)).suffix.lower()
  if item.mimetype not in allowed_images or ext not in allowed_images[item.mimetype]:return error_page('Unsupported image','Upload JPG, PNG or WebP images only.')
  item.seek(0,2); size=item.tell(); item.seek(0)
  if size>8*1024*1024:return error_page('Image too large','Each image must be 8MB or smaller.')
 media={'cover_path':'','logo_path':''}; gallery=[]
 for key,item in incoming:
  ext=Path(secure_filename(item.filename)).suffix.lower(); filename=f"{int(time.time()*1000)}-{secrets.token_hex(5)}{ext}"; item.save(UPLOAD/filename); path='/uploads/'+filename
  if key=='cover_photo':media['cover_path']=path
  elif key=='logo_photo':media['logo_path']=path
  else:gallery.append(path)
 if media['cover_path'] and media['cover_path'] not in gallery:gallery.insert(0,media['cover_path'])
 stamp=now(); slug=slugify(name) or 'institution'
 with conn() as c:
  candidate=slug; suffix=2
  while c.execute('SELECT 1 FROM schools WHERE slug=?',(candidate,)).fetchone():
   candidate=f'{slug[:68]}-{suffix}';suffix+=1
  slug=candidate
  c.execute("""INSERT INTO schools(name,slug,category,ownership,levels,county,sub_county,constituency,town,accommodation,gender,curriculum,address,phone,whatsapp,email,website,description,video_url,campus_name,parent_institution_id,logo_path,cover_path,photos_json,trust_status,promotion_tier,status,source_note,is_seeded,posted_at,expires_at,last_renewed_at,created_at,updated_at)
   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'unverified','none','published','Administrator-created directory record. Verify the institution and campus details before marking it recognised or confirmed.',0,?,'','',?,?)""",(name,slug,category,fields['ownership'],levels,fields['county'],fields['sub_county'],fields['constituency'],fields['town'],fields['accommodation'],fields['gender'],fields['curriculum'],fields['address'],fields['phone'],fields['whatsapp'],fields['email'],fields['website'],fields['description'],fields['video_url'],campus_name,parent_id,media['logo_path'],media['cover_path'],json.dumps(gallery),stamp,stamp,stamp))
  rid=c.execute('SELECT id FROM schools WHERE slug=?',(slug,)).fetchone()['id']
 # New profile media is optional; images can also be uploaded later from its Edit record form.
 audit('institution_created','school',rid,f'{name} · {category} · {campus_name}')
 return redirect('/admin/directory?q='+quote_plus(name)+'&saved=1')

@app.get('/admin/ad-studio')
def admin_ad_studio():
 r=admin_required()
 if r:return r
 with conn() as c:
  site_ads=[dict(x) for x in c.execute("SELECT a.*, (SELECT COUNT(*) FROM site_ad_clicks sc WHERE sc.ad_id=a.id) AS clicks, (SELECT COUNT(*) FROM site_ad_impressions si WHERE si.ad_id=a.id) AS impressions, (SELECT COUNT(*) FROM site_ad_versions sv WHERE sv.ad_id=a.id) AS edit_count FROM site_ads a WHERE NOT (lower(COALESCE(a.target_url,'')) LIKE '%kenyanschools.co.ke/advertise%' AND (a.title LIKE 'Kenya Schools · Screen %' OR a.title IN ('Kenya Schools · VVIP spotlight','Kenya Schools · VIP discovery'))) ORDER BY CASE COALESCE(NULLIF(a.placement,''),a.slot) WHEN 'screen1' THEN 1 WHEN 'left' THEN 1 WHEN 'screen2' THEN 2 WHEN 'right' THEN 2 WHEN 'screen3' THEN 3 WHEN 'screen4' THEN 4 ELSE 5 END,a.sort_order,a.id DESC").fetchall()]
  for ad in site_ads:
   ad['scenes']=[dict(x) for x in c.execute('SELECT * FROM site_ad_scenes WHERE ad_id=? ORDER BY sort_order,id',(ad['id'],)).fetchall()]
   if not ad['scenes']:
    ad['scenes']=[{'id':0,'title':ad.get('title',''),'subtitle':ad.get('subtitle',''),'image_path':ad.get('image_path',''),'video_path':ad.get('video_path',''),'target_url':'','duration_seconds':8,'sort_order':0,'transition':'fade','font_family':'modern','text_animation':'type','layout_style':'cinematic','text_position':'left','text_color':'#ffffff','title_size':38,'subtitle_size':18,'background_color':'#10283f','text_delay':0,'title_x':8,'title_y':38,'subtitle_x':8,'subtitle_y':57,'qr_url':'','qr_x':88,'qr_y':82,'media_fit':'cover','media_x':50,'media_y':50,'text_alignment':'left','cta_text':''}]
 ctx=base_context(); ctx.update(robots='noindex,nofollow',activeAdminPage='ad-studio',metaTitle='Ad Studio | Kenya Schools',metaDescription='Create and manage Kenya Schools advertising campaigns.',siteAds=site_ads,adDatetime=ad_datetime_input,isAdStudio=True,startingTier=request.args.get('tier') if request.args.get('tier') in ('screen1','screen2','screen3','screen4') else 'screen1',startingAd=request.args.get('ad_id',''))
 return render_template('admin-ad-studio.html',**ctx)

@app.post('/admin/ad-studio/screen-one-mode')
def admin_ad_studio_screen_one_mode_save():
 r=admin_guard()
 if r:return r
 mode=safe(request.form.get('screen1_mode'),24).strip().lower()
 if mode not in ('default','campaigns'):
  return error_page('Invalid Screen 01 mode','Choose either the default experience or published campaigns.')
 with conn() as c:
  c.execute("INSERT INTO site_settings(key,value) VALUES('screen1_mode',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(mode,))
 audit('screen_one_mode_updated','settings',None,'Screen 01 set to '+mode)
 return redirect('/admin/ad-studio?tier=screen1&mode_saved=1')

@app.get('/ad-qr/<int:ad_id>/<int:scene_id>.png')
def ad_scene_qr(ad_id,scene_id):
 with conn() as c:
  row=c.execute('SELECT qr_url FROM site_ad_scenes WHERE id=? AND ad_id=?',(scene_id,ad_id)).fetchone()
 if not row or not row['qr_url']:abort(404)
 image=qrcode.make(row['qr_url'],box_size=6,border=2)
 bio=BytesIO(); image.save(bio,format='PNG'); bio.seek(0)
 response=send_file(bio,mimetype='image/png',max_age=3600,download_name=f'kenya-schools-ad-{ad_id}-{scene_id}.png')
 response.headers['Cache-Control']='public, max-age=3600'
 return response

def admin_action(sql,args,action,typ,rid,detail=''):
 r=admin_guard()
 if r:return r
 with conn() as c:c.execute(sql,args)
 audit(action,typ,rid,detail); return redirect('/admin')
@app.post('/admin/schools/<int:rid>/edit')
def school_edit(rid):
 r=admin_guard()
 if r:return r
 name=safe(request.form.get('name'),180)
 if not name:return error_page('Institution name required','Enter an institution name before saving.')
 category=safe(request.form.get('category'),30) or 'school'
 if category not in ('school','college','university'):
  return error_page('Invalid institution type','Choose school, college / TVET or university.')
 parent_field_present='parent_institution_id' in request.form
 parent_raw=safe(request.form.get('parent_institution_id'),20)
 try: parent_id=int(parent_raw) if parent_raw else None
 except ValueError: return error_page('Invalid parent institution','Choose a valid parent institution or leave the field blank.')
 if not parent_field_present:
  with conn() as c:
   previous_parent=c.execute('SELECT parent_institution_id FROM schools WHERE id=?',(rid,)).fetchone()
  parent_id=previous_parent['parent_institution_id'] if previous_parent else None
 if parent_id==rid:return error_page('Invalid campus relationship','An institution cannot be its own parent.')
 if parent_id:
  with conn() as c:
   if not c.execute('SELECT 1 FROM schools WHERE id=?',(parent_id,)).fetchone():
    return error_page('Parent institution not found','Choose an existing institution as the campus parent.')
 fields={
  'name':name,'category':category,'parent_institution_id':parent_id,
  'campus_name':safe(request.form.get('campus_name'),160),
  'ownership':safe(request.form.get('ownership'),40),'levels':safe(request.form.get('levels'),500),
  'county':safe(request.form.get('county'),80),'sub_county':safe(request.form.get('sub_county'),100),'constituency':safe(request.form.get('constituency'),100),'town':safe(request.form.get('town'),100),
  'accommodation':safe(request.form.get('accommodation'),60),'gender':safe(request.form.get('gender'),40),
  'curriculum':safe(request.form.get('curriculum'),150),'senior_school_cluster':safe(request.form.get('senior_school_cluster'),2) if safe(request.form.get('senior_school_cluster'),2) in ('C1','C2','C3','C4') else '','fees_range':safe(request.form.get('fees_range'),180),
  'fee_period':safe(request.form.get('fee_period'),20) if safe(request.form.get('fee_period'),20) in ('term','year','month','course') else '',
  'fees_source_url':safe_url(request.form.get('fees_source_url')),
  'fees_min_kes':0,
  'fees_max_kes':0,
  'student_teacher_ratio':safe(request.form.get('student_teacher_ratio'),40),'transport_routes':safe(request.form.get('transport_routes'),500),'pathways':safe(request.form.get('pathways'),500),
  'address':safe(request.form.get('address'),300),'latitude':safe_coordinate(request.form.get('latitude'),-5.0,5.5) if safe(request.form.get('latitude'),40) else None,'longitude':safe_coordinate(request.form.get('longitude'),33.5,42.5) if safe(request.form.get('longitude'),40) else None,'phone':safe(request.form.get('phone'),60),'whatsapp':safe(request.form.get('whatsapp'),60),
  'email':safe(request.form.get('email'),160),'website':safe_url(request.form.get('website')),
  'description':safe(request.form.get('description'),3000),'video_url':safe_url(request.form.get('video_url'))
 }
 raw_fee_min=safe(request.form.get('fees_min_kes'),20).replace(',','').replace(' ',''); raw_fee_max=safe(request.form.get('fees_max_kes'),20).replace(',','').replace(' ','')
 for raw_fee in (raw_fee_min,raw_fee_max):
  if raw_fee and (not raw_fee.isdigit() or int(raw_fee)>10000000):return error_page('Invalid fee amount','Enter a valid fee amount in KES, up to 10,000,000.')
 fields['fees_min_kes']=int(raw_fee_min or 0); fields['fees_max_kes']=int(raw_fee_max or 0)
 with conn() as c:
  existing_school=c.execute('SELECT * FROM schools WHERE id=?',(rid,)).fetchone()
 if not existing_school:return error_page('Institution not found','This institution record no longer exists.',404)
 existing_school=dict(existing_school)
 # Older admin forms may submit only a subset of fields; preserve omitted values.
 for key in fields:
  if key not in request.form and key in existing_school:
   fields[key]=existing_school[key]
 if (fields['fees_min_kes'] or fields['fees_max_kes']) and not fields['fee_period']:return error_page('Choose the fee period','Specify whether published fees are per term, year, month or course.')
 if safe(request.form.get('fees_source_url'),500) and not fields['fees_source_url']:return error_page('Invalid fee source','Enter a complete public http:// or https:// source URL, or leave it blank.')
 if fields['fees_min_kes'] and fields['fees_max_kes'] and fields['fees_min_kes']>fields['fees_max_kes']:return error_page('Check the fee range','The minimum fee cannot be higher than the maximum fee.')
 if bool(safe(request.form.get('latitude'),40)) != bool(safe(request.form.get('longitude'),40)) or (safe(request.form.get('latitude'),40) and fields['latitude'] is None) or (safe(request.form.get('longitude'),40) and fields['longitude'] is None):return error_page('Invalid map coordinates','Enter both a valid latitude and longitude for the campus, or leave both fields blank.')
 media_updates={}; allowed={'image/jpeg':('.jpg','.jpeg'),'image/png':('.png',),'image/webp':('.webp',)}
 def save_uploaded_image(uploaded):
  ext=Path(secure_filename(uploaded.filename)).suffix.lower()
  if uploaded.mimetype not in allowed or ext not in allowed[uploaded.mimetype]:
   raise ValueError('Upload JPG, PNG or WebP images only.')
  uploaded.seek(0,2); size=uploaded.tell(); uploaded.seek(0)
  if size>8*1024*1024:raise ValueError('Each image must be 8MB or smaller.')
  filename=f"{int(time.time()*1000)}-{secrets.token_hex(5)}{ext}"
  uploaded.save(UPLOAD/filename)
  return '/uploads/'+filename
 try:
  for field,column in (('cover_photo','cover_path'),('logo_photo','logo_path')):
   uploaded=request.files.get(field)
   if uploaded and uploaded.filename:media_updates[column]=save_uploaded_image(uploaded)
  gallery_uploads=[]
  for uploaded in request.files.getlist('gallery_photos'):
   if uploaded and uploaded.filename:
    gallery_uploads.append(save_uploaded_image(uploaded))
 except ValueError as exc:return error_page('Image could not be saved',str(exc))
 with conn() as c:
  current=c.execute('SELECT photos_json,logo_path,cover_path,fees_range,fees_min_kes,fees_max_kes,fee_period,fees_source_url FROM schools WHERE id=?',(rid,)).fetchone()
  if not current:return error_page('Institution not found','This institution record no longer exists.',404)
  try:photos=json.loads(current['photos_json'] or '[]')
  except Exception:photos=[]
  if not isinstance(photos,list):photos=[]
  photos=[x for x in photos if isinstance(x,str) and x not in request.form.getlist('remove_photos')]
  removed_photos=request.form.getlist('remove_photos')
  new_cover=media_updates.get('cover_path') or current['cover_path']
  if new_cover and new_cover in removed_photos:
   new_cover=photos[0] if photos else ''
  if media_updates.get('cover_path') and media_updates['cover_path'] not in photos:photos.insert(0,media_updates['cover_path'])
  for photo in gallery_uploads:
   if photo not in photos:photos.append(photo)
  fee_changed=any(str(current[k] or '')!=str(fields.get(k) or '') for k in ('fees_range','fees_min_kes','fees_max_kes','fee_period','fees_source_url'))
  fields['fees_updated_at']=(now() if any((fields.get('fees_range'),fields.get('fees_min_kes'),fields.get('fees_max_kes'),fields.get('fee_period'),fields.get('fees_source_url'))) else '') if fee_changed else None
  fee_stamp_sql=",fees_updated_at=:fees_updated_at" if fee_changed else ''
  c.execute('UPDATE schools SET name=:name,category=:category,parent_institution_id=:parent_institution_id,campus_name=:campus_name,ownership=:ownership,levels=:levels,county=:county,sub_county=:sub_county,constituency=:constituency,town=:town,accommodation=:accommodation,gender=:gender,curriculum=:curriculum,senior_school_cluster=:senior_school_cluster,fees_range=:fees_range,fee_period=:fee_period,fees_source_url=:fees_source_url,fees_min_kes=:fees_min_kes,fees_max_kes=:fees_max_kes,student_teacher_ratio=:student_teacher_ratio,transport_routes=:transport_routes,pathways=:pathways,address=:address,phone=:phone,whatsapp=:whatsapp,email=:email,website=:website,description=:description,video_url=:video_url,latitude=:latitude,longitude=:longitude,logo_path=:logo_path,cover_path=:cover_path,photos_json=:photos_json'+fee_stamp_sql+',updated_at=:updated_at WHERE id=:id',
   {**fields,'logo_path':media_updates.get('logo_path') or current['logo_path'],'cover_path':new_cover,'photos_json':json.dumps(photos),'updated_at':now(),'id':rid})
 audit('institution_profile_edited','school',rid,name)
 return redirect('/admin/directory?q='+quote_plus(name)+'&saved=1')

def sync_paid_promotion(c, school_id):
 school=c.execute('SELECT status FROM schools WHERE id=?',(school_id,)).fetchone()
 if not school or school['status']!='published': return
 payment=c.execute("SELECT tier,duration_days,paid_at,created_at FROM payment_records WHERE school_id=? AND purpose='Institution promotion' AND status='paid' AND tier IN ('vip','vvip') ORDER BY COALESCE(NULLIF(paid_at,''),created_at) DESC,id DESC LIMIT 1",(school_id,)).fetchone()
 if not payment:
  c.execute("UPDATE schools SET promotion_tier='none',promotion_expires_at='',updated_at=? WHERE id=?",(now(),school_id)); return
 try: days=int(payment['duration_days'] or 30)
 except (TypeError,ValueError): days=30
 if days not in PROMOTION_DURATIONS: days=30
 start_value=payment['paid_at'] or payment['created_at']
 try: start=datetime.fromisoformat(start_value)
 except (TypeError,ValueError): start=datetime.now(timezone.utc)
 if start.tzinfo is None: start=start.replace(tzinfo=timezone.utc)
 expires=(start+timedelta(days=days)).astimezone(timezone.utc)
 if expires<=datetime.now(timezone.utc):
  c.execute("UPDATE schools SET promotion_tier='none',promotion_expires_at='',updated_at=? WHERE id=?",(now(),school_id)); return
 c.execute('UPDATE schools SET promotion_tier=?,promotion_expires_at=?,last_featured_at=?,updated_at=? WHERE id=?',
  (payment['tier'],expires.isoformat(),now(),now(),school_id))

@app.post('/admin/schools/<int:rid>/approve')
def school_approve(rid):
 r=admin_guard()
 if r:return r
 t=now(); exp=(datetime.now(timezone.utc)+timedelta(days=30)).isoformat()
 with conn() as c:
  cur=c.execute("UPDATE schools SET status='published',posted_at=?,expires_at=?,last_renewed_at=?,updated_at=? WHERE id=?",(t,exp,t,t,rid))
  if not cur.rowcount:abort(404)
  sync_paid_promotion(c,rid)
 audit('school_approved','school',rid,'Published for 30 days; any paid promotion activated for its selected duration')
 return redirect('/admin/institutions')
@app.post('/admin/schools/<int:rid>/renew')
def school_renew(rid):
 t=now(); exp=(datetime.now(timezone.utc)+timedelta(days=30)).isoformat(); return admin_action("UPDATE schools SET status='published',expires_at=?,last_renewed_at=?,updated_at=? WHERE id=?",(exp,t,t,rid),'school_renewed','school',rid,'Renewed for 30 days')
@app.post('/admin/schools/<int:rid>/promotion')
def school_promotion(rid):
 tier=request.form.get('promotion_tier','none'); tier=tier if tier in ('none','vip','vvip') else 'none'; days=int(request.form.get('duration_days',30)); days=days if days in (30,60,90) else 30; t=now(); exp=(datetime.now(timezone.utc)+timedelta(days=days)).isoformat() if tier!='none' else ''
 return admin_action('UPDATE schools SET promotion_tier=?,promotion_expires_at=?,last_featured_at=?,updated_at=? WHERE id=?',(tier,exp,'',t,rid),'promotion_changed','school',rid,f'{tier} for {days if tier!="none" else 0} days')
@app.post('/admin/schools/<int:rid>/trust')
def school_trust(rid):
 trust=request.form.get('trust_status','unverified'); trust=trust if trust in ('unverified','recognised','official') else 'unverified'; stamp=now(); verified_at=stamp if trust=='official' else ''; return admin_action('UPDATE schools SET trust_status=?,profile_verified_at=?,updated_at=? WHERE id=?',(trust,verified_at,stamp,rid),'trust_status_changed','school',rid,trust)
@app.post('/admin/reviews/<int:rid>/approve')
def review_approve(rid):
 r=admin_guard()
 if r:return r
 with conn() as c:
  cur=c.execute("UPDATE institution_reviews SET status='approved',moderated_at=? WHERE id=?",(now(),rid))
  if cur.rowcount==0:abort(404)
 audit('institution_review_approved','review',rid,'Review approved for public display')
 return redirect('/admin/reviews')

@app.post('/admin/reviews/<int:rid>/reject')
def review_reject(rid):
 r=admin_guard()
 if r:return r
 with conn() as c:
  cur=c.execute("UPDATE institution_reviews SET status='rejected',moderated_at=? WHERE id=?",(now(),rid))
  if cur.rowcount==0:abort(404)
 audit('institution_review_rejected','review',rid,'Review rejected; not shown publicly')
 return redirect('/admin/reviews')

@app.post('/admin/reviews/<int:rid>/restore')
def review_restore(rid):
 r=admin_guard()
 if r:return r
 with conn() as c:
  cur=c.execute("UPDATE institution_reviews SET status='approved',moderated_at=? WHERE id=?",(now(),rid))
  if cur.rowcount==0:abort(404)
 audit('institution_review_restored','review',rid,'Review restored to public display by administrator')
 return redirect('/admin/reviews')

@app.post('/admin/properties/<int:rid>/approve')
def property_approve(rid):return admin_action("UPDATE properties SET status='published' WHERE id=?",(rid,),'property_approved','property',rid)
@app.post('/admin/properties/<int:rid>/hide')
def property_hide(rid):return admin_action("UPDATE properties SET status='hidden' WHERE id=?",(rid,),'property_hidden','property',rid)
@app.post('/admin/backup')
def backup_download():
 r=admin_guard()
 if r:return r
 try:
  dest=create_backup(); audit('database_backup_created','database',None,dest.name); return send_file(dest,as_attachment=True)
 except Exception as e:log_error(e,'/admin/backup'); return error_page('Backup failed','The database backup could not be created. The error has been recorded in the admin error log.',500)
@app.get('/admin/backup/files/<filename>')
def admin_backup_file_download(filename):
 r=admin_required()
 if r:return r
 if not re.fullmatch(r'schools-\d{8}T\d{6}Z(?:-[a-f0-9]{6})?\.sqlite',filename):abort(404)
 backup_file=BACKUP/filename
 if not backup_file.is_file():abort(404)
 return send_file(backup_file,as_attachment=True,download_name=filename,mimetype='application/vnd.sqlite3')

@app.post('/admin/screen-recorder')
def admin_screen_recorder_toggle():
 r=admin_guard()
 if r:return r
 enabled='1' if request.form.get('enabled')=='1' else '0'
 with conn() as c:
  c.execute("INSERT INTO site_settings(key,value) VALUES('screen_recorder_enabled',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(enabled,))
 audit('screen_recorder_enabled' if enabled=='1' else 'screen_recorder_disabled','settings',None,'Admin changed the screen recorder availability')
 return redirect('/admin/settings#screen-recorder')

@app.post('/admin/settings')
def admin_settings_save():
 r=admin_guard()
 if r:return r
 allowed=('business_name','contact_email','contact_phone','whatsapp','mpesa_paybill','mpesa_till','mpesa_account','payment_instructions','public_address','ad_stage_heading')
 with conn() as c:
  for key in allowed:
   limit=90 if key=='ad_stage_heading' else 1500
   c.execute('INSERT INTO site_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,safe(request.form.get(key),limit)))
 audit('site_settings_updated','settings',None,'Public contact and payment details updated')
 return redirect('/admin/settings')

@app.post('/admin/social-settings')
def admin_social_settings_save():
 r=admin_guard()
 if r:return r
 fields=('facebook','instagram','tiktok','youtube','x','linkedin','threads')
 cleaned={}
 for platform in fields:
  raw=safe(request.form.get('social_'+platform,''),500).strip()
  if raw:
   parsed=urlparse(raw)
   if parsed.scheme not in ('http','https') or not parsed.netloc or parsed.username or parsed.password:
    return error_page('Invalid social profile link',f'Enter a valid public {platform.title()} URL beginning with https:// or http://, or leave it blank.')
  cleaned['social_'+platform]=raw
 with conn() as c:
  for key,value in cleaned.items():
   c.execute('INSERT INTO site_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,value))
 audit('social_profiles_updated','settings',None,'Social profile links updated: '+(', '.join(k.replace('social_','') for k,v in cleaned.items() if v) or 'all links cleared'))
 return redirect('/admin/settings#social-media')

@app.post('/admin/backup/full.zip')
def backup_full_archive_download():
 r=admin_guard()
 if r:return r
 db_copy=None
 try:
  stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
  dest=BACKUP/f'kenya-schools-full-{stamp}-{secrets.token_hex(3)}.zip'
  db_copy=BACKUP/f'archive-db-{secrets.token_hex(5)}.sqlite'
  with conn() as c:
   target=sqlite3.connect(db_copy); c.backup(target); target.close()
  manifest={'format':'kenya-schools-full-archive','version':1,'created_at':now(),'includes':['complete SQLite database','all files in the uploads directory','advertisement images and videos','school and institution media']}
  with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as archive:
   archive.write(db_copy,'database.sqlite')
   archive.writestr('manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2))
   media_count=0
   for media in UPLOAD.rglob('*'):
    if media.is_file():
     archive.write(media,Path('uploads')/media.relative_to(UPLOAD)); media_count+=1
  db_copy.unlink(missing_ok=True)
  audit('full_archive_backup_created','database',None,f'{dest.name}; includes complete database and {media_count} uploaded media files')
  return send_file(dest,as_attachment=True,download_name=dest.name,mimetype='application/zip')
 except Exception as e:
  if db_copy: db_copy.unlink(missing_ok=True)
  log_error(e,'/admin/backup/full.zip')
  return error_page('Full backup failed','The complete database and media archive could not be created. The error has been recorded.',500)

@app.post('/admin/backup/json')
def backup_json_download():
 r=admin_guard()
 if r:return r
 try:
  from base64 import b64encode
  db=BACKUP/f'export-{secrets.token_hex(5)}.sqlite'
  with conn() as c:
   target=sqlite3.connect(db); c.backup(target); target.close()
  payload={'format':'kenya-schools-backup','version':1,'created_at':now(),'database_base64':b64encode(db.read_bytes()).decode(),'uploads':{}}
  included=0
  for f in UPLOAD.iterdir():
   if f.is_file() and f.stat().st_size<12*1024*1024 and included+f.stat().st_size<=40*1024*1024:
    payload['uploads'][f.name]=b64encode(f.read_bytes()).decode()
    included+=f.stat().st_size
  payload['uploads_note']='Media files over 12MB each or beyond the 40MB total export allowance are omitted.'
  db.unlink(missing_ok=True)
  data=json.dumps(payload,ensure_ascii=False).encode()
  audit('json_backup_created','database',None,'Database and uploaded media exported')
  return send_file(BytesIO(data),mimetype='application/json',as_attachment=True,download_name='kenya-schools-full-backup.json')
 except Exception as e:
  log_error(e,'/admin/backup/json'); return error_page('Backup failed','The JSON backup could not be created.',500)

@app.post('/admin/restore')
def admin_restore():
    """Backward-compatible endpoint for the full-backup form on the admin dashboard.

    Older dashboard markup and saved admin pages submit to /admin/restore.
    Delegate the uploaded file to the same validated Data Vault restore pipeline
    used by the newer Data Vault screen; do not redirect and discard the upload.
    """
    return admin_data_vault_restore()


@app.post('/admin/payments/<int:rid>/update')
def admin_payment_update(rid):
 r=admin_guard()
 if r:return r
 status=safe(request.form.get('status'),30)
 if status not in ('awaiting_quote','awaiting_payment','paid','rejected','refunded','awaiting_review'):return error_page('Invalid payment status','Choose a valid payment status.')
 amount=safe(request.form.get('amount'),80); reference=safe(request.form.get('reference'),120); notes=safe(request.form.get('notes'),500)
 if status=='paid':
  try: paid_amount=float(amount.replace(',',''))
  except (TypeError,ValueError):paid_amount=0
  if paid_amount<=0 or not reference:return error_page('Payment confirmation incomplete','To mark a payment as paid, enter the confirmed amount and the M-PESA transaction reference or other verifiable receipt number.')
 with conn() as c:
  payment=c.execute('SELECT * FROM payment_records WHERE id=?',(rid,)).fetchone()
  if not payment:abort(404)
  if status=='paid' and payment['purpose']=='Institution promotion' and payment['tier'] in ('vip','vvip'):
   expected=promotion_price(payment['tier'],payment['duration_days'] or 30)
   if expected is None:
    return error_page('Invalid advert duration','This advert has an invalid term. Recreate the payment record using 30, 60 or 90 days.')
   if round(paid_amount,2)!=float(expected):
    return error_page('Advert amount does not match the selected package',f"This {payment['tier'].upper()} advert is priced at KES {expected:,.0f} for {int(payment['duration_days'] or 30)} days. Confirm the exact amount received before marking it paid.")
  if status=='paid' and payment['purpose']=='School portal development' and payment['portal_enquiry_id']:
   portal_check=c.execute('SELECT deposit_amount FROM portal_enquiries WHERE id=?',(payment['portal_enquiry_id'],)).fetchone()
   if portal_check and portal_check['deposit_amount'] is not None and round(paid_amount,2)!=float(portal_check['deposit_amount']):
    return error_page('Deposit amount does not match the quote',f"The initial portal deposit is KES {int(portal_check['deposit_amount']):,}. Confirm that exact amount before marking it paid.")
  paid_at=((payment['paid_at'] or now()) if payment['status']=='paid' else now()) if status=='paid' else (payment['paid_at'] or '')
  c.execute('UPDATE payment_records SET status=?,amount=?,reference=?,notes=?,paid_at=? WHERE id=?',(status,amount,reference,notes,paid_at,rid))
  if payment['school_id'] and payment['purpose']=='Institution promotion':
   sync_paid_promotion(c,payment['school_id'])
  if payment['purpose']=='School portal development' and payment['portal_enquiry_id']:
   portal=c.execute('SELECT id,portal_status FROM portal_enquiries WHERE id=?',(payment['portal_enquiry_id'],)).fetchone()
   if portal and status=='paid':
    c.execute('UPDATE portal_enquiries SET deposit_paid_at=?,updated_at=? WHERE id=?',(paid_at,now(),portal['id']))
    if portal['portal_status'] in ('approved','awaiting_payment'):
     c.execute("UPDATE portal_enquiries SET portal_status='design',progress_note=?,updated_at=? WHERE id=?",('Initial deposit confirmed. Design and planning can now begin.',now(),portal['id']))
     c.execute("INSERT INTO message_thread_replies(message_type,message_id,sender_type,reply_text,created_at) VALUES('portal',?,'admin',?,?)",(portal['id'],'Initial deposit confirmed. Your project is now in design and planning.',now()))
   elif portal and status=='refunded':
    c.execute("UPDATE portal_enquiries SET deposit_paid_at='',portal_status='on_hold',progress_note=?,updated_at=? WHERE id=?",('A payment reversal was recorded. Work is paused pending administrator review.',now(),portal['id']))
  if status=='refunded' and payment['referral_id']:
   reward=c.execute('SELECT id,status FROM referral_rewards WHERE referral_id=?',(payment['referral_id'],)).fetchone()
   if reward:
    new_status='reversal_review' if reward['status']=='paid' else 'void'
    c.execute('UPDATE referral_rewards SET status=?,notes=? WHERE id=?',(new_status,'The qualifying advert payment was refunded; administrator review required.',reward['id']))
   c.execute("UPDATE school_referrals SET status='registered',converted_at='' WHERE id=?",(payment['referral_id'],))
  elif status=='paid' and payment['purpose']=='Institution promotion' and payment['tier'] in ('vip','vvip') and payment['referral_id']:
   existing=c.execute('SELECT id,payment_record_id,status FROM referral_rewards WHERE referral_id=?',(payment['referral_id'],)).fetchone()
   earned=now(); available=(datetime.now(timezone.utc)+timedelta(days=7)).isoformat()
   if not existing:
    c.execute("INSERT INTO referral_rewards(referral_id,payment_record_id,amount_kes,status,earned_at,available_at,notes) VALUES(?,?,?,?,?,?,?)",(payment['referral_id'],rid,1000,'pending_clearance',earned,available,'Eligible after seven days, provided the advert payment is not refunded or reversed.'))
   elif existing['status']=='void' and existing['payment_record_id']!=rid:
    c.execute("UPDATE referral_rewards SET payment_record_id=?,amount_kes=1000,status='pending_clearance',earned_at=?,available_at=?,paid_at='',payout_reference='',notes=? WHERE id=?",(rid,earned,available,'A new eligible advert payment replaced a previously refunded payment; seven-day clearance restarted.',existing['id']))
   c.execute("UPDATE school_referrals SET status='converted',converted_at=? WHERE id=?",(now(),payment['referral_id']))
 audit('payment_record_updated','payment',rid,status)
 if status=='paid' and payment['referral_id']:audit('referral_reward_qualified','referral',payment['referral_id'],'KES 1,000 platform-funded reward; seven-day clearance started')
 if status=='refunded' and payment['referral_id']:audit('referral_reward_reviewed','referral',payment['referral_id'],'Qualifying advert refunded; reward voided or flagged for reversal review')
 return redirect('/admin/referrals')

@app.post('/admin/referrals/<int:rid>/advert-payment')
def referral_advert_payment_create(rid):
 r=admin_guard()
 if r:return r
 tier=request.form.get('tier','vip')
 if tier not in ('vip','vvip'):return error_page('Invalid advert package','Choose VIP or VVIP for an eligible paid promotion.')
 try: days=int(request.form.get('duration_days','30'))
 except (TypeError,ValueError):days=30
 if days not in PROMOTION_DURATIONS:days=30
 amount=promotion_price(tier,days)
 with conn() as c:
  referral=c.execute("SELECT sr.*,s.owner_account_id,s.name FROM school_referrals sr JOIN schools s ON s.id=sr.school_id WHERE sr.id=? AND sr.status='registered'",(rid,)).fetchone()
  if not referral:abort(404)
  existing=c.execute("SELECT id FROM payment_records WHERE referral_id=? AND purpose='Institution promotion' AND status NOT IN ('rejected','refunded') LIMIT 1",(rid,)).fetchone()
  if existing:return error_page('Advert payment already exists','This referred institution already has an open or confirmed advert payment record. Update that record in the Payments section instead.')
  c.execute("INSERT INTO payment_records(account_id,school_id,referral_id,purpose,tier,duration_days,amount,status,notes,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",(referral['owner_account_id'],referral['school_id'],rid,'Institution promotion',tier,days,str(amount),'awaiting_payment',f'{tier.upper()} · {days} days · KES {amount:,}. Confirm the exact payment reference before marking paid.',now()))
 audit('referral_advert_payment_created','referral',rid,f'{tier} advert payment record created for {referral["name"]}')
 return redirect('/admin/payments')

@app.post('/admin/referral-rewards/<int:rid>/pay')
def referral_reward_pay(rid):
 r=admin_guard()
 if r:return r
 payout_ref=safe(request.form.get('payout_reference'),120)
 if not payout_ref:return error_page('Payout reference required','Enter the M-PESA transaction code or verifiable payout reference before marking a reward paid.')
 with conn() as c:
  reward=c.execute('SELECT * FROM referral_rewards WHERE id=?',(rid,)).fetchone()
  if not reward:abort(404)
  if reward['status']=='pending_clearance' and reward['available_at']<=now():c.execute("UPDATE referral_rewards SET status='payable' WHERE id=?",(rid,))
  reward=c.execute('SELECT * FROM referral_rewards WHERE id=?',(rid,)).fetchone()
  if reward['status']!='payable':return error_page('Reward is not payable yet','Only rewards that have completed the seven-day clearance period can be paid.')
  c.execute("UPDATE referral_rewards SET status='paid',paid_at=?,payout_reference=? WHERE id=?",(now(),payout_ref,rid))
 audit('referral_reward_paid','referral_reward',rid,'KES 1,000 paid; reference '+payout_ref)
 return redirect('/admin/referrals')

@app.post('/admin/referrers/<int:rid>/status')
def referral_partner_status(rid):
 r=admin_guard()
 if r:return r
 status=request.form.get('status','paused')
 if status not in ('active','paused'):return error_page('Invalid referral status','Choose active or paused.')
 with conn() as c:c.execute('UPDATE referral_partners SET status=? WHERE id=?',(status,rid))
 audit('referral_partner_status_changed','referrer',rid,status)
 return redirect('/admin/referrals')

@app.post('/admin/errors/clear')
def clear_errors():return admin_action('DELETE FROM admin_errors',(),'admin_error_log_cleared','admin',None)
@app.get('/insights/kenya-education-market')
def public_market_insights():
 with conn() as c:
  jobs_by_category=[dict(r) for r in c.execute("""SELECT j.category,COUNT(*) AS n FROM workforce_jobs j JOIN employer_profiles e ON e.account_id=j.employer_account_id JOIN workforce_accounts a ON a.id=j.employer_account_id WHERE j.status='published' AND j.payment_status='confirmed' AND e.verification_status='verified' AND a.account_status='active' AND (j.expires_at='' OR j.expires_at>?) AND (j.application_deadline='' OR j.application_deadline>=date('now')) GROUP BY j.category ORDER BY n DESC""",(now(),)).fetchall()]
  tutors=c.execute("""SELECT COUNT(DISTINCT a.id) AS n,COUNT(ts.id) AS services,MIN(NULLIF(ts.hourly_rate_kes,0)) AS min_rate,MAX(NULLIF(ts.hourly_rate_kes,0)) AS max_rate FROM tutor_services ts JOIN workforce_accounts a ON a.id=ts.provider_account_id JOIN workforce_profiles p ON p.account_id=a.id JOIN teacher_profiles tp ON tp.account_id=a.id WHERE ts.status='published' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND tp.verification_status='approved'""").fetchone()
  specialist_count=c.execute("""SELECT COUNT(DISTINCT p.account_id) FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id LEFT JOIN ict_profiles ip ON ip.account_id=a.id LEFT JOIN specialist_profiles sp ON sp.account_id=a.id WHERE a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND ((a.role='ict_professional' AND ip.verification_status='approved') OR (a.role='education_professional' AND sp.verification_status='approved'))""").fetchone()[0]
  offers_count=c.execute("SELECT COUNT(*) FROM global_opportunities WHERE status='verified' AND (deadline='' OR date(deadline)>=date('now'))").fetchone()[0]
 sample={'tutors':int(tutors['n'] or 0),'tutor_services':int(tutors['services'] or 0),'min_rate':tutors['min_rate'],'max_rate':tutors['max_rate'],'specialists':int(specialist_count or 0),'jobs':sum(int(x['n']) for x in jobs_by_category),'opportunities':int(offers_count or 0)}
 total=sample['tutors']+sample['specialists']+sample['jobs']+sample['opportunities']
 title='Kenya Education, Teaching and Professional Opportunities: Live Platform Snapshot'
 description='A dated snapshot of currently approved teaching, employment, specialist and international opportunity listings published on KenyaSchools.'
 report_indexable=(sample['jobs']>=5 or sample['tutors']>=5 or sample['specialists']>=5 or sample['opportunities']>=5)
 result=render_workforce_seo_collection(kind='insights',title=title,description=description,canonical=current_site()+'/insights/kenya-education-market',items=[{'title':f"{x['category'].replace('_',' ').title()} vacancies",'url':current_site()+'/jobs/category/'+('education-support' if x['category']=='education_support' else x['category']),'summary':f"{x['n']} current reviewed listings"} for x in jobs_by_category]+[{'title':'Private teacher and tutor directory','url':current_site()+'/private-teachers','summary':f"{sample['tutors']} approved tutor profiles"},{'title':'Specialist hiring directory','url':current_site()+'/specialist-hiring','summary':f"{sample['specialists']} approved specialists"},{'title':'Verified opportunities abroad','url':current_site()+'/opportunities-abroad/listings','summary':f"{sample['opportunities']} current verified opportunities"}],keywords=['Kenya education employment data','teaching jobs Kenya report','private tutor availability Kenya','specialist professionals Kenya'],related=[('Jobs in Kenya','/jobs'),('Private teachers','/private-teachers'),('Specialist hiring','/specialist-hiring'),('Opportunities abroad','/opportunities-abroad')],as_of=datetime.now(timezone.utc).date().isoformat(),force_noindex=not report_indexable,metrics=[('Active teaching and ICT vacancies',sample['jobs']),('Approved private teacher profiles',sample['tutors']),('Approved specialist professionals',sample['specialists']),('Verified international opportunities',sample['opportunities']),('Published tutor services',sample['tutor_services'])]+([('Listed hourly rate range',f"KES {int(sample['min_rate']):,}–{int(sample['max_rate']):,}")] if sample['min_rate'] and sample['max_rate'] else []))
 # Keep the data snapshot visible on the report, while withholding indexing until a useful sample exists.
 return result

@app.get('/sitemap.xml')
@app.get('/site.xml')
def sitemap():
 # Fetch all data before leaving the SQLite connection context. The old handler
 # continued querying the cursor afterwards, causing 'Cannot operate on a closed database'.
 t=now()
 with conn() as c:
  rows=[dict(r) for r in c.execute("SELECT name,slug,updated_at,logo_path,cover_path,photos_json FROM schools WHERE status='published' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) ORDER BY slug",(t,)).fetchall()]
  counties=[r[0] for r in c.execute("SELECT county FROM schools WHERE status='published' AND category='school' AND county<>'' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) GROUP BY county HAVING COUNT(*)>=3 ORDER BY county",(t,)).fetchall()]
  county_kind_pages=[]
  fixed_national_kind_pages=[]
  kind_conditions=[('private',"ownership='Private'"),('public',"ownership='Public'"),('boarding',"lower(accommodation) LIKE '%boarding%'"),('pre-primary',"(lower(levels) LIKE '%pre-primary%' OR lower(levels) LIKE '%nursery%' OR lower(levels) LIKE '%early childhood%')"),('primary',"lower(levels) LIKE '%primary%'"),('junior',"lower(levels) LIKE '%junior%'"),('secondary',"lower(levels) LIKE '%secondary%'"),('senior',"(COALESCE(senior_school_cluster,'') IN ('C1','C2','C3','C4') OR lower(levels) LIKE '%senior school%')"),('day',"lower(accommodation) LIKE '%day%'"),('boys',"lower(gender) LIKE '%boys%'"),('girls',"lower(gender) LIKE '%girls%'"),('mixed',"lower(gender) LIKE '%mixed%'"),('igcse',"(lower(curriculum) LIKE '%igcse%' OR lower(levels) LIKE '%igcse%' OR lower(description) LIKE '%igcse%')"),('ib',"(lower(curriculum)='ib' OR lower(curriculum) LIKE 'ib %' OR lower(curriculum) LIKE '% ib %' OR lower(curriculum) LIKE '%international baccalaureate%' OR lower(levels) LIKE '%international baccalaureate%')"),('cambridge',"(lower(curriculum) LIKE '%cambridge%' OR lower(levels) LIKE '%cambridge%' OR lower(description) LIKE '%cambridge%')"),('british',"(lower(curriculum) LIKE '%british%' OR lower(levels) LIKE '%british%' OR lower(description) LIKE '%british%')")]
  for kind,condition in kind_conditions:
   count=c.execute(f"SELECT COUNT(*) FROM schools WHERE status='published' AND category='school' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) AND {condition}",(t,)).fetchone()[0]
   if count>=3:fixed_national_kind_pages.append(f'/{kind}-schools-in-kenya')
  for county in counties:
   for kind,condition in kind_conditions:
    count=c.execute(f"SELECT COUNT(*) FROM schools WHERE status='published' AND category='school' AND lower(county)=lower(?) AND (expires_at='' OR expires_at IS NULL OR expires_at>?) AND {condition}",(county,t)).fetchone()[0]
    if count>=3:county_kind_pages.append(f'/{kind}-schools-in-{slugify(county)}')
  category_counts={r['category']:r['n'] for r in c.execute("SELECT category,COUNT(*) AS n FROM schools WHERE status='published' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) GROUP BY category",(t,)).fetchall()}
  international_count=c.execute("SELECT COUNT(*) FROM schools WHERE status='published' AND category='school' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) AND (lower(levels) LIKE '%international%' OR lower(curriculum) LIKE '%international%' OR lower(name) LIKE '%international%')",(t,)).fetchone()[0]
  fixed=['/','/services','/schools','/find-school','/shule-za-kenya','/map','/advertise','/about','/privacy','/contact','/help','/opportunities-abroad','/opportunities-abroad/listings','/opportunities-abroad/map','/study-abroad-for-kenyans','/scholarships-for-kenyan-students','/study-abroad-courses','/study-abroad-universities','/international-opportunities-for-kenyans','/overseas-jobs-for-kenyans','/senior-schools-in-kenya','/grade-10-schools-in-kenya','/jobs']+[('/opportunities-abroad/'+d['slug']) for d in GLOBAL_DESTINATIONS]
  live_jobs=[dict(r) for r in c.execute("""SELECT j.slug,j.updated_at FROM workforce_jobs j JOIN employer_profiles e ON e.account_id=j.employer_account_id JOIN workforce_accounts a ON a.id=j.employer_account_id WHERE j.status='published' AND j.payment_status='confirmed' AND e.verification_status='verified' AND a.account_status='active' AND (j.expires_at='' OR j.expires_at>?) AND (j.application_deadline='' OR j.application_deadline>=date('now')) ORDER BY j.id DESC""",(t,)).fetchall()]
  tutor_count=c.execute("""SELECT COUNT(DISTINCT p.account_id) FROM tutor_services ts JOIN workforce_profiles p ON p.account_id=ts.provider_account_id JOIN workforce_accounts a ON a.id=p.account_id JOIN teacher_profiles tp ON tp.account_id=a.id WHERE ts.status='published' AND p.review_status='approved' AND p.public_visible=1 AND tp.verification_status='approved' AND a.account_status='active'""").fetchone()[0]
  live_tutors=[dict(r) for r in c.execute("""SELECT DISTINCT p.public_slug,p.updated_at FROM tutor_services ts JOIN workforce_profiles p ON p.account_id=ts.provider_account_id JOIN workforce_accounts a ON a.id=p.account_id JOIN teacher_profiles tp ON tp.account_id=a.id WHERE ts.status='published' AND p.review_status='approved' AND p.public_visible=1 AND tp.verification_status='approved' AND a.account_status='active' AND COALESCE(p.public_slug,'')<>'' ORDER BY p.public_slug""").fetchall()]
  live_professionals=[dict(r) for r in c.execute("""SELECT DISTINCT p.public_slug,p.updated_at FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id JOIN ict_profiles ip ON ip.account_id=a.id WHERE a.role='ict_professional' AND a.account_status='active' AND p.review_status='approved' AND p.public_visible=1 AND ip.verification_status='approved' AND COALESCE(p.public_slug,'')<>'' ORDER BY p.public_slug""").fetchall()]
  specialist_slugs=[r[0] for r in c.execute("""SELECT p.public_slug FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id JOIN specialist_profiles sp ON sp.account_id=a.id WHERE a.role='education_professional' AND a.account_status='active' AND p.review_status='approved' AND p.public_visible=1 AND sp.verification_status='approved' AND COALESCE(sp.group_slug,'')<>'' AND COALESCE(p.public_slug,'')<>'' ORDER BY p.public_slug""").fetchall()]

  job_category_counts={r['category']:r['n'] for r in c.execute("""SELECT j.category,COUNT(*) AS n FROM workforce_jobs j JOIN employer_profiles e ON e.account_id=j.employer_account_id JOIN workforce_accounts a ON a.id=j.employer_account_id WHERE j.status='published' AND j.payment_status='confirmed' AND e.verification_status='verified' AND a.account_status='active' AND (j.expires_at='' OR j.expires_at>?) AND (j.application_deadline='' OR j.application_deadline>=date('now')) GROUP BY j.category""",(t,)).fetchall()}
  if tutor_count>=3:fixed.append('/private-teachers')
  specialist_count=c.execute("SELECT COUNT(DISTINCT p.account_id) FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id JOIN specialist_profiles sp ON sp.account_id=a.id WHERE a.role='education_professional' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND sp.verification_status='approved'").fetchone()[0]
  if specialist_count>=3:fixed.append('/specialist-hiring')
  for group in SPECIALIST_GROUPS:
   if group['slug']=='technology-and-digital':continue
   n=c.execute("SELECT COUNT(DISTINCT p.account_id) FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id JOIN specialist_profiles sp ON sp.account_id=a.id WHERE a.role='education_professional' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND sp.verification_status='approved' AND sp.group_slug=?",(group['slug'],)).fetchone()[0]
   if n>=3:fixed.append('/specialist-hiring/'+group['slug'])
  fixed.append('/ai-assistant')
  if len(live_professionals)>=3:fixed.append('/professionals/ict')
  for cat,slug in [('teaching','teaching'),('ict','ict'),('education_support','education-support')]:
   if job_category_counts.get(cat,0)>=3:fixed.append('/jobs/category/'+slug)
  if international_count>=3:fixed.append('/international-schools-in-kenya')
  for category in ('school','college','university'):
   if category_counts.get(category,0)>=3:fixed.append('/directory/'+category)
  if category_counts.get('school',0)>=3:fixed.append('/schools-in-kenya')
  fixed += [f'/schools-in-{slugify(x)}' for x in counties]
  fixed += [f'/shule-za-{slugify(x)}' for x in counties]
  fixed += county_kind_pages + fixed_national_kind_pages
  for county in counties:
   for category_name,category_value in (('colleges','college'),('universities','university')):
    count=c.execute("SELECT COUNT(*) FROM schools WHERE status='published' AND category=? AND lower(county)=lower(?) AND (expires_at='' OR expires_at IS NULL OR expires_at>?)",(category_value,county,t)).fetchone()[0]
    if count>=3:fixed.append('/'+category_name+'-in-'+slugify(county))
  # Constituency and town pages are only created in the sitemap when several
  # real published school profiles support the locality landing page.
  for col,url_prefix in (('constituency','/schools-in-constituency/'),('town','/schools-in-town/')):
   localities=c.execute(f"SELECT county,{col} AS locality,COUNT(*) AS n FROM schools WHERE status='published' AND category='school' AND COALESCE(county,'')<>'' AND COALESCE({col},'')<>'' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) GROUP BY county,{col} HAVING COUNT(*)>=3",(t,)).fetchall()
   for locality in localities:fixed.append(url_prefix+slugify(locality['county'])+'/'+slugify(locality['locality']))
  subcounty_pages=c.execute("SELECT county,sub_county,COUNT(*) AS n FROM schools WHERE status='published' AND category='school' AND COALESCE(county,'')<>'' AND COALESCE(sub_county,'')<>'' AND (expires_at='' OR expires_at IS NULL OR expires_at>?) GROUP BY county,sub_county HAVING COUNT(*)>=3",(t,)).fetchall()
  for locality in subcounty_pages:fixed.append('/schools-in-sub-county/'+slugify(locality['county'])+'/'+slugify(locality['sub_county']))
  # Additional workforce landing pages are emitted only when there are at least
  # three real, approved, currently available records behind the destination.
  # This prevents empty or near-duplicate county/subject URLs from entering Search.
  for cat,slug in [('teaching','teaching'),('ict','ict'),('education_support','education-support')]:
   active_count=c.execute("""SELECT COUNT(*) FROM workforce_jobs j JOIN employer_profiles e ON e.account_id=j.employer_account_id JOIN workforce_accounts a ON a.id=j.employer_account_id WHERE j.category=? AND j.status='published' AND j.payment_status='confirmed' AND e.verification_status='verified' AND a.account_status='active' AND (j.expires_at='' OR j.expires_at>?) AND (j.application_deadline='' OR j.application_deadline>=date('now'))""",(cat,t)).fetchone()[0]
   if active_count>=3:fixed.append('/jobs/category/'+slug)
  remote_count=c.execute("""SELECT COUNT(*) FROM workforce_jobs j JOIN employer_profiles e ON e.account_id=j.employer_account_id JOIN workforce_accounts a ON a.id=j.employer_account_id WHERE j.status='published' AND j.payment_status='confirmed' AND e.verification_status='verified' AND a.account_status='active' AND (lower(j.workplace_type) LIKE '%remote%' OR lower(j.workplace_type) LIKE '%hybrid%') AND (j.expires_at='' OR j.expires_at>?) AND (j.application_deadline='' OR j.application_deadline>=date('now'))""",(t,)).fetchone()[0]
  if remote_count>=3:fixed.append('/jobs/remote-jobs-kenya')
  for type_slug,type_value in [('internships','Internship'),('part-time','Part-time'),('contract','Contract'),('freelance','Freelance')]:
   type_count=c.execute("""SELECT COUNT(*) FROM workforce_jobs j JOIN employer_profiles e ON e.account_id=j.employer_account_id JOIN workforce_accounts a ON a.id=j.employer_account_id WHERE lower(j.employment_type)=lower(?) AND j.status='published' AND j.payment_status='confirmed' AND e.verification_status='verified' AND a.account_status='active' AND (j.expires_at='' OR j.expires_at>?) AND (j.application_deadline='' OR j.application_deadline>=date('now'))""",(type_value,t)).fetchone()[0]
   if type_count>=3:fixed.append('/jobs/type/'+type_slug)
  job_localities=c.execute("""SELECT j.county, j.category, COUNT(*) AS n FROM workforce_jobs j JOIN employer_profiles e ON e.account_id=j.employer_account_id JOIN workforce_accounts a ON a.id=j.employer_account_id WHERE j.status='published' AND j.payment_status='confirmed' AND e.verification_status='verified' AND a.account_status='active' AND COALESCE(j.county,'')<>'' AND (j.expires_at='' OR j.expires_at>?) AND (j.application_deadline='' OR j.application_deadline>=date('now')) GROUP BY j.county,j.category HAVING COUNT(*)>=3""",(t,)).fetchall()
  for item in job_localities:
   slugcat={'teaching':'teaching','ict':'ict','education_support':'education-support'}.get(item['category'])
   if slugcat:fixed.append('/jobs/'+slugcat+'/in/'+slugify(item['county']))
  job_counties=c.execute("""SELECT j.county,COUNT(*) AS n FROM workforce_jobs j JOIN employer_profiles e ON e.account_id=j.employer_account_id JOIN workforce_accounts a ON a.id=j.employer_account_id WHERE j.status='published' AND j.payment_status='confirmed' AND e.verification_status='verified' AND a.account_status='active' AND COALESCE(j.county,'')<>'' AND (j.expires_at='' OR j.expires_at>?) AND (j.application_deadline='' OR j.application_deadline>=date('now')) GROUP BY j.county HAVING COUNT(*)>=3""",(t,)).fetchall()
  for item in job_counties:fixed.append('/jobs/county/'+slugify(item['county']))
  tutor_subjects=c.execute("""SELECT ts.subject,COUNT(DISTINCT a.id) AS n FROM tutor_services ts JOIN workforce_accounts a ON a.id=ts.provider_account_id JOIN workforce_profiles p ON p.account_id=a.id JOIN teacher_profiles tp ON tp.account_id=a.id WHERE ts.status='published' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND tp.verification_status='approved' GROUP BY lower(ts.subject),ts.subject HAVING COUNT(DISTINCT a.id)>=3""").fetchall()
  for item in tutor_subjects:fixed.append('/private-teachers/subject/'+slugify(item['subject']))
  tutor_counties=c.execute("""SELECT p.county,COUNT(DISTINCT a.id) AS n FROM tutor_services ts JOIN workforce_accounts a ON a.id=ts.provider_account_id JOIN workforce_profiles p ON p.account_id=a.id JOIN teacher_profiles tp ON tp.account_id=a.id WHERE ts.status='published' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND tp.verification_status='approved' AND COALESCE(p.county,'')<>'' GROUP BY p.county HAVING COUNT(DISTINCT a.id)>=3""").fetchall()
  for item in tutor_counties:fixed.append('/private-teachers/county/'+slugify(item['county']))
  tutor_subject_counties=c.execute("""SELECT ts.subject,p.county,COUNT(DISTINCT a.id) AS n FROM tutor_services ts JOIN workforce_accounts a ON a.id=ts.provider_account_id JOIN workforce_profiles p ON p.account_id=a.id JOIN teacher_profiles tp ON tp.account_id=a.id WHERE ts.status='published' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND tp.verification_status='approved' AND COALESCE(p.county,'')<>'' GROUP BY lower(ts.subject),p.county HAVING COUNT(DISTINCT a.id)>=3""").fetchall()
  for item in tutor_subject_counties:fixed.append('/private-teachers/subject/'+slugify(item['subject'])+'/in/'+slugify(item['county']))
  online_tutors=c.execute("""SELECT COUNT(DISTINCT a.id) FROM tutor_services ts JOIN workforce_accounts a ON a.id=ts.provider_account_id JOIN workforce_profiles p ON p.account_id=a.id JOIN teacher_profiles tp ON tp.account_id=a.id WHERE ts.status='published' AND ts.delivery_mode IN ('online','both') AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND tp.verification_status='approved'""").fetchone()[0]
  if online_tutors>=3:fixed.append('/private-teachers/online')
  home_tutors=c.execute("""SELECT COUNT(DISTINCT a.id) FROM tutor_services ts JOIN workforce_accounts a ON a.id=ts.provider_account_id JOIN workforce_profiles p ON p.account_id=a.id JOIN teacher_profiles tp ON tp.account_id=a.id WHERE ts.status='published' AND ts.delivery_mode IN ('in_person','both') AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND tp.verification_status='approved'""").fetchone()[0]
  if home_tutors>=3:fixed.append('/private-teachers/home-tutors-kenya')
  for curriculum_slug,curriculum_label in [('cbc','cbc'),('junior-school','junior school'),('kcse','kcse'),('igcse','igcse'),('cambridge','cambridge'),('ib','ib')]:
   curriculum_count=c.execute("""SELECT COUNT(DISTINCT a.id) FROM tutor_services ts JOIN workforce_accounts a ON a.id=ts.provider_account_id JOIN workforce_profiles p ON p.account_id=a.id JOIN teacher_profiles tp ON tp.account_id=a.id WHERE ts.status='published' AND a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND tp.verification_status='approved' AND lower(tp.curricula_json) LIKE ?""",(f'%{curriculum_label}%',)).fetchone()[0]
   if curriculum_count>=3:fixed.append('/private-teachers/curriculum/'+curriculum_slug)
  specialist_counties=c.execute("""SELECT p.county,COALESCE(sp.group_slug,'technology-and-digital') AS group_slug,COUNT(DISTINCT p.account_id) AS n FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id LEFT JOIN ict_profiles ip ON ip.account_id=a.id LEFT JOIN specialist_profiles sp ON sp.account_id=a.id WHERE a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND COALESCE(p.county,'')<>'' AND ((a.role='ict_professional' AND ip.verification_status='approved') OR (a.role='education_professional' AND sp.verification_status='approved')) GROUP BY p.county,group_slug HAVING COUNT(DISTINCT p.account_id)>=3""").fetchall()
  for item in specialist_counties:
   if item['group_slug'] in SPECIALIST_GROUP_BY_SLUG:fixed.append('/specialist-hiring/'+item['group_slug']+'/in/'+slugify(item['county']))
  specialist_county_totals=c.execute("""SELECT p.county,COUNT(DISTINCT p.account_id) AS n FROM workforce_profiles p JOIN workforce_accounts a ON a.id=p.account_id LEFT JOIN ict_profiles ip ON ip.account_id=a.id LEFT JOIN specialist_profiles sp ON sp.account_id=a.id WHERE a.account_status='active' AND p.public_visible=1 AND p.review_status='approved' AND COALESCE(p.county,'')<>'' AND ((a.role='ict_professional' AND ip.verification_status='approved') OR (a.role='education_professional' AND sp.verification_status='approved')) GROUP BY p.county HAVING COUNT(DISTINCT p.account_id)>=3""").fetchall()
  for item in specialist_county_totals:fixed.append('/specialist-hiring/county/'+slugify(item['county']))
  for offer_type,slug in [('scholarship','scholarships'),('study','study'),('employment','overseas-jobs')]:
   n=c.execute("SELECT COUNT(*) FROM global_opportunities WHERE status='verified' AND opportunity_type=? AND (deadline='' OR date(deadline)>=date('now'))",(offer_type,)).fetchone()[0]
   if n>=3:fixed.append('/opportunities-abroad/type/'+slug)
  if len(live_jobs)>=5 or tutor_count>=5 or specialist_count>=5 or c.execute("SELECT COUNT(*) FROM global_opportunities WHERE status='verified' AND (deadline='' OR date(deadline)>=date('now'))").fetchone()[0]>=5:
   fixed.append('/insights/kenya-education-market')
  fixed=list(dict.fromkeys(fixed))

  # Grade 10 and C1-C4 pages are published only when source-backed records exist.
  grade_count=c.execute("SELECT COUNT(*) FROM schools WHERE status='published' AND category='school' AND (COALESCE(senior_school_cluster,'') IN ('C1','C2','C3','C4') OR lower(levels) LIKE '%senior school%') AND (expires_at='' OR expires_at IS NULL OR expires_at>?)",(t,)).fetchone()[0]
  if grade_count<3:
   fixed=[x for x in fixed if x not in ('/senior-schools-in-kenya','/grade-10-schools-in-kenya')]
  for cluster in ('C1','C2','C3','C4'):
   count=c.execute("SELECT COUNT(*) FROM schools WHERE status='published' AND category='school' AND senior_school_cluster=? AND (expires_at='' OR expires_at IS NULL OR expires_at>?)",(cluster,t)).fetchone()[0]
   if count>=3:fixed.append('/'+cluster.lower()+'-senior-schools-in-kenya')
   for county in counties:
    county_cluster_count=c.execute("SELECT COUNT(*) FROM schools WHERE status='published' AND category='school' AND senior_school_cluster=? AND lower(county)=lower(?) AND (expires_at='' OR expires_at IS NULL OR expires_at>?)",(cluster,county,t)).fetchone()[0]
    if county_cluster_count>=3:fixed.append('/'+cluster.lower()+'-senior-schools-in-'+slugify(county))
 origin=current_site(); entries=[]
 def sitemap_lastmod_tag(value):
  raw=str(value or '')[:10]
  return '<lastmod>'+xml_escape(raw)+'</lastmod>' if re.match(r'^\d{4}-\d{2}-\d{2}$',raw) else ''
 for path in fixed:
  entries.append('<url><loc>'+xml_escape(origin+path)+'</loc></url>')
 for r in rows:
  page_url=origin+'/school/'+r['slug']
  try:gallery=json.loads(r.get('photos_json') or '[]')
  except Exception:gallery=[]
  candidates=[]
  for item in [r.get('logo_path'),r.get('cover_path')]+(gallery if isinstance(gallery,list) else []):
   if item and item not in candidates and not str(item).endswith('/school-hero.webp'):candidates.append(item)
  image_xml=''.join('<image:image><image:loc>'+xml_escape(public_image_url(photo,origin))+'</image:loc></image:image>' for photo in candidates[:12])
  lastmod=(r.get('updated_at') or '')[:10]
  lastmod_xml='<lastmod>'+xml_escape(lastmod)+'</lastmod>' if re.match(r'^\d{4}-\d{2}-\d{2}$',lastmod) else ''
  entries.append('<url><loc>'+xml_escape(page_url)+'</loc>'+lastmod_xml+image_xml+'</url>')
 for offer in public_global_offers():
  entries.append('<url><loc>'+xml_escape(origin+'/global-opportunity/'+str(offer['id']))+'</loc>'+sitemap_lastmod_tag(offer.get('updated_at'))+'</url>')
 for job in live_jobs:
  job_url=origin+'/jobs/'+job['slug']; lastmod=(job.get('updated_at') or '')[:10]
  lm='<lastmod>'+xml_escape(lastmod)+'</lastmod>' if re.match(r'^\d{4}-\d{2}-\d{2}$',lastmod) else ''
  entries.append('<url><loc>'+xml_escape(job_url)+'</loc>'+lm+'</url>')
 for tutor in live_tutors:
  entries.append('<url><loc>'+xml_escape(origin+'/private-teachers/'+tutor['public_slug'])+'</loc>'+sitemap_lastmod_tag(tutor.get('updated_at'))+'</url>')
 for professional in live_professionals:
  entries.append('<url><loc>'+xml_escape(origin+'/professionals/ict/'+professional['public_slug'])+'</loc>'+sitemap_lastmod_tag(professional.get('updated_at'))+'</url>')
 for specialist in specialist_slugs:
  entries.append('<url><loc>'+xml_escape(origin+'/specialist-hiring/profile/'+specialist['public_slug'])+'</loc>'+sitemap_lastmod_tag(specialist.get('updated_at'))+'</url>')
 xml='<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">'+''.join(entries)+'</urlset>'
 return app.response_class(xml,mimetype='application/xml')
@app.get('/robots.txt')
def robots():
 rules=(f'User-agent: *\n'
        'Allow: /\n'
        'Disallow: /admin\n'
        'Disallow: /admin/\n'
        'Disallow: /school-owner\n'
        'Disallow: /jobs/account\n'
        'Disallow: /classroom/\n'
        'Disallow: /invite/dashboard/\n'
        f'Sitemap: {current_site()}/sitemap.xml\n')
 response=app.response_class(rules,status=200,mimetype='text/plain')
 response.headers['Cache-Control']='public, max-age=300'
 return response
@app.get('/llms.txt')
def llms_txt():
 origin=current_site()
 lines=[
  '# Kenya Schools',
  '',
  '> Kenya-focused education discovery, teacher tutoring, digital learning and reviewed employment network for schools, families, educators and ICT professionals.',
  '',
  '## Jobs, teachers and learning',
  '',
  f'- [Jobs in Kenya]({origin}/jobs) — reviewed teaching, ICT and education-sector vacancies from verified employers.',
  f'- [Teaching jobs]({origin}/jobs/category/teaching) — teaching and education employment opportunities when available.',
  f'- [ICT jobs]({origin}/jobs/category/ict) — technology and ICT vacancies when available.',
  f'- [Find private teachers and tutors]({origin}/private-teachers) — approved tutor profiles and bookable tuition services when listed.',
  f'- [Create a workspace]({origin}/jobs/account/register) — teacher, ICT professional, employer and parent registration.',
  'Applications, accounts, classrooms, student work, messages and payments are private and are not public directory content.',
  '',
  '## Study abroad, scholarships and overseas work information',
  '',
  f'- [Study and Work Abroad hub]({origin}/opportunities-abroad) — Kenya-focused destination guidance and private interest registration for people researching international education, scholarships and overseas work information.',
  f'- [Study abroad for Kenyans]({origin}/study-abroad-for-kenyans) — applicant guidance for courses, university admission, funding and visas.',
  f'- [Scholarships for Kenyan students]({origin}/scholarships-for-kenyan-students) — official scholarship discovery and funding resources.',
  f'- [Study abroad courses]({origin}/study-abroad-courses) and [universities abroad]({origin}/study-abroad-universities) — course and institution search resources.',
  f'- [International opportunities for Kenyans]({origin}/international-opportunities-for-kenyans) — study, scholarship, fellowship and internship discovery.',
  f'- [Overseas jobs for Kenyans]({origin}/overseas-jobs-for-kenyans) — international vacancy and employer verification resources.',
  f'- [Study abroad destination map]({origin}/opportunities-abroad/map) — country-level study destination reference map.',
  f'- [Senior schools and Grade 10]({origin}/senior-schools-in-kenya) — national senior school discovery based on published records.',
  '',
  '## Related digital development services',
  '',
  f'- [Portals by Toror Technology]({PORTALS_SITE_URL}/) — a separate commercial service site for website design, mobile applications, school portals and custom software development.',
  f'- [School websites and management portals]({PORTALS_SCHOOL_PORTALS_URL}) — school-focused packages, demonstrations and project enquiries.',
  'Kenya Schools is the education discovery directory. Portals by Toror is the related digital-development service site; links between the sites are provided for school owners and institutions seeking website or software services.',
  '',
  'This section is intended for Kenyan students, graduates, skilled applicants and families researching study abroad, international universities, scholarship opportunities and overseas employment information.',
  'Destination guides currently cover the United Kingdom, United States, Canada, Australia, New Zealand, Ireland, South Africa, Germany, France, Italy and Türkiye.',
  'Public opportunity listings are conditional: study and scholarship items appear only when the study-service authorisation control is active; overseas employment items appear only when the employment-service authorisation control is active. Every public listing is manually reviewed and should link to an official institution, scholarship provider, employer or government source.',
  'Provider submissions and imported feed items are private drafts until reviewed. No admission, scholarship, employment offer, salary, work permit or visa outcome is guaranteed. An interest profile is not an application to a university, employer or immigration authority.',
  'For current course entry requirements, tuition, living costs, funding terms, deadlines, work eligibility and visa rules, confirm details with the relevant official institution, employer or government authority.',
  '',
  '## Main pages',
  '',
  f'- [Global Opportunities]({origin}/opportunities-abroad)',
  f'- [Public verified listings]({origin}/opportunities-abroad/listings)',
  f'- [Partner verification information]({origin}/opportunities-abroad/partner)',
  f'- [Privacy notice]({origin}/privacy)',
  '',
  '## Destination pages',
  '',
 ]
 for d in GLOBAL_DESTINATIONS:
  lines.append(f"- [{d['name']}]({origin}/opportunities-abroad/{d['slug']})")
 lines += ['', '## Current public opportunities', '']
 for offer in public_global_offers()[:100]:
  lines.append(f"- [{offer['title']}]({origin}/global-opportunity/{offer['id']}) — {offer['opportunity_type']}, {offer['country']}; official application: {offer['official_url']}")
 if not public_global_offers():lines.append('- No public verified opportunities are currently listed.')
 lines += ['', '## Source and accuracy', '', 'Use the individual opportunity page and its official source link as the authority for requirements, fees, deadlines and application procedures. Treat destination guidance as general information, not immigration, legal or admissions advice.', '']
 response=app.response_class('\n'.join(lines),status=200,mimetype='text/plain')
 response.headers['Cache-Control']='public, max-age=900'
 return response

@app.get('/uploads/<path:name>')
def uploaded(name):return send_from_directory(UPLOAD,name)
@app.errorhandler(404)
def not_found(e):return page('error',title='Page not found',message='The page may have moved, or the address may be incorrect.'),404
@app.errorhandler(405)
def method_not_allowed(e):
 return app.response_class('Method Not Allowed',status=405,mimetype='text/plain')
@app.errorhandler(413)
def too_large(e):return error_page('Upload too large','The uploaded file is too large.',413)
@app.errorhandler(Exception)
def unhandled(e):
 if isinstance(e, (KeyboardInterrupt,SystemExit)):raise e
 log_error(e,request.path); return error_page('Something went wrong','Something went wrong while processing your request. Please try again.',500)

if __name__=='__main__':app.run(host='0.0.0.0',port=PORT)
