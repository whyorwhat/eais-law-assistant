"""Score a citation against the gold article IDs.

A citation scores 1 only if it names a gold article. A paragraph number after
the article, as in CO:323:4, is ignored, because the gold IDs are articles.
A letter suffix is part of the article number, so CO:336 never matches CO:336c.
"""
import re

PARAGRAPH = re.compile(r"^((?:CC|CO):\d+[a-z]*):\d+$")


def citation_score(gold_ids, prediction):
    article = PARAGRAPH.sub(r"\1", prediction.strip())
    return int(article in gold_ids.split("|"))
