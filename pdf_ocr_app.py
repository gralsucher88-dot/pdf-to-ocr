#!/usr/bin/env python3
"""
PDF OCR – Moderne Benutzeroberfläche
=====================================
Clean & modernes Streamlit-Frontend für OCR auf PDF-Dateien.
"""

import streamlit as st
import subprocess
import tempfile
import os
from pathlib import Path
import shutil
import zipfile
from datetime import datetime

# Page config – clean & modern
st.set_page_config(
    page_title="PDF OCR",
    page_icon="📄",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Custom CSS – HHU Farben (Blau #006AB3 + Weiß)
st.markdown("""
<style>
    .main {
        background-color: #ffffff;
    }
    .stApp {
        background-color: #f0f7fc;
    }
    .stButton>button {
        border-radius: 12px;
        height: 3em;
        font-weight: 600;
        background-color: #006AB3;
        color: white;
    }
    .stButton>button:hover {
        background-color: #005a9a;
    }
    .uploadedFile {
        border-radius: 10px;
    }
    h1 {
        font-weight: 700;
        letter-spacing: -0.5px;
        color: #006AB3;
    }
    .stCaption {
        color: #006AB3;
    }
</style>
""", unsafe_allow_html=True)

st.title("📄 PDF OCR")
st.caption("Konvertiere gescannte PDFs in durchsuchbare Dokumente")

# Subtle process symbols at the top (only during processing)
image_placeholder = st.empty()
citation_placeholder = st.empty()

st.divider()

# File uploader
uploaded_files = st.file_uploader(
    "PDF-Dateien hochladen",
    type=["pdf"],
    accept_multiple_files=True,
    help="Du kannst mehrere Dateien gleichzeitig auswählen"
)

# Options in a clean expander
with st.expander("⚙️ Einstellungen", expanded=False):
    col1, col2 = st.columns(2)
    with col1:
        lang = st.selectbox(
            "Sprache",
            ["deu+eng", "deu", "eng", "deu+eng+fra"],
            index=0,
            help="Tesseract Sprachen"
        )
        force = st.checkbox("OCR erzwingen", value=False, help="Auch bei bereits textbasierten PDFs")
    with col2:
        extract_text = st.checkbox("Text extrahieren", value=True)
        optimize = st.selectbox("Optimierung", [1, 0, 2, 3], index=0, help="0 = keine, 3 = maximal")

process_btn = st.button("OCR starten", use_container_width=True, type="primary", disabled=not uploaded_files)

if process_btn and uploaded_files:
    import time
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    time_text = st.empty()
    
    results = []
    temp_dir = tempfile.mkdtemp()
    start_time = time.time()
    
    try:
        total = len(uploaded_files)
        stages = ["stage_seed.jpg", "stage_plant.jpg", "stage_fruit.jpg", "stage_cycle.jpg"]
        stage_counter = 0
        last_switch = time.time()
        
        for idx, uploaded in enumerate(uploaded_files):
            file_start = time.time()
            elapsed = time.time() - start_time
            percent = int((idx / total) * 100)
            
            # Switch symbols every 1.5 seconds, placed subtly at the top
            if time.time() - last_switch >= 1.5:
                stage_counter = (stage_counter + 1) % len(stages)
                last_switch = time.time()
            image_placeholder.image(stages[stage_counter], width=70)
            
            # Citation only during processing
            with citation_placeholder.container():
                with st.expander("ℹ️", expanded=False):
                    st.caption("Vgl. Hegel, G. W. F.: *Phänomenologie des Geistes*. In: *Gesammelte Werke*, Bd. 9, hrsg. von Wolfgang Bonsiepen und Reinhard Heede. Hamburg: Meiner 1980, S. 10 (Vorrede).")
            
            status_text.info(f"Verarbeite **{uploaded.name}** ({idx+1}/{total}) — {percent}%")
            time_text.caption(f"Vergangene Zeit: {int(elapsed)}s")
            progress_bar.progress(idx / total)
            
            # Save uploaded file
            input_path = Path(temp_dir) / uploaded.name
            with open(input_path, "wb") as f:
                f.write(uploaded.getbuffer())
            
            output_path = Path(temp_dir) / f"{input_path.stem}_ocr.pdf"
            
            # Build ocrmypdf command
            cmd = [
                "ocrmypdf",
                "--language", lang,
                "--optimize", str(optimize),
                "--output-type", "pdf",
                "--tagged-pdf-mode", "ignore",
            ]
            if force:
                cmd.append("--force-ocr")
            
            cmd.extend([str(input_path), str(output_path)])
            
            # Run OCR
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0 and output_path.exists():
                file_info = {
                    "name": uploaded.name,
                    "ocr_pdf": output_path,
                    "success": True
                }
                
                # Extract text if requested
                if extract_text:
                    text_path = Path(temp_dir) / f"{input_path.stem}_ocr.txt"
                    sidecar_cmd = [
                        "ocrmypdf",
                        "--language", lang,
                        "--sidecar", str(text_path),
                        "--output-type", "none",
                        "--tagged-pdf-mode", "ignore",
                    ]
                    if force:
                        sidecar_cmd.insert(1, "--force-ocr")
                    sidecar_cmd.extend([str(input_path), "/dev/null"])
                    
                    subprocess.run(sidecar_cmd, capture_output=True, text=True)
                    
                    if text_path.exists():
                        file_info["text"] = text_path
                
                results.append(file_info)
                status_text.success(f"✅ {uploaded.name} fertig")
            else:
                results.append({
                    "name": uploaded.name,
                    "success": False,
                    "error": result.stderr[:500]
                })
                status_text.error(f"❌ Fehler bei {uploaded.name}")
            
            progress_bar.progress((idx + 1) / total)
        
        total_time = int(time.time() - start_time)
        progress_bar.empty()
        status_text.empty()
        time_text.success(f"Fertig in {total_time} Sekunden")
        image_placeholder.empty()
        citation_placeholder.empty()
        
        # Show results
        st.subheader("Ergebnisse")
        
        successful = [r for r in results if r["success"]]
        failed = [r for r in results if not r["success"]]
        
        if successful:
            st.subheader("Einzelne Dateien")
            
            # Individual downloads first
            for r in successful:
                with st.container():
                    st.markdown(f"**{r['name']}**")
                    cols = st.columns([2, 1])
                    with cols[0]:
                        st.download_button(
                            "📄 Durchsuchbares PDF",
                            data=r["ocr_pdf"].read_bytes(),
                            file_name=r["ocr_pdf"].name,
                            mime="application/pdf",
                            key=f"pdf_{r['name']}"
                        )
                    if "text" in r:
                        with cols[1]:
                            st.download_button(
                                "📝 Text",
                                data=r["text"].read_text(encoding="utf-8"),
                                file_name=r["text"].name,
                                mime="text/plain",
                                key=f"txt_{r['name']}"
                            )
                    st.divider()
            
            # ZIP as optional secondary option
            with st.expander("📦 Alle Ergebnisse als ZIP herunterladen"):
                zip_path = Path(temp_dir) / f"ocr_ergebnisse_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
                with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                    for r in successful:
                        zf.write(r["ocr_pdf"], r["ocr_pdf"].name)
                        if "text" in r:
                            zf.write(r["text"], r["text"].name)
                
                st.download_button(
                    label="ZIP herunterladen",
                    data=zip_path.read_bytes(),
                    file_name=zip_path.name,
                    mime="application/zip",
                    use_container_width=True
                )
        
        if failed:
            st.warning(f"{len(failed)} Datei(en) fehlgeschlagen")
            for r in failed:
                with st.expander(f"❌ {r['name']}"):
                    st.code(r.get("error", "Unbekannter Fehler"))
    
    except Exception as e:
        st.error(f"Unerwarteter Fehler: {e}")
    finally:
        # Cleanup temp directory
        shutil.rmtree(temp_dir, ignore_errors=True)

elif not uploaded_files:
    st.info("⬆️ Lade eine oder mehrere PDF-Dateien hoch, um zu starten.")

st.divider()
st.caption("Powered by ocrmypdf + Tesseract")
