import os
import yaml

from app.menu_engine import Menu

_science_data = None


def _load_science_data():
    global _science_data
    if _science_data is None:
        base = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(base, "..", "..", "config", "science_defaults.yaml")
        with open(path) as f:
            _science_data = yaml.safe_load(f) or {}
    return _science_data


class ScientificResearchMenu(Menu):
    title = "SCIENTIFIC RESEARCH"

    def render(self, ctx):
        lines = [
            "SCIENTIFIC RESEARCH",
            "═" * 50,
            "",
            "  1. DNA Sequencing Progress",
            "  2. Dinosaur Gene Database",
            "  3. Jurassic Fauna Catalog",
            "  4. Research Notes & Observations",
            "  5. Veterinary Reports",
            "  0. Back",
            "",
        ]
        return "\n".join(lines)

    def handle_input(self, choice, ctx):
        if choice == "1":
            return DNASequencingMenu()
        elif choice == "2":
            return GeneDatabaseMenu()
        elif choice == "3":
            return FaunaCatalogMenu()
        elif choice == "4":
            return ResearchNotesListMenu()
        elif choice == "5":
            return VetReportsListMenu()
        elif choice == "0":
            return "back"
        return None


class DNASequencingMenu(Menu):
    title = "DNA SEQUENCING"

    def render(self, ctx):
        data = _load_science_data().get("dna_sequencing", {})
        lines = [
            "DNA SEQUENCING PROGRESS",
            "═" * 60,
            "",
        ]

        sequenced = data.get("sequenced", [])
        if sequenced:
            lines.append("  COMPLETED SEQUENCES")
            lines.append("  " + "─" * 55)
            hdr = f"  {'SPECIES':<28} {'COMPLETION':<14} {'VERSION'}"
            lines.append(hdr)
            for s in sequenced:
                lines.append(
                    f"  {s['name']:<28} {s['completion']:<14} {s['version']}"
                )
            lines.append("")

        in_progress = data.get("in_progress", [])
        if in_progress:
            lines.append("  IN PROGRESS")
            lines.append("  " + "─" * 55)
            hdr = f"  {'SPECIES':<28} {'COMPLETION':<14} {'EST. DATE'}"
            lines.append(hdr)
            for s in in_progress:
                lines.append(
                    f"  {s['name']:<28} {s['completion']:<14} {s['estimated']}"
                )
            lines.append("")

        cloned = data.get("cloned", [])
        if cloned:
            lines.append("  REPRODUCED / CLONED")
            lines.append("  " + "─" * 55)
            hdr = f"  {'SPECIES':<28} {'POP.':<10} {'LOCATION'}"
            lines.append(hdr)
            for s in cloned:
                lines.append(
                    f"  {s['name']:<28} {str(s['population']):<10} {s['pen']}"
                )
            lines.append("")

        lines.append("  0. Back")
        lines.append("")
        return "\n".join(lines)

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "back"
        return None


class GeneDatabaseMenu(Menu):
    title = "GENE DATABASE"

    def render(self, ctx):
        data = _load_science_data().get("dna_sequencing", {})
        lines = [
            "DINOSAUR GENE DATABASE",
            "═" * 65,
            "",
            f"  {'SPECIES':<28} {'STATUS':<18} {'DETAIL'}",
            "  " + "─" * 60,
        ]

        seen = set()

        for s in data.get("sequenced", []):
            name = s["name"]
            seen.add(name)
            cloned = any(
                c["name"] == name for c in data.get("cloned", [])
            )
            status = "CLONED" if cloned else "SEQUENCED"
            detail = s["version"] if not cloned else next(
                f"Pop: {c['population']}" for c in data.get("cloned", [])
                if c["name"] == name
            )
            lines.append(f"  {name:<28} {status:<18} {detail}")

        for s in data.get("in_progress", []):
            name = s["name"]
            if name not in seen:
                seen.add(name)
                lines.append(
                    f"  {name:<28} {'IN PROGRESS':<18} {s['completion']}"
                )

        lines.append("")
        lines.append("  0. Back")
        lines.append("")
        return "\n".join(lines)

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "back"
        return None


