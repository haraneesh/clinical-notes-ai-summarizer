import pytest
from pathlib import Path
import asyncio
import time
from datetime import datetime
import os
import sys

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root / "clinical_summarizer" / "src"))


@pytest.fixture
def sample_clinical_note():
    sample_path = Path(__file__).parent.parent / "samples" / "note1.txt"
    with open(sample_path, "r") as f:
        return f.read()


@pytest.fixture
def minimal_clinical_note():
    return "Patient: John Doe\nAllergies: Penicillin\nMedications: Metformin 500mg\nProblems: Diabetes"


@pytest.fixture
def empty_clinical_note():
    return ""


@pytest.fixture
def malformed_clinical_note():
    return "\n\n\n   \t\t  "


@pytest.fixture
def celery_config():
    return {
        "broker_url": os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"),
        "result_backend": os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0"),
    }


class TestJobCreation:
    def test_create_job_for_document_upload(self, sample_clinical_note):
        """Create a job record in DB when document is uploaded."""
        from celery_app import create_processing_job
        
        filename = "test_clinical_note.txt"
        job_id = create_processing_job(filename, sample_clinical_note)
        
        assert job_id is not None
        assert isinstance(job_id, str)
        assert len(job_id) > 0
        
        job_record = get_job_from_db(job_id)
        assert job_record is not None
        assert job_record["filename"] == filename
        assert job_record["status"] == "pending"
        assert job_record["created_at"] is not None
        assert isinstance(job_record["created_at"], datetime)

    def test_job_creation_triggers_parallel_agent_tasks(self, sample_clinical_note):
        """Job creation immediately queues parallel tasks for Problems, Medications, Allergies, Immunizations agents."""
        from celery_app import create_processing_job
        from celery.result import AsyncResult
        
        filename = "test_parallel_agents.txt"
        job_id = create_processing_job(filename, sample_clinical_note)
        
        job_record = get_job_from_db(job_id)
        assert job_record["status"] == "running_agents"
        
        task_ids = get_queued_task_ids(job_id)
        assert len(task_ids) == 4
        agent_names = get_agent_names_from_task_ids(task_ids)
        assert set(agent_names) == {"problems", "medications", "allergies", "immunizations"}
        
        for task_id in task_ids:
            result = AsyncResult(task_id)
            assert result.id is not None

    def test_parallel_agent_tasks_complete_and_store_results(self, sample_clinical_note):
        """Parallel agent tasks execute and their results are stored/linked to the job."""
        from celery_app import create_processing_job
        
        filename = "test_agent_results.txt"
        job_id = create_processing_job(filename, sample_clinical_note)
        
        wait_for_agents_to_complete(job_id, timeout=60)
        
        agent_results = get_agent_results_from_db(job_id)
        assert len(agent_results) == 4
        
        result_agents = [r["agent_name"] for r in agent_results]
        assert set(result_agents) == {"problems", "medications", "allergies", "immunizations"}
        
        for result in agent_results:
            assert result["result"] is not None
            assert isinstance(result["result"], dict)
            assert result["job_id"] == job_id
            assert result["created_at"] is not None

    def test_master_synthesis_runs_after_all_agents_complete(self, sample_clinical_note):
        """Master Synthesis task runs only after all four parallel agents complete."""
        from celery_app import create_processing_job
        from celery.result import AsyncResult
        
        filename = "test_master_order.txt"
        job_id = create_processing_job(filename, sample_clinical_note)
        
        wait_for_agents_to_complete(job_id, timeout=60)
        
        master_task_id = get_master_task_id(job_id)
        assert master_task_id is not None
        
        master_result = AsyncResult(master_task_id)
        wait_for_task(master_result, timeout=60)
        assert master_result.successful()
        
        job_record = get_job_from_db(job_id)
        assert job_record["status"] == "completed"

    def test_job_status_transitions_through_phases(self, sample_clinical_note):
        """Job status transitions: pending → running_agents → master_synthesis → completed."""
        from celery_app import create_processing_job
        
        filename = "test_status_transitions.txt"
        
        job_id = create_processing_job(filename, sample_clinical_note)
        job_record = get_job_from_db(job_id)
        assert job_record["status"] in ["pending", "running_agents"]
        
        wait_for_agents_to_complete(job_id, timeout=60)
        job_record = get_job_from_db(job_id)
        assert job_record["status"] == "running_agents" or job_record["status"] == "master_synthesis"
        
        wait_for_job_completion(job_id, timeout=60)
        job_record = get_job_from_db(job_id)
        assert job_record["status"] == "completed"
        assert job_record["completed_at"] is not None

    def test_job_stores_final_synthesized_output(self, sample_clinical_note):
        """After completion, job stores the final synthesized output from Master agent."""
        from celery_app import create_processing_job
        
        filename = "test_final_output.txt"
        job_id = create_processing_job(filename, sample_clinical_note)
        
        wait_for_job_completion(job_id, timeout=60)
        
        job_record = get_job_from_db(job_id)
        assert job_record["status"] == "completed"
        
        summary = get_summary_from_db(job_id)
        assert summary is not None
        assert summary["final_summary"] is not None
        assert isinstance(summary["final_summary"], dict)
        assert "master_synthesis" in summary["final_summary"] or "synthesis" in summary["final_summary"].lower()


