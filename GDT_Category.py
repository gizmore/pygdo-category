from gdo.core.GDT_ObjectSelect import GDT_ObjectSelect
from gdo.category.GDO_Category import GDO_Category


class GDT_Category(GDT_ObjectSelect):
    """Select a category."""

    def __init__(self, name: str):
        super().__init__(name)
        self.table(GDO_Category.table())
