import json
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
LAWS = [
    ("CC", "Swiss Civil Code", "SR210_CC_en_20260701.xml"),
    ("CO", "Code of Obligations", "SR220_CO_en_20261001.xml"),
]
BLOCKS = {"p", "num", "paragraph", "item", "listIntroduction", "br", "proviso"}


def xml_text(node):
    text = node.text or ""
    for child in node:
        if child.tag != "authorialNote":
            part = xml_text(child)
            if child.tag in BLOCKS:
                part = f" {part} "
            text += part
        # Keep the text after each child, even after a skipped footnote.
        text += child.tail or ""
    return text


def articles(node, code, path):
    number = node.find("num")
    label = " ".join(xml_text(number).split()) if number is not None else ""

    if node.tag == "article":
        # The baseline searches the body alone, so keep the article label separate.
        parts = [xml_text(child) for child in node if child.tag != "num"]
        body = " ".join(" ".join(parts).split())
        if body == "Repealed" or not any(char.isalpha() for char in body):
            return

        eid = node.attrib["eId"]
        identifier = eid
        if eid.startswith("art_"):
            # Main articles use the printed number. Transitional articles keep their scope.
            identifier = label.removeprefix("Art. ").replace(" ", "")
        yield {
            "id": f"{code}:{identifier}",
            "source_eid": eid,
            "body": body,
            "heading_path": [*path, label],
        }
        return

    heading = node.find("heading")
    if heading is not None:
        title = " ".join(xml_text(heading).split())
        if title:
            # Extend the heading path for this branch only.
            path = [*path, f"{label} {title}".strip()]
    for child in node:
        if child.tag not in {"num", "heading", "authorialNote"}:
            yield from articles(child, code, path)


def main():
    records = []
    for code, name, filename in LAWS:
        root = ET.parse(ROOT / "data/laws" / filename).getroot()
        # Strip XML namespaces so tags can be matched by name.
        for element in root.iter():
            element.tag = element.tag.split("}")[-1]
        records.extend(articles(root.find(".//body"), code, [name]))
    assert len({r["id"] for r in records}) == len(records), "Duplicate article ID"
    with (ROOT / "data/articles.jsonl").open("w", encoding="utf-8") as out:
        for record in records:
            print(json.dumps(record, ensure_ascii=False), file=out)


if __name__ == "__main__":
    main()
