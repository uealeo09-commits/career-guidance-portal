import os
import threading
sync_lock = threading.Lock()
from flask import Flask, render_template, request, redirect, url_for, session
from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import inspect, text
from models import db, db_path, Exam, Scholarship
from auto_updater import cleanup_expired_exams, run_all_scrapers
from scholarship_updater import cleanup_expired_scholarships, run_scholarship_scrapers

current_dir = os.path.abspath(os.path.dirname(__file__))
template_dir = os.path.join(current_dir, 'templates')

app = Flask(__name__, template_folder=template_dir)
app.secret_key = 'super_secret_key_for_sessions'

# --- DATABASE CONFIGURATION ---
app.config['SQLALCHEMY_DATABASE_URI'] = db_path
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

def safe_run_exam_sync():
    if not sync_lock.acquire(blocking=False):
        print("Sync already in progress — skipping.")
        return
    try:
        run_all_scrapers(app)
    except Exception as e:
        print(f"Exam sync error: {e}")
    finally:
        sync_lock.release()


def safe_run_scholarship_sync():
    if not sync_lock.acquire(blocking=False):
        print("Sync already in progress — skipping.")
        return
    try:
        run_scholarship_scrapers(app)
    except Exception as e:
        print(f"Scholarship sync error: {e}")
    finally:
        sync_lock.release()


def initial_sync_if_empty():
    with app.app_context():
        if Exam.query.count() == 0:
            safe_run_exam_sync()
        if Scholarship.query.count() == 0:
            safe_run_scholarship_sync()
            run_scholarship_scrapers(app)


with app.app_context():
    db.create_all()
    cols = [col['name'] for col in inspect(db.engine).get_columns('scholarship')]
    if 'category' not in cols:
        db.session.execute(
            text("ALTER TABLE scholarship ADD COLUMN category VARCHAR(50) NOT NULL DEFAULT 'Government'")
        )
        db.session.commit()

# Automatically populate exams & scholarships in the background when deployed
threading.Thread(target=initial_sync_if_empty, daemon=True).start()


