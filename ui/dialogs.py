"""Confirmation and result summary dialogs."""
from typing import List

from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
)

from leo_cleaner.process_manager import TerminationResult
from leo_cleaner.process_monitor import ProcessInfo


class ConfirmTerminationDialog(QDialog):
    def __init__(self, processes: List[ProcessInfo], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Confirm Graceful Termination")
        self.setMinimumWidth(520)

        layout = QVBoxLayout(self)
        header = QLabel(
            f"You are about to send a graceful termination signal to {len(processes)} third-party application(s):"
        )
        header.setWordWrap(True)
        layout.addWidget(header)

        list_widget = QListWidget()
        for p in processes:
            item = QListWidgetItem(
                f"{p.name} (PID: {p.pid}) — RAM: {p.ram_mb:.1f} MB | {p.exe_path}"
            )
            list_widget.addItem(item)
        layout.addWidget(list_widget)

        note = QLabel(
            "Unsaved work inside closed applications may be lost. LEO Windows Cleaner and protected Windows processes are excluded."
        )
        note.setWordWrap(True)
        layout.addWidget(note)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        confirm_btn = QPushButton("Terminate Selected")
        confirm_btn.setObjectName("DangerButton")
        confirm_btn.clicked.connect(self.accept)

        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(confirm_btn)
        layout.addLayout(btn_row)


class TerminationResultsDialog(QDialog):
    def __init__(self, results: List[TerminationResult], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Termination Summary")
        self.setMinimumWidth(540)

        layout = QVBoxLayout(self)
        succeeded = sum(1 for r in results if r.success)
        summary = QLabel(f"Completed: {succeeded} of {len(results)} process(es) exited gracefully.")
        layout.addWidget(summary)

        list_widget = QListWidget()
        for r in results:
            prefix = "[OK]" if r.success else "[FAILED]"
            list_widget.addItem(f"{prefix} {r.name} (PID {r.pid}) — {r.status}: {r.message}")
        layout.addWidget(list_widget)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        ok_btn = QPushButton("Close")
        ok_btn.setObjectName("PrimaryButton")
        ok_btn.clicked.connect(self.accept)
        btn_row.addWidget(ok_btn)
        layout.addLayout(btn_row)
