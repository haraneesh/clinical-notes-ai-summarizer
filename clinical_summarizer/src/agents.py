from crewai import Agent
import os
import yaml
from llm import GenericClinicalLLM

def get_llm():
    # Load config from environment
    api_key = os.getenv("API_KEY")
    model_name_raw = os.getenv("LLM_MODEL")
    model_name = model_name_raw.strip() if model_name_raw else "gpt-4o-mini"
    api_url = os.getenv("API_URL", "https://api.example.com/v1/completion")
    
    if not api_key:
        print("Warning: API_KEY not found. Please check your .env file.")
    
    print(f"🍀 Using Clinical LLM API ({model_name})...")
    
    return GenericClinicalLLM(
        api_key=api_key,
        model=model_name,
        base_url=api_url,
        temperature=0.0
    )

class ClinicalAgents:
    def __init__(self):
        self.llm = get_llm()
        self.prompts_dir = os.path.join(os.path.dirname(__file__), 'agent_prompts')

    def _load_prompt(self, agent_name):
        path = os.path.join(self.prompts_dir, f"{agent_name}.yaml")
        if not os.path.exists(path):
            raise FileNotFoundError(f"Prompt file not found: {path}")
        with open(path, 'r') as f:
            return yaml.safe_load(f)

    def problems_agent(self):
        config = self._load_prompt('problems')
        return Agent(
            role=config['role'],
            goal=config['goal'],
            backstory=config['backstory'],
            llm=self.llm,
            verbose=True,
            allow_delegation=False
        )

    def medications_agent(self):
        config = self._load_prompt('medications')
        return Agent(
            role=config['role'],
            goal=config['goal'],
            backstory=config['backstory'],
            llm=self.llm,
            verbose=True,
            allow_delegation=False
        )

    def allergies_agent(self):
        config = self._load_prompt('allergies')
        return Agent(
            role=config['role'],
            goal=config['goal'],
            backstory=config['backstory'],
            llm=self.llm,
            verbose=True,
            allow_delegation=False
        )

    def immunizations_agent(self):
        config = self._load_prompt('immunizations')
        return Agent(
            role=config['role'],
            goal=config['goal'],
            backstory=config['backstory'],
            llm=self.llm,
            verbose=True,
            allow_delegation=False
        )

    def provider_notes_agent(self):
        config = self._load_prompt('notes')
        return Agent(
            role=config['role'],
            goal=config['goal'],
            backstory=config['backstory'],
            llm=self.llm,
            verbose=True,
            allow_delegation=False
        )

    def master_agent(self):
        config = self._load_prompt('master')
        return Agent(
            role=config['role'],
            goal=config['goal'],
            backstory=config['backstory'],
            llm=self.llm,
            verbose=True,
            allow_delegation=True
        )
