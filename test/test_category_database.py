import os
from unittest.mock import patch

from gdo.base.Application import Application
from gdo.base.Render import Mode
from gdo.category.GDO_Category import GDO_Category
from gdo.category.method.edit import edit
from gdo.core.GDO_User import GDO_User
from gdo.core.GDO_Permission import GDO_Permission
from gdo.core.connector.Bash import Bash
from gdo.core.GDO_Session import GDO_Session
from gdo.form.GDT_CSRF import GDT_CSRF
from gdo.install.Installer import Installer
from gdo.language.GDO_LangText import GDO_LangText
from gdotest.TestUtil import GDOTestCase, WebPlug, cli_gizmore, install_module, reinstall_module, web_plug

_csrf_validate = GDT_CSRF.validate


def strict_csrf(field, value):
    with patch.object(Application, 'is_unit_test', return_value=False):
        return _csrf_validate(field, value)


class CategoryDatabaseTest(GDOTestCase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        Application.init(os.path.dirname(__file__) + '/../../../')
        Application.init_cli()
        reinstall_module('category')

    async def test_install_includes_language_table(self):
        with patch.object(Installer, 'install_gdo', wraps=Installer.install_gdo) as install:
            reinstall_module('category')
        install.assert_any_call(GDO_LangText)

    async def test_reused_category_id_does_not_inherit_old_translations(self):
        original = GDO_Category.blank({'cat_name': 'old_identity'}).insert()
        old_id = original.get_id()
        old_key = original.gdo_val('cat_translation_key')
        GDO_LangText.put('category', old_key, 'en', 'Old translation')
        original.delete()
        replacement = GDO_Category.blank({'cat_id': old_id, 'cat_name': 'new_identity'}).insert()
        self.assertNotEqual(old_key, replacement.gdo_val('cat_translation_key'))
        self.assertIsNone(GDO_LangText.lookup('category', replacement.gdo_val('cat_translation_key'), 'en'))

    async def test_language_records_are_unique_namespaced_and_support_fallback(self):
        GDO_LangText.put('test_category_lang', 'record', 'en', 'First')
        GDO_LangText.put('test_category_lang', 'record', 'en', 'Revised')
        GDO_LangText.put('test_other_lang', 'record', 'en', 'Other')
        GDO_LangText.put('test_category_lang', 'record', 'de', 'Deutsch')
        self.assertEqual('Deutsch', GDO_LangText.lookup('test_category_lang', 'record', 'de'))
        self.assertEqual('Revised', GDO_LangText.lookup('test_category_lang', 'record', 'fr'))
        self.assertEqual('Other', GDO_LangText.lookup('test_other_lang', 'record', 'en'))
        self.assertEqual(1, int(GDO_LangText.table().select('COUNT(*)').where(
            "lt_namespace='test_category_lang' AND lt_key='record' AND lt_iso='en'"
        ).exec().fetch_val()))

    async def test_staff_creates_category_with_translation(self):
        user = cli_gizmore()
        Application.set_current_user(user)
        method = edit().env_user(user).env_server(Bash.get_server()).env_mode(Mode.render_cli)
        method.input('cat_name', 'test_books').input('language', 'de').input('translation', 'Bücher')
        with patch.object(Application, 'IS_HTTP', False), \
             patch.object(GDO_User, 'is_staff', return_value=True), \
             patch.object(GDO_Permission, 'has_permission', return_value=True):
            await method.execute()
        category = GDO_Category.table().get_by('cat_name', 'test_books')
        self.assertIsNotNone(category)
        self.assertEqual('Bücher', GDO_LangText.lookup('category', category.gdo_val('cat_translation_key'), 'de'))
        update = edit().env_user(user).env_server(Bash.get_server()).env_mode(Mode.render_cli)
        update.input('id', category.get_id()).input('cat_name', 'test_books')
        update.input('language', 'en').input('translation', 'Books')
        with patch.object(Application, 'IS_HTTP', False), \
             patch.object(GDO_User, 'is_staff', return_value=True), \
             patch.object(GDO_Permission, 'has_permission', return_value=True):
            await update.execute()
        self.assertEqual('Books', GDO_LangText.lookup('category', category.gdo_val('cat_translation_key'), 'en'))
        self.assertEqual('Bücher', GDO_LangText.lookup('category', category.gdo_val('cat_translation_key'), 'de'))

    async def test_translation_failure_rolls_back_category_creation(self):
        user = cli_gizmore()
        Application.set_current_user(user)
        Application.request_method('POST')
        method = edit().env_user(user).env_server(Bash.get_server()).env_mode(Mode.render_cli)
        method.input('cat_name', 'rollback_books').input('language', 'en').input('translation', 'Books')
        with patch.object(Application, 'IS_HTTP', False), \
             patch.object(GDO_User, 'is_staff', return_value=True), \
             patch.object(GDO_Permission, 'has_permission', return_value=True), \
             patch.object(GDO_LangText, 'put', side_effect=RuntimeError('translation failed')):
            with self.assertRaisesRegex(RuntimeError, 'translation failed'):
                await method.execute()
        self.assertIsNone(GDO_Category.table().get_by('cat_name', 'rollback_books'))

    async def test_editor_rejects_nonstaff(self):
        user = cli_gizmore()
        Application.set_current_user(user)
        method = edit().env_user(user).env_server(Bash.get_server()).env_mode(Mode.render_cli)
        method.input('cat_name', 'forbidden_books').input('language', 'en').input('translation', 'Books')
        with patch.object(Application, 'IS_HTTP', False), \
             patch.object(GDO_User, 'is_staff', return_value=False), \
             patch.object(GDO_Permission, 'has_permission', return_value=False):
            await method.execute()
        self.assertIsNone(GDO_Category.table().get_by('cat_name', 'forbidden_books'))

    async def test_web_get_and_invalid_csrf_do_not_write(self):
        from bs4 import BeautifulSoup
        from urllib.parse import urlencode
        install_module('icon_fa')
        previous = WebPlug.COOKIES.copy()
        try:
            WebPlug.COOKIES = {'GDO': GDO_Session.for_user(cli_gizmore()).cookie_value()}
            fields = {'cat_name': 'web_books', 'language': 'en', 'translation': 'Books', 'save': '1'}
            with patch.object(GDO_User, 'is_staff', return_value=True), \
                 patch.object(GDO_Permission, 'has_permission', return_value=True), \
                 patch.object(GDT_CSRF, 'validate', strict_csrf):
                path = 'category.edit.html'
                page = web_plug(path).exec()
                token = BeautifulSoup(page, 'html.parser').find('input', {'name': 'csrf'})['value']
                web_plug(path + '?' + urlencode({**fields, 'csrf': token})).exec()
                self.assertIsNone(GDO_Category.table().get_by('cat_name', 'web_books'))
                web_plug(path).post({**fields, 'csrf': 'invalid'}).exec()
                self.assertIsNone(GDO_Category.table().get_by('cat_name', 'web_books'))
                web_plug(path).post({**fields, 'csrf': token}).exec()
                self.assertIsNotNone(GDO_Category.table().get_by('cat_name', 'web_books'))
        finally:
            WebPlug.COOKIES = previous

    async def test_web_edit_prefills_category_and_requested_translation(self):
        from bs4 import BeautifulSoup
        install_module('icon_fa')
        parent = GDO_Category.blank({'cat_name': 'parent_book'}).insert()
        child = GDO_Category.blank({'cat_name': 'child_book', 'cat_parent': parent.get_id()}).insert()
        GDO_LangText.put('category', child.gdo_val('cat_translation_key'), 'de', 'Kinderbuch')
        previous = WebPlug.COOKIES.copy()
        try:
            WebPlug.COOKIES = {'GDO': GDO_Session.for_user(cli_gizmore()).cookie_value()}
            with patch.object(GDO_User, 'is_staff', return_value=True), \
                 patch.object(GDO_Permission, 'has_permission', return_value=True):
                page = web_plug(f'category.edit.html?id={child.get_id()}&language=de').exec()
            soup = BeautifulSoup(page, 'html.parser')
            self.assertIsNotNone(soup.find('select', {'data-category-editor': '1'}))
            self.assertIsNotNone(soup.find('script', src=lambda src: src and 'pygdo-category.js' in src))
            self.assertEqual('child_book', soup.find('input', {'name': 'cat_name'})['value'])
            self.assertEqual('Kinderbuch', soup.find('input', {'name': 'translation'})['value'])
            self.assertEqual(parent.get_id(), soup.find('select', {'name': 'cat_parent'}).find('option', selected=True)['value'])
        finally:
            WebPlug.COOKIES = previous

    async def test_editor_rejects_parent_cycle_in_database(self):
        user = cli_gizmore()
        Application.set_current_user(user)
        Application.request_method('POST')
        root = GDO_Category.blank({'cat_name': 'tree_root'}).insert()
        child = GDO_Category.blank({'cat_name': 'tree_child', 'cat_parent': root.get_id()}).insert()
        method = edit().env_user(user).env_server(Bash.get_server()).env_mode(Mode.render_cli)
        method.input('id', root.get_id()).input('cat_name', 'tree_root')
        method.input('cat_parent', child.get_id()).input('language', 'en').input('translation', 'Root')
        with patch.object(Application, 'IS_HTTP', False), \
             patch.object(GDO_User, 'is_staff', return_value=True), \
             patch.object(GDO_Permission, 'has_permission', return_value=True):
            await method.execute()
        fresh = GDO_Category.table().select().where(f'cat_id={int(root.get_id())}').nocache().exec().fetch_object()
        self.assertIsNone(fresh.gdo_val('cat_parent'))

    async def test_editor_moves_category_and_updates_translation(self):
        user = cli_gizmore()
        Application.set_current_user(user)
        Application.request_method('POST')
        root = GDO_Category.blank({'cat_name': 'new_parent'}).insert()
        child = GDO_Category.blank({'cat_name': 'move_me'}).insert()
        GDO_LangText.put('category', child.gdo_val('cat_translation_key'), 'de', 'Vorher')
        method = edit().env_user(user).env_server(Bash.get_server()).env_mode(Mode.render_cli)
        method.input('id', child.get_id()).input('cat_name', 'move_me')
        method.input('cat_parent', root.get_id()).input('language', 'de').input('translation', 'Nachher')
        with patch.object(Application, 'IS_HTTP', False), \
             patch.object(GDO_User, 'is_staff', return_value=True), \
             patch.object(GDO_Permission, 'has_permission', return_value=True):
            await method.execute()
        fresh = GDO_Category.table().select().where(f'cat_id={int(child.get_id())}').nocache().exec().fetch_object()
        self.assertEqual(str(root.get_id()), str(fresh.gdo_val('cat_parent')))
        self.assertEqual('Nachher', GDO_LangText.lookup('category', child.gdo_val('cat_translation_key'), 'de'))

    async def test_editor_keeps_parent_unless_move_to_root_is_requested(self):
        user = cli_gizmore()
        Application.set_current_user(user)
        Application.request_method('POST')
        parent = GDO_Category.blank({'cat_name': 'keep_parent'}).insert()
        child = GDO_Category.blank({'cat_name': 'keep_child', 'cat_parent': parent.get_id()}).insert()
        with patch.object(Application, 'IS_HTTP', False), \
             patch.object(GDO_User, 'is_staff', return_value=True), \
             patch.object(GDO_Permission, 'has_permission', return_value=True):
            method = edit().env_user(user).env_server(Bash.get_server()).env_mode(Mode.render_cli)
            method.input('id', child.get_id()).input('cat_name', 'keep_child')
            method.input('language', 'en').input('translation', 'Child')
            await method.execute()
            fresh = GDO_Category.table().select().where(f'cat_id={int(child.get_id())}').nocache().exec().fetch_object()
            self.assertEqual(str(parent.get_id()), str(fresh.gdo_val('cat_parent')))
            method = edit().env_user(user).env_server(Bash.get_server()).env_mode(Mode.render_cli)
            method.input('id', child.get_id()).input('cat_name', 'keep_child')
            method.input('language', 'en').input('translation', 'Child').input('clear_parent', '1')
            await method.execute()
            fresh = GDO_Category.table().select().where(f'cat_id={int(child.get_id())}').nocache().exec().fetch_object()
            self.assertIsNone(fresh.gdo_val('cat_parent'))
