from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

def shade_cell(cell, color):
    """Add background color to cell"""
    shading_elm = OxmlElement('w:shd')
    shading_elm.set(qn('w:fill'), color)
    cell._element.get_or_add_tcPr().append(shading_elm)

doc = Document()

# Title
title = doc.add_heading('Campus Bites - 3 Minute Demo Video Script', 0)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER

subtitle = doc.add_paragraph('Visual Actions + Voiceover')
subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
subtitle.runs[0].italic = True
subtitle.runs[0].font.size = Pt(12)

duration = doc.add_paragraph('Total Duration: 3 Minutes')
duration.alignment = WD_ALIGN_PARAGRAPH.CENTER
duration.runs[0].bold = True

doc.add_paragraph()

# Introduction Section
doc.add_heading('SECTION 1: INTRODUCTION (0:00 - 0:30)', level=1)

table = doc.add_table(rows=2, cols=3)
table.style = 'Light Grid Accent 1'

# Header row
hdr_cells = table.rows[0].cells
hdr_cells[0].text = 'Time'
hdr_cells[1].text = 'Visual Action'
hdr_cells[2].text = 'Voiceover'

for cell in hdr_cells:
    shade_cell(cell, 'E8F0F8')
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.bold = True

# Content row
row_cells = table.rows[1].cells
row_cells[0].text = '0:00-0:30'
row_cells[1].text = 'SCREEN: Show app logo with animated background. Pan to show dashboard with calendar widget.\n\nFRAME: Full screen on desktop'
row_cells[2].text = 'Campus Bites is your personal AI meal planner designed for college students. Busy schedule? Limited budget? We make meal planning smart, personalized, and effortless. Lets see how it works.'

doc.add_paragraph()

# Login & Preferences
doc.add_heading('SECTION 2: LOGIN & PREFERENCES (0:30 - 1:00)', level=1)

table = doc.add_table(rows=2, cols=3)
table.style = 'Light Grid Accent 1'

hdr_cells = table.rows[0].cells
hdr_cells[0].text = 'Time'
hdr_cells[1].text = 'Visual Action'
hdr_cells[2].text = 'Voiceover'

for cell in hdr_cells:
    shade_cell(cell, 'E8F0F8')
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.bold = True

row_cells = table.rows[1].cells
row_cells[0].text = '0:30-1:00'
row_cells[1].text = 'SCREEN: Show login screen\nACTION: Type demo credentials and click Sign In\nCUE: Fade to dashboard after login\nVISUAL: Highlight preference settings on sidebar - dietary restrictions, budget slider, meal type tags'
row_cells[2].text = 'First, you create your account and set your preferences. Tell Campus Bites about your diet, allergies, budget, and meal preferences. The AI uses this to create recommendations just for you.'

doc.add_paragraph()

# Dashboard & Calendar
doc.add_heading('SECTION 3: CALENDAR & RECOMMENDATIONS (1:00 - 1:45)', level=1)

table = doc.add_table(rows=3, cols=3)
table.style = 'Light Grid Accent 1'

hdr_cells = table.rows[0].cells
hdr_cells[0].text = 'Time'
hdr_cells[1].text = 'Visual Action'
hdr_cells[2].text = 'Voiceover'

for cell in hdr_cells:
    shade_cell(cell, 'E8F0F8')
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.bold = True

# Row 1
row1_cells = table.rows[1].cells
row1_cells[0].text = '1:00-1:20'
row1_cells[1].text = 'SCREEN: Pan across weekly calendar\nHIGHLIGHT: Color-coded meal windows (breakfast, lunch, dinner, snacks)\nACTION: Click on Monday breakfast card'
row1_cells[2].text = 'Your dashboard shows a full week of personalized meal recommendations. Each meal is color-coded and synced with your calendar. You can see costs and nutrition at a glance.'

# Row 2
row2_cells = table.rows[2].cells
row2_cells[0].text = '1:20-1:45'
row2_cells[1].text = 'SCREEN: Show meal detail popup\nHIGHLIGHT: Meal name, restaurant, price, nutrition (calories, protein, carbs), restaurant hours on map\nACTION: Click heart icon to favorite'
row2_cells[2].text = 'Click any meal to see full details: where to get it, exactly how much it costs, complete nutrition breakdown, and restaurant hours. Like it? Save it to favorites with one click.'

