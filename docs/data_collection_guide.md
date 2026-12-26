# Data Collection Guide

How numbers get from a bank's PDF into `data/raw/observations.csv`, one report at a time.
**Claude reads, the owner verifies.**

## 1. What gets filled in

- The file has **920 rows**, one per number. Rows are only added when the owner approves a new
  metric, and never deleted.
- Each bank has **115 rows**: 22 numbers × 5 quarters, plus 5 baseline numbers for December 2024.
- Each number is stored with `source_url`, `source_page` and `reported_label`, so anyone can
  find it again. `notes` is used only when something needs explaining.

## 2. How each report is processed

1. **Owner:** download the report PDF (section 3), upload it in the Claude session, and
   paste the link it came from.
2. **Claude:** read the 22 numbers using the rules in sections 4 to 6, and show them in a table
   with the printed label and page number. Anything unclear is listed as a question.
3. **Owner:** compare the table with the PDF (section 7) and reply with corrections or "confirmed".
4. **Claude:** save the numbers, run the data check, and commit. Nothing is committed before
   the owner confirms.

PDFs are never stored in the project.

## 3. Finding the reports

Each bank publishes a quarterly published report (**Laporan Publikasi**, sometimes called
"Laporan Keuangan Publikasi Triwulanan"), usually on its website under **Hubungan Investor /
Investor Relations → Laporan Keuangan**. OJK also hosts banks' published reports on its website.

**Three documents that look alike:**

| Document | How to recognize it | Use |
|---|---|---|
| Laporan Publikasi Triwulanan | One very large page or a few pages of plain tables, including a ratios table (KPMM, ROA, ROE, NIM, BOPO, LDR) | The main source. The bank may just call it "Laporan Keuangan" (Bank Jago does), so check for the ratios table, not the title |
| Laporan Keuangan (full financial statements) | Often 100+ pages with notes ("Catatan atas Laporan Keuangan") | Rupiah figures, CAR and NPL; does not have the other ratios |
| Public Expose / investor presentation | Slides. The cover date is the presentation date, not the data date | Customer numbers and shareholders only |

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
   column for the report's own date. The second column can differ by table: in Jago's report
   the balance sheet compares with last December, the income statement with last September.
3. **Rupiah in millions, as printed.** Check the header says "dalam jutaan Rupiah". Copy the
   number without separators: `21.450.332` becomes `21450332`. If a report is in another unit,
   stop and resolve it before entering anything.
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
    no total is printed, add the sub-lines and write `sum of lines a-c` in `notes`.
    This is the only arithmetic done at this stage.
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
| kkr_pct | Kredit Kualitas Rendah (KKR). Printed from the 2026Q3 format onwards; use NOT_DISCLOSED where it is missing |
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

**Conventional banks with a sharia unit (for example Bank Jago).** Include the sharia lines
in loans, deposits, interest income and interest expense, so every number covers the whole
bank. Mudharabah time deposits go in `deposits_time`. List the added lines in `notes`.

**Bank Aladin Syariah (BANK).** It's a sharia bank, so the labels differ:

| metric | Sharia label |
|---|---|
| gross_loans | Total financing (piutang murabahah + pembiayaan mudharabah + musyarakah + others). Note which lines you added |
| loan_loss_allowance | CKPN on financing |
| deposits_current / savings / time | Giro / Tabungan / Deposito (wadiah or mudharabah) |
| interest_income_ytd | Pendapatan dari penyaluran dana |
| interest_expense_ytd | Bagi hasil untuk pemilik dana investasi |
| npl_gross_pct / npl_net_pct | NPF gross / NPF net |
| kkr_pct | Pembiayaan Kualitas Rendah (PKR) |
| ldr_pct | FDR |
| nom_pct | NOM (BANK has this row instead of nim_pct) |

**2026Q3 format change (POJK 18/2025).** Line names and layout may differ in the
September 2026 reports. Keep using the same metric rows, write the new label in
`reported_label`, and if you can't tell which new line matches an old one, leave the value
empty and add a question in `notes`. The data check warns about big jumps between quarters,
which often signals a wrong line.

**Restated numbers.** If a later report shows a different number for an earlier quarter,
keep the number from that quarter's own report and mention the restatement in `notes`.

## 7. How to verify

- **First report for each bank:** check all the numbers. This is also how you learn the layout.
- **After that:** pick at least 5 numbers yourself, plus every warning and every unclear item.
- For each one, open the page shown in the table and check four things: the right **line**,
  the right **column** (Individual, current date), the right **digits**, and the **minus sign**.
- If any number is wrong, the whole report is read and checked again.
- Then use your fintech lens: does the number make sense for this bank? If it looks odd, say
  so even if it matches the PDF. That is often where the interesting findings are.
