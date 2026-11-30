window.gdo = window.gdo || {};
window.gdo.categoryEditor = {
    init() {
        const category = document.querySelector('select[data-category-editor]');
        const form = category && category.closest('form');
        if (!form) return;
        const language = form.querySelector('[name="language"]');
        if (!category || !language) return;
        let dirty = false;
        let previousCategory = category.value;
        let previousLanguage = language.value;
        form.addEventListener('input', event => {
            if (event.target !== category && event.target !== language) dirty = true;
        });
        form.addEventListener('change', event => {
            if (event.target !== category && event.target !== language) dirty = true;
        });
        const load = () => {
            if (dirty && !window.confirm('Discard unsaved changes?')) {
                category.value = previousCategory;
                language.value = previousLanguage;
                return;
            }
            const url = new URL(form.action || window.location.href, window.location.href);
            url.searchParams.set('id', category.value);
            url.searchParams.set('language', language.value);
            window.location.assign(url.toString());
        };
        category.addEventListener('change', load);
        language.addEventListener('change', load);
    },
};
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => window.gdo.categoryEditor.init());
} else {
    window.gdo.categoryEditor.init();
}
