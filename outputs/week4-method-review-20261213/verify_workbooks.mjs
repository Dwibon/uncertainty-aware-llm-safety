import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";
import path from "node:path";

const folder = path.join(process.cwd(), "outputs/week4-method-review-20261213");
const names = [
  "week4_primary_review_v2.xlsx",
  "week4_second_annotator_stratified_v2.xlsx",
  "week3_independent_parser_review.xlsx",
  "week4_candidate_audit_and_crc.xlsx",
];
for (const name of names) {
  const blob = await FileBlob.load(path.join(folder, name));
  const wb = await SpreadsheetFile.importXlsx(blob);
  const sheets = await wb.inspect({ kind: "sheet,table", include: "id,name", maxChars: 3000 });
  const errors = await wb.inspect({
    kind: "match",
    searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",
    options: { useRegex: true, maxResults: 100 },
    summary: "saved workbook formula error scan",
  });
  console.log(JSON.stringify({ workbook: name, sheets: sheets.ndjson, errorScan: errors.ndjson }));
}
