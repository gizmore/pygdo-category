from gdo.base.Application import Application
from gdo.base.GDT import GDT
from gdo.core.GDO_User import GDO_User
from gdo.core.GDT_Bool import GDT_Bool
from gdo.core.GDT_Name import GDT_Name
from gdo.core.GDT_String import GDT_String
from gdo.category.GDO_Category import GDO_Category
from gdo.category.GDT_Category import GDT_Category
from gdo.form.GDT_CSRF import GDT_CSRF
from gdo.form.GDT_Form import GDT_Form
from gdo.form.GDT_Submit import GDT_Submit
from gdo.form.MethodForm import MethodForm
from gdo.language.GDO_LangText import GDO_LangText
from gdo.language.GDT_Language import GDT_Language


class edit(MethodForm):
    """Staff editor for a category and one translated name."""

    def gdo_user_permission(self) -> str:
        return 'staff'

    def gdo_has_permission(self, user) -> bool:
        return user.is_staff()

    def has_permission(self, user, display_error=True):
        # Permission cache entries must not outlive a staff-role change.
        if not user.is_staff():
            return False if not display_error else self.err_permission('staff')
        return super().has_permission(user, display_error)

    def gdo_create_form(self, form: GDT_Form) -> None:
        selected = None
        iso = 'en'
        if Application.IS_HTTP and Application.get_request_method() == 'GET':
            raw_id = self._raw_args.get_val('id', '')
            raw_iso = self._raw_args.get_val('language', '')
            raw_id = raw_id[0] if isinstance(raw_id, list) and raw_id else raw_id
            raw_iso = raw_iso[0] if isinstance(raw_iso, list) and raw_iso else raw_iso
            if isinstance(raw_id, str) and raw_id.isdigit():
                selected = GDO_Category.table().get_by_aid(raw_id)
            if isinstance(raw_iso, str) and len(raw_iso) == 2 and raw_iso.isascii() and raw_iso.isalpha():
                iso = raw_iso.lower()
        translation = None
        if selected:
            translation = GDO_LangText.lookup('category', selected.gdo_val('cat_translation_key'), iso, None)
        form.add_fields(
            GDT_Category('id').label('category').attr('data-category-editor', '1').initial(selected.get_id() if selected else None),
            GDT_Name('cat_name').not_null().initial(selected.gdo_val('cat_name') if selected else None),
            GDT_Category('cat_parent').label('parent').initial(selected.gdo_val('cat_parent') if selected else None),
            GDT_Bool('clear_parent').initial('0'),
            GDT_Language('language').not_null().initial(iso),
            GDT_String('translation').maxlen(255).not_null().initial(translation),
        )
        if Application.IS_HTTP:
            form.add_field(GDT_CSRF())
        form.actions().add_field(GDT_Submit('save').text('save').calling(self.form_submitted).default_button())

    def gdo_execute(self) -> GDT:
        if Application.IS_HTTP:
            module = self.gdo_module()
            path = module.www_path('js/pygdo-category.js')
            if not any(asset.split('?', 1)[0] == path for asset in module.gdt_page()._js):
                module.add_js('js/pygdo-category.js')
        if Application.IS_HTTP and Application.get_request_method() != 'POST':
            self.parameters()
            return self.render_page()
        return super().gdo_execute()

    @staticmethod
    def parent_is_valid(parents: dict, selected_id: str | None, parent_id: str | None) -> bool:
        cursor = parent_id
        seen = set()
        while cursor:
            if cursor == selected_id or cursor in seen or cursor not in parents:
                return False
            seen.add(cursor)
            cursor = parents[cursor]
        return True

    def form_submitted(self):
        if not GDO_User.current().is_staff():
            return self.err('err_permission_required')
        category = self.param_value('id', False)
        parent = self.param_value('cat_parent', False)
        language = self.param_value('language')
        # Lock the hierarchy while validating and writing the selected parent.
        rows = GDO_Category.table().select('cat_id,cat_parent').for_update().exec().fetch_all()
        parents = {str(row.gdo_val('cat_id')): row.gdo_val('cat_parent') for row in rows}
        selected_id = str(category.get_id()) if category else None
        parent_id = str(parent.get_id()) if parent else None
        if category and not parent and not self.param_value('clear_parent'):
            parent_id = parents.get(selected_id)
        if self.param_value('clear_parent'):
            parent_id = None
        if not self.parent_is_valid(parents, selected_id, parent_id):
            return self.err('err_category_invalid_parent')
        if category:
            if selected_id not in parents:
                return self.err('err_category_missing')
            category.save_vals({'cat_name': self.param_val('cat_name'), 'cat_parent': parent_id})
        else:
            category = GDO_Category.blank({'cat_name': self.param_val('cat_name'), 'cat_parent': parent_id}).insert()
        GDO_LangText.put('category', category.gdo_val('cat_translation_key'), language.get_id(), self.param_val('translation'))
        self.msg('msg_category_saved')
        return self.get_form()
