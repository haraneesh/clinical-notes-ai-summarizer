from crewai import Task
import os
import yaml

class ClinicalTasks:
    def __init__(self):
        self.prompts_dir = os.path.join(os.path.dirname(__file__), 'agent_prompts')

    def _load_prompt(self, agent_name):
        path = os.path.join(self.prompts_dir, f"{agent_name}.yaml")
        if not os.path.exists(path):
            raise FileNotFoundError(f"Prompt file not found: {path}")
        with open(path, 'r') as f:
            return yaml.safe_load(f)

    def _format_description(self, config, **kwargs):
        desc = config['task_description']
        try:
            # We use .format to replace keys like {primary_text} or {satellite_text} if they exist in the YAML
            # but Reddy's new YAMLs use PRIMARY_DATA and SATELLITE_CONTEXT as literal text or placeholders
            # and our main.py will inject them.
            
            # If the YAML has {primary_text} etc, format them.
            desc = desc.format(**kwargs)
        except KeyError as e:
            # If a key like {inputs} is missing but present in the prompt (for master), 
            # we leave it or replace with a hint for CrewAI's context feature.
            missing_key = str(e).strip("'")
            if missing_key == 'inputs':
                desc = desc.replace('{inputs}', 'Please refer to the context provided by the specialist agents below.')
        
        # Manually replace Reddy's new placeholders if they weren't matched by .format()
        if 'primary_text' in kwargs:
            desc = desc.replace('PRIMARY_DATA', kwargs['primary_text'])
        if 'satellite_text' in kwargs:
            desc = desc.replace('SATELLITE_CONTEXT', kwargs['satellite_text'])
            
        if 'examples' in config and config['examples']:
            desc += f"\n\nExamples:\n{config['examples']}"
            
        return desc

    def extract_problems(self, agent, primary_text, satellite_text):
        config = self._load_prompt('problems')
        return Task(
            description=self._format_description(config, primary_text=primary_text, satellite_text=satellite_text),
            agent=agent,
            expected_output=config['expected_output']
        )

    def extract_medications(self, agent, primary_text, satellite_text):
        config = self._load_prompt('medications')
        return Task(
            description=self._format_description(config, primary_text=primary_text, satellite_text=satellite_text),
            agent=agent,
            expected_output=config['expected_output']
        )

    def extract_allergies(self, agent, primary_text, satellite_text):
        config = self._load_prompt('allergies')
        return Task(
            description=self._format_description(config, primary_text=primary_text, satellite_text=satellite_text),
            agent=agent,
            expected_output=config['expected_output']
        )

    def extract_immunizations(self, agent, primary_text, satellite_text):
        config = self._load_prompt('immunizations')
        return Task(
            description=self._format_description(config, primary_text=primary_text, satellite_text=satellite_text),
            agent=agent,
            expected_output=config['expected_output']
        )

    def summarize_notes(self, agent, primary_text, satellite_text):
        config = self._load_prompt('notes')
        return Task(
            description=self._format_description(config, primary_text=primary_text, satellite_text=satellite_text),
            agent=agent,
            expected_output=config['expected_output']
        )

    def synthesize_report(self, agent, context_tasks):
        config = self._load_prompt('master')
        return Task(
            description=self._format_description(config),
            agent=agent,
            context=context_tasks, 
            expected_output=config['expected_output'],
            output_json=False
        )
