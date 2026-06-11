from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
import os
from datetime import datetime
import json
import webbrowser
import threading

app = Flask(__name__)

# --- CONFIGURATION (Cleaned) ---
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///parents.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['UPLOAD_FOLDER'] = 'uploads/parents'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

db = SQLAlchemy(app)

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# ========== MODELS ==========
# (Keep all your existing class definitions for Plan, Training, Parent, etc. here)
# Ensure your class definitions remain exactly as you wrote them.

# ========== CALCULATIONS & HELPERS ==========
def calculate_score(answers_dict):
    total_score = 0
    for i, question in enumerate(QUESTIONS):
        for opt_idx, option in enumerate(question['options']):
            answer_key = f'q{i+1}_opt{opt_idx}'
            if answer_key in answers_dict and answers_dict[answer_key] == '1':
                if option.get('correct') == 1:
                    total_score += 1
    return total_score

def calculate_risk_level(score, total_possible=48):
    percentage = (score / total_possible) * 100
    if percentage >= 80: return 'Low Risk (ហានិភ័យទាប)'
    elif percentage >= 60: return 'Medium Risk (ហានិភ័យមធ្យម)'
    elif percentage >= 40: return 'High Risk (ហានិភ័យខ្ពស់)'
    else: return 'Very High Risk (ហានិភ័យខ្ពស់បំផុត)'
def init_plans():
    plans_data = [
        {'name': 'KMW Plan', 'code': 'PLAN_KMW', 'description': 'Khmer Mother and Women Organization Plan for Positive Parenting Training'},
        {'name': 'UNICEF Plan', 'code': 'PLAN_UNICEF', 'description': 'UNICEF Supported Parenting Education Program'},
        {'name': 'World Vision Plan', 'code': 'PLAN_WV', 'description': 'World Vision Family Strengthening Program'},
    ]
    
    for plan_data in plans_data:
        existing = Plan.query.filter_by(code=plan_data['code']).first()
        if not existing:
            plan = Plan(
                name=plan_data['name'],
                code=plan_data['code'],
                description=plan_data['description'],
                is_active=True,
                start_date=datetime.utcnow()
            )
            db.session.add(plan)
    db.session.commit()
    
    # Create default trainings for each plan
    for plan in Plan.query.all():
        level1 = Training.query.filter_by(plan_id=plan.id, level=1).first()
        if not level1:
            training1 = Training(
                plan_id=plan.id,
                name=f"{plan.name} - Level 1: Positive Parenting Basics",
                level=1,
                description="វគ្គបណ្តុះបណ្តាលកម្រិតទី១: មូលដ្ឋានគ្រឹះនៃការចិញ្ចឹមកូនបែបវិជ្ជមាន",
                total_sessions=12
            )
            db.session.add(training1)
        
        level2 = Training.query.filter_by(plan_id=plan.id, level=2).first()
        if not level2:
            training2 = Training(
                plan_id=plan.id,
                name=f"{plan.name} - Level 2: Advanced Positive Parenting",
                level=2,
                description="វគ្គបណ្តុះបណ្តាលកម្រិតទី២: ការអនុវត្តកម្រិតខ្ពស់",
                total_sessions=12
            )
            db.session.add(training2)
    db.session.commit()
# ========== MODELS ==========

