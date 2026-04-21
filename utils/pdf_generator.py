import os
from fpdf import FPDF
from arabic_reshaper import reshape
from bidi.algorithm import get_display
from datetime import datetime

class AbsencePDF(FPDF):
    def header(self):
        # Set font for the header
        has_arabic = hasattr(self, 'font_name_arabic')
        if has_arabic:
            self.set_font(self.font_name_arabic, '', 16) # Use regular font
            title = "بيان غيابات التلميذ"
            display_text = get_display(reshape(title))
        else:
            self.set_font('helvetica', 'B', 16)
            display_text = "Student Absence Report"
            
        # Title
        self.cell(0, 10, display_text, 0, 1, 'C')
        self.ln(10)

    def footer(self):
        self.set_y(-15)
        if hasattr(self, 'font_name_arabic'):
            self.set_font(self.font_name_arabic, '', 10)
        else:
            self.set_font('helvetica', 'I', 8)
        
        # Page number
        page_no = f"الصفحة {self.page_no()}/{{nb}}"
        reshaped_page = get_display(reshape(page_no))
        self.cell(0, 10, reshaped_page, 0, 0, 'C')

def generate_absence_report(student_name, student_number, absences):
    pdf = AbsencePDF()
    pdf.alias_nb_pages()
    
    # Paths to potential fonts
    local_font = os.path.join(os.path.dirname(__file__), '..', 'static', 'fonts', 'Cairo-Regular.ttf')
    system_font = r'C:\Windows\Fonts\arial.ttf' # Common on Windows
    
    # Register Arabic-compatible font
    font_registered = False
    if os.path.exists(local_font):
        pdf.add_font('Cairo', '', local_font, uni=True)
        pdf.font_name_arabic = 'Cairo'
        font_registered = True
    elif os.path.exists(system_font):
        pdf.add_font('ArialRaw', '', system_font, uni=True)
        pdf.font_name_arabic = 'ArialRaw'
        font_registered = True
        
    if font_registered:
        pdf.set_font(pdf.font_name_arabic, '', 12)
    else:
        # Fallback to standard font (Warning: Arabic won't render correctly)
        # We also need to strip Arabic characters or replace them to prevent crashes
        pdf.set_font('helvetica', '', 12)
        student_name = "Student (Arabic Font Missing)"
        
    pdf.add_page()
    
    # Student Info
    pdf.set_text_color(37, 99, 235) # Primary Color
    info_text = f"اسم التلميذ: {student_name} | رقم مسار: {student_number}"
    
    # If font missing, avoid Arabic processing for data and use placeholders
    if font_registered:
        display_info = get_display(reshape(info_text))
    else:
        display_info = info_text
        
    pdf.cell(0, 10, display_info, 0, 1, 'R')
    
    pdf.set_text_color(0, 0, 0) # Black
    pdf.ln(5)
    
    # Table Header
    pdf.set_fill_color(241, 245, 249) # Light Gray
    if font_registered:
        pdf.set_font(pdf.font_name_arabic, '', 12)
        headers = ["التاريخ", "الحصة", "الحالة"]
        reshaped_headers = [get_display(reshape(h)) for h in headers]
    else:
        pdf.set_font('helvetica', 'B', 12)
        reshaped_headers = ["Date", "Period", "Status"]
    
    col_widths = [60, 60, 60]
    total_width = sum(col_widths)
    start_x = (pdf.w - total_width) / 2
    
    pdf.set_x(start_x)
    for i, h in enumerate(reshaped_headers):
        pdf.cell(col_widths[i], 12, h, 1, 0, 'C', True)
    pdf.ln()
    
    # Table Body
    pdf.set_font(pdf.font_name_arabic if hasattr(pdf, 'font_name_arabic') else 'helvetica', '', 11)
    for obs in absences:
        pdf.set_x(start_x)
        date_str = obs.date.strftime('%Y-%m-%d')
        period_str = f"الحصة {obs.period}"
        status_str = "غائب"
        
        pdf.cell(col_widths[0], 10, date_str, 1, 0, 'C')
        pdf.cell(col_widths[1], 10, get_display(reshape(period_str)), 1, 0, 'C')
        pdf.cell(col_widths[2], 10, get_display(reshape(status_str)), 1, 1, 'C') # ln=1 to move to next line

    # Output
    return bytes(pdf.output())
