"""
Bitácora de ejecución: cada paso del simulador registra su resultado aquí.

ExecutionLog acumula OK / skip / error con suficiente detalle para que el
audit pueda comparar origen vs. destino sin acceder al simulador directamente.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class LogEntry:
    entity_type: str
    external_key: str
    model: str
    status: str       # "ok" | "skip" | "error"
    record_id: int | None = None
    error_msg: str | None = None


@dataclass
class ExecutionLog:
    entries: list[LogEntry] = field(default_factory=list)

    def record_ok(
        self, entity_type: str, external_key: str, model: str, record_id: int
    ) -> None:
        self.entries.append(LogEntry(entity_type, external_key, model, "ok", record_id))

    def record_skip(
        self, entity_type: str, external_key: str, model: str
    ) -> None:
        self.entries.append(LogEntry(entity_type, external_key, model, "skip"))

    def record_error(
        self, entity_type: str, external_key: str, model: str, error_msg: str
    ) -> None:
        self.entries.append(LogEntry(entity_type, external_key, model, "error",
                                     error_msg=error_msg))

    def ok_by_model(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for e in self.entries:
            if e.status == "ok":
                out[e.model] = out.get(e.model, 0) + 1
        return out

    def skip_by_entity(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for e in self.entries:
            if e.status == "skip":
                out[e.entity_type] = out.get(e.entity_type, 0) + 1
        return out

    def errors(self) -> list[LogEntry]:
        return [e for e in self.entries if e.status == "error"]
