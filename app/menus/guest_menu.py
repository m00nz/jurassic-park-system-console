from app.menu_engine import Menu


TOURIST_AREAS = [
    (
        "guest_area",
        "Guest Area",
        (
            "The Guest Area serves as the main hub for all visitors\n"
            "to Jurassic Park. Amenities include the Visitor Center,\n"
            "gift shop, restaurant, and orientation theater.\n"
            "\n"
            "Guided tours depart from the main rotunda every hour.\n"
            "Please remain within designated visitor pathways at\n"
            "all times."
        ),
    ),
    (
        "lagoon",
        "Lagoon",
        (
            "The Jurassic Park Lagoon is home to our aquatic\n"
            "exhibits. Observe prehistoric marine life from the\n"
            "safety of the underwater viewing gallery.\n"
            "\n"
            "Feeding demonstrations occur daily at 11:00 and 15:00.\n"
            "Swimming is strictly prohibited."
        ),
    ),
    (
        "interactive_park",
        "Interactive Park",
        (
            "The Interactive Park offers hands-on educational\n"
            "experiences for visitors of all ages. Touch fossils,\n"
            "participate in simulated dig sites, and learn about\n"
            "the science behind de-extinction.\n"
            "\n"
            "The hatchery viewing window provides live observation\n"
            "of the incubation process."
        ),
    ),
    (
        "guided_tour_park",
        "Guided Tour Park",
        (
            "Board one of our automated Ford Explorer tour vehicles\n"
            "for a guided journey through multiple dinosaur enclosures.\n"
            "The electric rail system ensures a safe and controlled\n"
            "viewing experience.\n"
            "\n"
            "Tour duration: approximately 2 hours.\n"
            "Vehicles depart every 30 minutes."
        ),
    ),
    (
        "scientific_research",
        "Scientific Research (Public Exhibit)",
        (
            "The public wing of our Scientific Research facility\n"
            "showcases the breakthroughs that made Jurassic Park\n"
            "possible. View the genetics laboratory through\n"
            "observation windows and learn about DNA extraction\n"
            "from amber-preserved specimens.\n"
            "\n"
            "Note: Access beyond the observation deck requires\n"
            "authorized personnel clearance."
        ),
    ),
]


class TouristAreasMenu(Menu):
    title = "TOURIST AREAS"

    def render(self, ctx):
        lines = [
            "TOURIST AREAS",
            "═" * 50,
            "",
        ]
        for i, (_, name, _) in enumerate(TOURIST_AREAS, 1):
            lines.append(f"  {i}. {name}")
        lines.append("  0. Back")
        lines.append("")
        return "\n".join(lines)

    def get_prompt(self, ctx):
        return "Select area: "

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "back"
        try:
            idx = int(choice) - 1
            if 0 <= idx < len(TOURIST_AREAS):
                return AreaDescriptionMenu(TOURIST_AREAS[idx])
        except ValueError:
            pass
        return None


class AreaDescriptionMenu(Menu):
    title = "AREA INFO"

    def __init__(self, area_tuple):
        self.area_key, self.area_name, self.description = area_tuple

    def render(self, ctx):
        lines = [
            self.area_name.upper(),
            "─" * 50,
            "",
            self.description,
            "",
            "  0. Back",
            "",
        ]
        return "\n".join(lines)

    def handle_input(self, choice, ctx):
        if choice == "0":
            return "back"
        return None
