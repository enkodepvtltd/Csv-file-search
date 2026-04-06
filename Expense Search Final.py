import csv
from fpdf import FPDF
import re
from datetime import datetime

# ------------------- Helper Functions -------------------
def clean_amount(val):
    val = re.sub(r'[^\d.]', '', str(val))
    return float(val) if val else 0.0

def safe_text(text):
    return str(text).encode('latin-1', 'replace').decode('latin-1')

# ------------------- User Inputs -------------------
keywords_input = input("Enter keyword(s) separated by commas (or Enter to skip): ").strip()
keywords = [k.strip().lower() for k in keywords_input.split(",")] if keywords_input else []

print("Date format: DD-MMM-YYYY (e.g., 13-May-2025)")
from_date_input = input("Enter FROM date (or leave empty): ").strip()
to_date_input = input("Enter TO date (or leave empty): ").strip()
from_date = datetime.strptime(from_date_input, "%d-%b-%Y").date() if from_date_input else None
to_date = datetime.strptime(to_date_input, "%d-%b-%Y").date() if to_date_input else None

output_format = input("Enter output format (txt/pdf): ").strip().lower()
pdf_title = ""
if output_format == "pdf":
    pdf_title = input("Enter PDF title: ").strip()
    if not pdf_title:
        pdf_title = "Expense Statement Report"
    pdf_title = safe_text(pdf_title)

# ------------------- Columns Configuration -------------------
columns_to_keep = [
    "Name", "Date", "Site Name", "No.of Masons", "No of Labours",
    "Bill Amount       If Any", "Amount to Give", "Amount Paid",
    "Balance Amount To Give", "Remarks If Any"
]
amount_cols = ["Bill Amount       If Any", "Amount to Give", "Amount Paid", "Balance Amount To Give"]
wrap_cols = ["Site Name", "Remarks If Any"]  # columns that can wrap

# ------------------- Read CSV & Filter -------------------
rows = []
totals = {"Amount Paid":0.0, "Amount to Give":0.0, "Bill Amount       If Any":0.0}

with open(r"C:\Users\russe\Downloads\Expense Statement new.csv", "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        row_text = " ".join([row[c] for c in columns_to_keep]).lower()
        if keywords and not all(k in row_text for k in keywords):
            continue
        row_date = datetime.strptime(row["Date"].replace(" ", ""), "%d-%b-%Y").date()
        if from_date and row_date < from_date:
            continue
        if to_date and row_date > to_date:
            continue
        clean_row = []
        for c in columns_to_keep:
            val = str(row[c])
            if c in amount_cols:
                val = re.sub(r'[^\d.]', '', val)
            clean_row.append(safe_text(val))
        rows.append(clean_row)
        totals["Amount Paid"] += clean_amount(row["Amount Paid"])
        totals["Amount to Give"] += clean_amount(row["Amount to Give"])
        totals["Bill Amount       If Any"] += clean_amount(row["Bill Amount       If Any"])

if not rows:
    print("⚠️ No matching rows found.")
    exit()

# ------------------- TXT Output -------------------
if output_format == "txt":
    col_widths = []
    for i, col in enumerate(columns_to_keep):
        max_len = max(len(col), max(len(r[i]) for r in rows))
        col_widths.append(min(max_len+2, 40))
    with open("Filtered_Expense_Output.txt", "w", encoding="utf-8") as f:
        f.write(" | ".join(c.ljust(col_widths[i]) for i, c in enumerate(columns_to_keep)) + "\n")
        f.write("-"*sum(col_widths)+"\n")
        for r in rows:
            f.write(" | ".join(r[i].ljust(col_widths[i]) for i in range(len(columns_to_keep))) + "\n")
        f.write("\n")
        f.write(f"Total Money Paid       : {totals['Amount Paid']}\n")
        f.write(f"Total Money To Give    : {totals['Amount to Give']}\n")
        f.write(f"Total Bill Amount      : {totals['Bill Amount       If Any']}\n")
        f.write(f"If Money To Receive/Give : {totals['Amount to Give'] - totals['Amount Paid']}\n")
    print("✅ TXT output saved as Filtered_Expense_Output.txt")

# ------------------- PDF Output -------------------
elif output_format == "pdf":
    pdf = FPDF('L','mm','A4')
    pdf.add_page()
    pdf.set_font("Arial",'B',14)
    pdf.cell(0,10,pdf_title,ln=True,align='C')
    pdf.ln(5)

    pdf.set_font("Arial",'B',10)
    page_width = 297 - 20  # landscape A4 minus margins
    max_width_per_col = {}
    for i,col in enumerate(columns_to_keep):
        max_content = max([len(r[i]) for r in rows] + [len(col)])
        width = min(max_content*2.5, 60) if col in wrap_cols else min(max_content*2.5, 30)
        max_width_per_col[col] = width
    col_widths = [max_width_per_col[c] for c in columns_to_keep]

    # header
    pdf.set_fill_color(200,200,200)
    x_start = pdf.get_x()
    y_start = pdf.get_y()
    for i,c in enumerate(columns_to_keep):
        pdf.multi_cell(col_widths[i],6,c,border=1,align='C',fill=True)
        pdf.set_xy(x_start+sum(col_widths[:i+1]), y_start)
    pdf.ln(8)

    pdf.set_font("Arial",'',10)
    page_height_limit = 190

    for row in rows:
        y_start = pdf.get_y()
        max_height = 10
        # compute max height for wrapped columns
        for i,val in enumerate(row):
            if columns_to_keep[i] in wrap_cols:
                lines = pdf.multi_cell(col_widths[i],5,val,border=0,split_only=True)
                h = 5*len(lines)
                if h > max_height:
                    max_height = h
        if y_start + max_height > page_height_limit:
            pdf.add_page()
            pdf.set_font("Arial",'B',10)
            x_start = pdf.get_x()
            y_start = pdf.get_y()
            for i,c in enumerate(columns_to_keep):
                pdf.multi_cell(col_widths[i],6,c,border=1,align='C',fill=True)
                pdf.set_xy(x_start+sum(col_widths[:i+1]), y_start)
            pdf.ln(8)
            pdf.set_font("Arial",'',10)

        x_start = pdf.get_x()
        for i,val in enumerate(row):
            if columns_to_keep[i] in wrap_cols:
                x = pdf.get_x()
                y = pdf.get_y()
                pdf.multi_cell(col_widths[i],5,val,border=1)
                pdf.set_xy(x+col_widths[i],y)
            else:
                pdf.cell(col_widths[i],max_height,val,border=1)
        pdf.ln(max_height)

    # totals
    pdf.ln(5)
    pdf.set_font("Arial",'B',10)
    pdf.cell(0,8,f"Total Money Paid       : {totals['Amount Paid']}",ln=True)
    pdf.cell(0,8,f"Total Money To Give    : {totals['Amount to Give']}",ln=True)
    pdf.cell(0,8,f"Total Bill Amount      : {totals['Bill Amount       If Any']}",ln=True)
    pdf.cell(0,8,f"If Money To Receive/Give : {totals['Amount to Give'] - totals['Amount Paid']}",ln=True)

    pdf.output("Filtered_Expense_Output.pdf")
    print("✅ PDF output saved as Filtered_Expense_Output.pdf")

else:
    print("⚠️ Invalid format. Choose txt or pdf.")