import argparse
import sys
import os
import json
import re
import yaml
import concurrent.futures
from dotenv import load_dotenv
from crewai import Crew, Process, Task

# Add src to path if running directly
sys.path.append(os.path.dirname(__file__))

from agents import ClinicalAgents
from tasks import ClinicalTasks

# Load .env relative to this script
dotenv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(dotenv_path)

class ClinicalSummarizer:
    def __init__(self):
        self.agents = ClinicalAgents()
        self.tasks = ClinicalTasks()

    @staticmethod
    def extract_xml_sections(text: str, target_titles: list) -> str:
        """
        Extracts chunks of text from a document based on section titles.
        Supports both XML-style tags (<title>) and plain-text headers.
        """
        sections_found = []
        is_xml = "<ClinicalDocument" in text or "<?xml" in text
        
        for title in target_titles:
            if is_xml:
                # C-CDA XML pattern
                pattern = rf"(<title>[^<]*{re.escape(title)}[^<]*</title>.*?)(?=<title>|</ClinicalDocument>|$)"
                match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
                if match:
                    sections_found.append(match.group(1))
            else:
                # Plain-text header pattern (e.g., "Assessment:", "### Plan", etc.)
                # Look for the title followed by a colon or newline, until the next major header or double newline
                pattern = rf"(?:^|\n)(?:#+\s*|[\*\-]*)?{re.escape(title)}[\s:]*(.*?)(?=\n(?:#+\s*|[\*\-]*)?[A-Z][A-Za-z\s]+:|\n\n|$)"
                match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
                if match:
                    sections_found.append(f"SECTION: {title}\n{match.group(1).strip()}")
        
        if not sections_found:
            # Fallback: if no specific titles found but text is short, return all.
            # Otherwise return a snippet.
            return text if len(text) < 10000 else text[:5000]
            
        return "\n\n--- NEXT SECTION ---\n\n".join(sections_found)

    @staticmethod
    def xml_cleanup(text: str) -> str:
        """
        Strips technical metadata or redundant whitespace.
        """
        if "<" in text and ">" in text:
            # Simple XML cleanup
            text = re.sub(r'root="[0-9.]+"', '', text)
            text = re.sub(r'extension="[^"]+"', '', text)
            text = re.sub(r'nullFlavor="[^"]+"', '', text)
            text = re.sub(r'<templateId[^>]*/>', '', text)
            text = re.sub(r'xmlns(:\w+)?="[^"]+"', '', text)
        
        # General whitespace cleanup
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n\s*\n', '\n\n', text)
        return text.strip()

    def process(self, text: str) -> dict:
        results_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'results')
        os.makedirs(results_dir, exist_ok=True)

        # Instantiate Agents
        problems_agent = self.agents.problems_agent()
        meds_agent = self.agents.medications_agent()
        allergies_agent = self.agents.allergies_agent()
        imm_agent = self.agents.immunizations_agent()
        notes_agent = self.agents.provider_notes_agent()
        master_agent = self.agents.master_agent()

        # Load section map dynamically from YAML files
        def get_sections(agent_name):
            path = os.path.join(os.path.dirname(__file__), 'agent_prompts', f"{agent_name}.yaml")
            with open(path, 'r') as f:
                config = yaml.safe_load(f)
                return config.get('target_sections', {})

        # Define extraction functions for parallel execution with file saving
        def run_task(agent, task_fn, agent_name, display_name):
            print(f"  - Starting {display_name}...", flush=True)
            
            sections = get_sections(agent_name)
            primary_titles = sections.get('primary', [])
            satellite_titles = sections.get('satellite', [])
            
            # Extract Primary sections
            primary_raw = self.extract_xml_sections(text, primary_titles)
            primary_cleaned = self.xml_cleanup(primary_raw)
            
            # Extract Satellite sections
            satellite_raw = self.extract_xml_sections(text, satellite_titles)
            satellite_cleaned = self.xml_cleanup(satellite_raw)
            
            print(f"    (Cleaned {display_name}: Primary {len(primary_cleaned)} chars, Satellite {len(satellite_cleaned)} chars)", flush=True)
            
            task = task_fn(agent, primary_cleaned, satellite_cleaned)
            
            # Use direct LLM call
            try:
                prompt = f"Role: {agent.role}\nBackstory: {agent.backstory}\nGoal: {agent.goal}\n\nTask: {task.description}"
                if hasattr(agent.llm, 'invoke'):
                    result = agent.llm.invoke(prompt).content
                else:
                    result = agent.execute_task(task)
            except Exception as e:
                print(f"    × {display_name} failed: {e}")
                result = f"Error during extraction: {e}"
            
            # Save result to file
            file_path = os.path.join(results_dir, f"{display_name.replace(' ', '_')}.txt")
            with open(file_path, "w") as f:
                f.write(str(result))
                
            print(f"  ✓ Finished {display_name} (Result saved to {os.path.basename(file_path)})")
            return display_name, result

        # Run all extractions
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            future_to_extraction = {
                executor.submit(run_task, problems_agent, self.tasks.extract_problems, 'problems', 'Problems'): 'problems',
                executor.submit(run_task, meds_agent, self.tasks.extract_medications, 'medications', 'Medications'): 'medications',
                executor.submit(run_task, allergies_agent, self.tasks.extract_allergies, 'allergies', 'Allergies'): 'allergies',
                executor.submit(run_task, imm_agent, self.tasks.extract_immunizations, 'immunizations', 'Immunizations'): 'immunizations',
                executor.submit(run_task, notes_agent, self.tasks.summarize_notes, 'notes', 'Provider Notes'): 'provider_notes'
            }
            
            extracted_results = {}
            for future in concurrent.futures.as_completed(future_to_extraction):
                extraction_key = future_to_extraction[future]
                try:
                    name, res = future.result()
                    extracted_results[extraction_key] = res
                except Exception as e:
                    print(f"Error in {extraction_key}: {e}")
                    extracted_results[extraction_key] = f"Error: {e}"

        print("  - Synthesizing Final Report (Reading from files)...")
        
        context_str = f"""
        PROBLEM EXTRACTION FILE CONTENT:
        {extracted_results.get('problems', 'N/A')}
        
        MEDICATION EXTRACTION FILE CONTENT:
        {extracted_results.get('medications', 'N/A')}
        
        ALLERGY EXTRACTION FILE CONTENT:
        {extracted_results.get('allergies', 'N/A')}
        
        IMMUNIZATION EXTRACTION FILE CONTENT:
        {extracted_results.get('immunizations', 'N/A')}
        
        PROVIDER NOTES SUMMARY FILE CONTENT:
        {extracted_results.get('provider_notes', 'N/A')}
        """
        
        # Final synthesis
        master_config = self.tasks._load_prompt('master')
        task_desc = master_config['task_description'].replace("{inputs}", context_str)
        
        try:
            print("    (Direct LLM call for Master Agent)")
            # Construct direct prompt
            prompt = f"Role: {master_agent.role}\nBackstory: {master_agent.backstory}\nGoal: {master_agent.goal}\n\nTask: {task_desc}"
            final_result = master_agent.llm.invoke(prompt).content
        except Exception as e:
            print(f"    × Master Agent synthesis failed: {e}")
            final_result = f"Error during synthesis: {e}"

        parsed_summary = self._parse_output(final_result)
        
        # Merge specialist results into the final JSON for the API/User
        final_json = {
            "master_summary": parsed_summary.get("master_summary", ""),
            "problems": extracted_results.get("problems", ""),
            "medications": extracted_results.get("medications", ""),
            "allergies": extracted_results.get("allergies", ""),
            "immunizations": extracted_results.get("immunizations", ""),
            "provider_notes": extracted_results.get("provider_notes", ""),
            "flagged_issues": parsed_summary.get("flagged_issues", [])
        }

        # Save final summary to file
        final_path = os.path.join(results_dir, "final_summary.json")
        with open(final_path, "w") as f:
            json.dump(final_json, f, indent=2)
            
        print(f"  ✓ Final summary saved to {os.path.basename(final_path)}")
        
        return final_json

    def _parse_output(self, result) -> dict:
        """
        Attempts to parse JSON from the LLM result. 
        Handles markdown fences and common conversational prefixes.
        """
        clean_result = str(result).strip()
        
        # 1. Look for JSON markdown block
        json_match = re.search(r'```json\s*(.*?)\s*```', clean_result, re.DOTALL)
        if json_match:
            clean_result = json_match.group(1)
        else:
            # 2. Look for any triple backtick block
            any_code_match = re.search(r'```\s*(.*?)\s*```', clean_result, re.DOTALL)
            if any_code_match:
                clean_result = any_code_match.group(1)
        
        # 3. If still no luck, try to find the boundaries of the first object/array
        if not (clean_result.startswith("{") or clean_result.startswith("[")):
            start_idx = clean_result.find("{")
            end_idx = clean_result.rfind("}")
            if start_idx != -1 and end_idx != -1:
                clean_result = clean_result[start_idx:end_idx+1]
        
        # 4. Final Parse
        try:
            parsed = json.loads(clean_result)
            if isinstance(parsed, dict):
                flagged = parsed.get("flagged_issues")
                if isinstance(flagged, list):
                    normalized = []
                    for item in flagged:
                        if isinstance(item, str):
                            normalized.append({"issue": item})
                        else:
                            normalized.append(item)
                    parsed["flagged_issues"] = normalized

                master_summary = parsed.get("master_summary")
                if not (isinstance(master_summary, str) and master_summary.strip()):
                    parsed["master_summary"] = str(result).strip()

            return parsed
        except json.JSONDecodeError:
            # If it's just raw text, wrap it in a structure
            return {
                "master_summary": str(result), 
                "problems": [], 
                "medications": [], 
                "allergies": [], 
                "immunizations": [],
                "flagged_issues": [{"issue": "Summary returned as text, not JSON"}]
            }

def main():
    parser = argparse.ArgumentParser(description="Clinical Document Summarizer Multi-Agent System")
    parser.add_argument("--document", required=True, help="Path to clinical note file")
    args = parser.parse_args()

    if not os.path.exists(args.document):
        print(f"Error: File {args.document} not found.")
        sys.exit(1)

    with open(args.document, "r") as f:
        text = f.read()

    summarizer = ClinicalSummarizer()
    print("🍀 Starting Clinical Analysis Squad...")
    final_json = summarizer.process(text)
    
    print("\n" + "="*50)
    print("FINAL OUTPUT")
    print("="*50)
    print(json.dumps(final_json, indent=2))
    print("="*50)

if __name__ == "__main__":
    main()
