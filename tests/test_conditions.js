// Runs IDOT's exact Condition strings through index.html's color rule, so a typo can't turn snow green.
const fs = require('fs'), path = require('path'), assert = require('assert');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const a = html.indexOf('      const IDOT_LEVELS = {'), b = html.indexOf('      function getCssColor(');
assert(a > 0 && b > a, 'color rule not found in index.html');
const classifyCondition = new Function(html.slice(a, b) + '\nreturn classifyCondition;')();
const key = t => classifyCondition(t).key;
assert.strictEqual(key('Clear'), 'clear');
assert.strictEqual(key('Partly Covered with ice or snow'), 'partly');
assert.strictEqual(key('Mostly Covered with ice or snow'), 'mostly');
assert.strictEqual(key('Covered with ice or snow'), 'covered');
assert.strictEqual(key(' covered WITH ice or snow '), 'covered');
assert.strictEqual(key('Something new from IDOT'), 'none');
assert.strictEqual(key(null), 'none');
console.log('condition colors: ok');
