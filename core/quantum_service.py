"""
core/quantum_service.py — IBM Quantum Service Layer
=====================================================
Handles authentication and backend discovery for IBM Quantum.

WHAT THIS FILE DOES:
--------------------
1. Reads IBM_QUANTUM_TOKEN and IBM_QUANTUM_INSTANCE from your .env file
2. Connects to IBM Quantum's cloud service (qiskit-ibm-runtime)
3. Lists available quantum backends and their properties
4. Provides a function to submit a circuit to real hardware (gated behind
   an explicit confirmation flag — we never run hardware automatically)

IMPORTANT FACTS ABOUT IBM QUANTUM FREE TIER:
--------------------------------------------
- Free accounts get 10 minutes of QPU time per month
- Queue wait times on free backends can be minutes to hours
- For this educational project, we default to LOCAL SIMULATION only
- Real hardware is ONLY used when you explicitly call submit_to_hardware()
  with confirm=True after reviewing the job details

AUTHENTICATION (Qiskit 2.x / qiskit-ibm-runtime 0.52.x):
----------------------------------------------------------
The modern authentication method uses QiskitRuntimeService with:
  - token    : your IBM Quantum API token
  - instance : "<hub>/<group>/<project>"  e.g. "ibm-q/open/main"

The old IBM Quantum Experience account system is deprecated.
"""

import os
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv

load_dotenv()


# ---------------------------------------------------------------------------
# CHECK CREDENTIALS
# ---------------------------------------------------------------------------

def quantum_available() -> bool:
    """
    Return True if IBM Quantum credentials are present in environment variables.
    Does NOT make a network call.
    """
    return bool(
        os.getenv("IBM_QUANTUM_TOKEN")
        and os.getenv("IBM_QUANTUM_INSTANCE")
    )


# ---------------------------------------------------------------------------
# GET SERVICE (lazy — only imports and connects when called)
# ---------------------------------------------------------------------------

def get_service():
    """
    Create and return a QiskitRuntimeService instance authenticated with
    the credentials from .env.

    Returns
    -------
    QiskitRuntimeService or None if credentials are missing / connection fails.
    """
    if not quantum_available():
        return None

    try:
        from qiskit_ibm_runtime import QiskitRuntimeService
        service = QiskitRuntimeService(
            channel="ibm_quantum",
            token=os.getenv("IBM_QUANTUM_TOKEN"),
            instance=os.getenv("IBM_QUANTUM_INSTANCE", "ibm-q/open/main"),
        )
        return service
    except Exception as e:
        return None


# ---------------------------------------------------------------------------
# BACKEND DISCOVERY
# ---------------------------------------------------------------------------

def list_backends() -> List[Dict[str, Any]]:
    """
    Return a list of accessible IBM Quantum backends and their key properties.

    Each entry in the list is a dict with:
      name         : str  — backend identifier (e.g. "ibm_brisbane")
      status       : str  — "online" / "offline" / "unknown"
      num_qubits   : int  — number of physical qubits
      pending_jobs : int  — current queue depth
      is_simulator : bool — True for simulators, False for real QPU

    Returns empty list if credentials are missing or connection fails.
    """
    service = get_service()
    if service is None:
        return []

    try:
        backends = service.backends()
        result = []
        for b in backends:
            try:
                status = b.status()
                result.append({
                    "name":         b.name,
                    "status":       "online" if status.operational else "offline",
                    "num_qubits":   b.num_qubits if hasattr(b, "num_qubits") else "?",
                    "pending_jobs": status.pending_jobs,
                    "is_simulator": getattr(b, "simulator", False),
                })
            except Exception:
                result.append({
                    "name":         b.name,
                    "status":       "unknown",
                    "num_qubits":   "?",
                    "pending_jobs": "?",
                    "is_simulator": False,
                })
        return result
    except Exception:
        return []


# ---------------------------------------------------------------------------
# SUBMIT TO REAL HARDWARE (GATED — requires explicit confirmation)
# ---------------------------------------------------------------------------

def submit_to_hardware(
    circuit,                       # qiskit.QuantumCircuit
    backend_name: str,
    shots: int = 1024,
    confirm: bool = False,         # MUST be True to actually submit
) -> Optional[Dict[str, Any]]:
    """
    Submit a quantum circuit to a real IBM Quantum backend.

    ⚠️  THIS USES YOUR 10 MINUTES/MONTH FREE ALLOCATION. ⚠️
    It will NOT submit unless confirm=True is explicitly passed.

    Parameters
    ----------
    circuit      : QuantumCircuit — the circuit to execute
    backend_name : str            — backend to use (from list_backends())
    shots        : int            — number of measurements (1024 is typical)
    confirm      : bool           — safety gate: must be True to submit

    Returns
    -------
    dict with job_id, backend, shots, status — or None if not confirmed.
    """
    if not confirm:
        return {
            "submitted": False,
            "reason": (
                "Job not submitted. Pass confirm=True to submit to real hardware. "
                "This uses your 10 min/month IBM Quantum free allocation."
            ),
        }

    service = get_service()
    if service is None:
        return {"submitted": False, "reason": "IBM Quantum credentials not configured."}

    try:
        from qiskit_ibm_runtime import SamplerV2 as Sampler
        backend = service.backend(backend_name)
        sampler = Sampler(backend)
        job = sampler.run([circuit], shots=shots)
        return {
            "submitted":   True,
            "job_id":      job.job_id(),
            "backend":     backend_name,
            "shots":       shots,
            "status":      "QUEUED",
            "note":        (
                "Job submitted to IBM Quantum hardware. "
                "Use get_job_status(job_id) to poll for completion. "
                "Queue wait times on free backends vary from minutes to hours."
            ),
        }
    except Exception as e:
        return {"submitted": False, "reason": str(e)}


# ---------------------------------------------------------------------------
# JOB STATUS POLLING
# ---------------------------------------------------------------------------

def get_job_status(job_id: str) -> Dict[str, Any]:
    """
    Poll the status of a previously submitted IBM Quantum job.

    Parameters
    ----------
    job_id : str — the job ID returned by submit_to_hardware()

    Returns
    -------
    dict with job_id, status, backend, error (if any)
    """
    service = get_service()
    if service is None:
        return {"job_id": job_id, "status": "UNKNOWN", "error": "Not connected to IBM Quantum."}

    try:
        job = service.job(job_id)
        status = job.status()
        return {
            "job_id":  job_id,
            "status":  str(status),
            "backend": job.backend().name,
            "error":   None,
        }
    except Exception as e:
        return {"job_id": job_id, "status": "ERROR", "error": str(e)}
