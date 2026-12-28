// Builds samples/sample-enquiries.xlsx from samples/sample-enquiries.csv (mock data for the Import wizard).
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(new URL('../apps/api/package.json', import.meta.url));
const ExcelJS = require('exceljs');
const rows = readFileSync(new URL('../samples/sample-enquiries.csv', import.meta.url), 'utf8').trim().split('\n').map((l) => l.split(','));
const wb = new ExcelJS.Workbook();
const ws = wb.addWorksheet('Enquiries');
rows.forEach((r) => ws.addRow(r));
ws.getRow(1).font = { bold: true };
ws.columns.forEach((c) => { c.width = 18; });
await wb.xlsx.writeFile(new URL('../samples/sample-enquiries.xlsx', import.meta.url).pathname);
console.log('samples/sample-enquiries.xlsx written');
