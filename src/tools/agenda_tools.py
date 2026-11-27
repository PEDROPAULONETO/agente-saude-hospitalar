import json
from pathlib import Path
from typing import Any, Dict, List, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[2]
AGENDA_PATH = PROJECT_ROOT / "data" / "agenda_simulada.json"


def load_agenda(path: Path = AGENDA_PATH) -> List[Dict[str, Any]]:
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    if not path.exists():
        raise FileNotFoundError(f"Arquivo de agenda simulada nao encontrado: {path}")
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_agenda(slots: List[Dict[str, Any]], path: Path = AGENDA_PATH) -> None:
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    with path.open("w", encoding="utf-8") as f:
        json.dump(slots, f, ensure_ascii=False, indent=2)


def find_available_slots(
    especialidade: str,
    prioridade: str = "moderada",
    path: Path = AGENDA_PATH,
) -> List[Dict[str, Any]]:
    slots = load_agenda(path)
    esp_norm = especialidade.strip().lower()
    prio_norm = prioridade.strip().lower()

    matched = [
        s for s in slots
        if s.get("disponivel") is True
        and (esp_norm in s.get("especialidade", "").lower() or not esp_norm)
        and prio_norm in [p.lower() for p in s.get("prioridade_suportada", ["moderada", "baixa"])]
    ]

    # Fallback para qualquer especialidade disponivel se nao houver match exato
    if not matched:
        matched = [s for s in slots if s.get("disponivel") is True]

    return matched


def reserve_simulated_slot(
    slot_id: str,
    caso_simulado_id: str,
    path: Path = AGENDA_PATH,
) -> Optional[Dict[str, Any]]:
    slots = load_agenda(path)
    for slot in slots:
        if slot.get("slot_id") == slot_id and slot.get("disponivel") is True:
            slot["disponivel"] = False
            slot["reservado_para_caso_simulado"] = caso_simulado_id
            save_agenda(slots, path)
            return slot
    return None