import pandas as pd
import numpy as np

def preprocess_data():
    data = pd.read_excel(r"Internship details.xlsx", sheet_name="Main Sheet", header=2)
    df = data.copy()
    df.columns = [col.strip().lower() for col in df.columns]
    df = df.apply(lambda col: col.map(lambda x: x.lower().strip() if isinstance(x, str) else x))
    df['p.no'] = pd.to_numeric(df['p.no'], errors='coerce').fillna(0).astype(int)
    df['10th percentage'] = pd.to_numeric(df['10th percentage'], errors='coerce')
    df['12th percentage'] = pd.to_numeric(df['12th percentage'], errors='coerce')
    def clean_and_convert_cgpa(value):
        try:
            if pd.isna(value):
                return np.nan
            val = str(value).lower().strip()
            if any(bad in val for bad in ['yet', 'await', 'wait', 'appear', 'under', 'coming']):
                return np.nan
            val = val.replace('%', '')
            for word in ['cgpa', 'sgpa', 'gps', 'gpa', '=', '(', ')', '-', ' ']:
                val = val.replace(word, '')
            if '/' in val:
                parts = val.split('/')
                if len(parts) == 2:
                    num = float(parts[0])
                    denom = float(parts[1])
                    if denom == 0:
                        return np.nan
                    return round((num / denom) * 10, 2)
            num = float(val)
            if num > 10:
                return round(num / 10, 2)
            elif num <= 4:
                return round((num / 4) * 10, 2)
            elif num <= 3:
                return round((num / 3) * 10, 2)
            else:
                return round(num, 2)
        except:
            return np.nan
    df['bachelor percentage'] = df['bachelor percentage'].apply(clean_and_convert_cgpa)
    def clean_shop(value):
        if pd.isna(value):
            return 'Unknown / Not Interested'
        val = str(value).strip().lower()
        mapping = {
            'nova shop': ['j block nova', 'nova shop'],
            'tcf 2': ['new tcf', 'tcf', 'tcf-2', 'tcf 2', 'tcf - 2'],
            'tcf 1': ['tcf -1 cpa', 'tcf - 1 cpa', 'tcf 1', 'tcf -1', 'tcf (launch managment)','tcf shop', 'tcf (old) shop', 'old tcf'],
            'j block q5': ['j block q5', 'j-block q5', 'q5 cmm lab'],
            'weld shop': ['weld shop', 'weld shop control', 'j-block weld shop', 'j block weld shop qality', 'weld shop (j block)'],
            'paint shop': ['paint shop'],
            'purchase': ['purchase', 'trim purchase', 'purchase project management', 'purchase and supply chain'],
            'supply chain': ['supply chain', 'scm', 'supply chain management', 'scm transaxle dispatch'],
            'production': ['productivity service', 'product line', 'operation quality', 'pv-operartions', 'pv architech', 'production'],
            'engine shop': ['engine shop', 'engine plant'],
            'finance': ['finance', 'pl finance'],
            'hr': ['human resource', 'human resourse'],
            'cost engineering': ['cost engineering'],
            'jlr': ['jlr', 'jlr shop', 'jlr operation', 'jlr project'],
            'administration': ['administration'],
            'digitalization': ['digital transformation', 'digitalisation', 'digitalization'],
            'machinery purchase': ['m/c purchase'],
            'mechatronics': ['mechatronics engineering'],
            'cms': ['cms'],
            'psd': ['psd'],
            'nttf': ['nttf'],
            'ttl': ['ttl'],
            'tqm': ['tqm', 'business excellence'],
            'quality': ['customer quality', 'advance quality', 'safety'],
            'skill development': ['skill development'],
            'j block biw': ['biw j block', 'j block biw'],
            'transaxle shop': ['transaxle shop'],
            'technical services': ['technical services', 'ts & me'],
            'maintenance': ['hard shop maintenance', 'harrier maintenance'],
            'electronics': ['electronis repair cell'],
            'unknown': ['not interested', '']
        }
        for clean_name, keywords in mapping.items():
            if val in keywords:
                return clean_name.replace('_', ' ')
        return val.title()
    df['shop'] = df['shop'].apply(clean_shop)
    df['current status'] = df['current status'].replace('complete','completed')
    def clean_field(field):
        if pd.isna(field) or field.strip() in ['', '.']:
            return 'Unknown'
        field = field.strip().lower()
        corrections = {
            'human rescores': 'Human Resource Management',
            'human resources': 'Human Resource Management',
            'human resource management (hrm)': 'Human Resource Management',
            'pgdm': 'PGDM (Post Graduate Diploma in Management)',
            'pm&hrd': 'PM & HRD (Personnel Management and Human Resource Development)',
            'ai and data science': 'Data Science',
            'artificial intelligence and data science': 'Data Science',
            'artificial intelligence & data science': 'Data Science',
            'data science': 'Data Science',
            'artificial intelligence and machine learning': 'Artificial Intelligence',
            'artificial intelligence': 'Artificial Intelligence',
            'computer science and engineering': 'Computer Science & Engineering',
            'computer science': 'Computer Science & Engineering',
            'computer science & engineering': 'Computer Science & Engineering',
            'computer science engineering': 'Computer Science & Engineering',
            'computer science & engineering (cse)': 'Computer Science & Engineering',
            'computer application': 'Computer Applications (MCA)',
            'computer application (mca)': 'Computer Applications (MCA)',
            'information technology': 'Information Technology (IT)',
            'information & technology': 'Information Technology (IT)',
            'information technology (it)': 'Information Technology (IT)',
            'it': 'Information Technology (IT)',
            'e-mobility': 'Automobile Engineering',
            'automobile engineering': 'Automobile Engineering',
            'automotive engineering': 'Automobile Engineering',
            'automobile with spec in electric vehicle': 'Automobile Engineering',
            'business analeptics': 'Business Analytics',
            'business analytics & hr & supply chain management': 'Business Analytics',
            'manufacturing science and engineering': 'Manufacturing Engineering',
            'mechanical sandwich engineering': 'Mechanical Engineering',
            'mechanical and industrial engineering': 'Mechanical Engineering',
            'mechanical engineering': 'Mechanical Engineering',
            'electrical & telecommunication engineering': 'Electronics & Telecommunication Engineering',
            'electronics and telecommunication': 'Electronics & Telecommunication Engineering',
            'electronics and telecommunication engineering': 'Electronics & Telecommunication Engineering',
        }
        return corrections.get(field, field)
    df['bachelor degree type'] = df['bachelor degree type'].apply(clean_field)
    def clean_degree(degree):
        if pd.isna(degree) or degree.strip() in ['', '.']:
            return 'Unknown'
        return degree.strip().title()
    df['bachelor degree type'] = df['bachelor degree type'].apply(clean_degree)
    maindf = df[['p.no', 'requested by', 'full name', 'current status', '10th percentage', '12th percentage', 'bachelor degree type', 'bachelor stream', 'bachelor percentage', 'bachelor college name', 'shop']]
    return maindf