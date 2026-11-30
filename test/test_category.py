import unittest
from unittest.mock import MagicMock, patch

from gdo.category.GDO_Category import GDO_Category
from gdo.category.method.edit import edit


class CategoryTest(unittest.TestCase):
    def test_parent_validation_rejects_cycles_and_missing_parents(self):
        parents = {'1': None, '2': '1', '3': '2'}
        self.assertTrue(edit.parent_is_valid(parents, '3', '1'))
        self.assertTrue(edit.parent_is_valid(parents, '3', None))
        self.assertFalse(edit.parent_is_valid(parents, '1', '3'))
        self.assertFalse(edit.parent_is_valid(parents, '1', 'missing'))
        self.assertFalse(edit.parent_is_valid({'1': '2', '2': '1'}, None, '1'))

    def test_permission_rechecks_staff_before_cached_access(self):
        user = MagicMock()
        user.is_staff.return_value = False
        method = edit.__new__(edit)
        self.assertFalse(method.has_permission(user, display_error=False))

    def test_display_name_uses_language_module(self):
        category = MagicMock()
        category.is_persisted.return_value = True
        category.get_id.return_value = '42'
        category.gdo_val.return_value = 'stablekey'
        with patch('gdo.category.GDO_Category.Application.get_lang_iso', return_value='de'), \
             patch('gdo.category.GDO_Category.GDO_LangText.lookup', return_value='Bücher') as lookup:
            self.assertEqual('Bücher', GDO_Category.render_name(category))
        lookup.assert_called_once_with('category', 'stablekey', 'de')

    def test_missing_translation_falls_back_to_stable_name(self):
        category = MagicMock()
        category.is_persisted.return_value = True
        category.get_id.return_value = '42'
        category.gdo_val.return_value = 'books'
        with patch('gdo.category.GDO_Category.Application.get_lang_iso', return_value='de'), \
             patch('gdo.category.GDO_Category.GDO_LangText.lookup', return_value=None):
            self.assertEqual('books', GDO_Category.render_name(category))
