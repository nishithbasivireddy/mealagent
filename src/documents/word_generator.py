from datetime import datetime
from pathlib import Path
import re

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from src.tools.weather_ui import weather_description


def parse_diabetic_review(review_text: str):

    pattern = re.compile(
        r"Original ingredient:\s*(.*?)\s*"
        r"Replacement ingredient:\s*(.*?)\s*"
        r"Comment:\s*(.*?)(?=\n\s*\d+\.|\Z)",
        re.DOTALL | re.IGNORECASE,
    )

    changes = []

    for match in pattern.finditer(review_text):

        original = re.sub(
            r"\s+",
            " ",
            match.group(1).strip(),
        )

        replacement = re.sub(
            r"\s+",
            " ",
            match.group(2).strip(),
        )

        comment = re.sub(
            r"\s+",
            " ",
            match.group(3).strip(),
        )

        if original and replacement:
            changes.append(
                {
                    "original": original,
                    "replacement": replacement,
                    "comment": comment,
                }
            )

    return changes


def add_word_comment(document, run, comment_text: str):

    if hasattr(document, "add_comment"):

        try:
            document.add_comment(
                [run],
                comment_text,
                author="Diabetic Review Agent",
                initials="AI",
            )

            return True

        except Exception:
            return False

    return False


def add_multiline_text(document, text: str):

    for line in text.splitlines():

        clean_line = line.strip()

        if clean_line:
            document.add_paragraph(
                clean_line
            )


def create_document(
    noon_meals: str,
    night_meals: str,
    diabetic_review: str,
    weather: dict | None = None,
    climate_insight: str = "",
):

    output_dir = Path("outputs")

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    document_path = (
        output_dir /
        "weather_meal_plan.docx"
    )

    document = Document()

    # Base document styling
    section = document.sections[0]
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.8)
    section.right_margin = Inches(0.8)

    normal_style = document.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(10)

    title = document.add_heading(
        "Weather-Based Regional Meal Recommendation Report",
        level=1,
    )
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    generated = document.add_paragraph(
        f"Generated On: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    generated.alignment = WD_ALIGN_PARAGRAPH.CENTER

    document.add_paragraph("")

    if weather:

        location = weather.get(
            "location",
            {}
        )

        document.add_heading(
            "Location Details",
            level=2,
        )

        document.add_paragraph(
            f"Country: {location.get('country', '')}"
        )

        document.add_paragraph(
            f"State / Region: {location.get('region', '')}"
        )

        document.add_paragraph(
            f"City / Area: {location.get('city', '')}"
        )

        document.add_heading(
            "Weather Summary",
            level=2,
        )

        document.add_paragraph(
            f"Temperature: {weather.get('temperature', '')} C"
        )

        document.add_paragraph(
            f"Humidity: {weather.get('humidity', '')}%"
        )

        document.add_paragraph(
            f"Wind Speed: {weather.get('wind_speed', '')} km/h"
        )

        document.add_paragraph(
            f"Weather Condition: {weather_description(weather.get('weather_code', ''))}"
        )

    if climate_insight:

        document.add_heading(
            "Climate Insight",
            level=2,
        )

        document.add_paragraph(
            climate_insight
        )

    document.add_heading(
        "Section 1: Noon Meal Suggestions",
        level=2,
    )

    add_multiline_text(
        document,
        noon_meals,
    )

    document.add_heading(
        "Section 2: Night Meal Suggestions",
        level=2,
    )

    add_multiline_text(
        document,
        night_meals,
    )

    document.add_heading(
        "Diabetic-Safe Track Change Review",
        level=2,
    )

    changes = parse_diabetic_review(
        diabetic_review
    )

    if changes:

        for index, change in enumerate(
            changes,
            start=1,
        ):

            document.add_paragraph(
                f"Change {index}"
            )

            original_para = document.add_paragraph()

            original_para.add_run(
                "Original ingredient: "
            ).bold = True

            original_run = original_para.add_run(
                change["original"]
            )

            original_run.font.strike = True

            comment_added = add_word_comment(
                document,
                original_run,
                change["comment"],
            )

            replacement_para = document.add_paragraph()

            replacement_para.add_run(
                "Replacement ingredient: "
            ).bold = True

            replacement_para.add_run(
                change["replacement"]
            )

            comment_para = document.add_paragraph()

            comment_para.add_run(
                "Comment: "
            ).bold = True

            comment_para.add_run(
                change["comment"]
            )

            if comment_added:
                document.add_paragraph(
                    "Word review comment added to the struck ingredient."
                )

    else:

        document.add_paragraph(
            diabetic_review
        )

    document.save(
        document_path
    )

    return str(
        document_path
    )


