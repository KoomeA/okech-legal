"""Rich-text configuration shared by models that store editor HTML.

The same extension list drives both the editor toolbar and the nh3
sanitiser, so the stored HTML can only contain what the editor produces.
"""

from django_prose_editor.fields import ProseEditorField

ARTICLE_EXTENSIONS = {
    "Bold": True,
    "Italic": True,
    "Underline": True,
    "Strike": True,
    "Subscript": True,
    "Superscript": True,
    "Heading": {"levels": [2, 3, 4]},
    "BulletList": True,
    "OrderedList": True,
    "ListItem": True,
    "Blockquote": True,
    "HorizontalRule": True,
    "HardBreak": True,
    "Link": {"enableTarget": True, "protocols": ["http", "https", "mailto", "tel"]},
    "Table": True,
    "TableRow": True,
    "TableHeader": True,
    "TableCell": True,
    "History": True,
    "SpecialCharacters": True,
}

SIMPLE_EXTENSIONS = {
    "Bold": True,
    "Italic": True,
    "BulletList": True,
    "OrderedList": True,
    "ListItem": True,
    "HardBreak": True,
    "Link": {"enableTarget": True, "protocols": ["http", "https", "mailto", "tel"]},
    "History": True,
}


def RichTextField(*args, simple=False, **kwargs):  # noqa: N802 - behaves like a field class
    extensions = SIMPLE_EXTENSIONS if simple else ARTICLE_EXTENSIONS
    return ProseEditorField(*args, extensions=extensions, sanitize=True, **kwargs)
