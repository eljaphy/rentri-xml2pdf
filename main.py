#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
RENTRI XML → PDF Converter
- GUI Desktop con Tkinter
- Selezione singolo file o cartella
- Converte ogni .xml / .xfir in .pdf con lo stesso nome nella stessa cartella

Requisiti:
    pip install reportlab
"""

import threading
import xml.etree.ElementTree as ET
from pathlib import Path

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.enums import TA_CENTER
from reportlab.lib import colors


# ================== LOGICA DI CONVERSIONE ==================

class RENTRIConverter:
    """
    Converter per XML registri RENTRI (schema:
    urn:it:rentri:registri:1.0 e urn:it:rentri:movimenti:1.0)
    """

    def __init__(self, xml_path: Path):
        self.xml_path = Path(xml_path)
        self.tree = ET.parse(self.xml_path)
        self.root = self.tree.getroot()
        self.ns = {
            'reg': 'urn:it:rentri:registri:1.0',
            'mov': 'urn:it:rentri:movimenti:1.0',
            'ds': 'http://www.w3.org/2000/09/xmldsig#'
        }

    def extract_metadata(self):
        eregi = self.root.find('.//reg:eREGI', self.ns)

        def get_text(node, path):
            el = node.find(path, self.ns) if node is not None else None
            return el.text if el is not None else 'N/D'

        return {
            'identificativo': get_text(eregi, 'reg:Identificativo'),
            'operatore_cf': get_text(eregi, './/reg:CodiceFiscale'),
            'operatore_nome': get_text(eregi, './/reg:Denominazione'),
            'num_iscr_sito': get_text(self.root, './/reg:NumIscrSito'),
            'data_richiesta': get_text(self.root, './/reg:DataRichiesta')
        }

    def extract_movimenti(self):
        movimenti = []

        for movimento in self.root.findall('.//reg:Movimento', self.ns):
            refs = movimento.find('.//mov:Riferimenti', self.ns)
            rifiuto = movimento.find('.//mov:Rifiuto', self.ns)

            def t(node, path):
                el = node.find(path, self.ns) if node is not None else None
                return el.text if el is not None else ''

            valore = t(rifiuto, './/mov:Valore')
            um = t(rifiuto, './/mov:UnitaMisura')
            quantita = f"{valore} {um}".strip() if valore or um else ''

            row = {
                'progressivo': t(refs, './/mov:Progressivo'),
                'data_registrazione': t(refs, './/mov:DataOraRegistrazione'),
                'causale': t(refs, './/mov:CausaleOperazione'),
                'codice_eer': t(rifiuto, './/mov:CodiceEer'),
                'quantita': quantita,
                'fir_numero': t(movimento, './/mov:NumeroFir')
            }
            movimenti.append(row)

        return movimenti

    def generate_pdf(self, output_path: Path):
        output_path = Path(output_path)

        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            rightMargin=15 * mm,
            leftMargin=15 * mm,
            topMargin=15 * mm,
            bottomMargin=15 * mm,
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'Title',
            parent=styles['Title'],
            alignment=TA_CENTER,
            fontSize=14,
            spaceAfter=20
        )

        story = []

        # Titolo
        story.append(Paragraph("<b>REGISTRO RENTRI</b>", title_style))
        story.append(Paragraph(self.xml_path.name, styles['Normal']))
        story.append(Spacer(1, 15))

        # Metadati
        meta = self.extract_metadata()
        meta_data = [
            ['Identificativo', meta['identificativo']],
            ['Operatore', f"{meta['operatore_nome']} ({meta['operatore_cf']})"],
            ['N° Iscr. Sito', meta['num_iscr_sito']],
            ['Data richiesta', meta['data_richiesta']],
        ]

        meta_table = Table(meta_data, colWidths=[60 * mm, 110 * mm])
        meta_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('BACKGROUND', (0, 1), (-1, -1), colors.whitesmoke),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
        ]))

        story.append(meta_table)
        story.append(Spacer(1, 20))

        # Movimenti
        movimenti = self.extract_movimenti()
        if movimenti:
            story.append(Paragraph("<b>Movimenti registro</b>", styles['Heading2']))
            story.append(Spacer(1, 8))

            headers = ['Prog.', 'Data', 'Causale', 'CER', 'Q.tà', 'FIR']
            data = [headers]

            for m in movimenti:
                data.append([
                    m['progressivo'],
                    m['data_registrazione'][:10] if m['data_registrazione'] else '',
                    m['causale'],
                    m['codice_eer'],
                    m['quantita'],
                    m['fir_numero'],
                ])

            table = Table(
                data,
                colWidths=[12 * mm, 22 * mm, 18 * mm, 18 * mm, 22 * mm, 40 * mm]
            )
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.green),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1),
                 [colors.white, colors.lightgrey]),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
            ]))

            story.append(table)

        doc.build(story)


# ================== INTERFACCIA GRAFICA ==================

class RENTRIApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("RENTRI XML → PDF")
        self.root.geometry("600x420")
        self.root.resizable(False, False)

        self.root.configure(bg="#f0f4f8")

        self.progress = None
        self.status_label = None
        self.log_widget = None

        self._build_ui()

    def _build_ui(self):
        header = tk.Label(
            self.root,
            text="RENTRI XML → PDF",
            font=("Segoe UI", 18, "bold"),
            bg="#f0f4f8",
            fg="#1f4e79"
        )
        header.pack(pady=15)

        sub = tk.Label(
            self.root,
            text="Seleziona file singolo o cartella.\nI PDF verranno creati con lo stesso nome nella stessa cartella.",
            font=("Segoe UI", 10),
            bg="#f0f4f8",
            fg="#555"
        )
        sub.pack(pady=5)

        frame_buttons = tk.Frame(self.root, bg="#f0f4f8")
        frame_buttons.pack(pady=15)

        btn_file = tk.Button(
            frame_buttons,
            text="📁 Seleziona file XML",
            command=self.select_file,
            font=("Segoe UI", 11),
            bg="#4CAF50",
            fg="white",
            width=20,
            height=2
        )
        btn_file.grid(row=0, column=0, padx=10, pady=5)

        btn_folder = tk.Button(
            frame_buttons,
            text="📂 Seleziona cartella",
            command=self.select_folder,
            font=("Segoe UI", 11),
            bg="#2196F3",
            fg="white",
            width=20,
            height=2
        )
        btn_folder.grid(row=0, column=1, padx=10, pady=5)

        self.progress = ttk.Progressbar(self.root, length=450, mode="determinate")
        self.progress.pack(pady=10)

        self.status_label = tk.Label(
            self.root,
            text="Pronto.",
            font=("Segoe UI", 9),
            bg="#f0f4f8",
            fg="#333"
        )
        self.status_label.pack()

        self.log_widget = tk.Text(self.root, height=10, width=70, state="disabled")
        self.log_widget.pack(padx=20, pady=10)

    def log(self, text: str):
        self.log_widget.config(state="normal")
        self.log_widget.insert("end", text + "\n")
        self.log_widget.see("end")
        self.log_widget.config(state="disabled")
        self.root.update_idletasks()

    def select_file(self):
        path = filedialog.askopenfilename(
            title="Seleziona file XML RENTRI",
            filetypes=[("XML files", "*.xml *.xfir"), ("Tutti i file", "*.*")]
        )
        if path:
            self.convert_files([Path(path)])

    def select_folder(self):
        folder = filedialog.askdirectory(title="Seleziona cartella con XML RENTRI")
        if not folder:
            return
        folder = Path(folder)

        files = []
        for ext in ("*.xml", "*.xfir"):
            files.extend(folder.glob(ext))

        if not files:
            messagebox.showwarning("Nessun file", "Nessun XML/XFIR trovato nella cartella.")
            return

        self.convert_files(files)

    def convert_files(self, paths):
        paths = [Path(p) for p in paths]

        def worker():
            total = len(paths)
            self.progress["maximum"] = total
            self.progress["value"] = 0
            self.status_label.config(text=f"Conversione in corso... 0/{total}")
            self.log(f"Inizio conversione di {total} file...")

            converted = 0

            for idx, xml_path in enumerate(paths, start=1):
                try:
                    converter = RENTRIConverter(xml_path)
                    pdf_path = xml_path.with_suffix(".pdf")
                    converter.generate_pdf(pdf_path)
                    converted += 1
                    self.log(f"✅ {xml_path.name} → {pdf_path.name}")
                except Exception as e:
                    self.log(f"❌ Errore su {xml_path}: {e}")

                self.progress["value"] = idx
                self.status_label.config(text=f"Conversione in corso... {idx}/{total}")
                self.root.update_idletasks()

            self.status_label.config(text=f"Completato: {converted}/{total} file convertiti.")
            messagebox.showinfo("Completato", f"{converted} di {total} file convertiti con successo.")

        threading.Thread(target=worker, daemon=True).start()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = RENTRIApp()
    app.run()
