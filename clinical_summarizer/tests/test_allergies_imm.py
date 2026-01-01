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
def agents():
    return ClinicalAgents()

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
    
    # Clean markdown
    if "```" in result:
        parts = result.split("```")
        # Handle ```json ... ``` or just ``` ... ```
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

def test_extract_allergies(agents, tasks):
    """Test Case 1 & 2: Allergies and Reactions"""
    text = """
    Allergies:
    1. Penicillin - Causes Rash.
    2. Peanuts - Anaphylaxis.
    """
    
    agent = agents.allergies_agent()
    task = tasks.extract_allergies(agent, text, "")
    result_str = run_single_task(agent, task)
    
    print(f"\nAllergies Result: {result_str}")
    
    # Try parsing JSON, else string check
    try:
        data = json.loads(result_str)
        # Flatten string check if it's a list of dicts
        str_data = str(data).lower()
        
        assert "penicillin" in str_data
        assert "peanuts" in str_data
        assert "rash" in str_data
        assert "anaphylaxis" in str_data
        
    except json.JSONDecodeError:
        lower_res = result_str.lower()
        assert "penicillin" in lower_res
        assert "peanuts" in lower_res
        # Check association roughly by presence
        assert "rash" in lower_res
        assert "anaphylaxis" in lower_res

def test_extract_immunizations(agents, tasks):
    """Test Case 3: Immunizations and Dates"""
    text = """
    Immunization History:
    - Influenza (2023)
    - Tdap: Administered 2019
    """
    
    agent = agents.immunizations_agent()
    task = tasks.extract_immunizations(agent, text, "")
    result_str = run_single_task(agent, task)
    
    print(f"\nImm Result: {result_str}")
    
    try:
        data = json.loads(result_str)
        str_data = str(data).lower()
        assert "influenza" in str_data
        assert "tdap" in str_data
        assert "2023" in str_data or "2019" in str_data
        
    except json.JSONDecodeError:
        lower_res = result_str.lower()
        assert "influenza" in lower_res
        assert "tdap" in lower_res
        assert "2023" in lower_res
        assert "2019" in lower_res