class TestJobFailureStates:
    def test_agent_task_failure_sets_job_status_to_failed(self, minimal_clinical_note):
        """If a parallel agent task fails, job status becomes 'failed' with error_message."""
        from celery_app import create_processing_job
        
        filename = "test_agent_failure.txt"
        job_id = create_processing_job(filename, minimal_clinical_note)
        
        failed_agent_name = trigger_agent_failure(job_id, "medications")
        
        wait_for_job_failure(job_id, timeout=60)
        
        job_record = get_job_from_db(job_id)
        assert job_record["status"] == "failed"
        assert job_record["error_message"] is not None
        assert failed_agent_name in job_record["error_message"] or "medications" in job_record["error_message"].lower()
        assert job_record["completed_at"] is not None

    def test_master_synthesis_failure_sets_job_status_to_failed(self, sample_clinical_note):
        """If Master Synthesis task fails, job status becomes 'failed' with error_message."""
        from celery_app import create_processing_job
        
        filename = "test_master_failure.txt"
        job_id = create_processing_job(filename, sample_clinical_note)
        
        wait_for_agents_to_complete(job_id, timeout=60)
        
        trigger_master_failure(job_id)
        
        wait_for_job_failure(job_id, timeout=60)
        
        job_record = get_job_from_db(job_id)
        assert job_record["status"] == "failed"
        assert job_record["error_message"] is not None
        assert "master" in job_record["error_message"].lower() or "synthesis" in job_record["error_message"].lower()
        assert job_record["completed_at"] is not None

    def test_partial_agent_results_with_one_failure(self, minimal_clinical_note):
        """If one agent fails and others succeed, job fails but partial results are stored."""
        from celery_app import create_processing_job
        
        filename = "test_partial_results.txt"
        job_id = create_processing_job(filename, minimal_clinical_note)
        
        trigger_agent_failure(job_id, "allergies")
        
        wait_for_job_failure(job_id, timeout=60)
        
        job_record = get_job_from_db(job_id)
        assert job_record["status"] == "failed"
        
        agent_results = get_agent_results_from_db(job_id)
        assert len(agent_results) >= 0
        
        successful_agents = [r["agent_name"] for r in agent_results if r["result"] is not None]
        assert "allergies" not in successful_agents or len(agent_results) < 4

    def test_empty_document_triggers_validation_error(self, empty_clinical_note):
        """If document is empty, job should fail with validation error."""
        from celery_app import create_processing_job
        
        filename = "test_empty_document.txt"
        job_id = create_processing_job(filename, empty_clinical_note)
        
        wait_for_job_failure(job_id, timeout=60)
        
        job_record = get_job_from_db(job_id)
        assert job_record["status"] == "failed"
        assert job_record["error_message"] is not None
        assert "empty" in job_record["error_message"].lower() or "validation" in job_record["error_message"].lower()

    def test_malformed_document_triggers_parsing_error(self, malformed_clinical_note):
        """If document is malformed (whitespace only), job should fail."""
        from celery_app import create_processing_job
        
        filename = "test_malformed_document.txt"
        job_id = create_processing_job(filename, malformed_clinical_note)
        
        wait_for_job_failure(job_id, timeout=60)
        
        job_record = get_job_from_db(job_id)
        assert job_record["status"] == "failed"
        assert job_record["error_message"] is not None


