from datetime import datetime
from pathlib import Path
import re
import zipfile
from lxml import etree

from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

from src.tools.weather_ui import weather_description


W_NS = "http" + "://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W_NS}


def w(tag: str) -> str:
    return f"{{{W_NS}}}{tag}"


def xml_bytes(root) -> bytes:
    return etree.tostring(
        root,
        xml_declaration=True,
        encoding="UTF-8",
        standalone="yes",
    )


def normalize_text(value: str) -> str:
    value = str(value or "")
    value = value.replace("->", " ")
    value = re.sub(
        r"^(main meal|side dish|drink|meal type|original item|replacement item|comment)\s*:\s*",
        "",
        value,
        flags=re.IGNORECASE,
    )
    value = re.sub(r"\s+", " ", value.strip()).lower()
    return value


def split_label_and_value(line: str):
    if ":" in line:
        label, value = line.split(":", 1)
        if label.strip().lower() in [
            "main meal",
            "side dish",
            "drink",
            "why it suits the weather",
            "why it suits the region",
        ]:
            return label.strip(), value.strip()

    return "", line.strip()


def parse_diabetic_review(review_text: str):
    prepared_text = re.sub(
        r"\s*(Meal Type:|Original item:|Replacement item:|Comment:)",
        r"\n\1",
        str(review_text or ""),
        flags=re.IGNORECASE,
    )

    changes = []
    current_meal_type = ""
    current_change = {}

    def push_current_change():
        nonlocal current_change

        if (
            current_change.get("meal_type")
            and current_change.get("original")
            and current_change.get("replacement")
        ):
            changes.append(
                {
                    "meal_type": current_change.get("meal_type", ""),
                    "original": current_change.get("original", ""),
                    "replacement": current_change.get("replacement", ""),
                    "comment": current_change.get("comment", ""),
                }
            )

        current_change = {}

    for raw_line in prepared_text.splitlines():
        line = raw_line.strip()

        if not line:
            continue

        if line.lower().startswith("meal type:"):
            push_current_change()
            current_meal_type = line.split(":", 1)[1].strip().title()
            continue

        if line.lower().startswith("original item:"):
            push_current_change()
            current_change = {
                "meal_type": current_meal_type,
                "original": line.split(":", 1)[1].strip(),
                "replacement": "",
                "comment": "",
            }
            continue

        if line.lower().startswith("replacement item:") and current_change:
            current_change["replacement"] = line.split(":", 1)[1].strip()
            continue

        if line.lower().startswith("comment:") and current_change:
            current_change["comment"] = line.split(":", 1)[1].strip()
            continue

    push_current_change()

    return changes


def get_change_for_line(line: str, changes: list, meal_type: str):
    label, value = split_label_and_value(line)
    clean_line = normalize_text(value)

    if not clean_line:
        return None

    if label.strip().lower() in [
        "why it suits the weather",
        "why it suits the region",
    ]:
        return None

    for change in changes:
        if change["meal_type"].lower() != meal_type.lower():
            continue

        original_clean = normalize_text(change["original"])
        replacement_clean = normalize_text(change["replacement"])

        if not original_clean:
            continue

        if (
            original_clean in [
                "no change required",
                "no unsafe ingredient identified",
            ]
            or replacement_clean == "no replacement required"
        ):
            continue

        if original_clean == clean_line or original_clean in clean_line:
            return change

    return None


def add_meal_section(document, title: str, meal_text: str, changes: list, meal_type: str, revisions: list):
    document.add_heading(title, level=2)

    pending_label = ""

    for raw_line in str(meal_text or "").splitlines():
        line = raw_line.strip()

        if not line:
            continue

        label, value = split_label_and_value(line)

        if label and not value:
            pending_label = label
            continue

        if pending_label and not label:
            label = pending_label
            value = line
            pending_label = ""

        if not value:
            value = line

        match_line = f"{label}: {value}" if label else value
        change = get_change_for_line(match_line, changes, meal_type)

        paragraph = document.add_paragraph()

        if label:
            label_run = paragraph.add_run(f"{label}: ")
            label_run.bold = True

        value_run = paragraph.add_run(value)

        if change:
            comment_text = change.get("comment", "").strip()
            if not comment_text:
                comment_text = "Diabetic-safe replacement suggested for better glucose control."

            if hasattr(document, "add_comment"):
                try:
                    document.add_comment(
                        [value_run],
                        comment_text,
                        author="Diabetic Review Agent",
                        initials="AI",
                    )
                except Exception:
                    pass

            revisions.append(
                {
                    "original": value,
                    "replacement": change["replacement"],
                }
            )

    if pending_label:
        paragraph = document.add_paragraph()
        paragraph.add_run(f"{pending_label}:").bold = True


def ensure_track_revisions(settings_root):
    if settings_root.find("w:trackRevisions", namespaces=NS) is None:
        settings_root.insert(0, etree.Element(w("trackRevisions")))


def next_change_id(doc_root):
    ids = []

    for element in doc_root.xpath(".//*[@w:id]", namespaces=NS):
        try:
            ids.append(int(element.get(w("id"))))
        except Exception:
            pass

    return max(ids, default=0) + 1


def make_deleted_text(text: str, change_id: int, author: str, when: str):
    deletion = etree.Element(w("del"))
    deletion.set(w("id"), str(change_id))
    deletion.set(w("author"), author)
    deletion.set(w("date"), when)

    run = etree.SubElement(deletion, w("r"))
    deleted_text = etree.SubElement(run, w("delText"))
    deleted_text.text = text

    return deletion


