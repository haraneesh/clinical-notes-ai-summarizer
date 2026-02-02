import os
import uuid
import json
from datetime import datetime
from celery import Celery, group, chain
from celery.result import AsyncResult
import psycopg2
from psycopg2.extras import Json
import yaml
from dotenv import load_dotenv
import redis

from main import ClinicalSummarizer
from agents import get_llm
from tasks import ClinicalTasks

dotenv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(dotenv_path)

CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0")
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/clin_summary_test")

_redis_client = None


def _get_redis_client():
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.Redis.from_url(CELERY_BROKER_URL, decode_responses=True)
    return _redis_client


def publish_progress(job_id: str, agent: str, message: str) -> None:
    try:
        channel = f"job:{job_id}:progress"
        payload = json.dumps({
            "agent": agent,
            "message": message,
            "timestamp": datetime.utcnow().isoformat() + "Z",
        })
        _get_redis_client().publish(channel, payload)
    except Exception:
        # Progress streaming should never break the pipeline.
        pass

app = Celery(
    "clinical_summarizer",
    broker=CELERY_BROKER_URL,
    backend=CELERY_RESULT_BACKEND,
)

app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)


def get_db_connection():
    return psycopg2.connect(DATABASE_URL)


def create_processing_job(filename, document_text):
    job_id = str(uuid.uuid4())

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO jobs (id, filename, status, created_at) 
           VALUES (%s, %s, %s, %s)""",
        (job_id, filename, "pending", datetime.utcnow())
    )
    conn.commit()
    cur.close()
    conn.close()

    if not document_text or not document_text.strip():
        update_job_failure(job_id, "Document is empty or contains only whitespace")
        return job_id
    
    queue_agent_tasks(job_id, document_text)
    
    return job_id


def start_existing_job(job_id, filename, document_text):
    """Start processing for an existing job row created outside this worker (e.g. Next.js).

    Ensures the job exists, validates input, then enqueues the Celery workflow.
    Returns the Celery workflow AsyncResult id.
    """
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM jobs WHERE id = %s", (job_id,))
    exists = cur.fetchone() is not None

    if not exists:
        cur.execute(
            """INSERT INTO jobs (id, filename, status, created_at) 
               VALUES (%s, %s, %s, %s)""",
            (job_id, filename, "pending", datetime.utcnow())
        )
        conn.commit()

    cur.close()
    conn.close()

    if not document_text or not document_text.strip():
        update_job_failure(job_id, "Document is empty or contains only whitespace")
        return None

    return queue_agent_tasks(job_id, document_text)


def queue_agent_tasks(job_id, document_text):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("UPDATE jobs SET status = %s WHERE id = %s", ("running_agents", job_id))
    conn.commit()
    cur.close()
    conn.close()

    publish_progress(job_id, "system", "Job enqueued. Starting specialist agents...")
    
    parallel_tasks = group(
        extract_problems.s(job_id, document_text),
        extract_medications.s(job_id, document_text),
        extract_allergies.s(job_id, document_text),
        extract_immunizations.s(job_id, document_text),
    )
    
    workflow = chain(parallel_tasks, extract_master_synthesis.s(job_id, document_text))
    async_result = workflow.apply_async()
    return async_result.id


@app.task(name="extract_problems")
def extract_problems(job_id, document_text):
    try:
        publish_progress(job_id, "problems", "Starting problems extraction")
        result = run_specialist_extraction("problems", document_text)
        store_agent_result(job_id, "problems", result)
        publish_progress(job_id, "problems", "Completed problems extraction")
        return result
    except Exception as e:
        publish_progress(job_id, "problems", f"Failed problems extraction: {str(e)}")
        update_job_failure(job_id, f"Problems agent failed: {str(e)}")
        raise


@app.task(name="extract_medications")
def extract_medications(job_id, document_text):
    try:
        publish_progress(job_id, "medications", "Starting medications extraction")
        result = run_specialist_extraction("medications", document_text)
        store_agent_result(job_id, "medications", result)
        publish_progress(job_id, "medications", "Completed medications extraction")
        return result
    except Exception as e:
        publish_progress(job_id, "medications", f"Failed medications extraction: {str(e)}")
        update_job_failure(job_id, f"Medications agent failed: {str(e)}")
        raise


@app.task(name="extract_allergies")
def extract_allergies(job_id, document_text):
    try:
        publish_progress(job_id, "allergies", "Starting allergies extraction")
        result = run_specialist_extraction("allergies", document_text)
        store_agent_result(job_id, "allergies", result)
        publish_progress(job_id, "allergies", "Completed allergies extraction")
        return result
    except Exception as e:
        publish_progress(job_id, "allergies", f"Failed allergies extraction: {str(e)}")
        update_job_failure(job_id, f"Allergies agent failed: {str(e)}")
        raise


@app.task(name="extract_immunizations")
def extract_immunizations(job_id, document_text):
    try:
        publish_progress(job_id, "immunizations", "Starting immunizations extraction")
        result = run_specialist_extraction("immunizations", document_text)
        store_agent_result(job_id, "immunizations", result)
        publish_progress(job_id, "immunizations", "Completed immunizations extraction")
        return result
    except Exception as e:
        publish_progress(job_id, "immunizations", f"Failed immunizations extraction: {str(e)}")
        update_job_failure(job_id, f"Immunizations agent failed: {str(e)}")
        raise


@app.task(name="extract_master_synthesis")
def extract_master_synthesis(parallel_results, job_id, document_text):
    try:
        publish_progress(job_id, "master", "Starting master synthesis")
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("UPDATE jobs SET status = %s WHERE id = %s", ("master_synthesis", job_id))
        conn.commit()
        cur.close()
        conn.close()

        synthesis = run_master_synthesis(parallel_results)

        final_summary = {
            **synthesis,
            "problems": parallel_results[0].get("result", parallel_results[0]) if isinstance(parallel_results, list) and len(parallel_results) > 0 else parallel_results,
        }

        # Store full summary (master + specialists) in summaries table
        store_summary(job_id, final_summary)
        
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """UPDATE jobs SET status = %s, completed_at = %s WHERE id = %s""",
            ("completed", datetime.utcnow(), job_id)
        )
        conn.commit()
        cur.close()
        conn.close()

        publish_progress(job_id, "master", "Completed master synthesis")
        
        return synthesis
    except Exception as e:
        publish_progress(job_id, "master", f"Failed master synthesis: {str(e)}")
        update_job_failure(job_id, f"Master synthesis failed: {str(e)}")
        raise


def run_specialist_extraction(agent_name: str, document_text: str) -> dict:
    """Run a single specialist extraction using the same CCD section extraction strategy as main.py."""
    summarizer = ClinicalSummarizer()
    tasks = ClinicalTasks()

    llm = get_llm()

    if agent_name not in {"problems", "medications", "allergies", "immunizations"}:
        raise ValueError(f"Unsupported agent_name: {agent_name}")

    # Load section titles from YAML
    yaml_path = os.path.join(os.path.dirname(__file__), "agent_prompts", f"{agent_name}.yaml")
    with open(yaml_path, "r") as f:
        config = yaml.safe_load(f)

    sections = config.get("target_sections", {})
    primary_titles = sections.get("primary", [])
    satellite_titles = sections.get("satellite", [])

    primary_raw = summarizer.extract_xml_sections(document_text, primary_titles)
    primary_cleaned = summarizer.xml_cleanup(primary_raw)
    satellite_raw = summarizer.extract_xml_sections(document_text, satellite_titles)
    satellite_cleaned = summarizer.xml_cleanup(satellite_raw)

    prompt_config = tasks._load_prompt(agent_name)
    task_description = tasks._format_description(
        prompt_config,
        primary_text=primary_cleaned,
        satellite_text=satellite_cleaned,
    )
    prompt = (
        f"Role: {prompt_config['role']}\n"
        f"Backstory: {prompt_config['backstory']}\n"
        f"Goal: {prompt_config['goal']}\n\n"
        f"Task: {task_description}"
    )

    content = llm.invoke(prompt).content

    parsed = ClinicalSummarizer()._parse_output(content)
    return {"raw": content, "parsed": parsed}


def run_master_synthesis(parallel_results) -> dict:
    """Run master synthesis using the master agent prompt and the outputs from specialists."""
    tasks = ClinicalTasks()

    llm = get_llm()

    # Build context string from parallel results
    context_str = f"""
