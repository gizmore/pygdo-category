from gdo.base.Application import Application
from gdo.base.GDO import GDO
from gdo.base.GDT import GDT
from gdo.core.GDT_AutoInc import GDT_AutoInc
from gdo.core.GDT_Char import GDT_Char
from gdo.core.GDT_Name import GDT_Name
from gdo.core.GDT_UInt import GDT_UInt
from gdo.language.GDO_LangText import GDO_LangText
from secrets import token_hex


class GDO_Category(GDO):
    """A stable category identity with a potentially translated name."""

    def gdo_columns(self) -> list[GDT]:
        return [
            GDT_AutoInc('cat_id'),
            GDT_Char('cat_translation_key').maxlen(32).ascii().case_s().not_null().unique(),
            GDT_Name('cat_name').not_null().unique(),
            GDT_UInt('cat_parent'),
        ]

    def gdo_before_create(self, gdo):
        if not gdo.gdo_val('cat_translation_key'):
            gdo.set_val('cat_translation_key', token_hex(16))

    def render_name(self) -> str:
        if self.is_persisted() and (key := self.gdo_val('cat_translation_key')):
            translated = GDO_LangText.lookup('category', key, Application.get_lang_iso())
            if translated is not None:
                return translated
        return self.gdo_val('cat_name') or ''
