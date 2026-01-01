import pytest
import os
import sys
import json
from dotenv import load_dotenv

load_dotenv()

# Ensure src is in path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

from agents import ClinicalAgents
from tasks import ClinicalTasks
from crewai import Crew, Process

@pytest.fixture
def medications_agent():
    agents = ClinicalAgents()
    return agents.medications_agent()

@pytest.fixture
def tasks():
    return ClinicalTasks()

def run_single_task(agent, task_def):
    """Helper to run a single agent/task in isolation"""
    crew = Crew(
        agents=[agent],
        tasks=[task_def],
        verbose=0,
        process=Process.sequential
    )
    result = str(crew.kickoff())
    print(f"DEBUG RAW RESULT: {repr(result)}")
    
    # Clean markdown code blocks if present
    if "```" in result:
        parts = result.split("```")
        if len(parts) >= 3:
            result = parts[1]
        elif len(parts) == 2:
            if parts[0].strip() == "":
                result = parts[1]
            else:
                result = parts[0]
                
    # Cleanup json marker
    if result.strip().lower().startswith("json"):
        result = result.strip()[4:]
            
    return result.strip()

def test_extract_medications_attributes(medications_agent, tasks):
    """Test Case 1 & 2: Names and Details (Dosage/Freq)"""
    text = """
    Current Medications:
    1. Metformin 500mg BID - active
    2. Lisinopril 10mg daily - active
    """
    
    task = tasks.extract_medications(medications_agent, text, "")
    result_str = run_single_task(medications_agent, task)
    
    print(f"\nMeds Test Result: {result_str}")
    
    # Try to parse as JSON if possible, otherwise string check
    try:
        data = json.loads(result_str)
        # Should be a list
        assert isinstance(data, list)
        # Check contents
        names = [item.get('name', '').lower() for item in data]
        assert 'metformin' in names
        assert 'lisinopril' in names
        
        # Check details for Metformin
        metformin = next((item for item in data if item.get('name', '').lower() == 'metformin'), None)
        assert metformin is not None
        assert '500mg' in metformin.get('dosage', '') or '500mg' in metformin.get('name', '')
        
    except json.JSONDecodeError:
        # Fallback to string check
        print("Warning: Output was not valid JSON, falling back to string check.")
        assert "Metformin" in result_str
        assert "Lisinopril" in result_str
        assert "500mg" in result_str

def test_extract_medications_status(medications_agent, tasks):
    """Test Case 3: Status (Active vs Discontinued)"""
    text = """
    Plan:
    - Discontinue Albuterol inhaler.
    - Start Amoxicillin 875mg BID.
    """
    
    task = tasks.extract_medications(medications_agent, text, "")
    result_str = run_single_task(medications_agent, task)
    
    # Expect Albuterol -> Discontinued
    # Expect Amoxicillin -> Active/New
    
    try:
        data = json.loads(result_str)
        albuterol = next((item for item in data if 'albuterol' in item.get('name', '').lower()), None)
        amoxicillin = next((item for item in data if 'amoxicillin' in item.get('name', '').lower()), None)
        
        assert albuterol is not None
        assert 'discontinued' in albuterol.get('status', '').lower()
        
        assert amoxicillin is not None
        assert 'active' in amoxicillin.get('status', '').lower() or 'new' in amoxicillin.get('status', '').lower()
        
    except json.JSONDecodeError:
        print("Warning: Output was not valid JSON.")
        lower_res = result_str.lower()
        assert "albuterol" in lower_res and "discontinued" in lower_res
        assert "amoxicillin" in lower_res
