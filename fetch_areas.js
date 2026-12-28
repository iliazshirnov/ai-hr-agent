// Получить все регионы России и их города из HH API, сохранить компактный JSON
const https = require('https');
const fs = require('fs');

function get(url, redirects = 0) {
  return new Promise((resolve, reject) => {
    https.get(url, { headers: { 'User-Agent': 'AI-HR-Agent/1.2', 'HH-User-Agent': 'AI-HR-Agent/1.2' } }, (res) => {
      if (res.statusCode >= 300 && res.statusCode < 400 && res.headers.location && redirects < 5) {
        res.resume();
        resolve(get(res.headers.location, redirects + 1));
        return;
      }
      let d = '';
      res.on('data', (c) => (d += c));
      res.on('end', () => {
        try { resolve(JSON.parse(d)); } catch (e) { reject(new Error('JSON: ' + d.slice(0, 200))); }
      });
    }).on('error', reject);
  });
}

(async () => {
  const russia = await get('https://api.hh.ru/areas/113');
  const out = [];
  for (const region of russia.areas || []) {
    const cities = (region.areas || []).map((c) => [c.id, c.name]);
    out.push({ id: region.id, name: region.name, cities });
  }
  out.sort((a, b) => a.name.localeCompare(b.name, 'ru'));
  const totalCities = out.reduce((s, r) => s + r.cities.length, 0);
  fs.writeFileSync(
    'C:\\Users\\Zxcvb\\OneDrive\\Документы\\deepseek-harness\\default-workspace\\app\\hh_areas.json',
    JSON.stringify(out),
    'utf8'
  );
  console.log('регионов:', out.length, '| городов:', totalCities);
  console.log('пример:', out.find((r) => r.name.includes('Пензен'))?.name, JSON.stringify(out.find((r) => r.name.includes('Пензен'))?.cities.slice(0, 3)));
})();
