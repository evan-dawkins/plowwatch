// Runs NWS observation shapes through index.html's weather rule, so rain can't turn into snow and clear skies stay clear.
const fs = require('fs'), path = require('path'), assert = require('assert');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const a = html.indexOf('      function weatherFromObs('), b = html.indexOf('      const wxCanvas');
assert(a > 0 && b > a, 'weather rule not found in index.html');
const wx = new Function(html.slice(a, b) + '\nreturn weatherFromObs;')();
const now = new Date().toISOString();
const obs = (text, pw) => ({ timestamp: now, textDescription: text, presentWeather: pw || [] });
assert.deepStrictEqual(wx(obs('Light Snow', [{ intensity: 'light', weather: 'snow' }])), { kind: 'snow', level: 1 });
assert.deepStrictEqual(wx(obs('Heavy Rain', [{ intensity: 'heavy', weather: 'rain' }])), { kind: 'rain', level: 3 });
assert.deepStrictEqual(wx(obs('Freezing Rain', [{ intensity: null, weather: 'freezing_rain' }])), { kind: 'mix', level: 2 });
assert.strictEqual(wx(obs('Ice Pellets', [{ intensity: 'light', weather: 'ice_pellets' }])).kind, 'mix');
assert.strictEqual(wx(obs('Light Snow', [])).kind, 'snow');          // text only, no presentWeather
assert.strictEqual(wx(obs('Mostly Cloudy')), null);
assert.strictEqual(wx(obs('Clear')), null);
assert.strictEqual(wx(obs('Snow in Vicinity', [{ intensity: 'in_vicinity', weather: 'snow' }])), null);
assert.strictEqual(wx({ timestamp: new Date(Date.now() - 3 * 3600e3).toISOString(), textDescription: 'Snow' }), null);   // stale
assert.strictEqual(wx(null), null);
console.log('weather rule: ok');
