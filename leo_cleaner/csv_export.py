"""CSV export utility for process snapshots."""
import csv
from pathlib import Path
from typing import Iterable

from leo_cleaner.process_monitor import ProcessInfo


def export_processes_to_csv(output_path: str | Path, processes: Iterable[ProcessInfo]) -> Path:
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Process Name",
            "PID",
            "CPU %",
            "RAM %",
            "RAM (MB)",
            "Username",
            "Status",
            "Classification",
            "Approved for Auto-Clean",
            "Executable Path",
            "Classification Reason",
        ])
        for p in processes:
            writer.writerow([
                p.name,
                p.pid,
                f"{p.cpu_percent:.1f}",
                f"{p.ram_percent:.1f}",
                f"{p.ram_mb:.1f}",
                p.username,
                p.status,
                p.classification,
                "Yes" if p.is_approved else "No",
                p.exe_path,
                p.classification_reason,
            ])
    return target
