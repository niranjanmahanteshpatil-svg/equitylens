"""
core/logger.py — EquityLens Execution Logger
=============================================
Provides a simple timestamped logging utility used by all agents.
Logs are stored inside WorkflowState.execution_log so the dashboard
can display the sequential pipeline progress in real time.
"""

from datetime import datetime


def log(workflow_state, agent_name: str, message: str, level: str = "INFO") -> None:
    """
    Append a timestamped log entry to the workflow state's execution log.

    Parameters
    ----------
    workflow_state : WorkflowState
        The orchestrator's state object — log entries are appended here.
    agent_name : str
        The name of the agent writing this log entry.
        e.g. "Data Acquisition", "Validation"
    message : str
        A plain English description of what happened.
        e.g. "Retrieved income statement for AAPL"
    level : str
        Severity level: "INFO", "WARN", or "ERROR".
        Default is "INFO".
    """
    timestamp = datetime.now().strftime("%H:%M:%S")
    entry = f"[{timestamp}] [{level}] {agent_name}: {message}"
    workflow_state.execution_log.append(entry)


def log_stage_start(workflow_state, agent_name: str) -> None:
    """Convenience function — logs that an agent has started."""
    log(workflow_state, agent_name, "Starting...", level="INFO")
    workflow_state.current_stage = agent_name.lower().replace(" ", "_")


def log_stage_complete(workflow_state, agent_name: str) -> None:
    """Convenience function — logs that an agent has completed successfully."""
    log(workflow_state, agent_name, "Completed successfully.", level="INFO")


def log_stage_error(workflow_state, agent_name: str, error: str) -> None:
    """Convenience function — logs that an agent encountered an error."""
    log(workflow_state, agent_name, f"ERROR — {error}", level="ERROR")
    workflow_state.pipeline_status = "failed"