PROBLEMS:
{parallel_results[0] if len(parallel_results) > 0 else ''}

MEDICATIONS:
{parallel_results[1] if len(parallel_results) > 1 else ''}

ALLERGIES:
{parallel_results[2] if len(parallel_results) > 2 else ''}

IMMUNIZATIONS:
{parallel_results[3] if len(parallel_results) > 3 else ''}
""".strip()

    master_config = tasks._load_prompt("master")
    task_desc = master_config["task_description"].replace("{inputs}", context_str)

    prompt = (
        f"Role: {master_config['role']}\n"
        f"Backstory: {master_config['backstory']}\n"
        f"Goal: {master_config['goal']}\n\n"
        f"Task: {task_desc}"
    )

    content = llm.invoke(prompt).content
    parsed = ClinicalSummarizer()._parse_output(content)
    return {
        "master_summary": parsed.get("master_summary", ""),
        "flagged_issues": parsed.get("flagged_issues", []),
        "raw": content,
    }


def store_agent_result(job_id, agent_name, result):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO agent_results (id, job_id, agent_name, result, created_at) 
           VALUES (%s, %s, %s, %s, %s)""",
        (str(uuid.uuid4()), job_id, agent_name, Json(result), datetime.utcnow())
    )
    conn.commit()
    cur.close()
    conn.close()


def store_summary(job_id, final_summary):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO summaries (id, job_id, final_summary, created_at) 
           VALUES (%s, %s, %s, %s)""",
        (str(uuid.uuid4()), job_id, Json(final_summary), datetime.utcnow())
    )
    conn.commit()
    cur.close()
    conn.close()


def update_job_failure(job_id, error_message):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """UPDATE jobs SET status = %s, error_message = %s, completed_at = %s WHERE id = %s""",
        ("failed", error_message, datetime.utcnow(), job_id)
    )
    conn.commit()
    cur.close()
    conn.close()
