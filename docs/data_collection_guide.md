# Data Collection Guide

How to fill `data/raw/observations.csv` by hand, one bank-quarter at a time.

## 1. What you are filling in

- The file already has **880 rows**, one per number. You never add or delete rows.
- Each bank has **110 rows**: 21 numbers × 5 quarters, plus 5 baseline numbers for December 2024.
- For each row you fill **four cells**: `value`, `source_url`, `source_page`, `reported_label`.
  Use `notes` only when something needs explaining.
- The rows for one bank-quarter follow the order of the report itself: balance sheet,
  then income statement, then the ratios table, then customers.
- Expect about 30 minutes per bank-quarter at first and about 15 once you know the layout.

## 2. One-time Google Sheets setup

1. Go to sheets.google.com and create a blank spreadsheet. Name it `digibank observations`.
2. **File → Settings → General → Locale: United States** → Save.
   (This stops Sheets using Indonesian commas for decimals.)
3. **File → Import → Upload** → pick `data/raw/observations.csv` from your project folder.
   - Import location: **Replace spreadsheet**
   - Separator type: **Comma**
   - **Untick "Convert text to numbers, dates, and formulas"**. This is important: it keeps
     every cell exactly as you type it, so `2025Q3` stays `2025Q3` and `4.25` stays `4.25`.
4. **View → Freeze → 1 row**, so the column names stay visible as you scroll.
5. **Data → Create a filter.** Use the filter arrows on `bank` and `quarter` to show only
   the bank-quarter you are working on.

From now on, this Google Sheet is your working copy. Only you edit it, and you copy it back
into the project after each session (section 7). Nobody else edits `observations.csv`.

## 3. Finding the reports

Each bank publishes a quarterly published report (**Laporan Publikasi**, sometimes called
"Laporan Keuangan Publikasi Triwulanan"), usually on its website under **Hubungan Investor /
Investor Relations → Laporan Keuangan**. OJK also hosts banks' published reports on its website.

| Quarter in the sheet | Report date to look for | Notes |
|---|---|---|
| 2024Q4 | 31 Desember 2024 | Baseline: only 5 rows per bank |
| 2025Q3 | 30 September 2025 | |
| 2025Q4 | 31 Desember 2025 | |
| 2026Q1 | 31 Maret 2026 | |
| 2026Q2 | 30 Juni 2026 | |
| 2026Q3 | 30 September 2026 | **New report format (POJK 18/2025)**: see section 6 |

**source_url:** open the PDF, then copy the link from the browser's address bar. If the
PDF only opens inside a web page, use that page's link. Optionally, paste the link into
web.archive.org ("Save Page Now") so a copy survives if the bank reorganizes its website.

**source_page:** the page number your PDF viewer shows for the page with the number.

## 4. The golden rules

1. **Bank-only figures.** Many reports have two columns: *Individual* (bank-only) and
   *Konsolidasian* (consolidated). Always use **Individual**. If there is only one column, use it.
2. **Current period only.** Reports also show last year's numbers for comparison. Take the
   column for the report's own date.
3. **Rupiah in millions, as printed.** Check the header says "dalam jutaan Rupiah". Copy the
   number without separators: `21.450.332` becomes `21450332`. If a report is in another unit,
   stop and ask before entering it.
4. **Percentages without the % sign.** `4,25%` becomes `4.25`.
5. **Dot for decimals, no thousand separators.** Never a comma.
6. **Negatives with a minus sign.** A loss printed as `(1.234)` becomes `-1234`.
7. **Income statement numbers are year-to-date, as printed.** Do not convert them to a
   single quarter or to a full year. The code does that.
8. **Ratios exactly as printed.** ROA, ROE, NIM and BOPO are already annualized by the bank.
   Do not multiply them.
9. **Not reported?** Leave `value` empty and write `NOT_DISCLOSED` at the start of `notes`
   (for example: `NOT_DISCLOSED: no CIR in ratios table`).
10. **Never guess.** If you are unsure, leave the value empty and write a question in `notes`.
11. **Sub-lines without a total.** If an item (for example loans) is split into sub-lines and
    no total is printed, add the sub-lines yourself and write `sum of lines a-c` in `notes`.
    This is the only arithmetic you ever do.
12. **reported_label:** copy the line name exactly as printed (for example
    `Kredit yang diberikan`). This is how we track the 2026Q3 format change.

## 5. Row by row

The "label hint" columns in `data/reference/metric_dictionary.csv` show what each line is
usually called. Labels vary between banks, so read the hint as a guide, not an exact match.

**Balance sheet** (Laporan Posisi Keuangan)

