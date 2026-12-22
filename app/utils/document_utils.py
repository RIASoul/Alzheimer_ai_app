from docx import Document
import docx
from docx.shared import RGBColor, Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
import qrcode
from io import BytesIO
import os
from flask import current_app

def add_colored_heading(doc, text, color=RGBColor(37, 118, 231), level=1, space_after=0.1):
    # Ajoute un heading avec bande colorée verticale (table 1 col)
    table = doc.add_table(rows=1, cols=1)
    cell = table.cell(0, 0)
    p = cell.paragraphs[0]
    run = p.add_run(text)
    run.font.color.rgb = color
    run.bold = True
    run.font.size = Pt(14 if level == 1 else 11)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    # On colorie la bande à gauche
    cell._tc.get_or_add_tcPr().append(docx.oxml.parse_xml(
        r'<w:shd {} w:fill="e8f1fd"/>'.format(docx.oxml.ns.nsdecls('w'))
    ))
    table.style = 'Table Grid'
    cell.paragraphs[0].space_after = Pt(space_after*12)
    return p

def generate_patient_docx(patient, record, doctor, output_buffer):
    doc = Document()

    # BANNIÈRE BLEUE
    sec = doc.sections[0]
    sec.top_margin = Inches(0.3)
    sec.bottom_margin = Inches(0.3)
    sec.left_margin = Inches(0.6)
    sec.right_margin = Inches(0.6)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    banner = p.add_run('Dossier Médical IA – Portail Médical\n')
    banner.font.color.rgb = RGBColor(37, 118, 231)
    banner.bold = True
    banner.font.size = Pt(22)

    doc.add_paragraph()

    # INFOS PATIENT & MEDECIN DANS UN TABLEAU COLORÉ
    table = doc.add_table(rows=2, cols=2)
    table.style = 'Table Grid'
    table.autofit = False
    for cell in table._cells:
        cell.width = Inches(3)

    table.cell(0,0).text = f'👤 Patient\n\nNom : {patient.first_name} {patient.last_name}\nID : {patient.id}\nEmail : {patient.email}\nDate de naissance : [À compléter]'
    table.cell(0,1).text = f'👨‍⚕️ Médecin Référent\n\nDr. {doctor.last_name} {doctor.first_name}\nSpécialité : {doctor.specialty}\nEmail : {doctor.email}'
    for i in range(2):
        for j in range(2):
            for p in table.cell(i, j).paragraphs:
                p.space_after = Pt(0)
                for run in p.runs:
                    run.font.size = Pt(10)
    table.cell(0,0).paragraphs[0].runs[0].font.bold = True
    table.cell(0,1).paragraphs[0].runs[0].font.bold = True

    doc.add_paragraph()

    # SCORE IA EN ÉVIDENCE (blocs colorés)
    add_colored_heading(doc, "Résumé IA & Analyse IRM", color=RGBColor(34, 197, 94))
    p = doc.add_paragraph()
    run = p.add_run(f"🧠 Score IA : {record.ai_score:.2f}   |   Interprétation IA : {record.ai_analysis}")
    run.bold = True
    run.font.size = Pt(13)
    run.font.color.rgb = RGBColor(34, 197, 94)

    doc.add_paragraph(f'📅 Date de l\'analyse : {record.created_at.strftime("%d/%m/%Y")}')
    if hasattr(record, "mri_image_path") and record.mri_image_path:
        try:
            image_abs_path = os.path.join(current_app.static_folder, record.mri_image_path)
            doc.add_paragraph('Image IRM :')
            doc.add_picture(image_abs_path, width=Inches(2.3))
        except Exception as e:
            doc.add_paragraph(f'Image IRM non trouvée ({e})')

    doc.add_paragraph()

    # TABLEAU DES ANTECEDENTS ET SYMPTÔMES
    add_colored_heading(doc, "Synthèse médicale", color=RGBColor(37, 118, 231))
    table2 = doc.add_table(rows=4, cols=2)
    table2.style = 'Table Grid'
    table2.cell(0,0).text = "Antécédents médicaux"
    table2.cell(0,1).text = "Symptômes rapportés"
    table2.cell(1,0).text = f"Diabète : {'Oui' if record.diabetes else 'Non'}\nHypertension : {'Oui' if record.hypertension else 'Non'}\nAVC : {'Oui' if record.stroke else 'Non'}\nATCD fam. Alzheimer : {'Oui' if record.family_history else 'Non'}"
    table2.cell(1,1).text = (
        f"Perte de mémoire : {record.memory_loss}\n"
        f"Désorientation : {record.disorientation}\n"
        f"Difficultés de planification : {record.planning_difficulty}\n"
        f"Changements d’humeur : {record.mood_change}"
    )
    table2.cell(2,0).text = "Médicaments actuels"
    table2.cell(2,1).text = "Commentaires patient"
    table2.cell(3,0).text = f"{getattr(record, 'current_medication', 'Non renseigné') or 'Non renseigné'}"
    table2.cell(3,1).text = f"{getattr(record, 'notes', 'Non renseigné') or 'Non renseigné'}"
    for row in table2.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.space_after = Pt(0)
                for run in p.runs:
                    run.font.size = Pt(9)
    doc.add_paragraph()

    # AVIS, DIAG, COMMENTAIRES (BLANC, mais aéré)
    add_colored_heading(doc, "Validation & diagnostic du médecin", color=RGBColor(52, 144, 220))
    doc.add_paragraph("Avis du médecin :\n\n.................................................")
    doc.add_paragraph("Diagnostic final :\n\n.................................................")
    doc.add_paragraph("Commentaires :\n\n.................................................")
    doc.add_paragraph()

    # Recommandations
    add_colored_heading(doc, "Recommandations", color=RGBColor(34, 197, 94))
    doc.add_paragraph('□ Bilan neuropsychologique   □ Réévaluation dans 6 mois   □ Traitement médicamenteux')

    # TABLEAU BAS : date, signature, QR
    table3 = doc.add_table(rows=1, cols=3)
    row_cells = table3.rows[0].cells
    # 1. Date
    date_p = row_cells[0].paragraphs[0]
    date_p.add_run('Date : ').bold = True
    date_p.add_run(record.created_at.strftime("%d/%m/%Y"))
    # 2. Signature
    sig_p = row_cells[1].paragraphs[0]
    sig_p.add_run('Signature du médecin :\n').bold = True
    signature_path = os.path.join(current_app.static_folder, 'uploads', 'doctor_1_signature.png')
    if os.path.exists(signature_path):
        sig_p.add_run().add_picture(signature_path, width=Inches(1.1))
    else:
        sig_p.add_run('[Zone réservée]')
    # 3. QR code
    qr_p = row_cells[2].paragraphs[0]
    qr_p.add_run('QR Code :\n').bold = True
    qr = qrcode.make(f'https://portail-medical.fr/patient/report/{record.id}')
    buf = BytesIO()
    qr.save(buf, format='PNG')
    buf.seek(0)
    qr_p.add_run().add_picture(buf, width=Inches(1.05))
    doc.add_paragraph(' ')

    doc.save(output_buffer)