# --- MULTI-STAGE CAREER GUIDANCE ENGINE ---
def generate_career_recommendations(stage, stream_12th, ug_degree, pg_degree, interests):
    if not interests:
        interests = ['tech']

    interest_labels = {
        'tech': 'Software, AI, Data Science & Emerging Tech',
        'core': 'Core Engineering, Robotics, EV & Manufacturing',
        'medical': 'Medicine, Healthcare, Biotech & Life Sciences',
        'finance': 'Finance, Accounting, FinTech & Economics',
        'business': 'Management, Entrepreneurship, Marketing & Consulting',
        'design': 'UI/UX, Product Design, Architecture & Media',
        'law_govt': 'Law, Civil Services, Defence & Public Policy',
        'research': 'Pure Sciences, Teaching, Psychology & Academic Research',
    }

    selected_labels = [interest_labels.get(i, i) for i in interests]
    primary = interests[0]

    if stage == '10th':
        stream_map = {
            'tech': ('Science (PCM + Computer Science / Electronics)', [
                'Artificial Intelligence & Machine Learning Engineer',
                'Full Stack Software & Cloud Architect',
                'Cybersecurity & Ethical Hacking Specialist',
                'Data Scientist & Big Data Analyst',
                'Robotics & Automation Systems Engineer',
                'Game Developer & AR/VR Simulation Designer',
                'DevOps & Site Reliability Engineer',
                'Blockchain & Web3 Protocol Developer',
                'Embedded Systems & IoT Hardware Engineer',
                'Quantitative Analyst (FinTech & Algorithmic Trading)',
                'Product Manager (Tech & SaaS Platforms)',
                'Space & Satellite Software Engineer (ISRO / Aerospace)',
                'Database & Enterprise Systems Architect',
            ]),
            'core': ('Science (PCM + Computer Science / Engineering Graphics)', [
                'Aerospace & Avionics Engineer',
                'Electric Vehicle (EV) & Battery Systems Engineer',
                'Mechatronics & Industrial Robotics Engineer',
                'Renewable & Solar Energy Systems Engineer',
                'Civil, Structural & Smart-City Infrastructure Engineer',
                'Automotive Design & Motorsport Engineer',
                'Marine & Naval Architecture Engineer',
                'Petroleum, Chemical & Materials Engineer',
                'Nanotechnology & Semiconductor Fabrication Engineer',
                'Supply Chain & Industrial Operations Engineer',
                'Commercial Pilot / Aviation Operations Specialist',
                'Defence Technical Officer (NDA / TES Entry)',
                'Urban Planner & Sustainable Infrastructure Consultant',
            ]),
            'medical': ('Science (PCB or PCMB for Biotech/Biomedical options)', [
                'Doctor (MBBS — Physician / Surgeon / Specialist)',
                'Dental Surgeon (BDS / MDS)',
                'Biotechnology & Genetic Engineering Researcher',
                'Biomedical Equipment & Clinical Engineer (with PCMB)',
                'Pharmacist & Pharmaceutical R&D Scientist (B.Pharm / Pharm.D)',
                'Clinical Psychologist & Behavioral Therapist',
                'Physiotherapist & Sports Rehabilitation Specialist (BPT)',
                'Veterinary Doctor & Animal Health Specialist (B.V.Sc)',
                'Ayurveda, Homeopathy & Integrative Medicine Doctor (BAMS / BHMS)',
                'Forensic Scientist & Toxicology Analyst',
                'Nutritionist, Clinical Dietitian & Public Health Specialist',
                'Microbiologist & Virology Lab Scientist',
                'Nursing & Critical Care Healthcare Administrator',
            ]),
            'finance': ('Commerce with Mathematics / Applied Mathematics + Economics', [
                'Chartered Accountant (CA)',
                'Investment Banker & Mergers/Acquisitions Analyst',
                'Actuarial Scientist & Risk Modeler',
                'Chartered Financial Analyst (CFA) & Portfolio Manager',
                'FinTech & Quantitative Data Analyst',
                'Company Secretary (CS) & Corporate Governance Advisor',
                'Cost & Management Accountant (CMA)',
                'Economist & Macroeconomic Policy Researcher',
                'Taxation Consultant & International Audit Specialist',
                'Commercial & Retail Banking Officer (IBPS / RBI Grade B)',
                'Wealth Management & Private Equity Advisor',
                'Forensic Accountant & Fraud Investigator',
                'Stock Market Derivatives & Commodities Strategist',
            ]),
            'business': ('Commerce (Business Studies, Accountancy, Economics + Applied Maths/Entrepreneurship)', [
                'Startup Founder & Venture Builder',
                'Management & Strategy Consultant',
                'Digital Marketing & Growth Hacking Strategist',
                'Product & Brand Manager',
                'E-Commerce & D2C Operations Lead',
                'International Business & Export-Import Manager',
                'Human Resources & Talent Acquisition Partner',
                'Supply Chain, Logistics & Procurement Manager',
                'Hospitality, Luxury & Aviation Management Executive',
                'Business Analyst & Market Intelligence Specialist',
                'Sports & Event Management Director',
                'Corporate Sales & Enterprise Partnerships Lead',
                'Retail & Merchandising Operations Strategist',
            ]),
            'design': ('Arts/Humanities or Science with Fine Arts / Mass Media / Engineering Graphics', [
                'Architect & Sustainable Urban Designer (B.Arch via NATA)',
                'UI/UX & Digital Product Designer',
                'Industrial, Automotive & Transportation Designer',
                'Fashion & Textile Designer (NIFT)',
                'Interior & Spatial Experience Designer',
                '3D Animator, VFX Artist & Motion Graphics Director',
                'Film Director, Cinematographer & Video Producer',
                'Graphic Designer & Brand Identity Specialist',
                'Journalist, News Anchor & Digital Media Producer',
                'Advertising Creative Director & Copywriter',
                'Game Environment & Character Concept Artist',
                'Sound Designer & Music Production Engineer',
            ]),
            'law_govt': ('Humanities / Arts (Political Science, History, Economics, Legal Studies, Sociology)', [
                'IAS / IPS / IFS Civil Services Officer (UPSC)',
                'Corporate & Mergers Lawyer (5-Year Integrated BA/BBA LLB via CLAT)',
                'Judge / Judicial Magistrate (Judicial Services)',
                'Public Policy Analyst & Legislative Researcher',
                'Commissioned Officer in Indian Armed Forces (NDA / CDS)',
                'International Relations & Foreign Diplomacy Specialist',
                'Constitutional, Cyber & Intellectual Property Lawyer',
                'State Administrative Officer (KPSC KAS / State PSC)',
                'Development Sector & NGO Program Director',
                'Political Strategist & Election Campaign Analyst',
                'Criminologist & Intelligence Bureau Analyst',
                'Social Impact & CSR Governance Lead',
            ]),
            'research': ('Science (PCMB) or Humanities with Psychology & Mathematics', [
                'Astrophysicist & Space Research Scientist (IISc / IISER)',
                'Clinical or Organizational Psychologist',
                'Environmental Scientist & Climate Change Analyst',
                'Pure Mathematician & Cryptographer',
                'University Professor & Academic Researcher',
                'Neuroscientist & Cognitive Science Researcher',
                'Econometrician & Social Data Researcher',
                'Agricultural Scientist & Food Technology Specialist',
                'Archaeologist, Historian & Museum Curator',
                'Linguist & Computational NLP Researcher',
                'Educational Curriculum & EdTech Learning Designer',
                'Wildlife Biologist & Conservation Ecologist',
            ]),
        }

        rec_stream, paths = stream_map.get(primary, stream_map['tech'])
        for extra in interests[1:]:
            if extra in stream_map:
                for p in stream_map[extra][1][:4]:
                    if p not in paths:
                        paths.append(p)

        return {
            'title': '11th & 12th Stream + Career Blueprint (After Class 10)',
            'summary': f"Based on your interest in {', '.join(selected_labels)}, the ideal 11th & 12th combination is: {rec_stream}.",
            'badge_label': f"Recommended Stream: {rec_stream}",
            'exams': 'Key Future Entrance Exams: JEE Main/Advanced, KCET/COMEDK, NEET, CUET-UG, CLAT, NATA, NIFT, NDA, CA Foundation.',
            'paths': paths[:15],
        }

    if stage == '12th':
        ug_catalog = {
            '12thpcm': {
                'tech': [
                    'B.E. / B.Tech in Computer Science & Engineering (CSE) — Software & Systems Architect',
                    'B.E. / B.Tech in Artificial Intelligence & Data Science — AI/ML Engineer',
                    'B.E. / B.Tech in Information Science / IT — Cloud & Full Stack Developer',
                    'B.Tech in Cybersecurity & Digital Forensics — Information Security Analyst',
                    'BCA (Hons.) in AI, Cloud & Full Stack Development — Application Developer',
                    'B.Sc. (Hons.) in Computer Science / Mathematics & Computing — Quantitative Analyst',
                    'B.Tech in Electronics & Communication (ECE) — VLSI & Embedded Firmware Engineer',
                    'Integrated M.Tech in Software Engineering / Data Science — R&D Engineer',
                    'B.Des in Human-Computer Interaction (HCI) — UX Engineer',
                    'B.Stat / B.Math (ISI) — Statistical & Machine Learning Scientist',
                    'B.Tech in FinTech & Financial Engineering — Algorithmic Trading Developer',
                    'B.Tech in Internet of Things (IoT) & Smart Sensors — Edge Computing Engineer',
                ],
                'core': [
                    'B.E. / B.Tech in Mechanical Engineering — Design, Thermal & Manufacturing Engineer',
                    'B.E. / B.Tech in Electrical & Electronics (EEE) — Power Systems & EV Engineer',
                    'B.E. / B.Tech in Aerospace / Aeronautical Engineering — Flight & Propulsion Engineer',
                    'B.E. / B.Tech in Robotics & Automation — Industrial Robotics Specialist',
                    'B.E. / B.Tech in Civil Engineering — Structural, Metro & Infrastructure Engineer',
                    'B.E. / B.Tech in Chemical Engineering — Process, Petrochemical & Green Energy Engineer',
                    'B.Tech in Mechatronics Engineering — Smart Manufacturing & Control Systems',
                    'B.Tech in Naval Architecture & Marine Engineering — Maritime & Offshore Engineer',
                    'B.Tech in Metallurgical & Materials Science — Semiconductor & Alloy Engineer',
                    'B.Tech in Renewable & Sustainable Energy Engineering — Solar/Hydrogen Specialist',
                    'B.Tech in Industrial Engineering & Management — Supply Chain Operations Lead',
                    'B.Sc. in Aviation / Commercial Pilot Training (CPL) — Airline First Officer',
                ],
                'default': [
                    'B.E. / B.Tech (CSE, AI/DS, ECE, Mechanical, Civil, Aerospace)',
                    'B.Arch (Bachelor of Architecture via NATA / JEE Paper 2)',
                    'B.Des (Bachelor of Design via UCEED / NID / NIFT)',
                    'Integrated BBA + MBA (5-Year IPM via IPMAT)',
                    'B.Tech + LLB (6-Year Tech & Intellectual Property Law)',
                    'B.Sc. (Hons.) Physics / Chemistry / Mathematics (IISc / IISER / CUET)',
                    'B.Com (Hons.) / BBA in FinTech & Business Analytics',
                    'B.Tech in Biotechnology / Biomedical Engineering',
                    'NDA / Technical Entry Scheme (Army, Navy, Air Force Officer)',
                    'BCA + MCA Dual Track in Cloud & Enterprise Software',
                    'B.Plan (Bachelor of Planning — Urban & Regional Development)',
                    'B.A. (Hons.) Economics / International Relations (via CUET)',
                ],
            },
            '12thpcb': {
                'default': [
                    'MBBS — Medical Doctor, Physician & Clinical Surgeon (via NEET-UG)',
                    'BDS — Dental Surgeon & Oral Healthcare Specialist',
                    'B.Pharm / Pharm.D — Clinical Pharmacist & Drug Discovery Scientist',
                    'B.Tech / B.Sc. in Biotechnology — Genetic & Biopharma Researcher',
                    'BPT (Bachelor of Physiotherapy) — Sports & Neuro Rehabilitation Specialist',
                    'B.Sc. Nursing (Hons.) — Clinical Care & International Healthcare Specialist',
                    'BAMS / BHMS / BUMS — Ayurvedic & Integrative Medicine Practitioner',
                    'B.V.Sc & A.H. — Veterinary Surgeon & Animal Health Specialist',
                    'B.Sc. in Medical Lab Technology (BMLT) & Radiology — Diagnostic Specialist',
                    'B.Sc. (Hons.) Psychology / Neurobiology — Behavioral & Mental Health Counselor',
                    'B.Sc. in Forensic Science & Criminology — Crime Lab & Toxicology Analyst',
                    'B.Sc. in Agriculture / Food Technology — Agri-Biotech & Quality Specialist',
                    'BBA in Hospital & Healthcare Management — Healthcare Operations Lead',
                ],
            },
            '12thcommerce': {
                'default': [
                    'B.Com (Hons.) + Chartered Accountancy (CA) — Audit, Tax & Corporate Finance',
                    'BBA / BMS (Finance, Marketing, International Business) — Corporate Management',
                    '5-Year Integrated BBA + MBA (IPMAT — IIM Indore/Rohtak/Ranchi)',
                    'B.A. / B.Sc. (Hons.) Economics & Finance — Economic & Policy Analyst',
                    'B.Com + CFA / ACCA — Investment Banking & Global Portfolio Management',
                    'B.Com + Company Secretary (CS) — Corporate Law & Compliance Officer',
                    'B.Sc. in Actuarial Science & Data Analytics — Insurance & Risk Modeler',
                    'BBA in FinTech & Digital Banking — Financial Product Analyst',
                    '5-Year Integrated B.Com LLB / BBA LLB (via CLAT) — Corporate & Tax Lawyer',
                    'B.Com + CMA (Cost & Management Accountant) — Industrial Cost Strategist',
                    'BBA in Business Analytics & E-Commerce — Growth & Operations Analyst',
                    'Bachelor of Hotel Management (BHM) — Luxury Hospitality & Aviation Executive',
                ],
            },
            '12tharts': {
                'default': [
                    '5-Year Integrated B.A. LLB (Hons.) (via CLAT / AILET) — Litigation & Corporate Law',
                    'B.A. (Hons.) Political Science / History / Sociology — UPSC Civil Services Track',
                    'B.A. / B.Sc. (Hons.) Psychology — Clinical, Counseling & Organizational Psychology',
                    'B.A. in Journalism & Mass Communication (BJMC) — Media, PR & Broadcast Anchor',
                    'B.Des (UI/UX, Fashion, Communication, Product Design via NID / NIFT / UCEED)',
                    'B.A. (Hons.) Economics & Public Policy — Think-Tank & Development Researcher',
                    'B.A. in International Relations & Foreign Languages — Diplomat & Global Analyst',
                    'BBA / BMS in Media, Event & Sports Management — Brand & Talent Manager',
                    'B.A. (Hons.) English Literature & Creative Writing — Publishing, Content & Editorial',
                    'Bachelor of Social Work (BSW) — NGO Leadership, CSR & Social Impact',
                    '4-Year Integrated B.A. B.Ed. (NEP 2020) — Educator & Academic Specialist',
                    'B.F.A. (Bachelor of Fine Arts) — Visual Arts, Animation & Creative Direction',
                ],
            },
        }

        stream_bucket = ug_catalog.get(stream_12th, ug_catalog['12thpcm'])
        paths = list(stream_bucket.get(primary, stream_bucket['default']))
        if primary in stream_bucket and paths != stream_bucket['default']:
            for item in stream_bucket['default'][:5]:
                if item not in paths:
                    paths.append(item)

        return {
            'title': 'Undergraduate (UG) Degree & Career Roadmap (After Class 12)',
            'summary': f"Matched your Class 12 stream ({stream_12th.upper()}) with your interests in {', '.join(selected_labels)}.",
            'badge_label': f"12th Stream: {stream_12th.upper()} | Focus: {selected_labels[0]}",
            'exams': 'Top Entrance Portals: CUET-UG, JEE Main, KCET, COMEDK, NEET-UG, CLAT, IPMAT, NATA, NID/NIFT.',
            'paths': paths[:15],
        }

    if stage == 'ug':
        masters_paths = []
        if primary in ['tech', 'core'] or ug_degree in ['btech', 'bca']:
            masters_paths.extend([
                'M.Tech / M.E. in Artificial Intelligence, Machine Learning & Data Science (via GATE / PGCET)',
                'M.Tech in Computer Science / Cybersecurity / Cloud Computing',
                'M.S. (By Research) in Robotics, VLSI, EV Systems or Aerospace Engineering',
                'MCA (Master of Computer Applications) — Enterprise Software & Full Stack Engineering',
                'M.Sc. in Data Science, Applied Mathematics or Quantitative Computing',
                'MBA in Technology Management / Product Management / IT Consulting (via CAT / XAT)',
                'M.Des in Interaction Design (UI/UX) & Human-Centered Computing (via CEED)',
                'Master of Engineering Management (MEM) — Tech Product & Operations Leadership',
            ])
        if primary in ['finance', 'business'] or ug_degree in ['bcom_bba', 'btech']:
            masters_paths.extend([
                'MBA in Finance, Strategy & Consulting (IIMs / ISB / XLRI via CAT / GMAT)',
                'Master of Finance (M.Fin) / M.Com in Financial Analytics & International Taxation',
                'MBA in Business Analytics, Supply Chain & Operations Management',
                'M.A. / M.Sc. in Economics, Econometrics & Financial Policy',
                'MBA in Entrepreneurship & Venture Capital Management',
                'PGDM in FinTech, Banking & Quantitative Risk Management',
            ])
        if primary in ['medical', 'research'] or ug_degree in ['medical_bio', 'ba_humanities', 'bsc_core']:
            masters_paths.extend([
                'M.Sc. in Biotechnology, Bioinformatics, Genomics or Clinical Research (via IIT JAM / CUET-PG)',
                'MD / MS / MDS / M.Pharm — Clinical Specialization & Drug Development',
                'Master of Public Health (MPH) / MHA (Master of Hospital Administration)',
                'M.A. / M.Sc. in Clinical, Counseling or Industrial Psychology',
                'M.Sc. in Physics, Chemistry, Environmental Science or Neuroscience',
            ])
        if primary in ['design', 'law_govt'] or ug_degree in ['ba_humanities', 'law_design']:
            masters_paths.extend([
                'M.Des (Master of Design — Product, UI/UX, Industrial, Animation via CEED / NID)',
                'LL.M (Master of Laws — Corporate, Cyber, IP & International Law via CLAT-PG)',
                'M.A. in Public Policy, Governance & International Relations (TISS / JNU / IITs)',
                'M.A. in Mass Communication, Digital Media & Strategic PR',
                'M.Plan (Master of Urban & Regional Planning) / M.Arch',
            ])

        unique_masters = list(dict.fromkeys(masters_paths))[:14]
        return {
            'title': "Master's Degree & Specialization Roadmap (After UG)",
            'summary': f"Built from your academic history (12th: {stream_12th.upper()} → UG: {ug_degree.upper()}) aligned with {', '.join(selected_labels)}.",
            'badge_label': f"UG Background: {ug_degree.upper()} | Target: Master's",
            'exams': 'Key PG Entrance Exams: GATE 2027, CAT / XAT / MAT, Karnataka PGCET, CUET-PG, IIT JAM, CEED, CLAT-PG, GRE/IELTS.',
            'paths': unique_masters,
        }

    if stage == 'pg':
        phd_paths = [
            f"Ph.D. in Core {pg_degree.upper()} Specialization — University Tenure-Track Professor & Principal Investigator",
            'Ph.D. in Artificial Intelligence, Computational Modeling & Interdisciplinary Data Science',
            'Industrial R&D Scientist / Research Fellow (ISRO, DRDO, CSIR Labs, BARC, IISc, IITs)',
            'Junior Research Fellow (JRF) → Senior Research Fellow (SRF) via UGC-NET / CSIR-NET',
            'Prime Minister’s Research Fellowship (PMRF) — Direct Doctoral Research at IITs / IISc',
            'Corporate AI / Deep-Tech Research Scientist (Google Research, Microsoft Research, IBM, Bosch)',
            'Quantitative Policy Researcher & Economist (RBI, NITI Aayog, World Bank, Think Tanks)',
            'Postdoctoral Research Fellow (International Universities in US, UK, Germany, Singapore)',
            'Clinical Trials Director / Principal Biotech & Pharmaceutical Scientist',
            'Intellectual Property (IP) Patent Examiner & Deep-Tech Innovation Consultant',
        ]
        return {
            'title': 'Ph.D., Doctoral Fellowship & R&D Career Roadmap (After Master’s)',
            'summary': f"Academic trajectory analyzed: 12th ({stream_12th.upper()}) → UG ({ug_degree.upper()}) → Master's ({pg_degree.upper()}) with focus on {', '.join(selected_labels)}.",
            'badge_label': f"Master's: {pg_degree.upper()} | Target: Ph.D. & R&D",
            'exams': 'Doctoral Eligibility & Funding Routes: UGC-NET JRF, CSIR-NET JRF, GATE Ph.D. Admission, PMRF, ICSSR Fellowships.',
            'paths': phd_paths,
        }

    job_roles_map = {
        'tech': [
            'Software Development Engineer (SDE — Backend / Full Stack)',
            'Machine Learning & Generative AI Engineer',
            'Data Analyst / Business Intelligence (BI) Developer',
            'Cloud Solutions & DevOps Engineer (AWS / Azure / Kubernetes)',
            'Cybersecurity Analyst & SOC Threat Hunter',
            'QA Automation & SDET Engineer',
            'Database Administrator & Data Engineer',
            'Technical Product Manager / Associate Product Manager (APM)',
            'UI/UX Frontend Engineer (React / Next.js / TypeScript)',
            'Solutions Architect & Enterprise Pre-Sales Consultant',
            'Mobile App Developer (Android / iOS / Flutter)',
            'ERP / SAP / Salesforce Functional & Technical Consultant',
        ],
        'core': [
            'Graduate Engineer Trainee (GET — Mechanical / Electrical / Civil)',
            'CAD / CAE Design & Simulation Engineer',
            'EV Powertrain & Battery Testing Engineer',
            'Automation, PLC & SCADA Controls Engineer',
            'Quality Assurance & Six Sigma Manufacturing Engineer',
            'Site Execution & Structural Project Engineer',
            'Supply Chain, Procurement & Logistics Analyst',
            'Embedded Firmware & Hardware Validation Engineer',
            'Renewable Energy & Solar Plant Operations Engineer',
            'Safety, Health & Environmental (HSE) Compliance Officer',
            'Maintenance & Reliability Engineer (PSUs / Private Plants)',
            'Technical Sales & Industrial Application Engineer',
        ],
        'finance': [
            'Financial Analyst & FP&A Associate',
            'Investment Banking & Equity Research Analyst',
            'Statutory / Internal Auditor & Tax Associate',
            'Credit Risk & Underwriting Analyst (Banks / NBFCs)',
            'FinTech Product & Payment Operations Specialist',
            'Corporate Treasury & Cash Management Analyst',
            'Wealth & Portfolio Management Advisor',
            'Actuarial & Insurance Pricing Analyst',
            'KYC / AML Financial Crime & Compliance Analyst',
            'Accounts Payable / Receivable & ERP Finance Controller',
            'Management Consultant (Strategy & Deal Advisory)',
            'Probationary Officer / Specialist Officer (IBPS / SBI)',
        ],
        'business': [
            'Management Trainee / Business Operations Associate',
            'Digital Marketing & Performance Growth Manager',
            'Business Development & Enterprise Sales Executive',
            'Product Marketing & Brand Associate',
            'HR Generalist & Talent Acquisition Specialist',
            'E-Commerce Category & Marketplace Manager',
            'Customer Success & Key Account Manager',
            'Market Research & Consumer Insights Analyst',
            'Operations & Logistics Coordinator',
            'Startup Founder’s Office / Chief of Staff Associate',
            'Public Relations & Corporate Communications Executive',
            'Hospitality & Aviation Guest Experience Manager',
        ],
        'medical': [
            'Clinical Research Associate (CRA) & Trial Coordinator',
            'Pharmacovigilance & Drug Safety Associate',
            'Medical Coder & Healthcare Revenue Cycle Analyst',
            'Hospital Operations & Quality Assurance Executive',
            'Biotech R&D Lab Associate & Quality Control Analyst',
            'Regulatory Affairs Specialist (Pharma & Medical Devices)',
            'Clinical Nutritionist & Wellness Consultant',
            'Medical Scientific Writer & Healthcare Content Specialist',
            'Diagnostic Lab Technologist & Pathology Coordinator',
            'Healthcare IT & Electronic Health Record (EHR) Analyst',
        ],
        'design': [
            'UI/UX Product Designer (Figma / Design Systems)',
            'Visual & Brand Identity Graphic Designer',
            '3D Motion Graphics & Video Post-Production Artist',
            'Junior Architect / Interior Spatial Designer',
            'Industrial & Packaging Product Designer',
            'Content Strategist, Copywriter & Social Media Lead',
            'Multimedia Journalist & Digital News Producer',
            'Game UI & Level Designer',
            'Instructional Designer (EdTech Curriculum & Media)',
            'Art Director & Creative Campaign Associate',
        ],
        'law_govt': [
            'Corporate Legal Associate (Contracts, M&A, Compliance)',
            'Intellectual Property (IPR) & Patent Associate',
            'Litigation Advocate (District / High Court Practice)',
            'Public Policy & Legislative Research Fellow',
            'Legal Process Outsourcing (LPO) & Contract Analyst',
            'Government Gazetted / Non-Gazetted Officer (UPSC / KPSC / SSC)',
            'CSR & Social Development Program Officer',
            'Compliance & Regulatory Risk Officer (Banking / Tech)',
            'Arbitration & Mediation Case Associate',
            'Cyber Law & Data Privacy (DPDP Act) Consultant',
        ],
        'research': [
            'Research Associate / Project Fellow (IISc / IITs / CSIR)',
            'Academic Faculty / Lecturer / Subject Matter Expert (SME)',
            'Data & Quantitative Survey Researcher',
            'Environmental & Sustainability ESG Analyst',
            'Behavioral & Organizational Psychology Consultant',
            'Scientific & Technical Editor / Grant Writer',
            'Curriculum Developer & Pedagogy Specialist',
            'Economic & Social Policy Research Analyst',
            'Lab Quality Control & Analytical Chemist',
            'Archivist, Heritage & Cultural Research Specialist',
        ],
    }

    roles = list(job_roles_map.get(primary, job_roles_map['tech']))
    for extra in interests[1:]:
        if extra in job_roles_map:
            for r in job_roles_map[extra][:4]:
                if r not in roles:
                    roles.append(r)

    return {
        'title': 'Matched Job Roles & Industry Career Tracks',
        'summary': f"Tailored for your qualification ({ug_degree.upper()}) and interests in {', '.join(selected_labels)}.",
        'badge_label': f"Qualification: {ug_degree.upper()} | Target: Job Roles",
        'exams': 'Recommended Action: Build 2–3 domain projects, tailor your resume keywords to these titles, and track Government/PSU openings on the Exam Notifications page.',
        'paths': roles[:15],
    }


