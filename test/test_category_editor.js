const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const listeners = {};
const fields = {};
for (const name of ['id', 'language']) {
    fields[name] = {
        value: name === 'id' ? '1' : 'en',
        addEventListener(event, callback) { listeners[`${name}:${event}`] = callback; },
    };
}
const form = {
    action: 'https://example.test/category.edit.html',
    querySelector(selector) { return selector.includes('language') ? fields.language : fields.id; },
    addEventListener(event, callback) { listeners[`form:${event}`] = callback; },
};
fields.id.closest = () => form;
let destination = null;
let answer = false;
global.window = {
    location: {href: form.action, assign(url) { destination = url; }},
    confirm() { return answer; },
};
global.document = {readyState: 'complete', querySelector() { return fields.id; }};
vm.runInThisContext(fs.readFileSync('gdo/category/js/pygdo-category.js', 'utf8'));
listeners['form:input']({target: {name: 'translation'}});
fields.id.value = '2';
listeners['id:change']();
assert.equal(fields.id.value, '1');
assert.equal(destination, null);
answer = true;
fields.id.value = '2';
listeners['id:change']();
assert.equal(new URL(destination).searchParams.get('id'), '2');
assert.equal(new URL(destination).searchParams.get('language'), 'en');
