from flask import Flask, request, jsonify
from flask_cors import CORS
from utils.text_extractor import extract_values
from utils.medical_parser import analyze_values, generate_questions, calculate_risk, calculate_overall_risk, calculate_confidence, get_parameter_group, get_status_ranges
from utils.genai_engine import explain_parameter
from utils.normal_ranges import NORMAL_RANGES
from utils.database import init_db, add_user, verify_user, get_user
import PyPDF2
import io

app = Flask(__name__)
CORS(app)  # Enable CORS for React frontend

# Initialize database
init_db()

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    if verify_user(username, password):
        return jsonify({'success': True, 'message': 'Login successful'})
    else:
        return jsonify({'success': False, 'message': 'Invalid credentials'}), 401

@app.route('/signup', methods=['POST'])
def signup():
    data = request.json
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    if add_user(username, password, email):
        return jsonify({'success': True, 'message': 'Account created'})
    else:
        return jsonify({'success': False, 'message': 'Username exists'}), 400

@app.route('/analyze', methods=['POST'])
def analyze():
    data = request.json
    report_text = data.get('report_text')
    language = data.get('language', 'English')

    if not report_text:
        return jsonify({'success': False, 'message': 'No report text provided'}), 400

    extracted = extract_values(report_text)
    if not extracted:
        return jsonify({'success': False, 'message': 'No parameters found'}), 400

    results = []
    for param, value in extracted:
        if param in NORMAL_RANGES:
            status = analyze_values(float(value), NORMAL_RANGES[param][0], NORMAL_RANGES[param][1], param)
            risk = calculate_risk(float(value), NORMAL_RANGES[param][0], NORMAL_RANGES[param][1])
            confidence = calculate_confidence(param, float(value), NORMAL_RANGES[param][0], NORMAL_RANGES[param][1])
            group = get_parameter_group(param)
            explanation = explain_parameter(param, float(value), status, NORMAL_RANGES[param][0], NORMAL_RANGES[param][1])
            questions = generate_questions(status, param)
            results.append({
                'param': param,
                'value': value,
                'status': status,
                'risk': risk,
                'confidence': confidence,
                'group': group,
                'explanation': explanation,
                'questions': questions,
                'min_val': NORMAL_RANGES[param][0],
                'max_val': NORMAL_RANGES[param][1]
            })

    overall_risks = [res['risk'] for res in results]
    overall_risk = calculate_overall_risk(overall_risks)
    abnormal_count = sum(1 for res in results if res['status'] not in ['Normal'])

    # Generate take-care plan (simplified for now)
    take_care_plan = f"Take-care plan for {language}"

    return jsonify({
        'success': True,
        'results': results,
        'overall_risk': overall_risk,
        'abnormal_count': abnormal_count,
        'total_params': len(results),
        'take_care_plan': take_care_plan
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