| metric | Usual label | Tips |
|---|---|---|
| total_assets | Total Aset | |
| gross_loans | Kredit yang diberikan | Before deducting the allowance (CKPN) |
| loan_loss_allowance | Cadangan kerugian penurunan nilai aset keuangan – kredit yang diberikan | The loans line only. Enter as a positive number even if shown in brackets |
| deposits_current | Giro | Third-party funds, not "Simpanan dari bank lain" |
| deposits_savings | Tabungan | |
| deposits_time | Simpanan berjangka / Deposito | |
| total_equity | Total Ekuitas | |

**Income statement** (Laporan Laba Rugi), year-to-date

| metric | Usual label | Tips |
|---|---|---|
| interest_income_ytd | Pendapatan bunga | |
| interest_expense_ytd | Beban bunga | Enter as a positive number |
| provision_expense_ytd | Kerugian penurunan nilai aset keuangan (impairment) | Positive = expense; negative only if a net reversal |
| net_profit_ytd | Laba (rugi) tahun berjalan | After tax. Losses are negative |

**Ratios table** (Rasio Keuangan)

| metric | Usual label |
|---|---|
| car_pct | KPMM |
| npl_gross_pct | NPL gross |
| npl_net_pct | NPL net |
| roa_pct | ROA |
| roe_pct | ROE |
| nim_pct | NIM (conventional banks only) |
| bopo_pct | BOPO |
| ldr_pct | LDR |
| cir_pct | CIR (often not printed: use NOT_DISCLOSED) |

**Investor deck / press release**

| metric | Tips |
|---|---|
| customers | In **millions**: 14.2 million customers = `14.2`. Write the bank's own definition in notes (for example `registered users` or `funding customers`). If a quarter has no figure, use NOT_DISCLOSED. |

**2024Q4 baseline rows:** only total_assets, gross_loans and the three deposit lines, all
from the December 2024 report.

## 6. Special cases

**Bank Aladin Syariah (BANK).** It's a sharia bank, so the labels differ:

| metric | Sharia label |
|---|---|
| gross_loans | Total financing (piutang murabahah + pembiayaan mudharabah + musyarakah + others). Note which lines you added |
| loan_loss_allowance | CKPN on financing |
| deposits_current / savings / time | Giro / Tabungan / Deposito (wadiah or mudharabah) |
| interest_income_ytd | Pendapatan dari penyaluran dana |
| interest_expense_ytd | Bagi hasil untuk pemilik dana investasi |
| npl_gross_pct / npl_net_pct | NPF gross / NPF net |
| ldr_pct | FDR |
| nom_pct | NOM (BANK has this row instead of nim_pct) |

**2026Q3 format change (POJK 18/2025).** Line names and layout may differ in the
September 2026 reports. Keep using the same metric rows, write the new label in
`reported_label`, and if you can't tell which new line matches an old one, leave the value
empty and add a question in `notes`. The data check warns about big jumps between quarters,
which often signals a wrong line.

**Restated numbers.** If a later report shows a different number for an earlier quarter,
keep the number from that quarter's own report and mention the restatement in `notes`.

## 7. After each session: save, check, commit

1. In Google Sheets: **File → Download → Comma-separated values (.csv)**.
2. The file lands in Downloads with a name like `digibank observations - Sheet1.csv`.
   Rename it to `observations.csv`.
3. Move it into your project's `data/raw/` folder and choose **Replace**.
4. In VS Code's terminal (inside the project folder, with the virtual environment on):

   ```bash
   python3 check_data.py
   ```

5. Fix any **ERRORS** in Google Sheets, then repeat steps 1–4. Look at each **WARNING**
   against the PDF. Many will be fine (digital banks do grow fast).
6. In GitHub Desktop: write a commit message such as `Enter ARTO 2025Q3 and 2025Q4 data`,
   click **Commit to main**, then **Push origin**.

## 8. Quality check before moving on to the next bank

Pick 5 random filled rows for the bank you just finished, open the source link and page,
and confirm the number. If any is wrong, check that whole bank-quarter again.

## 9. Troubleshooting

| Problem | Fix |
|---|---|
| Numbers show as `1.23E+07` | You imported with "convert text to numbers" ticked. Re-import with it unticked. |
| `2025Q3` became a date | Same cause: re-import with conversion unticked. |
| Check says "Row missing" | A row was deleted in Sheets. **Edit → Undo**, or copy it back from the previous `observations.csv` on GitHub. |
| Check says "columns are wrong" | A column was renamed, added or deleted. The header must be exactly: `bank,quarter,metric,value,unit,source_url,source_page,reported_label,notes`. |
| `python3: command not found` | Python isn't installed or the terminal was opened before installing. Reinstall, then open a new terminal. |
| The report shows consolidated figures only | Use them, and write `consolidated only` in notes. |