class Plan(db.Model):
    __tablename__ = 'plan'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    description = db.Column(db.Text)
    start_date = db.Column(db.DateTime, default=datetime.utcnow)
    end_date = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Training(db.Model):
    __tablename__ = 'training'
    id = db.Column(db.Integer, primary_key=True)
    plan_id = db.Column(db.Integer, db.ForeignKey('plan.id'), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    level = db.Column(db.Integer, default=1)
    description = db.Column(db.Text)
    total_sessions = db.Column(db.Integer, default=12)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Parent(db.Model):
    __tablename__ = 'parent'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    gender = db.Column(db.String(10))
    age = db.Column(db.Integer)
    role = db.Column(db.String(50))
    village = db.Column(db.String(100))
    commune = db.Column(db.String(100))
    district = db.Column(db.String(100))
    province = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    year_joined = db.Column(db.String(10))
    plan_id = db.Column(db.Integer, db.ForeignKey('plan.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # NEW: Link back to the plan easily
    plan = db.relationship('Plan', backref='parents')

class ParentFile(db.Model):
    __tablename__ = 'parent_file'
    id = db.Column(db.Integer, primary_key=True)
    parent_id = db.Column(db.Integer, db.ForeignKey('parent.id'), nullable=False)
    file_name = db.Column(db.String(255))
    file_path = db.Column(db.String(500))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

class ParentTraining(db.Model):
    __tablename__ = 'parent_training'
    id = db.Column(db.Integer, primary_key=True)
    parent_id = db.Column(db.Integer, db.ForeignKey('parent.id'), nullable=False)
    training_id = db.Column(db.Integer, db.ForeignKey('training.id'), nullable=False)
    plan_id = db.Column(db.Integer, db.ForeignKey('plan.id'), nullable=False)
    
    parent = db.relationship('Parent', backref='training_records')
    training = db.relationship('Training', backref='enrollments')
    plan = db.relationship('Plan', backref='training_enrollments')

    enrolled_date = db.Column(db.DateTime, default=datetime.utcnow)
    completed_date = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='enrolled')
    sessions_attended = db.Column(db.Integer, default=0)
    total_sessions = db.Column(db.Integer, default=12)
    
    pre_test_score = db.Column(db.Integer)
    pre_test_risk = db.Column(db.String(50))
    pre_test_date = db.Column(db.DateTime)
    
    post_test_score = db.Column(db.Integer)
    post_test_risk = db.Column(db.String(50))
    post_test_date = db.Column(db.DateTime)
    
    summary_test_score = db.Column(db.Integer)
    summary_test_date = db.Column(db.DateTime)
    
    certificate_issued = db.Column(db.Boolean, default=False)
    certificate_date = db.Column(db.DateTime)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Attendance(db.Model):
    __tablename__ = 'attendance'
    id = db.Column(db.Integer, primary_key=True)
    parent_training_id = db.Column(db.Integer, db.ForeignKey('parent_training.id'), nullable=False)
    session_number = db.Column(db.Integer)
    session_date = db.Column(db.DateTime)
    session_topic = db.Column(db.String(200))
    
    status = db.Column(db.String(20), default='present') 
    
    shared_info_total = db.Column(db.Integer, default=0)
    shared_info_female = db.Column(db.Integer, default=0)
    shared_info_male = db.Column(db.Integer, default=0)
    
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Child(db.Model):
    __tablename__ = 'child'
    id = db.Column(db.Integer, primary_key=True)
    parent_id = db.Column(db.Integer, db.ForeignKey('parent.id'), nullable=False)
    
    age_0_5_no_dis_total = db.Column(db.Integer, default=0)
    age_0_5_no_dis_female = db.Column(db.Integer, default=0)
    age_0_5_no_dis_male = db.Column(db.Integer, default=0)
    age_0_5_w_dis_total = db.Column(db.Integer, default=0)
    age_0_5_w_dis_female = db.Column(db.Integer, default=0)
    age_0_5_w_dis_male = db.Column(db.Integer, default=0)
    
    age_6_12_no_dis_total = db.Column(db.Integer, default=0)
    age_6_12_no_dis_female = db.Column(db.Integer, default=0)
    age_6_12_no_dis_male = db.Column(db.Integer, default=0)
    age_6_12_w_dis_total = db.Column(db.Integer, default=0)
    age_6_12_w_dis_female = db.Column(db.Integer, default=0)
    age_6_12_w_dis_male = db.Column(db.Integer, default=0)
    
    age_13_18_no_dis_total = db.Column(db.Integer, default=0)
    age_13_18_no_dis_female = db.Column(db.Integer, default=0)
    age_13_18_no_dis_male = db.Column(db.Integer, default=0)
    age_13_18_w_dis_total = db.Column(db.Integer, default=0)
    age_13_18_w_dis_female = db.Column(db.Integer, default=0)
    age_13_18_w_dis_male = db.Column(db.Integer, default=0)
    
    rel_0_5_no_dis_total = db.Column(db.Integer, default=0)
    rel_0_5_no_dis_female = db.Column(db.Integer, default=0)
    rel_0_5_no_dis_male = db.Column(db.Integer, default=0)
    rel_0_5_w_dis_total = db.Column(db.Integer, default=0)
    rel_0_5_w_dis_female = db.Column(db.Integer, default=0)
    rel_0_5_w_dis_male = db.Column(db.Integer, default=0)
    
    rel_6_12_no_dis_total = db.Column(db.Integer, default=0)
    rel_6_12_no_dis_female = db.Column(db.Integer, default=0)
    rel_6_12_no_dis_male = db.Column(db.Integer, default=0)
    rel_6_12_w_dis_total = db.Column(db.Integer, default=0)
    rel_6_12_w_dis_female = db.Column(db.Integer, default=0)
    rel_6_12_w_dis_male = db.Column(db.Integer, default=0)
    
    rel_13_18_no_dis_total = db.Column(db.Integer, default=0)
    rel_13_18_no_dis_female = db.Column(db.Integer, default=0)
    rel_13_18_no_dis_male = db.Column(db.Integer, default=0)
    rel_13_18_w_dis_total = db.Column(db.Integer, default=0)
    rel_13_18_w_dis_female = db.Column(db.Integer, default=0)
    rel_13_18_w_dis_male = db.Column(db.Integer, default=0)
    
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class PreTest(db.Model):
    __tablename__ = 'pre_test'
    id = db.Column(db.Integer, primary_key=True)
    parent_id = db.Column(db.Integer, db.ForeignKey('parent.id'), nullable=False)
    score = db.Column(db.Integer)
    total_questions = db.Column(db.Integer, default=16)
    answers = db.Column(db.Text)
    risk_level = db.Column(db.String(50))
    completed_at = db.Column(db.DateTime, default=datetime.utcnow)

class PostTest(db.Model):
    __tablename__ = 'post_test'
    id = db.Column(db.Integer, primary_key=True)
    parent_id = db.Column(db.Integer, db.ForeignKey('parent.id'), nullable=False)
    score = db.Column(db.Integer)
    total_questions = db.Column(db.Integer, default=16)
    answers = db.Column(db.Text)
    risk_level = db.Column(db.String(50))
    completed_at = db.Column(db.DateTime, default=datetime.utcnow)

class SummaryTest(db.Model):
    __tablename__ = 'summary_test'
    id = db.Column(db.Integer, primary_key=True)
    parent_id = db.Column(db.Integer, db.ForeignKey('parent.id'), nullable=False)
    score = db.Column(db.Integer)
    total_questions = db.Column(db.Integer, default=16)
    answers = db.Column(db.Text)
    completed_at = db.Column(db.DateTime, default=datetime.utcnow)

# ========== 16 TEST QUESTIONS WITH FULL BILINGUAL CONTENT ==========
QUESTIONS = [
    {
        'id': 1,
        'kh_text': 'តើកាតព្វកិច្ចរបស់ឪពុកម្តាយ ក្នុងការការពារកុមារមានអ្វីខ្លះ?',
        'en_text': 'What are parental duties in child protection?',
        'options': [
            {'text': 'ក) ធានាសុវត្ថិភាព និងសុខុមាលភាពរបស់កុមារ', 'en_text': 'a) Ensure safety and well-being of the child', 'correct': 1},
            {'text': 'ខ) មិនអើពើការព្រួយបារម្ភរបស់កុមារ', 'en_text': 'b) Ignore the child\'s concerns', 'correct': 0},
            {'text': 'គ) កសាងទំនុកចិត្តជាមួយកុមារ', 'en_text': 'c) Build trust with the child', 'correct': 1},
            {'text': 'ឃ) ជៀសវាងការពិភាក្សាប្រធានបទលំបាកៗជាមួយកុមារ', 'en_text': 'd) Avoid discussing difficult topics', 'correct': 0},
            {'text': 'ង) បង្រៀនកុមារឱ្យទទួលស្គាល់ពីស្ថានភាពដែលមិនមានសុវត្ថិភាព', 'en_text': 'e) Teach the child to recognize unsafe situations', 'correct': 1}
        ]
    },
    {
        'id': 2,
        'kh_text': 'តើសញ្ញាអ្វីខ្លះដែលបង្ហាញថាកុមារត្រូវការការការពារ?',
        'en_text': 'What signs indicate a child needs protection?',
        'options': [
            {'text': 'ក) ការភ័យខ្លាចខ្លាំងពេកចំពោះមនុស្សពេញវ័យមួយចំនួន', 'en_text': 'a) Excessive fear of certain adults', 'correct': 1},
            {'text': 'ខ) កុមារចង់លេងជាមួយកុមារដទៃទៀត', 'en_text': 'b) Wants to play with other children', 'correct': 0},
            {'text': 'គ) របួសរាងកាយដែលមិនអាចពន្យល់បាន', 'en_text': 'c) Unexplained physical injuries', 'correct': 1},
            {'text': 'ឃ) បើកចំហ និងរីករាយចំពោះសកម្មភាពប្រចាំថ្ងៃ', 'en_text': 'd) Open and happy about daily activities', 'correct': 0},
            {'text': 'ង) កុមារគេចចេញពីមិត្តភក្តិ និងក្រុមគ្រួសារ', 'en_text': 'e) Avoids friends and family', 'correct': 1}
        ]
    },
    {
        'id': 3,
        'kh_text': 'តើការអនុវត្តអ្វីខ្លះដែលអាចធ្វើឱ្យប្រសើរសុខុមាលភាពឪពុកម្តាយ?',
        'en_text': 'What practices can improve parental well-being?',
        'options': [
            {'text': 'ក) ចំណាយពេលសម្រាប់ថែរក្សាខ្លួនឯង', 'en_text': 'a) Take time for self-care', 'correct': 1},
            {'text': 'ខ) មិនអើពើនឹងសញ្ញានៃភាពតានតឹង', 'en_text': 'b) Ignore signs of stress', 'correct': 0},
            {'text': 'គ) ការកសាងបណ្ដាញគាំទ្រ', 'en_text': 'c) Build a support network', 'correct': 1},
            {'text': 'ឃ) ជៀសវាងការសម្រាកលំហែកាយផ្ទាល់ខ្លួនផ្សេងៗ', 'en_text': 'd) Avoid personal relaxation', 'correct': 0},
            {'text': 'ង) អនុវត្តបច្ចេកទេសដោះស្រាយភាពតានតឹង', 'en_text': 'e) Practice stress management techniques', 'correct': 1}
        ]
    },
    {
        'id': 4,
        'kh_text': 'តើឪពុកម្តាយអាចធ្វើអ្វីដើម្បីគ្រប់គ្រងភាពតានតឹងឱ្យបានល្អ?',
        'en_text': 'What can parents do to manage stress well?',
        'options': [
            {'text': 'ក) សម្រាកឱ្យបានទៀងទាត់', 'en_text': 'a) Take regular breaks', 'correct': 1},
            {'text': 'ខ) លាក់បាំងអារម្មណ៍ទាំងអស់ពីអ្នកដទៃ', 'en_text': 'b) Hide all feelings from others', 'correct': 0},
            {'text': 'គ) ចូលរួមក្នុងសកម្មភាពរីករាយ', 'en_text': 'c) Participate in enjoyable activities', 'correct': 1},
            {'text': 'ឃ) ការខកចិត្តចេញពីកូន', 'en_text': 'd) Take frustration out on children', 'correct': 0},
            {'text': 'ង) និយាយជាមួយមិត្តភក្តិ ឬក្រុមគ្រួសារសម្រាប់ការគាំទ្រ', 'en_text': 'e) Talk to friends or family for support', 'correct': 1}
        ]
    },
    {
        'id': 5,
        'kh_text': 'តើអ្វីទៅជាវិធីសាស្ត្រដ៏មានប្រសិទ្ធភាពសម្រាប់ប្រៀនប្រដៅកូនបែបវិជ្ជមាន?',
        'en_text': 'What are effective strategies for positive discipline?',
        'options': [
            {'text': 'ក) ពិភាក្សាពីអ្វីដែលខុស ហើយផ្តល់ការណែនាំដល់កុមារ', 'en_text': 'a) Discuss what is wrong and provide guidance', 'correct': 1},
            {'text': 'ខ) ស្រែកគំហក ឬដាក់ទណ្ឌកម្មដោយគ្មានការពន្យល់', 'en_text': 'b) Yell or punish without explanation', 'correct': 0},
            {'text': 'គ) កំណត់ការរំពឹងទុកច្បាស់លាស់ចំពោះអាកប្បកិរិយារបស់កុមារ', 'en_text': 'c) Set clear expectations for behavior', 'correct': 1},
            {'text': 'ឃ) មិនអើពើនឹងអាកប្បកិរិយារបស់កុមារទាំងស្រុង', 'en_text': 'd) Completely ignore the behavior', 'correct': 0},
            {'text': 'ង) ប្រាប់លទ្ធផលដែលអាចកើតមាន (កូនរៀនកូនចេះ)', 'en_text': 'e) Explain potential consequences', 'correct': 1}
        ]
    },
    {
        'id': 6,
        'kh_text': 'តើឪពុកម្តាយអាចផ្តល់ភាពកក់ក្តៅ និងដែនកំណត់សម្រាប់កូនយ៉ាងដូចម្តេច?',
        'en_text': 'How can parents provide warmth and limits for children?',
        'options': [
            {'text': 'ក) បង្ហាញក្ដីស្រឡាញ់ នៅក្នុងដែនកំណត់ច្បាស់លាស់', 'en_text': 'a) Show love within clear boundaries', 'correct': 1},
            {'text': 'ខ) ដាក់ច្បាប់ដែលមិនអាចទស្សន៍ទាយបាន', 'en_text': 'b) Set unpredictable rules', 'correct': 0},
            {'text': 'គ) ត្រូវម៉ឺងម៉ាត់ពីច្បាប់', 'en_text': 'c) Be firm about rules', 'correct': 1},
            {'text': 'ឃ) ជៀសវៀងការបង្ហាញមនោសញ្ចេតនាណាមួយ', 'en_text': 'd) Avoid showing any emotion', 'correct': 0},
            {'text': 'ង) ផ្តល់ការសរសើរចំពោះអាកប្បកិរិយាល្អៗ', 'en_text': 'e) Provide praise for good behavior', 'correct': 1}
        ]
    },
    {
        'id': 7,
        'kh_text': 'តើធាតុផ្សំសំខាន់ៗនៃទំនាក់ទំនងគ្រួសារប្រកបដោយប្រសិទ្ធភាពមានអ្វីខ្លះ?',
        'en_text': 'What are key components of effective family communication?',
        'options': [
            {'text': 'ក) ការសន្ទនាដោយបើកចំហចិត្ត', 'en_text': 'a) Open-minded conversations', 'correct': 1},
            {'text': 'ខ) ជៀសវាងបង្ករជម្លោះគ្រប់ទម្រង់', 'en_text': 'b) Avoid all forms of conflict', 'correct': 0},
            {'text': 'គ) ការស្ដាប់ដោយយកចិត្តទុកដាក់', 'en_text': 'c) Active listening', 'correct': 1},
            {'text': 'ឃ) រក្សាការពិភាក្សាឱ្យតិចបំផុត', 'en_text': 'd) Keep discussions to a minimum', 'correct': 0},
            {'text': 'ង) ការបង្ហាញការយល់ដឹងស៊ីជម្រៅ', 'en_text': 'e) Show deep understanding', 'correct': 1}
        ]
    },
    {
        'id': 8,
        'kh_text': 'តើឪពុកម្តាយអាចប្រាស្រ័យទាក់ទងមានប្រសិទ្ធភាពជាមួយកូនយ៉ាងដូចម្តេច?',
        'en_text': 'How can parents communicate effectively with children?',
        'options': [
            {'text': 'ក) ស្តាប់ដោយគ្មានការវិនិច្ឆ័យ', 'en_text': 'a) Listen without judgment', 'correct': 1},
            {'text': 'ខ) បង្អាក់ជាញឹកញាប់ រាល់ពេលកុមារនិយាយ', 'en_text': 'b) Interrupt frequently when speaking', 'correct': 0},
            {'text': 'គ) សួរសំណួរបើកចំហ (ឆ្លើយបានយូរ)', 'en_text': 'c) Ask open-ended questions', 'correct': 1},
            {'text': 'ឃ) កែតម្រូវរាល់ព័ត៌មានលម្អិតភ្លាមៗ', 'en_text': 'd) Correct every detail immediately', 'correct': 0},
            {'text': 'ង) ឆ្លើយតបទៅនឹងអារម្មណ៍របស់ពួកគេ', 'en_text': 'e) Respond to their feelings', 'correct': 1}
        ]
    },
    {
        'id': 9,
        'kh_text': 'តើអ្វីទៅជាលក្ខណៈពិសេសនៃវិធីចិញ្ចឹមកូនបែបមានការអនុញ្ញាត (Authoritative)?',
        'en_text': 'What are characteristics of authoritative parenting?',
        'options': [
            {'text': 'ក) ភាពកក់ក្តៅខ្ពស់ និងការរំពឹងទុកខ្ពស់', 'en_text': 'a) High warmth and high expectations', 'correct': 1},
            {'text': 'ខ) អនុញ្ញាតឱ្យកុមារធ្វើការសម្រេចចិត្តទាំងអស់', 'en_text': 'b) Allow children to make all decisions', 'correct': 0},
            {'text': 'គ) ការលើកទឹកចិត្តឯករាជ្យ', 'en_text': 'c) Encourage independence', 'correct': 1},
            {'text': 'ឃ) ការប្រើវិធីសាស្ត្រគ្រប់គ្រងយ៉ាងតឹងរ៉ឹង', 'en_text': 'd) Use strict control methods', 'correct': 0},
            {'text': 'ង) ផ្តល់ការណែនាំនៅពេលចាំបាច់', 'en_text': 'e) Provide guidance when necessary', 'correct': 1}
        ]
    },
    {
        'id': 10,
        'kh_text': 'តើអ្វីទៅជាអត្ថប្រយោជន៍នៃការចិញ្ចឹមកូនបែបមានការអនុញ្ញាត?',
        'en_text': 'What are the benefits of authoritative parenting?',
        'options': [
            {'text': 'ក) លើកកម្ពស់ឯករាជ្យភាព (មិនពឹងផ្អែក)', 'en_text': 'a) Promote independence', 'correct': 1},
            {'text': 'ខ) ធ្វើឱ្យមានការភ័យខ្លាចនៃអំណាចគ្រប់គ្រង', 'en_text': 'b) Create fear of authority', 'correct': 0},
            {'text': 'គ) កសាងទំនុកចិត្តលើខ្លួនឯង', 'en_text': 'c) Build self-confidence', 'correct': 1},
            {'text': 'ឃ) នាំឱ្យកុមារមានភាពច្របូកច្របល់', 'en_text': 'd) Lead to confusion in children', 'correct': 0},
            {'text': 'ង) លើកទឹកចិត្តឱ្យមានការទទួលខុសត្រូវ', 'en_text': 'e) Encourage responsibility', 'correct': 1}
        ]
    },
    {
        'id': 11,
        'kh_text': 'តើអ្វីទៅជាលក្ខណៈនៃការចិញ្ចឹមកូនបែបអនុញ្ញាតឱ្យធ្វើតាមចិត្ត (Permissive)?',
        'en_text': 'What are characteristics of permissive parenting?',
        'options': [
            {'text': 'ក) អនុញ្ញាតឱ្យកុមារកំណត់ដែនកំណត់ផ្ទាល់ខ្លួនរបស់ពួកគេភាគច្រើន', 'en_text': 'a) Allow children to set their own limits', 'correct': 1},
            {'text': 'ខ) ការកំណត់ដែនកំណត់ដែលមិនប្រែប្រួល', 'en_text': 'b) Set inflexible limits', 'correct': 0},
            {'text': 'គ) កម្រអនុវត្តច្បាប់', 'en_text': 'c) Rarely enforce rules', 'correct': 1},
            {'text': 'ឃ) មិនអើពើនឹងតម្រូវការរបស់កុមារ', 'en_text': 'd) Ignore the child\'s needs', 'correct': 0},
            {'text': 'ង) ផ្តល់ការគាំទ្រដោយគ្មានការណែនាំ', 'en_text': 'e) Provide support without guidance', 'correct': 1}
        ]
    },
    {
        'id': 12,
        'kh_text': 'តើឪពុកម្តាយមានទំនួលខុសត្រូវអ្វីខ្លះ ក្នុងការចិញ្ចឹមកូន?',
        'en_text': 'What are parental responsibilities in raising children?',
        'options': [
            {'text': 'ក) ផ្តល់ការណែនាំ និងការគាំទ្រ', 'en_text': 'a) Provide guidance and support', 'correct': 1},
            {'text': 'ខ) អនុញ្ញាតឱ្យមានឯករាជ្យពេញលេញ', 'en_text': 'b) Allow complete independence', 'correct': 0},
            {'text': 'គ) បង្រៀនជំនាញជីវិត', 'en_text': 'c) Teach life skills', 'correct': 1},
            {'text': 'ឃ) មិនអើពើនឹងអាកប្បកិរិយាមិនសមរម្យ', 'en_text': 'd) Ignore inappropriate behavior', 'correct': 0},
            {'text': 'ង) លើកទឹកចិត្តឱ្យមានអាកប្បកិរិយាល្អ', 'en_text': 'e) Encourage good behavior', 'correct': 1}
        ]
    },
    {
        'id': 13,
        'kh_text': 'តើកុមារមានតួនាទីអ្វីខ្លះនៅក្នុងគ្រួសារ?',
        'en_text': 'What roles do children have in the family?',
        'options': [
            {'text': 'ក) ចូលរួមចំណែកដល់ជីវិតគ្រួសារ', 'en_text': 'a) Contribute to family life', 'correct': 1},
            {'text': 'ខ) ដោះស្រាយរាល់ការសម្រេចចិត្តតែម្នាក់ឯង', 'en_text': 'b) Handle all decisions alone', 'correct': 0},
            {'text': 'គ) ទទួលភារកិច្ចសមស្របតាមអាយុរបស់កុមារ', 'en_text': 'c) Take on age-appropriate tasks', 'correct': 1},
            {'text': 'ឃ) ស្តាប់បង្គាប់ដោយគ្មានសំណួរអ្វីទាំងអស់', 'en_text': 'd) Obey without any questions', 'correct': 0},
            {'text': 'ង) កសាងទំនួលខុសត្រូវរបស់ខ្លួនបន្តិចម្តងៗ', 'en_text': 'e) Gradually build their own responsibilities', 'correct': 1}
        ]
    },
    {
        'id': 14,
        'kh_text': 'តើអ្វីជាគោលដៅចម្បងនៃការចិញ្ចឹមកូនដោយវិជ្ជមាន?',
        'en_text': 'What are the main goals of positive parenting?',
        'options': [
            {'text': 'ក) លើកទឹកចិត្តឱ្យមានស្វ័យភាពជាមួយកុមារ', 'en_text': 'a) Encourage autonomy', 'correct': 1},
            {'text': 'ខ) ផ្តោតលើតែការស្តាប់បង្គាប់របស់ពួកគេ', 'en_text': 'b) Focus only on obedience', 'correct': 0},
            {'text': 'គ) អភិវឌ្ឍទំនួលខុសត្រូវ', 'en_text': 'c) Develop responsibility', 'correct': 1},
            {'text': 'ឃ) គ្រប់គ្រងរាល់សកម្មភាពរបស់ពួកគេ', 'en_text': 'd) Control all their activities', 'correct': 0},
            {'text': 'ង) កសាងទំនុកចិត្តលើខ្លួនឯង និងសុខុមាលភាព', 'en_text': 'e) Build self-confidence and well-being', 'correct': 1}
        ]
    },
    {
        'id': 15,
        'kh_text': 'តើការប្រាស្រ័យទាក់ទងគ្រួសារមានឥទ្ធិពលយ៉ាងណាលើការវិវឌ្ឍន៍ផ្លូវចិត្តរបស់កុមារ?',
        'en_text': 'How does family communication affect a child\'s psychological development?',
        'options': [
            {'text': 'ក) ជួយពួកគេបញ្ចេញអារម្មណ៍បានពេញលេញ', 'en_text': 'a) Helps them express feelings fully', 'correct': 1},
            {'text': 'ខ) ធ្វើឱ្យមានភាពតានតឹង បើអនុវត្តញឹកញាប់ពេក', 'en_text': 'b) Causes stress if done too often', 'correct': 0},
            {'text': 'គ) បង្កើតឱ្យមានការយល់ដឹងដោយខ្លួនឯងកាន់តែច្បាស់', 'en_text': 'c) Creates clearer self-awareness', 'correct': 1},
            {'text': 'ឃ) បង្រៀនពួកគេឱ្យលាក់អារម្មណ៍ខ្លួនឯង', 'en_text': 'd) Teaches them to hide their feelings', 'correct': 0},
            {'text': 'ង) បង្កើតអារម្មណ៍សុវត្ថិភាព', 'en_text': 'e) Creates a sense of security', 'correct': 1}
        ]
    },
    {
        'id': 16,
        'kh_text': 'តើការយល់ដឹងពីអារម្មណ៍ និងការគិតរបស់កុមារមានប្រយោជន៍អ្វីខ្លះ?',
        'en_text': 'What are the benefits of understanding a child\'s emotions and thoughts?',
        'options': [
            {'text': 'ក) កសាងទំនុកចិត្តកុមារ', 'en_text': 'a) Builds child\'s confidence', 'correct': 1},
            {'text': 'ខ) ធ្វើឱ្យមានការគ្រប់គ្រងលើអាកប្បកិរិយាយ៉ាងតឹងរ៉ឹង', 'en_text': 'b) Leads to strict behavior control', 'correct': 0},
            {'text': 'គ) លើកទឹកចិត្តឱ្យមានការបើកចំហគ្រប់បញ្ហា', 'en_text': 'c) Encourages openness about all issues', 'correct': 1},
            {'text': 'ឃ) ធានាឱ្យមានការស្ដាប់បង្គាប់គ្មានការពិភាក្សា', 'en_text': 'd) Ensures unquestioning obedience', 'correct': 0},
            {'text': 'ង) ជំរុញការលូតលាស់ផ្លូវចិត្តដែលមានសុខភាពល្អ', 'en_text': 'e) Promotes healthy mental growth', 'correct': 1}
        ]
    }
]


# ========== ROUTES ==========

@app.route("/")
def home():
    plans = Plan.query.all()
    plan_data = []
    
    # Generate statistics per plan dynamically
    for p in plans:
        count = Parent.query.filter_by(plan_id=p.id).count()
        plan_data.append({'plan': p, 'count': count})

    return render_template(
        "home.html",
        total_parents=Parent.query.count(),
        male_count=Parent.query.filter_by(gender='Male').count() or Parent.query.filter_by(gender='ប្រុស').count(),
        female_count=Parent.query.filter_by(gender='Female').count() or Parent.query.filter_by(gender='ស្រី').count(),
        total_plans=Plan.query.count(),
        plan_data=plan_data,
        current_date=datetime.now().strftime("%d %B %Y")
    )

# NEW: The core "File Menu" for a specific plan
@app.route('/plan/<int:plan_id>')
def plan_dashboard(plan_id):
    plan = Plan.query.get_or_404(plan_id)
    parent_count = Parent.query.filter_by(plan_id=plan_id).count()
    return render_template('plan_dashboard.html', plan=plan, parent_count=parent_count)

# UPDATED: Allows filtering by plan
@app.route('/parents')
def parents_list():
    plan_id = request.args.get('plan_id', type=int)
    if plan_id:
        parents = Parent.query.filter_by(plan_id=plan_id).all()
        current_plan = Plan.query.get(plan_id)
    else:
        parents = Parent.query.all()
        current_plan = None
    return render_template('parents_list.html', parents=parents, current_plan=current_plan)

@app.route('/plans')
def plans_list():
    plans = Plan.query.all()
    return render_template('plans.html', plans=plans)

@app.route('/add_plan', methods=['GET', 'POST'])
def add_plan():
    if request.method == 'POST':
        plan = Plan(
            name=request.form['name'],
            code=request.form['code'],
            description=request.form.get('description', ''),
            is_active=True,
            start_date=datetime.strptime(request.form['start_date'], '%Y-%m-%d') if request.form.get('start_date') else datetime.utcnow()
        )
        db.session.add(plan)
        db.session.commit()
        flash(f'បានបន្ថែមផែនការ {plan.name} ដោយជោគជ័យ!', 'success')
        return redirect(url_for('plans_list'))
    
    return render_template('add_plan.html')

# UPDATED: Handles passing a specific plan into the dropdown automatically
@app.route('/add_parent', defaults={'target_plan_id': None}, methods=['GET', 'POST'])
@app.route('/add_parent/<int:target_plan_id>', methods=['GET', 'POST'])
def add_parent(target_plan_id):
    plans = Plan.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        plan_id = int(request.form.get('plan_id')) if request.form.get('plan_id') else None
        parent = Parent(
            name=request.form['name'],
            gender=request.form.get('gender'),
            age=int(request.form['age']) if request.form.get('age') else None,
            role=request.form.get('role'),
            village=request.form.get('village'),
            commune=request.form.get('commune'),
            district=request.form.get('district'),
            province=request.form.get('province'),
            phone=request.form.get('phone'),
            year_joined=request.form.get('year_joined'),
            plan_id=plan_id
        )
        db.session.add(parent)
        db.session.commit()
        
        files = request.files.getlist('files')
        for file in files:
            if file and file.filename:
                filename = secure_filename(file.filename)
                parent_folder = os.path.join(app.config['UPLOAD_FOLDER'], str(parent.id))
                os.makedirs(parent_folder, exist_ok=True)
                file_path = os.path.join(parent_folder, filename)
                file.save(file_path)
                
                parent_file = ParentFile(
                    parent_id=parent.id,
                    file_name=filename,
                    file_path=file_path
                )
                db.session.add(parent_file)
        
        db.session.commit()
        flash(f'បានបន្ថែម {parent.name} ដោយជោគជ័យ!', 'success')
        
        # Smart Redirect: Send them back to the plan dashboard if they added it from there
        if plan_id:
            return redirect(url_for('plan_dashboard', plan_id=plan_id))
        return redirect(url_for('parents_list'))
    
    return render_template('add_parent.html', plans=plans, target_plan_id=target_plan_id)

@app.route('/enroll_parent/<int:parent_id>', methods=['GET', 'POST'])
def enroll_parent(parent_id):
    parent = Parent.query.get_or_404(parent_id)
    plans = Plan.query.filter_by(is_active=True).all()
    trainings = Training.query.all()
    
    if request.method == 'POST':
        plan_id = request.form.get('plan_id')
        training_id = request.form.get('training_id')
        
        existing = ParentTraining.query.filter_by(
            parent_id=parent_id, 
            training_id=training_id
        ).first()
        
        if existing:
            flash('ឪពុកម្តាយនេះបានចុះឈ្មោះក្នុងវគ្គបណ្តុះបណ្តាលនេះរួចហើយ!', 'warning')
        else:
            enrollment = ParentTraining(
                parent_id=parent_id,
                training_id=int(training_id),
                plan_id=int(plan_id),
                status='enrolled',
                total_sessions=12
            )
            db.session.add(enrollment)
            parent.plan_id = int(plan_id)
            db.session.commit()
            flash(f'បានចុះឈ្មោះ {parent.name} ក្នុងវគ្គបណ្តុះបណ្តាលដោយជោគជ័យ!', 'success')
        
        return redirect(url_for('parent_detail', parent_id=parent_id))
    
    return render_template('enroll_parent.html', parent=parent, plans=plans, trainings=trainings)

@app.route('/parent/<int:parent_id>')
def parent_detail(parent_id):
    parent = Parent.query.get_or_404(parent_id)
    enrollments = ParentTraining.query.filter_by(parent_id=parent_id).all()
    return render_template('parent_detail.html', parent=parent, enrollments=enrollments)

@app.route('/children_data/<int:parent_id>', methods=['GET', 'POST'])
def children_data(parent_id):
    parent = Parent.query.get_or_404(parent_id)
    child_data = Child.query.filter_by(parent_id=parent_id).first()
    
    if request.method == 'POST':
        if not child_data:
            child_data = Child(parent_id=parent_id)
            db.session.add(child_data)
        
        fields = [
            'age_0_5_no_dis_total', 'age_0_5_no_dis_female', 'age_0_5_no_dis_male',
            'age_0_5_w_dis_total', 'age_0_5_w_dis_female', 'age_0_5_w_dis_male',
            'age_6_12_no_dis_total', 'age_6_12_no_dis_female', 'age_6_12_no_dis_male',
            'age_6_12_w_dis_total', 'age_6_12_w_dis_female', 'age_6_12_w_dis_male',
            'age_13_18_no_dis_total', 'age_13_18_no_dis_female', 'age_13_18_no_dis_male',
            'age_13_18_w_dis_total', 'age_13_18_w_dis_female', 'age_13_18_w_dis_male',
            'rel_0_5_no_dis_total', 'rel_0_5_no_dis_female', 'rel_0_5_no_dis_male',
            'rel_0_5_w_dis_total', 'rel_0_5_w_dis_female', 'rel_0_5_w_dis_male',
            'rel_6_12_no_dis_total', 'rel_6_12_no_dis_female', 'rel_6_12_no_dis_male',
            'rel_6_12_w_dis_total', 'rel_6_12_w_dis_female', 'rel_6_12_w_dis_male',
            'rel_13_18_no_dis_total', 'rel_13_18_no_dis_female', 'rel_13_18_no_dis_male',
            'rel_13_18_w_dis_total', 'rel_13_18_w_dis_female', 'rel_13_18_w_dis_male'
        ]
        
        for field in fields:
            setattr(child_data, field, int(request.form.get(field, 0)))
        
        child_data.updated_at = datetime.utcnow()
        db.session.commit()
        
        flash('ទិន្នន័យកុមារត្រូវបានរក្សាទុកដោយជោគជ័យ!', 'success')
        return redirect(url_for('parent_detail', parent_id=parent_id))
    
    return render_template('children_data.html', parent=parent, child_data=child_data)

@app.route('/training_progress/<int:enrollment_id>')
def training_progress(enrollment_id):
    enrollment = ParentTraining.query.get_or_404(enrollment_id)
    attendances = Attendance.query.filter_by(parent_training_id=enrollment_id).order_by(Attendance.session_number).all()
    progress_percent = int((enrollment.sessions_attended / enrollment.total_sessions) * 100) if enrollment.total_sessions > 0 else 0
    return render_template('training_progress.html', enrollment=enrollment, attendances=attendances, progress_percent=progress_percent)

@app.route('/add_attendance/<int:enrollment_id>', methods=['GET', 'POST'])
def add_attendance(enrollment_id):
    enrollment = ParentTraining.query.get_or_404(enrollment_id)
    
    if request.method == 'POST':
        attendance = Attendance(
            parent_training_id=enrollment_id,
            session_number=int(request.form['session_number']),
            session_date=datetime.strptime(request.form['session_date'], '%Y-%m-%d'),
            session_topic=request.form.get('session_topic', ''),
            status=request.form['status'],
            shared_info_total=int(request.form.get('shared_info_total', 0)),
            shared_info_female=int(request.form.get('shared_info_female', 0)),
            shared_info_male=int(request.form.get('shared_info_male', 0)),
            notes=request.form.get('notes', '')
        )
        db.session.add(attendance)
        
        if request.form['status'] == 'present':
            enrollment.sessions_attended += 1
        
        if enrollment.sessions_attended >= enrollment.total_sessions:
            enrollment.status = 'completed'
            enrollment.completed_date = datetime.utcnow()
        
        db.session.commit()
        flash('បានកត់ត្រាវត្តមានដោយជោគជ័យ!', 'success')
        return redirect(url_for('training_progress', enrollment_id=enrollment_id))
    
    return render_template('add_attendance.html', enrollment=enrollment)

# UPDATED: Allows filtering parent selection by plan_id
@app.route('/select_parent_pre')
def select_parent_pre():
    plan_id = request.args.get('plan_id', type=int)
    if plan_id:
        parents = Parent.query.filter_by(plan_id=plan_id).all()
        plan = Plan.query.get(plan_id)
    else:
        parents = Parent.query.all()
        plan = None
    return render_template('select_parent.html', parents=parents, test_type='pre_test', title='ជ្រើសរើសមាតាបិតាសម្រាប់ Pre-Test', plan=plan)

@app.route('/select_parent_post')
def select_parent_post():
    plan_id = request.args.get('plan_id', type=int)
    if plan_id:
        parents = Parent.query.filter_by(plan_id=plan_id).all()
        plan = Plan.query.get(plan_id)
    else:
        parents = Parent.query.all()
        plan = None
    return render_template('select_parent.html', parents=parents, test_type='post_test', title='ជ្រើសរើសមាតាបិតាសម្រាប់ Post-Test', plan=plan)

@app.route('/pre_test/<int:parent_id>', methods=['GET', 'POST'])
def pre_test(parent_id):
    parent = Parent.query.get_or_404(parent_id)
    # Check if they already took the test
    existing_test = PreTest.query.filter_by(parent_id=parent_id).first()
    
    if request.method == 'POST':
        answers = {f'q{i+1}_opt{opt_idx}': request.form.get(f'q{i+1}_opt{opt_idx}', '0') for i in range(len(QUESTIONS)) for opt_idx in range(5)}
        score = calculate_score(answers)
        risk_level = calculate_risk_level(score, 48)
        
        if existing_test:
            # Update existing test instead of creating a duplicate
            existing_test.score = score
            existing_test.answers = json.dumps(answers)
            existing_test.risk_level = risk_level
        else:
            # Save new test
            db.session.add(PreTest(parent_id=parent_id, score=score, answers=json.dumps(answers), risk_level=risk_level))
            
        db.session.commit()
        flash(f'បានប្រលងមុនវគ្គ! ពិន្ទុ: {score}/48 - {risk_level}', 'success')
        return redirect(url_for('plan_dashboard', plan_id=parent.plan_id) if parent.plan_id else url_for('home'))
        
    # Send the saved answers to the HTML template so it can check the boxes
    saved_answers = json.loads(existing_test.answers) if existing_test and existing_test.answers else {}
    return render_template('pre_test.html', parent=parent, questions=QUESTIONS, saved_answers=saved_answers)

@app.route('/post_test/<int:parent_id>', methods=['GET', 'POST'])
def post_test(parent_id):
    parent = Parent.query.get_or_404(parent_id)
    existing_test = PostTest.query.filter_by(parent_id=parent_id).first()
    
    if request.method == 'POST':
        answers = {f'q{i+1}_opt{opt_idx}': request.form.get(f'q{i+1}_opt{opt_idx}', '0') for i in range(len(QUESTIONS)) for opt_idx in range(5)}
        score = calculate_score(answers)
        risk_level = calculate_risk_level(score, 48)
        
        if existing_test:
            existing_test.score = score
            existing_test.answers = json.dumps(answers)
            existing_test.risk_level = risk_level
        else:
            db.session.add(PostTest(parent_id=parent_id, score=score, answers=json.dumps(answers), risk_level=risk_level))
            
        db.session.commit()
        flash(f'បានប្រលងក្រោយវគ្គ! ពិន្ទុ: {score}/48 - {risk_level}', 'success')
        return redirect(url_for('plan_dashboard', plan_id=parent.plan_id) if parent.plan_id else url_for('home'))
        
    saved_answers = json.loads(existing_test.answers) if existing_test and existing_test.answers else {}
    return render_template('post_test.html', parent=parent, questions=QUESTIONS, saved_answers=saved_answers)
@app.route('/summary_test/<int:parent_id>', methods=['GET', 'POST'])
def summary_test(parent_id):
    parent = Parent.query.get_or_404(parent_id)
    if request.method == 'POST':
        answers = {}
        for i in range(len(QUESTIONS)):
            for opt_idx in range(5):
                answers[f'q{i+1}_opt{opt_idx}'] = request.form.get(f'q{i+1}_opt{opt_idx}', '0')
        score = calculate_score(answers)
        db.session.add(SummaryTest(parent_id=parent_id, score=score, answers=json.dumps(answers)))
        db.session.commit()
        flash(f'បានប្រលងសង្ខេប! ពិន្ទុ: {score}/48', 'success')
        return redirect(url_for('summary_report', parent_id=parent_id))
    return render_template('summary_test.html', parent=parent, questions=QUESTIONS)

@app.route('/summary_report/<int:parent_id>')
def summary_report(parent_id):
    parent = Parent.query.get_or_404(parent_id)
    # Ensure you are fetching the specific test objects
    pre_test = PreTest.query.filter_by(parent_id=parent.id).first()
    post_test = PostTest.query.filter_by(parent_id=parent.id).first()
    
    # Pass these to your render_template
    return render_template('summary_report.html', parent=parent, pre_test=pre_test, post_test=post_test)
@app.route('/all_summaries')
def all_summaries():
    plan_id = request.args.get('plan_id', type=int)
    if plan_id:
        parents = Parent.query.filter_by(plan_id=plan_id).all()
    else:
        parents = Parent.query.all()
        
    summaries = []
    for parent in parents:
        pre = PreTest.query.filter_by(parent_id=parent.id).first()
        post = PostTest.query.filter_by(parent_id=parent.id).first()
        summary = SummaryTest.query.filter_by(parent_id=parent.id).first()
        summaries.append({
            'parent': parent,
            'pre_score': pre.score if pre else None,
            'post_score': post.score if post else None,
            'summary_score': summary.score if summary else None,
            'pre_risk': pre.risk_level if pre else None,
            'post_risk': post.risk_level if post else None
        })
    return render_template('all_summaries.html', summaries=summaries)
@app.route('/question_analysis')
def question_analysis():
    # Let the user toggle between Pre-Test and Post-Test analysis
    test_type = request.args.get('type', 'pre_test')
    plan_id = request.args.get('plan_id', type=int)

    # Filter by plan if needed
    if plan_id:
        parents = Parent.query.filter_by(plan_id=plan_id).all()
        parent_ids = [p.id for p in parents]
        if test_type == 'pre_test':
            tests = PreTest.query.filter(PreTest.parent_id.in_(parent_ids)).all()
        else:
            tests = PostTest.query.filter(PostTest.parent_id.in_(parent_ids)).all()
    else:
        if test_type == 'pre_test':
            tests = PreTest.query.all()
        else:
            tests = PostTest.query.all()

    total_tests = len(tests)

    # Initialize a dictionary to hold the counts for each option (0=A, 1=B, 2=C, 3=D, 4=E)
    # stats format: { question_index: { option_index: count } }
    stats = {i: {0: 0, 1: 0, 2: 0, 3: 0, 4: 0} for i in range(len(QUESTIONS))}

    # Loop through all tests and count the checked options
    for test in tests:
        if test.answers:
            answers = json.loads(test.answers)
            for i in range(len(QUESTIONS)):
                for opt_idx in range(5):
                    # Check if the specific checkbox was ticked ("1")
                    if answers.get(f'q{i+1}_opt{opt_idx}') == '1':
                        stats[i][opt_idx] += 1

    return render_template('question_analysis.html', 
                           stats=stats, 
                           questions=QUESTIONS, 
                           total_tests=total_tests,
                           test_type=test_type,
                           plan_id=plan_id)
@app.route('/delete_parent/<int:parent_id>')
def delete_parent(parent_id):
    parent = Parent.query.get_or_404(parent_id)
    plan_id = parent.plan_id
    db.session.delete(parent)
    db.session.commit()
    flash(f'បានលុប {parent.name} ដោយជោគជ័យ!', 'info')
    
    if plan_id:
        return redirect(url_for('plan_dashboard', plan_id=plan_id))
    return redirect(url_for('parents_list'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()  # Creates your database tables
        init_plans()     # Initializes your default plans
        print("✓ System ready: http://127.0.0.1:5000")
    
    # Auto-open browser
    try:
        webbrowser.open('http://127.0.0.1:5000')
    except:
        pass
    
    app.run(debug=True, port=5000)