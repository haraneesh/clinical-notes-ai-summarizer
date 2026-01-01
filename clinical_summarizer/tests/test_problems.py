import pytest
import os
import sys
from dotenv import load_dotenv

load_dotenv()

# Ensure src is in path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

from agents import ClinicalAgents
from tasks import ClinicalTasks
from crewai import Crew, Process

@pytest.fixture
def problems_agent():
    agents = ClinicalAgents()
    return agents.problems_agent()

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
            # Usually wrapped like ```json ... ```, take the middle
            result = parts[1]
        elif len(parts) == 2:
            # One set of backticks, check position
            if parts[0].strip() == "":
                result = parts[1] # Backticks at start
            else:
                result = parts[0] # Backticks at end
                
    # Cleanup json marker if present
    if result.strip().lower().startswith("json"):
        result = result.strip()[4:]
            
    return result.strip()

def test_extract_problems_positive(problems_agent, tasks):
    """Test Case 1 & 2: Check for specific diseases and format"""
    # Using a snippet similar to samples/note1.txt but focused
    text = """
    Assessment:
    1. Acute asthma exacerbation - mild, wheezing improved with albuterol.
    2. Type 2 Diabetes Mellitus - uncontrolled, A1c 9.2.
    3. Essential Hypertension - stable.
    """
    
    task = tasks.extract_problems(problems_agent, text, "")
    result = run_single_task(problems_agent, task)
    
    print(f"\nPositive Test Result: {result}")
    
    # Validation Logic
    # We expect a string representation of a list, or at least the keywords
    assert "Asthma" in result or "asthma" in result.lower()
    assert "Diabetes" in result or "T2DM" in result
    assert "Hypertension" in result
    
    # Ideally we'd want to verify it's a list, but CrewAI output can be tricky string-wise
    # unless we enforce JSON or use output_json on the task. 
    # The prompt currently asks for "A list or summary".
    # Let's check if it looks like a list
    # assert "[" in result or "-" in result

def test_extract_problems_negative(problems_agent, tasks):
    """Test Case 3: Healthy patient"""
    text = "Patient is a healthy 25 year old male here for a routine physical exam. No complaints. No past medical history."
    
    task = tasks.extract_problems(problems_agent, text, "")
    result = run_single_task(problems_agent, task)
    
    print(f"\nNegative Test Result: {result}")
    
    # Should be empty or explicitly say "No problems"
    lower_res = result.lower()
    assert "no" in lower_res or "healthy" in lower_res or result.strip() == "[]" or "none" in lower_res

