import pytest
import os
import sys

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../src'))

# We will implement this class in src/main.py
try:
    from main import ClinicalSummarizer
except ImportError:
    ClinicalSummarizer = None

@pytest.mark.skipif(ClinicalSummarizer is None, reason="ClinicalSummarizer not implemented yet")
def test_full_pipeline_note1():
    """
    TDD Test for note1.txt.
    Expects high recall for specific medical entities.
    """
    sample_path = os.path.join(os.path.dirname(__file__), '../samples/note1.txt')
    with open(sample_path, "r") as f:
        text = f.read()
    
    summarizer = ClinicalSummarizer()
    result = summarizer.process(text)
    
    # 1. Structure Check
    required_keys = ["problems", "medications", "allergies", "immunizations", "master_summary"]
    for key in required_keys:
        assert key in result, f"Result missing key: {key}"
    
    # 2. Content Check - Problems
    probs = str(result["problems"]).lower()
    assert "asthma" in probs
    assert "diabetes" in probs or "t2dm" in probs
    
    # 3. Content Check - Medications
    meds = str(result["medications"]).lower()
    assert "metformin" in meds
    assert "lisinopril" in meds
    assert "albuterol" in meds
    
    # 4. Content Check - Allergies
    algs = str(result["allergies"]).lower()
    assert "penicillin" in algs
    assert "peanuts" in algs
    
    # 5. Content Check - Immunizations
    vax = str(result["immunizations"]).lower()
    assert "influenza" in vax
    assert "tdap" in vax

if __name__ == "__main__":
    # Allow running directly
    pass