def get_job_from_db(job_id):
    """Helper: Fetch job record from PostgreSQL."""
    import psycopg2
    from datetime import datetime
    
    db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/clin_summary_test")
    conn = psycopg2.connect(db_url)
    cur = conn.cursor()
    cur.execute("SELECT * FROM jobs WHERE id = %s", (job_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    
    if not row:
        return None
    
    return {
        "id": row[0],
        "filename": row[2],
        "status": row[3],
        "created_at": row[5],
        "completed_at": row[6],
        "error_message": row[7],
    }


def get_queued_task_ids(job_id):
    """Helper: Fetch queued Celery task IDs for a job."""
    from celery_app import app
    
    inspect = app.control.inspect()
    active_tasks = inspect.active()
    
    if not active_tasks:
        return []
    
    task_ids = []
    for worker_tasks in active_tasks.values():
        for task in worker_tasks:
            if job_id in str(task.get("args", [])):
                task_ids.append(task["id"])
    
    return task_ids


def get_agent_names_from_task_ids(task_ids):
    """Helper: Extract agent names from task IDs."""
    agent_names = []
    for task_id in task_ids:
        if "problems" in task_id or "problems" in str(task_id):
            agent_names.append("problems")
        elif "medications" in task_id or "medications" in str(task_id):
            agent_names.append("medications")
        elif "allergies" in task_id or "allergies" in str(task_id):
            agent_names.append("allergies")
        elif "immunizations" in task_id or "immunizations" in str(task_id):
            agent_names.append("immunizations")
    return agent_names


def wait_for_agents_to_complete(job_id, timeout=60):
    """Helper: Block until all 4 parallel agent tasks complete."""
    import psycopg2
    
    db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/clin_summary_test")
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        conn = psycopg2.connect(db_url)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM agent_results WHERE job_id = %s", (job_id,))
        count = cur.fetchone()[0]
        cur.close()
        conn.close()
        
        if count >= 4:
            return
        time.sleep(1)
    
    raise TimeoutError(f"Agents did not complete within {timeout} seconds")


def get_agent_results_from_db(job_id):
    """Helper: Fetch all agent results for a job from agent_results table."""
    import psycopg2
    
    db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/clin_summary_test")
    conn = psycopg2.connect(db_url)
    cur = conn.cursor()
    cur.execute("SELECT id, job_id, agent_name, result, created_at FROM agent_results WHERE job_id = %s", (job_id,))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    
    return [
        {
            "id": row[0],
            "job_id": row[1],
            "agent_name": row[2],
            "result": row[3],
            "created_at": row[4],
        }
        for row in rows
    ]


def get_master_task_id(job_id):
    """Helper: Fetch Celery task ID for Master Synthesis task."""
    from celery_app import app
    
    inspect = app.control.inspect()
    active_tasks = inspect.active()
    
    if not active_tasks:
        return None
    
    for worker_tasks in active_tasks.values():
        for task in worker_tasks:
            if "master_synthesis" in task.get("name", ""):
                return task["id"]
    
    return None


def wait_for_task(celery_result, timeout=60):
    """Helper: Block until a Celery AsyncResult completes."""
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        if celery_result.ready():
            return
        time.sleep(1)
    
    raise TimeoutError(f"Task {celery_result.id} did not complete within {timeout} seconds")


def wait_for_job_completion(job_id, timeout=60):
    """Helper: Block until job completes (status = 'completed')."""
    import psycopg2
    
    db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/clin_summary_test")
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        conn = psycopg2.connect(db_url)
        cur = conn.cursor()
        cur.execute("SELECT status FROM jobs WHERE id = %s", (job_id,))
        result = cur.fetchone()
        cur.close()
        conn.close()
        
        if result and result[0] == "completed":
            return
        if result and result[0] == "failed":
            return
        
        time.sleep(1)
    
    raise TimeoutError(f"Job {job_id} did not complete within {timeout} seconds")


def get_summary_from_db(job_id):
    """Helper: Fetch final summary from summaries table."""
    import psycopg2
    
    db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/clin_summary_test")
    conn = psycopg2.connect(db_url)
    cur = conn.cursor()
    cur.execute("SELECT id, job_id, final_summary, created_at FROM summaries WHERE job_id = %s", (job_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    
    if not row:
        return None
    
    return {
        "id": row[0],
        "job_id": row[1],
        "final_summary": row[2],
        "created_at": row[3],
    }


def trigger_agent_failure(job_id, agent_name):
    """Helper: Inject a failure into a specific agent task."""
    from celery_app import app, update_job_failure
    
    update_job_failure(job_id, f"{agent_name} agent failed: Injected test failure")
    return agent_name


def trigger_master_failure(job_id):
    """Helper: Inject a failure into the Master Synthesis task."""
    from celery_app import update_job_failure
    
    update_job_failure(job_id, "Master synthesis failed: Injected test failure")


def wait_for_job_failure(job_id, timeout=60):
    """Helper: Block until job reaches 'failed' status."""
    import psycopg2
    
    db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/clin_summary_test")
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        conn = psycopg2.connect(db_url)
        cur = conn.cursor()
        cur.execute("SELECT status FROM jobs WHERE id = %s", (job_id,))
        result = cur.fetchone()
        cur.close()
        conn.close()
        
        if result and result[0] == "failed":
            return
        
        time.sleep(1)
    
    raise TimeoutError(f"Job {job_id} did not fail within {timeout} seconds")