doc.add_paragraph()

# Analytics & Favorites
doc.add_heading('SECTION 4: FAVORITES & ANALYTICS (1:45 - 2:45)', level=1)

table = doc.add_table(rows=2, cols=3)
table.style = 'Light Grid Accent 1'

hdr_cells = table.rows[0].cells
hdr_cells[0].text = 'Time'
hdr_cells[1].text = 'Visual Action'
hdr_cells[2].text = 'Voiceover'

for cell in hdr_cells:
    shade_cell(cell, 'E8F0F8')
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.bold = True

# Row 1
row_cells = table.rows[1].cells
row_cells[0].text = '1:45-2:45'
row_cells[1].text = 'SCREEN: Click Favorites tab - show saved meals\nACTION: Scroll to show variety\nTRANSITION: Switch to Analytics tab\nVISUAL: Show spending chart, nutrition breakdown, weekly summary\nDEMO: Click on recipe search - show filter by dietary preference and cuisine\nCUE: Mobile responsiveness - rotate to show on phone'
row_cells[2].text = 'Your favorites are always one click away. Plus, Campus Bites learns your patterns. The analytics dashboard shows your spending trends, nutrition insights, and personalized recommendations to help you eat better for less. And it works seamlessly on any device: phone, tablet, or desktop. Everything syncs in real-time.'

doc.add_paragraph()

# Closing
doc.add_heading('SECTION 5: CLOSING (2:45 - 3:00)', level=1)

table = doc.add_table(rows=2, cols=3)
table.style = 'Light Grid Accent 1'

hdr_cells = table.rows[0].cells
hdr_cells[0].text = 'Time'
hdr_cells[1].text = 'Visual Action'
hdr_cells[2].text = 'Voiceover'

for cell in hdr_cells:
    shade_cell(cell, 'E8F0F8')
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.bold = True

row_cells = table.rows[1].cells
row_cells[0].text = '2:45-3:00'
row_cells[1].text = 'SCREEN: Show app on multiple devices (desktop, tablet, phone)\nVISUAL: Fade to Campus Bites logo\nONSCREEN TEXT: Smart Meal Planning. Built for Students.'
row_cells[2].text = 'Stop wasting time on meal decisions and money on random food. Campus Bites does the planning, you enjoy the meals. Start your smarter eating today.'

doc.add_paragraph()
doc.add_paragraph()

# Production Notes
doc.add_heading('PRODUCTION NOTES', level=1)

notes_table = doc.add_table(rows=1, cols=2)
notes_table.style = 'Light Grid Accent 1'

notes_cells = notes_table.rows[0].cells
notes_cells[0].text = 'Technical Setup'
notes_cells[1].text = '- Backend running on port 8000\n- Frontend on port 5173 (localhost)\n- Use Chrome for consistent visuals\n- Zoom to 125% for better visibility\n- Clear cache before recording'

doc.add_paragraph()

recording_tips = doc.add_paragraph()
recording_tips.add_run('Recording Tips:').bold = True
tips = [
    "Record at 1080p or 4K",
    "Use screen capture at 30fps or higher",
    "Add smooth transitions between sections",
    "Keep voiceover calm and conversational",
    "Add subtle background music (optional)",
    "Include lower-third graphics with feature names",
    "Add on-screen text callouts for key features"
]
for tip in tips:
    doc.add_paragraph(tip, style='List Bullet')

doc.add_paragraph()

timing = doc.add_paragraph()
timing.add_run('Timing Breakdown:').bold = True
timings = [
    "Section 1 (Intro): 30 seconds",
    "Section 2 (Setup): 30 seconds",
    "Section 3 (Calendar): 45 seconds",
    "Section 4 (Features): 60 seconds",
    "Section 5 (Closing): 15 seconds",
    "Total: 3 minutes"
]
for t in timings:
    doc.add_paragraph(t, style='List Bullet')

# Save document
output_path = "Campus_Bites_Demo_Video_Script_3min.docx"
doc.save(output_path)
print("Updated script saved: " + output_path)