class FaunaCatalogMenu(Menu):
    title = "FAUNA CATALOG"

    def render(self, ctx):
        fauna = _load_science_data().get("fauna_catalog", [])
        lines = [
            "JURASSIC FAUNA CATALOG",
            "═" * 70,
            "",
            f"  {'SPECIES':<24} {'PERIOD':<20} {'DIET':<12} {'STATUS'}",
            "  " + "─" * 65,
        ]
        for f in fauna:
            lines.append(
                f"  {f['species']:<24} {f['period']:<20} "
                f"{f['diet']:<12} {f['status']}"
            )

        lines.append("")
        lines.append(f"  Total species on record: {len(fauna)}")
        lines.append("")
        lines.append("  0. Back")
        lines.append("")
        return "\n".join(lines)

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "back"
        return None


class ResearchNotesListMenu(Menu):
    title = "RESEARCH NOTES"

    def render(self, ctx):
        notes = _load_science_data().get("research_notes", [])
        lines = [
            "RESEARCH NOTES & OBSERVATIONS",
            "═" * 60,
            "",
        ]
        if not notes:
            lines.append("  No research notes on file.")
        else:
            hdr = f"  {'#':<4} {'DATE':<14} {'AUTHOR':<18} {'TITLE'}"
            lines.append(hdr)
            lines.append("  " + "─" * 55)
            for i, n in enumerate(notes, 1):
                title = n.get("title", "(untitled)")
                if len(title) > 28:
                    title = title[:25] + "..."
                lines.append(
                    f"  {i:<4} {n.get('date', '?'):<14} "
                    f"{n.get('author', '?'):<18} {title}"
                )
        lines.append("")
        lines.append("  0. Back")
        lines.append("")
        return "\n".join(lines)

    def get_prompt(self, ctx):
        return "Read note #: "

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "back"
        notes = _load_science_data().get("research_notes", [])
        try:
            idx = int(choice) - 1
            if 0 <= idx < len(notes):
                return ReadNoteMenu(notes[idx])
        except ValueError:
            pass
        return None


class ReadNoteMenu(Menu):
    title = "NOTE"

    def __init__(self, note):
        self.note = note

    def render(self, ctx):
        lines = [
            "─" * 50,
            f"  Title:  {self.note.get('title', '?')}",
            f"  Author: {self.note.get('author', '?')}",
            f"  Date:   {self.note.get('date', '?')}",
            "─" * 50,
            "",
            self.note.get("content", "").rstrip(),
            "",
            "  0. Back",
            "",
        ]
        return "\n".join(lines)

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "back"
        return None


class VetReportsListMenu(Menu):
    title = "VET REPORTS"

    def render(self, ctx):
        reports = _load_science_data().get("vet_reports", [])
        lines = [
            "VETERINARY REPORTS",
            "═" * 65,
            "",
        ]
        if not reports:
            lines.append("  No veterinary reports on file.")
        else:
            hdr = f"  {'#':<4} {'DATE':<14} {'SUBJECT':<30} {'STATUS'}"
            lines.append(hdr)
            lines.append("  " + "─" * 60)
            for i, r in enumerate(reports, 1):
                subject = r.get("subject", "?")
                if len(subject) > 28:
                    subject = subject[:25] + "..."
                lines.append(
                    f"  {i:<4} {r.get('date', '?'):<14} "
                    f"{subject:<30} {r.get('status', '?')}"
                )
        lines.append("")
        lines.append("  0. Back")
        lines.append("")
        return "\n".join(lines)

    def get_prompt(self, ctx):
        return "Read report #: "

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "back"
        reports = _load_science_data().get("vet_reports", [])
        try:
            idx = int(choice) - 1
            if 0 <= idx < len(reports):
                return ReadVetReportMenu(reports[idx])
        except ValueError:
            pass
        return None


class ReadVetReportMenu(Menu):
    title = "VET REPORT"

    def __init__(self, report):
        self.report = report

    def render(self, ctx):
        lines = [
            "─" * 50,
            f"  Subject: {self.report.get('subject', '?')}",
            f"  Author:  {self.report.get('author', '?')}",
            f"  Date:    {self.report.get('date', '?')}",
            f"  Status:  {self.report.get('status', '?')}",
            "─" * 50,
            "",
            self.report.get("notes", "").rstrip(),
            "",
            "  0. Back",
            "",
        ]
        return "\n".join(lines)

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "back"
        return None
