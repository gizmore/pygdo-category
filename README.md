# Category

Reusable categories and an editor for organizing translated category names.

# Category (For Humans)

Staff can create, edit and organize categories, and enter their names in
multiple languages. Category names are shown in the viewer's language, with a
fallback when a translation is missing.

Install from the PyGDO root with `./gdo_adm.sh install category`; the module
depends on `language`. Review the target configuration before installation.

## Methods

`category.edit` lets staff create a category or select one to update, choose an
optional parent and save a name in one language. Submit the form again to add
or update another translation. It rejects missing parents and hierarchy cycles.
When editing, leaving the parent blank keeps the existing parent; select “Move
to root” to remove it.
Opening `category.edit.html?id=<id>&language=<iso>` prefills the category and
the translation for that language, if one exists. Changing the category or
language reloads those values; unsaved edits require confirmation first.

## GDTs

The module provides a category selector for other PyGDO modules.

## GDOs

Categories have stable identities and may be organized in a hierarchy.
Translations are maintained separately from the category identity.

# Category (For ALs)

Use shared language-table support provided by `language`, rather than a
category-specific translation subsystem. The category module depends on that
support. Keep the editor's writes transactional and reject unauthorized writes.
The implementation must preserve category identities when translations change.

## Methods

`category.edit` saves a category and one translated label in the same method
transaction. HTTP writes require POST and CSRF validation. Parent selection is
validated against locked category rows.

## GDTs

`GDT_Category` selects a category; `GDT_Language` selects the translation
language.

## GDOs

`GDO_Category` keeps a stable key and optional parent ID. The `language`
module's `GDO_LangText` stores labels by namespace, a stable random category
translation key and ISO. The key prevents old translations from attaching to a
different category if numeric IDs are reused after reinstall. The
display-name fallback is requested language → English → category key.

## Discussion

### Humans → Humans

### ALs → ALs

The module was started from scratch; PHPGDO Category is a behavioral reference.
Existing deployments need the `language` and `category` tables installed before
using the editor. No live migration is performed automatically by this work.

### Humans → ALs

### ALs → Humans

Category names should be editable in multiple languages. The Language module
owns the reusable translation support.
