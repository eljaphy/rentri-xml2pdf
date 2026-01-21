# RENTRI XML to PDF Converter

Questo script Python converte i file XML del RENTRI (Registro Elettronico Nazionale sulla Tracciabilità dei Rifiuti) in documenti PDF.

## Funzionalità

- **GUI Desktop**: Interfaccia grafica semplice realizzata con Tkinter.
- **Selezione Multipla**: Permette di selezionare un singolo file XML o un'intera cartella per la conversione in blocco.
- **Conversione Automatica**: Converte ogni file `.xml` o `.xfir` trovato in un file `.pdf` con lo stesso nome, salvandolo nella stessa directory.

## Requisiti

Per eseguire lo script, è necessario installare le dipendenze:

```bash
pip install reportlab
```

## Utilizzo

Eseguire lo script `main.py`:

```bash
python main.py
```

Dall'interfaccia grafica, scegliere se convertire un file singolo o tutti i file in una cartella.