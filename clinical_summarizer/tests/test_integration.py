import pytest
import subprocess
import os
import sys
import json

def test_full_run_positive():
    """Test Case 1: Full pipeline run on a valid file"""
    # Create a temporary sample file
    sample_path = "clinical_summarizer/samples/integration_test_note.txt"
    os.makedirs(os.path.dirname(sample_path), exist_ok=True)
    with open(sample_path, "w") as f:
        f.write("Assessment: Patient has T2DM and Hypertension. Plan: Continue Metformin.")
    
    # Run main.py
    cmd = [sys.executable, "clinical_summarizer/src/main.py", "--document", sample_path]
    
    # Capture output
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    print(f"STDOUT: {result.stdout}")
    print(f"STDERR: {result.stderr}")
    
    assert result.returncode == 0
    assert "FINAL OUTPUT" in result.stdout
    
    # Try to extract the JSON from stdout
    try:
        json_str = result.stdout.split("FINAL OUTPUT")[1].split("="*50)[1].strip()
        data = json.loads(json_str)
        assert "problems" in data
        assert "master_summary" in data
    except Exception as e:
        pytest.fail(f"Could not parse final JSON output: {e}")

def test_missing_file():
    """Test Case 2: Non-existent file"""
    cmd = [sys.executable, "clinical_summarizer/src/main.py", "--document", "non_existent_file.txt"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    assert result.returncode != 0
    assert "Error: File non_existent_file.txt not found" in result.stdout or "not found" in result.stderr

