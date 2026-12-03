from app import app
from models import Exam, Scholarship, db

with app.app_context():
    # Clear old data to prevent duplication
    db.session.query(Exam).delete()
    db.session.query(Scholarship).delete()
    
    # 1. Applications Currently Open (Priority Deadlines)
    exam1 = Exam(
        name='KEA FDA, SDA & Group C Posts', 
        deadline='25 Nov 2026', 
        exam_date='Upcoming', 
        category='Engineering', 
        official_link='https://cetonline.karnataka.gov.in/kea/'
    )
    exam2 = Exam(
        name='Karnataka Teacher Recruitment (PST, PE, GPT, AM)', 
        deadline='16 Nov 2026', 
        exam_date='Upcoming', 
        category='Defence', 
        official_link='https://schooleducation.karnataka.gov.in/'
    )
    exam3 = Exam(
        name='SBI Specialist Cadre Officers', 
        deadline='16 Nov 2026', 
        exam_date='Upcoming', 
        category='Engineering', 
        official_link='https://sbi.co.in/web/careers'
    )
    exam4 = Exam(
        name='CWC Recruitment', 
        deadline='15 Nov 2026', 
        exam_date='Upcoming', 
        category='Engineering', 
        official_link='https://cewacor.nic.in/'
    )
    exam5 = Exam(
        name='NIT Non-Faculty Recruitment', 
        deadline='15 Nov 2026', 
        exam_date='Upcoming', 
        category='Engineering', 
        official_link='https://www.nitk.ac.in/'
    )
    
    # 2. Karnataka State Government & Recruitment Exams
    exam6 = Exam(
        name='KPSC KAS (Gazetted Probationers Group A & B)', 
        deadline='Check Portal', 
        exam_date='Upcoming 2026-27', 
        category='Defence', 
        official_link='https://kpsc.kar.nic.in/'
    )
    exam7 = Exam(
        name='Karnataka Police (KSP) - PSI & Constable', 
        deadline='Check Portal', 
        exam_date='Upcoming 2026-27', 
        category='Defence', 
        official_link='https://ksp-recruitment.in/'
    )

    # 3. Undergraduate Entrance Examinations
    exam8 = Exam(
        name='KCET 2027 (Engineering, Agriculture, Pharmacy)', 
        deadline='March 2027', 
        exam_date='April / May 2027', 
        category='Engineering', 
        official_link='https://cetonline.karnataka.gov.in/kea/'
    )
    exam9 = Exam(
        name='COMEDK UGET 2027', 
        deadline='Check Portal', 
        exam_date='2027 Schedule', 
        category='Engineering', 
        official_link='https://www.comedk.org/'
    )
    exam10 = Exam(
        name='JEE Main 2027 (Session 1)', 
        deadline='Nov 22, 2026', 
        exam_date='Jan 20–28, 2027', 
        category='Engineering', 
        official_link='https://jeemain.nta.nic.in/'
    )
    exam11 = Exam(
        name='NEET UG 2027', 
        deadline='Check Portal', 
        exam_date='May 2027', 
        category='Engineering', 
        official_link='https://neet.nta.nic.in/'
    )
    exam12 = Exam(
        name='CLAT / AILET 2027 (National Law Universities)', 
        deadline='Check Portal', 
        exam_date='December 2026 / 2027', 
        category='Design', 
        official_link='https://consortiumofnlus.ac.in/'
    )

    # 4. Postgraduate & Technical Examinations
    exam13 = Exam(
        name='Karnataka PGCET (MBA, MCA, M.Tech)', 
        deadline='Check Portal', 
        exam_date='2027 Schedule', 
        category='Engineering', 
        official_link='https://cetonline.karnataka.gov.in/kea/'
    )
    exam14 = Exam(
        name='GATE 2027 (M.Tech & PSU Recruitment)', 
        deadline='Check Portal', 
        exam_date='February 2027', 
        category='Engineering', 
        official_link='https://gate2027.iitk.ac.in/'
    )
    exam15 = Exam(
        name='UPSC Civil Services 2027', 
        deadline='February 2027', 
        exam_date='May 2027 (Prelims)', 
        category='Defence', 
        official_link='https://upsc.gov.in/'
    )
    exam16 = Exam(
        name='SSC CGL / CHSL / MTS Portal', 
        deadline='Varies by Notification', 
        exam_date='2026-27 Calendar', 
        category='Defence', 
        official_link='https://ssc.gov.in/'
    )

    # Scholarships (NSP, SSP, and Study Abroad)
    sch1 = Scholarship(
        name='National Scholarship Portal (NSP)',
        reward='Central Sector Tuition & Maintenance Support',
        eligibility='Valid OTR & Criteria Compliance',
        deadline='Open for 2026-27',
        official_link='https://scholarships.gov.in/'
    )
    sch2 = Scholarship(
        name='Karnataka State Scholarship Portal (SSP)',
        reward='Fee Reimbursement & State Stipend',
        eligibility='Karnataka Domicile Students',
        deadline='Open for 2026-27',
        official_link='https://ssp.karnataka.gov.in/'
    )
    sch3 = Scholarship(
        name='National Overseas / Study Abroad Scholarship',
        reward='International Tuition & Living Support',
        eligibility='UG/PG Students meeting income & merit cutoffs',
        deadline='Varies by Scheme',
        official_link='https://www.scholarships.gov.in/'
    )
    
    # Commit all entries to database
    db.session.add_all([
        exam1, exam2, exam3, exam4, exam5, exam6, exam7, 
        exam8, exam9, exam10, exam11, exam12, exam13, exam14, 
        exam15, exam16, sch1, sch2, sch3
    ])
    db.session.commit()
    print("Database successfully updated with all Karnataka & National exam and scholarship trackers!")