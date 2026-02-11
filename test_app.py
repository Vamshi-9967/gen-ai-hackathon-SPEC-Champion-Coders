"""
Test script for MediSimplifyAI utility functions.
Run this to verify core functionality before thorough UI testing.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.text_extractor import extract_values
from utils.medical_parser import analyze_values, generate_questions, calculate_risk, calculate_overall_risk, calculate_confidence, get_parameter_group
from utils.genai_engine import explain_parameter
from utils.normal_ranges import NORMAL_RANGES
from utils.database import init_db, add_user, verify_user

def test_text_extraction():
    """Test parameter extraction from text."""
    print("Testing text extraction...")

    # Test case 1: Standard format
    text1 = "Hemoglobin: 14.2 g/dL\nGlucose: 95 mg/dL\nCholesterol: 180 mg/dL"
    result1 = extract_values(text1)
    # Note: The function cleans parameter names and may add decimals
    assert len(result1) == 3, f"Expected 3 parameters, got {len(result1)}"
    assert any("Hemoglobin" in param for param, value in result1), "Hemoglobin not found"
    assert any("Glucose" in param for param, value in result1), "Glucose not found"
    assert any("Cholesterol" in param for param, value in result1), "Cholesterol not found"
    print("✓ Standard format extraction works")

    # Test case 2: Different formats
    text2 = "Hemoglobin = 12.5\nGlucose 110\nCholesterol: 220 mg/dL"
    result2 = extract_values(text2)
    assert len(result2) == 3, f"Expected 3 parameters, got {len(result2)}"
    print("✓ Multiple format extraction works")

def test_medical_analysis():
    """Test medical parameter analysis."""
    print("Testing medical analysis...")

    # Test normal value
    status = analyze_values(14.0, 13, 17, "Hemoglobin")
    assert status == "Normal", f"Expected Normal, got {status}"
    print("✓ Normal value analysis works")

    # Test high value
    status = analyze_values(18.0, 13, 17, "Hemoglobin")
    assert status == "High", f"Expected High, got {status}"
    print("✓ High value analysis works")

    # Test low value
    status = analyze_values(11.0, 13, 17, "Hemoglobin")
    assert status == "Low", f"Expected Low, got {status}"
    print("✓ Low value analysis works")

def test_risk_calculation():
    """Test risk level calculation."""
    print("Testing risk calculation...")

    risk = calculate_risk(14.0, 13, 17)
    assert risk == "Low", f"Expected Low, got {risk}"
    print("✓ Risk calculation works")

def test_question_generation():
    """Test doctor question generation."""
    print("Testing question generation...")

    questions = generate_questions("High", "Glucose")
    assert len(questions) > 0, "Expected questions to be generated"
    assert isinstance(questions, list), "Expected list of questions"
    print("✓ Question generation works")

def test_parameter_grouping():
    """Test parameter grouping."""
    print("Testing parameter grouping...")

    group = get_parameter_group("Hemoglobin")
    assert group == "🩸 Blood", f"Expected Blood group, got {group}"
    print("✓ Parameter grouping works")

def test_explanation_generation():
    """Test explanation generation."""
    print("Testing explanation generation...")

    explanation = explain_parameter("Hemoglobin", 14.0, "Normal", 13, 17)
    assert len(explanation) > 0, "Expected explanation to be generated"
    assert "Hemoglobin" in explanation, "Expected parameter name in explanation"
    print("✓ Explanation generation works")

def test_database():
    """Test database operations."""
    print("Testing database operations...")

    # Initialize database
    init_db()

    # Test user addition
    success = add_user("testuser", "testpass", "test@example.com")
    assert success, "Expected user addition to succeed"
    print("✓ User addition works")

    # Test user verification
    verified = verify_user("testuser", "testpass")
    assert verified, "Expected user verification to succeed"
    print("✓ User verification works")

    # Test wrong password
    verified_wrong = verify_user("testuser", "wrongpass")
    assert not verified_wrong, "Expected wrong password to fail"
    print("✓ Wrong password rejection works")

def run_all_tests():
    """Run all tests."""
    print("🧪 Running MediSimplifyAI utility tests...\n")

    try:
        test_text_extraction()
        print()
        test_medical_analysis()
        print()
        test_risk_calculation()
        print()
        test_question_generation()
        print()
        test_parameter_grouping()
        print()
        test_explanation_generation()
        print()
        test_database()
        print()
        print("🎉 All utility tests passed!")
        return True
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