# --- ROUTES ---
@app.route('/')
def welcome():
    return render_template('welcome.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        if username:
            session['user'] = username
            return redirect(url_for('dashboard'))
    return render_template('login.html')


@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html', username=session.get('user'))


@app.route('/exams')
def exams():
    cleanup_expired_exams()
    all_exams = Exam.query.all()
    return render_template('exams.html', exams=all_exams)


@app.route('/sync-now')
def sync_now():
    threading.Thread(target=safe_run_exam_sync, daemon=True).start()
    return redirect(url_for('exams'))


@app.route('/scholarships')
def scholarships():
    cleanup_expired_scholarships()
    all_scholarships = Scholarship.query.all()
    return render_template('scholarships.html', scholarships=all_scholarships)


@app.route('/sync-scholarships')
def sync_scholarships():
    threading.Thread(target=safe_run_scholarship_sync, daemon=True).start()
    return redirect(url_for('scholarships'))


@app.route('/courses')
def courses():
    return render_template('courses.html')


@app.route('/placements')
def placements():
    return render_template('placements.html')


@app.route('/guidance', methods=['GET', 'POST'])
def guidance():
    recommendation = None
    selected_stage = ''

    if request.method == 'POST':
        selected_stage = request.form.get('stage', '10th')
        stream_12th = request.form.get('stream_12th', '12thpcm')
        ug_degree = request.form.get('ug_degree', 'btech')
        pg_degree = request.form.get('pg_degree', 'mtech')
        interests = request.form.getlist('interests')

        recommendation = generate_career_recommendations(
            stage=selected_stage,
            stream_12th=stream_12th,
            ug_degree=ug_degree,
            pg_degree=pg_degree,
            interests=interests,
        )

    return render_template(
        'guidance.html',
        recommendation=recommendation,
        selected_stage=selected_stage,
    )


@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('welcome'))


# --- AUTOMATED BACKGROUND SCHEDULER ---
scheduler = BackgroundScheduler()
scheduler.add_job(func=lambda: run_all_scrapers(app), trigger="interval", hours=12)
scheduler.add_job(func=lambda: run_scholarship_scrapers(app), trigger="interval", hours=12)
scheduler.start()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)