def make_inserted_text(text: str, change_id: int, author: str, when: str):
    insertion = etree.Element(w("ins"))
    insertion.set(w("id"), str(change_id))
    insertion.set(w("author"), author)
    insertion.set(w("date"), when)

    run = etree.SubElement(insertion, w("r"))

    run_properties = etree.SubElement(run, w("rPr"))

    etree.SubElement(run_properties, w("b"))

    underline = etree.SubElement(run_properties, w("u"))
    underline.set(w("val"), "single")

    color = etree.SubElement(run_properties, w("color"))
    color.set(w("val"), "008000")

    shading = etree.SubElement(run_properties, w("shd"))
    shading.set(w("val"), "clear")
    shading.set(w("color"), "auto")
    shading.set(w("fill"), "D9EAD3")

    inserted_text = etree.SubElement(run, w("t"))
    inserted_text.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    inserted_text.text = " " + text

    return insertion



def replace_single_text_node_with_tracking(text_node, old: str, new: str, change_id: int, author: str, when: str):
    text_value = text_node.text or ""

    if old not in text_value:
        return change_id, False

    before, after = text_value.split(old, 1)

    parent_run = text_node.getparent()
    run_parent = parent_run.getparent()

    if parent_run is None or run_parent is None:
        return change_id, False

    index = run_parent.index(parent_run)
    run_properties = parent_run.find("w:rPr", namespaces=NS)

    def make_plain_run(value: str):
        run = etree.Element(w("r"))

        if run_properties is not None:
            run.append(etree.fromstring(etree.tostring(run_properties)))

        text_el = etree.SubElement(run, w("t"))
        text_el.text = value

        return run

    replacement_nodes = []

    if before:
        replacement_nodes.append(make_plain_run(before))

    replacement_nodes.append(make_deleted_text(old, change_id, author, when))
    change_id += 1

    replacement_nodes.append(make_inserted_text(new, change_id, author, when))
    change_id += 1

    if after:
        replacement_nodes.append(make_plain_run(after))

    for node in reversed(replacement_nodes):
        run_parent.insert(index, node)

    run_parent.remove(parent_run)

    return change_id, True


def apply_true_track_changes(docx_path: Path, revisions: list):
    if not revisions:
        return

    author = "Diabetic Review Agent"
    when = datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    temp_path = docx_path.with_suffix(".tmp.docx")

    with zipfile.ZipFile(docx_path, "r") as zin:
        doc_root = etree.fromstring(zin.read("word/document.xml"))

        settings_name = "word/settings.xml"
        if settings_name in zin.namelist():
            settings_root = etree.fromstring(zin.read(settings_name))
        else:
            settings_root = etree.Element(w("settings"), nsmap={"w": W_NS})

        ensure_track_revisions(settings_root)

        change_id = next_change_id(doc_root)

        for revision in revisions:
            old = revision["original"]
            new = revision["replacement"]

            for text_node in doc_root.xpath(".//w:t", namespaces=NS):
                change_id, applied = replace_single_text_node_with_tracking(
                    text_node,
                    old,
                    new,
                    change_id,
                    author,
                    when,
                )

                if applied:
                    break

        overrides = {
            "word/document.xml": xml_bytes(doc_root),
            settings_name: xml_bytes(settings_root),
        }

        with zipfile.ZipFile(temp_path, "w", zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                name = info.filename

                if name in overrides:
                    zout.writestr(name, overrides[name])
                else:
                    zout.writestr(name, zin.read(name))

            if settings_name not in zin.namelist():
                zout.writestr(settings_name, overrides[settings_name])

    temp_path.replace(docx_path)


def create_document(
    noon_meals: str,
    night_meals: str,
    diabetic_review: str,
    weather: dict | None = None,
    climate_insight: str = "",
):
    output_dir = Path("outputs")
    output_dir.mkdir(parents=True, exist_ok=True)

    document_path = output_dir / "weather_meal_plan.docx"

    document = Document()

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
        location = weather.get("location", {})

        document.add_heading("Location Details", level=2)
        document.add_paragraph(f"Country: {location.get('country', '')}")
        document.add_paragraph(f"State / Region: {location.get('region', '')}")
        document.add_paragraph(f"City / Area: {location.get('city', '')}")

        document.add_heading("Weather Summary", level=2)
        document.add_paragraph(f"Temperature: {weather.get('temperature', '')} C")
        document.add_paragraph(f"Humidity: {weather.get('humidity', '')}%")
        document.add_paragraph(f"Wind Speed: {weather.get('wind_speed', '')} km/h")
        document.add_paragraph(
            f"Weather Condition: {weather_description(weather.get('weather_code', ''))}"
        )

    if climate_insight:
        document.add_heading("Climate Insight", level=2)
        document.add_paragraph(climate_insight)

    changes = parse_diabetic_review(diabetic_review)
    revisions = []

    add_meal_section(
        document,
        "Section 1: Noon Meal Suggestions",
        noon_meals,
        changes,
        "Noon",
        revisions,
    )

    add_meal_section(
        document,
        "Section 2: Night Meal Suggestions",
        night_meals,
        changes,
        "Night",
        revisions,
    )

    document.save(document_path)

    apply_true_track_changes(document_path, revisions)

    return str(document_path)
