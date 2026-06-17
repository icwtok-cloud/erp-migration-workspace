"""
JobManager: registro en memoria de runs en curso y terminados.

Cada Job corre en un thread y emite progreso a una cola que el endpoint SSE
drena. Sin Redis, sin Celery: Flask con threading=True es suficiente para la
carga del Lab (un par de runs simultáneos como máximo).
"""
from __future__ import annotations

import queue
import threading
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable

JOB_RUNNING = "running"
JOB_DONE = "done"
JOB_ERROR = "error"

# Máximo de jobs a conservar en memoria (FIFO, oldest dropped).
MAX_JOBS = 20


@dataclass
class Job:
    id: str
    status: str = JOB_RUNNING
    result: dict[str, Any] | None = None
    error: str | None = None
    _queue: queue.Queue = field(default_factory=queue.Queue, repr=False)

    def push(self, event: dict[str, Any]) -> None:
        """Encola un evento de progreso para el stream SSE."""
        self._queue.put(event)

    def done(self, result: dict[str, Any]) -> None:
        self.status = JOB_DONE
        self.result = result
        self._queue.put(None)  # sentinel: cierra el stream

    def fail(self, error: str) -> None:
        self.status = JOB_ERROR
        self.error = error
        self._queue.put(None)

    def stream(self, timeout: float = 30.0):
        """
        Generador para SSE: yields eventos hasta que el job termina.
        timeout en segundos antes de emitir keep-alive.
        """
        while True:
            try:
                event = self._queue.get(timeout=timeout)
                if event is None:
                    yield {"done": True, "status": self.status}
                    break
                yield event
            except queue.Empty:
                yield {"keepalive": True}


class JobManager:
    """Registro thread-safe de jobs activos."""

    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()

    def create(self, fn: Callable[[Job], None]) -> str:
        """
        Crea un job, lo registra y arranca el thread.

        fn recibe el Job y es responsable de llamar job.done() o job.fail().
        Devuelve el job_id.
        """
        job_id = str(uuid.uuid4())[:8]
        job = Job(id=job_id)

        with self._lock:
            self._jobs[job_id] = job
            # Evita memory leak: elimina los más viejos terminados si hay muchos.
            if len(self._jobs) > MAX_JOBS:
                finished = [
                    k for k, j in self._jobs.items()
                    if j.status in (JOB_DONE, JOB_ERROR) and k != job_id
                ]
                for k in finished[:max(0, len(self._jobs) - MAX_JOBS)]:
                    del self._jobs[k]

        thread = threading.Thread(target=fn, args=(job,), daemon=True)
        thread.start()
        return job_id

    def get(self, job_id: str) -> Job | None:
        return self._jobs.get(job_id)
