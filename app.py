import streamlit as st
import pandas as pd
import numpy as np
import hashlib
import io
import base64
from datetime import datetime
from typing import Dict, List, Tuple, Optional
import re

# Configure page
st.set_page_config(
    page_title="Protein Chain Builder",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        text-align: center;
        padding: 1rem 0;
        border-bottom: 2px solid #f0f0f0;
        margin-bottom: 2rem;
    }
    .status-bar {
        background: #f8f9fa;
        padding: 0.5rem 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
        border-left: 4px solid #007bff;
    }
    .fragment-item {
        background: white;
        border: 1px solid #e0e0e0;
        border-radius: 0.3rem;
        padding: 0.5rem;
        margin: 0.2rem 0;
        cursor: pointer;
        transition: all 0.2s;
    }
    .fragment-item:hover {
        border-color: #007bff;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .construct-builder {
        min-height: 200px;
        border: 2px dashed #ccc;
        border-radius: 0.5rem;
        padding: 1rem;
    }
    .sequence-display {
        font-family: 'Courier New', monospace;
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 0.3rem;
        word-break: break-all;
        max-height: 200px;
        overflow-y: auto;
    }
    .quick-stats {
        background: #e3f2fd;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Valid amino acids
STRICT_AA = set("ACDEFGHIKLMNPQRSTVWY")
LENIENT_AA = STRICT_AA | set("XBZUO")

class ProteinChainBuilder:
    def __init__(self):
        self.initialize_session_state()
    
    def initialize_session_state(self):
        """Initialize all session state variables"""
        if 'fragments_df' not in st.session_state:
            st.session_state.fragments_df = None
        if 'selected_fragments' not in st.session_state:
            st.session_state.selected_fragments = []
        if 'current_construct_name' not in st.session_state:
            st.session_state.current_construct_name = "Construct_1"
        if 'saved_constructs' not in st.session_state:
            st.session_state.saved_constructs = []
        if 'search_term' not in st.session_state:
            st.session_state.search_term = ""
        if 'validation_strict' not in st.session_state:
            st.session_state.validation_strict = True
        if 'file_hash' not in st.session_state:
            st.session_state.file_hash = None
        if 'rejected_rows' not in st.session_state:
            st.session_state.rejected_rows = None

    @st.cache_data
    def parse_file(_self, file_content: bytes, file_name: str, name_col: str, seq_col: str) -> Tuple[pd.DataFrame, str]:
        """Parse uploaded file and return dataframe with file hash"""
        file_hash = hashlib.md5(file_content + name_col.encode() + seq_col.encode()).hexdigest()
        
        try:
            if file_name.endswith('.csv'):
                # Try fast parsing with pyarrow if available
                try:
                    df = pd.read_csv(io.BytesIO(file_content), engine='pyarrow')
                except:
                    df = pd.read_csv(io.BytesIO(file_content))
            else:  # Excel files
                df = pd.read_excel(io.BytesIO(file_content))
            
            return df, file_hash
        except Exception as e:
            st.error(f"Error parsing file: {str(e)}")
            return pd.DataFrame(), ""

    def detect_columns(self, df: pd.DataFrame) -> Dict[str, List[str]]:
        """Auto-detect potential name and sequence columns"""
        name_candidates = []
        seq_candidates = []
        
        name_patterns = ['fragment_name', 'name', 'protein_name', 'id', 'label']
        seq_patterns = ['sequence', 'aa_sequence', 'aa', 'seq']
        
        columns_lower = [col.lower().strip() for col in df.columns]
        
        for i, col_lower in enumerate(columns_lower):
            original_col = df.columns[i]
            
            # Check for name columns
            if any(pattern in col_lower for pattern in name_patterns):
                name_candidates.append(original_col)
            
            # Check for sequence columns
            if any(pattern in col_lower for pattern in seq_patterns):
                seq_candidates.append(original_col)
        
        return {"name": name_candidates, "sequence": seq_candidates}

    def validate_sequence(self, sequence: str, strict: bool = True) -> bool:
        """Validate amino acid sequence"""
        if not sequence or not isinstance(sequence, str):
            return False
        
        sequence = sequence.strip().upper()
        valid_chars = STRICT_AA if strict else LENIENT_AA
        
        return all(char in valid_chars for char in sequence)

    def clean_and_validate_data(self, df: pd.DataFrame, name_col: str, seq_col: str, strict: bool = True) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Clean and validate the dataframe"""
        # Create a copy for processing
        clean_df = df.copy()
        rejected_rows = []
        
        # Clean whitespace
        clean_df[name_col] = clean_df[name_col].astype(str).str.strip()
        clean_df[seq_col] = clean_df[seq_col].astype(str).str.strip()
        
        # Track original indices for rejected rows
        original_indices = clean_df.index.tolist()
        
        for idx, row in clean_df.iterrows():
            name = row[name_col]
            sequence = row[seq_col]
            
            # Check for empty values
            if pd.isna(name) or name == '' or name == 'nan':
                rejected_rows.append({
                    'original_index': idx,
                    'name': name,
                    'sequence': sequence,
                    'reason': 'Empty name'
                })
                continue
            
            if pd.isna(sequence) or sequence == '' or sequence == 'nan':
                rejected_rows.append({
                    'original_index': idx,
                    'name': name,
                    'sequence': sequence,
                    'reason': 'Empty sequence'
                })
                continue
            
            # Validate sequence
            if not self.validate_sequence(sequence, strict):
                rejected_rows.append({
                    'original_index': idx,
                    'name': name,
                    'sequence': sequence,
                    'reason': f'Invalid amino acids (strict: {strict})'
                })
        
        # Remove rejected rows
        rejected_indices = [row['original_index'] for row in rejected_rows]
        clean_df = clean_df.drop(rejected_indices)
        
        # Create rejected dataframe
        rejected_df = pd.DataFrame(rejected_rows) if rejected_rows else pd.DataFrame()
        
        return clean_df, rejected_df

    def calculate_sequence_stats(self, sequence: str) -> Dict:
        """Calculate basic sequence statistics"""
        if not sequence:
            return {}
        
        composition = {}
        for aa in STRICT_AA:
            count = sequence.count(aa)
            if count > 0:
                composition[aa] = round(count / len(sequence) * 100, 1)
        
        return {
            'length': len(sequence),
            'composition': composition
        }

    def estimate_isoelectric_point(self, sequence: str) -> float:
        """Simple isoelectric point estimation"""
        # Simplified pKa values for basic estimation
        pka_values = {
            'D': 3.9, 'E': 4.3, 'H': 6.0, 'C': 8.3, 'Y': 10.9, 'K': 10.5, 'R': 12.5
        }
        
        if not sequence:
            return 0.0
        
        # Count charged residues
        positive = sequence.count('K') + sequence.count('R') + sequence.count('H')
        negative = sequence.count('D') + sequence.count('E')
        
        # Simple approximation
        if positive + negative == 0:
            return 7.0
        
        return round(7.0 + (positive - negative) / len(sequence) * 5, 2)

    def get_filtered_fragments(self, df: pd.DataFrame, name_col: str, seq_col: str, search_term: str = "", min_length: int = 0, max_length: int = 10000) -> pd.DataFrame:
        """Filter fragments based on search and length criteria"""
        if df is None or df.empty:
            return pd.DataFrame()
        
        filtered_df = df.copy()
        
        # Search filter
        if search_term:
            search_lower = search_term.lower()
            mask = (
                filtered_df[name_col].str.lower().str.contains(search_lower, na=False) |
                filtered_df[seq_col].str.lower().str.contains(search_lower, na=False)
            )
            filtered_df = filtered_df[mask]
        
        # Length filter
        filtered_df['seq_length'] = filtered_df[seq_col].str.len()
        filtered_df = filtered_df[
            (filtered_df['seq_length'] >= min_length) &
            (filtered_df['seq_length'] <= max_length)
        ]
        
        return filtered_df.drop('seq_length', axis=1)

    def render_header(self):
        """Render the main header with quick start instructions"""
        st.markdown('<div class="main-header">', unsafe_allow_html=True)
        st.title("🧬 Protein Chain Builder")
        st.markdown("**Build protein constructs by uploading fragments and drag-dropping them into chains**")
        st.markdown('</div>', unsafe_allow_html=True)
        
        with st.expander("📖 Quick Start Guide", expanded=False):
            st.markdown("""
            1. **Upload** your CSV/Excel file with fragment names and sequences
            2. **Map columns** to identify fragment names and amino acid sequences
            3. **Search & Add** fragments from the library to your construct builder
            4. **Drag & Drop** to reorder fragments in your desired sequence
            5. **Save constructs** and **Export to CSV** when ready
            """)

    def render_file_upload(self):
        """Render file upload and column detection section"""
        st.header("📁 File Upload & Column Detection")
        
        uploaded_file = st.file_uploader(
            "Upload CSV or Excel file with protein fragments",
            type=['csv', 'xlsx', 'xls'],
            help="File should contain fragment names and amino acid sequences"
        )
        
        if uploaded_file is not None:
            # Read file content for hashing
            file_content = uploaded_file.read()
            uploaded_file.seek(0)  # Reset file pointer
            
            # Parse file
            try:
                if uploaded_file.name.endswith('.csv'):
                    df = pd.read_csv(uploaded_file)
                else:
                    df = pd.read_excel(uploaded_file)
                
                # Auto-detect columns
                candidates = self.detect_columns(df)
                
                col1, col2 = st.columns(2)
                
                with col1:
                    if candidates["name"]:
                        name_col = st.selectbox(
                            "Fragment Name Column",
                            candidates["name"],
                            help="Select the column containing fragment names"
                        )
                    else:
                        name_col = st.selectbox(
                            "Fragment Name Column",
                            df.columns.tolist(),
                            help="No name column auto-detected. Please select manually."
                        )
                
                with col2:
                    if candidates["sequence"]:
                        seq_col = st.selectbox(
                            "Sequence Column",
                            candidates["sequence"],
                            help="Select the column containing amino acid sequences"
                        )
                    else:
                        seq_col = st.selectbox(
                            "Sequence Column",
                            df.columns.tolist(),
                            help="No sequence column auto-detected. Please select manually."
                        )
                
                # Validation settings
                st.session_state.validation_strict = st.checkbox(
                    "Strict validation (only standard 20 amino acids)",
                    value=st.session_state.validation_strict,
                    help="Uncheck to allow ambiguous amino acids (X, B, Z, U, O)"
                )
                
                if st.button("Process File", type="primary"):
                    with st.spinner("Processing file..."):
                        # Clean and validate data
                        clean_df, rejected_df = self.clean_and_validate_data(
                            df, name_col, seq_col, st.session_state.validation_strict
                        )
                        
                        if not clean_df.empty:
                            st.session_state.fragments_df = clean_df
                            st.session_state.rejected_rows = rejected_df
                            st.session_state.file_hash = hashlib.md5(file_content).hexdigest()
                            
                            # Show results
                            st.success(f"✅ Successfully loaded {len(clean_df)} fragments")
                            
                            # Data preview
                            st.subheader("📊 Data Preview")
                            preview_df = clean_df[[name_col, seq_col]].head()
                            preview_df['Length'] = preview_df[seq_col].str.len()
                            st.dataframe(preview_df, use_container_width=True)
                            
                            # Data quality panel
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric("Total Fragments", len(clean_df))
                            with col2:
                                unique_seqs = clean_df[seq_col].nunique()
                                st.metric("Unique Sequences", unique_seqs)
                            with col3:
                                rejected_count = len(rejected_df) if not rejected_df.empty else 0
                                st.metric("Rejected Rows", rejected_count)
                            
                            # Show rejected rows if any
                            if not rejected_df.empty:
                                with st.expander(f"⚠️ {len(rejected_df)} rejected rows", expanded=False):
                                    st.dataframe(rejected_df, use_container_width=True)
                                    
                                    # Download rejected rows
                                    csv_rejected = rejected_df.to_csv(index=False)
                                    st.download_button(
                                        label="📥 Download Rejected Rows CSV",
                                        data=csv_rejected,
                                        file_name=f"rejected_rows_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                                        mime="text/csv"
                                    )
                        else:
                            st.error("❌ No valid fragments found after validation")
                            if not rejected_df.empty:
                                st.dataframe(rejected_df, use_container_width=True)
                
            except Exception as e:
                st.error(f"Error processing file: {str(e)}")
        
        return st.session_state.fragments_df is not None

    def render_main_interface(self):
        """Render the main three-column interface"""
        if st.session_state.fragments_df is None:
            st.info("👆 Please upload and process a file first")
            return
        
        # Get column names
        df = st.session_state.fragments_df
        name_col = df.columns[0]  # Assuming first column is name after processing
        seq_col = df.columns[1]   # Assuming second column is sequence after processing
        
        # Three column layout
        col1, col2, col3 = st.columns([1, 1, 1])
        
        with col1:
            self.render_fragment_library(df, name_col, seq_col)
        
        with col2:
            self.render_construct_builder()
        
        with col3:
            self.render_output_panel(seq_col)

    def render_fragment_library(self, df: pd.DataFrame, name_col: str, seq_col: str):
        """Render the fragment library with search and filters"""
        st.header("🧪 Fragment Library")
        
        # Search and filters
        search_term = st.text_input(
            "🔍 Search fragments",
            value=st.session_state.search_term,
            placeholder="Search by name or sequence...",
            key="search_input"
        )
        st.session_state.search_term = search_term
        
        col1, col2 = st.columns(2)
        with col1:
            min_length = st.number_input("Min Length", min_value=0, value=0, step=1)
        with col2:
            max_length = st.number_input("Max Length", min_value=1, value=10000, step=1)
        
        # Filter fragments
        filtered_df = self.get_filtered_fragments(df, name_col, seq_col, search_term, min_length, max_length)
        
        st.write(f"Showing {len(filtered_df)} of {len(df)} fragments")
        
        # Display fragments with pagination
        items_per_page = 20
        total_pages = (len(filtered_df) - 1) // items_per_page + 1 if len(filtered_df) > 0 else 0
        
        if total_pages > 1:
            page = st.selectbox("Page", range(1, total_pages + 1)) - 1
        else:
            page = 0
        
        start_idx = page * items_per_page
        end_idx = min(start_idx + items_per_page, len(filtered_df))
        page_df = filtered_df.iloc[start_idx:end_idx]
        
        # Display fragments
        for idx, row in page_df.iterrows():
            name = row[name_col]
            sequence = row[seq_col]
            length = len(sequence)
            
            # Truncate sequence for display
            display_seq = sequence[:20] + "..." if len(sequence) > 20 else sequence
            
            col_info, col_button = st.columns([3, 1])
            
            with col_info:
                st.markdown(f"""
                <div class="fragment-item" title="{sequence}">
                    <strong>{name}</strong><br>
                    <small>Length: {length} | {display_seq}</small>
                </div>
                """, unsafe_allow_html=True)
            
            with col_button:
                if st.button("➕", key=f"add_{idx}", help="Add to builder"):
                    fragment_data = {
                        'name': name,
                        'sequence': sequence,
                        'length': length
                    }
                    if fragment_data not in st.session_state.selected_fragments:
                        st.session_state.selected_fragments.append(fragment_data)
                        st.rerun()

    def render_construct_builder(self):
        """Render the construct builder with drag-and-drop simulation"""
        st.header("🔗 Construct Builder")
        
        # Construct name input
        st.session_state.current_construct_name = st.text_input(
            "Construct Name",
            value=st.session_state.current_construct_name,
            key="construct_name_input"
        )
        
        st.markdown('<div class="construct-builder">', unsafe_allow_html=True)
        
        if not st.session_state.selected_fragments:
            st.info("Add fragments from the library to start building")
        else:
            st.write(f"**{len(st.session_state.selected_fragments)} fragments selected**")
            
            # Display selected fragments with reorder controls
            for i, fragment in enumerate(st.session_state.selected_fragments):
                col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
                
                with col1:
                    st.write(f"**{fragment['name']}** ({fragment['length']} aa)")
                
                with col2:
                    if st.button("⬆️", key=f"up_{i}", disabled=i == 0, help="Move up"):
                        if i > 0:
                            st.session_state.selected_fragments[i], st.session_state.selected_fragments[i-1] = \
                                st.session_state.selected_fragments[i-1], st.session_state.selected_fragments[i]
                            st.rerun()
                
                with col3:
                    if st.button("⬇️", key=f"down_{i}", disabled=i == len(st.session_state.selected_fragments)-1, help="Move down"):
                        if i < len(st.session_state.selected_fragments) - 1:
                            st.session_state.selected_fragments[i], st.session_state.selected_fragments[i+1] = \
                                st.session_state.selected_fragments[i+1], st.session_state.selected_fragments[i]
                            st.rerun()
                
                with col4:
                    if st.button("🗑️", key=f"remove_{i}", help="Remove"):
                        st.session_state.selected_fragments.pop(i)
                        st.rerun()
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Control buttons
        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("🗑️ Clear All", help="Remove all fragments"):
                st.session_state.selected_fragments = []
                st.rerun()
        
        with col2:
            if st.button("💾 Save Construct", disabled=not st.session_state.selected_fragments):
                self.save_current_construct()
                st.success("Construct saved!")
                st.rerun()
        
        with col3:
            if st.button("🆕 New Construct"):
                st.session_state.selected_fragments = []
                construct_num = len(st.session_state.saved_constructs) + 1
                st.session_state.current_construct_name = f"Construct_{construct_num}"
                st.rerun()

    def save_current_construct(self):
        """Save the current construct to the saved list"""
        if not st.session_state.selected_fragments:
            return
        
        # Concatenate sequences
        concatenated_seq = "".join([f['sequence'] for f in st.session_state.selected_fragments])
        
        construct = {
            'name': st.session_state.current_construct_name,
            'fragments': st.session_state.selected_fragments.copy(),
            'sequence': concatenated_seq,
            'length': len(concatenated_seq),
            'fragment_count': len(st.session_state.selected_fragments),
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        st.session_state.saved_constructs.append(construct)

    def render_output_panel(self, seq_col: str):
        """Render the output panel with live preview and export options"""
        st.header("📊 Output & Export")
        
        # Live concatenation preview
        if st.session_state.selected_fragments:
            concatenated_seq = "".join([f['sequence'] for f in st.session_state.selected_fragments])
            total_length = len(concatenated_seq)
            
            # Status bar
            st.markdown(f"""
            <div class="status-bar">
                <strong>{len(st.session_state.selected_fragments)} fragments selected • Final length: {total_length} aa</strong>
            </div>
            """, unsafe_allow_html=True)
            
            # Sequence display
            st.subheader("🧬 Concatenated Sequence")
            st.markdown(f'<div class="sequence-display">{concatenated_seq}</div>', unsafe_allow_html=True)
            
            # Copy to clipboard (simplified)
            st.code(concatenated_seq, language=None)
            
            # Quick stats
            if st.checkbox("Show composition analysis", value=False):
                stats = self.calculate_sequence_stats(concatenated_seq)
                pi_estimate = self.estimate_isoelectric_point(concatenated_seq)
                
                st.markdown('<div class="quick-stats">', unsafe_allow_html=True)
                st.write("**Sequence Statistics:**")
                st.write(f"- Length: {stats['length']} aa")
                st.write(f"- Estimated pI: {pi_estimate}")
                
                if 'composition' in stats:
                    st.write("**Amino Acid Composition (%):**")
                    comp_text = " • ".join([f"{aa}: {pct}%" for aa, pct in sorted(stats['composition'].items())])
                    st.write(comp_text)
                st.markdown('</div>', unsafe_allow_html=True)
        
        else:
            st.info("Add fragments to see live preview")
        
        # Saved constructs
        if st.session_state.saved_constructs:
            st.subheader("💾 Saved Constructs")
            st.write(f"**{len(st.session_state.saved_constructs)} constructs saved**")
            
            for i, construct in enumerate(st.session_state.saved_constructs):
                with st.expander(f"{construct['name']} ({construct['length']} aa, {construct['fragment_count']} fragments)"):
                    st.write(f"**Created:** {construct['created_at']}")
                    st.write(f"**Fragments:** {' → '.join([f['name'] for f in construct['fragments']])}")
                    st.code(construct['sequence'], language=None)
                    
                    if st.button(f"🗑️ Remove", key=f"remove_construct_{i}"):
                        st.session_state.saved_constructs.pop(i)
                        st.rerun()
        
        # Export section
        st.subheader("📥 Export Options")
        
        export_current = st.checkbox("Include current construct in export", value=True)
        export_components = st.checkbox("Include component mapping CSV", value=False)
        
        if st.button("📊 Export to CSV", type="primary", disabled=not st.session_state.saved_constructs and not (export_current and st.session_state.selected_fragments)):
            self.export_to_csv(export_current, export_components)

    def export_to_csv(self, include_current: bool, include_components: bool):
        """Export constructs to CSV format"""
        constructs_to_export = st.session_state.saved_constructs.copy()
        
        # Add current construct if requested
        if include_current and st.session_state.selected_fragments:
            concatenated_seq = "".join([f['sequence'] for f in st.session_state.selected_fragments])
            current_construct = {
                'name': st.session_state.current_construct_name,
                'fragments': st.session_state.selected_fragments.copy(),
                'sequence': concatenated_seq,
                'length': len(concatenated_seq),
                'fragment_count': len(st.session_state.selected_fragments),
                'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            constructs_to_export.append(current_construct)
        
        if not constructs_to_export:
            st.warning("No constructs to export")
            return
        
        # Create main constructs CSV
        constructs_data = []
        for construct in constructs_to_export:
            constructs_data.append({
                'construct_name': construct['name'],
                'concatenated_sequence': construct['sequence'],
                'length': construct['length'],
                'fragment_count': construct['fragment_count'],
                'fragment_names_joined': ' | '.join([f['name'] for f in construct['fragments']]),
                'fragment_ids_joined': ' | '.join([str(i) for i in range(len(construct['fragments']))]),
                'created_at': construct['created_at']
            })
        
        constructs_df = pd.DataFrame(constructs_data)
        constructs_csv = constructs_df.to_csv(index=False)
        
        # Download main CSV
        st.download_button(
            label="📥 Download Constructs CSV",
            data=constructs_csv,
            file_name=f"protein_constructs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
            key="download_constructs"
        )
        
        # Create component mapping CSV if requested
        if include_components:
            components_data = []
            for construct in constructs_to_export:
                for i, fragment in enumerate(construct['fragments']):
                    components_data.append({
                        'construct_name': construct['name'],
                        'position_index': i,
                        'fragment_name': fragment['name'],
                        'fragment_sequence': fragment['sequence'],
                        'fragment_length': fragment['length']
                    })
            
            components_df = pd.DataFrame(components_data)
            components_csv = components_df.to_csv(index=False)
            
            st.download_button(
                label="📥 Download Component Mapping CSV",
                data=components_csv,
                file_name=f"protein_components_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
                key="download_components"
            )
        
        st.success(f"✅ Exported {len(constructs_to_export)} constructs")

def main():
    """Main application function"""
    app = ProteinChainBuilder()
    
    # Render header
    app.render_header()
    
    # Render file upload section
    file_loaded = app.render_file_upload()
    
    # Render main interface if file is loaded
    if file_loaded:
        st.divider()
        app.render_main_interface()
    
    # Footer
    st.divider()
    st.markdown("""
    <div style='text-align: center; color: #666; padding: 1rem;'>
        🧬 Protein Chain Builder v2.0 | Built with Streamlit
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()

