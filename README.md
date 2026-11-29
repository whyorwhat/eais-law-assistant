# EAIS law assistant

This system answers legal questions about Swiss private law by retrieving articles of the Civil Code and the Code of Obligations and writing a short answer that cites them. The experiment is described in [project-proposal.md](project-proposal.md).

## Law versions

We use the English versions of both acts that were in force on 27 November 2026, as published on [Fedlex](https://www.fedlex.admin.ch). We downloaded them that day as Akoma Ntoso XML and never edit them.

| Act | SR | Language | Version (in force from) | File |
|---|---|---|---|---|
| Swiss Civil Code | 210 | English | 1 July 2026 | [data/laws/SR210_CC_en_20260701.xml](data/laws/SR210_CC_en_20260701.xml) |
| Code of Obligations | 220 | English | 1 October 2026 | [data/laws/SR220_CO_en_20261001.xml](data/laws/SR220_CO_en_20261001.xml) |

- English is not an official language of Switzerland. The English texts are translations for information and have no legal force. The binding versions are the German, French and Italian ones.
- Fedlex has already published newer versions in German, French and Italian only: the Civil Code as of 1 January 2027 and the Code of Obligations as of 1 July 2027. We don't use them, and our gold articles refer to the versions above.

To download the same files again:

```sh
curl -o data/laws/SR210_CC_en_20260701.xml https://fedlex.data.admin.ch/filestore/fedlex.data.admin.ch/eli/cc/24/233_245_233/20260701/en/xml/fedlex-data-admin-ch-eli-cc-24-233_245_233-20260701-en-xml.xml
curl -o data/laws/SR220_CO_en_20261001.xml https://fedlex.data.admin.ch/filestore/fedlex.data.admin.ch/eli/cc/27/317_321_377/20261001/en/xml/fedlex-data-admin-ch-eli-cc-27-317_321_377-20261001-en-xml.xml
shasum -a 256 data/laws/*.xml

```

## Article collection and question drafting

Run `python3 scripts/build_articles.py` from the repository root to rebuild
`data/articles.jsonl` from the pinned XML. Each line has an article ID, the
source XML identifier, the body for baseline retrieval, and an ordered heading
path for version B. Main article IDs use the printed citation because some XML
identifiers are duplicated or disagree with the printed article number.
Final and transitional provisions keep their scoped XML identifiers.
Editorial footnotes, empty provisions, and repeal-only placeholders are omitted.

In `data/question_draft.csv`, each author fills their assigned rows using
everyday English and records the source URL that inspired the scenario.
Enter the exact corpus IDs of all articles accepted as correct, separated by
a vertical bar if there are several. The other author checks the question and
IDs against the pinned law and sets review_status to reviewed or revise.
Resolve disagreements or replace the case before freezing the split.
