'use strict';
// Hebrew / English. Page text: the Hebrew sits next to the English in index.html (data-he, data-he-label, data-he-title, data-he-placeholder).
// Text written by the scripts: tr('English', 'Hebrew'). To correct the Hebrew name of an area, change it here.
const SITE_NAMES_HE = {
  'Bsor': 'הבשור', 'Ein Akev': 'עין עקב', 'Ein Gidron': 'עין גדרון', 'Ein Gidron/Layka': 'עין גדרון / לייקה', 'Ein Hasheket': 'עין השקט',
  'Ein Hkikar': 'עין הכיכר', 'Ein Mor': 'עין מור', 'Ein Nitzanim': 'עין ניצנים', 'Ein Plutit': 'עין פלוטית', 'Ein Radiian': 'עין רדיאן',
  'Ein Shachak': 'עין שחק', 'Ein Sharav': 'עין שרב', 'Ein Tamar (Ein Arus)': 'עין תמר (עין ערוס)', 'Ein Tamid': 'עין תמיד', 'Ein Yahav': 'עין יהב',
  'Ein Yamluach': 'עין ימלוח', 'Ein Zik': 'עין זיק', 'Ein Zin - Ein Akrabim': 'עין צין – עין עקרבים', 'Evrona': 'עברונה', 'Hatira': 'חתירה',
  'Melehat Sdom': 'מלחת סדום', 'Mishash': 'משאש', 'Mitnan': 'מתנן', 'Nahal Eatz': 'נחל עץ', 'Nahal Ramon': 'נחל רמון', 'Racham': 'רחם',
  'Sapir Gader': 'ספיר גדר', 'Sapiriya': 'ספיריה', 'Zikim': 'זיקים', 'Sdom': 'סדום', 'Sahronim': 'סהרונים',
};
// The change log is written in Hebrew by import_version.py; in Hebrew, the area names inside it are shown in Hebrew too.
let LANG = 'en';
const tr = (en, he) => LANG === 'he' ? he : en;
const areaName = n => LANG === 'he' ? SITE_NAMES_HE[n] || n : n;
const areaMatches = (n, q) => (n + ' ' + (SITE_NAMES_HE[n] || '')).toLowerCase().includes(q); // search finds both languages
const remember = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch { return null; } };
const onLanguage = []; // each script adds a function that redraws its own text
function setLanguage(lang) {
  LANG = lang;
  document.documentElement.lang = lang; document.documentElement.dir = lang === 'he' ? 'rtl' : 'ltr';
  for (const e of document.querySelectorAll('[data-he]')) { e.dataEn ??= e.innerHTML; e.innerHTML = tr(e.dataEn, e.dataset.he); }
  for (const [key, attr] of [['data-he-label', 'aria-label'], ['data-he-title', 'title'], ['data-he-placeholder', 'placeholder']])
    for (const e of document.querySelectorAll(`[${key}]`)) { const en = (e.attrsEn ??= {}); en[attr] ??= e.getAttribute(attr); e.setAttribute(attr, tr(en[attr], e.getAttribute(key))); }
  for (const b of document.querySelectorAll('[data-lang]')) b.setAttribute('aria-pressed', b.dataset.lang === lang);
  document.title = tr('Palm trees cluster | Bustanim research dashboard', 'דקליות | לוח מחקר בוסתנים');
  for (const f of onLanguage) f();
}
for (const b of document.querySelectorAll('[data-lang]')) b.onclick = () => { setLanguage(b.dataset.lang); remember('lang', LANG); };
