from gdo.base.GDO_Module import GDO_Module
from gdo.category.GDO_Category import GDO_Category


class module_category(GDO_Module):
    """Shared category records and translated labels."""

    def gdo_dependencies(self) -> list:
        return ['language']

    def gdo_main_method_name(self) -> str:
        return 'edit'

    def gdo_load_scripts(self, page):
        self.add_js('js/pygdo-category.js')

    def gdo_classes(self) -> list:
        return [GDO_Category]
